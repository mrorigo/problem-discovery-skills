"""Schema constants, frontmatter parsing, and structural validation helpers."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EVIDENCE_ID_RE = re.compile(r"^E-\d{3,}$")
FRAME_ID_RE = re.compile(r"^[HB]\d+$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

VALID_PROFILES = ("brownfield-product", "greenfield-market")
VALID_TIERS = (1, 2, 3)

VALID_EPISTEMIC_TAGS = (
    "observed_log",
    "user_quote",
    "code_workaround",
    "billing_or_ops_cost",
    "support_ticket",
    "missing_instrumentation",
    "external_issue",
    "job_posting",
    "regulatory_or_pricing_shift",
    "web_secondary",
)

VALID_MECHANISM_TYPES = (
    "incentive_misalignment",
    "missing_feedback_loop",
    "information_asymmetry",
    "physical_or_compute_bottleneck",
    "coordination_cost",
    "regulatory_or_policy_constraint",
    "inverted_cause_inhibition",
    "excess_rather_than_scarcity",
    "workflow_mismatch",
    "measurement_artifact",
    "other",
)

VALID_VERDICTS = ("survived", "refuted", "blocked_by_unknown")

VALID_WHY_NOT_SOLVED = (
    "constraint_recently_shifted",
    "incumbent_incentive_misalignment",
    "overlooked_niche",
    "unidentified_hard_blocker",
    "not_applicable_refuted",
)

VALID_STRENGTHS = ("strong", "moderate", "weak")

REQUIRED_BRIEF_SECTIONS = (
    "Problem Statement & Mechanism",
    "Human Owner & Current Cost",
    "Excluded Constraints (Non-Goals)",
    "Success Test",
    "Kill Criterion & Reopen Trigger",
    "Outsource-to-Understanding Split",
    "Residual Anomalies & Accepted Uncertainties",
)

PLACEHOLDER_MARKERS = (
    "<!-- TEMPLATE:REPLACE -->",
    "[REPLACE:",
    "REPLACE_ME",
)

DISALLOWED_SIGNERS = {
    "",
    "ai",
    "llm",
    "assistant",
    "agent",
    "claude",
    "codex",
    "opencode",
    "pi",
    "gemini",
    "gpt",
    "todo",
    "tbd",
    "placeholder",
    "your name",
}


@dataclass
class Issue:
    severity: str  # "error" | "warning"
    code: str
    message: str
    location: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "location": self.location,
        }


@dataclass
class Report:
    artifact: str
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def error(self, code: str, message: str, location: str = "") -> None:
        self.issues.append(Issue("error", code, message, location))

    def warn(self, code: str, message: str, location: str = "") -> None:
        self.issues.append(Issue("warning", code, message, location))

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact": self.artifact,
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [i.to_dict() for i in self.issues],
        }


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse minimal YAML-like frontmatter delimited by --- lines."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    meta: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i].rstrip()
        i += 1
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if ":" not in raw:
            continue
        k, v = raw.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v == "":
            # Might be a YAML list
            items: list[str] = []
            while i < len(fm_lines) and fm_lines[i].lstrip().startswith("- "):
                items.append(fm_lines[i].lstrip()[2:].strip().strip('"').strip("'"))
                i += 1
            meta[k] = items
        elif v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            meta[k] = [p.strip().strip('"').strip("'") for p in inner.split(",") if p.strip()] if inner else []
        elif v.lower() in ("true", "false"):
            meta[k] = v.lower() == "true"
        elif re.fullmatch(r"-?\d+", v):
            meta[k] = int(v)
        else:
            meta[k] = v.strip('"').strip("'")
    return meta, body


def parse_markdown_sections(body: str) -> dict[str, str]:
    """Split markdown body by level-2 (## ) headings."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def parse_human_frames(text: str) -> list[dict[str, str]]:
    """Extract frames declared in 03-frames/human-frames.md using '## Frame H1: Title' headings."""
    _, body = parse_frontmatter(text)
    header_re = re.compile(r"^##\s+Frame\s+(H\d+)\s*[:\-–]\s*(.+?)\s*$")
    frames: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    buf: list[str] = []
    for line in body.splitlines():
        m = header_re.match(line)
        if m:
            if current is not None:
                current["body"] = "\n".join(buf).strip()
                frames.append(current)
            current = {"id": m.group(1), "title": m.group(2)}
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        current["body"] = "\n".join(buf).strip()
        frames.append(current)
    return frames


def load_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[Issue]]:
    issues: list[Issue] = []
    records: list[dict[str, Any]] = []
    text = path.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            issues.append(Issue("error", "E_JSONL_PARSE", f"Invalid JSON: {exc}", f"{path.name}:{lineno}"))
            continue
        if not isinstance(obj, dict):
            issues.append(Issue("error", "E_JSONL_TYPE", "Each line must be a JSON object.", f"{path.name}:{lineno}"))
            continue
        records.append(obj)
    return records, issues


def load_evidence_ids(evidence_path: Path) -> set[str]:
    if not evidence_path.exists():
        return set()
    records, _ = load_jsonl(evidence_path)
    return {str(r["id"]) for r in records if isinstance(r.get("id"), str)}
