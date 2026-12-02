"""Freeze a reviewed change: only the files it edits, its decisions, tasks, evidence and diffs."""
import difflib
from pathlib import Path
from . import decisions
from .storage import atomic, digest, disjoint, encoded, inventory, read_json, require, safe_root, save, tree, tree_digest, write_tree
from .validation import verify_files
from .layout import check_empty_directories

MANIFEST_VERSION = 2


def compose(before, staged, records):
    """The skill after the change: the input, with the staged files laid over it and the files the decisions remove taken out.

    A staged file replaces or adds that path. An input file leaves the result only when its decision does not list it
    among its own outputs (an exclusion, a move or a split) and the stage does not hold it.
    """
    after = dict(before)
    after.update(staged)
    for path, record in records.items():
        if path in before and path not in staged and path not in record.get("outputs", []):
            del after[path]
    return after


def changes(before, after):
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def prepare(input_root, proposal, work, requirements, decision_file, evidence_root=None):
    input_root, proposal, work = map(safe_root, (input_root, proposal, work))
    disjoint(input_root, proposal, work)
    require(not work.exists(), "Work directory must be new")
    before, staged = tree(input_root), tree(proposal)
    evidence = tree(evidence_root) if evidence_root else {}
    decision_data = read_json(decision_file)
    roots = decision_data.get("roots", ["."])
    name = decision_data["name"]
    after = compose(before, staged, decision_data.get("sources", {}))
    coverage = decisions.check(before, after, decision_data, evidence)
    report = verify_files(after, name, roots, decision_data.get("dispositions", []))
    report["errors"].extend(check_empty_directories(proposal, roots, report["warnings"]))
    report["passed"] = not report["errors"]
    require(report["passed"], "Proposal verification failed: " + str(report["errors"][:12]))
    requirements_data = Path(requirements).read_bytes()
    require(bool(requirements_data.strip()), "Requirements cannot be empty")
    tasks, diffs = [], {}
    changed = changes(before, after)
    for path in changed:
        old, new = before.get(path), after.get(path)
        task = {"id": digest(path.encode())[:16], "path": path, "before": digest(old) if old is not None else None, "after": digest(new) if new is not None else None,
                "action": "remove" if new is None else "create" if old is None else "replace"}
        tasks.append(task)
        try:
            diff = "".join(difflib.unified_diff((old or b"").decode("utf-8").splitlines(True), (new or b"").decode("utf-8").splitlines(True), "input/" + path, "candidate/" + path))
        except UnicodeDecodeError:
            diff = f"Binary bytes: {task['before']} -> {task['after']}\n"
        diffs[task["id"] + ".diff"] = diff.encode("utf-8")
    manifest = {"schema_version": MANIFEST_VERSION, "name": name, "roots": roots, "dispositions": decision_data.get("dispositions", []), "input_root": str(input_root), "proposal_root": str(proposal),
                "before_digest": tree_digest(before), "after_digest": tree_digest(after), "before_files": len(before), "after_files": len(after),
                "requirements": digest(requirements_data), "decisions": digest(encoded(decision_data)), "evidence": inventory(evidence), "diffs": inventory(diffs), "tasks": tasks}
    work.mkdir(parents=True)
    write_tree(work / "input", {p: before[p] for p in changed if p in before})
    write_tree(work / "proposed", {p: after[p] for p in changed if p in after})
    write_tree(work / "evidence", evidence); write_tree(work / "diffs", diffs)
    atomic(work / "REQUIREMENTS.md", requirements_data)
    save(work / "decisions.json", decision_data)
    save(work / "manifest.json", manifest)
    atomic(work / "manifest.sha256", (digest(encoded(manifest)) + "\n").encode())
    save(work / "verification.json", report)
    save(work / "coverage.json", coverage)
    save(work / "checkpoint.json", {"state": "prepared", "next": "Reread REQUIREMENTS.md and manifest; apply to verify the candidate.", "completed": []})
    return {"state": "prepared", "work": str(work), "tasks": len(tasks), "candidate_digest": report["digest"]}


def load(work):
    work = safe_root(work)
    manifest = read_json(work / "manifest.json")
    require(digest(encoded(manifest)) == (work / "manifest.sha256").read_text().strip(), "Manifest changed")
    require(manifest.get("schema_version") == MANIFEST_VERSION, "This work folder was prepared by an earlier skill_builder that copied whole trees; "
            "its rollback/ folder holds the full snapshot. Prepare the change again to use this version.")
    require(digest((work / "REQUIREMENTS.md").read_bytes()) == manifest["requirements"], "Requirements changed")
    require(digest(encoded(read_json(work / "decisions.json"))) == manifest["decisions"], "Decisions changed")
    frozen = {"input": {t["path"]: t["before"] for t in manifest["tasks"] if t["before"] is not None},
              "proposed": {t["path"]: t["after"] for t in manifest["tasks"] if t["after"] is not None},
              "evidence": manifest["evidence"], "diffs": manifest["diffs"]}
    for folder, expected in frozen.items():
        require(inventory(tree(work / folder)) == expected, "Frozen artifact changed: " + folder)
    return manifest


def states(work, manifest, current):
    """The whole skill before and after the change: the changed files from the work folder, every other file from current."""
    work = safe_root(work)
    tasks = {t["path"]: t for t in manifest["tasks"]}
    old, new = tree(work / "input"), tree(work / "proposed")
    before = {p: data for p, data in current.items() if p not in tasks}
    after = dict(before)
    for path, task in tasks.items():
        if task["before"] is not None:
            before[path] = old[path]
        if task["after"] is not None:
            after[path] = new[path]
    return before, after
