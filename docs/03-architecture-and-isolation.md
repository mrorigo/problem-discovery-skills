# 03 — Hybrid Architecture & Epistemic Isolation Threat Model

## Why Pure Skills Fail — and Pure Native Subagents Also Fail

1. **Pure inline Agent Skills (`SKILL.md` only):** Share the parent conversation window. Even if you invoke `/skill:blind-framer`, the model still sees every earlier hypothesis, user sigh, and `01-anchor.md` snippet in context. Prompt overrides cannot reliably suppress pre-training gravity.
2. **Pure native subagents:**
   - **Fragmented config formats:** Claude Code (`.claude/agents/*.md`), Codex CLI (`.codex/agents/*.toml`), OpenCode (`.opencode/agents/*.md` or `opencode.jsonc`), and Pi (no core subagents).
   - **Parent prompt leakage:** In native delegation, the **parent LLM writes the child's task prompt**. It routinely summarizes the user's favorite theory into the child's task string, re-introducing design fixation across a "fresh" context window.
   - **Filesystem leakage:** Unless explicitly blocked by path-level permissions or hooks, a child agent in the repo root can still `Read` `01-anchor.md`, read `AGENTS.md`/`CLAUDE.md`, or inspect `src/` (causing brownfield architecture lock-in).

## The Hybrid Design Implemented Here

- **Agent Skills (`.agents/skills/`)** handle interactive human-facing stages (`friction-intake`, `probe-scaffolder`) and the thin orchestrator (`problem-discovery`).
- **Deterministic Runner (`discover/staging.py` + `discover/runners.py`)** runs `cartographer`, `blind-framer`, and `falsifier` as **OS-level subprocesses** inside fresh temporary directories (`tempfile.mkdtemp(prefix=f"discover-{role}-")`).
- **Zero-LLM Gate (`discover/gate.py` + `discover/linter.py`)** validates outputs *inside the staging directory* before copying accepted artifacts back into `.discovery/<slug>/`.

## Threat Model & Mitigations

| Threat | Mechanism | Concrete Mitigation in Repo |
| :--- | :--- | :--- |
| **Parent prompt leakage** | Parent summarizes user theory into child delegation prompt | `build_static_prompt()` reads fixed versioned markdown from `prompts/*.md`; zero freeform parent input accepted |
| **Anchor / frame cross-read** | Child reads `01-anchor.md`, `human-frames.md`, or sibling frames | `stage_role_workspace()` copies only allow-listed files, marks them read-only (`chmod`), rejects any file in `FORBIDDEN_FILENAMES`, and scans `stage_dir` post-copy |
| **Project instruction leak** | Harness auto-loads `CLAUDE.md` or `AGENTS.md` from repo root | Subprocess `cwd` is the empty `/tmp/discover-*` staging dir; `CLAUDE.md` and `AGENTS.md` are explicitly forbidden |
| **Brownfield architecture lock-in** | `blind-framer` inspects DB schema / React components | `blind-framer` staging allows strictly `02-evidence.jsonl` + `schema.json` — zero repo source files |
| **Post-hoc human frame editing** | Agent output viewed first, then user drafts "human frames" | `discover run blind-framer` refuses to start unless `03-frames/human-frames.md` passes `check_human_frames()`, and records its SHA-256 hash in `.state.json` |
| **Silently dropped outliers** | LLM builds a clean story by omitting inconvenient evidence | `_check_id_partition()` enforces pairwise-disjoint exact equality: `explained ∪ contradicted ∪ unexplained == all E-xxx IDs` |
| **Over-helpful prescriptive drift** | Agent appends "Recommendations" or "Next Steps" | Banned key walk (`_walk_keys`), regex check on `agent_note` and `causal_mechanism`, and markdown header check on `raw_excerpt` |
| **Malformed/unverified gate pass** | Downstream coding agent trusts an unsigned draft brief | `discover gate` verifies `status: signed`, non-AI `signed_by`, all 7 required sections, surviving ledger verdicts, Tier 3 probe bounce-back, and writes/removes `GATE_PASSED` |

## Known Gaps (Honest Assessment)
- **Live-repo cartography:** Copying a huge repo into `/tmp/` is impractical. Either pass targeted `--source-file` slices to `discover run cartographer`, or use the optional read-only shims in `shims/` (OpenCode `opencode.jsonc` deny globs or Claude Code `PreToolUse` hook `block_anchor_read.py`).
- **Sandbox network/tool restrictions:** When running headless CLIs (`pi`, `codex`, `claude`, `opencode`) outside `mock`, process `cwd` stops accidental discovery of repo files, *not* deliberate traversal outside `cwd` via absolute paths unless the underlying harness sandbox/tool-allowlist restricts it (e.g., OpenCode deny globs, Codex `--sandbox read-only`, Claude `--allowedTools Read`).
