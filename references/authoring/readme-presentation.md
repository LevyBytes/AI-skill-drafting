# Main README presentation

Open when drafting or revising a main skill README, its banner, social card, repository description, topics, contribution guide or security policy.

This is the owner's library presentation pattern, not an Agent Skills specification requirement. Approval of one repository's result does not approve unrelated README prose or skill changes.

## Required order

1. One `#` heading: the human-readable skill title followed by "Agent Skill".
2. The animated banner `.github/readme-banner.svg` immediately below the heading.
3. A concrete summary naming what the agent gets (subject, version, sources) and what it can check with it.
4. The draft status line when the skill has no scripts or no assets: "**Status: early draft.** The reference pages are in place; scripts, assets and evaluations will be added over time." Name only the parts that are actually missing.
5. Install, Supported agents, Use and What's inside, then subskills and version limits when present.
6. "When agents load this skill" with the exact decoded `description` from SKILL.md frontmatter, then the work behind the references, Contributing, and Sources and license.

Start from the [README template](../../assets/readme.md.template) and replace every placeholder. Do not paraphrase the trigger, include YAML quoting, or add a prefix such as "Use this skill:". When the trigger changes, update that section with it.

## Writing the remainder

- **Concrete and exact:** name specific things, versions and agents. Count pages, operators or files from the package itself; never estimate.
- **Install:** keep the template's Install section: the quick install, which is one `npx skills add LevyBytes/{{repository_name}}` command with what it needs, asks and sends, then a paragraph on one shared skills folder and the storage linking saves, then collapsed Windows directions and collapsed Linux directions. Each opens with the shell its commands run in and `install_skill.py`, downloaded and run for this skill, then gives every step by hand, each command explained: saving `DEVSKILLS`, the folders, the clone, `link_skills.py` and the four link commands, as [Shared skills folder](../operations/shared-skills-folder.md) describes. Fill in the repository and the skill's `name`, which names every folder and link; the clone line adds "and in lowercase" when the repository name has capitals. Skill-drafting's own README runs both scripts from its `scripts` folder, so it has no second clone.
- **Supported agents:** keep the template's table. List an agent only when its own documentation says it loads Agent Skills, link that page and give the folder it names. When an agent's products read different folders, name the products the row covers and say below the table which ones the shared copy does not reach. State which agents the skill has been used with and which come from documentation only.
- **Tone:** describe and offer; never order the reader. Write "You can also call it with" rather than "type", and "explains what to match" rather than "read this first". Policy statements the owner set, such as the contribution policy, are the exception.
- **Example prompts:** three or four, each answered by a reference page you opened. For an early draft, use lookup and explanation prompts; never imply scripts, automation or evaluations the package does not have.
- **What's inside:** a table of areas with exact counts, each linked to a readable index.
- Describe the interpretation, restructuring and source checks truthfully, without claiming universal correctness, completeness or measured performance.

Only for a multi-skill (a collection of product or subskill areas), give each subskill its own `###` heading under one section, such as "Products". The heading names the subskill and its main search terms, for example "Photoshop: image editing, UXP plugins and Photoshop cloud APIs". The paragraph below it describes what the area holds with exact counts per subarea and links its README.md or `references/<product>/INDEX.md`. Review nested SKILL.md files and existing routers to distinguish product subskills from reference areas; do not turn ordinary topic folders into imaginary subskills. A single skill has no such section.

Task links point to the relevant Markdown reference or readable subject index. Check the destination and follow its routes to the promised material. Do not send README readers through JSON or JSONL routing catalogs. Use SKILL.md links only when explicitly directing readers to agent instructions. Nested operational READMEs keep their own purpose and do not receive this layout.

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

Copy the [contribution guide template](../../assets/contributing.md.template) to `.github/CONTRIBUTING.md`. Pull requests come from approved contributors only, after an issue the maintainer reviews together with the contributor's GitHub account; new maintainers are approved the same way. When the skill has tests, step 3 names the command that runs them, and the guide ends by sending security reports to SECURITY.md. The README's Contributing section states the same policy and links the guide.

Write `SECURITY.md` at the repository root from the [security policy template](../../assets/security.md.template). Its opening says whether the skill holds pages only, pages and example code, or scripts. Its design bullets give each script's network use, the programs it starts and the files it writes only as checked in the code, and link a script reference page that lists them. When the repository's owner keeps a `FUNDING.yml`, copy it unchanged to `.github/FUNDING.yml`.

## Exact Sources and license section

End every root and nested README with exactly this section and these two paragraphs. Change only the official documentation URL and the relative LICENSE destination:

```markdown
## Sources and license

Skill reference documentation is interpreted content for use in open source projects. Check against [official documentation sources]({{official_source_url}}) when dealing with defects or issues that may come up from interpreting this skill's references.

Licensed under **Apache-2.0**; see [LICENSE]({{license_relative_path}}). Part of the [Agent Kaizen](https://github.com/LevyBytes/agent-kaizen) skill library.
```

No additional paragraphs, attribution lists, bundled-license lists, subheadings or alternate licensing prose belong in this section. Do not add a duplicate license section elsewhere. Bundle no upstream license, notice or attribution files, license pages or copyright headers. Use portable relative LICENSE paths. Verify that the official documentation URL opens the relevant primary documentation.

## Review checks

- The heading, banner, summary and status line come first, in that order; `.github/readme-banner.svg`, `.github/CONTRIBUTING.md` and `SECURITY.md` exist.
- The trigger section equals the parsed frontmatter description exactly.
- The Install section matches the template with this skill's repository and skill names, every command parses in PowerShell or bash, and the `install_skill.py` and `link_skills.py` links open the scripts on GitHub.
- Every count is recomputed from the package; every example prompt's reference page exists.
- Every local link resolves; no template tokens remain; files use LF line endings.
- The banner and card were rendered and checked at their exact sizes, with this skill's own art, and the banner's whole loop was watched.
- The Sources and license section matches the template exactly.
