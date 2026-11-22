"""Distinguish hollow navigation from real short guides, facts and release entries."""
import unittest
from test_quality_disclosure import findings

CODES = {"unlinked_guide_sections", "empty_change_listing"}
NAV = "Read Overview to start using the service, or review Changelog for API changes."


def selected(text):
    return [r for r in findings({"references/navigation.md": text}) if r["code"] in CODES]


class Navigation(unittest.TestCase):
    def test_named_guide_sections_without_links_are_reviewed(self):
        for body in (NAV, "For a starting point, use What is Scripting or review Changelog."):
            with self.subTest(body=body):
                rows = selected("# Navigating the Guide\n\n" + body + "\n")
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["code"], "unlinked_guide_sections")
                self.assertEqual(rows[0]["detail"]["line"], 3)
                self.assertEqual(rows[0]["confidence"], "review")

    def test_rendered_links_and_plain_source_urls_supply_destinations(self):
        for body in ("Read [Overview](https://example.org/overview) or Changelog.",
                     'Read Overview or Changelog. <a href="guide.html">Start here</a>.',
                     "Read [Overview][o] or Changelog.\n\n[o]: https://example.org/overview",
                     NAV + " https://example.org/guide"):
            with self.subTest(body=body):
                self.assertEqual(selected("# Navigating the Guide\n\n" + body), [])

    def test_populated_sections_code_quotes_and_ui_instructions_are_preserved(self):
        for body in ("## Overview\n\nSet the port.\n\n## Changelog\n\nThe retry limit changed.",
                     "```text\n" + NAV + "\n```", "> " + NAV,
                     "Example:\n\n> " + NAV, 'For example: "' + NAV + '"',
                     "Use Help > Overview > Changelog to open the history panel.",
                     "See Help > Overview > Changelog for history.",
                     "Choose Overview > Changelog to open the history panel.",
                     "Use the `Overview` command before reading Changelog."):
            with self.subTest(body=body):
                self.assertEqual(selected("# Navigating the Guide\n\n" + body), [])

    def test_listing_descriptions_and_unanswered_questions_are_reviewed(self):
        for body in ("Recent additions and changes to scripting.",
                     "Which service capabilities are new or changed?",
                     "Which API changes are listed here for version 2.0?",
                     "Which API additions and changes are listed here?"):
            with self.subTest(body=body):
                rows = selected("# Changelog\n\n" + body)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["code"], "empty_change_listing")
                self.assertEqual(rows[0]["detail"]["line"], 3)

    def test_real_short_release_notes_and_questions_with_answers_are_preserved(self):
        for body in ("Version 2.1 fixes the connection retry limit.",
                     "Recent additions and changes to the API include persistent sessions.",
                     "What changed? The retry limit now applies to every worker.",
                     "- Added retries.\n- Fixed socket cleanup.",
                     "| Change | Details |\n| --- | --- |\n| Fixed | Retry limit |",
                     "Read [the complete entries](https://example.org/releases)."):
            with self.subTest(body=body):
                self.assertEqual(selected("# Changelog\n\n" + body), [])

    def test_source_citations_and_code_examples_are_not_missing_listings(self):
        for body in ("```text\nRecent additions and changes to scripting.\n```",
                     "> Which API additions and changes are listed here?",
                     "Changes concern `retry_limit` and socket cleanup."):
            with self.subTest(body=body):
                self.assertEqual(selected("# Changelog\n\n" + body), [])

    def test_technical_instruction_is_not_guide_lineage(self):
        for body in ("This guide is based on client-side configuration; set the port to 9000 before connecting.",
                     "This repository hosts the Service Guide; set the port before connecting.",
                     "This guide is based on the service manual, configure the port before connecting.",
                     "This guide is based on the service manual, but set the port to 9000 before opening the connection.",
                     "This guide is based on the service manual; set the port before connecting."):
            with self.subTest(body=body):
                rows = findings({"references/service-guide.md": "# Service Guide\n\n" + body,
                                 "references/router.md": "# Guide\n\n- [Service Guide](service-guide.md).\n"})
                self.assertFalse(any(r["code"] in {"guide_metadata_only", "route_to_guide_metadata"} for r in rows))

    def test_other_paragraphs_do_not_hide_unlinked_sections(self):
        for prefix in ("Example:\n\n> Read other documentation.\n\n",
                       "Use Help > Preferences for settings.\n\n"):
            with self.subTest(prefix=prefix):
                rows = selected("# Navigating the Guide\n\n" + prefix + NAV)
                self.assertEqual([r["code"] for r in rows], ["unlinked_guide_sections"])
