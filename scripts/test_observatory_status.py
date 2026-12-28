import json
import tempfile
import unittest
from pathlib import Path

import build_observatory_ledger as ledger
import retro_chrome


class ObservatoryStatusTest(unittest.TestCase):
    def write_case(self, path, status, published, url):
        path.write_text(f'''---
type: supplemental-case-file
case_id: SO-TEST
slug: test-case
title: Test Case
status: {status}
published: {published}
Patreon - Link: {url}
---
SECRET MANUSCRIPT TEXT MUST NOT BE EXPORTED
''')

    def test_paid_public_metadata_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.md'
            valid = 'https://www.patreon.com/masonrok/posts/test-case-12345'
            self.write_case(p, 'patreon-exclusive', '2026-12-28', valid)
            result = ledger.case_file_entry(p)
            self.assertEqual(result['status'], 'patreon-exclusive')
            self.assertEqual(result['url'], valid)
            self.assertNotIn('SECRET MANUSCRIPT TEXT', json.dumps(result))
            for status, published, url in [('draft', '2026-12-28', valid), ('patreon-exclusive', 'null', valid), ('patreon-exclusive', '2026-12-28', 'https://example.org/unverified')]:
                self.write_case(p, status, published, url)
                self.assertIsNone(ledger.case_file_entry(p))

    def test_reader_catalog_uses_published_metadata(self):
        entries = json.loads(retro_chrome.CASE_LEDGER.read_text())['caseFiles']
        result = retro_chrome.observatory_case_rows(entries)
        for e in entries:
            if e['status'] == 'patreon-exclusive':
                self.assertIn(e['url'], result)
        self.assertEqual(result.count('Patreon-exclusive'), sum(e['status'] == 'patreon-exclusive' for e in entries))
        self.assertGreaterEqual(result.count('Patreon-exclusive'), 2)
        self.assertNotIn('Forthcoming · preview', result)
        self.assertNotIn('Preview only', result)
        self.assertIn(retro_chrome.CASE_SAMPLER, result)
        site = (retro_chrome.CASE_LEDGER.parent.parent / 'read/index.html').read_text()
        self.assertIn(result, site)
        fallback = retro_chrome.observatory_case_rows([])
        self.assertNotIn('Patreon-exclusive', fallback)

if __name__ == '__main__':
    unittest.main()
