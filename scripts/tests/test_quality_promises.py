"""Cover lost promised code while preserving linked programs and populated examples."""
import unittest
from test_quality_topology import check


def findings(text):
    report = check({"references/worker.md": "# Worker\n\n" + text + "\n"})
    return [row for row in report["all_findings"] if row["code"] == "promised_code_missing"]


class CodePromiseTests(unittest.TestCase):
    def test_next_block_without_code_has_review_confidence_and_line(self):
        row = findings("The next code block submits the job.")[0]
        self.assertEqual((row["confidence"], row["detail"]["line"]), ("review", 3))

    def test_finished_application_without_program_is_reported(self):
        self.assertEqual(len(findings("The finished application in full (`Worker.cs`):")), 1)

    def test_file_content_below_without_configuration_is_reported(self):
        self.assertEqual(len(findings("Create `settings.xml` with the content below:")), 1)

    def test_peer_step_does_not_supply_the_missing_block(self):
        text = "1. The next code block uploads input.\n\n2. Submit this:\n\n   ```py\n   submit()\n   ```"
        self.assertEqual(len(findings(text)), 1)

    def test_peer_heading_does_not_supply_the_missing_block(self):
        self.assertEqual(len(findings("The following code block uploads.\n\n# Other\n\n```py\nsubmit()\n```")), 1)

    def test_empty_fence_does_not_supply_code(self):
        self.assertEqual(len(findings("The snippet below uploads.\n\n```py\n\n```")), 1)

    def test_nonempty_fence_supplies_code(self):
        self.assertEqual(findings("The snippet below uploads.\n\n```py\nupload()\n```"), [])

    def test_indented_code_supplies_the_program(self):
        self.assertEqual(findings("The complete program:\n\n    run()"), [])

    def test_same_paragraph_source_link_is_preserved(self):
        self.assertEqual(findings("The complete program is in the [source](https://example.com/worker.py)."), [])

    def test_following_source_link_supplies_the_program(self):
        self.assertEqual(findings("The complete application:\n\n- [Source](https://example.com/worker.cs)"), [])

    def test_child_heading_can_supply_code(self):
        self.assertEqual(findings("The program looks like this:\n\n## Python\n\n```py\nrun()\n```"), [])

    def test_reference_style_source_link_is_preserved(self):
        self.assertEqual(findings("The complete program is in [source][sample].\n\n[sample]: https://example.com/run.py"), [])

    def test_quoted_promise_is_preserved(self):
        self.assertEqual(findings("> The next code block uploads a file."), [])

    def test_fenced_promise_literal_is_preserved(self):
        self.assertEqual(findings('```py\ntext = "The next code block uploads."\n```'), [])

    def test_inline_promise_literal_is_preserved(self):
        self.assertEqual(findings("The literal `The next code block uploads` is test data."), [])

    def test_complete_factual_description_does_not_promise_code(self):
        self.assertEqual(findings("The application uploads input and saves the result."), [])

    def test_configuration_fence_supplies_file_content(self):
        self.assertEqual(findings('Create `settings.json` with content below:\n\n```json\n{"ready": true}\n```'), [])

    def test_previous_code_does_not_supply_a_forward_promise(self):
        self.assertEqual(len(findings("```py\nrun()\n```\n\nThe complete program follows.")), 1)

    def test_nested_step_code_is_preserved(self):
        self.assertEqual(findings("1. The following code block runs:\n\n   ```py\n   run()\n   ```\n\n2. Check the result."), [])

    def test_each_missing_promise_has_its_own_location(self):
        rows = findings("1. The next code block uploads.\n\n2. The next code block submits.")
        self.assertEqual([row["detail"]["line"] for row in rows], [3, 5])

    def test_following_code_without_word_block_is_visible(self):
        self.assertEqual(len(findings("The following code uploads input:")), 1)

    def test_block_of_code_word_order_is_visible(self):
        self.assertEqual(len(findings("The next block of code submits input.")), 1)

    def test_complete_program_description_is_not_a_forward_promise(self):
        self.assertEqual(findings("The complete program emits its result on standard output."), [])

    def test_complete_application_goal_is_not_a_forward_promise(self):
        self.assertEqual(findings("Build a complete application using these APIs."), [])

    def test_table_literal_is_not_a_prose_promise(self):
        self.assertEqual(findings("| Label | Meaning |\n| --- | --- |\n| The next code block | A test string. |"), [])

    def test_code_below_without_word_block_is_visible(self):
        self.assertEqual(len(findings("The code below submits the job.")), 1)

    def test_see_also_link_cannot_supply_the_promised_program(self):
        text = "The program looks like this:\n\n## See also\n\n- [Quickstart](https://example.com/guide)"
        self.assertEqual(len(findings(text)), 1)

    def test_code_before_see_also_supplies_the_program(self):
        text = "The complete program:\n\n```py\nrun()\n```\n\n## See also\n\n- [Guide](https://example.com/guide)"
        self.assertEqual(findings(text), [])
