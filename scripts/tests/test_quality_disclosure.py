"""Exercise disclosure failures through the shipped audit on neutral fixture skills."""
import json
import unittest
from support import spec, workspace
from drafting.quality import audit
from drafting.render import render
from drafting.storage import write_tree

BASE = "references/setup/"
BODY = "# Service Guide\n\nCommunity documentation for the Service Guide is kept in this repo.\n\n"
BODY += "Its starting point was the Service 1 Guide, since expanded for later releases.\n"


def findings(extra):
    files, _ = render(spec())
    files.update({p: v.encode() for p, v in extra.items()})
    root = workspace() / "example-skill"
    write_tree(root, files)
    out = root.parent / "quality.json"
    audit(root, out)
    return json.loads(out.read_text("utf-8"))["all_findings"]


def overview_files():
    return {BASE + "reference-index.md": "# Setup\n\n- [Setup](overview-setup.md).\n",
            BASE + "overview-setup.md": "# Setup\n\nChoose Settings > Network and enable the service.\n"}


class Disclosure(unittest.TestCase):
    def test_guide_promise_reports_target_and_physical_route(self):
        rows = findings({"references/service-guide.md": BODY,
                         "references/guide-router.md": "# Guide\n\n- [Service Guide](service-guide.md).\n"})
        found = [r for r in rows if r["code"] == "route_to_guide_metadata"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["detail"], {"line": 3, "target": "references/service-guide.md"})
        self.assertTrue(any(r["code"] == "guide_metadata_only" for r in rows))
        self.assertTrue(all(r["confidence"] == "review" for r in found))

    def test_catalog_promise_reports_topic_index(self):
        catalog = {"schema_version": 1, "owner": "references", "topics": [
            {"topic": "Service Guide", "file": "service-guide.md", "summary": "Open when writing scripts."}]}
        rows = findings({"references/service-guide.md": BODY, "references/extra.json": json.dumps(catalog)})
        found = [r for r in rows if r["code"] == "route_to_guide_metadata"]
        self.assertEqual(found[0]["detail"]["topic_index"], 1)
        self.assertNotIn("line", found[0]["detail"])

    def test_single_complete_ui_topic_has_redundant_landing(self):
        rows = findings(overview_files())
        found = [r for r in rows if r["code"] == "redundant_topic_landing"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["detail"]["target"], BASE + "overview-setup.md")

    def test_equivalent_catalog_and_language_route_preserve_candidate(self):
        files = overview_files()
        files[BASE + "reference-index.md"] += "- [Catalog](topics.json).\n- [Languages](../languages.md).\n"
        files[BASE + "topics.json"] = json.dumps({"schema_version": 1, "owner": BASE.rstrip("/"), "topics": [
            {"topic": "Setup", "file": "overview-setup.md", "summary": "Open when enabling the service."},
            {"topic": "Language", "file": "../languages.md", "summary": "Open when choosing a language."}]})
        self.assertEqual(sum(r["code"] == "redundant_topic_landing" for r in findings(files)), 1)

    def test_duplicate_destination_is_still_one_subject(self):
        files = overview_files()
        files[BASE + "reference-index.md"] += "- [Configure](overview-setup.md).\n"
        self.assertEqual(sum(r["code"] == "redundant_topic_landing" for r in findings(files)), 1)

    def test_reference_style_guide_promise_is_checked(self):
        rows = findings({"references/service-guide.md": BODY, "references/router.md":
                         "# Guide\n\n- [Service Guide][guide]\n\n[guide]: service-guide.md\n"})
        self.assertTrue(any(r["code"] == "route_to_guide_metadata" for r in rows))

    def test_plain_overview_filename_is_checked(self):
        files = overview_files()
        files[BASE + "overview.md"] = files.pop(BASE + "overview-setup.md")
        files[BASE + "reference-index.md"] = "# Setup\n\n- [Setup](overview.md).\n"
        found = [r for r in findings(files) if r["code"] == "redundant_topic_landing"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["detail"]["target"], BASE + "overview.md")

    def test_community_guide_description_needs_delivered_content(self):
        body = "# Service Guide\n\nThese community-maintained docs provide the Service Guide.\n"
        for tail, expected in (("", True), ("\nSet the output directory before starting.\n", False)):
            with self.subTest(tail=tail):
                rows = findings({"references/service-guide.md": body + tail,
                                 "references/router.md": "# Guide\n\n- [Service Guide](service-guide.md).\n"})
                self.assertEqual(any(r["code"] == "guide_metadata_only" for r in rows), expected)

    def test_plain_overview_with_support_or_branches_is_preserved(self):
        for extra in ({BASE + "sample.js": "service.start();\n"},
                      {BASE + "nested/topic.md": "# Configuration\n\nSet the port.\n"}):
            with self.subTest(extra=extra):
                files = overview_files()
                files[BASE + "overview.md"] = files.pop(BASE + "overview-setup.md")
                files[BASE + "reference-index.md"] = "# Setup\n\n- [Setup](overview.md).\n"
                self.assertFalse(any(r["code"] == "redundant_topic_landing" for r in findings(files | extra)))
