import json
import unittest
from pathlib import Path

from scripts.feedback_handler import decide, validate_payload

ROOT = Path(__file__).resolve().parents[1]


class FeedbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads((ROOT / "config" / "policy.json").read_text(encoding="utf-8"))
        cls.policy["target_repositories"]["allowed"] = ["LAM211/test-app"]
        cls.valid_payload = {
            "target_repo": "LAM211/test-app",
            "planner_issue_number": 12,
            "plan_id": "plan-12",
            "hub_run_id": "123456",
            "hub_run_url": "https://github.com/LAM211/ai-app-template/actions/runs/123456",
            "failed_stage": "preflight",
            "error_category": "version_mismatch",
            "error_summary": "latestVersionCode does not match registry version_code.",
            "excerpt": "line1\nline2",
            "attempt_count": 1,
            "changed_files_summary": ["remote/version.json"],
            "is_human_only": False,
            "human_only_reason": "none",
            "suggested_action": "replan_tasks",
        }

    def test_valid_payload_passes(self):
        ok, reason = validate_payload(self.valid_payload, self.policy)
        self.assertTrue(ok, reason)

    def test_missing_required_field_fails(self):
        payload = dict(self.valid_payload)
        payload.pop("error_summary")
        ok, reason = validate_payload(payload, self.policy)
        self.assertFalse(ok)
        self.assertIn("schema_invalid", reason)

    def test_payload_too_large_fails(self):
        payload = dict(self.valid_payload)
        payload["excerpt"] = "x" * 5000
        ok, reason = validate_payload(payload, self.policy)
        self.assertFalse(ok)
        self.assertTrue(reason.startswith("schema_invalid") or reason.startswith("payload_too_large") or reason.startswith("excerpt_too_long"))

    def test_human_only_reason_blocks_replan(self):
        payload = dict(self.valid_payload)
        payload["is_human_only"] = True
        payload["human_only_reason"] = "missing_secret_or_keystore"
        result = decide(payload, self.policy)
        self.assertEqual(result["action"], "block_for_human")

    def test_max_cycles_blocks_replan(self):
        payload = dict(self.valid_payload)
        payload["attempt_count"] = 3
        result = decide(payload, self.policy)
        self.assertEqual(result["action"], "block_for_human")

    def test_normal_payload_triggers_replan(self):
        result = decide(self.valid_payload, self.policy)
        self.assertEqual(result["action"], "replan_tasks")


if __name__ == "__main__":
    unittest.main()
