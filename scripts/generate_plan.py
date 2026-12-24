#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

from call_llm_pool import call_llm

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"


def load_prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def strip_code_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return t


def parse_json_output(text: str, label: str) -> dict:
    cleaned = strip_code_fence(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"{label}: invalid JSON output: {e}\n---RAW---\n{cleaned[:1200]}")


def build_user_context(issue: dict) -> str:
    return (
        f"target_repo: {issue.get('target_repo','')}\n"
        f"request_type: {issue.get('request_type','')}\n"
        f"complexity_mode: {issue.get('complexity_mode','auto')}\n"
        f"rough_idea: {issue.get('rough_idea','')}\n"
        f"constraints: {issue.get('constraints','')}\n"
        f"existing_context: {issue.get('existing_context','')}\n"
        f"priority: {issue.get('priority','Normal')}\n"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue-json", required=True)
    parser.add_argument("--out-triage", required=True)
    parser.add_argument("--out-plan", required=True)
    parser.add_argument("--provider", default="auto")
    args = parser.parse_args()

    issue = json.loads(Path(args.issue_json).read_text(encoding="utf-8"))
    user_ctx = build_user_context(issue)

    triage_sys = load_prompt("analyzer.md")
    triage_raw = call_llm("triage", triage_sys, user_ctx, args.provider)
    triage = parse_json_output(triage_raw, "triage")
    Path(args.out_triage).write_text(json.dumps(triage, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if triage.get("status") == "needs_info":
        print("[Planner] needs_info")
        return 0

    prompt_sys = load_prompt("prompt-maker.md")
    plan_user = user_ctx + "\nTRIAGE:\n" + json.dumps(triage, ensure_ascii=False)
    plan_raw = call_llm("plan_json", prompt_sys, plan_user, args.provider)
    plan = parse_json_output(plan_raw, "plan")

    if triage.get("complexity") == "complex" or plan.get("risk_level") == "high":
        critic_sys = load_prompt("weak-point-critic.md")
        critic_user = "PLAN:\n" + json.dumps(plan, ensure_ascii=False)
        try:
            critic_raw = call_llm("critic", critic_sys, critic_user, args.provider)
            critic = parse_json_output(critic_raw, "critic")
            plan.setdefault("weak_points", []).extend(critic.get("additional_weak_points", []))
            plan.setdefault("verification_checklist", []).extend(critic.get("additional_verification", []))
            if critic.get("open_questions"):
                plan.setdefault("open_questions", []).extend(critic["open_questions"])
            if critic.get("risk_level") == "high":
                plan["risk_level"] = "high"
        except Exception as e:
            print(f"[Planner] Critic skipped: {e}", file=sys.stderr)

    Path(args.out_plan).write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("[Planner] plan generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
