# Skill Drafting Agent Skill

![Skill Drafting agent skill: Triggers + References, Staging + Verification, Tests + Evaluations](.github/readme-banner.svg)

Agent Skills authoring guidance and Python tooling, structured as 17 reference pages for AI coding agents. Scripts will be added as they are developed or contributed.

## Scope

This skill covers creating, repairing and reviewing agent skills: activation descriptions, context routes, reference pages organized by subject, package verification, quality checks, staged deployment with rollback, regression tests and activation evaluations. It also covers a skill repository's README, banner, social card, description and topics.

## Skill Contents

| Area | Pages | Covers |
| --- | ---: | --- |
| [Authoring](references/authoring/index.md) | 7 | The Agent Skills requirements and this library's conventions, frontmatter and the entrypoint, organization and naming, coherent reference units, catalogs, source and code repairs, README presentation |
| [Verification](references/verification/index.md) | 3 | Structural checks and their limits, reference quality, source maps and preservation |
| [Operations](references/operations/index.md) | 5 | Portable commands, staging, deployment and recovery, continuing interrupted work, an owner's first Git publication, a shared skills folder linked into every agent and project |
| [Evaluation](references/evaluation/index.md) | 2 | Software regression and behavior tests, activation and task evaluations |

| Tool | What it does |
| --- | --- |
| [`scripts/skill_builder.py`](references/operations/portable-commands.md) | `inspect`, `render`, `verify`, `quality`, `prepare`, `status`, `apply`, `deploy` and `rollback`: reads Markdown blocks and source coordinates, renders authored topics to a proposal, verifies a package, finds junk pages and dead-end routes, freezes a change from a stage of the edited files, verifies the result and deploys the changed files, with rollback. Python 3.12 or later with PyYAML, markdown-it-py and jsonschema. 467 tests and the scripts' self-tests (`scripts/tests/run.py`; `--changed` runs the ones that new and modified files affect). |
| [`scripts/link_skills.py`](references/operations/shared-skills-folder.md) | Links skills kept in one central folder into agents' and projects' skills folders: a directory junction on Windows or a symbolic link elsewhere, planned first and confirmed to resolve to the central copy. Python 3.12 or later with its standard library. |
| [`scripts/install_skill.py`](references/operations/shared-skills-folder.md#installing-one-skill) | Installs one skill from its GitHub repository: saves the central folder in the environment variable you name with `--variable`, `SKILLS` by default, makes the folder, clones the skill into a folder of its own name and links it into the Claude Code and Codex skills folders, planned first. Python 3.12 or later with its standard library, and Git. |
| `scripts/user_run_only/` | PowerShell scripts that a repository's owner runs by hand to stage, commit and push changed skill repositories. |
| `assets/` | Templates for the entrypoint, reference pages, catalogs, languages, the README, CONTRIBUTING, SECURITY, the README banner and the repository card, with decision and render schemas and examples |
| [`evals/`](evals/EVALS.md) | Three task evaluations and ten activation cases with grading criteria, kept separate from the software tests |

The scripts write their results to a work folder you name. [Portable commands](references/operations/portable-commands.md), [deployment and recovery](references/operations/deployment-and-recovery.md) and [structural checks](references/verification/structural-checks.md) explain a change from start to finish.

## Example Queries

- "Write a SKILL.md description that triggers on this skill's real tasks and not on near misses."
- "Split this documentation into coherent reference pages with context routes."
- "Verify this skill package and explain each error."
- "Find the junk pages and dead-end routes that waste reference tokens in this skill."
- "Write this skill's README with a banner, a social card, a description and topics."

The skill loads automatically when a request matches its scope. It can also be called by name: `/skill-drafting` in Claude Code, `$skill-drafting` in Codex.

## Installation

### Installation with npx

**Requirements:** [Node.js](https://nodejs.org/en/download) 22.20 or later, and [Git](https://git-scm.com/downloads).

```sh
npx skills add LevyBytes/AI-skill-drafting
```

The [skills CLI](https://github.com/vercel-labs/skills) prompts for the agents and for project or account installation. It sends anonymous usage data to [skills.sh](https://www.skills.sh/). Set `DISABLE_TELEMETRY=1` to disable this.

### Shared Installation

One copy of the skill is stored in a central folder and linked into each agent's skills folder, so all agents and projects use the same copy.

Links also enable and disable skills on demand, so context is optimized for each task. Agents load the name and description of every linked skill into context; linking the skills a task needs keeps that context focused.

- **Enable:** link the skill into an agent's skills folder. In Claude Code and Codex, a link in a project's `.claude/skills` or `.agents/skills` folder enables it for that project.
- **Disable:** remove the link. The skill stays in the central folder, ready to be linked again.

The examples use `D:\SKILLS` on Windows and `~/SKILLS` on Linux, stored in the environment variable `$env:SKILLS` (`$SKILLS` on Linux). Any folder and variable name can be used.

A scripted installation is included. This skill holds agent skills to a higher standard than the [Agent Skills specification](https://agentskills.io/specification) and links one copy to all your agents to save storage space and share improvements. One command saves the variable, creates the folders, clones the skill and links it into `~/.claude/skills` and `~/.agents/skills`. A second command links it for Google Antigravity. `--skills-root` sets the folder and `--variable` sets the variable name.

<details>
<summary>Windows directions - expand for commands</summary>

#### Scripted Installation

**Requirements:** Python 3.12 or later, and Git.

1. Download [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py):

   ```powershell
   Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py" -OutFile install_skill.py
   ```

2. Preview the plan:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root "D:\SKILLS" --variable SKILLS
   ```

3. Install the skill:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root "D:\SKILLS" --variable SKILLS --apply
   ```

4. Link the skill for Google Antigravity:

   ```powershell
   python install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root "D:\SKILLS" --variable SKILLS --into "$HOME\.gemini\config\skills" --apply
   ```

5. Open a new terminal to load `SKILLS`.

#### Manual Installation

**Requirements:** Git.

1. Save `SKILLS` for the Windows account:

   ```powershell
   setx SKILLS "D:\SKILLS"
   ```

2. Set `SKILLS` in the current terminal:

   ```powershell
   $env:SKILLS = "D:\SKILLS"
   ```

3. Create the `SKILLS` folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path $env:SKILLS
   ```

4. Clone the skill:

   ```powershell
   git clone https://github.com/LevyBytes/AI-skill-drafting "$env:SKILLS\skill-drafting"
   ```

5. Create the Claude Code skills folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills"
   ```

6. Link the skill for Claude Code:

   ```powershell
   New-Item -ItemType Junction -Path "$HOME\.claude\skills\skill-drafting" -Target "$env:SKILLS\skill-drafting"
   ```

7. Create the skills folder shared by the other agents:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.agents\skills"
   ```

8. Link the skill for the other agents:

   ```powershell
   New-Item -ItemType Junction -Path "$HOME\.agents\skills\skill-drafting" -Target "$env:SKILLS\skill-drafting"
   ```

9. Create the Google Antigravity skills folder:

   ```powershell
   New-Item -ItemType Directory -Force -Path "$HOME\.gemini\config\skills"
   ```

10. Link the skill for Google Antigravity:

    ```powershell
    New-Item -ItemType Junction -Path "$HOME\.gemini\config\skills\skill-drafting" -Target "$env:SKILLS\skill-drafting"
    ```

#### Enabling and Disabling the Skill

- Disable the skill in Claude Code:

  ```powershell
  (Get-Item "$HOME\.claude\skills\skill-drafting").Delete()
  ```

- Disable the skill in the other agents:

  ```powershell
  (Get-Item "$HOME\.agents\skills\skill-drafting").Delete()
  ```

- Disable the skill in Google Antigravity:

  ```powershell
  (Get-Item "$HOME\.gemini\config\skills\skill-drafting").Delete()
  ```

- Enable the skill again with the link commands in steps 6, 8 and 10 of Manual Installation.

</details>

<details>
<summary>Linux directions - expand for commands</summary>

#### Scripted Installation

**Requirements:** Python 3.12 or later, and Git.

1. Download [`install_skill.py`](https://github.com/LevyBytes/AI-skill-drafting/blob/HEAD/scripts/install_skill.py):

   ```sh
   curl -fsSLO https://raw.githubusercontent.com/LevyBytes/AI-skill-drafting/HEAD/scripts/install_skill.py
   ```

2. Preview the plan:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root ~/SKILLS --variable SKILLS
   ```

3. Install the skill:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root ~/SKILLS --variable SKILLS --apply
   ```

4. Link the skill for Google Antigravity:

   ```sh
   python3 install_skill.py --repository https://github.com/LevyBytes/AI-skill-drafting --skills-root ~/SKILLS --variable SKILLS --into ~/.gemini/config/skills --apply
   ```

5. Open a new terminal to load `SKILLS`.

#### Manual Installation

**Requirements:** Git.

1. Save `SKILLS` in `~/.bashrc`:

   ```sh
   echo 'export SKILLS="$HOME/SKILLS"' >> ~/.bashrc
   ```

2. Set `SKILLS` in the current terminal:

   ```sh
   export SKILLS="$HOME/SKILLS"
   ```

3. Create the `SKILLS` folder:

   ```sh
   mkdir -p "$SKILLS"
   ```

4. Clone the skill:

   ```sh
   git clone https://github.com/LevyBytes/AI-skill-drafting "$SKILLS/skill-drafting"
   ```

5. Create the Claude Code skills folder:

   ```sh
   mkdir -p ~/.claude/skills
   ```

6. Link the skill for Claude Code:

   ```sh
   ln -s "$SKILLS/skill-drafting" ~/.claude/skills/skill-drafting
   ```

7. Create the skills folder shared by the other agents:

   ```sh
   mkdir -p ~/.agents/skills
   ```

8. Link the skill for the other agents:

   ```sh
   ln -s "$SKILLS/skill-drafting" ~/.agents/skills/skill-drafting
   ```

9. Create the Google Antigravity skills folder:

   ```sh
   mkdir -p ~/.gemini/config/skills
   ```

10. Link the skill for Google Antigravity:

    ```sh
    ln -s "$SKILLS/skill-drafting" ~/.gemini/config/skills/skill-drafting
    ```

#### Enabling and Disabling the Skill

- Disable the skill in Claude Code:

  ```sh
  rm ~/.claude/skills/skill-drafting
  ```

- Disable the skill in the other agents:

  ```sh
  rm ~/.agents/skills/skill-drafting
  ```

- Disable the skill in Google Antigravity:

  ```sh
  rm ~/.gemini/config/skills/skill-drafting
  ```

- Enable the skill again with the link commands in steps 6, 8 and 10 of Manual Installation.

</details>

## Supported Agents

| Agent | Skills folder |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` |
| [Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills` |
| [Google Antigravity](https://antigravity.google/docs/skills) | `~/.gemini/config/skills` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.agents/skills` |
| [Grok Build](https://docs.grok.com/build/agents-window/skills) (formerly Cursor) | `~/.agents/skills` |
| [Pi](https://pi.dev/docs/latest/skills) | `~/.agents/skills` |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/HEAD/packages/skill/skill-filesystem/README.md) | `~/.agents/skills` |

## Skill Conformance

This skill meets the [Agent Skills specification](https://agentskills.io/specification), the open standard originally developed by Anthropic, and exceeds its format requirements.

## Contributing

Pull requests are accepted from approved contributors. Open an issue that describes the proposed change; the maintainer reviews the issue and the GitHub account before approval. See [CONTRIBUTING](.github/CONTRIBUTING.md). This is to deal with the unsolicited advertisements and bot spam that now permeate the GitHub community.

## Sources and License

The authoring guidance is interpreted from the [Agent Skills specification](https://agentskills.io/specification) and extended with this library's own conventions. Report errors by opening an issue.

Skill Drafting Agent Skill is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
Copyright (c) 2026 David Levy (LevyBytes) and the Skill Drafting Agent Skill contributors. Required notices are in [NOTICE](NOTICE).

This skill is part of my [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library, which supports my [SAVMI](https://github.com/LevyBytes/agent-kaizen/blob/HEAD/docs/KAIZEN_SYSTEM.md) framework.
