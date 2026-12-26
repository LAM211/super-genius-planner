import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import generate_plan


def valid_plan(risk_level="low"):
    return {
        "summary": "A sufficiently detailed sample plan.",
        "assumptions": [],
        "master_prompt": {
            "section_mode": "4",
            "role": "Planner",
            "context_goal": "Produce a safe plan.",
            "reasoning_process": [],
            "constraints": [],
            "output_format": []
        },
        "phases": [{
            "id": "P1",
            "title": "Prepare",
            "goal": "Prepare the project.",
            "tasks": [{
                "id": "T01",
                "title": "Review README",
                "goal": "Review current documentation.",
                "allowed_paths": ["README.md"],
                "acceptance_criteria": ["Review is complete."],
                "verification": ["Check the README."]
            }]
        }],
        "weak_points": [],
        "verification_checklist": ["Review generated outputs."],
        "diagram_spec": {"title": "Plan", "nodes": [], "edges": []},
        "risk_level": risk_level
    }


def ready_triage(complexity="simple"):
    return {
        "status": "ready",
        "complexity": complexity,
        "section_mode": "4",
        "questions": [],
        "playbook_keys": []
    }


class PlannerPipelineTests(unittest.TestCase):
    def _run(self, triage, plan, critic=None):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
            issue = root / "issue.json"
            triage_out = root / "triage.json"
            plan_out = root / "plan.json"
            issue.write_text(json.dumps({
                "target_repo": "owner/repo",
                "request_type": "documentation",
                "rough_idea": "Improve documentation"
            }), encoding="utf-8")
            argv = ["generate_plan.py", "--issue-json", str(issue),
                    "--out-triage", str(triage_out), "--out-plan", str(plan_out)]
            responses = [triage, plan]
            if critic is not None:
                responses.append(critic)
            with patch.object(sys, "argv", argv), patch.object(
                generate_plan, "call_llm_json", side_effect=responses
            ) as llm:
                result = generate_plan.main()
        return result, triage_out, plan_out, llm, root, tmp

    def test_ready_request_runs_triage_plan_and_writes_valid_plan(self):
        result, triage_out, plan_out, llm, root, tmp = self._run(
            ready_triage(), valid_plan()
        )
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(triage_out.read_text())["status"], "ready")
        self.assertEqual(json.loads(plan_out.read_text())["summary"],
                         "A sufficiently detailed sample plan.")
        self.assertEqual([c.args[0] for c in llm.call_args_list],
                         ["triage", "plan_json"])
        self.assertIs(llm.call_args_list[0].args[5],
                      llm.call_args_list[1].args[5])
        tmp.cleanup()

    def test_needs_info_stops_before_plan_generation(self):
        triage = {
            "status": "needs_info",
            "complexity": "simple",
            "section_mode": "4",
            "questions": ["Which platform is targeted?"],
            "playbook_keys": []
        }
        result, triage_out, plan_out, llm, root = self._run(triage, valid_plan())
        self.assertEqual(result, 0)
        self.assertTrue(triage_out.exists())
        self.assertFalse(plan_out.exists())
        self.assertEqual(llm.call_count, 1)
        tmp.cleanup()

    def test_complex_high_risk_plan_runs_critic_with_same_budget(self):
        critic = {
            "additional_weak_points": [],
            "additional_verification": ["Run recovery tests."],
            "open_questions": [],
            "risk_level": "medium"
        }
        result, triage_out, plan_out, llm, root = self._run(
            ready_triage("complex"), valid_plan("high"), critic
        )
        self.assertEqual(result, 0)
        self.assertEqual([c.args[0] for c in llm.call_args_list],
                         ["triage", "plan_json", "critic"])
        budgets = [c.args[5] for c in llm.call_args_list]
        self.assertTrue(all(b is budgets[0] for b in budgets))
        saved = json.loads(plan_out.read_text())
        self.assertIn("Run recovery tests.", saved["verification_checklist"])
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
