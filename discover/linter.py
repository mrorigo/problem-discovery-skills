"""Deterministic anti-fixation, epistemic hygiene, and ID-partition linters."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .schemas import (
    EVIDENCE_ID_RE,
    FRAME_ID_RE,
    ISO_DATE_RE,
    PLACEHOLDER_MARKERS,
    VALID_EPISTEMIC_TAGS,
    VALID_MECHANISM_TYPES,
    VALID_STRENGTHS,
    VALID_VERDICTS,
    VALID_WHY_NOT_SOLVED,
    Report,
    load_jsonl,
)

BANNED_KEYS_EVIDENCE = {
    "recommendation",
    "recommendations",
    "opportunities",
    "opportunity",
    "next_steps",
    "proposed_solution",
    "solution",
    "solutions",
    "solution_ideas",
    "mvp",
    "roadmap",
    "priority_rank",
    "rank",
    "key_takeaways",
}

BANNED_KEYS_FRAMES = {
    "winner",
    "recommended_frame",
    "best_frame",
    "proposed_solution",
    "solutions",
    "solution_ideas",
    "next_steps",
    "roadmap",
    "mvp_scope",
    "feature_spec",
    "recommendation",
    "recommendations",
    "priority_rank",
}

BANNED_KEYS_FALSIFICATION = {
    "recommended_solution",
    "proposed_solution",
    "next_steps",
    "implementation_plan",
    "feature_spec",
    "roadmap",
    "mvp_scope",
}

PRESCRIPTIVE_PROSE_RE = re.compile(
    r"\b(we should build|you should build|recommended solution|next steps:|proposed fix|"
    r"opportunity:|key takeaway:|overall theme:|multiple users report|generally speaking|"
    r"to solve this,? we|build an? mvp)\b",
    re.IGNORECASE,
)

PRESCRIPTIVE_HEADER_RE = re.compile(
    r"^#{1,4}\s+(recommendations?|opportunities|next steps|proposed solution|key takeaways?|roadmap|mvp)\b",
    re.IGNORECASE | re.MULTILINE,
)

COST_SIGNAL_RE = re.compile(
    r"(\$|\€|\£|sek|usd|eur|hour|hr|hrs|minute|min|week|day|manual|spreadsheet|csv|script|cron|"
    r"workaround|paid|fee|fine|churn|lost|ticket|downtime|refund|penalty|hired|staff|retry|hack)",
    re.IGNORECASE,
)


def _walk_keys(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}.{k}" if prefix else str(k)
            found.append((str(k).lower(), path))
            found.extend(_walk_keys(v, path))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_walk_keys(item, f"{prefix}[{idx}]"))
    return found


def _check_id_partition(
    report: Report,
    obj: dict[str, Any],
    all_evidence_ids: set[str],
    location: str,
) -> tuple[set[str], set[str], set[str]]:
    exp_raw = obj.get("explained_ids")
    con_raw = obj.get("contradicted_ids")
    unexp_raw = obj.get("unexplained_ids")
    sets: list[set[str]] = []
    for field_name, raw in (
        ("explained_ids", exp_raw),
        ("contradicted_ids", con_raw),
        ("unexplained_ids", unexp_raw),
    ):
        if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
            report.error("E_PART_TYPE", f"{field_name} must be a list of evidence ID strings.", location)
            sets.append(set())
            continue
        if len(raw) != len(set(raw)):
            report.error("E_PART_DUP", f"{field_name} contains duplicate evidence IDs.", location)
        sets.append(set(raw))
    explained, contradicted, unexplained = sets

    # Pairwise disjoint
    for n1, s1, n2, s2 in (
        ("explained_ids", explained, "contradicted_ids", contradicted),
        ("explained_ids", explained, "unexplained_ids", unexplained),
        ("contradicted_ids", contradicted, "unexplained_ids", unexplained),
    ):
        overlap = sorted(s1 & s2)
        if overlap:
            report.error("E_PART_OVERLAP", f"{n1} and {n2} overlap on {overlap}.", location)

    union = explained | contradicted | unexplained
    unknown = sorted(union - all_evidence_ids)
    missing = sorted(all_evidence_ids - union)
    if unknown:
        report.error("E_PART_UNKNOWN", f"References unknown evidence IDs: {unknown}.", location)
    if missing:
        report.error(
            "E_PART_MISSING",
            f"Dropped evidence IDs without accounting for them: {missing}.",
            location,
        )
    return explained, contradicted, unexplained


def lint_evidence(
    evidence_path: Path,
    profile: str = "brownfield-product",
    allow_weak_evidence: bool = False,
) -> Report:
    report = Report(str(evidence_path))
    if not evidence_path.exists():
        report.error("E_MISSING_FILE", "Evidence file does not exist.", str(evidence_path))
        return report

    records, parse_issues = load_jsonl(evidence_path)
    report.issues.extend(parse_issues)
    if not records and report.ok:
        report.error("E_EMPTY", "02-evidence.jsonl contains zero records.", str(evidence_path))
        return report

    seen_ids: set[str] = set()
    for idx, rec in enumerate(records, start=1):
        loc = f"{evidence_path.name}:{idx}"
        for key, key_path in _walk_keys(rec):
            if key in BANNED_KEYS_EVIDENCE:
                report.error(
                    "E_BANNED_FIELD",
                    f"Prescriptive/synthesis field '{key_path}' is forbidden in evidence logs.",
                    loc,
                )

        eid = rec.get("id")
        if not isinstance(eid, str) or not EVIDENCE_ID_RE.match(eid):
            report.error("E_BAD_ID", f"Invalid or missing id {eid!r} (expected E-001 style).", loc)
        elif eid in seen_ids:
            report.error("E_DUP_ID", f"Duplicate evidence id {eid!r}.", loc)
        else:
            seen_ids.add(eid)
            loc = f"{evidence_path.name}:{eid}"

        tag = rec.get("epistemic_tag")
        if tag not in VALID_EPISTEMIC_TAGS:
            report.error(
                "E_BAD_TAG",
                f"Invalid epistemic_tag {tag!r}; expected one of {list(VALID_EPISTEMIC_TAGS)}.",
                loc,
            )

        for req in ("source_ref", "raw_excerpt"):
            val = rec.get(req)
            if not isinstance(val, str) or not val.strip():
                report.error("E_MISSING_FIELD", f"Required non-empty string field '{req}' missing.", loc)

        src_date = rec.get("source_date")
        if src_date is None or (isinstance(src_date, str) and not src_date.strip()):
            report.warn("W_NO_DATE", "Missing 'source_date' (ISO YYYY-MM-DD or 'unknown').", loc)
        elif src_date != "unknown" and (not isinstance(src_date, str) or not ISO_DATE_RE.match(src_date)):
            report.warn("W_BAD_DATE", f"source_date {src_date!r} is not YYYY-MM-DD or 'unknown'.", loc)

        excerpt = rec.get("raw_excerpt", "")
        if isinstance(excerpt, str):
            for marker in PLACEHOLDER_MARKERS:
                if marker in excerpt:
                    report.error("E_PLACEHOLDER", f"Placeholder marker {marker!r} found in raw_excerpt.", loc)
            if PRESCRIPTIVE_HEADER_RE.search(excerpt):
                report.error("E_SYNTHESIS_HEADER", "Prescriptive/summary markdown heading found inside raw_excerpt.", loc)

        # Check agent notes separately (strict — raw user quotes may mention solutions)
        note = rec.get("agent_note", "")
        if isinstance(note, str) and note.strip():
            if PRESCRIPTIVE_PROSE_RE.search(note) or PRESCRIPTIVE_HEADER_RE.search(note):
                report.error(
                    "E_PRESCRIPTIVE_NOTE",
                    "agent_note contains prescriptive, ranking, or collapsed-summary language.",
                    loc,
                )

        # Check collapsed-theme wording in excerpt only when not flagged as a verbatim quote
        if tag != "user_quote" and isinstance(excerpt, str):
            if re.search(r"\b(multiple users report|overall theme|key takeaway|in summary)\b", excerpt, re.IGNORECASE):
                report.warn(
                    "W_COLLAPSED_SUMMARY",
                    "raw_excerpt reads like a collapsed summary; split into individual source observations.",
                    loc,
                )

        # Greenfield behavioral proof-of-pain filter
        if profile == "greenfield-market" and tag == "web_secondary":
            cost_signal = rec.get("cost_signal", "")
            has_cost = isinstance(cost_signal, str) and bool(cost_signal.strip())
            if not has_cost:
                if isinstance(excerpt, str) and COST_SIGNAL_RE.search(excerpt):
                    report.warn(
                        "W_IMPLICIT_COST_SIGNAL",
                        "web_secondary record mentions cost/effort but omits explicit 'cost_signal' field.",
                        loc,
                    )
                elif allow_weak_evidence:
                    report.warn(
                        "W_WEAK_GREENFIELD",
                        "web_secondary record lacks behavioral proof-of-pain ('cost_signal').",
                        loc,
                    )
                else:
                    report.error(
                        "E_NO_COST_SIGNAL",
                        "Greenfield profile rejects web_secondary records lacking 'cost_signal' (time, money, or workaround spent). Add 'cost_signal' or pass --allow-weak-evidence.",
                        loc,
                    )

        stakeholder = rec.get("stakeholder_role")
        if not isinstance(stakeholder, str) or not stakeholder.strip():
            report.warn("W_NO_STAKEHOLDER", "Missing 'stakeholder_role' (e.g. operator, buyer, maintainer).", loc)

    return report


def lint_blind_frames(frames_path: Path, evidence_path: Path) -> Report:
    report = Report(str(frames_path))
    if not frames_path.exists():
        report.error("E_MISSING_FILE", "blind-frames.json does not exist.", str(frames_path))
        return report

    try:
        data = json.loads(frames_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.error("E_JSON_PARSE", f"Invalid JSON: {exc}", str(frames_path))
        return report

    if not isinstance(data, dict):
        report.error("E_JSON_TYPE", "Root must be a JSON object.", str(frames_path))
        return report

    for key, key_path in _walk_keys(data):
        if key in BANNED_KEYS_FRAMES:
            report.error(
                "E_BANNED_FIELD",
                f"Solution/ranking field '{key_path}' is forbidden in blind-frames.json.",
                str(frames_path),
            )

    frames = data.get("frames")
    if not isinstance(frames, list):
        report.error("E_MISSING_FIELD", "Missing 'frames' array.", str(frames_path))
        return report

    if not (3 <= len(frames) <= 5):
        report.error("E_FRAME_COUNT", f"Expected 3 to 5 blind frames, got {len(frames)}.", str(frames_path))

    ev_report = lint_evidence(evidence_path, allow_weak_evidence=True)
    if not ev_report.ok:
        report.warn("W_EVIDENCE_INVALID", "Upstream 02-evidence.jsonl has lint errors; ID check may be incomplete.")
    ev_records, _ = load_jsonl(evidence_path) if evidence_path.exists() else ([], [])
    all_ids = {str(r["id"]) for r in ev_records if isinstance(r.get("id"), str)}

    seen_frame_ids: set[str] = set()
    inversion_count = 0
    signatures: dict[tuple[str, tuple[str, ...], tuple[str, ...]], str] = {}

    for idx, frame in enumerate(frames, start=1):
        loc = f"{frames_path.name}:frames[{idx}]"
        if not isinstance(frame, dict):
            report.error("E_FRAME_TYPE", "Frame entry must be a JSON object.", loc)
            continue

        fid = frame.get("id")
        if not isinstance(fid, str) or not FRAME_ID_RE.match(fid):
            report.error("E_BAD_FRAME_ID", f"Invalid frame id {fid!r} (expected B1, B2, ...).", loc)
        elif fid in seen_frame_ids:
            report.error("E_DUP_FRAME_ID", f"Duplicate frame id {fid!r}.", loc)
        else:
            seen_frame_ids.add(fid)
            loc = f"{frames_path.name}:{fid}"

        for req in ("title", "causal_mechanism", "who_benefits_if_true", "who_loses_if_true"):
            val = frame.get(req)
            if not isinstance(val, str) or not val.strip():
                report.error("E_MISSING_FIELD", f"Frame missing non-empty string field '{req}'.", loc)

        mtype = frame.get("mechanism_type")
        if mtype not in VALID_MECHANISM_TYPES:
            report.error(
                "E_BAD_MECH",
                f"Invalid mechanism_type {mtype!r}; expected one of {list(VALID_MECHANISM_TYPES)}.",
                loc,
            )

        inverts = frame.get("inverts_obvious")
        if not isinstance(inverts, bool):
            report.error("E_BAD_BOOL", "inverts_obvious must be a boolean.", loc)
        elif inverts:
            inversion_count += 1

        for list_field in ("affected_stakeholders", "predictions"):
            val = frame.get(list_field)
            if not isinstance(val, list) or len(val) == 0 or not all(isinstance(x, str) and x.strip() for x in val):
                report.error("E_MISSING_LIST", f"{list_field} must be a non-empty list of strings.", loc)

        mech_text = str(frame.get("causal_mechanism", ""))
        if PRESCRIPTIVE_PROSE_RE.search(mech_text):
            report.error("E_PRESCRIPTIVE_FRAME", "causal_mechanism leaks solution/recommendation phrasing.", loc)

        explained, contradicted, _ = _check_id_partition(report, frame, all_ids, loc)
        sig = (str(mtype), tuple(sorted(explained)), tuple(sorted(contradicted)))
        if sig in signatures:
            report.warn(
                "W_SIMILAR_FRAMES",
                f"Frame {fid} has the same mechanism_type and explained/contradicted ID partition as {signatures[sig]}; check mutual incompatibility.",
                loc,
            )
        else:
            signatures[sig] = str(fid)

    if inversion_count < 2:
        report.error(
            "E_INSUFFICIENT_INVERSIONS",
            f"At least 2 blind frames must set inverts_obvious=true (found {inversion_count}).",
            str(frames_path),
        )

    return report


def lint_falsification(fals_path: Path, evidence_path: Path) -> Report:
    report = Report(str(fals_path))
    if not fals_path.exists():
        report.error("E_MISSING_FILE", "Falsification file does not exist.", str(fals_path))
        return report

    try:
        data = json.loads(fals_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.error("E_JSON_PARSE", f"Invalid JSON: {exc}", str(fals_path))
        return report

    if not isinstance(data, dict):
        report.error("E_JSON_TYPE", "Root must be a JSON object.", str(fals_path))
        return report

    for key, key_path in _walk_keys(data):
        if key in BANNED_KEYS_FALSIFICATION:
            report.error(
                "E_BANNED_FIELD",
                f"Prescriptive field '{key_path}' is forbidden in falsification ledgers.",
                str(fals_path),
            )

    fid = data.get("frame_id")
    if not isinstance(fid, str) or not FRAME_ID_RE.match(fid):
        report.error("E_BAD_FRAME_ID", f"Invalid frame_id {fid!r}.", str(fals_path))

    verdict = data.get("verdict")
    if verdict not in VALID_VERDICTS:
        report.error("E_BAD_VERDICT", f"Invalid verdict {verdict!r}; expected one of {list(VALID_VERDICTS)}.", str(fals_path))

    why = data.get("why_not_solved_already")
    if why not in VALID_WHY_NOT_SOLVED:
        report.error(
            "E_BAD_WHY_NOT",
            f"Invalid why_not_solved_already {why!r}; expected one of {list(VALID_WHY_NOT_SOLVED)}.",
            str(fals_path),
        )

    kill_conds = data.get("kill_conditions")
    if not isinstance(kill_conds, list) or len(kill_conds) == 0 or not all(isinstance(x, str) and x.strip() for x in kill_conds):
        report.error("E_NO_KILL_COND", "kill_conditions must be a non-empty list of concrete observable falsifiers.", str(fals_path))

    disconfirming = data.get("disconfirming_evidence")
    if not isinstance(disconfirming, list):
        report.error("E_BAD_DISCONF", "disconfirming_evidence must be a list.", str(fals_path))
        disconfirming = []
    else:
        for idx, entry in enumerate(disconfirming, start=1):
            eloc = f"{fals_path.name}:disconfirming_evidence[{idx}]"
            if not isinstance(entry, dict):
                report.error("E_DISCONF_TYPE", "Each disconfirming_evidence entry must be an object.", eloc)
                continue
            for req in ("claim", "source_ref", "impact"):
                if not isinstance(entry.get(req), str) or not entry[req].strip():
                    report.error("E_MISSING_FIELD", f"disconfirming_evidence entry missing '{req}'.", eloc)
            if entry.get("strength") not in VALID_STRENGTHS:
                report.error("E_BAD_STRENGTH", f"Invalid strength {entry.get('strength')!r}.", eloc)

    residuals = data.get("residual_anomalies")
    if not isinstance(residuals, list):
        report.error("E_BAD_RESIDUALS", "residual_anomalies must be a list.", str(fals_path))
        residuals = []

    blocked_unknowns = data.get("blocked_unknowns")
    if not isinstance(blocked_unknowns, list):
        report.error("E_BAD_UNKNOWNS", "blocked_unknowns must be a list.", str(fals_path))
        blocked_unknowns = []

    ev_records, _ = load_jsonl(evidence_path) if evidence_path.exists() else ([], [])
    all_ids = {str(r["id"]) for r in ev_records if isinstance(r.get("id"), str)}
    _, contradicted, unexplained = _check_id_partition(report, data, all_ids, fals_path.name)

    # Ensure every contradicted/unexplained ID is explicitly discussed in residual_anomalies
    residual_ids: set[str] = set()
    for r in residuals:
        if isinstance(r, dict) and isinstance(r.get("evidence_id"), str):
            residual_ids.add(r["evidence_id"])
    unaddressed = sorted((contradicted | unexplained) - residual_ids)
    if unaddressed:
        report.error(
            "E_UNADDRESSED_RESIDUALS",
            f"residual_anomalies must include an entry for every contradicted/unexplained ID; missing: {unaddressed}.",
            fals_path.name,
        )

    # Logical consistency checks
    if verdict == "survived" and why == "unidentified_hard_blocker":
        report.error(
            "E_VERDICT_BLOCKER_CONFLICT",
            "verdict cannot be 'survived' when why_not_solved_already is 'unidentified_hard_blocker'.",
            fals_path.name,
        )
    if verdict == "survived" and len(disconfirming) == 0:
        report.warn(
            "W_NO_DISCONF_FOUND",
            "verdict is 'survived' with zero disconfirming_evidence recorded; verify an honest disproof search ran.",
            fals_path.name,
        )
    if verdict == "refuted" and len(disconfirming) == 0 and len(contradicted) == 0:
        report.error(
            "E_UNSUPPORTED_REFUTATION",
            "verdict is 'refuted' without any disconfirming_evidence or contradicted_ids.",
            fals_path.name,
        )
    if verdict == "blocked_by_unknown" and len(blocked_unknowns) == 0:
        report.error(
            "E_EMPTY_BLOCKED",
            "verdict is 'blocked_by_unknown' but blocked_unknowns is empty.",
            fals_path.name,
        )

    return report
