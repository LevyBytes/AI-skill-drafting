"""Routing defects use neutral generated skills and real audit entry points."""
import unittest
import json
from support import spec, workspace
from drafting.quality import audit
from drafting.render import render
from drafting.storage import write_tree
from drafting.quality_routes import collect, identifier_index, inspect_routes, report_mangled

CONTENT = "Set the retry limit before starting workers. Restart each worker after changing the limit. Inspect the log to confirm the new setting.\n"


def check(extra):
    files, _ = render(spec(content=CONTENT))
    files.update({p: text.encode() for p, text in extra.items()})
    root = workspace() / "example-skill"
    write_tree(root, files)
    output = root.parent / "quality.json"
    report = audit(root, output, samples=100)
    return {**report, "all_findings": json.loads(output.read_text("utf-8"))["all_findings"]}


def paths(report, code):
    return {s["path"] for s in report["samples"].get(code, [])}


class TopologyTests(unittest.TestCase):
    def test_all_rendered_routes_preserve_positions_and_exclude_code_examples(self):
        source = ("# Routes\n\n- Open when checking [Limits](limits.md) and [Workers](workers.md).\n\n"
                  "Read this first:\n[Worker reference][worker].\n\n[worker]: workers.md\n\n"
                  "> ```text\n> [Not a route](limits.md)\n> ```\n\n"
                  "    [Also code](limits.md)\n\n"
                  "| Topic | Open when | Read |\n| --- | --- | --- |\n"
                  "| Limit | Open when setting limits. | [Limits](limits.md) |\n")
        routes = collect({"index.md": source}, {"index.md", "limits.md", "workers.md"}, ["index.md"])
        self.assertEqual([(r["line"], r["target"]) for r in routes],
                         [(3, "limits.md"), (3, "workers.md"), (6, "workers.md"), (18, "limits.md")])
        self.assertEqual(routes[-1]["trigger"], "Open when setting limits.")

    def test_non_dead_reasons_do_not_create_junk_routes(self):
        route = {"source": "index.md", "line": 1, "trigger": "Open when checking scope.",
                 "text": "Scope", "target": "scope.md"}
        found = []
        for reason in ("stub_page", "micro_page", "resource_only_page"):
            inspect_routes([route], {"scope.md": reason}, ({}, {}, {}),
                           lambda code, path, detail=None, confidence=None: found.append(code))
        self.assertNotIn("route_to_junk", found)

    def test_catalog_ordinals_are_not_reported_as_physical_lines(self):
        report = check({
            "references/short.md": "# Empty overview\n",
            "references/extra.json": '{\n "topics": [\n {"topic":"Overview","summary":"Open when reviewing options.","file":"references/short.md"}\n ]\n}\n',
            "references/short-index.md": "# Options\n\n- Open when reviewing options. [Overview](short.md).\n",
        })
        found = [f for f in report["all_findings"] if f["code"] == "route_to_junk"]
        catalog = next(f for f in found if f["path"] == "references/extra.json")
        self.assertEqual(catalog["detail"]["topic_index"], 1)
        self.assertNotIn("line", catalog["detail"])
        page = next(f for f in found if f["path"] == "references/short-index.md")
        self.assertEqual(page["detail"]["line"], 3)
        self.assertNotIn("topic_index", page["detail"])

    def test_empty_markdown_basename_is_reported_without_rejecting_named_dotfiles(self):
        report = check({"references/.md": "# Worker contract\n\n" + CONTENT,
                        "references/.setup.md": "# Setup contract\n\n" + CONTENT})
        self.assertEqual(paths(report, "empty_reference_name"), {"references/.md"})

    def test_bare_route_items_count_but_parent_backlinks_do_not(self):
        report = check({
            "references/wrapper.md": "# Wrapper\n\nExample setup and source:\n\n- [Worker setup](service-setup.md)\n",
            "references/branch.md": "# Branch\n\n- Open when configuring workers. [Setup](service-setup.md).\n- Open when inspecting logs. [Logs](logs.md).\n\n[Parent](../SKILL.md)\n",
            "references/logs.md": "# Logs\n\n" + CONTENT,
        })
        routed = {f["path"]: f for f in report["all_findings"] if f["code"] == "pass_through_router"}
        self.assertEqual(routed["references/wrapper.md"]["detail"]["routes"], 1)
        self.assertEqual(routed["references/branch.md"]["detail"]["routes"], 2)

    def test_fully_spaced_identifier_words_are_review_only(self):
        index = identifier_index({"guide.md": "Use `QUEUE_RetryPolicyLimit`."}, ["guide.md"])
        found = []
        add = lambda code, path, detail=None, confidence=None: found.append((code, confidence))
        report_mangled(add, "index.md", "Queue retry policy limit", index, {})
        self.assertIn(("mangled_identifier", "review"), found)
        found.clear()
        report_mangled(add, "index.md", "Queue retrypolicylimit", index, {})
        self.assertIn(("mangled_identifier", "likely"), found)
        found.clear()
        report_mangled(add, "index.md", "QUEUE_RetryPolicyLimit", index, {})
        self.assertEqual(found, [])

    def test_shared_destinations_preserve_different_route_purposes(self):
        first = {"source": "index.md", "line": 1, "trigger": "Open when configuring retries.",
                 "text": "Settings", "target": "settings.md"}
        second = {**first, "line": 2, "trigger": "Open when inspecting worker ports."}
        found = []
        add = lambda code, path, detail=None, confidence=None: found.append((code, confidence))
        inspect_routes([first, second], {}, ({}, {}, {}), add)
        self.assertIn(("duplicate_route", "review"), found)
        found.clear()
        inspect_routes([first, first], {}, ({}, {}, {}), add)
        self.assertIn(("duplicate_route", None), found)

    def test_linked_catalog_duplicates_but_distinct_catalog_does_not(self):
        report = check({
            "references/context-service-service.md": "# Service\n\nOpen when selecting a reference: [Catalog](same.json).\n\n- Open when configuring retries. [Setup](service-setup.md).\n",
            "references/same.json": '{"topics":[{"topic":"Setup","summary":"Open when configuring retries.","file":"references/service-setup.md"}]}',
            "references/context-service-logging.md": "# Logging\n\nOpen when selecting a reference: [Catalog](different.json).\n\n- Open when configuring retries. [Setup](service-setup.md).\n",
            "references/different.json": '{"topics":[{"topic":"Extra","summary":"Open when reading logs.","file":"references/extra.md"}]}',
            "references/extra.md": "# Log output\n\n" + CONTENT,
        })
        self.assertEqual(paths(report, "catalog_repeats_router"), {"references/same.json"})
        self.assertEqual(paths(report, "doubled_router_name"), {"references/context-service-service.md"})

    def test_chains_and_cycles_are_bounded_and_branching_is_preserved(self):
        report = check({
            "references/first.md": "# First\n\n- Open when configuring retries. [Second](second.md).\n",
            "references/second.md": "# Second\n\n- Open when configuring retries. [Setup](service-setup.md).\n",
            "references/cycle-left.md": "# Left\n\n- Open when configuring retries. [Right](cycle-right.md).\n",
            "references/cycle-right.md": "# Right\n\n- Open when configuring retries. [Left](cycle-left.md).\n",
            "references/branch.md": "# Branch\n\n- Open when configuring retries. [First](first.md).\n- Open when reviewing worker logs. [Setup](service-setup.md).\n",
        })
        self.assertEqual(paths(report, "pass_through_chain"),
                         {"references/first.md", "references/cycle-left.md", "references/cycle-right.md"})

    def test_filename_uses_exact_identifier_evidence_and_preserves_literal_names(self):
        report = check({
            "references/commandqueuesaveretrylimit.md": "# COMMAND_QUEUE_SAVERETRYLIMIT\n\nSet `COMMAND_QUEUE_SAVERETRYLIMIT` before starting workers.\n",
            "references/command-queue-save-retry-limit.md": "# Retry limits\n\n" + CONTENT,
            "references/literalqueuesaveretrylimit.md": "# Literal\n\nUse `literalqueuesaveretrylimit` alongside `LITERAL_QUEUE_SAVERETRYLIMIT`.\n",
            "references/startqueuesaveretrylimit.md": "# Getting started\n\n" + CONTENT,
            "references/unrelated.md": "# Unrelated identifier\n\nUse `START_QUEUE_SAVERETRYLIMIT` before starting a worker.\n",
        })
        self.assertEqual(paths(report, "squashed_identifier_filename"),
                         {"references/commandqueuesaveretrylimit.md"})

    def test_router_glued_code_preserves_placeholder_and_spaced_code(self):
        report = check({
            "references/routers.md": "# Worker`QueueClient`\n\n- Open when configuring retries. [Setup](service-setup.md).\n",
            "references/valid.md": "# Worker `QueueClient`\n\nUse config`<version>` for the selected release.\n\n- Open when configuring retries. [Setup](service-setup.md).\n",
        })
        self.assertEqual(paths(report, "glued_code"), {"references/routers.md"})

    def test_clean_renderer_remains_unflagged(self):
        self.assertEqual(check({})["findings"], {})
