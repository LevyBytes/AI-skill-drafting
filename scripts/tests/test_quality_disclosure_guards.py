"""Protect short useful subjects, source context and meaningful branches."""
import json
import unittest
from test_quality_disclosure import BASE, BODY, findings, overview_files

NEW = {"guide_metadata_only", "route_to_guide_metadata", "redundant_topic_landing"}


class DisclosureGuards(unittest.TestCase):
    def test_substantive_guides_and_short_facts(self):
        bodies = ["Choose Settings > Network and enable the service.",
                  BODY + "\nSet the output directory before running the exporter.\n",
                  BODY + "\n```js\nservice.start();\n```\n",
                  BODY + "\nUse [the complete guide](https://example.org/guide).\n",
                  BODY + "\nUse [the complete guide][guide].\n\n[guide]: https://example.org/guide\n",
                  BODY + "\n| Option | Default |\n| --- | --- |\n| Retries | 3 |\n",
                  BODY + "\nThe `retry_limit` option defaults to three.\n",
                  "# Service Guide\n\nThis repository contains the guide. Configure the service first.\n",
                  "# Service Guide\n\n> Community documentation for the Service Guide is kept in this repo.\n",
                  "# Service Guide\n\n![Architecture](architecture.svg)\n"]
        for body in bodies:
            with self.subTest(body=body):
                rows = findings({"references/service-guide.md": body,
                                 "references/router.md": "# Guide\n\n- [Service Guide](service-guide.md).\n"})
                self.assertFalse(NEW & {r["code"] for r in rows})

    def test_explicit_source_and_legal_routes_are_preserved(self):
        for purpose in ("source", "origins", "provenance", "licensing", "contribution", "repository", "history"):
            with self.subTest(purpose=purpose):
                rows = findings({"references/service-guide.md": BODY, "references/router.md":
                                 f"# Sources\n\n- Open when checking {purpose}. [Service Guide](service-guide.md).\n"})
                self.assertFalse(NEW & {r["code"] for r in rows})

    def test_meaningful_units_and_branches_are_preserved(self):
        additions = [{BASE + "sample.js": "service.start();\n"},
                     {BASE + "media/diagram.svg": "<svg/>"},
                     {BASE + "another.md": "# Another task\n\nSet the retry limit.\n"},
                     {BASE + "references.json": "{}"},
                     {BASE + ".gitkeep": ""}]
        for extra in additions:
            with self.subTest(paths=list(extra)):
                files = overview_files() | extra
                self.assertFalse(NEW & {r["code"] for r in findings(files)})

    def test_catalog_only_branch_prevents_candidate(self):
        files = overview_files()
        files[BASE + "reference-index.md"] += "- [Catalog](topics.json).\n"
        files[BASE + "topics.json"] = json.dumps({"schema_version": 1, "owner": "references", "topics": [
            {"topic": "Setup", "file": "setup/overview-setup.md", "summary": "Open when enabling the service."},
            {"topic": "Runtime", "file": "service-setup.md", "summary": "Open when checking runtime setup."}]})
        self.assertFalse(NEW & {r["code"] for r in findings(files)})

    def test_useful_landing_and_api_member_pages_are_preserved(self):
        files = overview_files()
        files[BASE + "reference-index.md"] = "# Setup\n\n```sh\nservice start\n```\n\n[Details](overview-setup.md).\n"
        self.assertFalse(NEW & {r["code"] for r in findings(files)})
        files = {BASE + "reference-index.md": "# Queue\n\n- [retryLimit](retry-limit.md).\n",
                 BASE + "retry-limit.md": "# retryLimit\n\nThe `retryLimit` property defaults to three.\n"}
        self.assertFalse(NEW & {r["code"] for r in findings(files)})
