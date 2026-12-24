# Super Genius Planner — Specification

**Version:** 1.0.0  
**Mode:** Zero-Cost  
**Visibility:** Public  
**Role:** Layer 0 — Strategic Planner before Coder & Central Hub

---

## 1. Purpose
Convert a simple issue into a structured Master Prompt, execution plan, task list, weak-point analysis, and HTML report for downstream app building, without writing app code directly.

## 2. Boundaries
- Must not write application code.
- Must not build or sign APKs.
- Must not include secrets, tokens, keystores, or raw logs.
- Must respect protected paths and forbidden rules.

## 3. Inputs
- GitHub Issue fields: Target Repo, Request Type, Complexity Mode, Rough Idea/Problem, Constraints, Existing Context, Priority.
- Optional Hub feedback payload for replanning.

## 4. Processing
- Stage 1 Triage: determine ready vs needs_info, complexity, section mode (4/7/7+), and playbook keys.
- Stage 2 Plan JSON: produce summary, assumptions, master_prompt sections, phases/tasks, weak_points, verification_checklist, diagram_spec.
- Hybrid Critic: deterministic playbook checks first; LLM critic only for complex/high-risk plans.
- Render outputs with Python templates.

## 5. Outputs
Placed in target repo under `docs/plans/plan-<issue>/`:
- `REPORT.html`
- `MASTER_PROMPT.md`
- `TASKS.json`
- `SPEC_DRAFT.md`

## 6. Labels
- `plan:request`, `plan:in-progress`, `plan:needs-info`, `plan:ready`, `plan:replan`, `plan:blocked`, `plan:approved`

## 7. Feedback Loop
- Hub failure via `repository_dispatch` or `plan:replan` label.
- Payload limited to structured summary + sanitized excerpt (max 40 lines) + hub_run_url; max 16 KB; no secrets.
- Loop guard: max replan cycles 3, cooldown 10 minutes, same-error detection, concurrency lock.
- Human-only reasons trigger `plan:blocked` + ntfy.

## 8. Guardrails
- No deleting or weakening tests, lint, schema, validators.
- No hardcoding secrets.
- No bypassing phase gates.
- No downgrading versionCode.
- No weakening preflight or diff guard.
- Protected paths: `.github/workflows/**`, `scripts/**`, `apps-registry.json`, `*.keystore`, `*.jks`.

## 9. Notifications
ntfy events mapped in `config/policy.json`: needs_info, plan_ready, blocked, replan_triggered, hub_build_failed, hub_published.

## 10. Zero-Cost Rules
- Use Free LLM pool (Gemini → Groq → NVIDIA).
- Use GitHub Issues/labels/state as storage.
- Use Python templates for HTML/SVG rendering.
- Public repo for unlimited Actions minutes, with owner-only trigger restriction.
