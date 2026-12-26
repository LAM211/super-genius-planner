#!/usr/bin/env python3
import argparse, json, re
from pathlib import Path

FIELD_PATTERNS = {
 "target_repo":r"###\s*Target Repo\s*\n+(.+?)(?=\n###|\Z)",
 "request_type":r"###\s*Request Type\s*\n+(.+?)(?=\n###|\Z)",
 "complexity_mode":r"###\s*Complexity Mode\s*\n+(.+?)(?=\n###|\Z)",
 "rough_idea":r"###\s*Rough Idea\s*/\s*Problem\s*\n+(.+?)(?=\n###|\Z)",
 "constraints":r"###\s*Constraints\s*\n+(.+?)(?=\n###|\Z)",
 "existing_context":r"###\s*Existing Context\s*(?:/\s*Files)?\s*\n+(.+?)(?=\n###|\Z)",
 "priority":r"###\s*Priority\s*\n+(.+?)(?=\n###|\Z)"
}
SECRET_PATTERNS=[r"ghp_[A-Za-z0-9]{20,}",r"github_pat_[A-Za-z0-9_]{20,}",r"sk-[A-Za-z0-9]{20,}",r"AIza[0-9A-Za-z\-_]{20,}",r"(?i)(password|secret|token|keystore)\s*[:=]\s*\S+"]

def extract_field(body,key):
 m=re.search(FIELD_PATTERNS[key],body,re.DOTALL)
 if not m:return ""
 v=m.group(1).strip()
 return "" if v in ("_No response_","None","none") else v

def detect_secret_leak(text):
 return any(re.search(p,text) for p in SECRET_PATTERNS)

def parse_issue_body(body):
 d={k:extract_field(body,k) for k in FIELD_PATTERNS};d["has_secret_leak"]=detect_secret_leak(body);d["raw_length"]=len(body);return d

def validate_trigger(issue,policy):
 trigger=policy.get("trigger",{}); actor=issue.get("user",{}).get("login","")
 allowed=set(trigger.get("allowed_actors",[]))
 if trigger.get("owner_only",True) and actor not in allowed:return False,"actor_not_allowed"
 labels={x.get("name") for x in issue.get("labels",[])}
 label=policy.get("labels",{}).get("request","plan:request")
 if trigger.get("require_label",True) and label not in labels:return False,"missing_label:"+label
 return True,"ok"

def main():
 p=argparse.ArgumentParser();p.add_argument("--event-path",required=True);p.add_argument("--policy-path",default="config/policy.json");p.add_argument("--github-output",default="");a=p.parse_args()
 event=json.loads(Path(a.event_path).read_text(encoding="utf-8"));policy=json.loads(Path(a.policy_path).read_text(encoding="utf-8"));issue=event.get("issue",{})
 allowed,reason=validate_trigger(issue,policy);data=parse_issue_body(issue.get("body","") or "")
 if event.get("sender",{}).get("login") not in set(policy.get("trigger",{}).get("allowed_actors",[])):allowed,reason=False,"event_sender_not_allowed"
 if data["has_secret_leak"]:allowed,reason=False,"secret_leak_detected"
 target=data["target_repo"].strip()
 if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",target):allowed,reason=False,"invalid_target_repo"
 allowlist=set(policy.get("target_repositories",{}).get("allowed",[]))
 if target not in allowlist:allowed,reason=False,"target_repo_not_allowlisted"
 outputs={"allowed":str(allowed).lower(),"reason":reason,"issue_number":str(issue.get("number","")),"target_repo":target,"request_type":data["request_type"],"complexity_mode":data["complexity_mode"] or "auto","rough_idea":data["rough_idea"],"constraints":data["constraints"],"existing_context":data["existing_context"],"priority":data["priority"] or "Normal"}
 if a.github_output:
  with open(a.github_output,"a",encoding="utf-8") as f:
   for k,v in outputs.items(): f.write(f"{k}={str(v).replace(chr(10),' ').replace(chr(13),' ')}\n")
 print(json.dumps(outputs,ensure_ascii=False));return 0
if __name__=="__main__":raise SystemExit(main())
