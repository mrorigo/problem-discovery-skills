"""Environment diagnostics for headless CLIs, auth hints, and skill installation."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Any


def run_doctor(cfg: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    backends = {}
    for name, bcfg in cfg.get("backends", {}).items():
        if name == "mock":
            backends[name] = {"available": True, "path": "internal"}
            continue
        binary = str(bcfg.get("bin", name))
        resolved = shutil.which(binary)
        entry: dict[str, Any] = {"available": resolved is not None, "path": resolved}
        if name == "claude" and bcfg.get("use_bare") and not os.environ.get("ANTHROPIC_API_KEY"):
            entry["warning"] = "use_bare=true skips claude.ai OAuth subscriptions; set ANTHROPIC_API_KEY or set use_bare=false."
        backends[name] = entry

    skills_dir = repo_root / ".agents" / "skills"
    skills = sorted(p.name for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").exists()) if skills_dir.exists() else []

    return {
        "python": sys.version.split()[0],
        "repo_root": str(repo_root),
        "default_backend": cfg.get("default_backend"),
        "backends": backends,
        "skills_found": skills,
        "api_keys_present": {
            "ANTHROPIC_API_KEY": bool(os.environ.get("ANTHROPIC_API_KEY")),
            "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
            "OPENROUTER_API_KEY": bool(os.environ.get("OPENROUTER_API_KEY")),
        },
    }
