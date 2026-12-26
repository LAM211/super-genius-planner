#!/usr/bin/env python3
import argparse,json,re
from pathlib import Path
from plan_validation import validate_plan_semantics
ROOT=Path(__file__).resolve().parents[1];PLAYBOOKS=ROOT/"playbooks"
def deterministic_checks(plan):
 issues=[]
 try:validate_plan_semantics(plan)
 except ValueError as e:issues.append({"area":"architecture","risk_level":"critical","priority":"p0","impact":str(e),"fix":"Correct task IDs, dependencies and paths before publication."})
 blob=json.dumps(plan,ensure_ascii=False)
 if re.search(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{20,})",blob):issues.append({"area":"security","risk_level":"critical","priority":"p0","impact":"Credential-like string in plan","fix":"Remove it and rotate the exposed credential."})
 return issues
def main():
 p=argparse.ArgumentParser();p.add_argument("--plan-json",required=True);p.add_argument("--triage-json",default="");p.add_argument("--out",required=True);a=p.parse_args()
 plan=json.loads(Path(a.plan_json).read_text());triage=json.loads(Path(a.triage_json).read_text()) if a.triage_json and Path(a.triage_json).is_file() else {}
 keys=triage.get("playbook_keys",[]);missing=[k for k in keys if not (PLAYBOOKS/(k+".md")).is_file()]
 issues=deterministic_checks(plan)
 result={"playbooks_used":keys,"missing_playbooks":missing,"deterministic_weak_points":issues}
 Path(a.out).write_text(json.dumps(result,indent=2)+"\n")
 if missing or issues:return 1
 return 0
if __name__=="__main__":raise SystemExit(main())
