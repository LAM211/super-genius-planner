# Super Genius Planner V2

Owner-authorized prompt compiler and planning control plane. It converts requests into structured plans, dependency-aware tasks, deterministic validation, and prompts for coding-agent workflows.

## Boundaries
- Does not execute coding agents or write application source code.
- Does not merge pull requests, deploy, sign builds, or change credentials.
- Generated prompts are not authorization to modify a repository.
- Only configured Owner accounts may trigger runs.
- Exact target repositories must be explicitly allowlisted. The shipped allowlist is empty, so planning requests fail closed until the Owner configures approved targets. Publication is disabled by default.

## Cost and model routing
- Parsing, validation, graph checks, rendering, and routing are deterministic and make no AI calls.
- Gemini remains the primary provider for triage, planning, and critic stages.
- Groq is enabled as a fallback for each AI stage when the primary provider returns a retryable status (429, 500, 502, 503, 504) or a transport/runtime error. Non-retryable HTTP errors stop fallback.
- The Planner workflow reads `GROQ_API_KEY` and `GROQ_MODEL` from GitHub Actions repository secrets. Configure both secrets before triggering a planning run; missing credentials fail closed. Secret values are never printed by the workflow.
- Calls, retries, input characters, output tokens, and runtime are bounded. The per-run ceiling is 6 provider attempts and 15,800 reserved output tokens, sufficient for primary-plus-Groq attempts across triage, plan, and optional critic. Actual successful runs generally use fewer calls/tokens; failed provider attempts consume reservations conservatively.
- Gemini model IDs and free quotas are configurable examples, not a live availability guarantee. Verify provider catalogue and quota before enabling.
- NVIDIA and OpenRouter adapters remain disabled. OpenRouter's free model router is rate-limited and availability/model capabilities can vary; do not assume it is production-stable.
- Agent-specific prompts are generated locally; no Claude/Codex/Cursor/Windsurf API integration is claimed.

## Setup
1. Configure `GEMINI_API_KEY`, `GROQ_API_KEY`, and `GROQ_MODEL` as Actions repository secrets.
2. The Planner workflows use the scoped built-in `GITHUB_TOKEN` for issue comments/labels. `PLANNER_SUPER_TOKEN` is reserved for future cross-repository publication only; before enabling it, verify it is a fine-grained token limited to approved target repos with only required Contents/PR write permissions, and no admin, Actions, or secrets permissions.
3. Review `config/policy.json`; add target repositories only after Owner approval.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Run tests: `python -m pytest tests/ -v`.

## Artifacts
`REPORT.html`, `MASTER_PROMPT.md`, `AGENT_PROMPT.md`, `TASKS.json`, and `SPEC_DRAFT.md`.


## GitHub status notifications (ntfy)
- Planner status notifications are sent directly by GitHub Actions; they do not call Gemini, Groq, NVIDIA, OpenRouter, or any other AI provider and consume no AI API tokens.
- Configure `NTFY_TOPIC` as a GitHub Actions repository **secret**. Use a randomly generated, hard-to-guess 32–128 character identifier using only letters, digits, underscores, or hyphens. Configure `NTFY_SERVER` as an optional GitHub Actions repository **variable**; if omitted, the workflow uses `https://ntfy.sh`.
- No ntfy authentication token is used. The secret protects the topic value from routine workflow-log disclosure; it does **not** make a public ntfy.sh topic private or authenticated. Keep the topic high-entropy because public topics can be guessed or discovered.
- **Privacy warning:** anyone who knows or discovers a public topic may read messages and publish to it. Choose a hard-to-guess topic where possible and send only generic workflow status plus the GitHub Actions run link. Never include issue text, prompts, target repository details, provider errors, or credentials.
- Notification delivery is best-effort: invalid configuration, network errors, or ntfy outages do not fail or block the Planner workflow. A notification is not proof that a plan was approved, published, or executed.
- If `NTFY_TOPIC` is unset, the notification step safely skips ntfy delivery. No AI call is made either way.

## Manual ntfy delivery test
- The `Manual ntfy Test` workflow is available through Actions → Manual ntfy Test → Run workflow.
- The confirmation checkbox defaults to off. Select it only when you intentionally want to send one generic test notification to the configured `NTFY_TOPIC`; leaving it off sends nothing.
- The workflow reads `NTFY_TOPIC` from repository secrets and optional `NTFY_SERVER` from repository variables, has read-only repository permissions, and does not run the Planner, access AI provider credentials, or modify issues.
- The test message contains only a generic test workflow label and its GitHub Actions run URL. Public ntfy topic privacy warnings above still apply.
