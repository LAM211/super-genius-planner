#!/usr/bin/env python3
import argparse
import json
import os
import re
import sys
from pathlib import Path


FIELD_PATTERNS = {
    "target_repo": r"###\s*Target Repo\s*\n+(.+?)(?=\n###|\Z)",
    "request_type": r"###\s*Request Type\s*\n+(.+?)(?=\n###|\Z)",
    "complexity_mode": r"###\s*Complexity Mode\s*\n+(.+?)(?=\n###|\Z)",
    "rough_idea": r"###\s*Rough Idea\s*/\s*Problem\s*\n+(.+?)(?=\n###|\Z)",
    "constraints": r"###\s*Constraints\s*\n+(.+?)(?=\n###|\Z)",
    "existing_context": r"###\s*Existing Context\s*(?:/\s*Files)?\s*\n+(.+?)(?=\n###|\Z)",
    "priority": r"###\s*Priority\s*\n+(.+?)(?=\n###|\Z)",
}

SECRET_PATTERNS = [
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"sk-[A-Za-z0-9]{20,}",
    r"AIza[0-9A-Za-z\-_]{20,}",
    r"(?i)(password|secret|token|keystore)\s*[:=]\s*\S+",
]


def extract_field(body: str, key: str) -> str:
    match = re.search(FIELD_PATTERNS[key], body, re.DOTALL)
    if not match:
        return ""
    value = match.group(1).strip()
    if value in ("_No response_", "None", "none"):
        return ""
    return value


def detect_secret_leak(text: str):
    for pattern in SECRET_PATTERNS:
        if re.search(pattern, text):
            return True
    return False


def parse_issue_body(body: str) -> dict:
    data = {k: extract_field(body, k) for k in FIELD_PATTERNS}
    data["has_secret_leak"] = detect_secret_leak(body)
    data["raw_length"] = len(body)
    return data


def validate_trigger(issue: dict, policy: dict) -> tuple[bool, str]:
    trigger = policy.get("trigger", {})
    if trigger.get("owner_only", True):
        allowed = set(trigger.get("allowed_actors", []))
        actor = issue.get("user", {}).get("login", "")
        if allowed and actor not in allowed:
            return False, f"actor_not_allowed:{actor}"

    labels = {lbl.get("name") for lbl in issue.get("labels", [])}
    request_label = policy.get("labels", {}).get("request", "plan:request")
    require_label = trigger.get("require_label", False)

    if require_label and request_label not in labels:
        return False, f"missing_label:{request_label}"

    if not require_label and request_label not in labels:
        return False, f"missing_label:{request_label}"

    return True, "ok"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event-path", required=True)
    parser.add_argument("--policy-path", default="config/policy.json")
    parser.add_argument("--github-output", default="")
    args = parser.parse_args()

    event = json.loads(Path(args.event_path).read_text(encoding="utf-8"))
    policy = json.loads(Path(args.policy_path).read_text(encoding="utf-8"))
    issue = event.get("issue", {})

    allowed, reason = validate_trigger(issue, policy)
    data = parse_issue_body(issue.get("body", "") or "")

    if data["has_secret_leak"]:
        allowed = False
        reason = "secret_leak_detected"

    outputs = {
        "allowed": str(allowed).lower(),
        "reason": reason,
        "issue_number": str(issue.get("number", "")),
        "target_repo": data["target_repo"],
        "request_type": data["request_type"],
        "complexity_mode": data["complexity_mode"] or "auto",
        "rough_idea": data["rough_idea"],
        "constraints": data["constraints"],
        "existing_context": data["existing_context"],
        "priority": data["priority"] or "Normal",
    }

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            for k, v in outputs.items():
                safe_v = v.replace("\n", " ").replace("\r", " ")
                fh.write(f"{k}={safe_v}\n")

    print(json.dumps(outputs, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
