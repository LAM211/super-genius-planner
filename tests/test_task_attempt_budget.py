import unittest

from scripts.render_outputs import build_tasks_json


class TaskAttemptBudgetTests(unittest.TestCase):
    def _build(self, task):
        return build_tasks_json(
            {"phases": [{"id": "P1", "tasks": [task]}]},
            issue_number=123,
            target_repo="owner/repo",
            now_iso="2026-12-26T00:00:00+00:00",
        )["tasks"][0]["max_attempts"]

    def test_default_attempts_match_policy_limit(self):
        self.assertEqual(self._build({"id": "T01"}), 2)

    def test_model_attempts_cannot_exceed_policy_limit(self):
        self.assertEqual(self._build({"id": "T01", "max_attempts": 5}), 2)

    def test_model_attempts_are_clamped_to_at_least_one(self):
        self.assertEqual(self._build({"id": "T01", "max_attempts": 0}), 1)


if __name__ == "__main__":
    unittest.main()
