#!/usr/bin/env python3
"""Compile one approved plan into agent-oriented instructions; does not call agents."""
import json

SUPPORTED_TARGETS = ("generic", "claude", "codex", "cursor", "gemini", "windsurf")


def compile_prompt(plan, target="generic"):
    if target not in SUPPORTED_TARGETS:
        raise ValueError("Unsupported prompt target: " + target)
    mp = plan.get("master_prompt", {})
    lines = [
        "# Implementation Brief",
        f"Target coding environment: {target}",
        "",
        "## Role and outcome",
        str(mp.get("role", "")),
        str(mp.get("context_goal", plan.get("summary", ""))),
        "",
        "## Work plan",
    ]
    for phase in plan.get("phases", []):
        lines.extend([f"### {phase.get('id', '')}: {phase.get('title', '')}",
                      str(phase.get("goal", ""))])
        for task in phase.get("tasks", []):
            lines.append(f"- {task.get('id')}: {task.get('title')} — {task.get('goal', '')}")
            lines.append("  - Depends on: " + (", ".join(task.get("depends_on", [])) or "none"))
            lines.append("  - Allowed paths: " + (", ".join(task.get("allowed_paths", [])) or "none"))
            lines.append("  - Acceptance: " + "; ".join(task.get("acceptance_criteria", [])))
            lines.append("  - Verify: " + "; ".join(task.get("verification", [])))
    lines.extend(["", "## Non-negotiable guardrails",
                  "- Do not modify files outside the task's allowed paths.",
                  "- Do not weaken or skip tests, schemas, security checks, or approval gates.",
                  "- Do not expose, request, or hardcode credentials.",
                  "- Do not commit, merge, deploy, or publish without explicit authorization.",
                  "- Report changed files, tests, failures, assumptions, and unresolved risks.",
                  "", "## Constraints"])
    lines.extend("- " + str(x) for x in mp.get("constraints", []))
    lines.extend(["", "## Verification and self-review"])
    lines.extend("- " + str(x) for x in mp.get("self_critique", []))
    return "\n".join(lines).strip() + "\n"
