"""Documentation that lists links, names a damaged character or titles a year is content, not a defect."""
import json
import os
from pathlib import Path
import time
import unittest
import uuid
from drafting.quality import audit
from drafting.quality_pages import inspect_page, paragraphs, split

TARGET = "# {}\n\nThe method returns the stored value and leaves the source unchanged for later callers.\n"
ROUTES = "- Open when reading a value. [First](a.md).\n- Open when reading a value. [Second](b.md).\n"


def graded(text):
    """Each finding code on one page with the confidence it was given; None is the code's own."""
    rows = {}
    inspect_page("references/example.md", split(text), set(),
                 lambda code, path, detail=None, confidence=None: rows.setdefault(code, set()).add(confidence), set())
    return rows


def findings(text):
    return set(graded(text))


def confidences(name, listing):
    """The confidence of every route finding on one page or catalog that lists links to a.md and b.md."""
    root = Path(os.environ["SKILL_DRAFTING_TEST_ROOT"]) / uuid.uuid4().hex
    files = {"SKILL.md": f"# Example\n\n- Open when choosing an API. [APIs](references/{name}).\n",
             f"references/{name}": listing if name.endswith(".json") else "# Released APIs\n\n" + listing,
             "references/a.md": TARGET.format("First"), "references/b.md": TARGET.format("Second")}
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8", newline="\n")
    codes = {"duplicate_route", "duplicate_trigger", "trigger_restates_title"}
    audit(root, root.parent / f"{root.name}.json")
    report = json.loads((root.parent / f"{root.name}.json").read_text(encoding="utf-8"))
    return {(f["code"], f["confidence"]) for f in report["all_findings"]
            if f["code"] in codes and f["path"] == f"references/{name}"}


class UpstreamLists(unittest.TestCase):
    def test_link_lists_on_content_pages_are_review_only(self):
        listing = "- [`get`](a.md)\n- [`get`](a.md)\n- stable [`one`](a.md)\n- stable [`two`](b.md)\n"
        found = confidences("released-apis.md", listing)
        self.assertTrue(found)
        self.assertEqual({confidence for _, confidence in found}, {"review"})

    def test_routing_files_keep_their_confidence(self):
        self.assertIn(("duplicate_trigger", "definite"), confidences("INDEX.md", ROUTES))
        self.assertIn(("duplicate_trigger", "definite"), confidences("service-setup.md", ROUTES))
        catalog = json.dumps({"topics": [{"topic": "First", "file": "references/a.md", "summary": "Reading a value."},
                                         {"topic": "Second", "file": "references/b.md", "summary": "Reading a value."}]})
        self.assertIn(("duplicate_trigger", "definite"), confidences("api-list.json", catalog))
        self.assertIn(("duplicate_route", "definite"), confidences("README.md", "- [First](a.md)\n- [First](a.md)\n"))

    def test_a_trigger_beside_a_nested_label_marks_a_router(self):
        table = "| Trigger | Read |\n| --- | --- |\n" + "| Open when reading a value. | [List[Item]](a.md) |\n" * 2
        self.assertIn(("duplicate_route", "definite"), confidences("api-routes.md", table))
        items = "- [List[Item]](a.md): Open when reading a value.\n" * 2
        self.assertIn(("duplicate_route", "definite"), confidences("api-routes.md", items))

    def test_replacement_character_is_damage_unless_the_page_names_it(self):
        mark = chr(0xfffd)
        self.assertEqual(graded(f"# Decoding\n\nBad bytes become U+FFFD ({mark}).\n")["encoding_damage"], {"review"})
        shown = f"# Decoding\n\nUses the replacement character.\n\n```text\nvalue = \"fo{mark}o\"\n```\n"
        self.assertEqual(graded(shown)["encoding_damage"], {"review"})
        self.assertNotIn("encoding_damage", findings("# Decoding\n\nBad bytes become U+FFFD.\n"))
        self.assertEqual(graded(f"# Decoding\n\nThe caf{mark} is open.\n")["encoding_damage"], {None})
        garbled = "# Decoding\n\nU+FFFD marks bad input, it\u00e2\u20ac\u2122s common.\n"
        self.assertEqual(graded(garbled)["encoding_damage"], {None})

    def test_headings_count_when_replacement_characters_are_graded(self):
        mark = chr(0xfffd)
        self.assertEqual(graded(f"# Replacement character\n\nBad bytes become {mark}.\n")["encoding_damage"], {"review"})
        garbled = f"# Caf\u00c3\u00a9\n\nThe decoder writes U+FFFD ({mark}) for bad input.\n"
        self.assertEqual(graded(garbled)["encoding_damage"], {None})

    def test_years_are_not_section_numbers(self):
        self.assertNotIn("section_numbers", findings("# Panics\n\n## 2021 and later\n\nThe macro needs a format string.\n"))
        self.assertIn("section_numbers", findings("# Panics\n\n## 21 Panic handling\n\nThe macro needs a format string.\n"))

    def test_link_addresses_are_not_words(self):
        address = "https://example.org/reference/guide/chapter/section/page/part/one/two/three/four/five/six/seven.html"
        page = "# Page {}\n\nEach page explains one setting of the service in detail, here number {}.\n\n"
        short = f"For more information, see the [general chapter]({address}) and the [glossary]({address}).\n"
        long = "The service reads this value once at start, keeps it for the whole run, and refuses to start when it is " \
               "missing, empty, or longer than the limit of the storage behind it.\n"
        for text, wanted in ((short, False), (long, True)):
            root = Path(os.environ["SKILL_DRAFTING_TEST_ROOT"]) / uuid.uuid4().hex
            (root / "references").mkdir(parents=True)
            for n in "abc":
                (root / f"references/{n}.md").write_text(page.format(n, n) + text, encoding="utf-8", newline="\n")
            routes = "".join(f"- Open when setting {n} matters. [Page {n}](references/{n}.md).\n" for n in "abc")
            (root / "SKILL.md").write_text("# Example\n\n" + routes, encoding="utf-8", newline="\n")
            self.assertEqual("repeated_paragraph" in audit(root)["findings"], wanted)

    def test_addresses_shown_in_code_spans_stay_visible(self):
        text = "The service reads this value once at start, keeps it for the whole run, and refuses to start when it is " \
               "missing, empty, or longer than the limit of the storage behind it, as {} shows.\n"
        shown = {paragraphs([(1, text.format(f"`[guide]({name}.md)`"))])[0] for name in ("one", "two")}
        self.assertEqual(len(shown), 2)
        escaped = {paragraphs([(1, text.format(f"\\[guide]({name}.md)"))])[0] for name in ("one", "two")}
        self.assertEqual(len(escaped), 2)
        for link in ("[`guide`]({}.md)", "[guide](https://example.org/a_(b)/{})", "[guide]({}.md \"The (short) {}\")", "[a [guide]]({}.md)"):
            linked = {paragraphs([(1, text.format(link.replace("{}", name)))])[0] for name in ("one", "two")}
            self.assertEqual(len(linked), 1, link)

    def test_a_link_below_a_line_that_is_no_open_sentence_stays_a_footer(self):
        for above in ("- Configure logging", "2. Configure logging", "> Configure logging", "[guide]: https://example.org/guide",
                      "[guide]:\nhttps://example.org/guide", "[guide]: <a.md>\n[more]:\nguide", "<div>\nthe probe answers",
                      "context: service reference", "**Context:** Service reference", "_see also_: service reference",
                      "Configure logging\n"):
            found = findings(f"# Verify\n\nThe probe answers.\n\n{above}\n[Next: Deploy](deploy.md)\n")
            self.assertIn("navigation_footer", found, above)
        after = "# Verify\n\n[guide]:\nhttps://example.org/guide\nIf the probe answers, you can move to the\n[next section](other.md).\n"
        self.assertNotIn("navigation_footer", findings(after))
        bold = "# Verify\n\n**If the probe answers**, you can move to the\n[next section](other.md).\n"
        self.assertNotIn("navigation_footer", findings(bold))

    def test_a_page_full_of_sequence_links_is_read_once(self):
        lines = "you can move to the\n[next section](other.md)\n" * 3000 + "\n[Next](a.md)\n" * 3000 + "\n[Next](//example.org/a)\n" * 3000
        start = time.perf_counter()
        self.assertEqual(graded("# Verify\n\n" + lines)["navigation_footer"], {None, "review"})
        self.assertLess(time.perf_counter() - start, 10)

    def test_a_wrapped_sentence_on_many_pages_is_no_repeated_footer(self):
        root = Path(os.environ["SKILL_DRAFTING_TEST_ROOT"]) / uuid.uuid4().hex
        (root / "references").mkdir(parents=True)
        for ending, wanted in (("you can move to the\n[next section](a.md).\n", False), ("it works.\n\n[Glossary](a.md)\n", True)):
            for n in range(10):
                (root / f"references/page-{n}.md").write_text(f"# Page {n}\n\nSetting {n} is read once.\n\nIf the probe answers, {ending}",
                                                              encoding="utf-8", newline="\n")
            routes = "".join(f"- Open when setting {n} matters. [Page {n}](references/page-{n}.md).\n" for n in range(10))
            (root / "SKILL.md").write_text("# Example\n\n" + routes, encoding="utf-8", newline="\n")
            self.assertEqual("navigation_footer" in audit(root)["findings"], wanted)

    def test_link_line_inside_a_paragraph_is_no_footer(self):
        wrapped = "# Verify\n\nIf the probe answers, the setup works and you can move to the\n[next section](other.md).\n"
        self.assertNotIn("navigation_footer", findings(wrapped))
        self.assertIn("navigation_footer", findings("# Verify\n\nThe probe answers.\n\n[Next section](other.md)\n"))
        for above in ("Context: Service reference", "The probe answers.", "<a id=\"probe\"></a>"):
            self.assertIn("navigation_footer", findings(f"# Verify\n\n{above}\n[Next section](other.md)\nThe probe answers.\n"))
        both = "# Verify\n\nThe setup works and\n[Previous](one.md) / [Next](two.md)\n"
        self.assertEqual(graded(both)["navigation_footer"], {None})

    def test_sequence_links_that_leave_the_skill_ask_for_review(self):
        cited = "see [various](https://example.org/a)\n[previous](https://example.org/b) [chat](https://example.org/c)."
        self.assertEqual(graded("# Verify\n\nFor the reasons,\n" + cited + "\n")["navigation_footer"], {"review"})
        website = "# Verify\n\nThe probe answers.\n\n[Previous](https://example.org/a) | [Next](https://example.org/b)\n"
        self.assertEqual(graded(website)["navigation_footer"], {"review"})
        self.assertEqual(graded("# Verify\n\nThe probe answers.\n\n[Next](//example.org/b)\n")["navigation_footer"], {"review"})
        mixed = "# Verify\n\nThe probe answers.\n\n[Previous](https://example.org/a) | [Next](two.md)\n"
        self.assertEqual(graded(mixed)["navigation_footer"], {None})

    def test_a_page_of_links_still_fills_its_folder(self):
        for extra, wanted in (("- [First](../../a.md)\n- [Second](../../b.md)\n", False), (None, True)):
            root = Path(os.environ["SKILL_DRAFTING_TEST_ROOT"]) / uuid.uuid4().hex
            files = {"SKILL.md": "# Example\n\n- Open when choosing a sample. [Samples](references/samples/service/index.md).\n",
                     "references/samples/service/index.md": "# Samples\n\n- Open when calling the service. [Call](call.md).\n",
                     "references/samples/service/call.md": TARGET.format("Call"),
                     "references/a.md": TARGET.format("First"), "references/b.md": TARGET.format("Second")}
            if extra:
                files["references/samples/service/languages.md"] = "# Languages\n\n" + extra
            for path, text in files.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8", newline="\n")
            self.assertEqual("single_page_folder" in audit(root)["findings"], wanted)


if __name__ == "__main__":
    unittest.main()
