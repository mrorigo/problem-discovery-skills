"""Process-level filesystem staging with strict allow-lists and zero-leak manifests."""
from __future__ import annotations

import json
import os
import shutil
import stat
import tempfile
from pathlib import Path
from typing import Any

from .schemas import parse_human_frames

FORBIDDEN_FILENAMES = {
    "CLAUDE.md",
    "AGENTS.md",
    "01-anchor.md",
    "human-frames.md",
    "06-brief.md",
    ".state.json",
    "config.toml",
}


def extract_single_frame(ws: Path, frame_id: str) -> dict[str, Any]:
    """Extract strictly ONE frame (from human-frames.md or blind-frames.json) with zero sibling leakage."""
    if frame_id.startswith("H"):
        hf_path = ws / "03-frames" / "human-frames.md"
        if not hf_path.exists():
            raise FileNotFoundError(f"Cannot extract human frame {frame_id}: {hf_path} missing.")
        for f in parse_human_frames(hf_path.read_text(encoding="utf-8")):
            if f["id"] == frame_id:
                return {"id": f["id"], "source": "human", "title": f["title"], "body": f["body"]}
        raise KeyError(f"Human frame {frame_id} not found in {hf_path}.")
    if frame_id.startswith("B"):
        bf_path = ws / "03-frames" / "blind-frames.json"
        if not bf_path.exists():
            raise FileNotFoundError(f"Cannot extract blind frame {frame_id}: {bf_path} missing.")
        data = json.loads(bf_path.read_text(encoding="utf-8"))
        for f in data.get("frames", []):
            if f.get("id") == frame_id:
                return f
        raise KeyError(f"Blind frame {frame_id} not found in {bf_path}.")
    raise ValueError(f"Invalid frame_id {frame_id!r}; expected H<n> or B<n>.")


def _make_readonly(path: Path) -> None:
    try:
        mode = path.stat().st_mode
        path.chmod(mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    except OSError:
        pass


def stage_role_workspace(
    role: str,
    ws: Path,
    repo_root: Path,
    frame_id: str | None = None,
    domain_files: list[Path] | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Create an isolated temp directory containing ONLY allow-listed inputs for the role."""
    stage_dir = Path(tempfile.mkdtemp(prefix=f"discover-{role}-"))
    copied: list[str] = []

    def copy_in(src: Path, dest_rel: str) -> None:
        if src.name in FORBIDDEN_FILENAMES and role in ("blind-framer", "falsifier", "cartographer"):
            raise RuntimeError(f"Isolation violation prevented: refused to stage forbidden file {src.name}.")
        dest = stage_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        _make_readonly(dest)
        copied.append(dest_rel)

    def write_json_in(obj: dict[str, Any], dest_rel: str) -> None:
        dest = stage_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
        _make_readonly(dest)
        copied.append(dest_rel)

    schemas_dir = repo_root / "schemas"
    prompts_dir = repo_root / "prompts"

    if role == "cartographer":
        # Strictly NO 01-anchor.md, NO human-frames.md, NO 06-brief.md, NO CLAUDE.md/AGENTS.md
        if (schemas_dir / "evidence-record.schema.json").exists():
            copy_in(schemas_dir / "evidence-record.schema.json", "schema.json")
        if domain_files:
            for df in domain_files:
                resolved = df.resolve()
                if resolved.is_file():
                    if resolved.name in FORBIDDEN_FILENAMES:
                        raise RuntimeError(f"Refused to stage forbidden file for cartographer: {resolved.name}")
                    copy_in(resolved, f"sources/{resolved.name}")
        prompt_file = prompts_dir / "cartographer.md"
    elif role == "blind-framer":
        # Strictly 02-evidence.jsonl + schema ONLY (no anchor, no human frames, no source code!)
        ev = ws / "02-evidence.jsonl"
        if not ev.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)
            raise FileNotFoundError(f"02-evidence.jsonl missing in {ws}")
        copy_in(ev, "02-evidence.jsonl")
        if (schemas_dir / "blind-frames.schema.json").exists():
            copy_in(schemas_dir / "blind-frames.schema.json", "schema.json")
        prompt_file = prompts_dir / "blind-framer.md"
    elif role == "falsifier":
        if not frame_id:
            shutil.rmtree(stage_dir, ignore_errors=True)
            raise ValueError("falsifier requires --frame-id (e.g. H1 or B1).")
        ev = ws / "02-evidence.jsonl"
        if not ev.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)
            raise FileNotFoundError(f"02-evidence.jsonl missing in {ws}")
        copy_in(ev, "02-evidence.jsonl")
        frame_obj = extract_single_frame(ws, frame_id)
        write_json_in(frame_obj, "frame.json")
        if (schemas_dir / "falsification-ledger.schema.json").exists():
            copy_in(schemas_dir / "falsification-ledger.schema.json", "schema.json")
        prompt_file = prompts_dir / "falsifier.md"
    else:
        shutil.rmtree(stage_dir, ignore_errors=True)
        raise ValueError(f"Role {role!r} is not a staged subprocess role.")

    # Defensive verification: ensure zero forbidden files leaked into stage_dir
    for p in stage_dir.rglob("*"):
        if p.is_file() and p.name in FORBIDDEN_FILENAMES:
            shutil.rmtree(stage_dir, ignore_errors=True)
            raise RuntimeError(f"Fatal staging leak detected: {p.name}")

    manifest = {
        "role": role,
        "frame_id": frame_id,
        "stage_dir": str(stage_dir),
        "staged_files": sorted(copied),
        "prompt_template": str(prompt_file),
        "excluded_by_policy": sorted(FORBIDDEN_FILENAMES),
    }
    manifest_path = stage_dir / ".manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    _make_readonly(manifest_path)
    return stage_dir, manifest


def build_static_prompt(role: str, repo_root: Path, profile: str, frame_id: str | None = None) -> str:
    """Assemble the static, versioned prompt strictly from disk (zero parent LLM prose)."""
    tpl_path = repo_root / "prompts" / f"{role}.md"
    text = tpl_path.read_text(encoding="utf-8")
    replacements = {
        "{{PROFILE}}": profile,
        "{{FRAME_ID}}": frame_id or "N/A",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def cleanup_stage(stage_dir: Path) -> None:
    def _onerror(func, path, _exc):
        try:
            os.chmod(path, stat.S_IRWXU)
            func(path)
        except OSError:
            pass

    if stage_dir.exists():
        shutil.rmtree(stage_dir, onerror=_onerror)
