"""Each font family in the Studio's fonts.css has its own files (2026-11-26: every Geist face pointed at the icon font's file, so the
Studio, the LinkedIn images and the thumbnails were drawn with icons instead of letters)."""
import re
import unittest
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "postcrew" / "studio" / "static" / "fonts.css"


class FontsCssTests(unittest.TestCase):
    def test_no_font_file_serves_two_families_and_every_file_exists(self):
        owner = {}
        for fam, url in re.findall(r"font-family:\s*'([^']+)'.*?url\(/static/fonts/([^)]+)\)", CSS.read_text(), re.S):
            self.assertEqual(owner.setdefault(url, fam), fam, f"{url} is used by {owner[url]} and {fam}")
            self.assertTrue((CSS.parent / "fonts" / url).exists(), url)
        self.assertIn("Geist", set(owner.values()))


if __name__ == "__main__":
    unittest.main()
