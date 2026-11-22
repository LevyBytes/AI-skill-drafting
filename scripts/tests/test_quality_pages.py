"""Content boundary regressions for extraction and heading scans."""
import unittest
from test_quality_topology import check, paths, CONTENT
from drafting.quality_pages import caption, glued_span, inspect_page, is_router, slug_title, split


def findings(text):
    found = []
    inspect_page("references/guide.md", split(text), set(),
                 lambda code, path, detail=None, confidence=None: found.append((code, detail)))
    return {code: detail for code, detail in found}


class PageTests(unittest.TestCase):
    def test_substantial_prose_and_code_do_not_become_pass_through_routers(self):
        body = ("The worker retains its queue across restarts and restores all pending jobs before accepting new work. "
                "Operators can inspect the queue, select a retry policy, compare earlier attempts, and send a report "
                "to another worker without changing any existing job identifiers.\n\n"
                "## See also\n\n- [Worker setup](setup.md).\n")
        parsed = split(body)
        self.assertFalse(is_router("references/worker.md", parsed[0], parsed[1]))
        code = split("```text\nworker.submit()\n```\n\n- [Worker setup](setup.md).\n")
        self.assertFalse(is_router("references/example.md", code[0], code[1]))
        router = split("Example setup and source:\n\n- [Worker setup](setup.md).\n")
        self.assertTrue(is_router("references/index.md", router[0], router[1]))

    def test_ui_destination_is_not_a_missing_web_link(self):
        valid = findings("# Save\n\nHead over to File > Save to store the current document.\n")
        self.assertNotIn("promised_link_missing", valid)
        report = check({"references/download.md": "# Download\n\nUse the link below to download the sample project.\n"})
        actual = next(f for f in report["all_findings"] if f["code"] == "promised_link_missing")
        self.assertEqual(actual["confidence"], "review")
        self.assertEqual(actual["detail"]["scope"], "same_line")

    def test_inline_documentation_tags_are_visible_without_flagging_code_literals(self):
        actual = findings("# Limits\n\nReturns the active policy. @param retryLimit Maximum retries.\n")
        self.assertEqual(actual["doc_tag_residue"]["placement"], "inline")
        valid = findings("# Limits\n\nWrite `@param retryLimit` inside the documented comment syntax.\n")
        self.assertNotIn("doc_tag_residue", valid)

    def test_multiword_formatted_values_are_not_treated_as_contentless_stubs(self):
        actual = findings("# Constraints\n\nSupports **Static Queue** inputs. Rejects **Dynamic Queue** inputs.\n")
        self.assertIn("micro_page", actual)
        self.assertNotIn("stub_page", actual)
        self.assertIn("stub_page", findings("# Introduction\n\nThis guide introduces the available options.\n"))

    def test_tiny_data_tables_are_review_candidates_without_becoming_dead_ends(self):
        small = findings("# Release note\n\nOpen when checking Release note.\n\nThe marker shows support.\n\n| Change | Meaning |\n| --- | --- |\n| Changed | Raised the timeout. |\n\nSource: [Contract](https://example.org/contracts).\n")
        self.assertIn("small_table_page", small)
        self.assertNotIn("stub_page", small)
        complete = findings("# Modes\n\n| Mode | Meaning |\n| --- | --- |\n| A | Validate |\n| B | Submit |\n| C | Inspect |\n")
        self.assertNotIn("small_table_page", complete)
        self.assertNotIn("micro_page", complete)

    def test_nested_fences_and_indented_code_keep_actual_content(self):
        quoted = "> ```text\n> worker.submit()\n> ```\n\nAfter the example.\n"
        prose, blocks, _, _ = split(quoted)
        self.assertEqual(blocks[0]["lines"], ["worker.submit()"])
        self.assertEqual(prose, [(5, "After the example.")])
        indented = "# Example\n\n    worker.submit()\n\nAfter the example.\n"
        prose, blocks, _, _ = split(indented)
        self.assertEqual(blocks[0]["content_line"], 3)
        self.assertEqual(blocks[0]["lines"], ["worker.submit()"])
        ordinary = "```text\n# Code, not a heading\n```\n\n# Real heading\n"
        self.assertEqual(split(ordinary)[2], [(5, "Real heading")])

    def test_glued_spans_follow_commonmark_delimiters(self):
        self.assertTrue(glued_span("Types``Queue`Name``"))
        self.assertTrue(glued_span("Change `source`/target` to `output`/result`"))
        self.assertFalse(glued_span("Change `source` / `target` to `output`."))
        self.assertFalse(glued_span("settings`<version>`"))

    def test_a_sibling_directory_does_not_prove_a_short_page_is_junk(self):
        report = check({"references/overview.md": "# Overview\n\nThis section describes available service options.\n",
                        "references/overview/options.md": "# Options\n\n" + CONTENT})
        found = next(f for f in report["all_findings"]
                     if f["code"] == "stub_page" and f["path"] == "references/overview.md")
        self.assertEqual(found["confidence"], "review")

    def test_resource_links_are_preserved_and_local_link_wrappers_are_redirects(self):
        linked = findings("# Mask example\n\n[Figure: Mask](https://example.org/mask.png)\n")
        self.assertIn("resource_only_page", linked)
        self.assertNotIn("heading_only_page", linked)
        self.assertIn("redirect_page", findings("# Worker guide\n\n[Configuration](configuration.md)\n"))
        self.assertIn("heading_only_page", findings("# Empty\n"))
        report = check({"references/resource.md": "# Mask example\n\n[Figure: Mask](https://example.org/mask.png)\n",
                        "references/resource-index.md": "# Resources\n\n- Open when reviewing the worker mask. [Mask](resource.md).\n"})
        self.assertFalse(any(f["code"] == "route_to_junk" for f in report["all_findings"]))

    def test_single_member_metadata_table_does_not_hide_a_micro_page(self):
        short = findings("# workerName\n\n| Type | Access |\n| --- | --- |\n| String | R |\n\nThe worker login name.\n")
        self.assertIn("micro_page", short)
        table = findings("# Worker modes\n\n| Name | Description |\n| --- | --- |\n| FAST | Low latency |\n| SAFE | Validate first |\n")
        self.assertNotIn("micro_page", table)

    def test_relative_example_promises_require_review_but_explicit_links_do_not(self):
        actual = findings("# Selection\n\nSee the third example below for worker selection.\n")
        self.assertIn("source_navigation", actual)
        linked = findings("# Selection\n\nSee the [third example](examples.md) for worker selection.\n")
        self.assertNotIn("source_navigation", linked)

    def test_version_headings_and_feedback_parameters_keep_their_meaning(self):
        release = findings("# 3.0.0 (September 2026; major release)\n\n" + CONTENT)
        self.assertNotIn("section_numbers", release)
        self.assertIn("section_numbers", findings("# 3.2 Worker setup\n\n" + CONTENT))
        actual = findings("# Worker settings\n\nFeedback\n\nControls how much signal returns to the queue.\n")
        self.assertNotIn("chrome_only_page", actual)
        report = check({"references/feedback.md": "# Worker settings\n\nFeedback\n\nControls how much signal returns to the queue.\n"})
        match = next(f for f in report["all_findings"] if f["code"] == "site_chrome")
        self.assertEqual(match["confidence"], "review")

    def test_identifier_titles_are_not_slug_built_english(self):
        self.assertTrue(slug_title("Guide To Worker Setup"))
        for title in ("QUEUE_TO_WORKER", "Service.QUEUE_TO_WORKER", "ARGUMENT_IN_PACKET"):
            self.assertFalse(slug_title(title), title)

    def test_caption_requires_visual_context_and_preserves_instructions_and_types(self):
        self.assertTrue(caption("Panel in Target Mode."))
        for text in ("Launch ServiceConsole.", "Quit ServiceConsole.", "Represents a Worker.",
                     "Background Worker of the Queue.", "Instantiates Worker.", "A Worker."):
            self.assertFalse(caption(text), text)

    def test_flattened_list_and_document_tags_preserve_legitimate_prose(self):
        bad = findings("# Guide\n\nThe modes are: - `QUEUE_NONE` - `QUEUE_SINGLE` - `QUEUE_ALL`.\n\n@param limit Retry count.\n")
        self.assertIn("flattened_list", bad)
        self.assertIn("doc_tag_residue", bad)
        good = findings("# Guide\n\nThe mode names are:\n\n- `QUEUE_NONE`\n- `QUEUE_SINGLE`\n- `QUEUE_ALL`\n\nUse `@param` inside a documentation comment.\n")
        self.assertNotIn("flattened_list", good)
        self.assertNotIn("doc_tag_residue", good)

    def test_empty_sections_preserve_parent_headings_and_fenced_content(self):
        report = findings("# Guide\n\n## Parent\n\n### Child\n\n" + CONTENT + "\n## Empty\n\n## Code\n\n```text\nvalue\n```\n\n## Trailing\n")
        self.assertEqual(report["empty_section"]["lines"], [9, 17])
        self.assertNotIn("duplicate_heading", report)

    def test_adjacent_duplicate_headings_preserve_separated_repetitions(self):
        bad = findings("# Guide\n\n## Retry\n### Retry\n\n" + CONTENT)
        self.assertEqual(bad["duplicate_heading"]["lines"], [3, 4])
        good = findings("# Guide\n\n## Retry\n\n" + CONTENT + "\n### Retry\n\n" + CONTENT)
        self.assertNotIn("duplicate_heading", good)

    def test_micro_code_boundary_and_identifier_title(self):
        for size in (1, 5):
            report = findings("# queueLimit\n\nRetry count.\n\n```text\n" + "value\n" * size + "```\n")
            self.assertIn("micro_page", report)
        self.assertIn("micro_page", findings("# queueLimit\n\nRetry count.\n"))
        self.assertNotIn("micro_page", findings("# queueLimit\n\n```text\n" + "value\n" * 6 + "```\n"))
        self.assertIn("stub_page", findings("# Overview\n\nRetry count.\n"))

    def test_table_routes_exclude_header_separator_and_content_links(self):
        table = "| Topic | Open when | Read |\n| --- | --- | --- |\n| Setup | Open when configuring workers. | [Setup](setup.md) |\n"
        self.assertTrue(is_router("references/index.md", split(table)[0]))
        content = "| Setting | Meaning |\n| --- | --- |\n| Retry | Number of retries |\n| See also | [Setup](setup.md) |\n"
        self.assertFalse(is_router("references/guide.md", split(content)[0]))

    def test_boilerplate_reports_shared_cost_not_distinct_instructions(self):
        shared = "This declaration is supplied by the example service."
        extra = {f"references/items/member-{i}.md": f"# Member {i}\n\n{shared}\n\nSet `limit_{i}` before calling.\n" for i in range(20)}
        report = check(extra)
        self.assertEqual(report["findings"]["boilerplate_line"], 1)
        self.assertEqual(report["samples"]["boilerplate_line"][0]["detail"]["pages"], 20)
        self.assertNotIn("references/service-setup.md", paths(report, "boilerplate_line"))

    def test_repeated_declarations_are_technical_even_when_every_line_is_common(self):
        declarations = "> String **getQueueTag**()\n>\n> Returns the queue label.\n"
        extra = {f"references/types/type-{i}/member.md": "# getQueueTag\n\n" + declarations for i in range(20)}
        report = check(extra)
        self.assertEqual(len(paths(report, "micro_page")), 20)
        self.assertNotIn("heading_only_page", report["findings"])
        self.assertNotIn("stub_page", report["findings"])
        self.assertIn("heading_only_page", findings("# Empty\n"))

    def test_short_ui_instructions_are_technical_candidates(self):
        actual = findings("# Remove clips\n\nSelect the clip in the timeline.\n\nPress Delete to remove it.\n")
        self.assertIn("micro_page", actual)
        self.assertNotIn("stub_page", actual)
        self.assertIn("stub_page", findings("# Introduction\n\nThis guide introduces the available capabilities.\n"))

    def test_a_fact_with_a_reference_link_is_not_a_pure_redirect(self):
        actual = findings("# Preferences\n\nThe service supports 38 [preferences](preferences.md) for worker configuration.\n")
        self.assertNotIn("redirect_page", actual)
        redirect = findings("# Details\n\nFor details, see [Worker configuration](preferences.md).\n")
        self.assertIn("redirect_page", redirect)

    def test_short_prose_stays_visible_without_making_its_route_junk(self):
        report = check({
            "references/short-index.md": "# Library scope\n\n- Open when checking asset persistence. [Scope](short.md).\n",
            "references/short.md": "# Library scope\n\nSaved assets remain available across all service projects.\n",
            "references/empty-index.md": "# Empty reference\n\n- Open when checking missing instructions. [Empty](empty.md).\n",
            "references/empty.md": "# Empty\n",
        })
        routes = [s for s in report["all_findings"] if s["code"] == "route_to_junk"
                  and s["detail"]["target"] == "references/short.md"]
        self.assertEqual(routes, [])
        self.assertIn("references/short.md", paths(report, "stub_page"))
        self.assertEqual(next(f["confidence"] for f in report["all_findings"] if f["code"] == "stub_page"), "review")
        actual = [s for s in report["all_findings"] if s["code"] == "route_to_junk"
                  and s["detail"]["target"] == "references/empty.md"]
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0]["confidence"], "definite")

    def test_single_reference_beside_runtime_files_is_review_only(self):
        report = check({"references/client/guide.md": "# Client guide\n\n" + CONTENT,
                        "references/client/worker.js": "export const retryLimit = 3;\n"})
        finding = next(f for f in report["all_findings"]
                       if f["code"] == "single_page_folder" and f["path"] == "references/client")
        self.assertEqual(finding["confidence"], "review")
        self.assertEqual(finding["detail"]["support_files"], 1)

    def test_repeated_source_citations_are_not_navigation_footers(self):
        extra = {f"references/citations/page-{i}.md": "# Worker contract\n\n" + CONTENT
                 + "\nSource: [Declaration](https://example.org/contracts/source.txt).\n" for i in range(10)}
        report = check(extra)
        self.assertNotIn("navigation_footer", report["findings"])

    def test_placeholders_and_suffixes_are_not_glued_code(self):
        self.assertTrue(glued_span("Types`bytes`"))
        self.assertFalse(glued_span("config`<versionNumber>`"))
        self.assertFalse(glued_span("Both `str`s and `bytes` remain valid."))

    def test_trigger_restatement_includes_router_heading(self):
        report = check({"references/retry.md": "# Example service retries\n\n- Open when looking up Example service retries. [Retries](service-setup.md).\n"})
        self.assertIn("references/retry.md", paths(report, "trigger_restates_title"))
        good = check({"references/retry.md": "# Example service retries\n\n- Open when diagnosing worker disconnects after a settings change. [Retries](service-setup.md).\n"})
        self.assertNotIn("references/retry.md", paths(good, "trigger_restates_title"))
