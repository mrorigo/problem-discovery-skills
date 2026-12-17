"""Stage 6 deterministic definition-gate (zero LLM calls)."""
from __future__ import annotations

from pathlib import Path

from .linter import lint_blind_frames, lint_evidence, lint_falsification
from .schemas import (
    DISALLOWED_SIGNERS,
    FRAME_ID_RE,
    PLACEHOLDER_MARKERS,
    REQUIRED_BRIEF_SECTIONS,
    VALID_PROFILES,
    VALID_TIERS,
    Report,
    parse_frontmatter,
    parse_human_frames,
    parse_markdown_sections,
)
from .workspace import load_state, sha256_file


def check_human_anchor(anchor_path: Path) -> Report:
    report = Report(str(anchor_path))
    if not anchor_path.exists():
        report.error("E_MISSING_FILE", "01-anchor.md does not exist.", str(anchor_path))
        return report
    text = anchor_path.read_text(encoding="utf-8")
    if not text.strip():
        report.error("E_EMPTY", "01-anchor.md is empty.", str(anchor_path))
        return report
    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            report.error("E_PLACEHOLDER", f"Unreplaced template marker {marker!r} in 01-anchor.md.", str(anchor_path))
    _, body = parse_frontmatter(text)
    sections = parse_markdown_sections(body)
    required = (
        "Raw Friction or Anomaly",
        "Current Presented Problem (Tentative)",
        "Suspected Assumptions",
        "Why It Might Matter",
    )
    for sec in required:
        content = sections.get(sec, "").strip()
        if not content:
            report.error("E_MISSING_SECTION", f"01-anchor.md missing or empty section '## {sec}'.", str(anchor_path))
    return report


def check_human_frames(human_frames_path: Path, min_frames: int = 2) -> Report:
    report = Report(str(human_frames_path))
    if not human_frames_path.exists():
        report.error("E_MISSING_FILE", "03-frames/human-frames.md does not exist.", str(human_frames_path))
        return report
    text = human_frames_path.read_text(encoding="utf-8")
    if not text.strip():
        report.error("E_EMPTY", "03-frames/human-frames.md is empty.", str(human_frames_path))
        return report
    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            report.error(
                "E_PLACEHOLDER",
                f"Unreplaced template marker {marker!r} in 03-frames/human-frames.md.",
                str(human_frames_path),
            )
    frames = parse_human_frames(text)
    if len(frames) < min_frames:
        report.error(
            "E_TOO_FEW_HUMAN_FRAMES",
            f"Expected at least {min_frames} human-written frames ('## Frame H1: ...') before blind-framer runs; found {len(frames)}.",
            str(human_frames_path),
        )
    for f in frames:
        if len(f.get("body", "").strip()) < 20:
            report.error(
                "E_THIN_FRAME",
                f"Human frame {f['id']} body is too brief; explain causal mechanism and assumptions.",
                str(human_frames_path),
            )
    return report


def _has_meaningful_bullets(section_text: str) -> int:
    count = 0
    for line in section_text.splitlines():
        s = line.strip()
        if (s.startswith("- ") or s.startswith("* ")) and len(s) > 4:
            if not any(m in s for m in PLACEHOLDER_MARKERS):
                count += 1
    return count


def run_definition_gate(ws: Path, allow_weak_evidence: bool = False) -> tuple[bool, list[Report]]:
    reports: list[Report] = []
    brief_path = ws / "06-brief.md"
    brief_rep = Report(str(brief_path))
    reports.append(brief_rep)

    state = load_state(ws)
    profile = state.get("profile", "brownfield-product")
    tier = int(state.get("tier", 2))

    # Override from brief frontmatter if present
    meta: dict = {}
    body = ""
    if not brief_path.exists():
        brief_rep.error("E_MISSING_FILE", "06-brief.md does not exist.", str(brief_path))
        return False, reports
    raw_brief = brief_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw_brief)

    if meta.get("profile") in VALID_PROFILES:
        profile = meta["profile"]
    if meta.get("tier") in VALID_TIERS:
        tier = int(meta["tier"])

    # 1. Human anchor check (all tiers)
    anchor_rep = check_human_anchor(ws / "01-anchor.md")
    reports.append(anchor_rep)

    # 2. Evidence check (all tiers)
    ev_path = ws / "02-evidence.jsonl"
    ev_rep = lint_evidence(ev_path, profile=profile, allow_weak_evidence=allow_weak_evidence)
    reports.append(ev_rep)

    # 3. Tier 2 & 3: human frames, blind frames, ordering check, falsification ledgers
    surviving_raw = meta.get("surviving_frames", [])
    if isinstance(surviving_raw, str):
        surviving_frames = [x.strip() for x in surviving_raw.split(",") if x.strip()]
    elif isinstance(surviving_raw, list):
        surviving_frames = [str(x).strip() for x in surviving_raw if str(x).strip()]
    else:
        surviving_frames = []

    if tier >= 2:
        hf_path = ws / "03-frames" / "human-frames.md"
        hf_rep = check_human_frames(hf_path, min_frames=2)
        reports.append(hf_rep)

        bf_path = ws / "03-frames" / "blind-frames.json"
        bf_rep = lint_blind_frames(bf_path, ev_path)
        reports.append(bf_rep)

        # Ordering check: verify human-frames existed & was locked prior to blind-frames
        if hf_path.exists() and bf_path.exists():
            locked_hf = state.get("hashes", {}).get("human_frames")
            if locked_hf:
                cur_hf = sha256_file(hf_path)
                if cur_hf != locked_hf:
                    hf_rep.warn(
                        "W_HF_CHANGED_AFTER_LOCK",
                        "human-frames.md changed after blind-framer lock; confirm human framing still preceded blind output.",
                        str(hf_path),
                    )
            else:
                # Fall back to mtime ordering check when state.json has no lock recorded (e.g., manual runs)
                if hf_path.stat().st_mtime > bf_path.stat().st_mtime:
                    bf_rep.warn(
                        "W_ORDER_UNVERIFIED",
                        "No lock record in .state.json and human-frames.md mtime is newer than blind-frames.json.",
                        str(bf_path),
                    )

        # Falsification check for every listed surviving frame
        fals_dir = ws / "04-falsification"
        fals_files = sorted(fals_dir.glob("frame-*.json")) if fals_dir.exists() else []
        if not fals_files:
            brief_rep.error("E_NO_FALSIFICATION", "No falsification ledgers found in 04-falsification/.", str(fals_dir))

        verdicts_by_id: dict[str, str] = {}
        import json

        for fp in fals_files:
            frep = lint_falsification(fp, ev_path)
            reports.append(frep)
            if frep.ok:
                try:
                    fdata = json.loads(fp.read_text(encoding="utf-8"))
                    verdicts_by_id[str(fdata["frame_id"])] = str(fdata["verdict"])
                except Exception:
                    pass

        if not surviving_frames:
            brief_rep.error("E_NO_SURVIVING_FRAMES", "06-brief.md frontmatter must list at least one surviving_frames ID.", str(brief_path))
        for fid in surviving_frames:
            if not FRAME_ID_RE.match(fid):
                brief_rep.error("E_BAD_SURVIVING_ID", f"Invalid frame ID {fid!r} in surviving_frames.", str(brief_path))
            elif fid not in verdicts_by_id:
                brief_rep.error(
                    "E_MISSING_FALSIFICATION",
                    f"Surviving frame {fid} has no valid falsification ledger in 04-falsification/.",
                    str(brief_path),
                )
            elif verdicts_by_id[fid] != "survived":
                brief_rep.error(
                    "E_FRAME_NOT_SURVIVED",
                    f"06-brief.md lists {fid} as surviving, but its falsification verdict is {verdicts_by_id[fid]!r}.",
                    str(brief_path),
                )
    else:
        # Tier 1: require at least one falsification file
        fals_dir = ws / "04-falsification"
        fals_files = sorted(fals_dir.glob("frame-*.json")) if fals_dir.exists() else []
        if not fals_files:
            brief_rep.warn("W_TIER1_NO_FALS", "Tier 1 recommends at least one quick falsification check in 04-falsification/.")
        for fp in fals_files:
            reports.append(lint_falsification(fp, ev_path))

    # 4. Tier 3: require at least one probe bounce-back review
    if tier == 3:
        probe_dir = ws / "05-probes"
        probe_files = sorted(probe_dir.glob("*.md")) if probe_dir.exists() else []
        valid_probes = 0
        probe_rep = Report(str(probe_dir))
        for pf in probe_files:
            ptext = pf.read_text(encoding="utf-8")
            if any(m in ptext for m in PLACEHOLDER_MARKERS):
                continue
            _, pbody = parse_frontmatter(ptext)
            psections = parse_markdown_sections(pbody)
            bb = psections.get("Bounce-Back Review", "").strip()
            if len(bb) >= 30:
                valid_probes += 1
        if valid_probes == 0:
            probe_rep.error(
                "E_NO_PROBE_BOUNCE",
                "Tier 3 requires at least one completed probe file in 05-probes/ with a populated '## Bounce-Back Review' section.",
                str(probe_dir),
            )
        reports.append(probe_rep)

    # 5. Brief frontmatter & required sections
    for marker in PLACEHOLDER_MARKERS:
        if marker in raw_brief:
            brief_rep.error("E_PLACEHOLDER", f"Unreplaced template marker {marker!r} in 06-brief.md.", str(brief_path))

    if meta.get("status") != "signed":
        brief_rep.error("E_NOT_SIGNED", "06-brief.md frontmatter must set `status: signed`.", str(brief_path))

    signer_raw = meta.get("signed_by", "")
    signer = signer_raw.strip() if isinstance(signer_raw, str) else ""
    if (
        not signer
        or signer.lower() in DISALLOWED_SIGNERS
        or any(m in signer for m in PLACEHOLDER_MARKERS)
        or len(signer) < 2
    ):
        brief_rep.error(
            "E_INVALID_SIGNER",
            f"signed_by ({signer!r}) must be a real human owner, not blank or an AI/placeholder.",
            str(brief_path),
        )

    signed_at = str(meta.get("signed_at", "")).strip()
    if not signed_at or signed_at.lower() in ("todo", "tbd"):
        brief_rep.error("E_NO_SIGNED_AT", "06-brief.md frontmatter must set `signed_at` (ISO date).", str(brief_path))

    sections = parse_markdown_sections(body)
    for sec in REQUIRED_BRIEF_SECTIONS:
        content = sections.get(sec, "").strip()
        if not content:
            brief_rep.error("E_MISSING_SECTION", f"06-brief.md missing or empty section '## {sec}'.", str(brief_path))

    excl = sections.get("Excluded Constraints (Non-Goals)", "")
    if excl and _has_meaningful_bullets(excl) < 1:
        brief_rep.error(
            "E_NO_EXCLUDED_CONSTRAINTS",
            "'## Excluded Constraints (Non-Goals)' must list at least one explicit non-goal/excluded constraint.",
            str(brief_path),
        )

    split_sec = sections.get("Outsource-to-Understanding Split", "")
    if split_sec:
        low = split_sec.lower()
        if "safe to delegate" not in low or "human judgment" not in low:
            brief_rep.error(
                "E_BAD_SPLIT",
                "'## Outsource-to-Understanding Split' must include both 'Safe to Delegate' and 'Human Judgment' subsections or labels.",
                str(brief_path),
            )

    all_ok = all(r.ok for r in reports)
    return all_ok, reports
