"""Lost outline links stay visible while complete facts, examples and lists remain valid."""
import unittest
from test_quality_topology import check

DESTINATIONS = {"references/setup.md": "# Worker setup\n\nSet a retry limit before starting workers.\n",
                "references/retries.md": "# Retry policy\n\nRetry failed requests at most three times.\n"}


def findings(body, extra=None, path="references/menu/outline.md"):
    report = check({**DESTINATIONS, **(extra or {}), path: body})
    return [row for row in report["all_findings"] if row["code"] == "unlinked_topic_list"]


class ContextRouteTests(unittest.TestCase):
    def test_parent_folder_titles_without_links_have_locations_and_review_confidence(self):
        rows = findings("# Tasks\n\nWorker setup\n\nRetry policy\n")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["confidence"], "review")
        self.assertEqual(rows[0]["detail"]["line"], 3)
        self.assertEqual(rows[0]["detail"]["entries"][1]["targets"], ["references/retries.md"])

    def test_same_folder_titles_are_found(self):
        rows = findings("# Tasks\n\nWorker setup\n\nRetry policy\n", path="references/outline.md")
        self.assertEqual(len(rows), 1)

    def test_case_and_wrapped_whitespace_do_not_hide_a_topic(self):
        self.assertEqual(len(findings("# Tasks\n\nworker\nsetup\n\nRETRY POLICY\n")), 1)

    def test_ambiguous_titles_report_all_targets_without_selecting_one(self):
        rows = findings("# Tasks\n\nWorker setup\n\nRetry policy\n",
                        {"references/alternate.md": DESTINATIONS["references/setup.md"]})
        self.assertEqual(rows[0]["detail"]["entries"][0]["targets"],
                         ["references/alternate.md", "references/setup.md"])

    def test_one_complete_short_subject_is_not_a_topic_list(self):
        self.assertEqual(findings("# Task\n\nWorker setup\n"), [])

    def test_an_unmatched_label_keeps_a_short_reference_out_of_the_rule(self):
        self.assertEqual(findings("# Modes\n\nWorker setup\n\nLocal execution\n"), [])

    def test_plain_facts_and_descriptions_are_not_navigation(self):
        self.assertEqual(findings("# Tasks\n\nWorker setup\n\nRetry failed requests at most three times.\n"), [])

    def test_working_links_remain_valid(self):
        self.assertEqual(findings("# Tasks\n\n[Worker setup](../setup.md)\n\n[Retry policy](../retries.md)\n"), [])

    def test_inline_code_labels_remain_literal_values(self):
        self.assertEqual(findings("# Labels\n\n`Worker setup`\n\n`Retry policy`\n"), [])

    def test_structured_lists_and_tables_are_not_plain_outlines(self):
        for body in ("- Worker setup\n- Retry policy\n", "1. Worker setup\n2. Retry policy\n",
                     "| Mode |\n| --- |\n| Worker setup |\n| Retry policy |\n"):
            self.assertEqual(findings("# Modes\n\n" + body), [])

    def test_fenced_indented_and_quoted_examples_are_protected(self):
        for body in ("```text\nWorker setup\n\nRetry policy\n```\n",
                     "    Worker setup\n\n    Retry policy\n", "> Worker setup\n>\n> Retry policy\n"):
            self.assertEqual(findings("# Example\n\n" + body), [])

    def test_nested_sections_are_not_a_plain_outline(self):
        self.assertEqual(findings("# Tasks\n\n## Names\n\nWorker setup\n\nRetry policy\n"), [])

    def test_an_html_example_is_not_navigation(self):
        self.assertEqual(findings("# Example\n\n<div>Worker setup</div>\n\nRetry policy\n"), [])

    def test_self_titles_cannot_supply_a_missing_destination(self):
        self.assertEqual(findings("# Worker setup\n\nWorker setup\n\nRetry policy\n",
                                  {"references/setup.md": "# Different title\n\nA useful complete fact.\n"}), [])

    def test_unrelated_folders_do_not_supply_local_destinations(self):
        self.assertEqual(findings("# Tasks\n\nWorker setup\n\nRetry policy\n",
                                  path="references/other/deep/outline.md"), [])

    def test_section_headings_do_not_impersonate_page_titles(self):
        self.assertEqual(findings("# Tasks\n\nWorker setup\n\nRetry policy\n",
                                  {"references/setup.md": "## Worker setup\n\nA complete fact.\n"}), [])
