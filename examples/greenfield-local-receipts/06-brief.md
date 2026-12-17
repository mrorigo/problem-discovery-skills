---
slug: greenfield-local-receipts
profile: greenfield-market
tier: 3
status: signed
signed_by: Maya Bergstrom
signed_at: 2026-12-14
surviving_frames: [H1, B1]
---

<!-- Illustrative fictional worked example. -->

## Problem Statement & Mechanism
Independent Swedish consultants and micro-agencies already have accounting SaaS and smartphone cameras, yet lose hours per quarter because bank CSV rows do not map cleanly to scattered digital PDFs (especially FX card charges settling days later). External bookkeepers penalize incomplete bundles via hourly surcharges, forcing manual chasing and reconciliation.

## Human Owner & Current Cost
Solo consultants, micro-agency owners, and part-time admins spending ~4–6 hours/month (or paying ~1,200 SEK/hr bookkeeper cleanup fees in observed cases) to reconcile bank exports against raw PDF folders.

## Excluded Constraints (Non-Goals)
- Do not build a full replacement bookkeeping suite or tax filing engine.
- Do not build multi-tenant SaaS auth, SSO, RBAC, or mobile camera scanning apps.
- Do not pursue OCR benchmarking as a primary deliverable before testing bank-CSV + FX-lag matching.

## Success Test
On 3 additional real monthly bank CSV + receipt folders, a local CLI/script cuts missing-receipt & FX-matching reconciliation time from ~89 minutes (probe baseline) to <= 20 minutes with zero silent mismatches.

## Kill Criterion & Reopen Trigger
If fewer than 2 of 5 additional solo consultants spend >2 hours/quarter on FX/missing-receipt matching (or refuse to pay even a one-time utility fee after seeing the concierge output), stop product development and reopen Stage 1 on a higher-cost friction.

## Outsource-to-Understanding Split
- **Safe to Delegate:** CSV bank parser templates, FX settlement-window fuzzy matching tests, and file-renaming CLI mechanics.
- **Human Judgment Required:** Interviewing consultants without pitching mockups, interpreting Swedish bookkeeping rules directly from official guidance, and deciding pricing/willingness-to-pay.

## Residual Anomalies & Accepted Uncertainties
- `E-004` (digital-only rule shift) is directional context requiring official primary verification before making compliance claims.
- Willingness to pay across a broader sample beyond 2 concierge runs and 3 forum/job records remains open.
