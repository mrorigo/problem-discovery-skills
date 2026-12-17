# 02 — The 6-Stage Co-Evolution Workflow

This workflow separates **divergent problem formulation** from **convergent automation** by pairing role isolation with human-owned write gates.

## Role Matrix

| Role | Execution Mode | Context Allow-List | Allowed Output | Forbidden Output |
| :--- | :--- | :--- | :--- | :--- |
| **Human (Problem Owner)** | Interactive | Sees everything; commits first at key gates | `01-anchor.md`, `03-frames/human-frames.md`, probe runs, `06-brief.md` | Delegating final problem synthesis unedited |
| **Evidence Cartographer** | Isolated subprocess (`discover run cartographer`) or scoped shim | Raw domain files / logs / repo pointers (**never** `01-anchor.md`) | Unmerged `02-evidence.jsonl` with stable `E-xxx` IDs | Rankings, summaries, themes, solution ideas |
| **Blind-Framer** | Isolated subprocess (`discover run blind-framer`) | **Only** `02-evidence.jsonl` + `schema.json` | 3–5 mutually incompatible causal frames (`B1..B5`), >= 2 inversions | Picking a winner, feature specs, referencing repo code |
| **Frame Falsifier** | Isolated subprocess, **one run per frame** (`discover run falsifier`) | Single extracted `frame.json` + `02-evidence.jsonl` + `schema.json` | `04-falsification/frame-<id>.json` ledger | Defending the frame, citing sibling frames, proposing fixes |
| **Probe Scaffolder** | Interactive skill (`probe-scaffolder`) | Surviving/blocked ledgers + `02-evidence.jsonl` | Disposable probe specs + `## Bounce-Back Review` | Production scaffolding, polished UI mockups |
| **Definition Gate** | Deterministic Python script (`discover gate`) | Full workspace `.discovery/<slug>/` | Exit code `0`/`1`, structured report, `GATE_PASSED` marker | Auto-filling fields or waiving human sign-off |

## The 6 Stages

1. **Stage 1 — Human Blank-Slate Anchor (`01-anchor.md`):**
   Written *before* any research agent runs. Captures raw friction/anomaly, tentative "presented problem," suspected assumptions, and why it matters.
2. **Stage 2 — Unmerged Evidence Mapping (`02-evidence.jsonl`):**
   Cartographer harvests discrete quotes, logs, workarounds, base rates, contradictions, and missing instrumentation. Humans read the raw JSONL directly—summarization discards outliers.
3. **Stage 3 — Human-First Hypothesis Expansion (`03-frames/`):**
   Human writes >= 2 frames in `human-frames.md` (`## Frame H1: ...`, `## Frame H2: ...`). `discover` locks its SHA-256 hash *before* spawning `blind-framer` to neutralize Jansson & Smith design fixation.
4. **Stage 4 — Per-Frame Falsification (`04-falsification/`):**
   One isolated process per frame tests kill conditions, records disconfirming evidence, accounts for every residual anomaly (`contradicted_ids` + `unexplained_ids`), and classifies *"why hasn't this been solved already?"*
5. **Stage 5 — Low-Fidelity Co-Evolution Probes (`05-probes/`):**
   Cheap, human-inspectable tests against primary reality (log replay, napkin math, concierge run, unprimed interviews). Mandatory `## Bounce-Back Review` records surprises that update Problem space (`t+1`).
6. **Stage 6 — Human-Signed Brief & Deterministic Gate (`06-brief.md`):**
   Human writes the final brief covering mechanism, owner/cost, **excluded constraints**, success test, kill/reopen trigger, outsource-to-understanding split, and residual anomalies. Passing `discover gate` unlocks downstream delegation/coding agents.

## Depth Tiers (Avoiding Ceremony on Simple Work)

| Tier | Typical Effort | When to Use | Minimum Required Artifacts |
| :--- | :--- | :--- | :--- |
| **Tier 1 (Sanity Check)** | 5–10 min | Localized bugs or clear UX paper cuts | `01-anchor.md`, `02-evidence.jsonl`, signed `06-brief.md` (single falsification check warned/recommended) |
| **Tier 2 (Feature / Workflow Reframe)** | 1–2 hrs | Recurring product friction, roadmap bets, refactors | Full Stages 1–4 + signed `06-brief.md` + ordering lock + surviving falsification ledger(s) |
| **Tier 3 (Greenfield / High-Stakes)** | Multi-day | New products, positioning bets, major redesigns | Full Stages 1–6 including >= 1 `05-probes/*.md` with populated `## Bounce-Back Review` |

## Known Limitations
- **Do not apply to well-defined tasks:** When the exact bug trace, spec, and verification criteria are settled (the "rearview camera" end of the continuum), skip straight to delegation agents.
- **Correlated corpus blind spots:** Process isolation eliminates conversational sycophancy and parent prompt leakage, *not* shared training-data blind spots. Tacit operational knowledge still requires Stage 5 contact with real practitioners and primary telemetry.
