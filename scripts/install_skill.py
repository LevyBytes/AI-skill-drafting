#!/usr/bin/env python3
"""Install one skill from its GitHub repository: the skills folder, the clone, and the links Claude Code and Codex read.

Usage:
  python install_skill.py --repository <repository address> [--skills-root <folder>] [--into <skills folder>]...
                          [--name <skill name>] [--apply]
  python install_skill.py --self-test --work <fixture folder>

Download this one file and run it; it needs Python 3.12 or newer, Git, and nothing else. The skills folder is the
--skills-root folder or, when that is not given, the folder the DEVSKILLS environment variable names. Without --apply
the script prints its plan and changes nothing. With --apply it does, in order:

1. Saves DEVSKILLS for the user when --skills-root is given and DEVSKILLS is not saved yet, so later terminals and
   scripts find the folder: in the user's environment on Windows, as setx does, and elsewhere as an export line in the
   shell's startup file, ~/.zshrc for zsh, ~/.bashrc for bash and ~/.profile otherwise.
2. Makes the skills folder and any missing folder above it.
3. Clones the repository into a folder of the skill's own name, the name in its SKILL.md. Before cloning, the name is
   taken from the repository's: without an AI-SKILL- or AI- prefix, in lowercase, or --name when the two differ.
4. Links that folder into each skills folder the agents read, ~/.claude/skills and ~/.agents/skills unless --into names
   others: on Windows a directory junction, made without cmd and with no administrator rights; elsewhere a symbolic
   link.

It never deletes, moves or replaces anything it did not make: a DEVSKILLS already saved for another folder, a skill
folder that holds something else, or a link name that is already taken is a conflict, and when any conflict exists it
changes nothing. A step already done is reported as kept, so a second run changes nothing. Exit status 0 means nothing
conflicted, 1 a conflict, 2 refused input or a failed step.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
VARIABLE = "DEVSKILLS"
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NAME_LINE = re.compile(r"^name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", re.M)
EXPORT_LINE = re.compile(rf"^\s*export\s+{VARIABLE}=(.*?)\s*$")


class Refusal(ValueError):
    """The input cannot be used; nothing was changed."""


@dataclass
class Step:
    action: str  # "do", "kept" or "conflict"
    what: str


@dataclass
class Plan:
    steps: list[Step]
    root: Path
    name: str
    save: str | None
    clone: bool
    links: list[Path] = field(default_factory=list)


# The user's DEVSKILLS: the registry on Windows, the shell's startup file elsewhere.

def read_registry_variable() -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return str(winreg.QueryValueEx(key, VARIABLE)[0])
    except FileNotFoundError:
        return None


def write_registry_variable(value: str) -> None:
    """Save the value for the user and tell running programs, as setx does, so new terminals see it."""
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, VARIABLE, 0, winreg.REG_SZ, value)
    result = ctypes.c_ulong()
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(result))


def shell_file(home: Path, environ: dict[str, str]) -> Path:
    shell = Path(environ.get("SHELL", "")).name
    return home / {"zsh": ".zshrc", "bash": ".bashrc"}.get(shell, ".profile")


def read_shell_variable(path: Path) -> str | None:
    """The value of the last `export DEVSKILLS=` line in a startup file, or None."""
    if not path.is_file():
        return None
    value = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        found = EXPORT_LINE.match(line)
        if found:
            try:
                parts = shlex.split(found.group(1))
            except ValueError:
                parts = [found.group(1)]
            value = parts[0] if parts else ""
    return value


def write_shell_variable(path: Path, value: str) -> None:
    existing = path.read_bytes() if path.is_file() else b""
    separator = b"" if not existing or existing.endswith(b"\n") else b"\n"
    path.write_bytes(existing + separator + f"export {VARIABLE}={shlex.quote(value)}\n".encode("utf-8"))


def saved_variable(store: str, home: Path, environ: dict[str, str]) -> str | None:
    return read_registry_variable() if store == "registry" else read_shell_variable(shell_file(home, environ))


def expanded(value: str, home: Path) -> str:
    value = value.replace("${HOME}", str(home)).replace("$HOME", str(home))
    return os.path.expandvars(str(home) + value[1:] if value.startswith("~") else value)


def same(first: str | Path, second: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(first)) == os.path.normcase(os.path.abspath(second))


# The repository, the clone and the links.

def repository_name(address: str) -> str:
    """The repository's name from an address such as https://github.com/<owner>/<repository>."""
    parts = urlsplit(address)
    segments = [segment for segment in parts.path.split("/") if segment]
    if parts.scheme != "https" or not parts.netloc or len(segments) != 2:
        raise Refusal(f"{address!r} is not a repository address such as https://github.com/<owner>/<repository>")
    name = segments[1].removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        raise Refusal(f"{address!r} does not end in a repository name")
    return name


def name_from_repository(repository: str) -> str:
    """AI-SKILL-Python-3-14 gives python-3-14 and AI-skill-drafting gives skill-drafting."""
    name = repository[len("AI-SKILL-"):] if repository.startswith("AI-SKILL-") else re.sub(r"^ai-", "", repository, flags=re.I)
    return name.lower()


def skill_name(folder: Path) -> str | None:
    """The name in a skill folder's SKILL.md frontmatter, or None."""
    path = folder / "SKILL.md"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    found = NAME_LINE.search(text[: end if end > 0 else len(text)])
    return found.group(1).strip() if found else None


def find_git() -> str | None:
    return shutil.which("git")


def clone_repository(address: str, destination: Path) -> None:
    done = subprocess.run(["git", "clone", address, str(destination)], capture_output=True, text=True,
                          creationflags=HIDDEN)
    if done.returncode != 0:
        raise OSError(f"git clone {address} failed: {(done.stdout + done.stderr).strip()}")


def linked_to(path: Path) -> Path | None:
    """Where a junction or symbolic link points, or None when the path is not a link."""
    if not (path.is_symlink() or path.is_junction()):
        return None
    return Path(os.path.realpath(path))


def make_link(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import _winapi  # CPython's own junction call; cmd /c mklink /J would read & ^ % in a path as cmd syntax
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)
    if linked_to(link) is None or not same(linked_to(link), target):
        raise OSError(f"{link} does not resolve to {target} after linking")


def remove_clone(path: Path) -> None:
    """Remove a clone this script made; Git leaves some files read-only."""
    def writable(function, name, _error):
        os.chmod(name, stat.S_IWRITE)
        function(name)
    shutil.rmtree(path, onexc=writable)


def make_plan(address: str, skills_root: Path | None, into: list[Path], name: str | None, home: Path, store: str,
              environ: dict[str, str]) -> Plan:
    guess = name or name_from_repository(repository_name(address))
    if not SKILL_NAME.fullmatch(guess) or len(guess) > 64:
        raise Refusal(f"{guess!r} is not a skill name; pass --name with the name in the skill's SKILL.md")
    steps: list[Step] = []
    save = None
    if skills_root is None:
        current = environ.get(VARIABLE)
        if not current:
            raise Refusal(f"pass --skills-root, the folder to keep skills in, or set {VARIABLE} to it")
        root = Path(os.path.abspath(expanded(current, home)))
        steps.append(Step("kept", f"{VARIABLE} names the skills folder, {root}"))
    else:
        root = Path(os.path.abspath(expanded(str(skills_root), home)))
        saved = saved_variable(store, home, environ)
        where = "the user's environment" if store == "registry" else str(shell_file(home, environ))
        if saved is None:
            save = str(root)
            steps.append(Step("do", f"save {VARIABLE}={root} in {where}"))
        elif same(expanded(saved, home), root):
            steps.append(Step("kept", f"{VARIABLE} is already saved as {saved} in {where}"))
        else:
            steps.append(Step("conflict", f"{VARIABLE} is already saved as {saved} in {where}; pass --skills-root "
                                          f"{saved}, or change {VARIABLE} yourself"))
    if root.exists() and not root.is_dir():
        steps.append(Step("conflict", f"{root} is a file, not a skills folder"))
    else:
        steps.append(Step("kept" if root.is_dir() else "do", f"{'the skills folder exists' if root.is_dir() else 'make the skills folder'}, {root}"))
    folder = root / guess
    clone = False
    if folder.exists() or folder.is_symlink() or folder.is_junction():
        if skill_name(folder) == guess:
            steps.append(Step("kept", f"{folder} already holds the {guess} skill"))
        else:
            steps.append(Step("conflict", f"{folder} exists and does not hold the {guess} skill"))
    else:
        clone = True
        if find_git() is None:
            steps.append(Step("conflict", f"clone {address} into {folder}: Git is not on PATH; install Git first"))
        else:
            steps.append(Step("do", f"clone {address} into {folder}"))
    links = []
    for base in into:
        link = Path(os.path.abspath(base)) / guess
        pointed = linked_to(link)
        if pointed is not None:
            if same(pointed, os.path.realpath(folder)):
                steps.append(Step("kept", f"{link} already links to {folder}"))
            else:
                steps.append(Step("conflict", f"{link} is a link to {pointed}"))
        elif link.exists():
            steps.append(Step("conflict", f"{link} is already {'a folder' if link.is_dir() else 'a file'}"))
        else:
            steps.append(Step("do", f"link {link} to {folder}"))
            links.append(link)
    return Plan(steps, root, guess, save, clone, links)


def apply_plan(plan: Plan, address: str, home: Path, store: str, environ: dict[str, str], out) -> None:
    if plan.save is not None:
        if store == "registry":
            write_registry_variable(plan.save)
        else:
            write_shell_variable(shell_file(home, environ), plan.save)
        out(f"DONE     saved {VARIABLE}={plan.save}")
    if not plan.root.is_dir():
        plan.root.mkdir(parents=True)
        out(f"DONE     made {plan.root}")
    folder, links = plan.root / plan.name, plan.links
    if plan.clone:
        temporary = plan.root / f".installing-{plan.name}"
        if temporary.exists():
            raise OSError(f"{temporary} is left from an earlier run; remove it, then run again")
        clone_repository(address, temporary)
        found = skill_name(temporary)
        if found is None or not SKILL_NAME.fullmatch(found):
            remove_clone(temporary)
            raise OSError(f"{address} has no SKILL.md with a skill name at its top; the clone was removed")
        if found != plan.name:
            folder, links = plan.root / found, [link.parent / found for link in links]
            taken = [path for path in (folder, *links) if path.exists() or path.is_symlink() or path.is_junction()]
            if taken:
                remove_clone(temporary)
                raise OSError(f"the skill is named {found}, and {taken[0]} already exists; the clone was removed")
        os.replace(temporary, folder)
        out(f"DONE     cloned {address} into {folder}")
    for link in links:
        make_link(link, folder)
        out(f"DONE     linked {link} to {folder}")


def run(address: str, skills_root: Path | None, into: list[Path], name: str | None, apply: bool, home: Path,
        store: str, environ: dict[str, str], out=print) -> int:
    plan = make_plan(address, skills_root, into, name, home, store, environ)
    conflicts = [step for step in plan.steps if step.action == "conflict"]
    for step in plan.steps:
        print_label = {"do": "PLAN", "kept": "KEPT", "conflict": "CONFLICT"}[step.action]
        out(f"{print_label:9}{step.what}")
    if conflicts:
        out(f"SUMMARY  conflicts={len(conflicts)}; nothing was changed")
        return 1
    planned = sum(step.action == "do" for step in plan.steps)
    if not apply:
        out(f"SUMMARY  planned={planned}; add --apply to install")
        return 0
    apply_plan(plan, address, home, store, environ, out)
    out(f"SUMMARY  done={planned} kept={len(plan.steps) - planned}")
    return 0


# Self-test over disposable folders. It replaces the clone with a copy of a local fixture and the Windows registry
# with a dictionary, so it runs no Git, needs no network and changes no setting of the machine.

def run_self_test(work: Path) -> int:
    work = Path(os.path.abspath(work))
    work.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="install-skill-", dir=work))
    results: list[tuple[str, bool, str]] = []
    registry: dict[str, str] = {}
    remote = base / "remote"
    for repository, name in (("AI-SKILL-Alpha-Skill", "alpha-skill"), ("AI-SKILL-Foo", "bar"), ("AI-SKILL-empty", None)):
        (remote / repository).mkdir(parents=True)
        if name:
            (remote / repository / "SKILL.md").write_text(f"---\nname: {name}\ndescription: A fixture.\n---\n",
                                                          encoding="utf-8", newline="\n")
    cloned: list[str] = []

    def fake_clone(address: str, destination: Path) -> None:
        cloned.append(address)
        shutil.copytree(remote / repository_name(address), destination)

    saved = {name: globals()[name] for name in ("clone_repository", "read_registry_variable", "write_registry_variable", "find_git")}
    globals().update(clone_repository=fake_clone, read_registry_variable=lambda: registry.get(VARIABLE),
                     write_registry_variable=lambda value: registry.__setitem__(VARIABLE, value), find_git=lambda: "git")
    address = "https://github.com/example/AI-SKILL-Alpha-Skill"
    can_link = True
    try:
        probe_target = base / "probe-target"
        probe_target.mkdir()
        make_link(base / "probe", probe_target)
        os.rmdir(base / "probe") if os.name == "nt" else (base / "probe").unlink()
    except OSError:
        can_link = False

    def check(name: str, test) -> None:
        try:
            results.append((name, True, test()))
        except Exception as exc:  # each check reports on its own
            results.append((name, False, f"{type(exc).__name__}: {exc}"))

    def home_for(label: str) -> tuple[Path, list[Path]]:
        home = base / label
        home.mkdir()
        return home, [home / ".claude" / "skills", home / ".agents" / "skills"]

    def names() -> str:
        found = [name_from_repository(repository_name(f"https://github.com/LevyBytes/{r}"))
                 for r in ("AI-SKILL-context-management-with-markdown", "AI-skill-drafting", "AI-SKILL-Python-3-14")]
        assert found == ["context-management-with-markdown", "skill-drafting", "python-3-14"], found
        for bad in ("github.com/a/b", "https://github.com/a", "http://github.com/a/b", "https://github.com/a/b/c"):
            try:
                repository_name(bad)
            except Refusal:
                continue
            raise AssertionError(f"accepted {bad}")
        return "takes the skill name from the repository's, without AI-SKILL- or AI-, in lowercase; refuses other addresses"

    def plan_only() -> str:
        home, into = home_for("plan")
        registry.clear()
        lines: list[str] = []
        assert run(address, base / "plan-skills", into, None, False, home, "registry", {}, lines.append) == 0, lines
        assert [line.split()[0] for line in lines[:-1]] == ["PLAN"] * 5, lines
        assert not (base / "plan-skills").exists() and not registry and not cloned and not (home / ".claude").exists()
        return "plans saving DEVSKILLS, the folder, the clone and both links, and changes nothing"

    def install() -> str:
        if not can_link:
            return "SKIPPED: this platform could not create a junction or symlink without privilege"
        home, into = home_for("install")
        registry.clear()
        skills = base / "dev" / "SKILLS"
        assert run(address, skills, into, None, True, home, "registry", {}, [].append) == 0
        assert registry.get(VARIABLE) == str(skills), registry
        assert skill_name(skills / "alpha-skill") == "alpha-skill" and not (skills / ".installing-alpha-skill").exists()
        for folder in into:
            assert linked_to(folder / "alpha-skill") == Path(os.path.realpath(skills / "alpha-skill")), folder
            assert (folder / "alpha-skill" / "SKILL.md").is_file()
        lines: list[str] = []
        before = len(cloned)
        assert run(address, skills, into, None, True, home, "registry", {}, lines.append) == 0
        assert all(line.startswith(("KEPT", "SUMMARY")) for line in lines) and len(cloned) == before, lines
        return ("saves DEVSKILLS, makes the dev and skills folders, clones into the skill's own name and links it into "
                "both agents' folders; a second run keeps everything")

    def shell_variable() -> str:
        home, into = home_for("shell")
        skills = base / "shell-skills"
        environ = {"SHELL": "/bin/zsh"}
        make_plan(address, skills, into, None, home, "shell", environ)
        assert not (home / ".zshrc").exists()
        (home / ".zshrc").write_text("alias ll='ls -l'", encoding="utf-8", newline="\n")
        apply_plan(Plan([], skills, "alpha-skill", str(skills), False), address, home, "shell", environ, [].append)
        text = (home / ".zshrc").read_text(encoding="utf-8")
        assert text.startswith("alias ll='ls -l'\nexport DEVSKILLS=") and read_shell_variable(home / ".zshrc") == str(skills), text
        assert make_plan(address, skills, into, None, home, "shell", environ).steps[0].action == "kept"
        assert shell_file(home, {"SHELL": "/bin/bash"}).name == ".bashrc" and shell_file(home, {}).name == ".profile"
        (home / ".bashrc").write_text('export DEVSKILLS="$HOME/dev/SKILLS"\n', encoding="utf-8", newline="\n")
        kept = make_plan(address, home / "dev" / "SKILLS", into, None, home, "shell", {"SHELL": "/bin/bash"}).steps[0]
        assert kept.action == "kept", kept
        return ("appends an export line to ~/.zshrc, ~/.bashrc or ~/.profile by shell, keeps one already there, and "
                "reads $HOME in it")

    def conflicts() -> str:
        home, into = home_for("conflicts")
        registry.clear()
        registry[VARIABLE] = str(base / "elsewhere")
        lines: list[str] = []
        assert run(address, base / "c-skills", into, None, True, home, "registry", {}, lines.append) == 1
        assert not (base / "c-skills").exists() and registry[VARIABLE] == str(base / "elsewhere"), lines
        registry.clear()
        other = base / "c2-skills"
        (other / "alpha-skill").mkdir(parents=True)
        (other / "alpha-skill" / "notes.txt").write_text("mine", encoding="utf-8")
        assert run(address, other, into, None, True, home, "registry", {}, [].append) == 1
        assert not registry and (other / "alpha-skill" / "notes.txt").is_file()
        (into[0] / "alpha-skill").mkdir(parents=True)
        assert run(address, base / "c3-skills", into, None, True, home, "registry", {}, [].append) == 1
        assert not (base / "c3-skills").exists() and not registry
        return ("a DEVSKILLS saved for another folder, a skill folder holding something else and a taken link name are "
                "conflicts, and nothing changes")

    def renamed() -> str:
        if not can_link:
            return "SKIPPED: no links on this platform"
        home, into = home_for("renamed")
        registry.clear()
        skills = base / "r-skills"
        assert run("https://github.com/example/AI-SKILL-Foo", skills, into, None, True, home, "registry", {}, [].append) == 0
        assert skill_name(skills / "bar") == "bar" and not (skills / "foo").exists()
        assert linked_to(into[0] / "bar") == Path(os.path.realpath(skills / "bar"))
        registry.clear()
        try:
            run("https://github.com/example/AI-SKILL-empty", base / "e-skills", into, None, True, home, "registry", {}, [].append)
        except OSError as exc:
            assert "no SKILL.md" in str(exc) and not (base / "e-skills" / ".installing-empty").exists(), exc
        else:
            raise AssertionError("installed a repository without SKILL.md")
        return "names the folder from SKILL.md when it differs from the repository; removes a clone without SKILL.md"

    def no_git() -> str:
        home, into = home_for("nogit")
        registry.clear()
        globals()["find_git"] = lambda: None
        try:
            lines: list[str] = []
            assert run(address, base / "g-skills", into, None, True, home, "registry", {}, lines.append) == 1
            assert any("Git is not on PATH" in line for line in lines) and not registry and not (base / "g-skills").exists()
        finally:
            globals()["find_git"] = lambda: "git"
        return "a missing Git is a conflict found before anything changes"

    def command_line() -> str:
        script = Path(__file__).resolve()
        home, _ = home_for("cli")
        skills = base / "cli-skills"
        (skills / "alpha-skill").mkdir(parents=True)
        shutil.copyfile(remote / "AI-SKILL-Alpha-Skill" / "SKILL.md", skills / "alpha-skill" / "SKILL.md")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", VARIABLE: str(skills), "USERPROFILE": str(home), "HOME": str(home)}
        shown = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(script), "--repository", address],
                               capture_output=True, text=True, env=env, creationflags=HIDDEN)
        assert shown.returncode == 0 and "add --apply" in shown.stdout and not (home / ".claude").exists(), shown.stdout + shown.stderr
        refused = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(script), "--repository", "not-an-address"],
                                 capture_output=True, text=True, env=env, creationflags=HIDDEN)
        assert refused.returncode == 2, refused.stdout + refused.stderr
        return "uses DEVSKILLS and the home folder's agent folders, prints the plan without --apply, exits 2 on a bad address"

    try:
        for name, test in (("names", names), ("plan", plan_only), ("install", install), ("shell_variable", shell_variable),
                           ("conflicts", conflicts), ("renamed", renamed), ("no_git", no_git), ("command_line", command_line)):
            check(name, test)
    finally:
        globals().update(saved)
        for folder, _, _ in sorted(os.walk(base), key=lambda item: -len(item[0])):
            for entry in Path(folder).iterdir():
                if entry.is_symlink() or entry.is_junction():
                    os.rmdir(entry) if os.name == "nt" else entry.unlink()
        shutil.rmtree(base, ignore_errors=True)
    for name, passed, detail in results:
        label = "SKIPPED" if passed and detail.startswith("SKIPPED") else ("PASSED" if passed else "FAILED")
        print(f"{label:8} {name}: {detail}")
    failed = sum(not passed for _, passed, _ in results)
    print(f"SUMMARY passed={len(results) - failed} failed={failed}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 12):
        print(f"FAILED   python_version: Python 3.12+ required; running {sys.version.split()[0]}")
        return 2
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repository", help="the skill's repository address, such as https://github.com/<owner>/<repository>")
    parser.add_argument("--skills-root", type=Path, help=f"the folder to keep skills in (default: the {VARIABLE} environment variable)")
    parser.add_argument("--into", type=Path, action="append", help="a skills folder to link into; repeat it for each "
                        "(default: ~/.claude/skills and ~/.agents/skills)")
    parser.add_argument("--name", help="the skill's name, when the repository's name does not give it")
    parser.add_argument("--apply", action="store_true", help="install; without it, only print the plan")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--work", type=Path, help="approved folder for --self-test fixtures")
    args = parser.parse_args(argv)
    if args.self_test:
        if args.work is None:
            print("FAILED   self_test_work: --work is required so fixtures stay under an approved folder")
            return 2
        return run_self_test(args.work)
    if not args.repository:
        print("FAILED   arguments: pass --repository, or --self-test --work <folder>")
        return 2
    home = Path.home()
    into = args.into or [home / ".claude" / "skills", home / ".agents" / "skills"]
    store = "registry" if os.name == "nt" else "shell"
    try:
        return run(args.repository, args.skills_root, into, args.name, args.apply, home, store, dict(os.environ))
    except (Refusal, OSError) as exc:
        print(f"FAILED   {exc}")
        return 2


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
