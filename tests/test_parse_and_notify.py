import json
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.hub_notify import build_notification, notify
from scripts.parse_issue import detect_secret_leak, parse_issue_body, validate_trigger

ROOT = Path(__file__).resolve().parents[1]


SAMPLE_BODY = """
### Target Repo
LAM211/test-app

### Request Type
New Feature

### Complexity Mode
Auto

### Rough Idea / Problem
Add a small status screen.

### Constraints
offline-first

### Existing Context / Files
_No response_

### Priority
Normal
"""


class ParseIssueTests(unittest.TestCase):
    def test_parse_issue_body_extracts_fields(self):
        data = parse_issue_body(SAMPLE_BODY)
        self.assertEqual(data["target_repo"], "LAM211/test-app")
        self.assertEqual(data["request_type"], "New Feature")
        self.assertEqual(data["complexity_mode"], "Auto")
        self.assertIn("status screen", data["rough_idea"])
        self.assertEqual(data["constraints"], "offline-first")

    def test_secret_leak_detection(self):
        self.assertTrue(detect_secret_leak("token=abcdef123456"))
        self.assertTrue(detect_secret_leak("ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"))
        self.assertFalse(detect_secret_leak("no secrets here"))

    def test_validate_trigger_owner_only(self):
        policy = json.loads((ROOT / "config" / "policy.json").read_text(encoding="utf-8"))
        issue = {
            "user": {"login": "LAM211"},
            "labels": [{"name": "plan:request"}],
        }
        ok, reason = validate_trigger(issue, policy)
        self.assertTrue(ok, reason)

        bad_issue = {
            "user": {"login": "random-user"},
            "labels": [{"name": "plan:request"}],
        }
        ok2, reason2 = validate_trigger(bad_issue, policy)
        self.assertFalse(ok2)
        self.assertIn("actor_not_allowed", reason2)


class NotifyTests(unittest.TestCase):
    def test_build_notification_maps_event(self):
        policy = json.loads((ROOT / "config" / "policy.json").read_text(encoding="utf-8"))
        title, message, priority, tags = build_notification(
            "plan_ready",
            "Planner Run",
            "https://example.test/run/1",
            policy,
        )
        self.assertIn("Plan Ready", title)
        self.assertEqual(priority, "high")
        self.assertTrue(len(tags) >= 1)
        self.assertIn("Planner Run", message)

    def test_build_notification_maps_manual_ntfy_test(self):
        policy = json.loads((ROOT / "config" / "policy.json").read_text(encoding="utf-8"))
        title, message, priority, tags = build_notification(
            "manual_test",
            "Super Genius Planner manual ntfy test",
            "https://example.test/run/2",
            policy,
        )
        self.assertEqual(title, "[Planner] ntfy Test")
        self.assertEqual(priority, "low")
        self.assertEqual(tags, ["test_tube"])
        self.assertIn("https://example.test/run/2", message)

    def test_notify_accepts_existing_short_topic_name(self):
        env = {"NTFY_TOPIC": "Planner211", "NTFY_SERVER": "https://ntfy.sh"}
        with patch("scripts.hub_notify._post_text") as post:
            result = notify("manual_test", "Planner test", "https://example.test/run/3", env)
        self.assertEqual(result, 0)
        post.assert_called_once()
        self.assertEqual(post.call_args.args[0], "https://ntfy.sh/Planner211")

    def test_notify_rejects_unsafe_topic_characters(self):
        env = {"NTFY_TOPIC": "Planner 211", "NTFY_SERVER": "https://ntfy.sh"}
        with patch("scripts.hub_notify._post_text") as post:
            result = notify("manual_test", "Planner test", "https://example.test/run/4", env)
        self.assertEqual(result, 0)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
