#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
 
PLAN_FILES = ("REPORT.html", "MASTER_PROMPT.md", "TASKS.json", "SPEC_DRAFT.md")
 
 
def run(cmd, cwd, check=True):
    return subprocess.run(cmd, cwd=str(cwd), check=check, text=True, capture_output=True)
 
 
def git(cwd, *args, check=True):
    return run(["git", *args], cwd=cwd, check=check)
 
 
def copy_plan_files(out_dir: Path, dest: Path):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for fname in PLAN_FILES:
        src = out_dir / fname
        if src.is_file():
            shutil.copy2(src, dest / fname)
 
 
def write_outputs(github_output: str, outputs: dict):
    if github_output:
        with open(github_output, "a", encoding="utf-8") as fh:
            for k, v in outputs.items():
                fh.write(f"{k}={v}\n")
    print(json.dumps(outputs, ensure_ascii=False))
 
 
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-repo", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--issue-number", type=int, required=True)
    parser.add_argument("--branch", default="")
    parser.add_argument("--token-env", default="PLANNER_SUPER_TOKEN")
    parser.add_argument("--github-output", default="")
    args = parser.parse_args()
 
    token = os.getenv(args.token_env, "").strip()
    if not token:
        print(f"[Publish] ERROR missing token env {args.token_env}", file=sys.stderr)
        return 1
 
    out_dir = Path(args.out_dir)
    if not any((out_dir / f).is_file() for f in PLAN_FILES):
        print(f"[Publish] ERROR no plan files in {out_dir}", file=sys.stderr)
        return 1
 
    branch = args.branch or f"plan/issue-{args.issue_number}"
    work = Path("/tmp") / f"planner-target-{args.issue_number}"
    if work.exists():
        shutil.rmtree(work)
 
    url = f"https://x-access-token:{token}@github.com/{args.target_repo}.git"
    res = run(["git", "clone", "--depth", "1", url, str(work)], cwd=Path("/tmp"), check=False)
    if res.returncode != 0:
        print(f"[Publish] ERROR clone failed: {res.stderr}", file=sys.stderr)
        return 1
 
    git(work, "config", "user.name", "Super Genius Planner Bot")
    git(work, "config", "user.email", "planner-bot@users.noreply.github.com")
 
    plan_rel = Path("docs") / "plans" / f"plan-{args.issue_number}"
    base = git(work, "rev-parse", "HEAD").stdout.strip()
    remote_ref = f"refs/remotes/origin/{branch}"
    outputs = {
        "branch": branch,
        "target_repo": args.target_repo,
        "plan_dir": str(plan_rel),
    }
 
    for attempt in range(1, 4):
        ls = git(work, "ls-remote", "--exit-code", "origin",
                 f"refs/heads/{branch}", check=False)
        err = ls.stderr.strip()
 
        if ls.returncode in (0, 2):  # 0 = branch exists, 2 = it does not
            start = base
            if ls.returncode == 0:
                fetch = git(work, "fetch", "--no-tags", "--depth=1", "origin",
                            f"+refs/heads/{branch}:{remote_ref}", check=False)
                start = remote_ref if fetch.returncode == 0 else None
                err = fetch.stderr.strip()
 
            if start:
                git(work, "checkout", "-f", "-B", branch, start)
                copy_plan_files(out_dir, work / plan_rel)
                git(work, "add", "-A", str(plan_rel))
 
                if git(work, "diff", "--cached", "--quiet", check=False).returncode == 0:
                    print("[Publish] No changes to publish.")
                    write_outputs(args.github_output, outputs)
                    return 0
 
                git(work, "commit", "-m",
                    f"docs(plan): update plan-{args.issue_number} outputs")
                push = git(work, "push", "origin",
                           f"HEAD:refs/heads/{branch}", check=False)
                if push.returncode == 0:
                    write_outputs(args.github_output, outputs)
                    return 0
                err = push.stderr.strip()
 
        print(f"[Publish] Attempt {attempt} failed: {err}", file=sys.stderr)
        if attempt < 3:
            time.sleep(2 * attempt)
 
    print("[Publish] ERROR push failed after retries", file=sys.stderr)
    return 1
 
 
if __name__ == "__main__":
    raise SystemExit(main())
 
