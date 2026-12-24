# Playbook — Security & Secrets

## Focus Areas
- Never hardcode secrets, tokens, passwords, keystores, or API keys.
- Secrets stored in GitHub Secrets; never committed to repo.
- Issue bodies and logs sanitized before feedback to planner.
- Protected paths never modified by planner/coder without human approval.
- Tokens scoped to minimum required permissions.
- Public repositories must not expose private target repo contents.
- No `@ts-ignore`, `eslint-disable`, empty `try/catch`, or excessive `any` to hide errors.
- Never weaken tests, lint, schema, or validators.
- Never modify `apps-registry.json`, `.github/workflows/**`, `scripts/**`, `*.keystore`, `*.jks` from planner/coder PRs.

## Deterministic Checks
- Secret scan rejects patterns (ghp_, github_pat_, sk-, AIza, password=, token=).
- Diff guard blocks protected paths and forbidden tokens.
- Feedback payload excludes full logs and secrets.
- Trigger restricted to owner or approved actors.
