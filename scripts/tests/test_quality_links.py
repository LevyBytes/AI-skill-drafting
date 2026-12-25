"""Lost links, catch-all addresses and website signs in code are found; usage lines and real links are not."""
import time
import unittest
from test_quality_topology import check
from drafting.quality_links import scan
from drafting.quality_pages import inspect_page, split

ADDRESS = "https://example.org/library/"
NAMES = ("open", "close", "read", "write", "flush")


def named(report, code):
    return [f for f in report["all_findings"] if f["code"] == code]


def unresolved(text):
    return scan(text)[0]


def page(text):
    rows = []
    inspect_page("references/example.md", split(text), set(),
                 lambda code, path, detail=None, confidence=None: rows.append((code, detail, confidence)), set())
    return rows


class LostLinks(unittest.TestCase):
    def test_a_bracketed_name_without_a_target_is_found(self):
        text = ("# Queue\n\nA [`Worker`] takes jobs from the queue and\nhands each one to a [JobRunner].\n\n"
                "| Type | Use |\n| --- | --- |\n| [queue::Entry] | One waiting job. |\n")
        self.assertEqual(unresolved(text), [(3, "`Worker`"), (4, "JobRunner"), (8, "queue::Entry")])

    def test_links_definitions_code_and_usage_lines_are_left_alone(self):
        for text in ("A [`Worker`](worker.md) takes jobs and a [`Queue`][queue] holds them.\n\n[queue]: queue.md\n",
                     "A [`Worker`] takes jobs.\n\n[`Worker`]: worker.md\n",
                     "## The [`Worker`] type\n\nIt takes jobs from the queue.\n",
                     "```text\nA [`Worker`] takes jobs.\n```\n\n    run [JobRunner]\n",
                     "Write `[JobRunner]` above the type, or \\[JobRunner] in prose.\n",
                     "Usage: run [JobRunner], [`--all`], then call start([JobRunner]) or set mode=[JobRunner].\n",
                     "Type: Jobs[JobRunner], `list`[`Worker`] or job_list[queue::Entry] for each kind.\n",
                     "Mark the box [x], cite the note [1] and set the level to [High] or [WARNING].\n",
                     "The attribute is [[JobRunner]] and the pair is [JobRunner][`Worker`].\n",
                     "See [the `Worker` type] and [Worker or JobRunner] for the two choices.\n"):
            self.assertEqual(unresolved(text), [], text)

    def test_an_escaped_bracket_does_not_hide_a_lost_link_on_its_line(self):
        self.assertEqual(unresolved("Write \\[JobRunner] as text, then start the [JobRunner].\n"), [(1, "JobRunner")])
        self.assertEqual(unresolved("Write \\[JobRunner\\] or `\\[JobRunner]` as text.\n"), [])

    def test_escapes_are_read_by_the_parser(self):
        self.assertEqual(unresolved("Write [JobRunner\\] or \\[`Worker`\\] as text.\n"), [])
        self.assertEqual(unresolved("A backslash \\\\[JobRunner] is no escape.\n"), [(1, "JobRunner")])
        self.assertEqual(unresolved("Returns [`a\\[b`] as shown.\n"), [(1, "`a\\[b`")])

    def test_lines_stay_exact_after_wrapped_code_and_tags(self):
        self.assertEqual(unresolved("# Queue\n\nWrite `first\nsecond` before a [JobRunner].\n"), [(4, "JobRunner")])
        self.assertEqual(unresolved("Run `a b` and ``c\nd`` with <b\nid=\"x\">a</b> [JobRunner].\n"), [(3, "JobRunner")])
        self.assertEqual(unresolved("A wrapped `list\nof`[JobRunner] is a type argument.\n"), [])

    def test_every_construct_that_wraps_keeps_the_line(self):
        for before in ("`a\nb`", "<b title=\"`a b`\">x</b> `a\nb`", "[guide](guide.md\n\"Guide\")", "[the\nguide](guide.md)",
                       "![a view](view.png\n\"View\")", "<b\nid=\"x\">x</b>", "first  \nsecond", "`a b` and\n`a b`"):
            self.assertEqual(unresolved(f"Use {before} with the [JobRunner].\n"), [(2, "JobRunner")], before)

    def test_a_lost_link_whose_code_name_wraps_is_found(self):
        self.assertEqual(unresolved("Returns a [`Result<Job,\nError>`] and starts the [JobRunner].\n"),
                         [(1, "`Result<Job, Error>`"), (2, "JobRunner")])

    def test_html_elements_are_matched_by_nesting(self):
        self.assertEqual(unresolved("A <code>x <code>y</code> [JobRunner]</code> runs.\n"), [])
        self.assertEqual(unresolved("A <a href=\"a.md\"><a id=\"b\"></a> [JobRunner]</a> runs.\n"), [])
        self.assertEqual(unresolved("A <code>x</code> [JobRunner] <code>y</code> runs.\n"), [(1, "JobRunner")])
        start = time.perf_counter()
        self.assertEqual(unresolved("A " + "<code>" * 4000 + " [JobRunner].\n"), [(1, "JobRunner")])
        self.assertLess(time.perf_counter() - start, 3)

    def test_brackets_inside_html_links_and_code_are_left_alone(self):
        self.assertEqual(unresolved("A <a href=\"worker.md\">[JobRunner]</a> and <code>[JobRunner]</code> run.\n"), [])
        self.assertEqual(unresolved("<a id=\"runner\"></a>A [JobRunner] runs <code>jobs.\n"), [(1, "JobRunner")])

    def test_a_long_unclosed_name_is_scanned_at_once(self):
        start = time.perf_counter()
        self.assertEqual(unresolved("Read [Aa" + "A" * 26 + "! for details and the [JobRunner].\n"), [(1, "JobRunner")])
        self.assertLess(time.perf_counter() - start, 0.5)

    def test_one_review_finding_a_page_counts_every_place(self):
        report = check({"references/queue.md": "# Queue\n\nA [`Worker`] takes jobs from the queue and hands each one "
                                               "to a [JobRunner]. A second [`Worker`] waits until the first one stops.\n",
                        "references/worker.md": "# Worker\n\nA [`Worker`](queue.md) takes jobs from the queue, runs each "
                                                "one to its end and reports the result to the caller.\n"})
        found = named(report, "unresolved_bracket")
        self.assertEqual([(f["path"], f["confidence"]) for f in found], [("references/queue.md", "review")])
        self.assertEqual(found[0]["detail"], {"count": 3, "lines": [3, 3, 3], "names": ["JobRunner", "`Worker`"]})


class CatchAllAddresses(unittest.TestCase):
    def pages(self, names, address=ADDRESS):
        return {f"references/{name}.md": f"# {name.title()}\n\nThe [`{name}`]({address}) call returns at once and "
                                         "reports its result to the handler that the caller registered.\n" for name in names}

    def test_one_address_under_five_code_names_is_found_once(self):
        found = named(check(self.pages(NAMES)), "catch_all_external_url")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["confidence"], "review")
        self.assertEqual(found[0]["path"], "references/close.md")
        detail = found[0]["detail"]
        self.assertEqual((detail["target"], detail["names"], detail["links"], detail["pages"]), (ADDRESS, 5, 5, 5))

    def test_every_form_of_a_rendered_code_link_counts(self):
        for form in ("[``{}``](" + ADDRESS + ")", "[`{}`](" + ADDRESS + " \"Library\")", "[`{}`](<" + ADDRESS + ">)", "[`{}`][library]"):
            text = "# Calls\n\nUse " + ", ".join(form.format(name) for name in NAMES) + ".\n\n[library]: " + ADDRESS + "\n"
            self.assertEqual({(name, address) for _, name, address in scan(text)[1]}, {(name, ADDRESS) for name in NAMES}, form)
        address = "https://example.org/call_(library)/{}"
        text = "Use " + ", ".join(f"[`{name}`]({address.format(name)})" for name in NAMES) + ".\n"
        self.assertEqual({found for _, _, found in scan(text)[1]}, {address.format(name) for name in NAMES})

    def test_links_in_headings_count_although_their_brackets_do_not(self):
        text = "".join(f"## [`{name}`]({ADDRESS})\n\nRuns the call.\n\n" for name in NAMES) + "## The [JobRunner]\n\nRuns jobs.\n"
        lost, links = scan(text)
        self.assertEqual((lost, [(line, name) for line, name, _ in links]), ([], [(4 * n + 1, name) for n, name in enumerate(NAMES)]))

    def test_an_escaped_bracket_in_an_address_is_the_same_address(self):
        links = ", ".join(f"[`{name}`](https://example.org/{'' if n % 2 else chr(92)}[api])" for n, name in enumerate(NAMES))
        text = f"# Calls\n\nUse {links}, each of which returns at once and reports its result to the handler.\n"
        found = named(check({"references/calls.md": text}), "catch_all_external_url")
        self.assertEqual([(f["detail"]["target"], f["detail"]["names"]) for f in found], [("https://example.org/%5Bapi%5D", 5)])

    def test_links_shown_in_code_spans_do_not_count(self):
        shown = "# Links\n\nWrite " + ", ".join(f"``[`{name}`]({ADDRESS})``" for name in NAMES) + " in the page.\n"
        self.assertEqual(scan(shown), ([], []))

    def test_fewer_names_fragments_local_pages_and_word_links_are_left_alone(self):
        repeated = {f"references/copy-{n}.md": text for n, text in enumerate(self.pages(["open"] * 1).values())}
        repeated.update(self.pages(NAMES[:4]))
        self.assertEqual(named(check(repeated), "catch_all_external_url"), [])
        self.assertEqual(named(check(self.pages(NAMES, ADDRESS + "index.html#calls")), "catch_all_external_url"), [])
        local = self.pages(NAMES, "target.md")
        local["references/target.md"] = "# Target\n\nEvery call returns at once and reports its result to the handler.\n"
        self.assertEqual(named(check(local), "catch_all_external_url"), [])
        words = {path: text.replace("`", "") for path, text in self.pages(NAMES).items()}
        self.assertEqual(named(check(words), "catch_all_external_url"), [])
        code = {path: text.replace("The [", "```text\nThe [").replace("registered.\n", "registered.\n```\n")
                for path, text in self.pages(NAMES).items()}
        self.assertEqual(named(check(code), "catch_all_external_url"), [])


class WebsiteSignsInCode(unittest.TestCase):
    def test_a_tooltip_sign_ending_a_code_line_is_website_residue(self):
        rows = page("# Join\n\nJoins the parts.\n\n```text\nfn join(parts: List) -> Output \u24d8\nwhere\n    \u24d8\n```\n")
        self.assertIn(("site_chrome", {"lines": [6, 8], "text": "\u24d8", "place": "code"}, "likely"), rows)

    def test_the_sign_as_data_or_in_prose_is_left_alone(self):
        for text in ("# Signs\n\nThe letters.\n\n```text\nsign = \"\u24d8\"\nprint(\"a\u24d8\")\n\u24d8 \u24d9 \u24da\n```\n",
                     "# Signs\n\nThe website marks an untested example with \u24d8\n"):
            self.assertEqual([row for row in page(text) if row[0] == "site_chrome"], [], text)


if __name__ == "__main__":
    unittest.main()
