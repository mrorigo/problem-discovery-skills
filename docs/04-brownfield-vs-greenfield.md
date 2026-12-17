# 04 — Adapting Across Brownfield Products vs. Greenfield Ideation

The five reasoning roles and deterministic gate stay identical across both contexts. What changes is the **source adapter** passed to `evidence-cartographer`, the dominant fixation trap, the noise filter, and what constitutes a valid Stage 5 probe.

| Dimension | `brownfield-product` (Existing App/System) | `greenfield-market` (From-Scratch Ideation) |
| :--- | :--- | :--- |
| **Observed friction sources** | Support tickets, drop-off/error logs, retry spikes, churn notes, codebase `HACK`/`TODO`/sleep comments, shadow spreadsheets, PR churn | GitHub/GitLab issues on adjacent tools, niche forum complaints, manual glue scripts, job postings describing repetitive human labor, regulatory/pricing shifts |
| **Primary noise trap** | **Loudest-user bias** — vocal power users or internal anecdotes drowning out silent base rates | **Corpus echo** — SEO blogs, listicles, and AI-generated thought pieces pretending to document real pain |
| **Primary fixation trap** | **Architecture lock-in** — treating friction as a missing flag/button/column in the current codebase | **Solution-in-search-of-pain** — smuggling a preferred tech stack or novel architecture into `01-anchor.md` |
| **Automated linter rule** | Permits standard internal records; encourages `missing_instrumentation` tags when blind spots appear | Rejects `web_secondary` records that lack an explicit `cost_signal` (time, money, or manual effort spent), unless `--allow-weak-evidence` is passed |
| **Minimal Stage 5 probes** | Narrow read-only SQL/log replay, temporary debug instrumentation, watching 2–4 users hit friction unprompted | Manual concierge workflow execution, napkin unit-economics test, unprimed practitioner interviews (*"show me the last time this broke"*) |
| **Typical phantom constraints** | Backwards compatibility for dead legacy flags, preserving UI patterns causing the friction | Premature multi-tenancy, SSO/RBAC, horizontal scaling, plugin extensibility for hypothetical future users |

## Why `cost_signal` Matters for Greenfield Discovery
In greenfield ideation, LLMs effortlessly generate plausible-sounding pain points sourced from essays arguing *"teams struggle with X."* That is weak evidence. Requiring `cost_signal` (hours wasted, headcount hired, ugly cron/CSV scripts maintained, penalties paid, or explicit churn) forces the cartographer to separate **behavioral proof of pain** from cheap talk.

## Why `missing_instrumentation` Matters for Brownfield Discovery
In existing software, teams often assume *"no one complains about X"* or *"Y is our biggest issue"* simply because X is never logged while Y triggers Slack alerts. Giving `missing_instrumentation` its own first-class `epistemic_tag` ensures blind spots show up inside `02-evidence.jsonl` and must be accounted for in every frame's ID partition.
