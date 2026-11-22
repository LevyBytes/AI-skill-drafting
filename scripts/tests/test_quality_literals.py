"""Neutral code examples expose possible lost escapes without rewriting literals."""
import unittest
from test_quality_topology import check


def findings(body, language="javascript"):
    text = "# Example\n\n```" + language + "\n" + body + "\n```\n"
    return [r for r in check({"references/worker.md": text})["all_findings"] if r["code"] == "suspicious_code_literal"]


class LiteralTests(unittest.TestCase):
    def test_joined_row_has_review_confidence_and_physical_location(self):
        result = findings('row = row + "rn" + name;')
        self.assertEqual(len(result), 1)
        self.assertEqual((result[0]["detail"]["line"], result[0]["confidence"]), (4, "review"))

    def test_augmented_join_is_visible(self):
        self.assertEqual(len(findings('row += "rn" + reply;')), 1)

    def test_repeated_tabs_on_one_line_are_one_review(self):
        self.assertEqual(len(findings('row = first + "t" + last + "t" + group;')), 1)

    def test_single_quoted_separator_is_visible(self):
        self.assertEqual(len(findings("row = row + 'rn' + name;")), 1)

    def test_stream_charset_typo_is_visible(self):
        self.assertEqual(findings('buffer.streamFromString(row, "uft-8");')[0]["detail"]["kind"], "encoding_spelling")

    def test_python_codec_typo_is_visible(self):
        self.assertEqual(len(findings('text.encode("uft-8")', "python")), 1)

    def test_python_keyword_charset_typo_is_visible(self):
        self.assertEqual(len(findings('open(path, encoding="uft-8")', "python")), 1)

    def test_typescript_is_checked(self):
        self.assertEqual(len(findings('row += "rn" + value;', "typescript")), 1)

    def test_correct_escaped_row_and_tab_literals_are_preserved(self):
        self.assertEqual(findings(r'row += "\r\n" + first + "\t" + last;'), [])

    def test_data_labels_and_prefixes_are_preserved(self):
        self.assertEqual(findings('const labels = ["rn", "t", "uft-8"]; label = "t" + value;'), [])

    def test_stream_data_argument_is_not_a_charset(self):
        self.assertEqual(findings('buffer.streamFromString("uft-8", "utf-8");'), [])

    def test_nested_data_call_is_not_a_charset(self):
        self.assertEqual(findings('buffer.streamFromString(data, label("uft-8"));'), [])

    def test_array_data_commas_do_not_change_the_argument_index(self):
        self.assertEqual(findings('buffer.streamFromString([first, "uft-8"], "utf-8");'), [])

    def test_script_comments_are_preserved(self):
        self.assertEqual(findings('// row += "rn" + value;\n/* text.encode("uft-8") */'), [])

    def test_python_comments_and_docstrings_are_preserved(self):
        self.assertEqual(findings('# row += "rn" + value\n\'\'\'row += "rn" + value\'\'\'', "python"), [])

    def test_script_templates_and_regular_expressions_are_preserved(self):
        self.assertEqual(findings('const sample = `row += "rn" + value`; const pattern = /x+"rn"+/;'), [])

    def test_text_and_json_fences_are_preserved(self):
        for language in ("text", "json"):
            self.assertEqual(findings('row += "rn" + value;', language), [])

    def test_script_encode_data_is_not_a_python_codec(self):
        self.assertEqual(findings('encoder.encode("uft-8");'), [])

    def test_inline_prose_literals_are_not_code_examples(self):
        report = check({"references/worker.md": '# Labels\n\nThe literal `row += "rn" + value` is sample text.\n'})
        self.assertNotIn("suspicious_code_literal", report["findings"])

    def test_indented_example_has_its_physical_location(self):
        report = check({"references/worker.md": '# Example\n\n    row += "rn" + value;\n'})
        rows = [r for r in report["all_findings"] if r["code"] == "suspicious_code_literal"]
        self.assertEqual(rows[0]["detail"]["line"], 3)

    def test_nested_fence_keeps_physical_location(self):
        report = check({"references/worker.md": '# Example\n\n> ```javascript\n> row += "rn" + value;\n> ```\n'})
        rows = [r for r in report["all_findings"] if r["code"] == "suspicious_code_literal"]
        self.assertEqual(rows[0]["detail"]["line"], 4)
