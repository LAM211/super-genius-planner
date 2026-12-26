import unittest
from scripts.context_builder import build_context
from scripts.plan_validation import validate_plan_semantics
from scripts.prompt_compiler import compile_prompt
from scripts.render_outputs import render_master_prompt
from scripts.publish_to_target import main as publish_main
from unittest.mock import patch
import sys

class V2CoreTests(unittest.TestCase):
    def plan(self):
        return {"master_prompt":{"section_mode":"7","role":"Engineer","context_goal":"Ship safely","reasoning_process":["inspect"],"constraints":["no secrets"],"comparison":{"working":"good"},"edge_cases":["offline"],"output_format":["diff"],"self_critique":["verify"]},
                "phases":[{"id":"P1","title":"Core","goal":"Build","tasks":[
                    {"id":"T01","title":"A","goal":"A","allowed_paths":["src/a.py"],"context_files":["README.md"],"acceptance_criteria":["works"],"verification":["pytest"],"depends_on":[]},
                    {"id":"T02","title":"B","goal":"B","allowed_paths":["src/b.py"],"context_files":[],"acceptance_criteria":["works"],"verification":["pytest"],"depends_on":["T01"]}
                ]}]}
    def test_dependency_graph_valid(self):
        self.assertTrue(validate_plan_semantics(self.plan()))
    def test_duplicate_ids_rejected(self):
        p=self.plan();p["phases"][0]["tasks"][1]["id"]="T01"
        with self.assertRaises(ValueError):validate_plan_semantics(p)
    def test_missing_dependency_rejected(self):
        p=self.plan();p["phases"][0]["tasks"][1]["depends_on"]=["T99"]
        with self.assertRaises(ValueError):validate_plan_semantics(p)
    def test_cycle_rejected(self):
        p=self.plan();p["phases"][0]["tasks"][0]["depends_on"]=["T02"]
        with self.assertRaises(ValueError):validate_plan_semantics(p)
    def test_traversal_and_protected_paths_rejected(self):
        for path in ("../secret.txt","scripts/evil.py","/etc/passwd"):
            p=self.plan();p["phases"][0]["tasks"][0]["allowed_paths"]=[path]
            with self.assertRaises(ValueError):validate_plan_semantics(p)
    def test_context_budget_is_bounded(self):
        text=build_context({"rough_idea":"x"*5000,"constraints":"y"*5000},max_chars=1000)
        self.assertLessEqual(len(text),1000)
    def test_prompt_targets_and_authority_boundary(self):
        prompt=compile_prompt(self.plan(),"codex")
        self.assertIn("codex",prompt.lower())
        self.assertIn("Do not commit, merge, deploy",prompt)
        with self.assertRaises(ValueError):compile_prompt(self.plan(),"unknown")
    def test_mode_four_omits_advanced_sections(self):
        p=self.plan();p["master_prompt"]["section_mode"]="4"
        text=render_master_prompt(p)
        self.assertNotIn("SELF-CRITIQUE",text)
        self.assertNotIn("EDGE CASES",text)
    def test_mode_seven_includes_critique(self):
        self.assertIn("SELF-CRITIQUE",render_master_prompt(self.plan()))
    def test_publisher_is_disabled_by_default(self):
        with patch.object(sys, "argv", ["publish_to_target.py", "--target-repo", "LAM211/test-app", "--out-dir", "/tmp/none", "--issue-number", "1"]):
            self.assertEqual(publish_main(), 1)

if __name__=="__main__":unittest.main()
