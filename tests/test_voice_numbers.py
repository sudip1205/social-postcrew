"""Owner, 2026-11-30: dip_puck misread numbers ("16384" -> "16's 384"), was a bit slow and left fillers in the take."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from postcrew import voice_desk as vd  # noqa: E402
from postcrew import rules  # noqa: E402


class NumbersTests(unittest.TestCase):
    def test_numbers_are_spelled_out_for_the_voice(self):
        self.assertEqual(vd.speakable("Redis splits keys into 16384 slots."), "Redis splits keys into sixteen thousand three hundred eighty-four slots.")
        self.assertIn("zero to five thousand four hundred sixty", vd.speakable("The first owns 0-5460."))
        self.assertIn("one hundred thousand plus", vd.speakable("100,000+ commands"))
        self.assertIn("five percent", vd.speakable("5% at risk"))
        self.assertIn("zero point two seconds", vd.speakable("answers in 0.2 s"))
        self.assertIn("fifty milliseconds", vd.speakable("about 50 ms"))
        self.assertIn("the third node", vd.speakable("the 3rd node"))
        self.assertIn("twenty-first", vd.speakable("the 21st"))

    def test_times_ratios_and_names_are_left_alone(self):
        self.assertEqual(vd.say_numbers("at 10:30, ratio 2:1, CRC16 and IPv4"), "at 10:30, ratio 2:1, CRC16 and IPv4")

    def test_colon_rule_still_capitalises(self):
        self.assertEqual(vd.speakable("Worst case: 100 drops."), "Worst case. One hundred drops.")

    def test_number_words(self):
        self.assertEqual(vd.number_words(1_000_000), "one million")
        self.assertEqual(vd.number_words(11058), "eleven thousand fifty-eight")

    def test_the_rules_file_asks_for_numbers_in_words_and_no_fillers(self):
        self.assertIn("Every number in words", rules.words())
        self.assertIn("No empty tics", rules.words())


class VoiceTests(unittest.TestCase):
    def test_dip_puck_is_a_little_faster_by_default(self):
        self.assertGreater(vd.AI_SPEED["dip_puck"], 1.0)

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_fillers_whisper_hears_are_cut_out(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); clip = d / "scene0.wav"; wj = d / "scene0.words.json"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=3", "-ar", "48000", "-ac", "1", str(clip)], check=True)
            wj.write_text(json.dumps([{"w": "Redis", "s": 0.0, "e": 1.0}, {"w": "is", "s": 2.0, "e": 3.0}]))
            heard = {str(clip): [{"w": "Redis", "s": 0.0, "e": 1.0}, {"w": "um,", "s": 1.2, "e": 1.8}, {"w": "is", "s": 2.0, "e": 3.0}]}
            with mock.patch.object(vd, "_whisper", return_value=heard):
                self.assertEqual(vd._cut_fillers({}, [(clip, wj)], d), 1)
            self.assertLess(vd._secs(clip), 2.5)
            self.assertLess(json.loads(wj.read_text())[-1]["e"], 2.5)

    def test_no_whisper_leaves_the_clips(self):
        with mock.patch.object(vd, "_whisper", side_effect=RuntimeError("no whisper")):
            self.assertEqual(vd._cut_fillers({}, [(Path("x.wav"), Path("x.json"))], Path(".")), 0)


if __name__ == "__main__":
    unittest.main()
