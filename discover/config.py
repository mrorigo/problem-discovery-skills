"""Configuration loading with Python 3.11+ tomllib and a zero-dep 3.10 fallback."""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

try:
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:  # Python 3.10
    tomllib = None


DEFAULT_CONFIG: dict[str, Any] = {
    "default_backend": "mock",
    "default_profile": "brownfield-product",
    "default_tier": 2,
    "timeout_seconds": 300,
    "roles": {
        "cartographer": {"backend": "", "model": "", "extra_args": []},
        "blind-framer": {"backend": "", "model": "", "extra_args": []},
        "falsifier": {"backend": "", "model": "", "extra_args": []},
    },
    "backends": {
        "claude": {
            "bin": "claude",
            "argv": [
                "{bin}",
                "-p",
                "--output-format",
                "text",
                "--permission-mode",
                "dontAsk",
                "{model_flag}",
                "{extra_args}",
            ],
            "prompt_via": "stdin",
            "use_bare": False,
            "allowed_tools": {
                "cartographer": ["Read", "Grep", "Glob", "WebSearch", "WebFetch"],
                "blind-framer": ["Read"],
                "falsifier": ["Read", "WebSearch", "WebFetch"],
            },
        },
        "codex": {
            "bin": "codex",
            "argv": [
                "{bin}",
                "exec",
                "--sandbox",
                "read-only",
                "{model_flag}",
                "{extra_args}",
                "-",
            ],
            "prompt_via": "stdin",
        },
        "opencode": {
            "bin": "opencode",
            "argv": [
                "{bin}",
                "run",
                "{model_flag}",
                "{extra_args}",
            ],
            "prompt_via": "stdin",
        },
        "pi": {
            "bin": "pi",
            "argv": [
                "{bin}",
                "--mode",
                "json",
                "-p",
                "--no-session",
                "{model_flag}",
                "{extra_args}",
            ],
            "prompt_via": "stdin",
        },
        "mock": {
            "bin": "internal-mock",
            "argv": [],
            "prompt_via": "internal",
        },
    },
}


def _strip_comment(line: str) -> str:
    """Strip # comments outside single/double quotes."""
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_quote == '"':
            escaped = True
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None:
            return line[:idx].rstrip()
    return line.rstrip()


def _parse_toml_value(raw: str) -> Any:
    raw = raw.strip()
    if raw == "true":
        return True
    if raw == "false":
        return False
    if raw.startswith('"') and raw.endswith('"'):
        return ast.literal_eval(raw)
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        items: list[str] = []
        buf: list[str] = []
        in_quote: str | None = None
        depth = 0
        for ch in inner:
            if ch in ('"', "'") and in_quote is None:
                in_quote = ch
                buf.append(ch)
            elif ch == in_quote:
                in_quote = None
                buf.append(ch)
            elif ch == "[" and in_quote is None:
                depth += 1
                buf.append(ch)
            elif ch == "]" and in_quote is None:
                depth -= 1
                buf.append(ch)
            elif ch == "," and in_quote is None and depth == 0:
                item = "".join(buf).strip()
                if item:
                    items.append(item)
                buf = []
            else:
                buf.append(ch)
        tail = "".join(buf).strip()
        if tail:
            items.append(tail)
        return [_parse_toml_value(item) for item in items]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if re.fullmatch(r"-?\d+\.\d+", raw):
        return float(raw)
    raise ValueError(f"Unsupported TOML value in Python 3.10 fallback parser: {raw!r}")


def _parse_toml_fallback(text: str) -> dict[str, Any]:
    """Minimal TOML parser for flat/nested [table] configs with single-line or simple multiline arrays."""
    data: dict[str, Any] = {}
    current = data
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = _strip_comment(lines[i]).strip()
        i += 1
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            table_path = [part.strip().strip('"').strip("'") for part in line[1:-1].split(".")]
            node = data
            for part in table_path:
                nxt = node.get(part)
                if not isinstance(nxt, dict):
                    nxt = {}
                    node[part] = nxt
                node = nxt
            current = node
            continue
        if "=" not in line:
            raise ValueError(f"Invalid TOML line: {line!r}")
        key, val = line.split("=", 1)
        key = key.strip().strip('"').strip("'")
        val = val.strip()
        # Support multi-line arrays
        if val.startswith("[") and not val.endswith("]"):
            parts = [val]
            while i < len(lines):
                nxt_line = _strip_comment(lines[i]).strip()
                i += 1
                if not nxt_line:
                    continue
                parts.append(nxt_line)
                if nxt_line.endswith("]"):
                    break
            val = " ".join(parts)
        current[key] = _parse_toml_value(val)
    return data


def load_toml_text(text: str) -> dict[str, Any]:
    if tomllib is not None:
        return tomllib.loads(text)
    return _parse_toml_fallback(text)


def load_toml_file(path: Path) -> dict[str, Any]:
    return load_toml_text(path.read_text(encoding="utf-8"))


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for k, v in base.items():
        merged[k] = _deep_merge(v, {}) if isinstance(v, dict) else (list(v) if isinstance(v, list) else v)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = v
    return merged


def load_config(config_path: Path | None = None, discovery_root: Path | None = None) -> dict[str, Any]:
    cfg = _deep_merge(DEFAULT_CONFIG, {})
    candidates: list[Path] = []
    if discovery_root is not None:
        candidates.append(discovery_root / "config.toml")
    if config_path is not None:
        candidates.append(config_path)
    for path in candidates:
        if path.exists():
            cfg = _deep_merge(cfg, load_toml_file(path))
    return cfg


def resolve_role_backend(cfg: dict[str, Any], role: str, cli_backend: str | None = None) -> tuple[str, str, list[str]]:
    role_cfg = cfg.get("roles", {}).get(role, {})
    backend = cli_backend or role_cfg.get("backend") or cfg.get("default_backend", "mock")
    model = str(role_cfg.get("model") or "")
    extra_args = list(role_cfg.get("extra_args") or [])
    return backend, model, extra_args
