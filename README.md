# problem-discovery-skills

A portable, zero-dependency implementation of an **anti-fixation problem-finding workflow** for humans collaborating with AI agents across **existing products (brownfield)** and **from-scratch ideation (greenfield)**.

Instead of relying on polite prompt instructions (*"don't solve it yet"*) inside a single shared chat thread—which routinely collapse under pre-training and RLHF priors toward over-helpfulness—this repository enforces epistemic discipline structurally:

1. **Portable Agent Skills (`.agents/skills/`):** Interactive human-owned stages (`friction-intake`, `probe-scaffolder`) and a thin orchestrator (`problem-discovery`) compatible with Claude Code (via `.claude/skills/` symlink), Codex CLI, OpenCode, and Pi.
2. **Process-Isolated Subprocess Runner (`bin/discover`):** Stages *only* allow-listed files into a fresh read-only temp directory (no `CLAUDE.md`, `AGENTS.md`, `01-anchor.md`, or `src/`) and sends static prompt templates from `prompts/` so parent LLMs cannot leak hypotheses into child sessions.
3. **Deterministic Linters & Stage 6 Gate (`discover lint`, `discover gate`):** Zero-LLM checks verifying exact disjoint `E-xxx` evidence ID partitioning, banning prescriptive/ranking keys, enforcing greenfield behavioral proof-of-pain (`cost_signal`), tracking SHA-256 locks on human-owned files, and verifying `06-brief.md` before unlocking implementation agents.

## Why This Exists
Grounded in Rachel Thomas's two December 2026 fast.ai essays (based on her NeurIPS Education Track 2026 invited keynote):
- *AI Undermines Decades of Research on Effective Problem Solving* — https://www.fast.ai/posts/2026-12-09-problem-finding/
- *AI Undermines Decades of Research on Human Happiness* — https://www.fast.ai/posts/2026-12-15-ai-miserable/

Full background research, provenance notes, and architecture rationale live in `docs/`.

## Requirements
- Python `>= 3.10` (standard library only; zero pip dependencies). Uses native `tomllib` on Python 3.11+ and a built-in subset parser on 3.10.
- Optional: one or more headless agent CLIs (`claude`, `codex`, `opencode`, or `pi`). Ships with an offline `mock` backend for testing the full pipeline without API calls.

## Quickstart

```bash
# 1. Run environment check and full self-test suite
./bin/discover doctor
./scripts/verify.sh

# 2. Initialize a new discovery workspace
./bin/discover init slow-onboarding --profile brownfield-product --tier 2

# 3. Inspect workspace state & run the mock pipeline end-to-end (after filling stubs)
./bin/discover status slow-onboarding

# 4. Install portable skills into another repository (with optional Claude Code symlink)
./bin/discover install-skills /path/to/your-repo --claude-symlink --dry-run
./bin/discover install-skills /path/to/your-repo --claude-symlink
```

To inspect validated worked examples immediately:

```bash
./bin/discover --discovery-dir examples gate brownfield-slow-onboarding --no-marker
./bin/discover --discovery-dir examples gate greenfield-local-receipts --no-marker
```

## Architecture at a Glance

```text
.agents/skills/        # Portable Agent Skills (friction-intake, probe-scaffolder, problem-discovery)
bin/discover           # Executable entrypoint (Python stdlib)
discover/              # Core package: config, schemas, linter, gate, staging, runners, workspace, doctor, cli
prompts/               # Static, versioned role contracts (never written dynamically by parent LLMs)
schemas/               # Reference JSON Schemas (Draft 2020-12) + config.example.toml
templates/             # Starter templates copied by `discover init`
adapters/              # brownfield-product vs. greenfield-market source profile guides & presets
shims/                 # Optional harness-specific thin shims for live-repo evidence-cartographer
docs/                  # Full research synthesis, workflow, threat model, harness matrix, and ADRs
examples/              # Two complete passing workspaces (brownfield & greenfield)
tests/                 # Unittest suite covering schemas, linting, staging isolation, gate, hooks, and examples
```

## Reading Guide for Agents Working on This Repo
Start with `AGENTS.md`, then read `docs/01-research-foundations.md`, `docs/03-architecture-and-isolation.md`, and `docs/06-design-decisions.md` before changing any role prompt, linter rule, or staging boundary.

## License
MIT
