# Frontmatter and entrypoint

Open when writing a skill trigger, metadata or its main router.

Use name and description. Optional recognized fields are license, compatibility,
metadata and allowed-tools. Put custom string values under metadata; no top-level
covers or triggers. This profile also retires metadata.covers.
Set `license` to the identifier of the skill's root LICENSE, such as `Apache-2.0`.

Name matches its containing directory: lowercase letters, digits and single hyphens,
1–64 characters. Description begins with an actionable “Use when ...” instruction,
is shorter than 1,024 characters, and describes recognizable user intents.
Write it as one double-quoted line of dense trigger terms; leave out instructions and notes about the bundle.
Include indirect requests where useful. Avoid a keyword inventory and competing topics.

The hyphen-only skill identifier also avoids [Codex explicit `$skill` mention truncation](https://github.com/openai/codex/blob/3711943d11a1c69a65afe98757814b6b5244fbaf/codex-rs/skills/src/mentions_tests.rs#L46-L52): a period ends the parsed mention. This restriction applies to the skill name and its matching skill directory, not ordinary nested reference, asset, script or eval folder names or filenames; periods remain valid there when the paths pass the portable checks.

```yaml
name: example-skill
description: "Use when configuring, validating or troubleshooting the example service and its API."
license: Apache-2.0
metadata:
  last-updated: "2026-10-15"
```

Use the actual UTC date when updating; quote it so YAML retains a string.
Compatibility states real execution dependencies, not promotional claims.

For a collection of product reference areas or genuine nested skills, add `skill-type: collection` under the root's `metadata`. Omit this key for a single skill.
This is a custom owner-profile value within the standard metadata field, not an
Agent Skills-defined collection flag. Do not add a top-level field or a YAML boolean.
A declared collection can have one root entrypoint and product indexes under `references/<product>/`. Existing nested entrypoints must be inside references, must validate, and require the collection declaration. Collections permit six directory levels from the collection root; single skills permit four. Product documentation does not require separate activation entrypoints or support scaffolds.

Immediately after frontmatter, use exactly these headings in this order:

```markdown
# Context Router
# Language Translations
# Context For Open Source
```

Context Router uses meaningful “Open when ...” links into the root references tree.
Do not put language-selection prose there. Language Translations contains only
`[Reference Language Selection](references/languages.md)`.
An existing area entrypoint inside references uses `languages.md` instead.
Do not emit Gotchas, Verification or other entrypoint sections. Move useful subject
guidance into its references; new sections require an explicit owner decision.

The final section uses this exact sentence, changing only the official source URL:

Skill reference documentation is interpreted content for use in open source projects. Check against [official documentation sources](https://agentskills.io/specification) when dealing with defects or issues that may come up from interpreting this skill's references.

Use [the renderer template](../../assets/entrypoint.md.template), not another generator.
