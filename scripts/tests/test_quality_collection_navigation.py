"""Contextual indexes and source-file routes must not disappear from quality analysis."""
import unittest
from drafting.quality_pages import is_router, split
from test_quality_topology import check

CONTEXT = ("Choose the service interface before selecting a workflow. The desktop client, hosted worker, "
           "command adapter and embedded runtime expose different authentication, storage, notification, "
           "configuration, retry, timeout and delivery contracts, so retain the version and platform "
           "requirements stated by the selected reference.")
ROUTES = ("- Open when selecting structured topic metadata. [Catalog](topics.json).\n"
          "- Open when looking up Setup. [Setup](setup.md).\n"
          "- Open when choosing a reference language. [Languages](languages.md).\n")


def router(text, name="references/tool/INDEX.md"):
    parsed = split(text)
    return is_router(name, parsed[0], parsed[1])


class CollectionNavigation(unittest.TestCase):
    def test_contextual_collection_index_keeps_router_checks(self):
        self.assertTrue(router("# Tool references\n\n" + CONTEXT + "\n\n" + ROUTES))

    def test_reference_index_can_hold_runtime_guidance(self):
        self.assertTrue(router(CONTEXT + "\n\n" + ROUTES, "references/tool/reference-index.md"))

    def test_contextual_index_with_one_product_route_is_a_router(self):
        text = CONTEXT + "\n\nCheck the installed host before choosing the API.\n\n" + ROUTES
        self.assertTrue(router(text))

    def test_source_file_routes_are_not_limited_to_markdown(self):
        for extension in ("js", "html", "css", "py", "rs", "ps1", "sql"):
            with self.subTest(extension=extension):
                self.assertTrue(router(f"- Open when adapting the example. [Source](worker.{extension}).\n"))

    def test_source_route_queries_and_fragments_are_supported(self):
        self.assertTrue(router("- Open when adapting setup. [Source](worker.js?mode=demo#setup).\n"))

    def test_nested_and_escaped_labels_keep_real_routes(self):
        for label in (r"values\[i\]", "`[a-z]` character ranges", "nested [optional] arguments"):
            with self.subTest(label=label):
                text = "- Open when checking " + "documented argument " * 20 + f"[{label}](arguments.md).\n"
                self.assertTrue(router(text))

    def test_a_pure_source_file_list_is_a_router(self):
        self.assertTrue(router("Complete example files:\n\n- [Worker](worker.js)\n- [Panel](panel.html)\n"))

    def test_example_file_lists_do_not_hide_narrative_instructions(self):
        body = "Obtain each button with `document.querySelector()` before attaching its click handler.\n\nComplete example files:\n\n"
        body += "".join(f"- [{name}]({name})\n" for name in ("worker.js", "panel.html", "panel.css", "bridge.js", "host.py", "settings.json", "guide.md"))
        body += "\nThe panel connects these controls to explicit format requests.\n"
        self.assertFalse(router(body, "references/bind-buttons.md"))

    def test_long_reference_with_a_related_link_remains_content(self):
        self.assertFalse(router(CONTEXT + "\n\n- [Setup](setup.md).\n"))

    def test_index_name_alone_does_not_hide_prose(self):
        self.assertFalse(router(CONTEXT + "\n\nNo navigation is provided.\n"))

    def test_prose_with_a_catalog_footer_remains_content(self):
        self.assertFalse(router(CONTEXT + "\n\n[Catalog](topics.json) [Languages](languages.md)\n"))

    def test_profile_links_do_not_hide_code_examples(self):
        self.assertFalse(router("```python\nworker.submit()\n```\n\n" + ROUTES))

    def test_images_external_urls_and_fragments_are_not_local_routes(self):
        for link in ("![Preview](image.png)", "[Docs](https://example.org/guide)", "[Section](#setup)", "[Docs](//example.org/guide)"):
            with self.subTest(link=link):
                self.assertFalse(router("- Open when reviewing the example. " + link + ".\n"))

    def test_contextual_index_still_reports_weak_route_triggers(self):
        report = check({"references/tool/INDEX.md": "# Tool\n\n" + CONTEXT + "\n\n" + ROUTES,
                        "references/tool/setup.md": "# Setup\n\nSet the endpoint. Enter the token. Start the worker. Inspect the log.\n",
                        "references/tool/languages.md": "# Reference languages\n\n[Setup](setup.md)\n",
                        "references/tool/topics.json": '{"schema_version": 1, "owner": "references/tool", "topics": [{"topic":"Setup","file":"setup.md","summary":"Open when configuring the worker.","keywords":["setup"]},{"topic":"Reference Language Selection","file":"languages.md","summary":"Open when selecting a language.","keywords":["language"]}]}\n'})
        self.assertTrue(any(f["code"] == "trigger_restates_title" and f["path"] == "references/tool/INDEX.md" for f in report["all_findings"]))

    def test_reachability_traverses_substantive_content_pages(self):
        report = check({"references/service-setup.md": "# Setup\n\n" + CONTEXT + "\n\nRead the [worker procedure](procedure.md).\n",
                        "references/procedure.md": "# Procedure\n\nSet the endpoint. Enter the token. Start the worker. Inspect the log.\n"})
        self.assertEqual(report["route_depth"]["content_not_routed"], 0)
