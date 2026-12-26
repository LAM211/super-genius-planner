import unittest
from unittest.mock import patch

from scripts import hub_notify


class TokenlessNtfyTests(unittest.TestCase):
    def setUp(self):
        self.policy = {
            "notifications": {
                "default_server": "https://ntfy.sh",
                "events": {
                    "plan_ready": {
                        "title": "[Planner] Plan Ready",
                        "priority": "high",
                        "tags": ["memo"],
                    }
                },
            }
        }

    @patch.object(hub_notify, "load_policy")
    @patch.object(hub_notify, "_post_text")
    def test_posts_to_public_ntfy_without_authentication(self, post, load_policy):
        load_policy.return_value = self.policy
        topic = "a" * 48
        result = hub_notify.notify(
            "plan_ready",
            "Planner Run",
            "https://github.com/example/repo/actions/runs/123",
            environ={"NTFY_TOPIC": topic},
        )
        self.assertEqual(result, 0)
        post.assert_called_once()
        url, message = post.call_args.args
        headers = post.call_args.kwargs["headers"]
        self.assertEqual(url, f"https://ntfy.sh/{topic}")
        self.assertNotIn("Authorization", headers)
        self.assertNotIn("token", headers)
        self.assertIn("Workflow: Planner Run", message)
        self.assertNotIn("issue body", message)

    @patch.object(hub_notify, "load_policy")
    @patch.object(hub_notify, "_post_text")
    def test_invalid_topic_is_skipped(self, post, load_policy):
        load_policy.return_value = self.policy
        result = hub_notify.notify(
            "plan_ready", "Planner Run", "", environ={"NTFY_TOPIC": "easy-to-guess"}
        )
        self.assertEqual(result, 0)
        post.assert_not_called()

    @patch.object(hub_notify, "load_policy")
    @patch.object(hub_notify, "_post_text")
    def test_non_https_server_is_skipped(self, post, load_policy):
        load_policy.return_value = self.policy
        result = hub_notify.notify(
            "plan_ready",
            "Planner Run",
            "",
            environ={"NTFY_TOPIC": "b" * 48, "NTFY_SERVER": "http://ntfy.example"},
        )
        self.assertEqual(result, 0)
        post.assert_not_called()

    @patch.object(hub_notify, "load_policy")
    @patch.object(hub_notify, "_post_text", side_effect=TimeoutError("network timeout"))
    def test_delivery_failure_is_fail_soft(self, post, load_policy):
        load_policy.return_value = self.policy
        result = hub_notify.notify(
            "plan_ready", "Planner Run", "", environ={"NTFY_TOPIC": "c" * 48}
        )
        self.assertEqual(result, 0)
        post.assert_called_once()

    @patch.object(hub_notify, "load_policy")
    @patch.object(hub_notify, "_post_text")
    def test_unset_topic_skips_network(self, post, load_policy):
        load_policy.return_value = self.policy
        result = hub_notify.notify("plan_ready", "Planner Run", "", environ={})
        self.assertEqual(result, 0)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
