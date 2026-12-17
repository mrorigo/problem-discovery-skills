---
slug: greenfield-local-receipts
probe_id: probe-01
target_frame: H1
executed_at: 2026-12-12
---

## Probe Design (Disposable & Human-Inspectable)
Manual concierge run for 2 real independent consultants: take their exported bank CSV + raw Downloads/email folder for one month and time every step required to hand a clean folder to their accountant (no app built, no mockup shown).

## Observation from Reality
- Total time: 112 minutes across ~80 receipts.
- OCR/reading mistakes: ~9 minutes (rarely needed re-typing).
- Searching Gmail/Stripe/airline portals for missing PDFs: ~58 minutes.
- Matching SEK bank settlements to EUR/USD invoice dates (+3 day lag): ~31 minutes.
- Renaming PDFs + writing summary CSV: ~14 minutes.

## Bounce-Back Review
Problem space (t) over-weighted PDF renaming and OCR. Reality showed **missing-receipt retrieval across email portals (52% of time)** and **FX date-lag matching (28% of time)** dominate the actual quarterly pain—forcing a narrowing of `06-brief.md` toward CSV-to-receipt-gap reconciliation rather than a camera scanner or renaming-only utility.
