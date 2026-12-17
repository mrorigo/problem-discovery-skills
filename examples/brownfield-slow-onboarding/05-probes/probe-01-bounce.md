---
slug: brownfield-slow-onboarding
probe_id: probe-01
target_frame: B1
executed_at: 2026-12-10
---

## Probe Design (Disposable & Human-Inspectable)
Dry-run query comparing `verify_events` write-primary timestamps vs. `replica_read` timestamps across last 10 support tickets.

## Observation from Reality
7 of 10 tickets had a successful HTTP 200 recorded on the primary 40–105 seconds before the user filed the ticket; 3 of 10 had zero URL submitted yet (matching E-004 style IT wait).

## Bounce-Back Review
Confirmed read-after-write lag drives the bulk of "stuck verification" tickets, while splitting out IT subdomain wait as a separate downstream topic.
