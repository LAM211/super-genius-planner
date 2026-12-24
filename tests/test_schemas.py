import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"


class SchemaFilesTests(unittest.TestCase):
    def test_schema_files_exist_and_are_valid_json(self):
        for name in (
            "plan-output.schema.json",
            "tasks.schema.json",
            "feedback-payload.schema.json",
        ):
            path = SCHEMAS / name
            self.assertTrue(path.is_file(), f"Missing schema: {name}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("$schema", data)
            self.assertIn("type", data)

    def test_plan_output_requires_core_fields(self):
        data = json.loads((SCHEMAS / "plan-output.schema.json").read_text(encoding="utf-8"))
        required = set(data.get("required", []))
        for key in (
            "summary",
            "assumptions",
            "master_prompt",
            "phases",
            "weak_points",
            "verification_checklist",
            "diagram_spec",
        ):
            self.assertIn(key, required)

    def test_tasks_schema_requires_guardrails_and_tasks(self):
        data = json.loads((SCHEMAS / "tasks.schema.json").read_text(encoding="utf-8"))
        required = set(data.get("required", []))
        for key in ("plan_id", "target_repo", "status", "created_at", "guardrails", "tasks"):
            self.assertIn(key, required)

    def test_feedback_payload_requires_core_fields(self):
        data = json.loads((SCHEMAS / "feedback-payload.schema.json").read_text(encoding="utf-8"))
        required = set(data.get("required", []))
        for key in (
            "target_repo",
            "plan_id",
            "hub_run_id",
            "hub_run_url",
            "failed_stage",
            "error_category",
            "error_summary",
            "attempt_count",
        ):
            self.assertIn(key, required)


if __name__ == "__main__":
    unittest.main()
