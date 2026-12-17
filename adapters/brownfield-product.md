# Adapter: `brownfield-product`

Use when exploring friction inside an existing product, app, API, or internal workflow.

## Where Primary Friction Lives
- Support tickets, escalation threads, and churn exit notes
- Error logs, retry spikes, latency tails, session drop-off funnels
- Codebase workarounds (`HACK`, `TODO`, `sleep(...)`, manual reconciliation scripts)
- Shadow spreadsheets or manual Slack rituals sitting next to the product
- PR churn and repeated bug fixes in the same subsystem

## Noise & Fixation Traps
- **Loudest-user bias:** Vocal power users or sales anecdotes overshadowing silent base rates.
- **Architecture lock-in:** Framing every friction as a missing button, flag, or column in the current schema.
- **Missing instrumentation:** Explicitly log critical blind spots with `epistemic_tag: "missing_instrumentation"`.

## Minimal Co-Evolution Probes
- Narrow read-only log replay or SQL query over real production rows
- Temporary debug instrumentation on a single step
- Observing 2–4 users hit the friction unprompted without showing a mockup

## Common Phantom Constraints to Exclude in `06-brief.md`
- Unneeded backwards compatibility for dead internal flags
- Matching legacy UI patterns that caused the friction in the first place
