"""Neutral extraction regressions exercise the shipped page checker."""
import unittest
from support import PACKAGE
from drafting.quality_pages import inspect_page, split


class TableArtifacts(unittest.TestCase):
    def findings(self, body):
        self.assertTrue((PACKAGE / "scripts/drafting").is_dir())
        findings = []
        inspect_page("references/contract.md", split("# Contract\n\n" + body), set(),
                     lambda code, path, detail=None, confidence=None: findings.append(code), set())
        return set(findings)

    def test_swallowed_heading(self):
        self.assertIn("table_structure_damage", self.findings("| Field | Note ### Another topic |\n"))

    def test_separator_contains_data(self):
        self.assertIn("table_structure_damage", self.findings("| --- | --- | argument `string` |\n"))

    def test_orphan_pipe(self):
        self.assertIn("orphan_table_fragment", self.findings("| Error\n"))

    def test_valid_single_column_table(self):
        self.assertNotIn("orphan_table_fragment", self.findings("| State\n| ---\n| ready\n"))

    def test_markup_in_link_path(self):
        for marker in ("`", "%60"):
            with self.subTest(marker=marker):
                body = f"[Reference](https://example.test/docs/{marker}topic{marker})\n"
                self.assertIn("malformed_external_url", self.findings(body))

    def test_literal_code_is_not_a_rendered_table_or_link(self):
        sample = "| Cell | ### Header |\n| Error\n[Guide](https://example.test/`topic`)\n"
        for body in ("```markdown\n" + sample + "```\n", "".join("    " + s + "\n" for s in sample.splitlines())):
            with self.subTest(body=body):
                self.assertFalse(self.findings(body) & {"table_structure_damage", "orphan_table_fragment", "malformed_external_url"})

    def test_valid_table_and_inline_literal(self):
        body = "| Field | Value |\n| --- | :---: |\n| heading | `### Topic` |\n| token | `a|b` |\n"
        self.assertFalse(self.findings(body) & {"table_structure_damage", "orphan_table_fragment"})

    def test_hash_symbols_and_widget_numbers_are_not_headings(self):
        for cell in ("Read widget # 0.", "An optional leading # is ignored."):
            self.assertNotIn("table_structure_damage", self.findings("| Meaning | " + cell + " |\n"))

    def test_valid_url_and_literal_query(self):
        self.assertNotIn("malformed_external_url", self.findings("[Guide](https://example.test/topic?q=%60value%60)\n"))
