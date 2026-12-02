# Organization and naming

Open when grouping source material, choosing paths or repairing misleading names.

Inspect actual content across the whole root before grouping it. Source navigation,
download buckets, filenames and matching prefixes are evidence, not the final taxonomy.
Group content by context type, using its actual subject, API ownership and workflow.
Order groups and their routes by the task and its dependencies, never alphabetically.
Do not use first-letter buckets, lexical ranges or arbitrary entry counts as categories.
For example, group a product's references into setup, everyday tasks, automation and
troubleshooting workflows, not A-C or names beginning with a letter.
Keep guide and API material discoverable together while distinguishing their purpose.
Preserve exact API owners, case, versions, signatures, parameters and return contracts.

Classify an API by its own behavior and definition. Shared inherited properties and
boilerplate do not determine its subject: a date-formatting helper belongs with
text formatting, not database access merely because both expose the same base methods.
Review ambiguous assignments individually. Repair discovered context defects and
check related routes for the same mistake before accepting the staged skill.

Put context areas inside the main references tree with documents directly in each area.
Use `references/api-reference/example.md`, never
`references/api-reference/references/example.md`.
Do not turn an area such as scripting-api into a separate product because it has a router.

The main root has references, assets, scripts and evals, plus an optional `.github/` for repository files such as the README banner and contribution guide. Empty template folders use `.gitkeep` only at the main root. A collection groups product documentation at `references/<product>/`, with topic files directly beneath each product area and an `INDEX.md` for its routes. Product areas do not need separate skill entrypoints or repeated support scaffolds. Useful product resources belong in shared purpose folders such as `assets/<product>/`, `scripts/<product>/` and `evals/<product>/`. Preserve populated support files during reorganization.

Repair organization before flattening. Check every ancestor, including separated,
case-varied and singular/plural repeats. `references/reference`, `orders/order`,
`handlers/handler` and `references/topics/reference` are redundant nesting too.
Use the actual subject to name an area, such as `references/language` for a programming
language's definition. Preserve distinct API class ownership when reorganizing classes.
If a redundant layer remains after organization, combine it while preserving contents.
If names collide, compare both contents, preserve distinct subjects and update indexes.
Never overwrite the destination or append a hash/counter to avoid the decision.

Name every file for its actual content after splitting. No arbitrary word-count limit.
Prefer `client-to-server-message-lifecycle.md` and
`server-to-client-message-lifecycle.md` over two direction folders hiding the same vague name.
Use categories when many related topics warrant a shared folder, without repeating
unnecessary words in every descendant path.

Apply the owner profile to every shipped file and folder, including references,
catalogs, binaries, scripts and empty directories. These are local authoring limits,
not additional Agent Skills frontmatter fields or interchange requirements.

| Measurement | Target | Hard limit |
| --- | --- | --- |
| Filename, including extension | 48 characters | 64 characters |
| Each folder name | 48 characters | 64 characters |
| Complete repository-relative file path | 100 characters | 160 characters |
| Directory levels for a single skill | 4 | 4 |
| Directory levels for a declared skill collection | 4 | 6 |

Count Unicode code points and one slash per path separator. Measure from the whole
collection root, including product folders; a product entrypoint does not reset the
path budget. Exclude the temporary staging parent from this measurement.
A collection declares string metadata `skill-type: collection` in its root frontmatter; omit it for a single skill. This declaration selects the six-level allowance whether the collection has product reference areas or genuine nested skills. Existing nested `SKILL.md` files must live under references and pass entrypoint validation. A malformed member still fails verification without changing the declared collection's depth profile. Do not create artificial subskills to obtain extra depth.
Targets guide choices; only exceeding a hard limit fails verification.
Shorten redundant ancestor wording after reading the subject. Do not truncate names,
append counters, raise limits or require Git long-path mode to hide a failing path.
Check the intended installation prefix separately for host-specific absolute limits.

Use `form-submission-actions.md` and `report-scheduling-actions.md` when those are distinct owners. A file name ends in a word or in an approved code number, an HTTP status code such as `http-error-401.md`; verify flags any other trailing number. Write a member's or counter's number as words, as `channel-one.md` for `channel_1` and `us-east-one.md` for `us-east-1`; write a date year first with the month's name and the day as an ordinal word, as `2023-january.md` and `2021-october-twentieth.md`; place a version, build or product year before the word it qualifies, as `python-3-10-porting.md`. Never drop a genuine number from the name.

Record every path mapping. Update Markdown, HTML, fragments, catalogs, images and
cross-product routes. Passing link checks does not establish correct subject ownership.
