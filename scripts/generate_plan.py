#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
from call_llm_pool import call_llm,RunBudget
from context_builder import build_context
from plan_validation import validate_plan
from run_playbooks import deterministic_checks

ROOT=Path(__file__).resolve().parents[1];PROMPTS=ROOT/"prompts"
def load_prompt(name):return (PROMPTS/name).read_text(encoding="utf-8")
def strip_code_fence(text):
 t=text.strip()
 if t.startswith("```"):
  lines=t.splitlines();lines=lines[1:] if lines and lines[0].startswith("```") else lines
  if lines and lines[-1].strip()=="```":lines=lines[:-1]
  return "\n".join(lines).strip()
 return t
def parse_json_output(text,label):
 try:return json.loads(strip_code_fence(text))
 except json.JSONDecodeError as e:raise ValueError(f"{label}: invalid JSON: {e}")
def call_llm_json(task,system,user,provider,label,budget,attempts=1):
 prompt=user
 for attempt in range(attempts):
  raw=call_llm(task,system,prompt,provider,budget=budget); 
  try:
   data=parse_json_output(raw,label)
   if not isinstance(data,dict):raise ValueError("expected JSON object")
   return data
  except ValueError:
   if attempt+1==attempts:raise
   prompt=user+"\nReturn one complete compact JSON object only. Do not add commentary."
def main():
 p=argparse.ArgumentParser();p.add_argument("--issue-json",required=True);p.add_argument("--out-triage",required=True);p.add_argument("--out-plan",required=True);p.add_argument("--provider",default="auto");a=p.parse_args()
 budget=RunBudget()\n issue=json.loads(Path(a.issue_json).read_text(encoding="utf-8"));ctx=build_context(issue)
 triage=call_llm_json("triage",load_prompt("analyzer.md"),ctx,a.provider,"triage",budget)
 if triage.get("status") not in ("ready","needs_info"):raise ValueError("Invalid triage status")
 if triage.get("complexity") not in ("simple","standard","complex"):raise ValueError("Invalid triage complexity")
 if triage.get("section_mode") not in ("4","7","7+"):raise ValueError("Invalid triage section mode")
 if not isinstance(triage.get("questions",[]),list) or len(triage.get("questions",[]))>5:raise ValueError("Invalid triage questions")
 if not isinstance(triage.get("playbook_keys",[]),list):raise ValueError("Invalid triage playbook list")
 Path(a.out_triage).write_text(json.dumps(triage,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 if triage.get("status")=="needs_info":return 0
 plan_user=ctx+"\nTRIAGE:\n"+json.dumps(triage,ensure_ascii=False,separators=(",",":"))
 plan=call_llm_json("plan_json",load_prompt("prompt-maker.md"),plan_user,a.provider,"plan",budget)
 validate_plan(plan)
 deterministic_issues=deterministic_checks(plan)
 if deterministic_issues:raise ValueError("Deterministic playbook gate failed: "+json.dumps(deterministic_issues,ensure_ascii=False))
 missing=[k for k in triage.get("playbook_keys",[]) if not (ROOT/"playbooks"/(k+".md")).is_file()]
 if missing:raise ValueError("Required playbooks missing: "+", ".join(missing))
 if triage.get("complexity")=="complex" or plan.get("risk_level")=="high":
  critic=call_llm_json("critic",load_prompt("weak-point-critic.md"),json.dumps(plan,ensure_ascii=False,separators=(",",":")),a.provider,"critic",budget,attempts=1)
  plan.setdefault("weak_points",[]).extend(critic.get("additional_weak_points",[]))
  plan.setdefault("verification_checklist",[]).extend(critic.get("additional_verification",[]))
  plan.setdefault("open_questions",[]).extend(critic.get("open_questions",[]))
  if critic.get("risk_level")=="high":plan["risk_level"]="high"
  validate_plan(plan)
 Path(a.out_plan).write_text(json.dumps(plan,indent=2,ensure_ascii=False)+"\n",encoding="utf-8");return 0
if __name__=="__main__":raise SystemExit(main())
