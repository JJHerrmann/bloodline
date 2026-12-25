import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import publish_from_schedule as publisher

class TestTitleSync(unittest.TestCase):
    def test_known_release_titles_update_without_changing_access_or_dates(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d)
            ledger = source / "publication.json"
            entries = [
                {"number": 0, "title": "Old", "website_public": True, "status": "public", "published": "2026-01-01"},
                {"number": 1, "title": "Old advance", "status": "advance", "patreon_published": "2026-12-01"},
            ]
            ledger.write_text(json.dumps({"episodes": entries}))
            (source / "Episode 0.md").write_text('---\ntitle: "New Public Title"\n---\n')
            (source / "Episode 1.md").write_text('---\ntitle: "New Advance Title"\nscheduled free post: 2027-01-01\n---\n')
            (source / "Episode 2.md").write_text('---\ntitle: "Not Released"\nscheduled free post: 2027-02-01\n---\n')
            with patch.object(publisher, "SOURCE", source), patch.object(publisher, "LEDGER", ledger):
                result = publisher.update_ledger(date(2026,12,24))
            self.assertEqual(result["episodes"], [
                {**entries[0], "title": "New Public Title"},
                {**entries[1], "title": "New Advance Title"},
            ])

if __name__ == "__main__":
    unittest.main()
