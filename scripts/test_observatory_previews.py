"""Keep the paid case previews bounded and faithfully rendered."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree
import build_observatory_previews as previews
import retro_chrome
import seo

class ExcerptParser(HTMLParser):
    def __init__(self, data):
        super().__init__(); self.inside = False; self.paragraph = False; self.text = []; self.feed(data)
    def handle_starttag(self, tag, attrs):
        if tag == 'article' and dict(attrs).get('class') == 'episode-copy case-copy': self.inside = True
        if self.inside and tag == 'p': self.paragraph = True
    def handle_endtag(self, tag):
        if tag == 'article': self.inside = False
        if tag == 'p' and self.paragraph: self.paragraph = False; self.text.append(' ')
    def handle_data(self, data):
        if self.inside and self.paragraph: self.text.append(data)

class ObservatoryPreviewTest(unittest.TestCase):
    def test_curated_text_and_metadata(self):
        items = json.loads(retro_chrome.PREVIEW_LEDGER.read_text())['previews']
        entries = {e['caseId']: e for e in json.loads(retro_chrome.CASE_LEDGER.read_text())['caseFiles']}
        urls = {e.text for e in ElementTree.parse(previews.ROOT/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
        normalize = lambda text: re.sub(r'\s+', ' ', text).strip()
        for item in items:
            relative, page = previews.render_preview(item, entries[item['caseId']])
            with self.subTest(case=item['caseId']):
                self.assertEqual(page, (previews.ROOT / relative).read_text())
                self.assertEqual(page, seo.enhance_page(page, relative))
                self.assertEqual(normalize(''.join(ExcerptParser(page).text)), normalize(item['excerpt'].replace('*','')))
                self.assertIn('End of preview', page)
                self.assertIn(entries[item['caseId']]['url'], page)
                self.assertIn(seo.BASE+seo.route(relative), urls)
                self.assertIn(f'<title>{item["title"]} (Preview) | Shelton Observatory Case File</title>', page)
                self.assertIn(seo.route(relative), retro_chrome.observatory_case_rows())
                with self.assertRaises(AssertionError):
                    previews.render_preview(item, dict(entries[item['caseId']], status='draft'))
                with self.assertRaises(AssertionError):
                    previews.render_preview(dict(item,excerpt='too short',words=2), entries[item['caseId']])

if __name__ == '__main__':
    unittest.main()
