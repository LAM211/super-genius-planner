#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAYBOOKS = ROOT / "playbooks"

SECRET_PATTERNS = [
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"sk-[A-Za-z0-9]{20,}",
    r"AIza[0-9A-Za-z\-_]{20,}",
    r"(?i)(password|secret|token|keystore)\s*[:=]\s*\S+",
]

ZAWGYI_HINTS = [
    "\u1031\u103b",  # common Zawgyi sequence
    "\u103b\u1031",
]

PROTECTED_MARKERS = [
    ".github/workflows/",
    "scripts/",
    "apps-registry.json",
    ".keystore",
    ".jks",
]

FORBIDDEN_TOKENS = [
    "@ts-ignore",
    "@ts-nocheck",
    "eslint-disable",
    "test.skip",
    "it.skip",
    "xit(",
]


def playbook_exists(key: str) -> bool:
    return (PLAYBOOKS / f"{key}.md").is_file()


def deterministic_checks(plan: dict, target_files: list[str] | None = None):
    issues = []
    text_blob = json.dumps(plan, ensure_ascii=False)

    for pat in SECRET_PATTERNS:
        if re.search(pat, text_blob):
            issues.append({
                "area": "security",
                "risk_level": "critical",
                "impact": "Possible secret or credential pattern found in plan output.",
                "fix": "Remove secrets; use GitHub Secrets only.",
                "priority": "p0",
            })
            break

    for hint in ZAWGYI_HINTS:
        if hint in text_blob:
            issues.append({
                "area": "unicode",
                "risk_level": "medium",
                "impact": "Possible Zawgyi sequence detected in Myanmar text.",
                "fix": "Convert to Myanmar Unicode and re-verify with Noto Sans Myanmar/Padauk.",
                "priority": "p1",
            })
            break

    if target_files:
        for f in target_files:
            if any(f.startswith(m) or f.endswith(m) for m in PROTECTED_MARKERS):
                issues.append({
                    "area": "security",
                    "risk_level": "high",
                    "impact": f"Protected path referenced: {f}",
                    "fix": "Require human approval before touching protected paths.",
                    "priority": "p0",
                })
        blob = "\n".join(target_files)
        for tok in FORBIDDEN_TOKENS:
            if tok in blob:
                issues.append({
                    "area": "technical",
                    "risk_level": "high",
                    "impact": f"Forbidden token referenced: {tok}",
                    "fix": "Remove bypass token and fix root cause instead.",
                    "priority": "p0",
                })

    return issues


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-json", required=True)
    parser.add_argument("--triage-json", default="")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    plan = json.loads(Path(args.plan_json).read_text(encoding="utf-8"))
    triage = {}
    if args.triage_json and Path(args.triage_json).is_file():
        triage = json.loads(Path(args.triage_json).read_text(encoding="utf-8"))

    keys = triage.get("playbook_keys", []) if isinstance(triage, dict) else []
    missing_playbooks = [k for k in keys if not playbook_exists(k)]

    issues = deterministic_checks(plan)
    result = {
        "playbooks_used": keys,
        "missing_playbooks": missing_playbooks,
        "deterministic_weak_points": issues,
    }
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[Playbooks] deterministic issues={len(issues)}, missing_playbooks={len(missing_playbooks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
