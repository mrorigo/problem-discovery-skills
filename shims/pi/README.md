# Pi (`pi-coding-agent`) Notes

Pi intentionally omits native subagents from core and ships without interactive permission prompts.

Recommended setup:
1. Install portable skills into `.agents/skills/` (invokable via `/skill:friction-intake`, `/skill:probe-scaffolder`, `/skill:problem-discovery`).
2. Run isolated roles through `discover run` using the `pi` backend:
   `pi --mode json -p --no-session`
   running inside a staged temp directory with zero `AGENTS.md` or forbidden files.
3. If you also want native in-TUI subagent ergonomics for `evidence-cartographer`, evaluate community extensions such as `pi-sub-agent` (configuring `projectContext: false` and `skills: false` so `AGENTS.md` doesn't leak context).
