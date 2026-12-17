# 05 — Practical Harness Matrix (Late-2026 Reference)

> **Version drift notice:** CLI flags, permission schemas, and config paths evolve rapidly across coding-agent releases. The flags below reflect practical late-2026 defaults documented for this repository's design. Every backend command template in `discover/config.py` is configurable in `.discovery/config.toml` so you can adapt flags without changing code. Run `./bin/discover doctor` and `discover run <role> <slug> --dry-run` after upgrading a harness.

## Comparison Across 4 Target Harnesses

| Harness | Portable Skills (`SKILL.md`) | Native Subagents | Native Path-Level Blindness | Headless Subprocess Command |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude/skills/` (symlink to `.agents/skills/`). Supports `context: fork` (inherits/snapshots parent context). | `.claude/agents/*.md` (`tools`, `disallowedTools`, `model`, `skills`) | **Partial.** Fresh context window, but subagents still see repo files & `CLAUDE.md` unless blocked via `PreToolUse` hook (`shims/claude/hooks/block_anchor_read.py`) or `--bare`. | `claude -p --output-format text --permission-mode dontAsk` |
| **Codex CLI** | `.agents/skills/` natively | `.codex/agents/*.toml` (`name`, `developer_instructions`, `sandbox_mode`) | **Weak natively.** `sandbox_mode` is coarse (`read-only` / `workspace-write`) and `AGENTS.md` still auto-loads. | `codex exec --sandbox read-only -` |
| **OpenCode** | `.opencode/skills/` and `.agents/skills/` | `.opencode/agents/*.md` or `opencode.jsonc` (`mode: subagent`) | **Strongest natively.** Ordered per-agent permission globs across `read`, `edit`, `bash`, `skill`, `task`. | `opencode run` |
| **Pi (`pi-coding-agent`)** | `.agents/skills/` natively (`/skill:name`) | **None in core by design.** Optional packages like `pi-sub-agent` add `.pi/agents/*.md`. | **Process-based.** Core has no interactive permission prompts; extensions like `pi-sub-agent` support `projectContext: false` and `skills: false`. | `pi --mode json -p --no-session` |

## Practical Gotchas

1. **Claude Code `--bare` vs. OAuth subscriptions:**
   `claude -p --bare` provides the cleanest isolation (skips `CLAUDE.md`, hooks, auto-memory, MCP), *but* as of late 2026 `--bare` ignores claude.ai OAuth subscriptions and requires `ANTHROPIC_API_KEY`. Default config keeps `use_bare = false` and relies on running inside an isolated `/tmp/` working directory (so no project `CLAUDE.md` is found) plus `--permission-mode dontAsk` and `--allowedTools`. Set `use_bare = true` in `.discovery/config.toml` if you use API-key billing.
2. **OpenCode non-interactive `ask` hangs:**
   If an OpenCode agent config hits an `ask` permission rule under `opencode run`, it may cancel or hang waiting for input. Configure a dedicated headless agent profile with explicit `allow`/`deny` rules (no `question` tool).
3. **Pi JSON event stream extraction:**
   `discover/runners.py` includes `_extract_pi_json_mode_text()` to extract assistant text lines from `pi --mode json` event output while gracefully falling back to plain text if the output format changes.
4. **Cross-model falsification:**
   Because `.discovery/config.toml` routes backends per role, you can run your interactive authoring session in one model family (e.g., Claude Code or OpenCode), run `blind-framer` in a second family (e.g., Codex CLI), and run `falsifier` in a third (via Pi). Shared priors across one model family are real; heterogeneous routing lowers correlated confirmation bias.
