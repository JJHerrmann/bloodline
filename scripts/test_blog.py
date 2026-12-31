import json
import re
import unittest
from html import unescape
from pathlib import Path
from xml.etree import ElementTree
import seo
from test_seo import Head

ROOT = Path(__file__).resolve().parent.parent

class BlogTests(unittest.TestCase):
    def test_public_essay_text_and_metadata(self):
        entries = json.loads((ROOT / "content/blog.json").read_text())["posts"]
        self.assertTrue(entries)
        index = (ROOT / "blog/index.html").read_text()
        urls = {x.text for x in ElementTree.parse(ROOT / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        self.assertIn(seo.BASE + "/blog/", urls)
        for entry in entries:
            path = f"/blog/{entry['slug']}/"
            page = (ROOT / path.lstrip("/") / "index.html").read_text()
            prose = re.search(r'<div class="blog-prose">(.*?)</div>', page, re.S)[1]
            self.assertEqual([unescape(p) for p in re.findall(r"<p>(.*?)</p>", prose, re.S)], entry["paragraphs"])
            self.assertIn(entry["source"], page)
            self.assertIn(f'href="{path}"', index)
            self.assertIn(seo.BASE + path, urls)
            self.assertIn('href="/blog/" aria-current="page"', page)
            meta = Head(page)
            self.assertEqual(meta.canonicals, [seo.BASE+path])
            post = meta.schema[0]["@graph"][-1]
            self.assertEqual(post["@type"], "BlogPosting")
            self.assertEqual(post["datePublished"], entry["date"])
            self.assertEqual(post["headline"], entry["title"])
            self.assertEqual(seo.enhance_page(page, path.lstrip("/")+"index.html"), page)
        self.assertNotIn(seo.BASE + "/listen/", urls)
        latest = max(entries, key=lambda p:p["date"])
        self.assertIn(f'href="/blog/{latest["slug"]}/"', (ROOT/"index.html").read_text())

if __name__ == "__main__":
    unittest.main()
