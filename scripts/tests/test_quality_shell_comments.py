"""Neutral fixtures distinguish shell comment errors from URLs and quoted data."""
import unittest
from test_quality_topology import check


def findings(body, language="curl"):
    page = "# Request\n\n```" + language + "\n" + body + "\n```\n"
    return check({"references/request.md": page})["all_findings"]


def comments(body, language="curl"):
    return [row for row in findings(body, language) if row["code"] == "shell_slash_comment"]


class ShellCommentTests(unittest.TestCase):
    def test_slash_comment_before_curl_has_physical_location(self):
        rows = comments("// Request description\ncurl https://example.invalid")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["confidence"], "review")
        self.assertEqual(rows[0]["detail"], {"line": 4, "language": "curl"})

    def test_each_comment_is_reported(self):
        self.assertEqual(len(comments("// First\n// Second\ncurl example")), 2)

    def test_comment_after_command_is_reported(self):
        self.assertEqual(len(comments("curl example\n  // trailing explanation")), 1)

    def test_bare_slashes_are_reported(self):
        self.assertEqual(len(comments("//\ncurl example")), 1)

    def test_supported_languages(self):
        for language in ("", "bash", "sh", "zsh", "shell", "curl"):
            self.assertEqual(len(comments("// note\ncurl example", language)), 1)

    def test_other_languages_are_preserved(self):
        for language in ("javascript", "cpp", "text", "powershell"):
            self.assertEqual(comments("// note\ncurl example", language), [])

    def test_hash_comment_is_preserved(self):
        self.assertEqual(comments("# // documented note\ncurl example"), [])

    def test_urls_and_double_slash_paths_are_preserved(self):
        self.assertEqual(comments("curl https://example.invalid\n//server/share/tool"), [])

    def test_quoted_multiline_payload_is_preserved(self):
        self.assertEqual(comments("curl --data 'first\n// payload value\nlast'"), [])

    def test_double_quoted_description_is_preserved(self):
        self.assertEqual(comments('printf "// note"\ncurl example'), [])

    def test_no_curl_command_is_preserved(self):
        self.assertEqual(comments("// note\nprintf '%s' curl"), [])

    def test_quoted_curl_does_not_activate_check(self):
        self.assertEqual(comments("// note\nprintf 'curl example'"), [])

    def test_curl_fence_also_checks_detached_options(self):
        rows = findings("curl example\n--header 'A: b'")
        self.assertEqual(len([row for row in rows if row["code"] == "detached_shell_option"]), 1)

    def test_bounded_exclusions_are_preserved(self):
        for body in ("// note\ncurl 'unfinished", "// note\nvalue=$(curl example)", "cat <<END\n// note\ncurl example\nEND"):
            self.assertEqual(comments(body), [])

    def test_indented_code_location(self):
        rows = check({"references/request.md": "# Request\n\n    // note\n    curl example\n"})["all_findings"]
        self.assertEqual([row["detail"]["line"] for row in rows if row["code"] == "shell_slash_comment"], [3])

    def test_quoted_fence_location(self):
        rows = check({"references/request.md": "# Request\n\n> ```curl\n> // note\n> curl example\n> ```\n"})["all_findings"]
        self.assertEqual([row["detail"]["line"] for row in rows if row["code"] == "shell_slash_comment"], [4])
