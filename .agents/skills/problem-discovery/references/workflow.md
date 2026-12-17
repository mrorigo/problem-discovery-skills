# 6-Stage Workflow & Depth Tiers Quick Reference

## Depth Tiers (Triage Dial)
- **Tier 1 (5–10 min — Sanity Check):** Localized bugs or small UX paper cuts. Requires `01-anchor.md`, `02-evidence.jsonl`, and `06-brief.md` (single quick falsification check recommended).
- **Tier 2 (1–2 hours — Feature / Workflow Reframe):** Recurring friction or roadmap bets. Full human-first + blind-framer + per-frame falsification + deterministic `definition-gate`.
- **Tier 3 (Multi-day — Greenfield / High-Stakes):** New products or major redesigns. Adds mandatory Stage 5 probe with populated `## Bounce-Back Review` before `definition-gate` passes.

## Failure Modes vs. Structural Controls
| Failure Mode | Structural Control |
| :--- | :--- |
| Premature solutioning | Stage 1 blank anchor + Stage 6 gate before coding skills unlock |
| Design fixation | Static prompt templates + banned prescriptive keys + `human-frames.md` ordering lock |
| Confirmation bias | One isolated falsifier process per frame hunting disproof & residuals |
| Dropped outliers | Disjoint exact partition of every `E-xxx` ID across `explained/contradicted/unexplained` |
| Phantom constraints | Mandatory `## Excluded Constraints (Non-Goals)` section in `06-brief.md` |
| Parent prompt leakage | Runner copies allow-listed files to temp dir; parent LLM never writes child task prompt |
