import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
import seo

class Head(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.meta = {}
        self.canonicals = []
        self.title = ""
        self.schema = []
        self.inside = None
        self.feed(page)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.inside = "title"
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta.setdefault(key, []).append(a.get("content", ""))
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a["href"])
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.inside = "schema"
    def handle_endtag(self, tag):
        if tag in ("script", "title"):
            self.inside = None
    def handle_data(self, data):
        if self.inside == "title":
            self.title += data
        elif self.inside == "schema":
            self.schema.append(json.loads(data))

def fixture(title="Old title", description="Old description", robots="index,follow", body=""):
    return f'<!doctype html><html><head><title>{title}</title><meta name="description" content="{description}"><meta name="robots" content="{robots}"></head><body>{body}</body></html>'

class TestSEO(unittest.TestCase):
    def test_home_exact_and_idempotent(self):
        old = fixture(body='<section class="notice" id="patronage"><p>Ko-fi</p></section><footer class="footer shell"><span>Author</span><span>Ko-fi</span></footer>')
        result = seo.enhance_page(old, "index.html")
        p = Head(result)
        self.assertEqual(p.title, seo.HOME_TITLE)
        self.assertEqual(p.meta["description"], [seo.HOME_DESCRIPTION])
        self.assertEqual(p.meta["og:description"], p.meta["description"])
        self.assertEqual(p.meta["twitter:description"], p.meta["description"])
        self.assertEqual(p.canonicals, [seo.BASE + "/"])
        graph = p.schema[0]["@graph"]
        self.assertEqual(graph[0]["name"], "Mason Rok")
        self.assertEqual(graph[1]["@type"], "BookSeries")
        self.assertEqual(len(graph[0]["sameAs"]), 3)
        self.assertIn('<section class="notice" id="patronage" data-nosnippet>', result)
        self.assertIn('<span data-nosnippet>Ko-fi</span>', result)
        self.assertEqual(seo.enhance_page(result, "index.html"), result)

    def test_prologue_title_follows_reader_but_keeps_description(self):
        new = seo.enhance_page(fixture("New Prologue Name | The Garnet Shield | Bloodline"), "read/garnet-shield/episode-0/index.html")
        p = Head(new)
        self.assertEqual(p.title, "New Prologue Name (Episode 0) | Bloodline: Spirits of the Smokies")
        self.assertEqual(p.meta["description"], [seo.STATIC_META[seo.PROLOGUE][1]])
        self.assertEqual(seo.enhance_page(new, "read/garnet-shield/episode-0/index.html"), new)

    def test_future_cases_exact(self):
        for slug, (title, description) in seo.CASE_META.items():
            relative=f"read/shelton-observatory/{slug}/index.html"
            old=fixture(body='<nav class="episode-nav" aria-label="Case file navigation"><span></span></nav>')
            new=seo.enhance_page(old, relative)
            p=Head(new)
            self.assertEqual(p.title, title + " | Shelton Observatory Case File")
            self.assertEqual(p.meta["description"], [description])
            self.assertIn('href="/read/garnet-shield/episode-0/"', new)
            self.assertIn('href="/read/"', new)
            self.assertEqual(seo.enhance_page(new, relative), new)

    def test_alias_and_generic_case(self):
        p=Head(seo.enhance_page(fixture("The Walking Prison | Bloodline"), "read/shelton-observatory/walking-prison/index.html"))
        self.assertEqual(p.title, "The Grey Warden | Shelton Observatory Case File")
        p=Head(seo.enhance_page(fixture("Other case | Bloodline", "A case file from the Shelton Observatory archive."), "read/shelton-observatory/other-case/index.html"))
        self.assertIn("Other case", p.meta["description"][0])

    def test_noindex_preserved(self):
        p=Head(seo.enhance_page(fixture(robots="noindex,nofollow,noarchive"), "alpha/index.html"))
        self.assertEqual(p.meta["robots"], ["noindex,nofollow,noarchive"])
        self.assertEqual(p.canonicals,[seo.BASE+"/alpha/"])
        self.assertEqual(p.schema, [])

    def test_sitemap_excludes_advance_and_noindex(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"content").mkdir()
            (root/"content/publication.json").write_text(json.dumps({"series":{"slug":"garnet-shield"},"episodes":[{"number":0,"website_public":True},{"number":1,"website_public":False}]}))
            for filename, robots in (("index.html","index"),("read/garnet-shield/episode-0/index.html","index"),
                                     ("read/garnet-shield/episode-1/index.html","index"),("read/shelton-observatory/void-deer/index.html","index"),
                                     ("read/shelton-observatory/hidden/index.html","noindex"),("editorial/index.html","noindex")):
                f=root/filename;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(fixture(robots=robots))
            seo.build_sitemap(root)
            urls={x.text for x in ET.parse(root/"sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
            self.assertEqual(urls,{seo.BASE+"/",seo.BASE+seo.PROLOGUE,seo.BASE+seo.CASE_ROOT+"void-deer/"})

    def test_repo_all_pages_have_unique_metadata(self):
        titles=set(); descriptions=set()
        for f in sorted(seo.ROOT.rglob("*.html")):
            path=seo.route(f.relative_to(seo.ROOT))
            page=f.read_text()
            p=Head(page.partition("</head>")[0])
            with self.subTest(path=path):
                self.assertTrue(p.title);self.assertNotIn(p.title,titles)
                titles.add(p.title)
                self.assertEqual(len(p.meta["description"]),1)
                desc=p.meta["description"][0]
                self.assertTrue(desc);self.assertNotIn(desc,descriptions);descriptions.add(desc)
                self.assertEqual(p.meta["og:description"], [desc])
                self.assertEqual(p.meta["twitter:description"], [desc])
                self.assertEqual(p.meta["og:title"], [p.title])
                self.assertEqual(p.meta["twitter:title"], [p.title])
                self.assertEqual(p.canonicals,[seo.BASE+path])
                self.assertEqual(p.meta["og:url"],[seo.BASE+path])
                if not any("noindex" in x for x in p.meta.get("robots",[])):
                    self.assertEqual(len(p.schema),1)
                if path.startswith(seo.CASE_ROOT):
                    self.assertIn('href="/read/garnet-shield/episode-0/"',page)
                    self.assertIn('href="/read/"',page)
                self.assertEqual(seo.enhance_page(page,f.relative_to(seo.ROOT)),page)

if __name__ == "__main__":
    unittest.main()
