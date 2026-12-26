# Super Genius Planner V2 — Specification

**Version:** 2.0.0 | **Role:** Prompt Compiler + Project Context Builder + Task Graph Planner

## Purpose and boundary
Convert Owner-authorized requests into validated, coding-agent-ready prompts and task graphs. This Planner does not itself execute coding agents, write application source code, merge PRs, deploy, sign APKs, or grant authority to downstream agents.

## Architecture
1. Deterministic authorization, policy, state, quota, and routing kernel.
2. Bounded context builder using only supplied/approved context.
3. Stage-based model routing: low-cost triage, stronger plan generation, critic only for complex/high-risk.
4. Prompt compiler for generic, Claude, Codex, Cursor, Gemini, and Windsurf prompt formats; these are output formats, not claimed live integrations.
5. Runtime JSON Schema validation plus semantic validation of IDs, dependencies, cycles, and safe paths.
6. Mandatory deterministic playbook gate before rendering.
7. Report, master prompt, agent prompt, task graph, and spec draft.
8. Schema-validated feedback with bounded replan cycles.

## Cost policy
- No AI for deterministic tasks.
- Maximum 3 model calls per run; critic only when warranted.
- Stage-specific input/output caps, timeout, and bounded retries.
- Free-tier settings are preferences, not guaranteed availability or quota.
- No unverified provider fallback. Stop rather than silently exceed budgets.

## Security and authority
- Owner-only issue author and event sender checks.
- Exact owner/repository allowlist required.
- External publication disabled by default.
- Never place credentials in prompts, generated outputs, or issue bodies.
- No auto-merge, deployment, credential changes, or protected-path modifications.
- Generated prompts never authorize coder execution.

## Validation and CI
- Draft 2020-12 runtime schema validation.
- Unique task IDs, existing dependencies, cycle detection, safe relative paths.
- Deterministic playbooks fail closed.
- CI runs on pushes and pull requests.

## Limitations
No live provider availability verification, live quota guarantee, external coder execution, token-scope inspection, target-repository allowlist setup, or deployment is performed by this specification.
