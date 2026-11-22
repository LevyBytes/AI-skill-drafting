"""Neutral shell fixtures check detached options without executing commands."""
import unittest
from test_quality_topology import check

SLASH = chr(92)


def findings(body, language="bash"):
    text = "# Request\n\n```" + language + "\n" + body + "\n```\n"
    return [r for r in check({"references/request.md": text})["all_findings"] if r["code"] == "detached_shell_option"]


class ShellTests(unittest.TestCase):
    def test_missing_continuation_is_review_with_physical_location(self):
        result = findings("curl 'https://example.invalid'\n--header 'Accept: text/plain'")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["confidence"], "review")
        self.assertEqual(result[0]["detail"], {"line": 5, "curl_line": 4, "option": "--header"})

    def test_each_detached_option_is_reported(self):
        self.assertEqual(len(findings("curl 'https://example.invalid'\n--header 'A: b'\n--data 'text'")), 2)

    def test_missing_continuation_after_valid_first_line(self):
        self.assertEqual(len(findings("curl 'https://example.invalid' " + SLASH + "\n--header 'A: b'\n--data 'text'")), 1)

    def test_correct_continuations_remain_clear(self):
        body = "curl 'https://example.invalid' " + SLASH + "\n--header 'A: b' " + SLASH + "\n--data 'text'"
        self.assertEqual(findings(body), [])

    def test_quoted_multiline_data_is_not_an_option(self):
        self.assertEqual(findings("curl --data 'first\n--header text inside data\nlast'"), [])

    def test_quoted_command_description_is_not_executed(self):
        self.assertEqual(findings("printf 'curl example\n--header sample'"), [])

    def test_double_quoted_multiline_data_is_preserved(self):
        self.assertEqual(findings('curl --data "first\n--header data\nlast"'), [])

    def test_comments_cannot_supply_continuation(self):
        self.assertEqual(len(findings("curl example\n# sample note\n--header 'A: b'")), 1)

    def test_comment_only_command_is_preserved(self):
        self.assertEqual(findings("# curl example\n--header sample"), [])

    def test_option_reference_without_curl_is_preserved(self):
        self.assertEqual(findings("--header sample\n--data value"), [])

    def test_another_command_ends_the_curl_context(self):
        self.assertEqual(findings("curl example\nprintf '%s' " + SLASH + "\n--header"), [])

    def test_heredoc_body_is_outside_bounded_check(self):
        self.assertEqual(findings("cat <<'END'\ncurl example\n--header data\nEND"), [])

    def test_substitution_is_outside_bounded_check(self):
        self.assertEqual(findings('result=$(curl example\n--header "A: b")'), [])

    def test_text_and_other_languages_are_preserved(self):
        for language in ("text", "json", "powershell", "javascript"):
            self.assertEqual(findings("curl example\n--header sample", language), [])

    def test_unlabelled_and_shell_dialects_are_checked(self):
        for language in ("", "sh", "zsh", "shell"):
            self.assertEqual(len(findings("curl example\n--header sample", language)), 1)

    def test_escaped_final_backslash_does_not_continue(self):
        self.assertEqual(len(findings("curl example " + SLASH * 2 + "\n--header sample")), 1)

    def test_indented_block_location(self):
        report = check({"references/request.md": "# Example\n\n    curl example\n    --header sample\n"})
        rows = [r for r in report["all_findings"] if r["code"] == "detached_shell_option"]
        self.assertEqual(rows[0]["detail"]["line"], 4)

    def test_quoted_fence_location(self):
        report = check({"references/request.md": "# Example\n\n> ```bash\n> curl example\n> --header sample\n> ```\n"})
        rows = [r for r in report["all_findings"] if r["code"] == "detached_shell_option"]
        self.assertEqual(rows[0]["detail"]["line"], 5)

    def test_inline_example_is_not_a_shell_block(self):
        self.assertEqual(check({"references/request.md": "# Example\n\nWrite `curl example --header sample`.\n"})["findings"].get("detached_shell_option", 0), 0)

    def test_unterminated_string_has_no_speculative_finding(self):
        self.assertEqual(findings("curl 'unclosed\n--header sample"), [])
