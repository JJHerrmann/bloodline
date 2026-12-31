"""Public mastheads must not expose internal production links."""
import re
import unittest
from pathlib import Path
import retro_chrome

ROOT = Path(__file__).resolve().parent.parent

class PublicNavigationTest(unittest.TestCase):
    def test_generator_navigation(self):
        self.assertEqual([label for _, _, label in retro_chrome.LINKS], ["Home", "Episode index", "Observatory", "Blog", "Tumblr"])

    def test_tumblr_target(self):
        self.assertIn(("tumblr", "https://bloodlinespirits.tumblr.com/", "Tumblr"), retro_chrome.LINKS)

    def test_existing_headers_and_footers(self):
        pages = 0
        for f in ROOT.rglob("*.html"):
            text = f.read_text(encoding="utf-8")
            nav = re.search(r'<nav class="retro-nav"[^>]*>.*?</nav>', text, re.S)
            if not nav:
                continue
            pages += 1
            with self.subTest(path=str(f.relative_to(ROOT))):
                self.assertNotRegex(nav[0], r'href="/(?:status|workshop)/"')
                self.assertIn('href="https://bloodlinespirits.tumblr.com/"', nav[0])
                self.assertIn('href="/blog/"', nav[0])
                socials = re.findall(r'<nav class="retro-socials"[^>]*>.*?</nav>', text, re.S)
                self.assertEqual(len(socials), 1)
                for label, url in retro_chrome.SOCIAL_LINKS:
                    self.assertIn(f'href="{url}">{label}</a>', socials[0])

                for footer in re.findall(r'<footer class="footer shell">.*?</footer>', text, re.S):
                    self.assertNotRegex(footer, r'href="/(?:status|workshop)/"')
        self.assertGreaterEqual(pages, 22)

if __name__ == "__main__":
    unittest.main()
