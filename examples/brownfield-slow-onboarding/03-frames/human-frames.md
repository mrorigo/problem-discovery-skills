---
slug: brownfield-slow-onboarding
author: human
created_at: 2026-12-10
---

## Frame H1: Stale read-after-write feedback causes retry storms and false 'stuck' tickets
The write primary marks the webhook verified on HTTP 200, but the status endpoint reads a lagged replica (p99 ~110s), telling admins it is still Pending. Admins retry and file tickets even though verification already succeeded.

## Frame H2: Organizational handoff delay (IT/security subdomain approval) dominates stalls
Even if the UI were instantaneous, enterprise admins wait on internal IT/security approval before exposing a public webhook URL, explaining long multi-day stalls.
