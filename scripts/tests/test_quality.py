"""Deterministic junk detection on disposable skills; meaning still needs a separate review."""
import json
import os
import subprocess
import sys
import unittest
from collections import defaultdict
from support import PACKAGE, spec, workspace
from drafting.quality import audit
from drafting.render import render
from drafting.storage import write_tree

SHARED = ("Configure the example service before calling its API. Set the endpoint, the account token and the "
          "retry limit in the service settings file, then restart the service so every worker reads them.")
CONTENT = SHARED + ("\n\nCheck the service log after the restart. A healthy start lists each worker with its port "
                    "and the settings file it loaded, and a rejected value names the setting that failed.\n")
DASH, LOST, DOT = chr(0x2014), chr(0xfffd), chr(0xb7)
ROUTE = "- Open when looking up {0} in the example service. [{0}]({1}).\n"


def junk_skill():
    files, _ = render(spec(content=CONTENT))
    pages = {
        "references/examples.md": "# Examples\n\nSearch Last updated on Aug 29, 2024\n",
        "references/examples/a-loop.md": (
            "# A loop\n\n" + SHARED + "\n\nRepeat the call with `QUEUE_RetryPolicyLimit` " + DASH + " the limit stops it.\n\n"
            "```python\n# Configure the queueclient.auto_retry = False\nclient.submit_job()\n```\n\n```\n```\n"),
        "references/examples/b-download-sample.md": (
            "# B download sample\n\nDownload\n\nGet file Grab this file and follow the examples that come next.\n"),
        "references/examples/c-more-resources.md": (
            "# C more resources\n\nShare ideas with other users.\n\n### More like this\n\n- Getting started\n- Settings\n"),
        "references/examples/d-redirect.md": "# D redirect\n\nFor details, see [A loop](a-loop.md).\n",
        "references/examples/e-layer-s-position.md": "# E layer s position\n\nMove the layer.\n",
        "references/examples/example-wiggle.md": "# Example wiggle\n\nShake the layer slightly.\n",
        "references/examples/g-empty.md": "# Empty\n",
        "references/examples/h-limit.md": "# h_limit: h_limit\n\n*property *h_limit\n\nSets the " + LOST + "fast" + LOST + " limit.\n",
        "references/examples/i-view-and-modes.md": (
            "# View And Modes\n\nOpen when you need guidance on View And Modes in the example service.\n\n"
            "Context: [Examples](index.md).\n\n## 3.2 Classic view\n\n### 3.2 Classic View\n\n"
            "The ring marks the target value, and the marker sits inside it when the reading is steady. "
            "A high reading pushes the marker right.\n\nPanel in Target Mode.\n\n"
            "The panel shown with audio.The panel shown with a meter.\n\n# Panel modes\n\n"
            "[Previous](h-limit.md) | [Next](a-loop.md)\n"),
        "references/examples/k-queue.md": "# Queue retrypolicylimit\n\n" + SHARED + "\n",
        "references/notes/only.md": "# Only\n\n" + SHARED + "\n",
        "references/overview.md": "# Overview\n\n- Open when you need worked service examples. [Examples](examples/index.md).\n",
    }
    titles = [("A loop", "a-loop.md"), ("B download sample", "b-download-sample.md"),
              ("C more resources", "c-more-resources.md"), ("D redirect", "d-redirect.md"),
              ("E layer s position", "e-layer-s-position.md"), ("Example wiggle", "example-wiggle.md")]
    index = "# Examples\n\n" + "".join(ROUTE.format(t, f) for t, f in titles)
    index += "- Open when looking up A loop in the example service. [Examples](../examples.md).\n"
    index += "- Open when tuning how often failed calls repeat. [Queue retry policy limit](a-loop.md).\n"
    pages["references/examples/index.md"] = index
    files.update({k: v.encode() for k, v in pages.items()})
    root = workspace() / "example-skill"
    write_tree(root, files)
    return root


class Quality(unittest.TestCase):
    def test_clean_skill_has_no_findings(self):
        files, _ = render(spec(content=CONTENT))
        root = workspace() / "example-skill"
        write_tree(root, files)
        report = audit(root)
        self.assertTrue(report["passed"])
        self.assertEqual(report["findings"], {})
        self.assertEqual(report["pages"]["dead_ends"], 0)

    def test_every_pipeline_step_is_detected(self):
        report = audit(junk_skill(), samples=50)
        expected = {"site_chrome", "unlinked_related_list", "empty_code_block", "promised_link_missing",
                    "source_navigation", "comment_contains_code", "chrome_only_page", "heading_only_page",
                    "redirect_page", "stub_page", "single_page_folder", "fragmented_folder", "em_dash",
                    "repeated_paragraph", "slug_contraction", "name_repeats_folder", "route_to_junk",
                    "duplicate_trigger", "trigger_restates_title", "pass_through_router", "mangled_identifier",
                    "alphabetical_routes", "micro_page", "duplicated_title", "encoding_damage", "broken_markup",
                    "caption_residue", "glued_sentences", "section_numbers", "duplicate_heading", "slug_title",
                    "trigger_in_content", "duplicate_route", "multiple_titles", "navigation_footer"}
        self.assertEqual(expected - set(report["findings"]), set())
        self.assertFalse(report["passed"])
        self.assertEqual(set(report["by_step"]), {"extraction", "splitting", "rewording", "naming", "routing"})
        junk = {s["detail"]["target"] for s in report["samples"]["route_to_junk"]}
        self.assertIn("references/examples.md", junk)
        mangled = {s["path"]: s["detail"] for s in report["samples"]["mangled_identifier"]}
        self.assertEqual(mangled["references/examples/index.md"]["identifier"], "QUEUE_RetryPolicyLimit")
        self.assertEqual(mangled["references/examples/k-queue.md"]["text"], "queue retrypolicylimit")
        self.assertNotIn("references/examples/h-limit.md", junk)

    def test_chrome_page_beside_its_content_folder_is_reported(self):
        report = audit(junk_skill(), samples=50)
        chrome = [s for s in report["samples"]["chrome_only_page"] if s["path"] == "references/examples.md"]
        self.assertTrue(chrome[0]["detail"]["sibling_folder"])

    def test_cli_writes_full_report_outside_the_skill(self):
        root = junk_skill()
        out = root.parent / "quality.json"
        command = [sys.executable, str(PACKAGE / "scripts/skill_builder.py"), "quality", "--input", str(root)]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(command + ["--out", str(out)], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1, result.stderr)
        printed, saved = json.loads(result.stdout), json.loads(out.read_text("utf-8"))
        self.assertEqual(len(saved["all_findings"]), sum(printed["findings"].values()))
        inside = subprocess.run(command + ["--out", str(root / "quality.json")], capture_output=True, text=True,
                                encoding="utf-8", env=env)
        self.assertEqual(inside.returncode, 2)
        self.assertFalse((root / "quality.json").exists())

    def test_table_routes_are_followed(self):
        files, _ = render(spec(content=CONTENT))
        files["references/guide.md"] = ("# Guide\n\n" + CONTENT).encode()
        files["references/index.md"] = (
            "# Index\n\n| Topic | Open when | Read |\n| --- | --- | --- |\n"
            "| Guide | Open when restarting workers after a settings change. | [Guide](guide.md) |\n").encode()
        files["SKILL.md"] = files["SKILL.md"].replace(
            b"# Context For Open Source", b"- Open when choosing a guide. [Index](references/index.md).\n\n# Context For Open Source")
        root = workspace() / "example-skill"
        write_tree(root, files)
        report = audit(root)
        self.assertEqual(report["route_depth"]["content_not_routed"], 0)
        self.assertEqual(report["route_depth"]["max"], 2)

    def test_lost_characters_glued_code_and_repeated_footers(self):
        files, _ = render(spec(content=CONTENT))
        footer = "\n\n[Subject index](index.md) " + DOT + " [Release notes](notes.md)\n"
        for number in range(10):
            files[f"references/notes/page-{number}.md"] = (f"# Page {number}\n\n" + SHARED + footer).encode()
        files["references/notes/damaged.md"] = (
            "# Binary Types`bytes`\n\nA ?long? integer backs every value. Maria Rodola? wrote the patch. "
            "Both `str`s and `bytes` stay valid, and (see `fn?`) is fine.\n").encode()
        root = workspace() / "example-skill"
        write_tree(root, files)
        report = audit(root, samples=50)
        found = defaultdict(set)
        for code, items in report["samples"].items():
            found[code].update(s["path"] for s in items)
        self.assertEqual(found["glued_code"], {"references/notes/damaged.md"})
        damage = [s["detail"]["count"] for s in report["samples"]["encoding_damage"]]
        self.assertEqual(damage, [2])
        self.assertEqual(len(found["navigation_footer"]), 10)
        self.assertNotIn("references/notes/damaged.md", found["navigation_footer"])

    def test_refuses_a_folder_without_skill_entrypoint(self):
        root = workspace() / "not-a-skill"
        root.mkdir()
        with self.assertRaisesRegex(ValueError, "No SKILL.md"):
            audit(root)
