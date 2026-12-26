#!/usr/bin/env python3
"""Normalize feedback events into the strict Hub payload contract."""
import json,re,sys
from pathlib import Path
from parse_issue import parse_issue_body

def main():
 event=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
 if event.get("event_name")=="issues":
  issue=event.get("issue",{}); parsed=parse_issue_body(issue.get("body") or "")
  target=parsed.get("target_repo","").strip()
  number=int(issue.get("number") or 0)
  payload={"target_repo":target,"planner_issue_number":number,"plan_id":f"plan-{number}",
   "hub_run_id":"owner-replan","hub_run_url":"https://github.com/"+event["repository"]["full_name"],
   "failed_stage":"unknown","error_category":"unknown","error_summary":"Owner requested a replan.",
   "attempt_count":0,"is_human_only":False,"human_only_reason":"none","suggested_action":"replan_tasks"}
 else:
  payload=event.get("client_payload",{})
 if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",str(payload.get("target_repo",""))):
  raise SystemExit("Invalid target_repo")
 Path(sys.argv[2]).write_text(json.dumps(payload,ensure_ascii=False)+"\n",encoding="utf-8")
if __name__=="__main__":main()
