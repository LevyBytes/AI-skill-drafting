# Security policy

The Skill Drafting Agent Skill gives Claude Code, Codex and other coding agents a workflow and Python tooling for creating, repairing and reviewing agent skills. Its scripts run on your computer only when you or your agent start one; installing or loading the skill runs none of them. It has no analytics, telemetry or tracking.

## Supported versions

The latest commit on the default branch is supported.

## Reporting a vulnerability

Report a vulnerability privately through this repository's [Security tab](https://github.com/LevyBytes/AI-skill-drafting/security/advisories/new) ("Report a vulnerability"). This keeps the report private until a fix is ready.

Include what you observed and why it is a security problem, the page or script and the prompt or command that reproduce it, the commit you installed (`git rev-parse --short HEAD` in the skill's folder), your agent and its version, and your operating system.

Keep working exploits, and files made to trigger a problem, out of public issues; send them only in the private report. A bug with no security risk is welcome as a normal [issue](https://github.com/LevyBytes/AI-skill-drafting/issues/new).

## Software design

- **Pages are read as text.** Installing or loading the skill runs nothing: an agent reads `SKILL.md` and the reference pages as text when a task calls for them. A page that tells an agent to send your data somewhere, to turn off its permission prompts, or to run a command without showing it to you is in scope for a report.
- **Commands in pages are examples.** Your agent runs a command or code from a page only through its own tools, as its permission settings allow.
- **Building skills.** `scripts/skill_builder.py` and the modules in `scripts/drafting/` read and write the skill folders and work folders you name, deploy only a change whose digest you approved, use no network and start no other program.
- **Installing and linking.** `scripts/install_skill.py` copies a skill's repository from the address you give with `git clone`, saves the `--skills-root` folder for your account in the environment variable `--variable` names, `SKILLS` by default, when that variable is unused (the user environment on Windows, as `setx` does, or your shell's startup file elsewhere), and links the skill into `~/.claude/skills` and `~/.agents/skills`. `scripts/link_skills.py` makes the links only. Both print their plan without `--apply` and never replace a folder, file or link they did not make.
- **Maintainer scripts.** `scripts/user_run_only/` holds the PowerShell scripts with which the maintainer stages, commits and pushes skill repositories with Git. They are for a person to run, not an agent.
