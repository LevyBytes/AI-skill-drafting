"""Documentation that lists links, names a damaged character or titles a year is content, not a defect."""
import json
import os
from pathlib import Path
import unittest
import uuid
from drafting.quality import audit
from drafting.quality_pages import inspect_page, split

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

    def test_replacement_character_is_damage_unless_the_page_names_it(self):
        mark = chr(0xfffd)
        self.assertEqual(graded(f"# Decoding\n\nBad bytes become U+FFFD ({mark}).\n")["encoding_damage"], {"review"})
        shown = f"# Decoding\n\nUses the replacement character.\n\n```text\nvalue = \"fo{mark}o\"\n```\n"
        self.assertEqual(graded(shown)["encoding_damage"], {"review"})
        self.assertNotIn("encoding_damage", findings("# Decoding\n\nBad bytes become U+FFFD.\n"))
        self.assertEqual(graded(f"# Decoding\n\nThe caf{mark} is open.\n")["encoding_damage"], {None})
        garbled = "# Decoding\n\nU+FFFD marks bad input, it\u00e2\u20ac\u2122s common.\n"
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
