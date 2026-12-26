#!/usr/bin/env python3
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path
try:
    from .prompt_compiler import compile_prompt
except ImportError:
    from prompt_compiler import compile_prompt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


def md_list(items, bullet="- "):
    if not items:
        return "_None_"
    return "\n".join(f"{bullet}{str(i)}" for i in items)


def render_master_prompt(plan: dict) -> str:
    mp = plan.get("master_prompt", {})
    mode = mp.get("section_mode", "7")
    parts = ["# Master Prompt — Super Genius Planner", "",
             f"**Section Mode:** {mode}", "",
             "## 1. ROLE\n" + str(mp.get("role", "")),
             "## 2. CONTEXT & GOAL\n" + str(mp.get("context_goal", "")),
             "## 3. REASONING / PROCESS\n" + md_list(mp.get("reasoning_process", [])),
             "## 4. CONSTRAINTS\n" + md_list(mp.get("constraints", []))]
    if mode in ("7", "7+"):
        comp = mp.get("comparison") or {}
        if comp:
            parts.append("## EXAMPLES / COMPARISON")
            for key in ("working", "failing", "desired", "undesired"):
                if comp.get(key):
                    parts.append(f"- **{key.title()}:** {comp[key]}")
        parts.append("## EDGE CASES\n" + md_list(mp.get("edge_cases", [])))
        parts.append("## SELF-CRITIQUE & REFINE\n" + md_list(mp.get("self_critique", [])))
    parts.append("## OUTPUT FORMAT\n" + md_list(mp.get("output_format", [])))
    if mode == "7+":
        if mp.get("phase_gate"):
            parts.append("## PHASE GATE\n" + str(mp["phase_gate"]))
        if mp.get("guardrails"):
            parts.append("## GUARDRAILS\n" + md_list(mp["guardrails"]))
        if mp.get("verification_rollback"):
            parts.append("## VERIFICATION & ROLLBACK\n" + md_list(mp["verification_rollback"]))
    parts.extend(["---", "## Assumptions\n" + md_list(plan.get("assumptions", [])),
                  "## Open Questions\n" + md_list(plan.get("open_questions", []))])
    return "\n\n".join(parts)

def render_spec_draft(plan: dict, plan_id: str, target_repo: str) -> str:
    lines = []
    lines.append("# SPEC Draft — Super Genius Planner")
    lines.append(f"**Plan ID:** {plan_id}")
    lines.append(f"**Target Repo:** {target_repo}")
    lines.append(f"**Risk Level:** {plan.get('risk_level','medium')}")
    lines.append("")
    lines.append("## 1. Summary\n" + str(plan.get("summary", "")))
    lines.append("## 2. Assumptions\n" + md_list(plan.get("assumptions", [])))
    phases_text = []
    for ph in plan.get("phases", []):
        phases_text.append(f"### {ph.get('id')} — {ph.get('title')}")
        phases_text.append(str(ph.get("goal", "")))
        for t in ph.get("tasks", []):
            phases_text.append(f"- **{t.get('id')}** {t.get('title')} ({t.get('priority','must')})")
    lines.append("## 3. Phases & Tasks\n" + ("\n".join(phases_text) if phases_text else "_None_"))
    wp_lines = []
    for wp in plan.get("weak_points", []):
        wp_lines.append(f"- [{wp.get('priority','p2')}/{wp.get('risk_level','medium')}] {wp.get('area')}: {wp.get('impact')} → Fix: {wp.get('fix')}")
    lines.append("## 4. Weak Points & Fixes\n" + ("\n".join(wp_lines) if wp_lines else "_None_"))
    lines.append("## 5. Verification Checklist\n" + md_list(plan.get("verification_checklist", [])))
    lines.append("## 6. Open Questions\n" + md_list(plan.get("open_questions", [])))
    return "\n\n".join(lines)


def build_tasks_json(plan: dict, issue_number: int, target_repo: str, now_iso: str) -> dict:
    guardrails = {
        "forbidden_paths": [
            ".github/workflows/**",
            "scripts/**",
            "apps-registry.json",
            "*.keystore",
            "*.jks",
        ],
        "rules": [
            "Do not delete or weaken tests, lint, schema, or validators.",
            "Do not hardcode secrets.",
            "Ask before guessing missing requirements.",
            "Do not bypass phase gates.",
            "Do not downgrade versionCode.",
            "Do not weaken preflight or diff guard.",
        ],
    }
    policy = json.loads((ROOT / "config" / "policy.json").read_text(encoding="utf-8"))
    max_attempts_limit = int(policy.get("limits", {}).get("max_attempts_per_task", 3))
    if max_attempts_limit < 1:
        raise ValueError("max_attempts_per_task must be at least 1")

    tasks = []
    for ph in plan.get("phases", []):
        for t in ph.get("tasks", []):
            ver = t.get("verification", [])
            if isinstance(ver, str):
                ver = [ver]
            acc = t.get("acceptance_criteria", [])
            if isinstance(acc, str):
                acc = [acc]
            tasks.append({
                "id": t.get("id", "T01"),
                "phase": ph.get("id", "Phase"),
                "title": t.get("title", ""),
                "priority": t.get("priority", "must"),
                "status": "pending",
                "depends_on": t.get("depends_on", []),
                "goal": t.get("goal", ""),
                "allowed_paths": t.get("allowed_paths", []),
                "context_files": t.get("context_files", []),
                "acceptance_criteria": acc,
                "verification": ver,
                "max_attempts": min(max(1, int(t.get("max_attempts", max_attempts_limit))), max_attempts_limit),
                "attempts": 0,
                "notes": t.get("notes", ""),
            })
    return {
        "plan_id": f"plan-{issue_number}",
        "planner_issue_number": issue_number,
        "target_repo": target_repo,
        "rev": 1,
        "status": "draft",
        "created_at": now_iso,
        "updated_at": now_iso,
        "guardrails": guardrails,
        "open_questions": plan.get("open_questions", []),
        "tasks": tasks,
    }


def _svg_diagram(spec: dict) -> str:
    nodes = spec.get("nodes", [])[:25]
    edges = spec.get("edges", [])[:35]
    width, height = 820, 420
    pos = {}
    n = max(len(nodes), 1)
    cols = min(4, n)
    rows = (n + cols - 1) // cols
    cell_w = width // cols
    cell_h = max(90, height // max(rows, 1))
    for i, nd in enumerate(nodes):
        r, c = divmod(i, cols)
        x = c * cell_w + cell_w // 2
        y = 60 + r * cell_h
        pos[nd.get("id")] = (x, y)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#f8fafc" rx="10"/>',
        f'<text x="{width//2}" y="30" fill="#1e1b4b" font-size="15" font-weight="bold" text-anchor="middle">{html.escape(spec.get("title","Plan Diagram"))}</text>',
    ]
    for e in edges:
        a, b = pos.get(e.get("from")), pos.get(e.get("to"))
        if not a or not b:
            continue
        parts.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#64748b" stroke-width="1.6"/>')
    for nd in nodes:
        x, y = pos[nd.get("id")]
        label = html.escape(str(nd.get("label", ""))[:28])
        parts.append(f'<rect x="{x-72}" y="{y-20}" width="144" height="40" rx="6" fill="#eef2ff" stroke="#4f46e5"/>')
        parts.append(f'<text x="{x}" y="{y+5}" fill="#1e1b4b" font-size="11" text-anchor="middle">{label}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_html_report(plan: dict, plan_id: str, target_repo: str, tasks: dict) -> str:
    wp_rows = []
    for wp in plan.get("weak_points", []):
        wp_rows.append(
            "<tr>"
            f"<td>{html.escape(str(wp.get('area','')))}</td>"
            f"<td>{html.escape(str(wp.get('risk_level','')))}</td>"
            f"<td>{html.escape(str(wp.get('impact','')))}</td>"
            f"<td>{html.escape(str(wp.get('fix','')))}</td>"
            f"<td>{html.escape(str(wp.get('priority','')))}</td>"
            "</tr>"
        )

    phase_rows = []
    for ph in plan.get("phases", []):
        for t in ph.get("tasks", []):
            _ver = t.get("verification", [])
            if isinstance(_ver, str):
                _ver = [_ver]
            phase_rows.append(
                "<tr>"
                f"<td>{html.escape(str(ph.get('id','')))}</td>"
                f"<td>{html.escape(str(t.get('id','')))}</td>"
                f"<td>{html.escape(str(t.get('title','')))}</td>"
                f"<td>{html.escape(str(t.get('priority','')))}</td>"
                f"<td>{html.escape(', '.join(_ver))}</td>"
                "</tr>"
            )

    checklist = "".join(f"<li>{html.escape(str(x))}</li>" for x in plan.get("verification_checklist", []))
    assumptions = "".join(f"<li>{html.escape(str(x))}</li>" for x in plan.get("assumptions", []))
    open_q = "".join(f"<li>{html.escape(str(x))}</li>" for x in plan.get("open_questions", []))
    svg = _svg_diagram(plan.get("diagram_spec", {}))

    return f"""<!DOCTYPE html>
<html lang="my"><head><meta charset="UTF-8">
<title>Super Genius Planner Report — {html.escape(plan_id)}</title>
<style>
@page {{ size: A4; margin: 12mm; }}
body {{ font-family: "Noto Sans Myanmar","Padauk",Arial,sans-serif; color:#0f172a; padding:20px; line-height:1.6; font-size:12.5px; }}
h1 {{ font-size:19px; color:#1e1b4b; }}
h2 {{ font-size:14.5px; color:#1e1b4b; border-left:4px solid #4f46e5; padding-left:10px; margin-top:20px; }}
table {{ width:100%; border-collapse:collapse; font-size:11.5px; margin:8px 0; }}
th,td {{ border:1px solid #cbd5e1; padding:6px 8px; text-align:left; vertical-align:top; }}
th {{ background:#eef2ff; color:#1e1b4b; }}
.meta {{ background:#f8fafc; border:1px solid #cbd5e1; border-radius:8px; padding:10px 14px; margin-bottom:14px; }}
.diagram {{ border:1px solid #cbd5e1; border-radius:10px; padding:8px; background:#f8fafc; text-align:center; }}
@media print {{ body {{ padding:0; }} .meta, th {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style></head><body>
<h1>Super Genius Planner — Plan Report</h1>
<div class="meta">
<strong>Plan ID:</strong> {html.escape(plan_id)} &nbsp;|&nbsp;
<strong>Target Repo:</strong> {html.escape(target_repo)} &nbsp;|&nbsp;
<strong>Risk:</strong> {html.escape(str(plan.get('risk_level','medium')))} &nbsp;|&nbsp;
<strong>Tasks:</strong> {len(tasks.get('tasks', []))}
</div>
<h2>1. Summary</h2><p>{html.escape(str(plan.get('summary','')))}</p>
<h2>2. Assumptions</h2><ul>{assumptions or '<li>None</li>'}</ul>
<h2>3. Architecture Diagram</h2>
<div class="diagram">{svg}</div>
<h2>4. Phases &amp; Tasks</h2>
<table><thead><tr><th>Phase</th><th>Task</th><th>Title</th><th>Priority</th><th>Verification</th></tr></thead><tbody>{''.join(phase_rows)}</tbody></table>
<h2>5. Weak Points &amp; Fixes</h2>
<table><thead><tr><th>Area</th><th>Risk</th><th>Impact</th><th>Fix</th><th>Priority</th></tr></thead><tbody>{''.join(wp_rows)}</tbody></table>
<h2>6. Verification Checklist</h2><ul>{checklist or '<li>None</li>'}</ul>
<h2>7. Open Questions</h2><ul>{open_q or '<li>None</li>'}</ul>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-json", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--issue-number", type=int, required=True)
    parser.add_argument("--target-repo", required=True)
    args = parser.parse_args()

    plan = json.loads(Path(args.plan_json).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

    (out_dir / "MASTER_PROMPT.md").write_text(render_master_prompt(plan), encoding="utf-8")
    (out_dir / "AGENT_PROMPT.md").write_text(compile_prompt(plan, "generic"), encoding="utf-8")
    (out_dir / "SPEC_DRAFT.md").write_text(render_spec_draft(plan, f"plan-{args.issue_number}", args.target_repo), encoding="utf-8")
    tasks = build_tasks_json(plan, args.issue_number, args.target_repo, now_iso)
    (out_dir / "TASKS.json").write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "REPORT.html").write_text(render_html_report(plan, f"plan-{args.issue_number}", args.target_repo, tasks), encoding="utf-8")
    print(f"[Render] Wrote 5 files to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
