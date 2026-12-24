import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import indexnow
import seo

BASE = seo.BASE
PREVIOUS = "a" * 40

def xml(*paths):
    entries = "".join(f"<url><loc>{BASE}{path}</loc></url>" for path in paths)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'.encode()

def page(path, body="Story", robots="index,follow"):
    return f'<html><head><meta name="robots" content="{robots}"><link rel="canonical" href="{BASE}{path}"></head><body>{body}</body></html>'.encode()

class TestIndexNow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.paths = ("/", "/read/garnet-shield/episode-0/", "/read/shelton-observatory/voices-at-lovers-leap/")
        (self.root / "sitemap.xml").write_bytes(xml(*self.paths))
        for path in (*self.paths, "/read/garnet-shield/episode-99/", "/spoilers/"):
            f = self.root / (path.lstrip("/") + "index.html")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(page(path))

    def test_only_new_or_changed_sitemap_pages(self):
        previous_files = {
            "sitemap.xml": xml(*self.paths[:2]),
            indexnow.KEY_PATH: indexnow.KEY.encode(),
            "index.html": page("/"),
            "read/garnet-shield/episode-0/index.html": page(self.paths[1], "Old story"),
        }
        with patch.object(indexnow, "git_file", side_effect=lambda root, ref, p: previous_files.get(p)):
            result = indexnow.candidates(self.root, PREVIOUS)
        self.assertEqual(set(result), {BASE + self.paths[1], BASE + self.paths[2]})

    def test_initial_batch_is_only_sitemap(self):
        self.assertEqual(set(indexnow.candidates(self.root, None, True)), {BASE + p for p in self.paths})

    def test_unchanged_skipped(self):
        with patch.object(indexnow, "git_file", side_effect=lambda root, ref, p: (root / p).read_bytes() if (root / p).exists() else indexnow.KEY.encode()):
            self.assertEqual(indexnow.candidates(self.root, PREVIOUS), {})

    def test_noindex_fails_closed(self):
        f = self.root / "index.html"
        f.write_bytes(page("/", robots="noindex"))
        with self.assertRaises(RuntimeError):
            indexnow.candidates(self.root, None, True)

    def test_foreign_site_rejected(self):
        with self.assertRaises(ValueError):
            indexnow.read_sitemap(xml("/").replace(b"bloodline.rook.works", b"example.com"))

    def test_deployment_check_requires_exact_page(self):
        expected = {BASE + "/": b"new"}
        with patch.object(indexnow, "live_bytes", side_effect=[indexnow.KEY.encode(), b"old"]):
            with self.assertRaises(RuntimeError):
                indexnow.verify_deployed(expected, "test", attempts=1)
        with patch.object(indexnow, "live_bytes", side_effect=[indexnow.KEY.encode(), b"new"]):
            indexnow.verify_deployed(expected, "test", attempts=1)

    def test_lastmod_stable_for_real_tracked_content(self):
        # Existing source files are tracked; use the actual oldest date rather
        # than today's build time. Dashboards deliberately omit dates.
        root = seo.ROOT
        self.assertIsNone(seo.page_lastmod(root, root / "workshop/index.html"))
        self.assertEqual(seo.page_lastmod(root, root / "index.html"),
                         seo.page_lastmod(root, root / "index.html"))
        self.assertRegex(seo.page_lastmod(root, root / "index.html"), r"^\d{4}-\d{2}-\d{2}$")

if __name__ == "__main__":
    unittest.main()
