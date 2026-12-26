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
- Triage uses the configured low-cost model; plan generation uses the configured stronger model.
- Critic runs only for complex/high-risk plans.
- Calls, retries, input characters, output tokens, and runtime are bounded.
- Gemini model IDs and free quotas are configurable examples, not a live availability guarantee. Verify the provider catalogue and quota before enabling.
- Groq, NVIDIA, and OpenRouter use OpenAI-compatible chat-completion adapters. All three are disabled by default; verify account access, model availability, quota, and secret configuration before explicitly enabling or adding one to a stage's `fallback_order`.
- OpenRouter is configured with `OPENROUTER_API_KEY` and defaults to `openrouter/free`, which routes each request to an available free chat model. An optional `OPENROUTER_MODEL` can select a specific model slug. Free routing is rate-limited and availability/model capabilities can vary; do not assume it is production-stable.
- No unverified provider fallback is enabled. Agent-specific prompts are generated locally; no Claude/Codex/Cursor/Windsurf API integration is claimed.

## Setup
1. Configure `GEMINI_API_KEY` as an Actions secret.
2. The Planner workflows use the scoped built-in `GITHUB_TOKEN` for issue comments/labels. `PLANNER_SUPER_TOKEN` is reserved for future cross-repository publication only; before enabling it, verify it is a fine-grained token limited to approved target repos with only required Contents/PR write permissions, and no admin, Actions, or secrets permissions.
3. Review `config/policy.json`; add target repositories only after Owner approval.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Run tests: `python -m pytest tests/ -v`.

## Artifacts
`REPORT.html`, `MASTER_PROMPT.md`, `AGENT_PROMPT.md`, `TASKS.json`, and `SPEC_DRAFT.md`.
