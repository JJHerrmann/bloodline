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
        data = json.loads((ROOT / "content/blog.json").read_text())
        entries = data["posts"]
        self.assertTrue(entries)
        index = (ROOT / "blog/index.html").read_text()
        urls = {x.text for x in ElementTree.parse(ROOT / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        self.assertIn(seo.BASE + "/blog/", urls)
        for entry in entries:
            path = f"/blog/{entry['slug']}/"
            page = (ROOT / path.lstrip("/") / "index.html").read_text()
            prose = re.search(r'<div class="blog-prose">(.*?)</div>', page, re.S)[1]
            self.assertEqual([unescape(re.sub(r"<[^>]+>", "", p)) for p in re.findall(r"<p>(.*?)</p>", prose, re.S)], entry["paragraphs"])
            self.assertIn(entry["source"], page)
            if picture := entry.get("image"):
                self.assertTrue((ROOT / picture["src"].lstrip("/")).is_file())
                self.assertIn(f'src="{picture["src"]}"', prose)
                self.assertIn(f'alt="{picture["alt"]}"', prose)
                self.assertIn(f'<figcaption>{picture["caption"]}</figcaption>', prose)
                if picture.get("placement") == "wide":
                    self.assertIn('<figure class="blog-map">', prose)
                    self.assertIn(picture["credit"]["source"], prose)
                    self.assertIn(picture["credit"]["license_url"], prose)
                    self.assertIn(picture["related_source"]["url"], prose)
                    self.assertIn(picture.get("open_label", "Open the full-size geological map"), prose)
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
            for topic in entry["tags"]:
                tag_path = f"/blog/tag/{topic}/"
                self.assertIn(f'href="{tag_path}"', page)
                self.assertIn(f'href="{tag_path}"', index)
                archive = (ROOT / tag_path.lstrip("/") / "index.html").read_text()
                self.assertIn(f'href="{path}"', archive)
                count = sum(topic in e["tags"] for e in entries)
                self.assertEqual(seo.BASE + tag_path in urls, count >= 2)
                self.assertEqual("noindex" in Head(archive).meta.get("robots", [""])[0], count < 2)
                self.assertEqual(seo.enhance_page(archive, tag_path.lstrip("/")+"index.html"), archive)
        self.assertNotIn(seo.BASE + "/listen/", urls)
        latest = max(entries, key=lambda p:p["date"])
        self.assertIn(f'href="/blog/{latest["slug"]}/"', (ROOT/"index.html").read_text())

if __name__ == "__main__":
    unittest.main()
