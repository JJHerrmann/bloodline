import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_public as builder

class TestPrologueRevision(unittest.TestCase):
    def test_canonical_manuscript_is_used_for_both_public_revisions(self):
        self.assertEqual(builder.reader_source({"number":0,"website_public":True,"reader_revision":2}).name,"Episode 0.md")
        self.assertEqual(builder.reader_source({"number":0}).name,"Episode 0.md")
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

    def test_builds_configured_drafts_only_after_free_release(self):
        config = json.loads(builder.CONFIG.read_text())
        public = config["episodes"][0]
        future = {
            "number": 1,
            "title": "Future episode",
            "status": "advance",
            "reader_revision": 3,
            "reader_drafts": {"1": "Archive/Future draft 1.md", "2": "Archive/Future draft 2.md"},
        }
        config["episodes"] = [public, future]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "episodes"
            (source / "Archive").mkdir(parents=True)
            (source / "Episode 0.md").write_text("The current edition.\nAnother line.", encoding="utf-8")
            archive = source / "Archive/Episode 0.md.bak-20261222"
            archive.write_text("The original edition.", encoding="utf-8")
            (source / "Archive/Unlisted backup.md").write_text("Private backup.", encoding="utf-8")
            manifest = root / "publication.json"
            output = root / "read"
            with (
                patch.multiple(builder, ROOT=root, SOURCE=source, CONFIG=manifest, OUTPUT=output),
                patch.object(builder, "build_sitemap"),
            ):
                manifest.write_text(json.dumps(config), encoding="utf-8")
                builder.main()

                series = output / config["series"]["slug"]
                prologue = series / "episode-0"
                current = (prologue / "index.html").read_text(encoding="utf-8")
                original = (prologue / "draft-1/index.html").read_text(encoding="utf-8")
                self.assertIn("<p>The current edition.</p>\n<p>Another line.</p>", current)
                self.assertIn("The original edition.", original)
                self.assertIn('href="/read/garnet-shield/episode-0/draft-1/">Show Draft 1', current)
                self.assertIn('href="/read/garnet-shield/episode-0/" class="edition-switch">Show Draft 2', original)
                self.assertIn('content="noindex,follow"', original)
                self.assertEqual([path.parent.name for path in prologue.glob("*/index.html")], ["draft-1"])
                self.assertFalse((series / "episode-1").exists())

                archive.write_text("The updated original edition.", encoding="utf-8")
                future.update(status="public", website_public=True, published="2026-06-26")
                (source / "Episode 1.md").write_text("The new episode.", encoding="utf-8")
                for draft, filename in future["reader_drafts"].items():
                    (source / filename).write_text(f"Earlier draft {draft}.", encoding="utf-8")
                manifest.write_text(json.dumps(config), encoding="utf-8")
                builder.main()

                self.assertIn("The updated original edition.", (prologue / "draft-1/index.html").read_text())
                episode = series / "episode-1"
                for draft in future["reader_drafts"]:
                    self.assertIn(f"Earlier draft {draft}.", (episode / f"draft-{draft}/index.html").read_text())
