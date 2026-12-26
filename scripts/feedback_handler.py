#!/usr/bin/env python3
import argparse,json
from pathlib import Path
try:
    from .plan_validation import validate_schema
except ImportError:
    from plan_validation import validate_schema
ROOT=Path(__file__).resolve().parents[1]
def validate_payload(payload,policy):
 if not isinstance(payload,dict):return False,"payload_not_object"
 try:validate_schema(payload,ROOT/"schemas"/"feedback-payload.schema.json")
 except Exception as e:return False,"schema_invalid:"+str(e)[:300]
 allowed=set(policy.get("target_repositories",{}).get("allowed",[]))
 if payload.get("target_repo") not in allowed:return False,"target_repo_not_allowlisted"
 size=len(json.dumps(payload,ensure_ascii=False).encode())
 if size>int(policy.get("feedback_loop",{}).get("payload_max_bytes",16384)):return False,"payload_too_large"
 if len((payload.get("excerpt") or "").splitlines())>int(policy.get("feedback_loop",{}).get("excerpt_max_lines",40)):return False,"excerpt_too_long"
 return True,"ok"
def decide(payload,policy):
 ok,reason=validate_payload(payload,policy)
 if not ok:return {"action":"ignore","reason":reason}
 reasons=set(policy.get("feedback_loop",{}).get("human_only_reasons",[]))
 if payload.get("is_human_only") or payload.get("error_category") in reasons:return {"action":"block_for_human","reason":payload.get("human_only_reason") or payload.get("error_category")}
 if payload.get("attempt_count",0)>=int(policy.get("limits",{}).get("max_replan_cycles",3)):return {"action":"block_for_human","reason":"max_replan_cycles_reached"}
 return {"action":"replan_tasks","reason":"validated"}
def main():
 p=argparse.ArgumentParser();p.add_argument("--payload-path",required=True);p.add_argument("--policy-path",default=str(ROOT/"config/policy.json"));p.add_argument("--github-output",default="");a=p.parse_args()
 result=decide(json.loads(Path(a.payload_path).read_text()),json.loads(Path(a.policy_path).read_text()))
 if a.github_output:
  with open(a.github_output,"a") as f:
   for k,v in result.items():f.write(f"{k}={v}\n")
 print(json.dumps(result));return 0 if result["action"]!="ignore" else 1
if __name__=="__main__":raise SystemExit(main())
