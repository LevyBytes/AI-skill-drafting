"""CLI review evidence is explicit, hash-bound and cannot waive hard requirements."""
import json
import os
import subprocess
import sys
import unittest
from support import PACKAGE, spec, workspace
from drafting.render import render
from drafting.storage import digest, save, write_tree


class ContextualVerify(unittest.TestCase):
    def setUp(self):
        self.work = workspace()
        self.root = self.work / "example-skill"
        files, _ = render(spec())
        self.path = "references/release-2030.md"
        files[self.path] = b"# Release 2030\n\nThe protocol adds an optional limit.\n"
        files["references/service-setup.md"] += b"\n[Release](release-2030.md)\n"
        write_tree(self.root, files)
        self.review = self.work / "review.json"
        self.entry = {"path": self.path, "code": "suspect_ordinal_or_hash_name",
                      "sha256": digest(files[self.path]), "reason": "2030 is the protocol release year."}

    def invoke(self, expected, review=True):
        command = [sys.executable, str(PACKAGE / "scripts/skill_builder.py"), "verify", "--input", str(self.root)]
        if review:
            command.extend(["--dispositions", str(self.review)])
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_review_is_required_and_preserved(self):
        self.assertFalse(self.invoke(1, review=False)["passed"])
        save(self.review, [self.entry])
        report = self.invoke(0)
        self.assertEqual(report["contextual_dispositions"], [self.entry])

    def test_stale_hash_is_rejected(self):
        save(self.review, [self.entry])
        (self.root / self.path).write_bytes(b"# Changed\n\nChanged meaning.\n")
        self.assertIn("Stale", self.invoke(2)["error"])

    def test_blank_reason_is_rejected(self):
        save(self.review, [{**self.entry, "reason": " "}])
        self.assertIn("unsupported", self.invoke(2)["error"])

    def test_hard_failure_cannot_be_waived(self):
        save(self.review, [{**self.entry, "code": "local_link"}])
        self.assertIn("cannot be waived", self.invoke(2)["error"])

    def test_non_list_is_rejected(self):
        save(self.review, {})
        self.assertIn("JSON list", self.invoke(2)["error"])

    def test_malformed_record_is_rejected_without_traceback(self):
        for entry in (None, "record", {}, {**self.entry, "reason": 4}):
            with self.subTest(entry=entry):
                save(self.review, [entry])
                self.assertIn("Invalid contextual", self.invoke(2)["error"])

    def test_embedded_review_is_rejected(self):
        self.review = self.root / "review.json"
        save(self.review, [self.entry])
        self.assertIn("outside", self.invoke(2)["error"])
