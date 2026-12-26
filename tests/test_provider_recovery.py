import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts.call_llm_pool import RunBudget, call_llm


class ProviderRecoveryTests(unittest.TestCase):
    def _config(self, retry_statuses=None):
        return {
            "stages": {
                "plan_json": {
                    "preferred_order": ["gemini"],
                    "fallback_order": ["groq"],
                    "max_input_chars": 200,
                    "max_output_tokens": 20,
                }
            },
            "providers": {
                "gemini": {"enabled": True},
                "groq": {"enabled": True},
                "nvidia": {"enabled": False},
            },
            "retry_on_status": retry_statuses if retry_statuses is not None else [429, 500, 502, 503, 504],
        }

    def _path(self, tmp, config):
        path = Path(tmp) / "providers.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return path

    def test_rate_limit_falls_back_to_next_enabled_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._path(tmp, self._config())
            limited = urllib.error.HTTPError("https://gemini.invalid", 429, "limited", {}, None)
            with patch("scripts.call_llm_pool.call_provider", side_effect=[limited, "groq-result"]) as call:
                result = call_llm("plan_json", "system", "user", config_path=path)
        self.assertEqual(result, "groq-result")
        self.assertEqual([c.args[0] for c in call.call_args_list], ["gemini", "groq"])

    def test_non_retryable_client_error_stops_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._path(tmp, self._config())
            rejected = urllib.error.HTTPError("https://gemini.invalid", 400, "bad request", {}, None)
            with patch("scripts.call_llm_pool.call_provider", side_effect=rejected) as call:
                with self.assertRaisesRegex(RuntimeError, "HTTP_400"):
                    call_llm("plan_json", "system", "user", config_path=path)
        call.assert_called_once()
        self.assertEqual(call.call_args.args[0], "gemini")

    def test_timeout_uses_fallback_but_disabled_provider_is_skipped(self):
        config = self._config()
        config["stages"]["plan_json"]["fallback_order"] = ["nvidia", "groq"]
        with tempfile.TemporaryDirectory() as tmp:
            path = self._path(tmp, config)
            with patch("scripts.call_llm_pool.call_provider", side_effect=[TimeoutError(), "groq-result"]) as call:
                result = call_llm("plan_json", "system", "user", config_path=path)
        self.assertEqual(result, "groq-result")
        self.assertEqual([c.args[0] for c in call.call_args_list], ["gemini", "groq"])

    def test_fallback_attempt_also_consumes_shared_run_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._path(tmp, self._config())
            budget = RunBudget({
                "budgets": {
                    "max_calls_per_run": 2,
                    "max_input_chars_per_call": 200,
                    "max_output_tokens_per_call": 20,
                    "max_total_output_tokens_per_run": 40,
                }
            })
            limited = urllib.error.HTTPError("https://gemini.invalid", 429, "limited", {}, None)
            with patch("scripts.call_llm_pool.call_provider", side_effect=[limited, "groq-result"]) as call:
                self.assertEqual(call_llm("plan_json", "system", "user", config_path=path, budget=budget), "groq-result")
        self.assertEqual(budget.calls, 2)
        self.assertEqual(budget.reserved_output_tokens, 40)
        self.assertEqual([c.args[0] for c in call.call_args_list], ["gemini", "groq"])


if __name__ == "__main__":
    unittest.main()
