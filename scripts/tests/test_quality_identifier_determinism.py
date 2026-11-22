"""Keep collision aliases stable without flagging valid exact or literal names."""
import unittest
from drafting.quality_routes import identifier_index, mangled, report_mangled

ALIASES = "`NX_Supply40_38` and `nx_supply40_38`"


def index(text):
    return identifier_index({"reference.md": text}, ["reference.md"])


class IdentifierDeterminism(unittest.TestCase):
    def test_collision_has_stable_exact_alias_in_both_indexes(self):
        for text in (ALIASES, "`nx_supply40_38` and `NX_Supply40_38`"):
            with self.subTest(text=text):
                spaced, shaped, _ = index(text)
                self.assertEqual(spaced["nx supply40 38"], "NX_Supply40_38")
                self.assertEqual(shaped["nxsupply4038"], ("NX_Supply40_38", 3))

    def test_collision_warning_has_stable_detail(self):
        rows = []
        report_mangled(lambda *row: rows.append(row), "reference.md", "nx supply40 38", index(ALIASES), {"line": 3})
        self.assertEqual(rows, [("mangled_identifier", "reference.md",
            {"line": 3, "identifier": "NX_Supply40_38", "text": "nx supply40 38"}, "review")])

    def test_exact_names_and_code_spans_remain_valid(self):
        for text in ("NX_Supply40_38", "nx_supply40_38", "`nx supply40 38`"):
            with self.subTest(text=text):
                self.assertIsNone(mangled(text, index(ALIASES)))

    def test_literal_lowercase_name_and_ordinary_spaced_words_remain_valid(self):
        self.assertIsNone(mangled("nxsupply4038", index(ALIASES + " and `nxsupply4038`")))
        self.assertIsNone(mangled("channel label name", index("`channel_label_name`")))
