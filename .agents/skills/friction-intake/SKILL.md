---
name: friction-intake
description: Stage 1 human-owned problem intake. Capture raw observed friction into .discovery/<slug>/01-anchor.md using brief diagnostic questions without suggesting hypotheses, reframings, or solutions.
---

# Friction Intake (Stage 1 — Human Anchor Only)

Use this interactive skill when starting exploration of an observed friction (existing product or greenfield idea).

## Hard Rules
1. **Zero hypotheses or solutions:** Do **not** propose root causes, features, market sizes, MVP ideas, or "have you considered..." questions.
2. **Respect human ownership:** Ask brief, concrete clarifying questions to help the user articulate *their own* raw observations. Do **not** overwrite `01-anchor.md` with polished prose the user did not supply or approve verbatim.
3. **Neutrality against design fixation:** Do not offer sample "next steps" or speculative options. Even rejected suggestions contaminate problem formulation (Jansson & Smith, 1991).

## Procedure
1. If `.discovery/<slug>/` does not exist, instruct or run:
   `discover init <slug> --profile <brownfield-product|greenfield-market> --tier <1|2|3>`
   (Triage dial: Tier 1 = 5–10 min sanity check; Tier 2 = recurring product/workflow reframe; Tier 3 = high-stakes/greenfield discovery.)
2. Ask at most 4 short diagnostic questions, one batch, covering only what is missing:
   - What concrete event, log, quote, or surprise triggered this?
   - How would someone normally state this as a "presented problem" (tentatively)?
   - What constraints or assumptions are you currently taking for granted?
   - Who appears to pay the cost right now if nothing changes?
3. Once the user answers in their own words, help record those answers verbatim under the four headings in `.discovery/<slug>/01-anchor.md`, removing `<!-- TEMPLATE:REPLACE -->` markers.
4. Run `discover check-human-gate <slug> --stage cartographer`.
5. Stop cleanly. Tell the user the anchor is ready and remind them that `cartographer` must **not** receive `01-anchor.md`.
