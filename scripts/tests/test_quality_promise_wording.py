"""Protect code-promise wording and ordinary uses of blocks and programs."""
import unittest
from test_quality_promises import findings


class CodePromiseWordingTests(unittest.TestCase):
    def test_block_that_follows_needs_its_object(self):
        self.assertEqual(len(findings("Create `worker.cs`.\n\nThe block that follows saves output.")), 1)

    def test_next_block_needs_its_object(self):
        self.assertEqual(len(findings("Create `worker.js`.\n\nThis next block writes the result.")), 1)

    def test_following_block_needs_its_object(self):
        self.assertEqual(len(findings("Create `worker.py`.\n\nThe following block submits the job.")), 1)

    def test_full_program_reads_as_follows_needs_its_object(self):
        self.assertEqual(len(findings("The full program reads as follows (`Worker.cs`):")), 1)

    def test_finished_script_is_this_needs_its_object(self):
        self.assertEqual(len(findings("The finished script is this (`worker.js`):")), 1)

    def test_below_is_the_full_program_needs_its_object(self):
        self.assertEqual(len(findings("Below is the full program (`worker.py`):")), 1)

    def test_ordinary_city_block_is_preserved(self):
        self.assertEqual(findings("Walk to the next block, then turn left."), [])

    def test_block_without_filename_context_is_preserved(self):
        self.assertEqual(findings("The following block describes the survey area."), [])

    def test_full_program_fact_without_forward_cue_is_preserved(self):
        self.assertEqual(findings("The full program writes each result to disk."), [])

    def test_finished_script_with_link_is_preserved(self):
        self.assertEqual(findings("The finished script is this: [source](https://example.com/run.js)."), [])

    def test_following_block_with_code_is_preserved(self):
        text = "Create `worker.py`.\n\nThe following block runs:\n\n```py\nrun()\n```"
        self.assertEqual(findings(text), [])

    def test_next_step_code_does_not_supply_the_missing_block(self):
        text = "Create `worker.py`.\n\n1. The following block uploads.\n\n2. Save:\n\n   ```py\n   save()\n   ```"
        self.assertEqual(len(findings(text)), 1)

    def test_code_following_a_brace_is_not_a_forward_promise(self):
        self.assertEqual(findings("Indent the code following an opening brace automatically."), [])

    def test_application_full_screen_fact_is_preserved(self):
        self.assertEqual(findings("Inside the application's window, video cannot play in full-screen mode."), [])

    def test_debugging_code_before_a_different_following_subject_is_preserved(self):
        self.assertEqual(findings("Debug code through the browser tool; the following techniques also help."), [])

    def test_code_positioning_an_element_below_another_is_preserved(self):
        self.assertEqual(findings("This assumes your code has positioned the tooltip below the control."), [])

    def test_code_generation_tasks_are_not_code_block_promises(self):
        self.assertEqual(findings("The two code generation tasks below are produced.\n\n1. Read input.\n2. Emit output."), [])

    def test_description_of_code_syntax_and_later_detail_is_preserved(self):
        self.assertEqual(findings("Write transformation code in C syntax (more detail follows below)."), [])

    def test_later_code_reference_is_not_an_explicit_code_object_promise(self):
        self.assertEqual(findings("Change your code or use the delay property (see below)."), [])

    def test_code_as_shown_below_without_example_is_reported(self):
        self.assertEqual(len(findings("Replace those calls with pure Python code, as shown below.")), 1)
