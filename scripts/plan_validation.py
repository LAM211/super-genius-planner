#!/usr/bin/env python3
"""Runtime schema and semantic validation for untrusted model output."""
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = (".github/workflows/", "scripts/", "apps-registry.json", "*.keystore", "*.jks")


def validate_schema(data, schema_path):
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data),
                    key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        details = ["%s: %s" % ("/".join(map(str, e.absolute_path)) or "$", e.message)
                   for e in errors[:20]]
        raise ValueError("Schema validation failed: " + "; ".join(details))


def _safe_path(value):
    if not isinstance(value, str) or not value.strip():
        return False
    value = value.replace("\\", "/")
    if value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        return False
    parts = value.split("/")
    return all(p not in ("", ".", "..") for p in parts)


def validate_plan_semantics(plan):
    if not isinstance(plan, dict):
        raise ValueError("Plan must be a JSON object")
    phases = plan.get("phases")
    if not isinstance(phases, list) or not phases:
        raise ValueError("Plan must contain at least one phase")
    if len(phases) > 10:
        raise ValueError("Plan exceeds 10 phases")
    ids, dependencies = set(), {}
    for phase in phases:
        if not isinstance(phase, dict):
            raise ValueError("Phase must be an object")
        for task in phase.get("tasks", []):
            tid = task.get("id")
            if not isinstance(tid, str) or not re.fullmatch(r"T[0-9]{2,}", tid):
                raise ValueError("Task IDs must use T01-style identifiers")
            if tid in ids:
                raise ValueError("Duplicate task ID: " + tid)
            ids.add(tid)
            dependencies[tid] = task.get("depends_on", [])
            for path in task.get("allowed_paths", []) + task.get("context_files", []):
                if not _safe_path(path):
                    raise ValueError("Unsafe path in task %s: %r" % (tid, path))
                normalized = path.replace("\\", "/")
                if any(normalized == p or normalized.startswith(p) for p in PROTECTED[:3]):
                    raise ValueError("Protected path is not allowed: " + normalized)
                if normalized.endswith((".keystore", ".jks")):
                    raise ValueError("Signing material paths are forbidden")
    if not ids:
        raise ValueError("Plan contains no tasks")
    if len(ids) > 50:
        raise ValueError("Plan exceeds 50 tasks")
    for tid, deps in dependencies.items():
        if len(deps) != len(set(deps)):
            raise ValueError("Duplicate dependencies in " + tid)
        missing = set(deps) - ids
        if missing:
            raise ValueError("Unknown dependencies in %s: %s" % (tid, sorted(missing)))
        if tid in deps:
            raise ValueError("Task cannot depend on itself: " + tid)
    visiting, visited = set(), set()

    def visit(node):
        if node in visiting:
            raise ValueError("Dependency cycle detected at " + node)
        if node in visited:
            return
        visiting.add(node)
        for dep in dependencies[node]:
            visit(dep)
        visiting.remove(node)
        visited.add(node)

    for tid in ids:
        visit(tid)
    return True


def validate_plan(plan):
    validate_schema(plan, ROOT / "schemas" / "plan-output.schema.json")
    validate_plan_semantics(plan)
    return plan
