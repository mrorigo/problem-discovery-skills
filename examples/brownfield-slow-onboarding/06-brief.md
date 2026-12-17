---
slug: brownfield-slow-onboarding
profile: brownfield-product
tier: 2
status: signed
signed_by: Alex Lindqvist
signed_at: 2026-12-11
surviving_frames: [H1, B1]
---

<!-- Illustrative fictional worked example. -->

## Problem Statement & Mechanism
The onboarding verification wizard reports false `Pending` states because status reads hit a lagged read replica (p99 ~110s) right after the write primary has already recorded HTTP 200 success. Admins retry repeatedly and open support tickets, and backend maintainers carry a brittle `time.sleep(45)` workaround in `activate.py`.

## Human Owner & Current Cost
Workspace admins during initial setup and Support Engineers spending ~6 hours/week manually re-activating stalled workspaces (7 of 10 sampled tickets traced to lag).

## Excluded Constraints (Non-Goals)
- Do not rewrite onboarding documentation or redesign the wizard visual layout.
- Do not remove enterprise webhook verification or add bypass SSO/sandbox modes (separate IT-wait problem tracked outside this brief).
- Do not add multi-region read-replica caching layers or change unrelated billing tables.

## Success Test
Routing activation-status reads for in-progress verification sessions to the write primary (and logging stage timestamps) cuts duplicate `/verify` POSTs within 90s of HTTP 200 by >= 80% over 14 days, and removes `time.sleep(45)` from `activate.py`.

## Kill Criterion & Reopen Trigger
If duplicate `/verify` POSTs remain above 20% of baseline 14 days after switching to read-primary reads, or if >40% of new tickets show zero URL submitted, abort optimization of verification polling and reopen Stage 3 around IT/DNS provisioning delays (E-004).

## Outsource-to-Understanding Split
- **Safe to Delegate:** Implementing the targeted read-primary query path, writing regression tests simulating replica lag, and removing the `sleep(45)` workaround once tests pass.
- **Human Judgment Required:** Verifying write-primary load impact during peak signups and reviewing the two new telemetry events so DNS/IT waits are not conflated again.

## Residual Anomalies & Accepted Uncertainties
- `E-004` (enterprise IT subdomain approval wait) remains intentionally out of scope for this brief.
- `E-005` (missing instrumentation separating lag vs. DNS waits) is addressed by the two telemetry timestamps listed in Success Test.
