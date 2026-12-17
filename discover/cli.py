"""CLI entrypoint for `discover`."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from .config import load_config, resolve_role_backend
from .doctor import run_doctor
from .gate import check_human_anchor, check_human_frames, run_definition_gate
from .linter import lint_blind_frames, lint_evidence, lint_falsification
from .runners import invoke_backend
from .schemas import VALID_PROFILES, VALID_TIERS, Report, parse_human_frames
from .staging import build_static_prompt, cleanup_stage, stage_role_workspace
from .workspace import (
    init_workspace,
    load_state,
    lock_human_file,
    record_event,
    utc_now_iso,
    workspace_dir,
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _print_reports(reports: list[Report], as_json: bool) -> None:
    if as_json:
        print(json.dumps([r.to_dict() for r in reports], indent=2))
        return
    for r in reports:
        status = "PASS" if r.ok else "FAIL"
        print(f"[{status}] {r.artifact} ({len(r.errors)} errors, {len(r.warnings)} warnings)")
        for iss in r.issues:
            loc = f" ({iss.location})" if iss.location else ""
            print(f"  - {iss.severity.upper()} {iss.code}{loc}: {iss.message}")


def _cmd_init(args: argparse.Namespace) -> int:
    root = _repo_root()
    droot = Path(args.discovery_dir)
    ws = init_workspace(
        droot,
        args.slug,
        root / "templates",
        profile=args.profile,
        tier=args.tier,
        force=args.force,
    )
    print(f"Initialized workspace: {ws}")
    print(f"Next: fill in {ws / '01-anchor.md'} yourself before running cartographer.")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    ws = workspace_dir(Path(args.discovery_dir), args.slug)
    if not ws.exists():
        print(f"Workspace not found: {ws}", file=sys.stderr)
        return 1
    state = load_state(ws)
    fals_files = sorted(p.name for p in (ws / "04-falsification").glob("frame-*.json")) if (ws / "04-falsification").exists() else []
    probe_files = sorted(p.name for p in (ws / "05-probes").glob("*.md")) if (ws / "05-probes").exists() else []
    info = {
        "slug": args.slug,
        "profile": state.get("profile"),
        "tier": state.get("tier"),
        "has_anchor": (ws / "01-anchor.md").exists(),
        "anchor_locked": "anchor" in state.get("hashes", {}),
        "evidence_lines": sum(1 for ln in (ws / "02-evidence.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()) if (ws / "02-evidence.jsonl").exists() else 0,
        "has_human_frames": (ws / "03-frames" / "human-frames.md").exists(),
        "human_frames_locked": "human_frames" in state.get("hashes", {}),
        "has_blind_frames": (ws / "03-frames" / "blind-frames.json").exists(),
        "falsification_ledgers": fals_files,
        "probes": probe_files,
        "has_brief": (ws / "06-brief.md").exists(),
        "gate_passed_marker": (ws / "GATE_PASSED").exists(),
    }
    if args.json:
        print(json.dumps(info, indent=2))
    else:
        for k, v in info.items():
            print(f"{k}: {v}")
    return 0


def _cmd_check_human_gate(args: argparse.Namespace) -> int:
    ws = workspace_dir(Path(args.discovery_dir), args.slug)
    reps = [check_human_anchor(ws / "01-anchor.md")]
    if args.stage == "blind-framer":
        reps.append(check_human_frames(ws / "03-frames" / "human-frames.md", min_frames=2))
    _print_reports(reps, args.json)
    return 0 if all(r.ok for r in reps) else 1


def _cmd_stage(args: argparse.Namespace) -> int:
    root = _repo_root()
    ws = workspace_dir(Path(args.discovery_dir), args.slug)
    domain_files = [Path(p) for p in (args.source_file or [])]
    stage_dir, manifest = stage_role_workspace(
        args.role,
        ws,
        root,
        frame_id=args.frame_id,
        domain_files=domain_files,
    )
    print(json.dumps(manifest, indent=2))
    if args.cleanup:
        cleanup_stage(stage_dir)
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    root = _repo_root()
    droot = Path(args.discovery_dir)
    ws = workspace_dir(droot, args.slug)
    if not ws.exists():
        print(f"Workspace not found: {ws}", file=sys.stderr)
        return 1

    state = load_state(ws)
    profile = args.profile or state.get("profile", "brownfield-product")
    cfg = load_config(Path(args.config) if args.config else None, droot)
    role = args.role

    # Hard pre-condition gates before spawning isolated roles
    anchor_rep = check_human_anchor(ws / "01-anchor.md")
    if not anchor_rep.ok and not args.dry_run:
        _print_reports([anchor_rep], args.json)
        return 1
    if anchor_rep.ok and not args.dry_run:
        lock_human_file(ws, "01-anchor.md", "anchor", allow_update=args.allow_anchor_update)

    if role == "blind-framer":
        hf_rep = check_human_frames(ws / "03-frames" / "human-frames.md", min_frames=2)
        if not hf_rep.ok:
            _print_reports([hf_rep], args.json)
            print("Hard gate blocked blind-framer: commit at least 2 human frames first.", file=sys.stderr)
            return 1
        lock_human_file(ws, "03-frames/human-frames.md", "human_frames", allow_update=args.allow_anchor_update)
        ev_rep = lint_evidence(ws / "02-evidence.jsonl", profile=profile, allow_weak_evidence=args.allow_weak_evidence)
        if not ev_rep.ok:
            _print_reports([ev_rep], args.json)
            return 1

    frame_ids: list[str] = []
    if role == "falsifier":
        if not args.frame_id:
            print("falsifier requires --frame-id (e.g. H1 or B1) or --frame-id all.", file=sys.stderr)
            return 1
        if args.frame_id == "all":
            hf_path = ws / "03-frames" / "human-frames.md"
            if hf_path.exists():
                frame_ids.extend(f["id"] for f in parse_human_frames(hf_path.read_text(encoding="utf-8")))
            bf_path = ws / "03-frames" / "blind-frames.json"
            if bf_path.exists():
                bdata = json.loads(bf_path.read_text(encoding="utf-8"))
                frame_ids.extend(str(f["id"]) for f in bdata.get("frames", []) if f.get("id"))
            if not frame_ids:
                print("No frames found to falsify.", file=sys.stderr)
                return 1
        else:
            frame_ids = [args.frame_id]
    else:
        frame_ids = [None]  # type: ignore[list-item]

    backend, model, extra_args = resolve_role_backend(cfg, role, cli_backend=args.backend)
    domain_files = [Path(p) for p in (args.source_file or [])]
    results: list[dict[str, Any]] = []
    overall_ok = True

    for fid in frame_ids:
        stage_dir, manifest = stage_role_workspace(
            role,
            ws,
            root,
            frame_id=fid,
            domain_files=domain_files,
        )
        prompt = build_static_prompt(role, root, profile=profile, frame_id=fid)
        try:
            output, run_meta = invoke_backend(
                backend=backend,
                cfg=cfg,
                role=role,
                stage_dir=stage_dir,
                prompt=prompt,
                profile=profile,
                frame_id=fid,
                model=model,
                extra_args=extra_args,
                dry_run=args.dry_run,
            )
            if args.dry_run:
                results.append({"manifest": manifest, "run": run_meta, "prompt_preview": prompt[:300]})
                continue

            # Write to staging output file and lint BEFORE copying into workspace
            if role == "cartographer":
                candidate = stage_dir / "candidate-evidence.jsonl"
                candidate.write_text(output, encoding="utf-8")
                rep = lint_evidence(candidate, profile=profile, allow_weak_evidence=args.allow_weak_evidence)
                dest = ws / "02-evidence.jsonl"
            elif role == "blind-framer":
                candidate = stage_dir / "candidate-blind-frames.json"
                candidate.write_text(output, encoding="utf-8")
                rep = lint_blind_frames(candidate, ws / "02-evidence.jsonl")
                dest = ws / "03-frames" / "blind-frames.json"
            else:
                assert fid is not None
                candidate = stage_dir / f"candidate-{fid}.json"
                candidate.write_text(output, encoding="utf-8")
                rep = lint_falsification(candidate, ws / "02-evidence.jsonl")
                dest = ws / "04-falsification" / f"frame-{fid.lower()}.json"

            if not rep.ok:
                overall_ok = False
                results.append({"frame_id": fid, "accepted": False, "report": rep.to_dict(), "manifest": manifest})
                if not args.json:
                    _print_reports([rep], as_json=False)
                continue

            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate, dest)
            record_event(ws, f"run_{role}", frame_id=fid, backend=backend, dest=str(dest.relative_to(ws)))
            results.append({"frame_id": fid, "accepted": True, "dest": str(dest), "report": rep.to_dict()})
            if not args.json:
                print(f"[ACCEPTED] {dest} (warnings: {len(rep.warnings)})")
                if rep.warnings:
                    _print_reports([rep], as_json=False)
        finally:
            if not args.keep_staged:
                cleanup_stage(stage_dir)

    if args.json or args.dry_run:
        print(json.dumps(results, indent=2))
    return 0 if overall_ok else 1


def _cmd_lint(args: argparse.Namespace) -> int:
    ws = workspace_dir(Path(args.discovery_dir), args.slug)
    state = load_state(ws)
    profile = args.profile or state.get("profile", "brownfield-product")
    reports: list[Report] = []
    ev_path = ws / "02-evidence.jsonl"
    if args.target in ("all", "evidence"):
        reports.append(lint_evidence(ev_path, profile=profile, allow_weak_evidence=args.allow_weak_evidence))
    if args.target in ("all", "frames"):
        bf = ws / "03-frames" / "blind-frames.json"
        if bf.exists() or args.target == "frames":
            reports.append(lint_blind_frames(bf, ev_path))
    if args.target in ("all", "falsification"):
        fdir = ws / "04-falsification"
        ffiles = sorted(fdir.glob("frame-*.json")) if fdir.exists() else []
        for fp in ffiles:
            reports.append(lint_falsification(fp, ev_path))
    _print_reports(reports, args.json)
    return 0 if all(r.ok for r in reports) else 1


def _cmd_gate(args: argparse.Namespace) -> int:
    ws = workspace_dir(Path(args.discovery_dir), args.slug)
    ok, reports = run_definition_gate(ws, allow_weak_evidence=args.allow_weak_evidence)
    marker = ws / "GATE_PASSED"
    if ok and not args.no_marker:
        marker.write_text(f"passed_at: {utc_now_iso()}\nslug: {args.slug}\n", encoding="utf-8")
        record_event(ws, "gate_passed")
    elif not ok and marker.exists() and not args.no_marker:
        marker.unlink()
    _print_reports(reports, args.json)
    if not args.json:
        print("GATE RESULT:", "PASSED" if ok else "BLOCKED")
    return 0 if ok else 1


def _cmd_doctor(args: argparse.Namespace) -> int:
    root = _repo_root()
    cfg = load_config(Path(args.config) if args.config else None, Path(args.discovery_dir))
    info = run_doctor(cfg, root)
    print(json.dumps(info, indent=2))
    return 0


def _cmd_install_skills(args: argparse.Namespace) -> int:
    root = _repo_root()
    src_skills = root / ".agents" / "skills"
    target_repo = Path(args.target).resolve()
    dest_agents = target_repo / ".agents" / "skills"
    dest_claude = target_repo / ".claude" / "skills"

    actions: list[str] = []
    for skill_dir in sorted(p for p in src_skills.iterdir() if p.is_dir()):
        dst = dest_agents / skill_dir.name
        actions.append(f"{'COPY' if not args.symlink else 'SYMLINK'} {skill_dir} -> {dst}")
        if not args.dry_run:
            dest_agents.mkdir(parents=True, exist_ok=True)
            if dst.exists() or dst.is_symlink():
                if args.force:
                    if dst.is_symlink() or dst.is_file():
                        dst.unlink()
                    else:
                        shutil.rmtree(dst)
                else:
                    raise FileExistsError(f"Destination exists: {dst} (use --force).")
            if args.symlink:
                dst.symlink_to(skill_dir)
            else:
                shutil.copytree(skill_dir, dst)

    if args.claude_symlink:
        actions.append(f"SYMLINK {dest_agents} -> {dest_claude}")
        if not args.dry_run:
            dest_claude.parent.mkdir(parents=True, exist_ok=True)
            if dest_claude.exists() or dest_claude.is_symlink():
                if args.force:
                    if dest_claude.is_symlink():
                        dest_claude.unlink()
                    else:
                        shutil.rmtree(dest_claude)
                else:
                    raise FileExistsError(f"Destination exists: {dest_claude} (use --force).")
            # Prefer relative symlink inside target repo
            rel = os.path.relpath(dest_agents, dest_claude.parent)
            dest_claude.symlink_to(rel)

    for act in actions:
        print(act)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="discover", description="Anti-fixation problem discovery runner & gate.")
    p.add_argument("--discovery-dir", default=".discovery", help="Root discovery directory (default: .discovery)")
    sub = p.add_subparsers(dest="command", required=True)

    sp_init = sub.add_parser("init", help="Initialize a new .discovery/<slug>/ workspace.")
    sp_init.add_argument("slug")
    sp_init.add_argument("--profile", choices=VALID_PROFILES, default="brownfield-product")
    sp_init.add_argument("--tier", type=int, choices=VALID_TIERS, default=2)
    sp_init.add_argument("--force", action="store_true")
    sp_init.set_defaults(func=_cmd_init)

    sp_stat = sub.add_parser("status", help="Inspect workspace state and locks.")
    sp_stat.add_argument("slug")
    sp_stat.add_argument("--json", action="store_true")
    sp_stat.set_defaults(func=_cmd_status)

    sp_hg = sub.add_parser("check-human-gate", help="Verify human-written artifacts before running agents.")
    sp_hg.add_argument("slug")
    sp_hg.add_argument("--stage", choices=("cartographer", "blind-framer"), default="blind-framer")
    sp_hg.add_argument("--json", action="store_true")
    sp_hg.set_defaults(func=_cmd_check_human_gate)

    sp_stage = sub.add_parser("stage", help="Create and print an isolated temp staging manifest.")
    sp_stage.add_argument("role", choices=("cartographer", "blind-framer", "falsifier"))
    sp_stage.add_argument("slug")
    sp_stage.add_argument("--frame-id")
    sp_stage.add_argument("--source-file", action="append", help="Allow-listed raw source file for cartographer.")
    sp_stage.add_argument("--cleanup", action="store_true")
    sp_stage.set_defaults(func=_cmd_stage)

    sp_run = sub.add_parser("run", help="Run an isolated role in a staged workspace and lint before accepting.")
    sp_run.add_argument("role", choices=("cartographer", "blind-framer", "falsifier"))
    sp_run.add_argument("slug")
    sp_run.add_argument("--backend", help="Backend override: claude, codex, opencode, pi, mock.")
    sp_run.add_argument("--config", help="Optional TOML config override path.")
    sp_run.add_argument("--profile", choices=VALID_PROFILES)
    sp_run.add_argument("--frame-id", help="Frame ID (e.g. H1, B1) or 'all' for falsifier.")
    sp_run.add_argument("--source-file", action="append", help="Optional raw source file staged for cartographer.")
    sp_run.add_argument("--allow-weak-evidence", action="store_true")
    sp_run.add_argument("--allow-anchor-update", action="store_true")
    sp_run.add_argument("--dry-run", action="store_true")
    sp_run.add_argument("--keep-staged", action="store_true")
    sp_run.add_argument("--json", action="store_true")
    sp_run.set_defaults(func=_cmd_run)

    sp_lint = sub.add_parser("lint", help="Run anti-fixation linters over workspace artifacts.")
    sp_lint.add_argument("slug")
    sp_lint.add_argument("--target", choices=("all", "evidence", "frames", "falsification"), default="all")
    sp_lint.add_argument("--profile", choices=VALID_PROFILES)
    sp_lint.add_argument("--allow-weak-evidence", action="store_true")
    sp_lint.add_argument("--json", action="store_true")
    sp_lint.set_defaults(func=_cmd_lint)

    sp_gate = sub.add_parser("gate", help="Run Stage 6 deterministic definition-gate.")
    sp_gate.add_argument("slug")
    sp_gate.add_argument("--allow-weak-evidence", action="store_true")
    sp_gate.add_argument("--no-marker", action="store_true")
    sp_gate.add_argument("--json", action="store_true")
    sp_gate.set_defaults(func=_cmd_gate)

    sp_doc = sub.add_parser("doctor", help="Check installed CLIs, auth hints, and discovered skills.")
    sp_doc.add_argument("--config")
    sp_doc.set_defaults(func=_cmd_doctor)

    sp_inst = sub.add_parser("install-skills", help="Install portable .agents/skills/ into a target repo.")
    sp_inst.add_argument("target", help="Target repository directory.")
    sp_inst.add_argument("--symlink", action="store_true")
    sp_inst.add_argument("--claude-symlink", action="store_true", help="Symlink target/.claude/skills -> target/.agents/skills.")
    sp_inst.add_argument("--force", action="store_true")
    sp_inst.add_argument("--dry-run", action="store_true")
    sp_inst.set_defaults(func=_cmd_install_skills)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (FileNotFoundError, FileExistsError, ValueError, KeyError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
