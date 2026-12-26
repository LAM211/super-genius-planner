#!/usr/bin/env python3
"""Disabled-by-default publisher. Requires exact Owner allowlist and preserves unrelated files."""
import argparse,base64,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLAN_FILES=("REPORT.html","MASTER_PROMPT.md","AGENT_PROMPT.md","TASKS.json","SPEC_DRAFT.md")
def run(cmd,cwd,check=True):return subprocess.run(cmd,cwd=str(cwd),check=check,text=True,capture_output=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--target-repo",required=True);p.add_argument("--out-dir",required=True);p.add_argument("--issue-number",type=int,required=True);p.add_argument("--branch",default="");p.add_argument("--token-env",default="PLANNER_SUPER_TOKEN");p.add_argument("--github-output",default="");a=p.parse_args()
 policy=json.loads((ROOT/"config/policy.json").read_text())
 allowed=set(policy.get("target_repositories",{}).get("allowed",[]))
 if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",a.target_repo) or a.target_repo not in allowed:
  print("[Publish] Blocked: target repository is not Owner-allowlisted.",file=sys.stderr);return 1
 if not policy.get("target_repositories",{}).get("default_publication_enabled",False):
  print("[Publish] Blocked: publication is disabled by default.",file=sys.stderr);return 1
 token=os.getenv(a.token_env,"").strip()
 if not token:return 1
 out=Path(a.out_dir);files=[f for f in PLAN_FILES if (out/f).is_file()]
 if len(files)!=len(PLAN_FILES):print("[Publish] Blocked: expected five generated artifacts.",file=sys.stderr);return 1
 work=Path("/tmp")/("sgp-target-"+str(a.issue_number))
 if work.exists():return 1
 url=f"https://github.com/{a.target_repo}.git"
 auth=base64.b64encode(("x-access-token:"+token).encode()).decode()
 clone=run(["git","-c","http.extraheader=AUTHORIZATION: basic "+auth,"clone","--depth","1",url,str(work)],Path("/tmp"),False)
 if clone.returncode:return 1
 rel=Path("docs")/"plans"/f"plan-{a.issue_number}";dest=work/rel;dest.mkdir(parents=True,exist_ok=True)
 for f in files:(dest/f).write_bytes((out/f).read_bytes())
 run(["git","config","user.name","Super Genius Planner Bot"],work);run(["git","config","user.email","planner-bot@users.noreply.github.com"],work)
 run(["git","add","--",str(rel)],work)
 if run(["git","diff","--cached","--quiet"],work,False).returncode==0:return 0
 run(["git","checkout","-b",a.branch or f"plan/issue-{a.issue_number}"],work)
 run(["git","commit","-m",f"docs(plan): add plan-{a.issue_number}"],work)
 pushed=run(["git","push","origin","HEAD"],work,False)
 if pushed.returncode:print(pushed.stderr,file=sys.stderr);return 1
 return 0
if __name__=="__main__":raise SystemExit(main())
