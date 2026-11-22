"""Exercise Python example damage without rejecting other languages or valid syntax."""
import unittest
from test_quality_topology import check


def findings(body, language="python", title="Example"):
    text = "# " + title + "\n\n```" + language + "\n" + body + "\n```\n"
    return selected(text)


def selected(text):
    return [row for row in check({"references/worker.md": text})["all_findings"]
            if row["code"] == "python_keyword_parentheses"]


class PythonExampleTests(unittest.TestCase):
    def test_invalid_keyword_has_review_confidence_and_location(self):
        row = findings("config = Settings((mode = Choice.DEFAULT))")[0]
        self.assertEqual((row["confidence"], row["detail"]["line"], row["detail"]["argument"]), ("review", 4, "mode"))

    def test_each_invalid_argument_is_reported(self):
        self.assertEqual(len(findings("config = Settings((first = 4), (second = 10))")), 2)

    def test_misleading_javascript_fence_under_python_heading(self):
        self.assertEqual(len(findings("config = Settings((mode = 1));", "javascript", "Python configuration")), 1)

    def test_nested_python_heading_context(self):
        self.assertEqual(len(selected("# Guide\n## Python\n### Settings\n```js\nx = Settings((mode = 1));\n```")), 1)

    def test_unlabelled_python_example(self):
        self.assertEqual(len(findings("x = Settings((mode = 1))", "", "Python")), 1)

    def test_python_alias_and_uppercase_fence(self):
        for language in ("py", "PYTHON"):
            self.assertEqual(len(findings("x = Settings((mode = 1))", language)), 1)

    def test_valid_keywords_and_parenthesized_values(self):
        self.assertEqual(findings("config = Settings(mode=(1), other=(2 + 3))"), [])

    def test_comparison_is_valid(self):
        self.assertEqual(findings("config = Settings((mode == 1))"), [])

    def test_walrus_is_valid(self):
        self.assertEqual(findings("config = Settings((mode := 1))"), [])

    def test_defaults_and_lambda_are_valid(self):
        self.assertEqual(findings("def build(mode=1):\n    return (lambda value=2: value)()"), [])

    def test_strings_and_comments_are_not_arguments(self):
        self.assertEqual(findings('sample = "Settings((mode = 1))"\n# Settings((mode = 2))'), [])

    def test_javascript_assignment_expression_is_preserved(self):
        self.assertEqual(findings("config = Settings((mode = 1));", "javascript", "JavaScript"), [])

    def test_unknown_context_is_not_assumed_python(self):
        self.assertEqual(findings("config = Settings((mode = 1));", "", "Settings"), [])

    def test_json_under_python_heading_is_not_python(self):
        self.assertEqual(findings('{"sample": "Settings((mode = 1))"}', "json", "Python"), [])

    def test_sibling_heading_ends_python_context(self):
        self.assertEqual(selected("# Python\n# Other\n```js\nx = Settings((mode = 1));\n```"), [])

    def test_explicit_nested_javascript_heading_overrides_python(self):
        self.assertEqual(selected("# Python\n## JavaScript\n```js\nx = Settings((mode = 1));\n```"), [])

    def test_explicit_python_fence_overrides_other_heading(self):
        self.assertEqual(len(findings("x = Settings((mode = 1))", "python", "JavaScript")), 1)

    def test_quoted_fence_keeps_physical_location(self):
        row = selected("# Python\n\n> ```js\n> x = Settings((mode = 1));\n> ```")[0]
        self.assertEqual(row["detail"]["line"], 4)

    def test_indented_example_keeps_physical_location(self):
        row = selected("# Python\n\n    x = Settings((mode = 1))\n")[0]
        self.assertEqual(row["detail"]["line"], 3)

    def test_other_syntax_errors_are_outside_this_check(self):
        self.assertEqual(findings("def unfinished("), [])
