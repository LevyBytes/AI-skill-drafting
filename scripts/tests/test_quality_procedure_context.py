"""Distinguish explicit procedure and code promises from technical vocabulary."""
import unittest
from drafting.markdown import PARSER
from drafting.quality_promises import inspect as promises
from drafting.quality_steps import inspect as steps


def findings(inspect, text):
    rows = []
    inspect("references/example.md", PARSER.parse(text),
            lambda code, path, detail: rows.append((code, detail)))
    return rows


class ProcedureContext(unittest.TestCase):
    def test_code_point_is_not_a_promised_code_example(self):
        for text in ("Read the next code point from the byte sequence.",
                     "The following code points represent text."):
            self.assertEqual(findings(promises, text), [])
        self.assertEqual(findings(promises, "The following code block shows the call:")[0][0],
                         "promised_code_missing")
        self.assertEqual(findings(promises, "The next code uses the cursor:")[0][0],
                         "promised_code_missing")
        self.assertEqual(findings(promises, "The following code block shows the call:\n\n```\ncall();\n```"), [])

    def test_marker_inside_paragraph_continuation_counts(self):
        text = ("# Procedure\n\n1. Select an owner.\n2. Find the setup function.\n\n"
                "```text\nsetup();\n```\n\n If it exists, extend it.\n"
                "3. Implement the operation.\n\n```text\noperate();\n```\n\n4. Register it.\n")
        self.assertEqual(findings(steps, text), [])
        damaged = text.replace("3. Implement the operation.\n", "")
        result = findings(steps, damaged)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1]["expected_number"], 3)

    def test_embedded_markers_keep_actual_gap_visible(self):
        text = "# Procedure\n\n1. Begin.\n2. Continue.\n\n More detail.\n4. Finish.\n"
        result = findings(steps, text)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1]["number"], 4)

    def test_code_and_quoted_markers_do_not_fill_a_gap(self):
        for inserted in ("> 3. Quoted example.\n", "```text\n3. Literal example.\n```\n"):
            text = "# Procedure\n\n1. Begin.\n2. Continue.\n\n" + inserted + "\n4. Finish.\n"
            result = findings(steps, text)
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0][1]["expected_number"], 3)
