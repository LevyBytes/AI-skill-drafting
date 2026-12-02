"""run.py's --changed and --files selection, on a sample skill, with Git replaced by sample status output."""
import unittest
from support import workspace
import run

SAMPLE = {
    "scripts/drafting/__init__.py": "",
    "scripts/drafting/core.py": "VALUE = 1\n",
    "scripts/tool.py": 'from drafting.core import VALUE\nFLAG = "--self-test"\n',
    "scripts/tests/support.py": "import sys\n",
    "scripts/tests/test_core.py": "from support import sys\nfrom drafting.core import VALUE\n",
    "scripts/tests/test_data.py": 'DATA = "catalog.json"\n',
    "scripts/tests/test_docs.py": '"""Names README.md only in this docstring."""\n',
    "assets/catalog.json": "{}\n",
    "README.md": "# Sample\n",
    "ignored/test_hidden.py": "",
    ".gitignore": "ignored/\n*.log\n",
}


class Selection(unittest.TestCase):
    def setUp(self):
        self.root = workspace()
        for path, text in SAMPLE.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8", newline="\n")
        self.files = run.files_of(self.root)
        self.tests = ["scripts/tests/test_core.py", "scripts/tests/test_data.py", "scripts/tests/test_docs.py",
                      "scripts/tool.py"]

    def select(self, *changed):
        return run.selection(self.root, self.files, self.tests, set(changed))

    def test_ignored_folders_are_skipped(self):
        self.assertNotIn("ignored/test_hidden.py", self.files)

    def test_imported_module_runs_its_importers(self):
        self.assertEqual(self.select("scripts/drafting/core.py"), (["scripts/tests/test_core.py", "scripts/tool.py"], []))

    def test_shared_helper_runs_every_test_that_imports_it(self):
        self.assertEqual(self.select("scripts/tests/support.py"), (["scripts/tests/test_core.py"], []))

    def test_named_data_file_runs_its_reader(self):
        self.assertEqual(self.select("assets/catalog.json"), (["scripts/tests/test_data.py"], []))

    def test_docstring_mention_runs_nothing(self):
        self.assertEqual(self.select("README.md"), ([], ["README.md"]))

    def test_changed_test_runs_itself(self):
        self.assertEqual(self.select("scripts/tests/test_docs.py", "notes/new.md"),
                         (["scripts/tests/test_docs.py"], ["notes/new.md"]))

    def test_git_status_paths(self):
        status = (b" M skill/scripts/tool.py\0?? skill/assets/new.json\0R  skill/scripts/b.py\0skill/scripts/a.py\0"
                  b" D skill/README.md\0M  other/x.py\0")
        self.assertEqual(run.changed_from_status(status, "skill/"),
                         {"scripts/tool.py", "assets/new.json", "scripts/b.py", "scripts/a.py", "README.md"})

    def test_changed_by_git_with_git_replaced(self):
        answers = {("rev-parse", "--show-prefix"): b"\n",
                   ("status", "--porcelain=v1", "-z", "--untracked-files=all"): b" M assets/catalog.json\0"}
        changed = run.changed_by_git(self.root, lambda args: answers[tuple(args)], find_git=lambda: "git")
        self.assertEqual(changed, {"assets/catalog.json"})

    def test_missing_git_is_refused(self):
        with self.assertRaises(run.Refused):
            run.changed_by_git(self.root, find_git=lambda: None)


if __name__ == "__main__":
    unittest.main()
