"""Find links that extraction lost or pointed at a general page; neither needs the source to see."""
import re
from collections import defaultdict
from .markdown import PARSER

NAME = r"[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*|\w+(?:::\w+)+"
# Cheap test on the page text before it is parsed.
CANDIDATE = re.compile(r"\[(?:`|(?:" + NAME + r")\])")
OPEN = re.compile(r"\[(?:\x00(\d+)\x00|(" + NAME + r"))\]")
# An escaped bracket is text the writer meant; this private character stands for it while the page is parsed.
ESCAPED = re.compile(r"(?<!\\)((?:\\\\)*)\\\[")
MARK = "\ue000"
# Beside these a bracket is a usage line, an optional argument, an array or an attribute.
USAGE = set("()[],=" + MARK)
# Text inside these HTML elements is a link or code already.
HTML_OPEN = re.compile(r"<(?:(a)\s[^>]*\bhref\b|(code|kbd|pre|samp)\b)", re.I)
EXTERNAL = re.compile(r"(?:https?:)?//[^#]+$", re.I)
CATCH_ALL = 5


def skipped(children):
    """Indexes of the inline tokens inside an HTML link or code element that is closed again."""
    inside, end = set(), -1
    for index, child in enumerate(children):
        opened = HTML_OPEN.match(child.content) if child.type == "html_inline" and index > end else None
        if opened:
            closing = f"</{opened[1] or opened[2]}".casefold()
            end = next((i for i in range(index + 1, len(children)) if children[i].type == "html_inline"
                        and children[i].content.casefold().startswith(closing)), -1)
            inside.update(range(index + 1, end))
    return inside


def span_lines(child, raw, position):
    """Line breaks inside a code span, which the parser turns into spaces, and where the span ends in raw."""
    if "\n" not in raw or " " not in child.content:
        found = raw.find(child.markup + child.content + child.markup, position)
        return 0, position if found < 0 else found + 2 * len(child.markup) + len(child.content)
    body = r"\s".join(re.escape(part) for part in child.content.split(" "))
    found = re.compile(f"{child.markup}\\s?{body}\\s?{child.markup}").search(raw, position)
    return (found.group().count("\n"), found.end()) if found else (0, position)


def scan(text):
    """Bracketed code names that render as plain text, and external links whose whole label is one code span.
    Both come as (line, name) and (line, name, address), without headings and code. The parser has already
    turned a bracket with a target or a definition into a link."""
    lost, links = [], []
    tokens = PARSER.parse(ESCAPED.sub(lambda m: m[1] + MARK, text))
    for index, token in enumerate(tokens):
        if token.type != "inline" or token.map is None or (index and tokens[index - 1].type == "heading_open"):
            continue
        children = token.children or []
        inside, number, position, linked = skipped(children), token.map[0] + 1, 0, 0
        flat, spans, rows = "", [], []
        for at, child in enumerate(children):
            if child.type in {"softbreak", "hardbreak"}:
                rows.append((number, flat))
                number, flat = number + 1, ""
            elif child.type == "code_inline":
                if not linked and at not in inside:
                    spans.append(child.content.replace(MARK, "\\["))
                    flat += f"\x00{len(spans) - 1}\x00"
                breaks, position = span_lines(child, token.content, position)
                if breaks:
                    rows.append((number, flat))
                    number, flat = number + breaks, "\x00"
            elif child.type == "link_open":
                linked += 1
                address = child.attrGet("href") or ""
                if [c.type for c in children[at + 1:at + 3]] == ["code_inline", "link_close"] \
                        and EXTERNAL.match(address):
                    links.append((number, children[at + 1].content.replace(MARK, "\\[").strip(), address))
            elif child.type == "link_close":
                linked -= 1
                flat += "\x01"
            elif child.type == "html_inline":
                rows.append((number, flat))
                number, flat = number + child.content.count("\n"), "\x01"
            elif not linked and at not in inside:
                flat += child.content if child.type == "text" else "\x01"
        rows.append((number, flat))
        for number, flat in rows:
            for match in OPEN.finditer(flat):
                before = flat[max(0, match.start() - 1):match.start()]
                around = before + flat[match.end():match.end() + 1]
                # Straight after a name or a code span the bracket is a subscript or a type argument.
                subscript = before == "\x00" or before == "_" or before.isalnum()
                if not set(around) & USAGE and not subscript:
                    lost.append((number, match[2] or f"`{spans[int(match[1])]}`"))
    return lost, links


def inspect(parsed, texts, add):
    """parsed names the Markdown pages; texts holds their texts."""
    targets = defaultdict(lambda: defaultdict(list))
    for path in sorted(parsed):
        if not CANDIDATE.search(texts[path]):
            continue
        lost, links = scan(texts[path])
        if lost:
            add("unresolved_bracket", path, {"count": len(lost), "lines": [n for n, _ in lost][:5],
                                             "names": sorted({name for _, name in lost})[:5]})
        for number, name, target in links:
            targets[target][name].append((path, number))
    for target, names in sorted(targets.items()):
        if len(names) >= CATCH_ALL:
            places = sorted(place for found in names.values() for place in found)
            pages = sorted({path for path, _ in places})
            add("catch_all_external_url", pages[0], {"target": target, "names": len(names), "links": len(places),
                                                     "line": places[0][1], "examples": sorted(names)[:5],
                                                     "pages": len(pages), "other_pages": pages[1:4]})
