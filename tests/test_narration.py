"""The narration writer: the words of a Short, on their own (owner, 2026-12-01: "the new script is very robotic. not at all human")."""
import unittest

from postcrew.agents import narration

ROBOTIC = ["Google never moves the data to the program. Why?", "The trick. Send the job to the data.", "Shuffle. Equal words meet.",
           "The cost. The shuffle floods the network."]
HUMAN = ["The frog takes its biggest jump, lands on a zero, and it's stuck, so it can't cross, right? Wrong.",
         "Okay, so what if any zero means false? Also wrong.", "Map writes a pair for every word. The, one. Cat, one.",
         "Same word, same hash, same machine.", "So how does the code know which cells belong together?"]


class NarrationTests(unittest.TestCase):
    def test_headings_as_sentences_are_robotic_and_the_reference_voice_is_not(self):
        self.assertEqual([s for _, s in narration.robotic([{"say": s} for s in ROBOTIC])], ["The trick.", "Shuffle.", "The cost."])
        self.assertEqual(narration.robotic([{"say": s} for s in HUMAN]), [])

    def test_the_words_are_written_then_edited_then_fixed_once_more_when_still_robotic(self):
        calls = []
        long_human = [{"say": "So you click the link, right? Wrong. " * 3, "picture": "a phone"} for _ in range(18)]

        def ask(system, prompt, schema):
            calls.append(system)
            if len(calls) < 3:   # the draft and the first edit still read like notes
                return {"beats": [{"say": s, "picture": "p"} for s in ROBOTIC], "hook_options": ["a", "b", "c"]}
            return {"beats": long_human, "hook_options": ["a", "b", "c"]}
        out = narration.write(ask, "Topic: links", 60, 999)
        self.assertEqual(len(calls), 3)
        self.assertIn("Who is talking", calls[0]); self.assertNotIn("nameOn", calls[0])   # the words only, not the drawing rules
        self.assertIn("The script editor", calls[1])
        self.assertEqual((out["problems"], len(out["beats"]), out["hook_options"][0]), ([], 18, "a"))

    def test_digits_colons_and_a_monologue_with_no_questions_are_problems(self):
        p = " ".join(narration.problems([{"say": "It stores 16384 slots: one per key."}] * 3, 1, 999))
        for key in ("digits", "colon", "asks", "you"):
            self.assertIn(key, p)


if __name__ == "__main__":
    unittest.main()
