#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd, cwd, check=True):
    return subprocess.run(cmd, cwd=str(cwd), check=check, text=True, capture_output=True)


def git(cwd, *args, check=True):
    return run(["git", *args], cwd=cwd, check=check)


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

    # --- FIX: check remote branch and reuse it ---
    remote_branch = git(
        work, "ls-remote", "--heads", "origin", branch, check=False
    ).stdout.strip()

    if remote_branch:
        # remote branch exists -> fetch and checkout it
        git(work, "fetch", "origin", branch)
        git(work, "checkout", "-B", branch, "FETCH_HEAD")
    else:
        # remote branch does not exist -> create new local branch from main
        git(work, "checkout", "-b", branch)
    # -------------------------------------------

    dest = work / "docs" / "plans" / f"plan-{args.issue_number}"
    dest.mkdir(parents=True, exist_ok=True)
    for fname in ("REPORT.html", "MASTER_PROMPT.md", "TASKS.json", "SPEC_DRAFT.md"):
        src = Path(args.out_dir) / fname
        if src.is_file():
            shutil.copy2(src, dest / fname)

    git(work, "add", str(dest))
    status = git(work, "status", "--porcelain").stdout.strip()
    if not status:
        print("[Publish] No changes to publish.")
        return 0

    git(work, "commit", "-m", f"docs(plan): add plan-{args.issue_number} outputs")

    # --- FIX: push with --force-with-lease after fetch ---
    push = git(work, "push", "--force-with-lease", "origin", branch, check=False)
    if push.returncode != 0:
        print(f"[Publish] ERROR push failed: {push.stderr}", file=sys.stderr)
        return 1
    # ----------------------------------------------------

    outputs = {
        "branch": branch,
        "target_repo": args.target_repo,
        "plan_dir": f"docs/plans/plan-{args.issue_number}",
    }
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            for k, v in outputs.items():
                fh.write(f"{k}={v}\n")

    print(json.dumps(outputs, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
