---
slug: brownfield-slow-onboarding
profile: brownfield-product
tier: 2
created_at: 2026-12-10
author: human
---

<!-- Illustrative fictional worked example for testing the repository pipeline. -->

## Raw Friction or Anomaly
New workspace admins keep opening "activation stuck" support tickets during the webhook verification step, even though our integration tests pass and our docs were rewritten last month.

## Current Presented Problem (Tentative)
The onboarding wizard's webhook setup instructions are unclear, causing new admins to abandon or misconfigure verification.

## Suspected Assumptions
- Assuming the bottleneck is documentation clarity or UI wording.
- Assuming backend verification responses return accurate state immediately.
- Assuming the people filing tickets are the same people pasting the endpoint URL.

## Why It Might Matter
Support spends ~6 hours/week manually re-triggering workspace activations, and several trial accounts stalled before ever sending live events.
