"""Regression tests for draft prose embedded in outline-labelled notes."""
import unittest

from build_workshop import partial_prose, prose_words

class PartialProseTests(unittest.TestCase):
    def test_plain_first_person(self):
        self.assertEqual(partial_prose("I stepped outside. The night was cold."), "I stepped outside. The night was cold.")

    def test_dialogue(self):
        self.assertEqual(partial_prose('"Cold tonight," she said.'), '"Cold tonight," she said.')

    def test_mixed_outline(self):
        body = "# Scene\n- **[Beat]** The party arrives.\n- **Draft:**\n> I walked up the steps.\n> \n> I knocked.\n- **[Beat]** They leave."
        self.assertEqual(prose_words(partial_prose(body)), 7)

    def test_summary_in_draft_label(self):
        self.assertEqual(partial_prose("## Scene\n- **Draft:**\n> Episode 40 begins with Judah walking.\n> He decides to go home."), "")

    def test_unquoted_draft_section(self):
        self.assertEqual(partial_prose("## Planning\n- **[Beat]** They leave.\n## Scene (Draft)\nI shut the door."), "I shut the door.")

    def test_outline_only(self):
        self.assertEqual(partial_prose("## Scene\n- **[Beat]** He leaves.\n- **[Beat]** She follows."), "")

if __name__ == "__main__":
    unittest.main()
