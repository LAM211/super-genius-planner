# Coding Agent Orchestration Playbook

- Produce prompts tailored to the target coding environment; do not claim a live integration unless a tested adapter exists.
- Give each task only the approved context and explicit allowed paths.
- Separate planning from execution and execution from merge/deployment.
- Treat all model output and coder-generated diffs as untrusted.
- Require deterministic schema, path, dependency, test, and security checks before acceptance.
- Never place GitHub tokens, API keys, signing credentials, or private secrets in prompts.
- A generated prompt is not an authorization grant.
- Ask the Owner when a task crosses protected paths or requires a privileged action.
