# Skill Drafting Agent Skill

![Skill Drafting agent skill: Triggers + References, Staging + Verification, Tests + Evaluations](.github/readme-banner.svg)

Gives Claude Code, Codex and other coding agents a workflow and Python tooling for creating, repairing and reviewing agent skills: activation descriptions and context routes, reference pages organized by subject with source meaning and code kept intact, package verification, quality checks that find junk pages and dead-end routes, staged proposals with deployment and rollback, and regression and activation evaluations. It also covers a skill repository's README, banner and social card, description and topics.

## Install

### Quick install

This needs [Node.js](https://nodejs.org/en/download) 22.20 or newer and [Git](https://git-scm.com/downloads), and uses the open source [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add LevyBytes/AI-skill-drafting
```

It asks which of your agents should get the skill, and whether to install it for the current project or your whole account. The CLI sends anonymous usage data to [skills.sh](https://www.skills.sh/), such as the repository, the skill and the agents you chose, and asks it for the skill's security audit results. Setting `DISABLE_TELEMETRY=1` turns off both.

### One copy for every agent

These commands make a skills folder, copy this skill into it, and link it into the folders Claude Code and Codex load skills from. Linking saves storage space: every agent and project uses the one copy in the skills folder instead of keeping a duplicate of its own, and an update to that copy reaches all of them. The example keeps the skills folder at `D:\dev\SKILLS` on Windows and `~/dev/SKILLS` on Linux, and names it with an environment variable, `DEVSKILLS`; any folder works. Copying the repository needs [Git](https://git-scm.com/downloads).

<details>
<summary>Windows directions - expand for commands</summary>

These commands run in PowerShell.

[`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py), in this skill's `scripts` folder, does every step in this section in one run. It needs Python 3.12 or newer and Git. It prints each step as it goes; without `--apply` it prints the plan and changes nothing.

This downloads `install_skill.py` into the current folder:

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py" -OutFile install_skill.py
```

This installs the skill: it saves `DEVSKILLS` as `D:\dev\SKILLS` for your Windows account when it is not saved yet, makes the folders, copies the repository into `SKILLS\skill-drafting` and links it into `~/.claude/skills` and `~/.agents/skills`. Open a new terminal afterwards so it has `DEVSKILLS`:

```powershell
python install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root "D:\dev\SKILLS" --apply
```

To run each step yourself instead:

This saves `DEVSKILLS` for your Windows account, so every terminal opened from now on has it:

```powershell
setx DEVSKILLS "D:\dev\SKILLS"
```

This sets `DEVSKILLS` in the current terminal too, since `setx` reaches only terminals opened afterwards:

```powershell
$env:DEVSKILLS = "D:\dev\SKILLS"
```

This makes the `dev` folder on drive D:, and changes nothing if it already exists:

```powershell
New-Item -ItemType Directory -Force -Path "D:\dev"
```

This makes the `SKILLS` folder inside `dev`, at the path `DEVSKILLS` holds:

```powershell
New-Item -ItemType Directory -Force -Path $env:DEVSKILLS
```

This copies the skill's repository into a folder of the skill's own name, `skill-drafting`, without the repository's `AI-` prefix:

```powershell
git clone https://github.com/LevyBytes/AI-skill-drafting "$env:DEVSKILLS\skill-drafting"
```

Linking takes four commands, which make the agents' skills folders and link the skill into them. [`link_skills.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/link_skills.py), in this skill's `scripts` folder, does all four in one run, and this command uses it instead.

This links the skill into `~/.claude/skills` and `~/.agents/skills`, making either folder when it is missing. The script reads the skills folder from `DEVSKILLS`, needs Python 3.12 or newer, and links every skill in `SKILLS` when `--skill` is left out:

```powershell
python "$env:DEVSKILLS\skill-drafting\scripts\link_skills.py" --skill skill-drafting --apply
```

Without the script, these four commands do the same by hand:

This makes Claude Code's personal skills folder, `~/.claude/skills`, and changes nothing if it already exists:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills"
```

This links the skill into it as a directory junction, a Windows folder link that needs no administrator rights, so Claude Code loads the copy in `SKILLS`:

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\skill-drafting" -Target "$env:DEVSKILLS\skill-drafting"
```

This makes Codex's personal skills folder, `~/.agents/skills`, and changes nothing if it already exists:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.agents\skills"
```

This links the skill into it the same way, so Codex loads the same copy:

```powershell
New-Item -ItemType Junction -Path "$HOME\.agents\skills\skill-drafting" -Target "$env:DEVSKILLS\skill-drafting"
```

</details>

<details>
<summary>Linux directions - expand for commands</summary>

These commands run in bash.

[`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py), in this skill's `scripts` folder, does every step in this section in one run. It needs Python 3.12 or newer and Git. It prints each step as it goes; without `--apply` it prints the plan and changes nothing.

This downloads `install_skill.py` into the current folder:

```sh
curl -fsSLO https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py
```

This installs the skill: it saves `DEVSKILLS` as `~/dev/SKILLS` in your shell's startup file when it is not saved yet, makes the folders, copies the repository into `SKILLS/skill-drafting` and links it into `~/.claude/skills` and `~/.agents/skills`. Open a new terminal afterwards so it has `DEVSKILLS`:

```sh
python3 install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root ~/dev/SKILLS --apply
```

To run each step yourself instead:

This saves `DEVSKILLS` in `~/.bashrc`, so every terminal opened from now on has it:

```sh
echo 'export DEVSKILLS="$HOME/dev/SKILLS"' >> ~/.bashrc
```

This sets `DEVSKILLS` in the current terminal too, since bash reads `~/.bashrc` only when a terminal starts:

```sh
export DEVSKILLS="$HOME/dev/SKILLS"
```

This makes the `dev` folder in your home folder, and changes nothing if it already exists:

```sh
mkdir -p ~/dev
```

This makes the `SKILLS` folder inside `dev`, at the path `DEVSKILLS` holds:

```sh
mkdir -p "$DEVSKILLS"
```

This copies the skill's repository into a folder of the skill's own name, `skill-drafting`, without the repository's `AI-` prefix:

```sh
git clone https://github.com/LevyBytes/AI-skill-drafting "$DEVSKILLS/skill-drafting"
```

Linking takes four commands, which make the agents' skills folders and link the skill into them. [`link_skills.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/link_skills.py), in this skill's `scripts` folder, does all four in one run, and this command uses it instead.

This links the skill into `~/.claude/skills` and `~/.agents/skills`, making either folder when it is missing. The script reads the skills folder from `DEVSKILLS`, needs Python 3.12 or newer, and links every skill in `SKILLS` when `--skill` is left out:

```sh
python3 "$DEVSKILLS/skill-drafting/scripts/link_skills.py" --skill skill-drafting --apply
```

Without the script, these four commands do the same by hand:

This makes Claude Code's personal skills folder, `~/.claude/skills`, and changes nothing if it already exists:

```sh
mkdir -p ~/.claude/skills
```

This links the skill into it as a symbolic link, so Claude Code loads the copy in `SKILLS`:

```sh
ln -s "$DEVSKILLS/skill-drafting" ~/.claude/skills/skill-drafting
```

This makes Codex's personal skills folder, `~/.agents/skills`, and changes nothing if it already exists:

```sh
mkdir -p ~/.agents/skills
```

This links the skill into it the same way, so Codex loads the same copy:

```sh
ln -s "$DEVSKILLS/skill-drafting" ~/.agents/skills/skill-drafting
```

</details>

## Supported agents

This is a standard [Agent Skills](https://agentskills.io/) folder. The shared copy above is linked into both folders in this table, so every agent listed can find it.

| Agent | Loads the skill from | Name for `npx skills add --agent` |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` | `claude-code` |
| [Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills` | `codex` |
| [Google Antigravity](https://antigravity.google/docs/skills) app and CLI | `~/.agents/skills` | `antigravity-cli` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.agents/skills` | `github-copilot` |
| [Cursor](https://cursor.com/docs/skills) | `~/.agents/skills` | `cursor` |
| [Pi](https://pi.dev/docs/latest/skills) | `~/.agents/skills` | `pi` |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/HEAD/packages/skill/skill-filesystem/README.md) | `~/.agents/skills` | none of its own; installing for `codex` fills the folder it reads |

The standalone Antigravity IDE is not in the table, because the shared copy does not reach it: it loads skills for your whole account from `~/.gemini/config/skills`. To install it there, add `--agent antigravity --global` to the quick install command.

The skill is used with Claude Code and Codex. For the other agents, the folder comes from each agent's own documentation, and the skill has not been tried in them yet.

## Use

Ask your agent to create or review a skill as usual; it loads the skill when a task matches. You can also call it by name with `/skill-drafting` in Claude Code or `$skill-drafting` in Codex.

- "Write a SKILL.md description that triggers on this skill's real tasks and not on near misses."
- "Split this documentation into coherent reference pages with context routes."
- "Verify this skill package and explain each error."
- "Find the junk pages and dead-end routes that waste reference tokens in this skill."
- "Write this skill's README with a banner, a social card, a description and topics."

## What's inside

| Area | Pages | Covers |
| --- | ---: | --- |
| [Authoring](references/authoring/index.md) | 8 | The Agent Skills requirements and this library's conventions, frontmatter and the entrypoint, organization and naming, coherent reference units, catalogs, source and code repairs, README presentation |
| [Verification](references/verification/index.md) | 4 | Structural checks and their limits, reference quality, source maps and preservation |
| [Operations](references/operations/index.md) | 6 | Portable commands, staging, deployment and recovery, continuing interrupted work, an owner's first Git publication, a shared skills folder linked into every agent and project |
| [Evaluation](references/evaluation/index.md) | 3 | Software regression and behavior tests, activation and task evaluations |

| Tool | What it does |
| --- | --- |
| [`scripts/skill_builder.py`](references/operations/portable-commands.md) | `inspect`, `render`, `verify`, `quality`, `prepare`, `status`, `apply`, `deploy` and `rollback`: reads Markdown blocks and source coordinates, renders authored topics to a proposal, verifies a package, finds junk pages and dead-end routes, freezes a change from a stage that holds only the edited files, verifies the result and deploys only the changed files, with rollback. Python 3.12 or later with PyYAML, markdown-it-py and jsonschema. 429 tests and the scripts' self-tests (`scripts/tests/run.py`; `--changed` runs only those that new and modified files affect). It does not stage, commit or push Git changes. |
| [`scripts/link_skills.py`](references/operations/shared-skills-folder.md) | Links skills kept in one central folder into agents' and projects' skills folders: a directory junction on Windows or a symbolic link elsewhere, planned first, never replacing anything, and confirmed to resolve to the central copy. Python 3.12 or later with only the standard library, with its own self-test. |
| [`scripts/install_skill.py`](references/operations/shared-skills-folder.md#installing-one-skill) | Installs one skill from its GitHub repository: saves `DEVSKILLS` when it is not saved, makes the central folder, clones the skill into a folder of its own name and links it into the Claude Code and Codex skills folders, planned first and never replacing anything |
| `scripts/user_run_only/` | PowerShell scripts for the owner to stage, commit and push changed skill repositories. Agents do not run them. |
| `assets/` | Templates for the entrypoint, reference pages, catalogs, languages, the README, CONTRIBUTING, SECURITY, the README banner and the repository card, with decision and render schemas and examples |
| [`evals/`](evals/EVALS.md) | Three task evaluations and ten activation cases with grading criteria, kept separate from the software tests |

Keep run products in an explicit work directory outside the skill. Read [portable commands](references/operations/portable-commands.md), [deployment and recovery](references/operations/deployment-and-recovery.md) and [structural checks](references/verification/structural-checks.md) before changing a skill.

## When agents load this skill

Use when creating, substantially revising, repairing or reviewing agent skills; defining activation triggers and context routes; organizing source documentation into coherent references; validating skill packages; or preparing staged changes, source maps, regression tests and approved deployment. Not for writing ordinary application documentation without a skill-authoring task.

## The work behind the references

The authoring guidance separates the public Agent Skills requirements from this library's chosen conventions. One Python implementation supports the staging workflow, while software tests and realistic skill-use evaluations check different parts of the package.

## Contributing

Pull requests are accepted from approved contributors only. To propose a fix or a feature, first open an issue that describes the change your pull request would make, such as a check that misses a defect or flags a valid skill, and the Agent Skills specification or test case it should match. The maintainer reviews the issue and your GitHub account, then approves or declines. New maintainers are approved the same way. See [CONTRIBUTING](.github/CONTRIBUTING.md).

## Sources and license

Skill reference documentation is interpreted content for use in open source projects. Check against [official documentation sources](https://agentskills.io/specification) when dealing with defects or issues that may come up from interpreting this skill's references.

Licensed under **Apache-2.0**; see [LICENSE](LICENSE). Part of the [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library.
