import copy
import unittest
from pathlib import PurePosixPath, PureWindowsPath
from support import spec
from drafting import markdown
from drafting.decisions import check
from drafting.render import render
from drafting.storage import Refusal, digest, encoded, loads, relative
from drafting.validation import verify_files


class Verification(unittest.TestCase):
    def setUp(self):
        self.files, _ = render(spec())

    def codes(self, files=None, dispositions=(), name="example-skill"):
        return {e["code"] for e in verify_files(files or self.files, name, dispositions=dispositions)["errors"]}

    def test_valid(self):
        self.assertEqual(self.codes(), set())

    def test_skill_name_rejects_nonportable_identifiers_and_directory_mismatch(self):
        original = self.files["SKILL.md"]
        for name in ("release.deploy", "release_deploy", "release--deploy"):
            with self.subTest(name=name):
                files = dict(self.files)
                files["SKILL.md"] = original.replace(b"name: example-skill\n", f"name: {name}\n".encode())
                self.assertIn("skill_name", self.codes(files, name=name))
        files = dict(self.files)
        files["SKILL.md"] = original.replace(b"name: example-skill\n", b"name: different-skill\n")
        self.assertIn("skill_name", self.codes(files))

    def test_periods_remain_valid_in_ordinary_reference_paths(self):
        files = dict(self.files)
        old = b"references/service-setup.md"
        new = b"references/api.v1/setup.v2.md"
        files[new.decode()] = files.pop(old.decode())
        for path in ("SKILL.md", "references/topics.json"):
            files[path] = files[path].replace(old, new)
        self.assertEqual(self.codes(files), set())

    def test_physical_boundaries(self):
        for count in (99, 100, 101):
            with self.subTest(count=count):
                self.files["references/service-setup.md"] = ("# Setup\n" + "A line.\n" * (count - 1)).encode()
                self.assertEqual("reference_line_limit" in self.codes(), count > 100)

    def test_research_pages_have_no_line_limit(self):
        old, long_page = "references/service-setup.md", ("# Setup\n" + "A line.\n" * 140).encode()
        cases = {"references/research-store.md": True, "references/research/service-setup.md": True, "references/Research-store.md": True,
                 "references/researcher-setup.md": False, "references/market-research.md": False, "references/service-setup.md": False}
        for new, exempt in cases.items():
            with self.subTest(path=new):
                files = {path: data.replace(old.encode(), new.encode()) for path, data in self.files.items() if path != old}
                files[new] = long_page
                report = verify_files(files, "example-skill")
                self.assertEqual("reference_line_limit" in {e["code"] for e in report["errors"]}, not exempt)
                self.assertEqual(report["line_limit_exempt"], [new] if exempt else [])

    def test_product_named_research_keeps_the_line_limit(self):
        long_page = ("# Setup\n" + "A line.\n" * 140).encode()
        cases = {"references/research/setup.md": False, "references/Research/setup.md": False, "references/research/library/setup.md": False,
                 "references/vendor/research/setup.md": False, "references/research/research/setup.md": True,
                 "references/research/research-setup.md": True, "references/service/research/setup.md": True}
        collection = self.files["SKILL.md"].replace(b"metadata:\n", b"metadata:\n  skill-type: collection\n")
        self.assertNotEqual(collection, self.files["SKILL.md"])
        for path, exempt in cases.items():
            with self.subTest(path=path):
                files = {**self.files, "SKILL.md": collection, path: long_page, "references/vendor/research/SKILL.md": b"# Product\n"}
                report = verify_files(files, "example-skill")
                self.assertEqual("reference_line_limit" in {e["code"] for e in report["errors"]}, not exempt)
                self.assertEqual(report["line_limit_exempt"], [path] if exempt else [])

    def test_structure_mutations(self):
        mutations = {
            "unsupported_frontmatter": ("description:", "covers: bad\ndescription:"),
            "quoted_utc_date": ('"2026-10-15"', "2026-10-15"),
            "entrypoint_sections": ("# Context Router", "## Task routes"),
            "source_disclaimer": ("skill's references", "skill's document prose"),
            "trigger_description": ("Use when configuring", "Keywords for configuring"),
        }
        for code, (old, new) in mutations.items():
            with self.subTest(code=code):
                files = dict(self.files)
                self.assertIn(old.encode(), files["SKILL.md"])
                files["SKILL.md"] = files["SKILL.md"].replace(old.encode(), new.encode())
                self.assertIn(code, self.codes(files))

    def test_real_heading_not_fenced_heading(self):
        result = markdown.inspect("# Real\n\n````md\n# Fake\n```py\nx=1\n```\n````\n")
        self.assertEqual([h["title"] for h in result["headings"]], ["Real"])
        self.assertEqual(result["issues"], [])

    def test_fence_and_table_coordinates(self):
        result = markdown.inspect("Preamble.\n\n| API | Type |\n| --- | --- |\n| f | int |\n\n```py\nx = 1\n")
        self.assertIn("table_open", [u["kind"] for u in result["units"]])
        self.assertEqual(result["issues"][0]["code"], "unclosed_fence")
        self.assertEqual(result["units"][0]["start"], 1)

    def test_html_images_fragments_and_literals(self):
        for text, code in [('<img src="absent.png">', "local_link"), ('[jump](service-setup.md#absent)', "missing_fragment"), ('<parameter>hidden</parameter>', "unrendered_component_or_literal")]:
            self.files["references/service-setup.md"] = ("# Setup\n\n" + text + "\n").encode()
            self.assertIn(code, self.codes())
        self.files["references/service-setup.md"] = b'# Setup\n\n`<parameter>`\n\n<a id="target"></a>\n\n[Jump](#target)\n'
        self.assertEqual(self.codes(), set())

    def test_catalog_error_not_silenced(self):
        self.files["references/topics.json"] = b'{"topics": broken}'
        self.assertIn("catalog", self.codes())

    def test_language_selector_refused(self):
        self.files["references/languages.md"] = b"# Reference language selection\n\nEvery page is in English.\n"
        value = loads(self.files["references/topics.json"].decode())
        value["topics"].append({"topic": "Reference Language Selection", "file": "references/languages.md",
                                "summary": "Open when you need a language version of references other than English.",
                                "keywords": ["reference language"]})
        self.files["references/topics.json"] = encoded(value)
        self.assertIn("catalog", self.codes())
        files = dict(self.files)
        files["SKILL.md"] = files["SKILL.md"].replace(
            b"# Context For Open Source", b"# Language Translations\n\n[Reference Language Selection](references/languages.md)\n\n# Context For Open Source")
        self.assertIn("entrypoint_sections", self.codes(files))

    ROUTE_CODES = {"duplicate_route_trigger", "duplicate_route_target"}

    def router(self, *lines):
        """The fixture with its Context Router line replaced by these lines, plus two more reference pages."""
        files = dict(self.files)
        for name in ("service-api", "service-auth"):
            files[f"references/{name}.md"] = f"# {name}\n\nContent about {name}.\n".encode()
        old = b"- Open when configuring the example service. [Service setup](references/service-setup.md).\n"
        self.assertIn(old, files["SKILL.md"])
        files["SKILL.md"] = files["SKILL.md"].replace(old, "".join(line + "\n" for line in lines).encode())
        return files

    def route_codes(self, *lines):
        """Route codes after replacing the fixture's Context Router lines with these lines."""
        return self.codes(self.router(*lines)) & self.ROUTE_CODES

    RENDERING_KINDS = {"before the list marker": "anchors", "continues the previous line": "joins",
                       "next line's text": "continued"}

    def rendering(self, files):
        """The route_line_rendering kinds reported for these files."""
        details = [e["detail"] for e in verify_files(files, "example-skill")["errors"] if e["code"] == "route_line_rendering"]
        return {kind for detail in details for text, kind in self.RENDERING_KINDS.items() if text in detail}

    def test_route_lines_render_on_their_own_line(self):
        setup = "[Service setup](references/service-setup.md)"
        api = "[Service API](references/service-api.md)"
        failing = {
            "anchors before the list marker": ({"anchors"}, (
                f'<a id="setup"></a> - {setup} - Open when configuring the example service.',)),
            "anchored routes with section names between them": ({"anchors", "continued"}, (
                f'<a id="setup"></a> - [Open when reading Service setup](references/service-setup.md).',
                "Setup Steps; Setup Errors",
                f'<a id="api"></a> - [Open when reading Service API](references/service-api.md).')),
            "plain route lines without a blank line": ({"continued", "joins"}, (
                f"Open when configuring the example service. {setup}.",
                f"Open when calling the example API. {api}.")),
            "text line under a route item": ({"continued"}, (
                f"- Open when configuring the example service. {setup}.",
                "Setup Steps; Setup Errors")),
            "indented text under a route item": ({"continued"}, (
                f"- Open when configuring the example service. {setup}.",
                "  Setup Steps; Setup Errors")),
            "route after paragraph text": ({"joins"}, (
                "Choose a page.",
                f"Open when configuring the example service. {setup}.")),
            "route after an item without a marker": ({"continued", "joins"}, (
                f"- Open when configuring the example service. {setup}.",
                f"Open when calling the example API. {api}.")),
            "ordered item other than 1 after paragraph text": ({"joins"}, (
                "Choose a page:",
                f"2. Open when calling the example API. {api}.")),
            "anchor line between text and a route": ({"joins"}, (
                "Choose a page.",
                '<a id="setup"></a>',
                f"Open when configuring the example service. {setup}.")),
        }
        for name, (expected, lines) in failing.items():
            with self.subTest(name):
                self.assertEqual(self.rendering(self.router(*lines)), expected)
        passing = {
            "list items": (
                f"- Open when configuring the example service. {setup}.",
                f"- Open when calling the example API. {api}."),
            "anchors after the list marker": (
                f'- <a id="setup"></a> {setup} - Open when configuring the example service.',),
            "nested section links under one route": (
                f"- {setup} - Open when installing or troubleshooting the example service.",
                '  - <a id="install"></a> [Install](references/service-setup.md#install)',
                '  - <a id="errors"></a> [Errors](references/service-setup.md#errors)',
                f"- {api} - Open when calling the example API."),
            "blank-separated paragraphs": (
                f"Open when configuring the example service. {setup}.",
                "",
                f"Open when calling the example API. {api}."),
            "table rows": (
                "| Route | Page |",
                "| --- | --- |",
                f"| Open when configuring the example service. | {setup} |",
                f"| Open when calling the example API. | {api} |"),
            "route under a heading": (
                "## Setup",
                f"Open when configuring the example service. {setup}."),
            "anchor lines around a route item": (
                '<a id="setup"></a>',
                f"- Open when configuring the example service. {setup}.",
                '<a id="after-setup"></a>'),
            "ordered items": (
                f"1. Open when configuring the example service. {setup}.",
                f"2. Open when calling the example API. {api}."),
        }
        for name, lines in passing.items():
            with self.subTest(name):
                self.assertEqual(self.rendering(self.router(*lines)), set())
        run = f"<a id=\"x\"></a> - [Open when reading Service setup](service-setup.md).\nSetup Steps\n"
        self.files["references/service-setup.md"] += ("\n```markdown\n" + run * 2 + "```\n").encode()
        self.assertEqual(self.rendering(self.files), set())

    def test_repeated_section_links_get_nesting_advice(self):
        def target_detail(*lines):
            return [e["detail"] for e in verify_files(self.router(*lines), "example-skill")["errors"]
                    if e["code"] == "duplicate_route_target"]
        sections = target_detail(
            "- Open when installing the service. [Install](references/service-setup.md#install).",
            "- Open when troubleshooting the service. [Errors](references/service-setup.md#errors).")
        self.assertEqual(len(sections), 1)
        self.assertIn("nested item", sections[0])
        pages = target_detail(
            "- Open when installing the service. [Install](references/service-setup.md).",
            "- Open when troubleshooting the service. [Errors](references/service-setup.md).")
        self.assertEqual(len(pages), 1)
        self.assertNotIn("nested item", pages[0])

    def test_route_lines_need_their_own_trigger_and_target(self):
        cases = {
            "page and folder index with one trigger": ({"duplicate_route_trigger"}, (
                "- Open when looking up Service setup in Example. [Service setup](references/service-setup.md).",
                "- Open when looking up Service setup in Example. [Service setup references](references/service-api.md).")),
            "same trigger without a period": ({"duplicate_route_trigger"}, (
                "- Open when looking up Service setup in Example [Service setup](references/service-setup.md).",
                "- Open when looking up Service setup in Example [Service setup references](references/service-api.md).")),
            "one file from two triggers through anchors": ({"duplicate_route_target"}, (
                "- Open when configuring the service. [Setup](references/service-setup.md#install).",
                "- Open when troubleshooting the service. [Setup](references/service-setup.md#errors).")),
            "repeated line behind anchor tags": (self.ROUTE_CODES, (
                '<a id="first"></a> - [Open when reading Service setup](references/service-setup.md).',
                '<a id="second"></a> - [Open when reading Service setup](references/service-setup.md).')),
            "link before its trigger": (self.ROUTE_CODES, (
                "[Setup](references/service-setup.md#a) - Open when you need guidance on Setup in Example.",
                "[Setup](references/service-setup.md#b) - Open when you need guidance on Setup in Example.")),
        }
        for name, (expected, lines) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.route_codes(*lines), expected)

    def test_route_check_continues_after_index_pages(self):
        self.files["references/area/INDEX.md"] = (
            b"# Area\n\n- Open when configuring the area. [Service setup](../service-setup.md).\n"
            b"- Open when reading the later notes. [Later notes](../later.md).\n")
        self.files["references/later.md"] = (
            b"# Later\n\n- Open when reading later notes. [Service setup](service-setup.md).\n"
            b"- Open when reading later notes. [Area](area/INDEX.md).\n")
        self.assertIn("duplicate_route_trigger", self.codes())

    def test_distinct_routes_are_not_repeats(self):
        cases = {
            "link completes each sentence": (
                "- Open when checking [Service setup](references/service-setup.md).",
                "- Open when checking [Service API](references/service-api.md)."),
            "C and C++ stay distinct": (
                "- Open when writing extension functions in C. [C functions](references/service-api.md).",
                "- Open when writing extension functions in C++. [C++ functions](references/service-auth.md)."),
            "options that differ only by case": (
                "- Open when checking -b. [Bytes warnings](references/service-api.md).",
                "- Open when checking -B. [No bytecode files](references/service-auth.md)."),
            "one line with two links": (
                "- Open when configuring the service; select the [setup](references/service-setup.md) or [API](references/service-api.md).",),
            "page and folder index with their own triggers": (
                "- Open when configuring the service for the first time. [Service setup](references/service-setup.md).",
                "- Open when choosing among API authentication and rate-limit topics. [Service API](references/service-api.md)."),
        }
        for name, lines in cases.items():
            with self.subTest(name):
                self.assertEqual(self.route_codes(*lines), set())
        repeated = "- Open when configuring the example service. [Service setup](service-setup.md).\n"
        self.files["references/service-setup.md"] += ("\n```markdown\n" + repeated * 2 + "```\n").encode()
        self.assertEqual(self.codes() & self.ROUTE_CODES, set())

    def test_catalog_entries_need_their_own_trigger_and_target(self):
        self.files["references/service-api.md"] = b"# Service API\n\nContent.\n"
        base = loads(self.files["references/topics.json"].decode())
        entry = {"topic": "Service API", "keywords": ["service api"]}
        cases = {
            "duplicate_route_trigger": dict(entry, summary=base["topics"][0]["summary"], file="references/service-api.md"),
            "duplicate_route_target": dict(entry, summary="Open when calling the example API.", file="references/service-setup.md"),
        }
        for code, added in cases.items():
            with self.subTest(code):
                value = copy.deepcopy(base)
                value["topics"].insert(1, added)
                self.files["references/topics.json"] = encoded(value)
                self.assertEqual(self.codes() & self.ROUTE_CODES, {code})
        value = copy.deepcopy(base)
        value["topics"].insert(1, dict(entry, summary="Open when calling the example API.", file="references/service-api.md"))
        self.files["references/topics.json"] = encoded(value)
        self.assertEqual(self.codes() & self.ROUTE_CODES, set())

    def test_paths_and_empty_templates(self):
        self.files["references/messages/messages/read.md"] = b"# Read\n\nContent.\n"
        self.files["references/api/assets/.gitkeep"] = b""
        self.files["references/read-3efac31f7f.md"] = b"# Read\n\nContent.\n"
        self.assertTrue({"repeated_ancestor", "misplaced_empty_template", "suspect_ordinal_or_hash_name", "unreachable_reference"} <= self.codes())

    def test_trailing_numbers_only_for_approved_code_numbers(self):
        cases = {"references/http-error-404.md": False, "references/status-429.md": False,
                 "references/channel-one.md": False, "references/2023-january.md": False,
                 "references/python-3-10-porting.md": False, "references/channel-1.md": True,
                 "references/server-release-2023-01.md": True, "references/python-3-10.md": True,
                 "references/status-306.md": True, "references/build-4040.md": True,
                 "references/read-part2.md": True, "references/read-12345678.md": True}
        for path, flagged in cases.items():
            with self.subTest(path=path):
                files = dict(self.files)
                files[path] = b"# Page\n\nContent.\n"
                errors = verify_files(files, "example-skill")["errors"]
                self.assertEqual(any(e["path"] == path and e["code"] == "suspect_ordinal_or_hash_name" for e in errors), flagged)

    def test_context_outside_root_references(self):
        self.files["scripting-api/references/commands.md"] = b"# Commands\n\nContent.\n"
        self.assertIn("unrecognized_root_folder", self.codes())

    def test_repository_files_folder(self):
        self.files[".github/CONTRIBUTING.md"] = b"# Contributing\n\nOpen an issue first.\n"
        self.files[".github/readme-banner.svg"] = b'<svg xmlns="http://www.w3.org/2000/svg"/>\n'
        self.assertNotIn("unrecognized_root_folder", self.codes())
        self.files["github/CONTRIBUTING.md"] = b"# Contributing\n\nOpen an issue first.\n"
        self.assertIn("unrecognized_root_folder", self.codes())

    def test_unsafe_paths(self):
        # Construct synthetic absolute inputs; no local machine path is embedded.
        posix = PurePosixPath("/") / "rejected-fixture"
        windows = PureWindowsPath("Z:", "/") / "rejected-fixture"
        self.assertTrue(posix.is_absolute() and windows.is_absolute())
        for path in ("../escape", posix.as_posix(), windows.as_posix(), "a\\b", "a/../b", "NUL", ".GIT/config", "."):
            with self.subTest(path=path), self.assertRaises(ValueError):
                relative(path)

    def test_directory_case_and_file_collisions(self):
        self.files["references/API/one.md"] = b"# One\n\nContent.\n"
        self.files["references/api/two.md"] = b"# Two\n\nContent.\n"
        self.files["references/api"] = b"collision"
        self.assertTrue({"directory_case_collision", "file_directory_collision"} <= self.codes())

    def test_description_limit(self):
        import yaml
        from drafting.format import frontmatter
        original = self.files["SKILL.md"].decode()
        data, body = frontmatter(original)
        for length in (1023, 1024):
            data["description"] = "Use " + "x" * (length - 4)
            self.files["SKILL.md"] = ("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body).encode()
            self.assertEqual("trigger_description" in self.codes(), length == 1024)

    def test_schema_rejects_unknown_inputs(self):
        value = spec(); value["magical_autosplit"] = True
        with self.assertRaisesRegex(ValueError, "Invalid render input"):
            render(value)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            loads('{"a":1,"a":2}')

    def test_contextual_disposition_is_hash_bound(self):
        path = "references/service-setup.md"
        self.files[path] = b"# Setup\n\n<widget>Subject example.</widget>\n"
        entry = {"path": path, "code": "unrendered_component_or_literal", "sha256": digest(self.files[path]), "reason": "Intended custom HTML fixture, renderer requirement reviewed."}
        self.assertEqual(self.codes(dispositions=[entry]), set())
        entry["sha256"] = "bad"
        with self.assertRaises(ValueError):
            self.codes(dispositions=[entry])

    def test_code_preservation_and_ranges(self):
        old = {"references/example.md": b"Prerequisite.\n\n```python\nimport os\nprint(os.name)\n```\n"}
        new = {"references/example.md": old["references/example.md"].replace(b"import os\n", b"")}
        from support import decisions
        record = decisions(old, new)
        with self.assertRaisesRegex(ValueError, "Protected"):
            check(old, new, record, {})
        record["sources"]["references/example.md"]["reviewed_ranges"] = [[3, 6]]
        with self.assertRaisesRegex(ValueError, "coverage"):
            check(old, new, record, {})

    def test_repair_requires_evidence(self):
        from support import decisions
        old = {"api.md": b"```py\nobj.wrong()\n```\n"}
        new = {"api.md": b"```py\nobj.correct()\n```\n"}
        record = decisions(old, new)
        record["sources"]["api.md"].update(code="repair", evidence=["source.txt"], behavior_check="Mock checks exact method; native application not run.")
        with self.assertRaisesRegex(ValueError, "captured evidence"):
            check(old, new, record, {})
        check(old, new, record, {"source.txt": b"Exact API contract evidence."})

    def test_multi_product(self):
        value = spec()
        product = copy.deepcopy(spec("product-one")["skills"][0])
        value["skills"][0]["frontmatter"]["metadata"]["skill-type"] = "collection"
        product["root"] = "references/product-one"
        value["skills"].append(product)
        value["skills"][0]["products"] = [{"root": "references/product-one", "label": "Product one", "summary": "Open when using product one."}]
        files, roots = render(value)
        self.assertTrue(verify_files(files, "example-skill", roots)["passed"])

    def test_oversized_unit_refused(self):
        with self.assertRaisesRegex(ValueError, "reference_line_limit"):
            render(spec(content="```text\n" + "complete example line\n" * 140 + "```"))
