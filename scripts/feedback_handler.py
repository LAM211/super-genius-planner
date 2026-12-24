#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / "config" / "policy.json"
DEFAULT_SCHEMA = ROOT / "schemas" / "feedback-payload.schema.json"

REQUIRED_FIELDS = (
    "target_repo",
    "plan_id",
    "hub_run_id",
    "hub_run_url",
    "failed_stage",
    "error_category",
    "error_summary",
    "attempt_count",
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_payload(payload: dict, policy: dict) -> tuple[bool, str]:
    for field in REQUIRED_FIELDS:
        if field not in payload or payload[field] in (None, ""):
            return False, f"missing_field:{field}"

    max_bytes = int(policy.get("feedback_loop", {}).get("payload_max_bytes", 16384))
    size = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    if size > max_bytes:
        return False, f"payload_too_large:{size}>{max_bytes}"

    excerpt = payload.get("excerpt", "") or ""
    max_lines = int(policy.get("feedback_loop", {}).get("excerpt_max_lines", 40))
    if len(excerpt.splitlines()) > max_lines:
        return False, f"excerpt_too_long:{len(excerpt.splitlines())}>{max_lines}"

    if payload.get("attempt_count", 0) > int(policy.get("limits", {}).get("max_replan_cycles", 3)):
        payload["is_human_only"] = True
        payload["human_only_reason"] = payload.get("human_only_reason") or "none"

    if payload.get("is_human_only"):
        return True, "human_only"

    return True, "ok"


def should_block(payload: dict, policy: dict) -> tuple[bool, str]:
    human_only_reasons = set(policy.get("feedback_loop", {}).get("human_only_reasons", []))
    if payload.get("is_human_only"):
        return True, payload.get("human_only_reason", "human_only")

    if payload.get("error_category") in human_only_reasons:
        return True, payload["error_category"]

    max_cycles = int(policy.get("limits", {}).get("max_replan_cycles", 3))
    if int(payload.get("attempt_count", 0)) >= max_cycles:
        return True, "max_replan_cycles_reached"

    return False, "ok"


def decide(payload: dict, policy: dict) -> dict:
    ok, reason = validate_payload(payload, policy)
    if not ok:
        return {"action": "ignore", "reason": reason}

    blocked, block_reason = should_block(payload, policy)
    if blocked:
        return {"action": "block_for_human", "reason": block_reason, "suggested_action": "block_for_human"}

    return {"action": "replan_tasks", "reason": "ok", "suggested_action": "replan_tasks"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload-path", required=True)
    parser.add_argument("--policy-path", default=str(DEFAULT_POLICY))
    parser.add_argument("--github-output", default="")
    args = parser.parse_args()

    payload = json.loads(Path(args.payload_path).read_text(encoding="utf-8"))
    policy = load_json(Path(args.policy_path))
    result = decide(payload, policy)

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write(f"action={result['action']}\n")
            fh.write(f"reason={result['reason']}\n")
            fh.write(f"suggested_action={result.get('suggested_action','')}\n")

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
