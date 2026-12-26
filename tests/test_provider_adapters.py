import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts.call_llm_pool import call_llm, call_provider

class ProviderAdapterTests(unittest.TestCase):
    def test_openai_compatible_provider_uses_configured_model_and_auth(self):
        cfg = {
            "type": "openai_compatible",
            "api_key_env": "GROQ_API_KEY",
            "model_env": "GROQ_MODEL",
            "base_url": "https://api.groq.com/openai/v1/chat/completions",
        }
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-secret", "GROQ_MODEL": "test-model"}):
            with patch("scripts.call_llm_pool._post_json", return_value={"choices": [{"message": {"content": "ok"}}]}) as post:
                result = call_provider("groq", cfg, {"max_output_tokens": 99}, "system", "user")
        self.assertEqual(result, "ok")
        args = post.call_args.args
        self.assertEqual(args[0], cfg["base_url"])
        self.assertEqual(args[1]["model"], "test-model")
        self.assertEqual(args[2]["Authorization"], "Bearer test-secret")
        self.assertEqual(args[3], 45)

    def test_missing_optional_provider_model_fails_closed(self):
        cfg = {"type": "openai_compatible", "api_key_env": "GROQ_API_KEY", "model_env": "GROQ_MODEL", "base_url": "https://example.invalid"}
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-secret"}, clear=False):
            os.environ.pop("GROQ_MODEL", None)
            with self.assertRaisesRegex(RuntimeError, "missing configured provider model"):
                call_provider("groq", cfg, {}, "system", "user")

    def test_disabled_provider_is_never_called(self):
        config = {
            "stages": {"triage": {"preferred_order": ["groq"], "fallback_order": [], "max_input_chars": 100}},
            "providers": {"groq": {"enabled": False}},
            "retry_on_status": [429, 500, 502, 503, 504],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch("scripts.call_llm_pool.call_provider") as provider:
                with self.assertRaisesRegex(RuntimeError, "no enabled provider"):
                    call_llm("triage", "system", "user", config_path=path)
                provider.assert_not_called()

    def test_explicit_fallback_order_is_respected(self):
        config = {
            "stages": {"triage": {"preferred_order": ["first"], "fallback_order": ["second"], "max_input_chars": 100}},
            "providers": {"first": {"enabled": True}, "second": {"enabled": True}},
            "retry_on_status": [429, 500, 502, 503, 504],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch("scripts.call_llm_pool.call_provider", side_effect=[urllib.error.HTTPError("https://example.invalid", 429, "rate limited", {}, None), "fallback-ok"]) as provider:
                self.assertEqual(call_llm("triage", "system", "user", config_path=path), "fallback-ok")
                self.assertEqual([c.args[0] for c in provider.call_args_list], ["first", "second"])

if __name__ == "__main__":
    unittest.main()
