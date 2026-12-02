"""Run portable tests into an explicit new work directory, never the installed skill.

Every test module in this folder runs, then the --self-test of each script in scripts/ that has one. --changed asks Git
for the skill's new, modified, renamed and deleted files, staged, unstaged and untracked, and runs only the tests that
changed or depend on a changed file, directly or through other files: a Python import, or a string in the code naming
the file. --files names the changed files instead, relative to the skill's folder, without Git.
"""
import argparse
import ast
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ALWAYS_SKIPPED = {".git", "secrets", "node_modules", "__pycache__", ".venv", "venv"}
CODE = {".py", ".ps1", ".psm1", ".mjs", ".js", ".cjs", ".ts", ".sh", ".cmd"}
NAMED = re.compile(r"""["']([^"'\s]+\.[A-Za-z0-9]+)["']""")


class Refused(Exception):
    pass


def skipped_folders(root):
    """The fixed folder names, and each plain folder line of the root's .gitignore."""
    names = set(ALWAYS_SKIPPED)
    ignore = root / ".gitignore"
    if ignore.is_file():
        for line in ignore.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip().strip("/")
            if line and not line.startswith("#") and not set(line) & set("*?[]!/\\"):
                names.add(line)
    return names


def files_of(root):
    skipped, found = skipped_folders(root), []
    for folder, folders, names in os.walk(root):
        folders[:] = sorted(f for f in folders if f not in skipped)
        found += [(Path(folder) / n).relative_to(root).as_posix() for n in sorted(names)]
    return found


def named_in(root, path):
    """The module names a file imports and the file names its code strings hold, docstrings and comments left out."""
    text = (root / path).read_text(encoding="utf-8", errors="replace")
    loose = {Path(s.replace("\\", "/")).name for s in NAMED.findall(text)}
    if not path.endswith(".py"):
        return set(), loose
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set(), loose
    docstrings = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            docstrings.add(id(body[0].value))
    modules, names, package = set(), set(), Path(path).parent
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.joinpath(*[".."] * (node.level - 1)).as_posix()
                module = os.path.normpath(f"{base}/{(node.module or '').replace('.', '/')}").replace("\\", "/")
                modules |= {module, *(f"{module}/{alias.name}" for alias in node.names)}
            else:
                modules |= {node.module or "", *(f"{node.module}.{alias.name}" for alias in node.names)}
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            for piece in re.split(r"[\s,;|]+", node.value):
                name = Path(piece.replace("\\", "/")).name
                if "." in name.strip("."):
                    names.add(name)
    return modules, names


def depends(root, files, changed):
    """For each code file, the files it depends on, among the skill's files and the changed ones."""
    by_name, by_module = {}, {}
    for path in set(files) | set(changed):
        by_name.setdefault(Path(path).name, set()).add(path)
        if path.endswith(".py"):
            parts = path[:-3].split("/")
            for start in range(len(parts)):
                by_module.setdefault(".".join(parts[start:]), set()).add(path)
                by_module.setdefault("/".join(parts[start:]), set()).add(path)
    graph = {}
    for path in files:
        if Path(path).suffix not in CODE:
            continue
        modules, names = named_in(root, path)
        found = set()
        for module in modules:
            found |= by_module.get(module.lstrip("./"), set()) | by_module.get(module.replace(".", "/"), set())
        for name in names:
            found |= by_name.get(name, set())
        graph[path] = found - {path}
    return graph


def selection(root, files, tests, changed):
    """The tests that changed or depend on a changed file, and the changed files no selected test depends on."""
    graph = depends(root, files, changed)
    affected, grew = set(changed), True
    while grew:
        grew = False
        for path, needs in graph.items():
            if path not in affected and needs & affected:
                affected.add(path)
                grew = True
    chosen = [t for t in tests if t in affected]
    reach, todo = set(chosen), list(chosen)
    while todo:
        for need in graph.get(todo.pop(), set()):
            if need not in reach:
                reach.add(need)
                todo.append(need)
    return chosen, sorted(set(changed) - reach)


def changed_from_status(status, prefix):
    """Paths under the root from `git status --porcelain=v1 -z`; a rename or copy counts its new and old paths."""
    fields, paths, index = status.decode("utf-8", "replace").split("\0"), [], 0
    while index < len(fields):
        entry = fields[index]
        index += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        if entry[0] in "RC" or entry[1] in "RC":
            paths.append(fields[index])
            index += 1
    return {p[len(prefix):] for p in paths if p.startswith(prefix) and not p.endswith("/")}


def changed_by_git(root, git_run=None, find_git=lambda: shutil.which("git")):
    git = find_git()
    if git is None:
        raise Refused("Git was not found on PATH; pass --files with the changed files instead")

    def run_git(args):
        done = subprocess.run([git, "-C", str(root), *args], capture_output=True, creationflags=HIDDEN, timeout=120)
        if done.returncode != 0:
            raise Refused(f"git {' '.join(args)} failed: {done.stderr.decode('utf-8', 'replace').strip()[:200]}")
        return done.stdout

    run = git_run or run_git
    prefix = run(["rev-parse", "--show-prefix"]).decode("utf-8", "replace").strip()
    return changed_from_status(run(["status", "--porcelain=v1", "-z", "--untracked-files=all"]), prefix)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--work", type=Path, required=True)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--changed", action="store_true", help="run only the tests new and modified files affect, "
                        "as Git reports them")
    choice.add_argument("--files", nargs="+", help="run only the tests these files affect, relative to the skill")
    args = parser.parse_args()
    root = args.work.resolve()
    package = Path(__file__).resolve().parents[2]
    if root.is_relative_to(package) or package.is_relative_to(root) or root.exists():
        parser.error("Use a new test directory disjoint from the package")
    try:
        changed = (changed_by_git(package) if args.changed else
                   {p.replace("\\", "/").removeprefix("./") for p in args.files} if args.files else None)
    except Refused as error:
        parser.error(str(error))
    files = files_of(package)
    modules = [p for p in files if p.startswith("scripts/tests/test_") and p.endswith(".py")]
    scripts = [p for p in files if p.startswith("scripts/") and p.count("/") == 1 and p.endswith(".py")
               and '"--self-test"' in (package / p).read_text(encoding="utf-8", errors="replace")]
    not_run = []
    if changed is not None:
        chosen, not_run = selection(package, files, modules + scripts, changed)
        modules, scripts = [m for m in modules if m in chosen], [s for s in scripts if s in chosen]
        for path in sorted(changed):
            print(f"CHANGED  {path}")
        for path in not_run:
            print(f"NOT RUN  {path}: no test depends on it")
    root.mkdir(parents=True)
    os.environ["SKILL_DRAFTING_TEST_ROOT"] = str(root)
    here, suite = Path(__file__).parent, unittest.TestSuite()
    for module in modules:
        suite.addTests(unittest.defaultTestLoader.discover(str(here), pattern=Path(module).name))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    self_tests = []
    for script in scripts:
        done = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(package / script), "--self-test", "--work",
                               str(root / "self-tests" / Path(script).stem)], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", creationflags=HIDDEN)
        self_tests.append({"script": script, "exit": done.returncode})
        print(f"{'PASSED' if done.returncode == 0 else 'FAILED':8} {script} --self-test: exit {done.returncode}")
    passed = result.wasSuccessful() and all(item["exit"] == 0 for item in self_tests)
    report = {"passed": passed, "tests_run": result.testsRun,
              "failures": [str(test) for test, _ in result.failures],
              "errors": [str(test) for test, _ in result.errors],
              "skipped": [(str(test), reason) for test, reason in result.skipped],
              "self_tests": self_tests,
              "changed": None if changed is None else sorted(changed),
              "modules": [Path(m).stem for m in modules],
              "not_run": not_run,
              "python": platform.python_version(),
              "dependencies": {name: version(name) for name in ("PyYAML", "markdown-it-py", "jsonschema")},
              "scope": "Portable CLI and regression fixtures; native target applications and external-model activation not run."}
    (root / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if passed else 1

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
