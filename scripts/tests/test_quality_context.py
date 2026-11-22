"""Incomplete promises remain visible while real enumerations and examples stay valid."""
import unittest
from test_quality_topology import check


def missing(text):
    report = check({"references/worker.md": text})
    return [f for f in report["all_findings"] if f["code"] == "promised_enumeration_missing"]


class ContextTests(unittest.TestCase):
    def test_missing_tool_table_has_a_physical_location_and_review_confidence(self):
        result = missing("# Tools\n\nThese are the available worker tools:\n\nNote\n\nOther tasks require manual work.\n")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["detail"]["line"], 3)
        self.assertEqual(result[0]["confidence"], "review")

    def test_missing_examples_are_not_hidden_by_long_surrounding_prose(self):
        result = missing("# Guide\n\nThe worker accepts many operation types. Select one for the current task. Review its requirements before continuing.\n\nA few examples are shown here:\n")
        self.assertEqual(len(result), 1)

    def test_feature_introduction_without_features_is_visible(self):
        self.assertEqual(len(missing("# Features\n\nThe service has several capabilities, among them:\n")), 1)

    def test_real_lists_satisfy_the_promise(self):
        for body in ("- Submit a job.\n- Inspect a job.\n", "1. Submit a job.\n2. Inspect a job.\n"):
            self.assertEqual(missing("# Tools\n\nThese are the tools:\n\n" + body), [])

    def test_plain_paragraphs_and_comma_lists_supply_real_entries(self):
        for body in ("Submit\n\nInspect\n", "submitJob, inspectJob, and cancelJob.\n", "Submit a job to the service.\n"):
            self.assertEqual(missing("# Tools\n\nThese are the tools:\n\n" + body), [])

    def test_complete_description_before_a_note_supplies_the_entry(self):
        text = "# Mode\n\nThese are the modes:\n\nSafe\n\nValidates each job before submission.\n\nNote\n\nRetry delays may vary.\n"
        self.assertEqual(missing(text), [])

    def test_html_enumeration_is_not_missing(self):
        text = "# Modes\n\nThese are the modes:\n\n<table><tr><td>Safe</td><td>Validate first</td></tr></table>\n"
        self.assertEqual(missing(text), [])

    def test_empty_html_enumeration_or_comment_does_not_supply_entries(self):
        for body in ("<table><tr><td>&nbsp;</td></tr></table>\n", "<!-- table will be supplied here -->\n"):
            self.assertEqual(len(missing("# Modes\n\nThese are the modes:\n\n" + body)), 1)

    def test_real_table_satisfies_the_promise(self):
        text = "# Tools\n\nThese are the tools:\n\n| Tool | Action |\n| --- | --- |\n| Submit | Send a job. |\n"
        self.assertEqual(missing(text), [])

    def test_fenced_and_indented_examples_satisfy_the_promise(self):
        for body in ("```text\nworker.submit()\n```\n", "    worker.submit()\n"):
            self.assertEqual(missing("# Example\n\nUse the following example:\n\n" + body), [])

    def test_followup_links_include_reference_style_links(self):
        for body in ("[Details](details.md)\n", "[Details][guide]\n\n[guide]: details.md\n"):
            self.assertEqual(missing("# Tools\n\nThese are the tools:\n\n" + body), [])

    def test_populated_subsections_supply_the_enumeration(self):
        text = "# Tools\n\nThese are the tools:\n\n## Submit\n\nSend a job.\n\n## Inspect\n\nRead the job result.\n"
        self.assertEqual(missing(text), [])

    def test_a_later_peer_section_cannot_supply_the_missing_list(self):
        text = "# Guide\n\n## Tools\n\nThese are the tools:\n\n## Examples\n\n- A separate example.\n"
        self.assertEqual(len(missing(text)), 1)

    def test_empty_subsection_cannot_borrow_a_later_peer_sections_content(self):
        text = "# Guide\n\n## Tools\n\nThese are the tools:\n\n### Empty\n\n## Results\n\nThe request returns a job identifier.\n"
        self.assertEqual(len(missing(text)), 1)

    def test_quoted_promises_and_inline_literals_are_not_instructions(self):
        for text in ("# Quote\n\n> These are the tools:\n", "# Literal\n\nWrite `These are the tools:` in the sample.\n"):
            self.assertEqual(missing(text), [])

    def test_inline_enumerations_and_short_complete_facts_are_preserved(self):
        for text in ("# Modes\n\nThe modes include fast and safe.\n", "# Worker\n\nThe worker supports only local requests.\n"):
            self.assertEqual(missing(text), [])

    def test_no_colon_what_follows_table_promise_is_visible(self):
        self.assertEqual(len(missing("# Tasks\n\nWhat follows is a table describing supported upload actions.\n")), 1)

    def test_table_that_follows_promise_is_visible_without_a_colon(self):
        self.assertEqual(len(missing("# Tasks\n\nThe supported actions are listed in the table that follows.\n")), 1)

    def test_other_forward_table_forms_are_visible(self):
        for text in ("The table below lists retry limits.", "The following table lists retry limits."):
            self.assertEqual(len(missing("# Limits\n\n" + text + "\n")), 1)

    def test_below_are_introduction_without_entries_is_visible(self):
        self.assertEqual(len(missing("# Examples\n\nBelow are typical upload workflows:\n")), 1)

    def test_populated_tables_and_links_satisfy_forward_table_promises(self):
        for body in ("| Mode | Limit |\n| --- | --- |\n| Safe | Three retries |\n", "[Limits](limits.md)\n"):
            self.assertEqual(missing("# Limits\n\nThe table below lists retry limits.\n\n" + body), [])

    def test_forward_table_phrases_in_code_and_quotes_are_not_promises(self):
        for text in ("`The table below` is literal sample text.", "> The following table lists retry limits.",
                     "```text\nThe table below lists retry limits.\n```", "    The table below lists retry limits."):
            self.assertEqual(missing("# Examples\n\n" + text + "\n"), [])
