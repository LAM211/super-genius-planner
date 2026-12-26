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
4. Install dependencies: `python -m pip install -r requirements-dev.txt`.
5. Run tests: `python -m pytest tests/ -v`.

## Artifacts
`REPORT.html`, `MASTER_PROMPT.md`, `AGENT_PROMPT.md`, `TASKS.json`, and `SPEC_DRAFT.md`.
