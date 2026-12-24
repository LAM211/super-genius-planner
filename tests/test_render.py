import json
import tempfile
import unittest
from pathlib import Path

from scripts.render_outputs import (
    build_tasks_json,
    render_html_report,
    render_master_prompt,
    render_spec_draft,
)

SAMPLE_PLAN = {
    "summary": "Sample plan summary for testing.",
    "assumptions": ["Assumption A"],
    "master_prompt": {
        "section_mode": "7",
        "role": "Principal Engineer",
        "context_goal": "Build a test feature.",
        "comparison": {"working": "W", "failing": "F"},
        "reasoning_process": ["Analyze", "Fix", "Verify"],
        "constraints": ["No secrets"],
        "edge_cases": ["Offline"],
        "output_format": ["Diff", "Verification"],
        "self_critique": ["Check security"],
    },
    "phases": [
        {
            "id": "P1",
            "title": "Phase 1",
            "goal": "Core",
            "tasks": [
                {
                    "id": "T01",
                    "title": "Create UI",
                    "priority": "must",
                    "depends_on": [],
                    "goal": "UI shell",
                    "allowed_paths": ["src/**"],
                    "acceptance_criteria": ["Builds"],
                    "verification": ["npm run build"],
                    "max_attempts": 3,
                }
            ],
        }
    ],
    "weak_points": [
        {
            "area": "security",
            "risk_level": "medium",
            "impact": "Risk",
            "fix": "Fix",
            "priority": "p1",
        }
    ],
    "verification_checklist": ["Build passes"],
    "diagram_spec": {
        "title": "Flow",
        "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
        "edges": [{"from": "a", "to": "b"}],
    },
    "open_questions": [],
    "risk_level": "medium",
}


class RenderTests(unittest.TestCase):
    def test_render_master_prompt_contains_sections(self):
        text = render_master_prompt(SAMPLE_PLAN)
        self.assertIn("ROLE", text)
        self.assertIn("REASONING", text)
        self.assertIn("SELF-CRITIQUE", text)

    def test_render_spec_draft_contains_summary(self):
        text = render_spec_draft(SAMPLE_PLAN, "plan-1", "LAM211/test")
        self.assertIn("Sample plan summary", text)
        self.assertIn("plan-1", text)

    def test_build_tasks_json_shape(self):
        tasks = build_tasks_json(SAMPLE_PLAN, 1, "LAM211/test", "2026-01-01T00:00:00+00:00")
        self.assertEqual(tasks["plan_id"], "plan-1")
        self.assertEqual(tasks["target_repo"], "LAM211/test")
        self.assertEqual(len(tasks["tasks"]), 1)
        self.assertEqual(tasks["tasks"][0]["status"], "pending")
        self.assertIn("forbidden_paths", tasks["guardrails"])

    def test_render_html_contains_svg_and_tables(self):
        tasks = build_tasks_json(SAMPLE_PLAN, 1, "LAM211/test", "2026-01-01T00:00:00+00:00")
        html = render_html_report(SAMPLE_PLAN, "plan-1", "LAM211/test", tasks)
        self.assertIn("<svg", html)
        self.assertIn("Weak Points", html)
        self.assertIn("T01", html)


if __name__ == "__main__":
    unittest.main()
