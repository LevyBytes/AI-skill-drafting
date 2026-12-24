"""Find links that extraction lost or pointed at a general page; neither needs the source to see."""
import re
from collections import defaultdict
from .markdown import PARSER

NAME = r"[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+|\w+(?:::\w+)+"
# Cheap test on a prose line before the page is parsed.
CANDIDATE = re.compile(r"\[(?:`[^`\n]+`|" + NAME + r")\](?![(\[])")
OPEN = re.compile(r"\[(?:\x00(\d+)\x00|(" + NAME + r"))\]")
# Beside these a bracket is a usage line, an optional argument, an array or an attribute.
USAGE = set("()[],=")
CODE_LINK = re.compile(r"(?<!!)\[`([^`\]]+)`\]\((https?://[^)\s#]+)\)")
CATCH_ALL = 5


def unresolved(text):
    """Line and name of each bracketed code name that renders as plain text outside headings and code.
    The parser has already turned a bracket with a target or a definition into a link."""
    found, raw, tokens = [], text.splitlines(), PARSER.parse(text)
    for index, token in enumerate(tokens):
        if token.type != "inline" or token.map is None or (index and tokens[index - 1].type == "heading_open"):
            continue
        number, flat, spans, linked, rows = token.map[0] + 1, "", [], 0, []
        for child in token.children or []:
            if child.type in {"softbreak", "hardbreak"}:
                rows.append((number, flat))
                number, flat = number + 1, ""
            elif child.type == "link_open":
                linked += 1
            elif child.type == "link_close":
                linked -= 1
                flat += "\x01"
            elif linked:
                continue
            elif child.type == "code_inline":
                spans.append(child.content)
                flat += f"\x00{len(spans) - 1}\x00"
            else:
                flat += child.content if child.type == "text" else "\x01"
        rows.append((number, flat))
        for number, flat in rows:
            for match in OPEN.finditer(flat):
                name = match[2] or f"`{spans[int(match[1])]}`"
                before = flat[max(0, match.start() - 1):match.start()]
                around = before + flat[match.end():match.end() + 1]
                # Straight after a name or a code span the bracket is a subscript or a type argument.
                subscript = before == "\x00" or before == "_" or before.isalnum()
                # A backslash before the bracket shows the writer meant the bracket itself.
                escaped = number <= len(raw) and "\\[" + name in raw[number - 1]
                if not set(around) & USAGE and not subscript and not escaped:
                    found.append((number, name))
    return found


def inspect(parsed, texts, add):
    """parsed maps each Markdown page to its split() result; texts holds the page texts."""
    targets = defaultdict(lambda: defaultdict(list))
    for path in sorted(parsed):
        prose = parsed[path][0]
        if any(CANDIDATE.search(line) for _, line in prose):
            found = unresolved(texts[path])
            if found:
                add("unresolved_bracket", path, {"count": len(found), "lines": [n for n, _ in found][:5],
                                                 "names": sorted({name for _, name in found})[:5]})
        for number, line in prose:
            for name, target in CODE_LINK.findall(line):
                targets[target][name.strip()].append((path, number))
    for target, names in sorted(targets.items()):
        if len(names) >= CATCH_ALL:
            places = sorted(place for found in names.values() for place in found)
            pages = sorted({path for path, _ in places})
            add("catch_all_external_url", pages[0], {"target": target, "names": len(names), "links": len(places),
                                                     "line": places[0][1], "examples": sorted(names)[:5],
                                                     "pages": len(pages), "other_pages": pages[1:4]})
