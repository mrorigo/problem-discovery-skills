---
name: problem-discovery
description: Orchestrates the 6-stage anti-fixation problem-finding workflow via the process-isolated `discover` CLI. Prevents the main LLM session from role-playing blind or adversarial roles in shared context.
---

# Problem Discovery Orchestrator (Hybrid Workflow)

Use this skill to move a topic through the full discovery state machine while preserving **true process-level isolation** for epistemic roles.

## Golden Rule: Never Role-Play Isolated Roles Inline
Do **not** generate `02-evidence.jsonl` (as cartographer), `03-frames/blind-frames.json`, or `04-falsification/*.json` inside this shared conversation. Doing so defeats blindness via conversation history and parent prompt leakage. Always invoke the `discover` CLI runner so each role executes in a staged temp directory with a static prompt template.

## State Machine
1. Check current state: `discover status <slug>`
2. **Stage 1 (Human Anchor):** Use `friction-intake` skill -> human writes `01-anchor.md`.
3. **Stage 2 (Cartographer — Isolated):**
   `discover run cartographer <slug> [--source-file <path> ...] [--backend <cli>]`
   Remind the human to read raw `02-evidence.jsonl` directly rather than asking you for an executive summary (summarization silently drops outliers).
4. **Stage 3 (Human First, then Blind-Framer — Isolated):**
   - Ask the human to write at least 2 frames (`## Frame H1: ...`, `## Frame H2: ...`) inside `03-frames/human-frames.md` **first**.
   - Only after human frames exist, run:
     `discover run blind-framer <slug> [--backend <cli>]`
   - Note: `discover` enforces the ordering lock (`human_frames` SHA-256) and refuses to run if human frames are missing.
5. **Stage 4 (Falsifier — One Isolated Process Per Frame):**
   `discover run falsifier <slug> --frame-id all [--backend <cli>]`
   (Or run per frame with `--frame-id H1`, `--frame-id B1`, etc. Consider routing falsifier to a different model family in `.discovery/config.toml`.)
6. **Stage 5 (Co-Evolution Probes):** Use `probe-scaffolder` skill -> human executes minimal probe and logs `## Bounce-Back Review`.
7. **Stage 6 (Human-Written Brief + Deterministic Gate):**
   - **Do NOT write `06-brief.md` for the user.** Writing clarifies human understanding.
   - Once signed by the human, run: `discover gate <slug>`
   - Only after exit code `0` (`GATE_PASSED`) unlock downstream implementation/automation agents.

## Reference Guides
- See `references/workflow.md` for depth tiers (1–3) and countermeasures.
- See `references/adapters.md` for `brownfield-product` vs `greenfield-market` rules.
