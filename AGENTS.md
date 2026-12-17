# AGENTS.md — Working on `problem-discovery-skills`

Read this before modifying prompts, linters, staging rules, or skills.

## Core Design Invariants (Do Not Break)
1. **Zero runtime dependencies.** Everything inside `discover/` must run on Python `>= 3.10` using only the standard library (including the 3.10 TOML fallback in `discover/config.py`).
2. **Never weaken epistemic isolation.**
   - `cartographer` must never receive `01-anchor.md`, `human-frames.md`, `06-brief.md`, `.state.json`, or `config.toml`.
   - `blind-framer` must receive **only** `02-evidence.jsonl` and `schema.json`—never `01-anchor.md`, human frames, or implementation source code.
   - `falsifier` must receive **only** `02-evidence.jsonl`, `schema.json`, and **one** extracted target frame (`frame.json`)—never sibling frames or `01-anchor.md`.
   - Temp staging directories must never contain `CLAUDE.md` or `AGENTS.md`.
3. **Never let parent LLMs author child task prompts dynamically.** Keep `prompts/*.md` static and versioned on disk.
4. **Preserve human authorship locks.** Do not make any skill or CLI command auto-populate `01-anchor.md`, `03-frames/human-frames.md`, or `06-brief.md` on the human's behalf.
5. **Exact disjoint `E-xxx` partitioning.** Every frame and falsification ledger must classify every evidence ID into exactly one of `explained_ids`, `contradicted_ids`, or `unexplained_ids`. Never relax this to "optional" or "top N".
6. **Intellectual honesty in docs.** Keep clear boundaries between quotes/studies confirmed directly in the two December 2026 fast.ai essays vs. supplemental academic literature or late-2026 harness CLI defaults. Do not fabricate citations, benchmark numbers, or quotes.

## Verification
Before finishing any edit, run:
```bash
./scripts/verify.sh
```
That executes the unit test suite (`python3 -m unittest discover -s tests -v`), validates both JSON Schemas parse cleanly, and runs `discover gate` against both worked examples in `examples/`.

## Background Context
- `docs/01-research-foundations.md` — Source essays, studies, quotes, and provenance caveats
- `docs/02-workflow-design.md` — 6-stage co-evolution workflow & depth tiers
- `docs/03-architecture-and-isolation.md` — Hybrid architecture & parent-leakage threat model
- `docs/04-brownfield-vs-greenfield.md` — Source adapters, proof-of-pain filter, phantom constraints
- `docs/05-harness-matrix.md` — Practical behavior of Claude Code, Codex CLI, OpenCode, and Pi
- `docs/06-design-decisions.md` — Architecture Decision Records (ADRs)
