"""Protect useful technical notation while retaining real prose defect detection."""
import os
from pathlib import Path
import unittest
import uuid
from drafting.quality import audit
from drafting.quality_pages import inspect_page, split


def findings(text, common=()):
    rows = []
    inspect_page("references/example.md", split(text), set(),
                 lambda code, *args: rows.append(code), set(common))
    return set(rows)


class TechnicalContent(unittest.TestCase):
    def test_declarations_are_content_and_not_empty_sections(self):
        declaration = "### impl<T> [Exact](https://example.org/exact) for Cursor<T>"
        cases = ("# Cursor\n\n" + declaration + "\n",
                 "# Cursor\n\nWalks the next item.\n\n" + declaration + "\n")
        for text in cases:
            with self.subTest(text=text):
                self.assertFalse(findings(text) & {"heading_only_page", "empty_section", "stub_page"})
        self.assertIn("heading_only_page", findings("# Heading\n\n## Missing detail\n"))
        self.assertIn("empty_section", findings("# Heading\n\nUseful body.\n\n## Missing detail\n"))

    def test_declaration_routes_are_not_junk(self):
        root = Path(os.environ["SKILL_DRAFTING_TEST_ROOT"]) / uuid.uuid4().hex
        (root / "references").mkdir(parents=True)
        (root / "SKILL.md").write_text("# Example\n\n- Open when selecting a bound. [Bound](references/bound.md).\n",
                                     encoding="utf-8", newline="\n")
        (root / "references/bound.md").write_text("# Bound\n\n### impl Exact for Cursor\n", encoding="utf-8", newline="\n")
        report = audit(root)
        self.assertNotIn("route_to_junk", report["findings"])
        (root / "references/bound.md").write_text("# Bound\n", encoding="utf-8", newline="\n")
        self.assertIn("route_to_junk", audit(root)["findings"])

    def test_inline_literals_do_not_become_broken_markup(self):
        for literal in ("`*mut *mut T`", "``*mut *mut T and `quoted` ``"):
            self.assertNotIn("broken_markup", findings("# Pointer\n\nUse " + literal + ".\n"))
        self.assertIn("broken_markup", findings("# Field\n\n*property *field_name\n"))
        self.assertIn("broken_markup", findings("# Field\n\n`safe` and *property *field_name\n"))
        self.assertIn("broken_markup", findings("# Field\n\n\\`*property *field_name\\`\n"))

    def test_grammar_optionality_is_not_encoding_damage(self):
        grammar = "# Grammar\n\nReferenceType " + chr(0x2192) + " & Lifetime? mut? Type\n"
        self.assertNotIn("encoding_damage", findings(grammar))
        self.assertNotIn("encoding_damage", findings("# Grammar\n\nReferenceType ::= & Lifetime? mut? Type\n"))
        self.assertIn("encoding_damage", findings("# Name\n\nRen? is invalid here.\n"))
        self.assertIn("encoding_damage", findings(grammar + "\nThis has " + chr(0xfffd) + " damage.\n"))

    def test_grammar_alternatives_are_not_table_fragments(self):
        grammar = "# Grammar\n\nType " + chr(0x2192) + "\n BaseType\n | Alternate\n | ( Tuple , )\n"
        self.assertNotIn("orphan_table_fragment", findings(grammar))
        self.assertIn("orphan_table_fragment", findings("# Table\n\n| Name\n"))
        self.assertIn("orphan_table_fragment", findings(grammar + "\nA separate table follows.\n\n| Name\n"))

    def test_code_string_heading_remains_inside_fence(self):
        text = '# Example\n\n```text\nlet text = "hello\n# literal heading\nworld";\n```\n'
        self.assertNotIn("multiple_titles", findings(text))
        self.assertIn("multiple_titles", findings("# First\n\nOne fact.\n\n# Second\n\nAnother fact.\n"))
