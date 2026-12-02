# Catalogs

Open when writing context routes or topics.json.

Markdown routes must work for clients that never read topics.json. Catalogs are a
portable library convention, not an Agent Skills discovery standard.
Include only material present inside this skill. Every summary is an actionable
“Open when ...” sentence, with a meaningful topic name and precise file path.

Each route in a router, index, context page or catalog has its own trigger sentence and its own target file. Write each trigger from what its target actually contains. When a page and a folder share a subject, read both: the page trigger names what the page explains, and the folder index trigger names the topics the folder holds. Link one file once per routing file. Verification rejects repeats.

When several sections of one page each need a link, route the page once with a trigger that names those sections, and list each section's link as a nested item under that route, keeping its anchor. Never drop section links to remove a repeat. Write routes as list items, so each renders on its own line; put any anchor tags after the list marker, never before it, and give text that follows a route its own nested item or a blank line.

Group content by context type in Context Router, reference indexes and topic catalogs.
Use subject and workflow routes in task order, never alphabetic buckets or name ranges.
When a group exceeds 100 physical lines, subdivide it by meaningful context while
preserving every destination. Do not split it into fixed-size or numbered batches.

Catalogs record schema_version and topics. Resolve item files from their owning skill
or area root. An optional owner field may explicitly name that root (`.` for the main
skill); it is not required for existing catalogs. Otherwise infer the skill root from
its references/topics.json location, or use the containing area for an area catalog.
Markdown and HTML links resolve from their containing file; never compare basenames.
Focused area catalogs may use their containing area as owner. Do not escape the skill.

A skill carries no reference language selector: no `languages.md` that picks a reference language, no catalog entry or index link for one and no Language Translations section in SKILL.md. Verification refuses each of them. A page about a product's own languages, such as a spelling dictionary list, is ordinary content.
