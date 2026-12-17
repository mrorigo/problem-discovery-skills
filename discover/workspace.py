"""Workspace management for .discovery/<slug>/, SHA-256 human-anchor tracking, and artifacts."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .schemas import VALID_PROFILES, VALID_TIERS


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def workspace_dir(discovery_root: Path, slug: str) -> Path:
    return discovery_root / slug


def state_path(ws: Path) -> Path:
    return ws / ".state.json"


def load_state(ws: Path) -> dict[str, Any]:
    sp = state_path(ws)
    if not sp.exists():
        return {}
    return json.loads(sp.read_text(encoding="utf-8"))


def save_state(ws: Path, state: dict[str, Any]) -> None:
    sp = state_path(ws)
    tmp = sp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(sp)


def init_workspace(
    discovery_root: Path,
    slug: str,
    templates_dir: Path,
    profile: str = "brownfield-product",
    tier: int = 2,
    force: bool = False,
) -> Path:
    if profile not in VALID_PROFILES:
        raise ValueError(f"Invalid profile {profile!r}; expected one of {VALID_PROFILES}.")
    if tier not in VALID_TIERS:
        raise ValueError(f"Invalid tier {tier!r}; expected one of {VALID_TIERS}.")

    ws = workspace_dir(discovery_root, slug)
    if ws.exists() and not force:
        raise FileExistsError(f"Workspace already exists: {ws} (pass --force to overwrite templates).")

    (ws / "03-frames").mkdir(parents=True, exist_ok=True)
    (ws / "04-falsification").mkdir(parents=True, exist_ok=True)
    (ws / "05-probes").mkdir(parents=True, exist_ok=True)

    today = utc_now_iso()[:10]
    replacements = {
        "{{SLUG}}": slug,
        "{{PROFILE}}": profile,
        "{{TIER}}": str(tier),
        "{{DATE}}": today,
    }

    def copy_template(src_name: str, dest_rel: str) -> None:
        dest = ws / dest_rel
        if dest.exists() and not force:
            return
        text = (templates_dir / src_name).read_text(encoding="utf-8")
        for k, v in replacements.items():
            text = text.replace(k, v)
        dest.write_text(text, encoding="utf-8")

    copy_template("01-anchor.md", "01-anchor.md")
    copy_template("03-human-frames.md", "03-frames/human-frames.md")
    copy_template("05-probe-bounce.md", "05-probes/probe-01-bounce.md")
    copy_template("06-brief.md", "06-brief.md")

    ev_path = ws / "02-evidence.jsonl"
    if not ev_path.exists() or force:
        ev_path.write_text("", encoding="utf-8")

    # Seed root .discovery/config.toml once if absent
    root_cfg = discovery_root / "config.toml"
    if not root_cfg.exists():
        root_cfg.parent.mkdir(parents=True, exist_ok=True)
        root_cfg.write_text((templates_dir / "config.toml").read_text(encoding="utf-8"), encoding="utf-8")

    state = {
        "slug": slug,
        "profile": profile,
        "tier": tier,
        "created_at": utc_now_iso(),
        "hashes": {},
        "events": [{"ts": utc_now_iso(), "event": "init", "profile": profile, "tier": tier}],
    }
    save_state(ws, state)
    return ws


def record_event(ws: Path, event: str, **details: Any) -> None:
    state = load_state(ws)
    events = state.setdefault("events", [])
    entry = {"ts": utc_now_iso(), "event": event}
    entry.update(details)
    events.append(entry)
    save_state(ws, state)


def lock_human_file(ws: Path, rel_path: str, label: str, allow_update: bool = False) -> str:
    """Record SHA-256 of a human-written file; fail if changed unexpectedly."""
    path = ws / rel_path
    digest = sha256_file(path)
    state = load_state(ws)
    hashes = state.setdefault("hashes", {})
    prev = hashes.get(label)
    if prev and prev != digest and not allow_update:
        raise ValueError(
            f"Human-owned file '{rel_path}' changed since it was locked "
            f"(expected {prev[:12]}..., got {digest[:12]}...). "
            "Pass --allow-anchor-update if you intentionally edited it as the human owner."
        )
    hashes[label] = digest
    if not prev or allow_update:
        state.setdefault("events", []).append(
            {"ts": utc_now_iso(), "event": f"lock_{label}", "sha256": digest, "updated": bool(prev)}
        )
    save_state(ws, state)
    return digest
