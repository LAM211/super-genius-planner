# Performance, Rate Limits, and Cost Playbook

- Prefer deterministic local logic for parsing, routing, validation, and rendering.
- Assign the lowest-cost verified model that meets the task quality threshold.
- Use a stronger model only for complex planning or high-risk critique.
- Enforce per-run call, input, output, retry, and wall-clock budgets.
- Do not retry authentication, permission, malformed-request, or policy errors.
- Never assume a model is free or available; verify current provider terms and quotas.
- Stop safely when the budget is exhausted; report the blocker rather than looping.
- Minimize context to relevant, approved project files and concise summaries.
