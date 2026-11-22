"""Procedure gaps receive review while complete and literal sequences stay valid."""
import unittest
from test_quality_topology import check


def findings(body):
    report = check({"references/procedure.md": body})
    return [row for row in report["all_findings"] if row["code"] == "numbered_step_gap"]


class StepTests(unittest.TestCase):
    def test_explicit_jump_has_source_numbers_locations_and_review_confidence(self):
        rows = findings("# Algorithm\n\n1. Read the limits.\n2. Compute the bounds.\n4. Apply the bounds.\n")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["confidence"], "review")
        self.assertEqual(rows[0]["detail"], {"line": 5, "previous_line": 4,
                         "previous_number": 2, "number": 4, "expected_number": 3})

    def test_gap_across_detached_bullets_is_visible(self):
        body = "# Layout procedure\n\n1. Read the bounds.\n2. Read spacing.\n\n- Measure each child.\n\n4. Place children.\n"
        self.assertEqual(len(findings(body)), 1)

    def test_gap_across_an_explanatory_paragraph_is_visible(self):
        self.assertEqual(len(findings("# Steps\n\n1. Read input.\n2. Validate input.\n\nCheck the result.\n\n4. Save it.\n")), 1)

    def test_parenthesized_markers_are_supported(self):
        self.assertEqual(len(findings("# Procedure\n\n1) Read input.\n3) Save output.\n")), 1)

    def test_complete_sequence_is_valid(self):
        self.assertEqual(findings("# Algorithm\n\n1. Read input.\n2. Validate input.\n3. Save output.\n"), [])

    def test_automatic_one_markers_do_not_claim_missing_content(self):
        self.assertEqual(findings("# Steps\n\n1. Read input.\n1. Validate input.\n3. Save output.\n"), [])

    def test_new_heading_resets_numbering(self):
        self.assertEqual(findings("# Steps\n\n1. Read input.\n2. Validate.\n\n## Excerpt\n\n4. Save output.\n"), [])

    def test_thematic_break_resets_numbering(self):
        self.assertEqual(findings("# Steps\n\n1. Read input.\n2. Validate.\n\n---\n\n4. Save output.\n"), [])

    def test_a_new_one_list_resets_after_prose(self):
        self.assertEqual(findings("# Steps\n\n1. Read input.\n2. Validate.\n\nAnother procedure.\n\n1. Save output.\n"), [])

    def test_nested_numbering_is_outside_this_check(self):
        self.assertEqual(findings("# Algorithm\n\n- Nested example:\n\n  1. Read input.\n  3. Save output.\n"), [])

    def test_quoted_list_is_an_example(self):
        self.assertEqual(findings("# Steps\n\n> 1. Read input.\n> 3. Save output.\n"), [])

    def test_fenced_and_indented_examples_are_protected(self):
        for body in ("```text\n1. Read input.\n3. Save output.\n```\n", "    1. Read input.\n    3. Save output.\n"):
            self.assertEqual(findings("# Steps\n\n" + body), [])

    def test_nonprocedure_numbered_facts_are_excluded(self):
        self.assertEqual(findings("# Selected records\n\n1. First record.\n3. Third record.\n"), [])

    def test_a_cue_inside_code_does_not_activate_the_rule(self):
        self.assertEqual(findings("# Records\n\n```text\nAlgorithm\n```\n\n1. First record.\n3. Third record.\n"), [])

    def test_bare_number_labels_do_not_join_independent_notes_into_a_procedure(self):
        body = "# Format notes\n\nSkip this step unless needed.\n\n1.\n\nOne value.\n\n2.\n\nAnother value.\n\n7.\n\nA separate note.\n"
        self.assertEqual(findings(body), [])
