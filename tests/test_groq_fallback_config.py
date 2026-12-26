import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class GroqFallbackConfigurationTests(unittest.TestCase):
    def test_gemini_is_primary_and_groq_is_fallback_for_every_stage(self):
        config = json.loads((ROOT / "config/providers.json").read_text(encoding="utf-8"))
        self.assertEqual(config["default_order"], ["gemini-flash-lite"])
        self.assertTrue(config["providers"]["groq"]["enabled"])
        self.assertEqual(config["providers"]["groq"]["api_key_env"], "GROQ_API_KEY")
        self.assertEqual(config["providers"]["groq"]["model_env"], "GROQ_MODEL")
        for stage in ("triage", "plan_json", "critic"):
            self.assertEqual(config["stages"][stage]["fallback_order"], ["groq"])
            self.assertTrue(config["providers"][config["stages"][stage]["preferred_order"][0]]["enabled"])

    def test_other_optional_providers_remain_disabled(self):
        config = json.loads((ROOT / "config/providers.json").read_text(encoding="utf-8"))
        self.assertFalse(config["providers"]["nvidia"]["enabled"])
        self.assertFalse(config["providers"]["openrouter-free"]["enabled"])

    def test_run_budget_covers_primary_and_fallback_for_all_stages(self):
        policy = json.loads((ROOT / "config/policy.json").read_text(encoding="utf-8"))
        providers = json.loads((ROOT / "config/providers.json").read_text(encoding="utf-8"))
        budgets = policy["budgets"]
        self.assertEqual(budgets["max_calls_per_run"], 6)
        self.assertEqual(budgets["max_total_output_tokens_per_run"], 15800)
        self.assertEqual(
            2 * sum(stage["max_output_tokens"] for stage in providers["stages"].values()),
            15800,
        )

    def test_workflow_maps_groq_secret_names_without_echoing_them(self):
        workflow = (ROOT / ".github/workflows/planner-run.yml").read_text(encoding="utf-8")
        self.assertIn("GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}", workflow)
        self.assertIn("GROQ_MODEL: ${{ secrets.GROQ_MODEL }}", workflow)
        self.assertNotIn("echo ${{ secrets.GROQ_API_KEY }}", workflow)
        self.assertNotIn("printenv", workflow)


if __name__ == "__main__":
    unittest.main()
