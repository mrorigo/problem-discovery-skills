# 06 — Architecture Decision Records (ADRs)

## ADR-001: Hybrid Skills + Staged Subprocess Runner (vs. Pure Skills or Pure Subagents)
- **Context:** Inline skills leak conversation context; pure native subagents are non-portable across Claude/Codex/OpenCode/Pi and suffer from parent-LLM prompt leakage.
- **Decision:** Keep interactive human-facing stages (`friction-intake`, `probe-scaffolder`) and orchestration (`problem-discovery`) as portable Agent Skills, and run `cartographer`, `blind-framer`, and `falsifier` via `discover run` in staged temp directories with static prompts.
- **Consequence:** Slight extra ceremony (CLI calls and temp dirs) in exchange for real epistemic blindness, portability, and cross-model routing.

## ADR-002: File-Based State in `.discovery/<slug>/` Using Markdown + JSONL
- **Context:** Need durable, Git-diffable, human-inspectable state without running a daemon or external vector DB.
- **Decision:** Human narrative/decision artifacts live in Markdown (`01-anchor.md`, `human-frames.md`, `05-probes/*.md`, `06-brief.md`); structured records live in append-friendly JSONL (`02-evidence.jsonl`) and JSON (`blind-frames.json`, `frame-*.json`).
- **Consequence:** Works offline, diffs cleanly in PRs, and lets humans inspect raw observations directly in any editor.

## ADR-003: Exact Disjoint Evidence ID Partitioning (`explained ∪ contradicted ∪ unexplained`)
- **Context:** LLMs systematically smooth over inconvenient outliers when summarizing or arguing for a hypothesis.
- **Decision:** Every blind frame and falsification ledger must classify every single `E-xxx` ID into exactly one of the three arrays, verified deterministically before acceptance.
- **Consequence:** Higher rejection rate on sloppy model outputs, forcing retries or explicit acknowledgment of contradictions.

## ADR-004: Zero-Dependency Python 3.10+ Stdlib Runner (Future Single-Binary Port Path)
- **Context:** Users across Claude/Codex/OpenCode/Pi want to unzip and run immediately without installing npm packages, pip dependencies, or compiling toolchains.
- **Decision:** Implement v0.1 in Python `>= 3.10` standard library only (with a lightweight TOML fallback parser for 3.10 and native `tomllib` on 3.11+).
- **Future evolution:** The schemas (`schemas/*.json`), static prompts (`prompts/*.md`), and CLI contract are intentionally language-agnostic. Porting the runner to a single-binary Rust crate (`clap` + `serde_json` + `toml` + `sha2`) or Bun binary later requires zero changes to `.agents/skills/` or `.discovery/` workspaces.

## ADR-005: Separate Human-Authored Brief + Non-LLM `definition-gate`
- **Context:** Part 2 of the fast.ai series argues that outsourcing synthesis erodes understanding, and agents routinely sneak unrequested requirements (phantom constraints) into implementation.
- **Decision:** `definition-gate` contains zero LLM calls, refuses AI/placeholder `signed_by` values, requires `## Excluded Constraints (Non-Goals)` and `## Outsource-to-Understanding Split`, checks falsification verdicts, and enforces Tier 3 probe bounce-back reviews.

## ADR-006: Depth Tiers 1–3 Instead of Mandatory Full Ceremony
- **Context:** Turning every minor bug fix into a multi-day research ritual causes engineers to abandon the workflow entirely.
- **Decision:** Gate rigor by `tier` (1 = quick sanity check, 2 = feature/workflow reframe, 3 = greenfield/high-stakes with mandatory real-world probe).
