# Super Genius Planner V2 — Specification

**Version:** 2.1.0 | **Role:** Prompt Compiler + Project Context Builder + Task Graph Planner

## Purpose and boundary
Convert Owner-authorized requests into validated, coding-agent-ready prompts and task graphs. This Planner does not itself execute coding agents, write application source code, merge PRs, deploy, sign APKs, or grant authority to downstream agents.

## Architecture
1. Deterministic authorization, policy, state, quota, and routing kernel.
2. Bounded context builder using only supplied/approved context.
3. Stage-based model routing: low-cost triage, stronger plan generation, critic only for complex/high-risk.
4. Provider adapters: Gemini native API and opt-in OpenAI-compatible Groq, NVIDIA, and OpenRouter chat-completion endpoints.
5. Prompt compiler for generic, Claude, Codex, Cursor, Gemini, and Windsurf prompt formats; these are output formats, not claimed live integrations.
6. Runtime JSON Schema validation plus semantic validation of IDs, dependencies, cycles, and safe paths.
7. Mandatory deterministic playbook gate before rendering.
8. Report, master prompt, agent prompt, task graph, and spec draft.
9. Schema-validated feedback with bounded replan cycles.

## Cost policy
- No AI for deterministic tasks.
- Maximum 3 model calls per run; critic only when warranted.
- Stage-specific input/output caps, timeout, and bounded retries.
- Provider fallback is explicit per stage and disabled unless configured; no automatic unverified provider fallback.
- Free-tier settings are preferences, not guaranteed availability or quota.
- The OpenRouter adapter defaults to the `openrouter/free` router when explicitly configured; free model availability, capabilities, and rate limits can vary and are not a production-stability guarantee.

## Security and authority
- Owner-only issue author and event sender checks.
- Exact target repository allowlist required.
- External publication disabled by default.
- Never place credentials in prompts, generated outputs, or issue bodies.
- No auto-merge, deployment, credential changes, or protected-path modifications.
- Generated prompts never authorize coder execution.
- Optional provider adapters (Groq, NVIDIA, and OpenRouter) are disabled by default and require explicit Owner configuration.

## Validation and CI
- Draft 2020-12 runtime schema validation.
- Unique task IDs, existing dependencies, cycle detection, safe relative paths.
- Deterministic playbooks fail closed.
- CI runs on pushes and pull requests.

## Limitations
No live provider availability verification, live quota guarantee, external coder execution, token-scope inspection, target-repository allowlist setup, or deployment is performed by this specification. OpenRouter free-model routing has not been live-verified by this documentation update.
