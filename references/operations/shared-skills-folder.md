# Shared skills folder

Open when keeping skills in one central folder, installing one there with `scripts/install_skill.py` or linking them into Claude Code, Codex or a project's skills folders with `scripts/link_skills.py`, or writing a skill README's Installation section.

## Why one central folder

A skill copied into every agent's and project's skills folder takes storage once per copy, and an improvement made in one copy never reaches the others. Keeping every skill in one central folder, at a root the owner chooses such as a development drive, and linking each skill from there into the folders agents read means every agent and project uses the same files, and an improvement reaches all of them at once. Agents read a linked skill folder the same way they read a copied one.

Links also enable and disable skills on demand. An agent loads the name and description of every skill in its folder, so linking the skills a task needs keeps its context focused. Removing a link disables the skill and leaves the central copy in place: `(Get-Item "<link>").Delete()` in PowerShell, or `rm <link>` on Linux.

## The script

[`scripts/link_skills.py`](../../scripts/link_skills.py) needs Python 3.12 or newer and only the standard library. Each skill is a direct subfolder of the central folder holding `SKILL.md`; other folders are skipped.

```text
python scripts/link_skills.py --skill <name> --apply
python scripts/link_skills.py --variable <variable name> --skill <name> --apply
python scripts/link_skills.py --skills-root <central folder> --into ~/.claude/skills --into ~/.agents/skills
python scripts/link_skills.py --skills-root <central folder> --skill <name> --into <project>/.claude/skills --into <project>/.agents/skills --apply
python scripts/link_skills.py --self-test --work <fixture folder>
```

- Without `--skills-root` it takes the central folder from the environment variable `--variable` names, and refuses when that is not set. The user picks the name; without `--variable` it is `SKILLS`. Without `--into` it links into the user's Claude Code and Codex folders, `~/.claude/skills` and `~/.agents/skills`. Without `--skill` it links every skill in the central folder.
- Without `--apply` it prints the plan: each link it would make, each link already correct and each conflict. With `--apply` it makes the planned links and creates a missing target folder.
- On Windows each link is a directory junction, made with CPython's own junction call rather than `cmd /c mklink`, which reads `&`, `^` and `%` in a path as its own syntax; it needs no administrator rights. Elsewhere it is a symbolic link. After making a link it confirms the link resolves to the central copy.
- It never deletes, moves or replaces anything. A name that is already a folder, a file or a link to another folder is a conflict; when any conflict exists it makes no link at all, so a run never leaves a partial set.
- It refuses a central folder or target folder whose path passes through a link, a `--skill` that is a path or a folder without `SKILL.md`, and the central folder named as a target.
- Exit status 0 means nothing conflicted, 1 a conflict and 2 refused input. It starts no child process outside its self-test, whose child processes start hidden.

`--into` takes any skills folder: the user-level folders that every project shares, such as `~/.claude/skills` and `~/.agents/skills`, or one project's `.claude/skills` and `.agents/skills`. A second run changes nothing and reports the existing links as kept.

## Installing one skill

[`scripts/install_skill.py`](../../scripts/install_skill.py) installs one skill from its GitHub repository in full. It is one file, so a reader can download it before any skill is installed, and it needs Python 3.12 or newer and Git.

```text
python scripts/install_skill.py --repository https://github.com/<owner>/<repository> --skills-root <central folder> --variable <variable name> --apply
python scripts/install_skill.py --repository https://github.com/<owner>/<repository> --apply
python scripts/install_skill.py --self-test --work <fixture folder>
```

- `--variable` names the environment variable that remembers the central folder. The user picks the name; without `--variable` it is `SKILLS`. A name holds letters, digits and `_` and starts with a letter or `_`.
- With `--skills-root` it saves the folder in that variable for the user when nothing is saved there yet: in the user's environment on Windows, as `setx` does, and elsewhere as an export line in `~/.zshrc`, `~/.bashrc` or `~/.profile`, by shell. Without `--skills-root` it uses the folder the variable holds.
- It makes the central folder and any folder above it, clones the repository into a folder of the skill's name and links that folder into `~/.claude/skills` and `~/.agents/skills`, or each `--into`, the way `link_skills.py` does. The name comes from the repository's, without an `AI-SKILL-` or `AI-` prefix and in lowercase, or from `--name`, and the clone's SKILL.md must give the same name.
- Without `--apply` it prints the plan. A variable that already holds something else, such as `PATH`, a skill folder that holds something else, a taken link name or a missing Git is a conflict, and then it changes nothing. A step already done is kept, so a second run changes nothing.
- Its self-test copies a local fixture instead of cloning and keeps the variable in memory, so it runs no Git and changes no setting.

## In a skill README

Every main skill README's Installation section comes from [the README template](../../assets/readme.md.template): one `npx skills add` command, then Shared Installation with collapsed Windows and Linux directions. The examples use `D:\SKILLS` and `~/SKILLS`, saved in a variable named `SKILLS`. Each set of directions has three parts:

- **Scripted Installation:** `install_skill.py`, downloaded from `https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py` and run for that skill with `--skills-root` and `--variable`, then run once more with `--into` for Google Antigravity's `~/.gemini/config/skills`.
- **Manual Installation:** the same steps as single commands, linking with `New-Item -ItemType Junction` or `ln -s`.
- **Enabling and Disabling the Skill:** the command that removes each agent's link.

[README presentation](../authoring/readme-presentation.md) gives the whole README's order.
