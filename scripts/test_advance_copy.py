"""The reader promise tracks episode count rather than the old two-week window."""
import re
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

class AdvanceCopyTest(unittest.TestCase):
    def test_public_reader_and_template_copy(self):
        pages = [ROOT / 'index.html', ROOT / 'legacy/index.html', ROOT / 'editorial/index.html', ROOT / 'scripts/build_public.py']
        pages.extend((ROOT / 'read/garnet-shield').rglob('index.html'))
        for page in pages:
            text = page.read_text(encoding='utf-8')
            if page.name == 'index.html' and 'read/garnet-shield' in page.as_posix():
                # Reader prose can naturally reference elapsed time; check only the promotional aside.
                text = re.search(r'<aside class="support">.*?</aside>', text, re.S)[0]
            with self.subTest(page=str(page.relative_to(ROOT))):
                self.assertNotRegex(text, r'(?i)two weeks? (?:ahead|early|before (?:public|it enters))')
                self.assertIn('up to two episodes ahead', text)
                self.assertIn('about four weeks', text)

if __name__ == '__main__':
    unittest.main()
