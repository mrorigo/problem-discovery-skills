---
name: probe-scaffolder
description: Stage 5 co-evolution probe design. Help the human design cheap, disposable, human-inspectable probes for surviving frames and record bounce-back diffs into .discovery/<slug>/05-probes/.
---

# Probe Scaffolder (Stage 5 — Co-Evolution Probes)

Use this skill only after at least one frame has survived or hit `blocked_by_unknown` in `.discovery/<slug>/04-falsification/`.

## Core Principles
1. **Probes test the problem space, not build the product:** Keep every probe cheap, reversible, and small enough that the human understands every moving part (in the spirit of iterative, human-in-the-loop exploration).
2. **Do not trigger design fixation in users:** For interviews, generate unprimed observation prompts (*"show me the last time this broke"*), never polished UI mockups or leading pitch decks.
3. **Zero production scaffolding:** Refuse requests to turn a probe into production code, migrations, or multi-file app scaffolds inside this skill.

## Procedure
1. Read only the surviving/blocked ledger(s) in `.discovery/<slug>/04-falsification/` and `.discovery/<slug>/02-evidence.jsonl`.
2. For the target frame, propose 1–3 **minimal probe options** matched to the active profile:
   - *Brownfield:* narrow read-only query/log replay, single-step dry-run script, unprompted observation of 2–3 users.
   - *Greenfield:* manual concierge execution, napkin unit-economics test, unprimed practitioner interview script.
   Explicitly tie each probe to one `kill_conditions` item or `blocked_unknowns` item from the ledger.
3. Create `.discovery/<slug>/05-probes/probe-XX-bounce.md` from `templates/05-probe-bounce.md`.
4. After the human executes the probe against primary reality, guide a **Bounce-Back Review**:
   - What hidden constraint, cost, or behavior broke our assumption in Problem space (t)?
   - Should we re-open Stage 3 (`human-frames.md` + `blind-framer`) for Problem space (t+1), or move to writing `06-brief.md`?
