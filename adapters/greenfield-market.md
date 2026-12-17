# Adapter: `greenfield-market`

Use when exploring a real-world problem from scratch before committing to build a product.

## Where Primary Friction Lives
- Public GitHub/GitLab issues on adjacent tools (especially abandoned hacks or "+1" threads showing workarounds)
- Niche practitioner forums describing manual multi-tool duct tape
- Job postings hiring humans for repetitive reconciliation/glue work
- Regulatory, API, or pricing shifts that just invalidated an incumbent workflow
- Direct observation of people spending money or hours routing around an issue

## Behavioral Proof-of-Pain Filter (Hard Linter Rule)
When `profile == "greenfield-market"`, `web_secondary` records **must** carry an explicit `cost_signal` showing time, money, or ugly manual effort already spent. Pure opinion blogs, listicles, and AI-generated thought pieces are rejected.

## Noise & Fixation Traps
- **Corpus echo:** SEO articles repeating each other instead of documenting practitioner pain.
- **Solution-in-search-of-pain:** Smuggling a favorite tech stack or novel architecture into `01-anchor.md`.

## Minimal Co-Evolution Probes
- Manual concierge execution of the workflow for 1–3 real cases
- Napkin unit-economics test (who pays, how often, switching cost)
- Unprimed interviews ("show me the last time this broke") — never pitch a polished prototype first

## Common Phantom Constraints to Exclude in `06-brief.md`
- Premature multi-tenancy, SSO/RBAC, or horizontal scale before proving pain
- Generic extensibility/plugin architectures for hypothetical future users
