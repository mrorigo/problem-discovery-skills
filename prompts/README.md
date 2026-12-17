# Static Role Prompts

These templates are loaded directly from disk by `discover run` and sent over `stdin` to process-isolated subprocesses.

## Why Parent LLMs Must Never Edit or Summarize These
A core failure mode of native subagent delegation is **parent prompt leakage**: after a conversation with the human, the parent agent naturally summarizes the user's preferred hypothesis into the child's task prompt. Even with a fresh context window, the child inherits design fixation.

To prevent leakage:
1. Do not pass chat history, `01-anchor.md`, or human-framed summaries into `cartographer` or `blind-framer`.
2. Edit these templates only through intentional human-reviewed commits to this repository, never dynamically at runtime.
