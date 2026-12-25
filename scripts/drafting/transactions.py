"""Idempotent file transitions over only the changed files, with drift checks; never recursive deletion."""
import os
from contextlib import contextmanager
from pathlib import Path
from .preparation import load, states
from .storage import atomic, digest, disjoint, git_state, inventory, loads, read_json, require, safe_root, save, target, tree, tree_digest
import json
from .validation import verify_files


@contextmanager
def lock(work):
    path = safe_root(work) / "transaction.lock"
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError("Transaction lock exists; confirm no writer is running before removing the lock in the work directory")
    try:
        os.write(descriptor, str(os.getpid()).encode()); os.close(descriptor)
        yield
    finally:
        path.unlink()


def transition(root, before, after, journal_path, stop_after=None):
    """Move root from before to after, writing and journaling only the paths whose bytes differ."""
    root = safe_root(root)
    root.mkdir(parents=True, exist_ok=True)
    current = tree(root)
    paths = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    for name in paths:
        if name not in after:
            continue
        destination = target(root, name)
        require(not destination.is_dir(), "File/directory transition requires a separate reviewed revision: " + name)
        require(not any(parent.is_file() for parent in destination.parents if parent.is_relative_to(root)), "Directory/file transition requires a separate reviewed revision: " + name)
    known_directories = {str(parent).replace("\\", "/") for name in paths for parent in Path(name).parents if str(parent) != "."}
    require(not set(current) - (set(before) | set(after)), "Unrecorded target files")
    for path in set(before) | set(after):
        require(current.get(path) in (before.get(path), after.get(path)), "Intervening edits: " + path)
    event_path = safe_root(journal_path.with_suffix(".jsonl"))
    outcomes = []
    completed = set()
    if event_path.exists():
        journal_bytes = event_path.read_bytes()
        require(not journal_bytes or journal_bytes.endswith(b"\n"), "Incomplete journal record; preserve and inspect before resuming")
        for line in journal_bytes.decode("utf-8").splitlines():
            outcome = loads(line)
            path = outcome["path"]
            require(path in paths, "Unknown journal path")
            require(path not in completed, "Duplicate journal outcome")
            expected = after.get(path)
            require(outcome["sha256"] == (digest(expected) if expected is not None else None), "Journal outcome changed")
            require(current.get(path) == expected, "Completed outcome drift: " + path)
            completed.add(path)
            outcomes.append(outcome)
    save(journal_path, {"state": "running", "journal": event_path.name, "completed_count": len(outcomes)})
    for path in paths:
        if path in completed:
            continue
        destination = target(root, path)
        expected = after.get(path)
        observed = destination.read_bytes() if destination.is_file() else None
        require(observed == current.get(path), "Concurrent target edit: " + path)
        if current.get(path) != expected:
            if expected is None:
                destination.unlink()
            else:
                require(not destination.is_dir(), "File/directory collision: " + path)
                atomic(destination, expected)
        outcome = {"path": path, "sha256": digest(expected) if expected is not None else None}
        with event_path.open("ab") as handle:
            handle.write((json.dumps(outcome, ensure_ascii=False) + "\n").encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        outcomes.append(outcome)
        if stop_after and len(outcomes) == stop_after:
            raise RuntimeError("Injected interruption after recorded file outcome")
    # Only folders the change emptied are removed, and only when they are empty.
    for folder, dirs, _ in os.walk(root, topdown=False):
        for directory in dirs:
            path = safe_root(Path(folder) / directory)
            if ".git" in path.relative_to(root).parts:
                continue
            require(path.is_relative_to(root) and path != root, "Directory containment")
            if path.relative_to(root).as_posix() in known_directories and not any(path.iterdir()):
                path.rmdir()
    written = all((root / p).read_bytes() == after[p] if p in after else not (root / p).exists() for p in paths)
    require(written and listed(root) == set(after), "Emitted tree differs")
    save(journal_path, {"completed": outcomes, "state": "complete"})


def listed(root):
    """The relative paths of every file under root, outside .git, without reading them."""
    names = set()
    for folder, directories, files in os.walk(root):
        directories[:] = [d for d in directories if d != ".git"]
        base = Path(folder).relative_to(root)
        names.update((base / name).as_posix() for name in files if name != ".git")
    return names


def pending(manifest, current, state):
    """True when every changed path in current still holds its bytes from state."""
    return all(current.get(t["path"]) == state.get(t["path"]) for t in manifest["tasks"])


def apply(work):
    """Verify the candidate, the live skill with the prepared changes laid over it, without writing a copy of it."""
    work = safe_root(work)
    with lock(work):
        manifest = load(work)
        current = tree(manifest["input_root"])
        before, after = states(work, manifest, current)
        require(tree_digest(before) == manifest["before_digest"] and pending(manifest, current, before), "Live input drift")
        require(tree_digest(after) == manifest["after_digest"], "Candidate drift")
        report = verify_files(after, manifest["name"], manifest["roots"], manifest["dispositions"])
        require(report["passed"], "Prepared proposal violates current verification: " + str(report["errors"][:12]))
        save(work / "candidate_verification.json", report)
        save(work / "checkpoint.json", {"state": "awaiting_owner_review", "next": "Review the decisions, tasks, diffs and proposed files; deployment requires exact digest authorization.",
                                        "changed_files": len(manifest["tasks"]), "digest": report["digest"]})
        return report


def deploy(work, destination, approved_digest, authorization, stop_after=None):
    work, destination = safe_root(work), safe_root(destination)
    disjoint(work, destination)
    with lock(work):
        manifest = load(work)
        require(destination == safe_root(manifest["input_root"]), "Deployment destination must be the captured input root")
        current = tree(destination)
        before, after = states(work, manifest, current)
        require(tree_digest(before) == manifest["before_digest"], "Live input drift")
        require(tree_digest(after) == manifest["after_digest"], "Candidate drift")
        require(approved_digest == manifest["after_digest"], "Approval does not match verified bytes")
        require(bool(authorization.strip()), "Caller authorization statement required")
        record_path = work / "deployment.json"
        if record_path.exists():
            record = read_json(record_path)
            require(record["destination"] == str(destination) and record["approved_digest"] == approved_digest, "Different deployment transaction")
            require(record["state"] != "rolled_back", "Use a new preparation after rollback")
            require(record["state"] != "rolling_back", "Rollback is in progress")
            if record["state"] == "deployed_verified":
                require(pending(manifest, current, after), "Completed deployment drift")
            require(git_state(destination) == record["git"], "Git metadata changed during transaction")
        else:
            # Only a start is verified. A resume writes the same approved bytes, so checks that changed since cannot strand it.
            report = verify_files(after, manifest["name"], manifest["roots"], manifest["dispositions"])
            require(report["passed"], "Approved proposal violates current verification: " + str(report["errors"][:12]))
            require(pending(manifest, current, before), "Live input drift")
            # The work folder's input/ holds the replaced and removed files: it is the rollback snapshot.
            record = {"state": "running", "destination": str(destination), "approved_digest": approved_digest, "authorization": authorization, "git": git_state(destination)}
            save(record_path, record)
        transition(destination, before, after, work / "deploy_outcomes.json", stop_after)
        require(git_state(destination) == record["git"], "Git metadata changed")
        record["state"] = "deployed_verified"
        save(record_path, record)
        save(work / "checkpoint.json", {"state": record["state"], "next": "Preserve the deployment receipt and the work folder's input/, which restores the replaced files."})
        return record


def rollback(work, authorization, stop_after=None):
    work = safe_root(work)
    with lock(work):
        manifest = load(work)
        record = read_json(work / "deployment.json")
        require(bool(authorization.strip()), "Rollback authorization required")
        require(record["state"] in {"deployed_verified", "rolling_back"}, "Deployment must finish before rollback")
        destination = safe_root(record["destination"])
        require(destination == safe_root(manifest["input_root"]), "Rollback destination drift")
        disjoint(work, destination)
        require(git_state(destination) == record["git"], "Git metadata changed")
        current = tree(destination)
        before, after = states(work, manifest, current)
        unchanged = tree_digest(before) == manifest["before_digest"]
        if record["state"] == "deployed_verified":
            require(unchanged and pending(manifest, current, after), "Post-deployment edits; rollback refused")
        require(unchanged, "Post-deployment edits; rollback refused")
        record.update(state="rolling_back", rollback_authorization=authorization)
        save(work / "deployment.json", record)
        transition(destination, after, before, work / "rollback_outcomes.json", stop_after)
        record["state"] = "rolled_back"
        save(work / "deployment.json", record)
        save(work / "checkpoint.json", {"state": "rolled_back", "next": "Prepare a new revision before further changes."})
        return record
