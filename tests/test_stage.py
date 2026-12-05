"""The Stage look (owner, 2026-12-05): the Full Visual reel style, planned in one call from a fixed scene library, checked and rendered free."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from postcrew import rules
from postcrew.agents import stage

FACTORY = Path("/Volumes/MiniHornet/Youtube/shorts-factory")
HAS_FACTORY = (FACTORY / "pipeline" / "make-stage.mjs").exists() and (FACTORY / "engine" / "stage" / "catalog.json").exists() and shutil.which("node")

BEATS = ["Your app gets ten thousand requests a second.", "So what happens to the rest?", "The phone asks the server, and the server asks the database."]
GOOD = {"accent": "#FFC233", "title": "Why Doesn't Your Database Melt?", "description": "d", "tags": ["cache"], "scenes": [
    {"id": "hook", "template": "counter", "beats": [1, 1], "keys": ["ten"], "params": {"unit": "requests a second"},
     "steps": [{"word": "ten", "do": "count", "value": 10000}]},
    {"id": "rest", "template": "lattice", "beats": [2, 2], "keys": ["rest?"], "params": {}, "steps": [{"word": "rest?", "do": "fill", "value": 0.8}]},
    {"id": "trip", "template": "flow", "beats": [3, 3], "keys": ["database."], "params": {"layout": "column", "nodes": [
        {"id": "phone", "kind": "phone"}, {"id": "server", "kind": "server"}, {"id": "db", "kind": "postgres"}], "links": [["phone", "server"], ["server", "db"]]},
     "steps": [{"word": "asks", "do": "send", "target": "phone", "to": "server"}, {"word": "database.", "do": "light", "target": "db"}]}]}


class StageRulesTests(unittest.TestCase):
    def test_the_stage_rules_and_the_visual_first_script_rules_are_in_the_rules_file(self):
        self.assertIn("Stage rules", rules.stage())
        self.assertIn("Titles", rules.stage())
        self.assertIn("wrong picture", rules.words())   # S8, the pack's transcript method (owner: "if script writing techniq is there use that")
        self.assertIn("answer away early", rules.words())


@unittest.skipUnless(HAS_FACTORY, "the Shorts factory with the Stage engine is not on this machine")
class StagePlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "factory"
        self.root.mkdir(parents=True)
        (self.root / "pipeline").symlink_to(FACTORY / "pipeline")
        (self.root / "engine").mkdir()
        (self.root / "engine" / "stage").symlink_to(FACTORY / "engine" / "stage")
        (self.root / "node_modules").symlink_to(FACTORY / "node_modules")
        self.ep = self.root / "episodes" / "demo"
        self.ep.mkdir(parents=True)
        (self.ep / "script.json").write_text(json.dumps({"style": "stage", "beats": [{"say": b} for b in BEATS]}))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_the_library_reads_and_tells_the_writer_what_can_be_drawn(self):
        cat = stage.catalog(self.root)
        self.assertIn("flow", cat); self.assertIn("lattice", cat)
        self.assertIn("## flow", stage.catalog_text(cat))
        self.assertIn("VISUAL FIRST", stage.pictures_hint(cat))

    def test_a_clean_plan_passes_in_one_call(self):
        calls = []
        def ask(system, prompt, schema):
            calls.append(prompt)
            self.assertIn("Stage rules", system); self.assertIn("## lattice", system)
            return GOOD
        got = stage.plan(ask, self.root, self.ep, "demo", BEATS, "Topic: caching")
        self.assertEqual(got["problems"], [])
        self.assertEqual(len(calls), 1)
        meta = json.loads((self.ep / "youtube.json").read_text())
        self.assertEqual(meta["video"], "../../out/demo-hyperframes.mp4")
        self.assertEqual(json.loads((self.ep / "stage.json").read_text())["scenes"][0]["id"], "hook")

    def test_a_plan_with_problems_goes_back_once_with_the_list(self):
        bad = json.loads(json.dumps(GOOD))
        bad["scenes"][0]["template"] = "spaceship"
        bad["scenes"][2]["steps"][0]["word"] = "never-said"
        prompts = []
        def ask(system, prompt, schema):
            prompts.append(prompt)
            return bad if len(prompts) == 1 else GOOD
        got = stage.plan(ask, self.root, self.ep, "demo", BEATS, "Topic: caching")
        self.assertEqual(len(prompts), 2)
        self.assertIn("spaceship", prompts[1]); self.assertIn("never-said", prompts[1])
        self.assertEqual(got["problems"], [])

    def test_the_check_refuses_a_hook_longer_than_one_beat_and_unknown_targets(self):
        bad = json.loads(json.dumps(GOOD))
        bad["scenes"] = [dict(bad["scenes"][0], beats=[1, 2]), dict(bad["scenes"][2], beats=[3, 3])]
        bad["scenes"][1]["steps"][1]["target"] = "nowhere"
        (self.ep / "stage.json").write_text(json.dumps(bad))
        problems, _ = stage.check(self.root, self.ep)
        text = " | ".join(problems)
        self.assertIn("beat 1 only", text); self.assertIn("nowhere", text)


if __name__ == "__main__":
    unittest.main()
