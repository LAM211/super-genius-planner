# Super Genius Planner V2

Owner-authorized prompt compiler and planning control plane. It converts requests into structured plans, dependency-aware tasks, deterministic validation, and prompts for coding-agent workflows.

## Boundaries
- Does not execute coding agents or write application source code.
- Does not merge pull requests, deploy, sign builds, or change credentials.
- Generated prompts are not authorization to modify a repository.
- Only configured Owner accounts may trigger runs.
- Exact target repositories must be explicitly allowlisted. Publication is disabled by default.

## Cost and model routing
- Parsing, validation, graph checks, rendering, and routing are deterministic and make no AI calls.
- Triage uses the configured low-cost model; plan generation uses the configured stronger model.
- Critic runs only for complex/high-risk plans.
- Calls, retries, input characters, output tokens, and runtime are bounded.
- Model IDs and free quotas are configurable examples, not a live availability guarantee. Verify the provider catalogue and quota before enabling.

## Setup
1. Configure `GEMINI_API_KEY` as an Actions secret.
2. Keep `PLANNER_SUPER_TOKEN` least-privileged and never expose it to coder prompts.
3. Review `config/policy.json`; add target repositories only after Owner approval.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Run tests: `python -m pytest tests/ -v`.

## Artifacts
`REPORT.html`, `MASTER_PROMPT.md`, `AGENT_PROMPT.md`, `TASKS.json`, and `SPEC_DRAFT.md`.
