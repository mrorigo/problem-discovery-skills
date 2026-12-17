# Optional Harness-Specific Shims

Use the staged subprocess runner (`discover run`) for **`blind-framer`** and **`frame-falsifier`**, because those roles only need `02-evidence.jsonl` (plus search for falsifier) and gain the strongest blindness and cross-model diversity from OS-level staging.

These optional shims exist mainly for **`evidence-cartographer`** when crawling a large live repository where copying the repo into `/tmp/` is inconvenient:
- **OpenCode:** Strongest native per-agent deny globs on `read`/`edit`/`shell`/`skill`.
- **Claude Code:** Subagent definition + `PreToolUse` hook (`block_anchor_read.py`) blocking reads of `01-anchor.md` / `human-frames.md`.
- **Codex CLI:** Subagent TOML (`sandbox_mode = "read-only"`), noting weak native path-level denials (AGENTS.md still loads).
- **Pi:** No built-in subagents in core; use `discover run` (`pi --mode json -p --no-session`) or community extensions like `pi-sub-agent`.
