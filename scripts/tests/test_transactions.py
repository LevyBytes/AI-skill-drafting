import json
import unittest
from unittest.mock import patch
from support import decisions, prepared, spec, workspace
from drafting.preparation import load, prepare
from drafting.render import render
from drafting.storage import atomic, digest, encoded, inventory, read_json, save, tree, tree_digest, write_tree
from drafting.transactions import apply, deploy, rollback


def changed_only(before, after):
    """Decisions with records only for the inputs the change replaces or removes."""
    record = decisions(before, after)
    record["sources"] = {p: r for p, r in record["sources"].items() if r["action"] != "preserve"}
    return record


def staged(before, after, record, extra_live=None):
    """Prepare a change whose stage holds only the edited files; extra_live adds unchanged files to the live skill."""
    root = workspace()
    live = dict(before, **(extra_live or {}))
    write_tree(root / "live", live)
    write_tree(root / "proposal", {p: data for p, data in after.items() if live.get(p) != data})
    (root / "requirements.md").write_text("Frozen fixture requirements.\n", encoding="utf-8")
    save(root / "decisions.json", record)
    prepare(root / "live", root / "proposal", root / "work", root / "requirements.md", root / "decisions.json")
    return root


class Transactions(unittest.TestCase):
    def test_fresh_roundtrip_git_preserved(self):
        root = prepared()
        git = root / "live/.git"
        git.mkdir(); (git / "config").write_bytes(b"fixture git metadata\n")
        report = apply(root / "work")
        self.assertEqual(tree(root / "live"), {})
        deploy(root / "work", root / "live", report["digest"], "Fixture owner approval")
        self.assertEqual(tree(root / "live"), tree(root / "proposal"))
        rollback(root / "work", "Fixture rollback approval")
        self.assertEqual(tree(root / "live"), {})
        self.assertEqual((git / "config").read_bytes(), b"fixture git metadata\n")

    def test_repair_roundtrip(self):
        before, _ = render(spec(content="Original prose."))
        after, _ = render(spec(content="Reviewed, repaired prose."))
        root = prepared(before, after)
        report = apply(root / "work")
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), after)
        rollback(root / "work", "Fixture rollback")
        self.assertEqual(tree(root / "live"), before)

    def test_apply_writes_no_copy_and_repeats(self):
        root = prepared()
        self.assertTrue(apply(root / "work")["passed"])
        self.assertTrue(apply(root / "work")["passed"])
        self.assertFalse((root / "work/candidate").exists())
        self.assertEqual(tree(root / "live"), {})

    def test_deploy_and_rollback_resume(self):
        root = prepared()
        report = apply(root / "work")
        with self.assertRaises(RuntimeError):
            deploy(root / "work", root / "live", report["digest"], "Fixture approval", stop_after=2)
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        with self.assertRaises(RuntimeError):
            rollback(root / "work", "Fixture rollback", stop_after=2)
        rollback(root / "work", "Fixture rollback")
        self.assertEqual(tree(root / "live"), {})

    def test_changed_checks_refuse_a_start_but_not_a_resume(self):
        refusal = {"passed": False, "errors": [{"path": "SKILL.md", "code": "changed_check"}]}
        root = prepared()
        report = apply(root / "work")
        with patch("drafting.transactions.verify_files", return_value=refusal):
            with self.assertRaisesRegex(ValueError, "changed_check"):
                deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), {})
        self.assertFalse((root / "work/deployment.json").exists())
        with self.assertRaises(RuntimeError):
            deploy(root / "work", root / "live", report["digest"], "Fixture approval", stop_after=2)
        with self.assertRaisesRegex(ValueError, "must finish before rollback"):
            rollback(root / "work", "Fixture rollback")
        with patch("drafting.transactions.verify_files", return_value=refusal):
            with self.assertRaisesRegex(ValueError, "Approval"):
                deploy(root / "work", root / "live", "bad", "Fixture approval")
            deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), tree(root / "proposal"))
        rollback(root / "work", "Fixture rollback")
        self.assertEqual(tree(root / "live"), {})

    def test_wrong_approval_no_mutation(self):
        root = prepared(); apply(root / "work")
        with self.assertRaisesRegex(ValueError, "Approval"):
            deploy(root / "work", root / "live", "bad", "Fixture approval")
        self.assertEqual(tree(root / "live"), {})
        self.assertFalse((root / "work/rollback").exists())

    def test_input_drift(self):
        root = prepared()
        (root / "live/owner-edit.txt").write_bytes(b"Owner edit")
        with self.assertRaisesRegex(ValueError, "drift"):
            apply(root / "work")

    def test_proposed_file_drift(self):
        root = prepared(); report = apply(root / "work")
        (root / "work/proposed/SKILL.md").write_bytes(b"Changed")
        with self.assertRaisesRegex(ValueError, "Frozen artifact changed: proposed"):
            deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), {})

    def test_stage_and_work_hold_only_changed_files(self):
        before, _ = render(spec(content="Original prose."))
        after, _ = render(spec(content="Reviewed, repaired prose."))
        changed = {p for p in set(before) | set(after) if before.get(p) != after.get(p)}
        self.assertTrue(changed and changed < set(after))
        root = staged(before, after, changed_only(before, after))
        self.assertEqual(set(tree(root / "proposal")), changed)
        self.assertEqual(set(tree(root / "work/input")), changed & set(before))
        self.assertEqual(set(tree(root / "work/proposed")), changed & set(after))
        manifest = load(root / "work")
        self.assertEqual({t["path"] for t in manifest["tasks"]}, changed)
        self.assertNotIn("before", manifest); self.assertNotIn("after", manifest)
        report = apply(root / "work")
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), after)
        outcomes = [json.loads(line)["path"] for line in (root / "work/deploy_outcomes.jsonl").read_text().splitlines()]
        self.assertEqual(set(outcomes), changed)
        self.assertFalse((root / "work/rollback").exists() or (root / "work/candidate").exists())
        rollback(root / "work", "Fixture rollback")
        self.assertEqual(tree(root / "live"), before)

    def test_unchanged_live_file_drift(self):
        before, _ = render(spec(content="Original prose."))
        after, _ = render(spec(content="Reviewed, repaired prose."))
        root = staged(before, after, changed_only(before, after))
        unchanged = sorted(p for p in before if before[p] == after.get(p))[0]
        (root / "live" / unchanged).write_bytes(b"Owner edit")
        with self.assertRaisesRegex(ValueError, "Live input drift"):
            apply(root / "work")

    def test_exclusion_removes_and_rollback_restores(self):
        before, _ = render(spec())
        note = {"assets/old-note.txt": b"An old note.\n"}
        record = changed_only(before, before)
        record["sources"]["assets/old-note.txt"] = {"action": "exclude", "outputs": [], "reason": "The note is obsolete."}
        root = staged(before, before, record, extra_live=note)
        self.assertEqual(set(tree(root / "proposal")), set())
        self.assertEqual(tree(root / "work/input"), note)
        report = apply(root / "work")
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertEqual(tree(root / "live"), before)
        rollback(root / "work", "Fixture rollback")
        self.assertEqual(tree(root / "live"), dict(before, **note))

    def test_change_without_disposition_refused(self):
        before, _ = render(spec(content="Original prose."))
        after, _ = render(spec(content="Reviewed, repaired prose."))
        record = changed_only(before, after)
        record["sources"] = {}
        with self.assertRaisesRegex(ValueError, "needs a disposition"):
            staged(before, after, record)

    def test_earlier_manifest_refused(self):
        root = prepared()
        manifest = read_json(root / "work/manifest.json")
        manifest["schema_version"] = 1
        save(root / "work/manifest.json", manifest)
        (root / "work/manifest.sha256").write_bytes((digest(encoded(manifest)) + "\n").encode())
        with self.assertRaisesRegex(ValueError, "earlier skill_builder"):
            load(root / "work")

    def test_frozen_requirements_and_manifest(self):
        for artifact in ("REQUIREMENTS.md", "manifest.json", "proposed/SKILL.md"):
            with self.subTest(artifact=artifact):
                root = prepared()
                path = root / "work" / artifact
                path.write_bytes(path.read_bytes() + b" ")
                # JSON whitespace is semantically canonical; changing a parsed task is tested separately.
                if artifact == "manifest.json":
                    path.write_bytes(path.read_bytes().replace(b'"name": "example-skill"', b'"name": "changed-skill"'))
                with self.assertRaises(ValueError):
                    load(root / "work")

    def test_post_deploy_edit_preserved(self):
        root = prepared(); report = apply(root / "work")
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        (root / "live/SKILL.md").write_bytes(b"Owner edit")
        with self.assertRaisesRegex(ValueError, "Post-deployment edits"):
            rollback(root / "work", "Fixture rollback")
        self.assertEqual((root / "live/SKILL.md").read_bytes(), b"Owner edit")

    def test_unrelated_empty_folder_preserved(self):
        root = prepared(); report = apply(root / "work")
        (root / "live/owner-empty-folder").mkdir()
        deploy(root / "work", root / "live", report["digest"], "Fixture approval")
        self.assertTrue((root / "live/owner-empty-folder").is_dir())
        rollback(root / "work", "Fixture rollback")
        self.assertTrue((root / "live/owner-empty-folder").is_dir())

    def test_concurrent_writer_lock(self):
        root = prepared()
        (root / "work/transaction.lock").write_text("other process")
        with self.assertRaisesRegex(ValueError, "lock exists"):
            apply(root / "work")

    def test_interrupted_completed_file_cannot_be_reverted(self):
        root = prepared()
        report = apply(root / "work")
        with self.assertRaises(RuntimeError):
            deploy(root / "work", root / "live", report["digest"], "Fixture approval", stop_after=2)
        first = json.loads((root / "work/deploy_outcomes.jsonl").read_text().splitlines()[0])
        (root / "live" / first["path"]).unlink()
        with self.assertRaisesRegex(ValueError, "Completed outcome drift"):
            deploy(root / "work", root / "live", report["digest"], "Fixture approval")

    def test_pending_atomic_write_preserved(self):
        from drafting.storage import atomic
        root = prepared()
        (root / "note.writing").write_bytes(b"Unresolved bytes")
        with self.assertRaisesRegex(ValueError, "interrupted write"):
            atomic(root / "note", b"New bytes")
        self.assertEqual((root / "note.writing").read_bytes(), b"Unresolved bytes")
        self.assertFalse((root / "note").exists())

    def test_transient_replace_denial_retries_owned_write(self):
        from unittest.mock import patch
        from drafting.storage import atomic
        import os
        root = prepared()
        original = os.replace
        attempts = []
        def transient(source, destination):
            attempts.append(1)
            if len(attempts) < 3:
                raise PermissionError("Transient fixture sharing violation")
            original(source, destination)
        with patch("drafting.storage.os.replace", transient):
            atomic(root / "result", b"Complete")
        self.assertEqual(len(attempts), 3)
        self.assertEqual((root / "result").read_bytes(), b"Complete")
