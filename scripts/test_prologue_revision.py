import re
import unittest
from pathlib import Path
import build_public as builder

class TestPrologueRevision(unittest.TestCase):
    def test_only_explicit_public_prologue_revision(self):
        self.assertEqual(builder.reader_source({"number":0,"website_public":True,"reader_revision":2}).name,"DRAFT 2 - Episode 0.md")
        self.assertEqual(builder.reader_source({"number":0}).name,"Episode 0.md")
        with self.assertRaises(ValueError):
            builder.reader_source({"number":1,"website_public":True,"reader_revision":2})
        with self.assertRaises(ValueError):
            builder.reader_source({"number":0,"website_public":False,"reader_revision":2})

    def test_line_authored_prose_and_emphasis(self):
        body,_,words,_,_=builder.reader_body("---\ntitle: hidden\n---\nOne line.\nNext _line_.\n\nΤΙΡΟΣ · ΣΚΕΤ\nTIROS · SKET\n",2)
        self.assertEqual(body,"<p>One line.</p>\n<p>Next <em>line</em>.</p>\n<p>ΤΙΡΟΣ · ΣΚΕΤ</p>\n<p>TIROS · SKET</p>")
        self.assertEqual(words,10)

    def test_edition_navigation(self):
        root=builder.ROOT/"read/garnet-shield/episode-0"
        revised=(root/"index.html").read_text()
        original=(root/"draft-1/index.html").read_text()
        self.assertIn('href="/read/garnet-shield/episode-0/draft-1/">Show Draft 1</a>',revised)
        self.assertIn('href="/read/garnet-shield/episode-0/" class="edition-switch">Show Draft 2',original)
        self.assertIn('name="robots" content="noindex,follow"',original)
        self.assertNotIn('/episode-0/draft-1/',(builder.ROOT/"sitemap.xml").read_text())
