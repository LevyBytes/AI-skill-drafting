# Skill Drafting Agent Skill

![Skill Drafting agent skill: Triggers + References, Staging + Verification, Tests + Evaluations](.github/readme-banner.png)

Gives Claude Code, Codex and other coding agents a workflow and Python tooling for creating, repairing and reviewing agent skills: activation descriptions and context routes, reference pages organized by subject with source meaning and code kept intact, package verification, quality checks that find junk pages and dead-end routes, staged proposals with deployment and rollback, and regression and activation evaluations. It also covers a skill repository's README, banner and social card, description and topics.

## Install

```sh
npx skills add LevyBytes/AI-skill-drafting -g
```

This installs the skill as `skill-drafting` for each coding agent it finds on your computer; without `-g` it goes into the current project only. The command needs Node.js 22.20 or later.

<details>
<summary>Install without Node.js</summary>

Clone the repository into your agent's skills folder:

| Agent | Command |
| --- | --- |
| Claude Code | `git clone https://github.com/LevyBytes/AI-skill-drafting ~/.claude/skills/skill-drafting` |
| Codex | `git clone https://github.com/LevyBytes/AI-skill-drafting ~/.agents/skills/skill-drafting` |

</details>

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
| [Authoring](references/authoring/index.md) | 8 | The Agent Skills requirements and this library's conventions, frontmatter and the entrypoint, organization and naming, coherent reference units, catalogs and translations, source and code repairs, README presentation |
| [Verification](references/verification/index.md) | 4 | Structural checks and their limits, reference quality, source maps and preservation |
| [Operations](references/operations/index.md) | 5 | Portable commands, staging, deployment and recovery, continuing interrupted work, an owner's first Git publication |
| [Evaluation](references/evaluation/index.md) | 3 | Software regression and behavior tests, activation and task evaluations |

| Tool | What it does |
| --- | --- |
| [`scripts/skill_builder.py`](references/operations/portable-commands.md) | `inspect`, `render`, `verify`, `quality`, `prepare`, `status`, `apply`, `deploy` and `rollback`: reads Markdown blocks and source coordinates, renders authored topics to a proposal, verifies a package, finds junk pages and dead-end routes, freezes decisions and diffs, applies to a stage and deploys with rollback. Python 3.12 or later with PyYAML, markdown-it-py and jsonschema. 408 tests (`scripts/tests/run.py`). It does not stage, commit or push Git changes. |
| `scripts/user_run_only/` | PowerShell scripts for the owner to stage, commit and push changed skill repositories. Agents do not run them. |
| `assets/` | Templates for the entrypoint, reference pages, catalogs, languages, the README, CONTRIBUTING, the README banner and the repository card, with decision and render schemas and examples |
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
