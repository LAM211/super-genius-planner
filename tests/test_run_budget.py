import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts.call_llm_pool import RunBudget, call_llm


class RunBudgetTests(unittest.TestCase):
    def _policy(self, calls=3, per_call=50, total=80):
        return {"budgets": {"max_calls_per_run": calls, "max_input_chars_per_call": 100,
            "max_output_tokens_per_call": per_call, "max_total_output_tokens_per_run": total}}

    def test_reserves_calls_and_caps_each_request(self):
        budget = RunBudget(self._policy(calls=2))
        self.assertEqual(budget.reserve(100), 50)
        self.assertEqual(budget.reserve(100), 30)
        with self.assertRaisesRegex(RuntimeError, "call budget exhausted"):
            budget.reserve(1)

    def test_total_token_budget_is_enforced_before_provider_call(self):
        budget = RunBudget(self._policy(calls=5, total=40))
        self.assertEqual(budget.reserve(50), 40)
        with self.assertRaisesRegex(RuntimeError, "output-token budget exhausted"):
            budget.reserve(1)

    def test_failed_provider_attempt_consumes_budget_and_blocks_fallback(self):
        config = {"stages": {"triage": {"preferred_order": ["first"], "fallback_order": ["second"],
            "max_input_chars": 100, "max_output_tokens": 20}},
            "providers": {"first": {"enabled": True}, "second": {"enabled": True}},
            "retry_on_status": [429]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            budget = RunBudget(self._policy(calls=1, per_call=20, total=40))
            with patch("scripts.call_llm_pool.call_provider",
                side_effect=urllib.error.HTTPError("https://example.invalid", 429, "limited", {}, None)) as provider:
                with self.assertRaisesRegex(RuntimeError, "call budget exhausted"):
                    call_llm("triage", "system", "user", config_path=path, budget=budget)
                provider.assert_called_once()

    def test_input_chars_are_clamped_to_run_policy(self):
        config = {"stages": {"triage": {"preferred_order": ["first"], "fallback_order": [],
            "max_input_chars": 1000, "max_output_tokens": 10}},
            "providers": {"first": {"enabled": True}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            budget = RunBudget(self._policy())
            with patch("scripts.call_llm_pool.call_provider", return_value="ok") as provider:
                self.assertEqual(call_llm("triage", "s" * 100, "u" * 100, config_path=path, budget=budget), "ok")
                system, user = provider.call_args.args[3:5]
                self.assertLessEqual(len(system) + len(user), 100)


if __name__ == "__main__":
    unittest.main()
