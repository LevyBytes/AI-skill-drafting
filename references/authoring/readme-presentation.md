# Main README presentation

Open when drafting or revising a main skill README, its banner, social card, repository description, topics, contribution guide or security policy.

This is the owner's library presentation pattern, not an Agent Skills specification requirement. Approval of one repository's result does not approve unrelated README prose or skill changes.

## Required order

1. One `#` heading: the human-readable skill title followed by "Agent Skill".
2. The animated banner `.github/readme-banner.svg` immediately below the heading.
3. One paragraph of two sentences: the documentation the skill comes from with its version and page count, then "Scripts will be added as they are developed or contributed." Every README carries the second sentence, including one whose skill already has scripts.
4. Scope.
5. Skill Contents.
6. Example Queries.
7. Installation: npx first, then Shared Installation.
8. Supported Agents.
9. Skill Conformance.
10. Contributing.
11. Sources and License.

Start from the [README template](../../assets/readme.md.template) and replace every placeholder. A section that only one skill needs, such as related projects, goes between Skill Contents and Example Queries.

## Writing the sections

- **Wording:** positive statements that say what the skill covers and does, each fact once. Headings name their content, such as "Skill Contents" and "Example Queries".
- **Concrete and exact:** name specific things, versions and agents. Count pages, operators or files from the package itself; never estimate.
- **Scope:** one or two sentences naming the subjects, products and versions. A safety requirement, such as running every test inside a guest, belongs here too.
- **Skill Contents:** a table of areas with exact counts, each linked to a readable index. Scripts follow in a second table: what each one does and what it needs to run.
- **Example Queries:** three to six, each answered by a reference page you opened. The template's two closing sentences say how the skill loads and how to call it by name.
- **Installation:** keep the template's section and fill in the repository and the skill's `name`, which names every folder and link. It holds one `npx skills add` command, then Shared Installation: why links are used, including enabling and disabling a skill for each task, the example folder and variable, and collapsed Windows and Linux directions. Each set of directions gives the scripted installation, the manual steps and the commands that disable the skill, as [Shared skills folder](../operations/shared-skills-folder.md) describes. The folder and variable are examples, and the reader can choose others.
- **The scripted installation is an offer:** `install_skill.py` comes from the skill-drafting skill, and a README says it is available from there. Every skill works on its own. Skill-drafting's own README says that it is included.
- **Supported Agents:** keep the template's table. List an agent only when its own documentation says it loads Agent Skills, link that page and give the folder it names.
- **Skill Conformance:** keep the template's sentence once the package passes the [structural checks](../verification/structural-checks.md).
- **Tone:** describe and offer; never order the reader.
- Describe the interpretation, restructuring and source checks truthfully, without claiming universal correctness, completeness or measured performance.

Only for a multi-skill (a collection of product or subskill areas), give each subskill its own `###` heading under Skill Contents. The heading names the subskill and its main search terms, for example "Photoshop: image editing, UXP plugins and Photoshop cloud APIs". The paragraph below it describes what the area holds with exact counts per subarea and links its README.md. Review nested SKILL.md files and existing routers to distinguish product subskills from reference areas; do not turn ordinary topic folders into imaginary subskills.

A subskill's own `references/<subskill>/README.md` keeps the heading, the banner, the summary paragraph, Scope and Skill Contents, then links the contribution guide and ends with Sources and License. Installation belongs to the main README, since users install the whole repository. Other nested READMEs keep their own purpose and do not receive this layout.

Task links point to the relevant Markdown reference or readable subject index. Check the destination and follow its routes to the promised material. Do not send README readers through JSON or JSONL routing catalogs. Use SKILL.md links only when explicitly directing readers to agent instructions.

## Banner and social card

- **Templates:** [README banner](../../assets/readme-banner.html), 1280 x 320, which renders the banner's still picture, and [repository card](../../assets/repository-card.html), 1280 x 640. Set `eyebrow` to KAIZEN SKILL LIBRARY, `title` to the skill title and `topics` to up to three distinct capabilities; the last capsule takes the amber accent.
- **Animated banner:** one SVG file, 1280 x 320. The still picture is embedded in it as an image, with a transparent background around the side windows and the panel so it suits a light or a dark page, and the moving parts are drawn over it. GitHub shows the file as a picture, so it runs no scripts and loads nothing from outside itself. Every part repeats on one shared loop. A viewer who asks for reduced motion sees the finished still picture.
- **Demonstration:** the two side windows show the skill at work in the subject's own interface, step by step, with commands, files, values and counts taken from a real run. Each movement is one the interface makes, large enough to notice at README width and steady from start to finish. The panel keeps the title and the topics readable throughout.
- **Art:** every skill gets its own original background art, passed as the `art` parameter, that a user of the subject recognizes at a glance: the subject's own interface cues, such as a viewport, gizmo, timeline, node graph, terminal or device. Draw it as a transparent SVG with no product logos, trademarks or copied artwork. The banner's windows hold real interface text; the card's art has no words beyond single interface letters. Use the subject's signature colors where they carry the recognition, and the library palette (#22d3ee, #38bdf8, #f59e0b, #0f172a, #0c4a6e) elsewhere. Keep banner art within x 0 to 224 and 1056 to 1280, and card art within x 0 to 320 and 960 to 1280, so it clears the panel.
- **Render:** screenshot each template headless at exactly its size. On the card every word stays inside the center square (x 320 to 960) and above y 540, and text covers at most 20% of the image. Check the finished banner in a browser as an image at README width, on a light and a dark page, with and without reduced motion, and look at frames from the whole loop.
- **Placement:** commit the banner as `.github/readme-banner.svg`. The card is uploaded under Settings > General > Social preview and is not committed.

## Repository description and topics

- **Description:** start with "Agent skill for", name the subject and version, and keep it to 156 characters so GitHub's " - owner/repository" suffix stays under the 200-character cut in every preview.
- **Topics:** at most 20; lowercase letters, numbers and hyphens; 50 characters or fewer. Every repository carries `agent-kaizen`. Choose the rest per skill for discovery: GitHub's repository search matches the name, description and topics by default, so prefer the exact terms people search (product, API, tool and file names) over very large generic topics. Propose only topics that other repositories already use, and note how many: GitHub's repository search for `topic:<topic>` gives the count. A page at `github.com/topics/<topic>` is not served for every topic in use (for example, `davinci-resolve` returns 404 while hundreds of repositories carry it), so a missing page is no reason to drop a topic. The topic box's suggestions are the final word on spelling; when it offers a different form, take the suggested one.

## Contribution guide and security policy

Copy the [contribution guide template](../../assets/contributing.md.template) to `.github/CONTRIBUTING.md`. Pull requests come from approved contributors only, after an issue the maintainer reviews together with the contributor's GitHub account; new maintainers are approved the same way. When the skill has tests, step 3 names the command that runs them, and the guide ends by sending security reports to SECURITY.md. The README's Contributing section states the same policy, links the guide and says why the policy exists.

Write `SECURITY.md` at the repository root from the [security policy template](../../assets/security.md.template). Its opening says whether the skill holds pages only, pages and example code, or scripts. Its design bullets give each script's network use, the programs it starts and the files it writes only as checked in the code, and link a script reference page that lists them. When the repository's owner keeps a `FUNDING.yml`, copy it unchanged to `.github/FUNDING.yml`.

## Sources and License section

End every main and subskill README with this section, changing the official documentation URL, the skill title and, in a subskill, the relative license and NOTICE paths:

```markdown
## Sources and License

The reference pages are interpreted from the [official documentation]({{official_source_url}}). Report errors by opening an issue.

{{skill_title}} Agent Skill is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
Copyright (c) 2026 David Levy (LevyBytes) and the {{skill_title}} Agent Skill contributors. Required notices are in [NOTICE](NOTICE).

This skill is part of my [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library, which supports my [SAVMI](https://github.com/LevyBytes/agent-kaizen/blob/HEAD/docs/KAIZEN_SYSTEM.md) framework.
```

A skill interpreted from several sources names each one with its link in the first paragraph, and one whose pages copy their source says so. An area under another license names that license. A trademark notice goes in its own paragraph after the first. Dependencies are listed under Skill Contents, as "**Dependencies:**" with a link to each one. Bundle no upstream license, notice or attribution files, license pages or copyright headers. Verify that the official documentation URL opens the relevant primary documentation.

## License files

- `LICENSE-MIT` holds the MIT License with the line `Copyright (c) 2026 David Levy (LevyBytes) and the {{skill_title}} Agent Skill contributors`, and `LICENSE-APACHE` holds the Apache License, Version 2.0.
- `NOTICE` opens with the skill title, the same copyright line and the dual license.

## Review checks

- The heading, banner and summary paragraph come first, in that order, and the sections follow the required order; `.github/readme-banner.svg`, `.github/CONTRIBUTING.md` and `SECURITY.md` exist.
- The Installation section matches the template with this skill's repository and skill names, every command parses in PowerShell or bash, and the `install_skill.py` link opens the script on GitHub.
- Every count is recomputed from the package; every example query's reference page exists.
- Every local link resolves; no template tokens remain; files use LF line endings.
- The banner and card were rendered and checked at their exact sizes, with this skill's own art, and the banner's whole loop was watched.
- The Sources and License section matches the text above.
