"""Pluggable headless CLI backend adapters (claude, codex, opencode, pi, mock)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from .schemas import load_jsonl


def _extract_json_block(text: str) -> str:
    """Strip optional markdown code fences around JSON/JSONL model output."""
    stripped = text.strip()
    fence = re.match(r"^```(?:json|jsonl)?\s*\n(.*?)\n```$", stripped, re.DOTALL | re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return stripped


def _extract_pi_json_mode_text(raw: str) -> str:
    """If Pi outputs --mode json event lines, extract final assistant text."""
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return raw
    texts: list[str] = []
    parsed_any = False
    for ln in lines:
        try:
            evt = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if not isinstance(evt, dict):
            continue
        parsed_any = True
        if evt.get("type") == "text" and isinstance(evt.get("text"), str):
            texts.append(evt["text"])
        elif evt.get("type") == "message_end" and isinstance(evt.get("message"), dict):
            msg = evt["message"]
            content = msg.get("content")
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
                        texts.append(part["text"])
            elif isinstance(content, str):
                texts.append(content)
    if parsed_any and texts:
        return "\n".join(texts).strip()
    return raw


def build_argv(
    backend: str,
    cfg: dict[str, Any],
    role: str,
    model: str = "",
    extra_args: list[str] | None = None,
) -> list[str]:
    bcfg = cfg.get("backends", {}).get(backend)
    if not bcfg:
        raise ValueError(f"Unknown backend {backend!r}. Configured: {list(cfg.get('backends', {}).keys())}")
    if backend == "mock":
        return []

    binary = str(bcfg.get("bin", backend))
    template: list[str] = list(bcfg.get("argv", []))
    argv: list[str] = []
    for token in template:
        if token == "{bin}":
            argv.append(binary)
        elif token == "{model_flag}":
            if model:
                argv.extend(["--model", model])
        elif token == "{extra_args}":
            if extra_args:
                argv.extend(extra_args)
        else:
            argv.append(token)

    if backend == "claude":
        if bcfg.get("use_bare"):
            # Note: --bare skips CLAUDE.md/hooks/MCP, and requires ANTHROPIC_API_KEY (not claude.ai OAuth).
            argv.append("--bare")
        allowed = bcfg.get("allowed_tools", {}).get(role)
        if allowed:
            argv.extend(["--allowedTools", ",".join(allowed)])
    return argv


def _run_mock(role: str, stage_dir: Path, profile: str, frame_id: str | None) -> str:
    """Deterministic schema-valid offline mock for dry-testing the isolation/linting pipeline."""
    if role == "cartographer":
        rows = [
            {
                "id": "E-001",
                "epistemic_tag": "observed_log" if profile == "brownfield-product" else "external_issue",
                "source_ref": "mock://source-log-1",
                "source_date": "2026-12-01",
                "stakeholder_role": "operator",
                "raw_excerpt": "Mock observation: 42% of retries happen after timeout step 3.",
                "cost_signal": "2.5 hrs/week manual reconciliation",
                "agent_note": "Single unmerged mock record.",
            },
            {
                "id": "E-002",
                "epistemic_tag": "user_quote" if profile == "brownfield-product" else "web_secondary",
                "source_ref": "mock://ticket-104",
                "source_date": "2026-12-03",
                "stakeholder_role": "buyer",
                "raw_excerpt": "We export to a spreadsheet every Friday because the status column disagrees with billing.",
                "cost_signal": "Weekly spreadsheet workaround (~45 min/week)",
                "agent_note": "Exact stakeholder wording preserved.",
            },
            {
                "id": "E-003",
                "epistemic_tag": "code_workaround" if profile == "brownfield-product" else "job_posting",
                "source_ref": "mock://repo/jobs/sync.py:88",
                "source_date": "2026-12-05",
                "stakeholder_role": "maintainer",
                "raw_excerpt": "SLEEP_BEFORE_RECONCILE = 15  # avoids stale replica read",
                "cost_signal": "15s artificial delay per batch",
                "agent_note": "Workaround comment observed verbatim.",
            },
        ]
        return "\n".join(json.dumps(r) for r in rows) + "\n"

    ev_records, _ = load_jsonl(stage_dir / "02-evidence.jsonl")
    all_ids = [str(r["id"]) for r in ev_records if isinstance(r.get("id"), str)]

    if role == "blind-framer":
        split = max(1, len(all_ids) // 2)
        obj = {
            "generated_by": "mock",
            "frames": [
                {
                    "id": "B1",
                    "title": "Upstream clock/consistency lag rather than UI confusion",
                    "causal_mechanism": "Operators retry and export spreadsheets because downstream views read a stale state replica, not because instructions are unclear.",
                    "mechanism_type": "missing_feedback_loop",
                    "inverts_obvious": True,
                    "affected_stakeholders": ["operator", "maintainer"],
                    "who_benefits_if_true": "Teams maintaining async jobs",
                    "who_loses_if_true": "Owners of current eventual-consistency shortcuts",
                    "predictions": ["Retries correlate with replica lag spikes rather than first-time users."],
                    "explained_ids": all_ids[:split],
                    "contradicted_ids": [],
                    "unexplained_ids": all_ids[split:],
                },
                {
                    "id": "B2",
                    "title": "Excess confirmation steps triggering retry storms",
                    "causal_mechanism": "Removing intermediate states rather than adding diagnostics would cut retries because operators distrust silent transitions.",
                    "mechanism_type": "excess_rather_than_scarcity",
                    "inverts_obvious": True,
                    "affected_stakeholders": ["operator", "buyer"],
                    "who_benefits_if_true": "End operators needing predictable completion",
                    "who_loses_if_true": "Audit teams assuming every transition needs a manual check",
                    "predictions": ["Accounts with fewer intermediate states show lower retry rates."],
                    "explained_ids": all_ids[split:],
                    "contradicted_ids": [],
                    "unexplained_ids": all_ids[:split],
                },
                {
                    "id": "B3",
                    "title": "Reporting mismatch between billing and operational ledgers",
                    "causal_mechanism": "Two distinct sources of truth define completion differently, producing Friday spreadsheet reconciliation.",
                    "mechanism_type": "information_asymmetry",
                    "inverts_obvious": False,
                    "affected_stakeholders": ["buyer", "operator"],
                    "who_benefits_if_true": "Finance and ops teams sharing one ledger",
                    "who_loses_if_true": "Separate teams guarding local definitions",
                    "predictions": ["Spreadsheets disappear only for accounts using one ledger definition."],
                    "explained_ids": all_ids,
                    "contradicted_ids": [],
                    "unexplained_ids": [],
                },
            ],
        }
        return json.dumps(obj, indent=2) + "\n"

    if role == "falsifier":
        fid = frame_id or "B1"
        obj = {
            "frame_id": fid,
            "generated_by": "mock",
            "verdict": "blocked_by_unknown",
            "why_not_solved_already": "overlooked_niche",
            "kill_conditions": [
                "If retry timestamps show zero correlation with upstream lag or billing cutoffs, refute this frame."
            ],
            "disconfirming_evidence": [],
            "explained_ids": all_ids[:1] if all_ids else [],
            "contradicted_ids": [],
            "unexplained_ids": all_ids[1:] if len(all_ids) > 1 else [],
            "residual_anomalies": [
                {
                    "evidence_id": eid,
                    "note": "Mock placeholder — real falsifier must evaluate whether this anomaly contradicts the frame.",
                }
                for eid in (all_ids[1:] if len(all_ids) > 1 else [])
            ],
            "blocked_unknowns": [
                "Mock run did not query live logs or external primary sources."
            ],
        }
        return json.dumps(obj, indent=2) + "\n"

    raise ValueError(f"Unsupported mock role: {role}")


def invoke_backend(
    backend: str,
    cfg: dict[str, Any],
    role: str,
    stage_dir: Path,
    prompt: str,
    profile: str,
    frame_id: str | None = None,
    model: str = "",
    extra_args: list[str] | None = None,
    dry_run: bool = False,
) -> tuple[str, dict[str, Any]]:
    argv = build_argv(backend, cfg, role, model=model, extra_args=extra_args)
    timeout = int(cfg.get("timeout_seconds", 300))

    meta: dict[str, Any] = {
        "backend": backend,
        "role": role,
        "frame_id": frame_id,
        "argv": argv,
        "cwd": str(stage_dir),
        "dry_run": dry_run,
    }

    if dry_run:
        return "", meta

    if backend == "mock":
        return _run_mock(role, stage_dir, profile, frame_id), meta

    env = os.environ.copy()
    # Signal to downstream harnesses that they are inside an isolated discovery stage.
    env["DISCOVER_ISOLATED_STAGE"] = "1"
    env["DISCOVER_ROLE"] = role

    proc = subprocess.run(
        argv,
        input=prompt,
        text=True,
        capture_output=True,
        cwd=str(stage_dir),
        env=env,
        timeout=timeout,
        check=False,
    )
    meta["returncode"] = proc.returncode
    if proc.returncode != 0:
        raise RuntimeError(
            f"Backend '{backend}' failed (exit {proc.returncode}).\n"
            f"STDERR: {proc.stderr.strip()[:2000]}"
        )

    out = proc.stdout
    if backend == "pi":
        out = _extract_pi_json_mode_text(out)
    return _extract_json_block(out), meta
