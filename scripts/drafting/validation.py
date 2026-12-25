"""Structural evidence; semantic correctness still requires a recorded review."""
import posixpath
import re
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from . import markdown
from .format import check_entry, frontmatter
from .path_limits import check_paths
from .classification import classify
from .catalogs import inspect as inspect_catalog, is_language_selector
from .route_uniqueness import catalog_routes, markdown_routes, repeats, run_together
from .storage import Refusal, digest, loads, relative, require, tree, tree_digest

# The code numbers a reference file's name may end with, as in http-error-401.md: the HTTP status codes assigned in
# IANA's HTTP Status Code Registry, without the unused 306 and 418 and the temporary 104, whose registration expired.
# Any other trailing number is written as words or placed before a word: channel-one.md for channel_1,
# 2023-january.md for January 2023, python-3-10-porting.md.
APPROVED_CODE_NUMBERS = frozenset(str(code) for code in (
    100, 101, 102, 103, 200, 201, 202, 203, 204, 205, 206, 207, 208, 226, 300, 301, 302, 303, 304, 305, 307, 308,
    400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 421, 422, 423, 424,
    425, 426, 428, 429, 431, 451, 500, 501, 502, 503, 504, 505, 506, 507, 508, 510, 511))
SUSPECT_NAME = re.compile(r"-(?:[a-f0-9]{8,}|part-?\d+|(\d+))\.md$")


def suspect_name(path):
    """Whether a path ends in a hash, a part number or a number that is not an approved code number."""
    match = SUSPECT_NAME.search(path)
    return bool(match) and match.group(1) not in APPROVED_CODE_NUMBERS


def resolve(source, url, files):
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc:
        return None, None
    raw = unquote(parsed.path)
    if "\\" in raw or raw.startswith("/"):
        raise Refusal("Absolute or backslash local link")
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), raw)) if raw else source
    relative(path)
    if path not in files:
        raise Refusal("Missing local target: " + path)
    return path, unquote(parsed.fragment)


def product_folders(files):
    """A collection's product folders: each references/<product>, and each folder with its own SKILL.md."""
    found = set()
    for path in map(PurePosixPath, files):
        folders = path.parts[:-1]
        if len(folders) > 1 and folders[0] == "references":
            found.add("/".join(folders[:2]).casefold())
            if path.name == "SKILL.md":
                found.add("/".join(folders).casefold())
    return found


def research_page(path, products=()):
    """Whether a reference page is research, which is opened only when needed and has no line limit.

    A research folder makes its pages research, unless the folder is one of products, where the word names a product."""
    page = PurePosixPath(path.casefold())
    return page.name.startswith("research-") or any(
        folder.name == "research" and str(folder) not in products for folder in page.parents)


def verify_files(files, name, roots=(".",), dispositions=()):
    kind = classify(files)
    bounds = check_paths(files, collection=kind["collection"])
    errors, parsed, graph, bodies = kind["errors"] + bounds["errors"], {}, {}, {}
    def issue(path, code, detail=None):
        errors.append({"path": path, "code": code, **({"detail": detail} if detail else {})})
    if "." not in roots or len(set(roots)) != len(roots):
        issue("SKILL.md", "explicit_roots")
    root_prefixes = ["" if r == "." else relative(r) + "/" for r in roots]
    for prefix in root_prefixes:
        if prefix and not prefix.startswith("references/"):
            issue(prefix, "product_root_outside_references")
        if not prefix:
            for folder in ("references", "assets", "scripts", "evals"):
                if not any(p.startswith(folder + "/") for p in files):
                    issue(folder, "missing_root_folder")
        if prefix + "SKILL.md" not in files:
            issue(prefix, "missing_entrypoint")
    products = product_folders(files) if kind["collection"] else ()
    folded = {}
    file_names = {p.casefold() for p in files}
    directory_spellings = {}
    maximum, references, exempt = 0, 0, []
    for path, data in files.items():
        relative(path)
        parts = PurePosixPath(path).parts
        if len(parts) > 1 and parts[0] not in {"references", "assets", "scripts", "evals", ".github"}:
            issue(path, "unrecognized_root_folder")
        if path.casefold() in folded:
            issue(path, "case_collision")
        folded[path.casefold()] = path
        for depth in range(1, len(parts)):
            directory = "/".join(parts[:depth])
            key = directory.casefold()
            if key in directory_spellings and directory_spellings[key] != directory:
                issue(path, "directory_case_collision")
            directory_spellings[key] = directory
            if key in file_names:
                issue(path, "file_directory_collision")
        if suspect_name(path):
            issue(path, "suspect_ordinal_or_hash_name")
        if len(parts) > 1 and parts[-1] == ".gitkeep" and parts[-2] in {"assets", "scripts", "evals"}:
            prefix = "/".join(parts[:-2])
            if prefix:
                issue(path, "misplaced_empty_template")
        is_reference = "references" in parts[:-1]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            if is_reference and path.endswith((".md", ".json")):
                issue(path, "invalid_utf8")
            continue
        if "\r" in text or text.startswith("\ufeff"):
            issue(path, "lf_utf8_required")
        if is_reference:
            references += 1
            count = len(text.splitlines())
            maximum = max(maximum, count)
            if count > 100 and research_page(path, products):
                exempt.append(path)
            elif count > 100:
                issue(path, "reference_line_limit", str(count))
        if path.endswith(".md") and (is_reference or PurePosixPath(path).name.casefold() == "readme.md" or path in {p + "SKILL.md" for p in root_prefixes}):
            body = text
            if PurePosixPath(path).name == "SKILL.md":
                expected_name = name if path == "SKILL.md" else PurePosixPath(path).parent.name
                errors.extend(check_entry(path, text, expected_name, None))
                try:
                    _, body = frontmatter(text)
                except ValueError:
                    pass
            parsed[path] = markdown.inspect(body)
            bodies[path] = body
            if any(h["title"].casefold() == "gotchas" for h in parsed[path]["headings"]):
                issue(path, "gotchas_section")
            for finding in parsed[path]["issues"]:
                issue(path, finding["code"], str(finding))
            if is_reference and not any(line.strip() and not line.startswith("#") for line in body.splitlines()):
                issue(path, "heading_only_fragment")
    def route_target(source, url):
        try:
            return resolve(source, url, files)[0]
        except (ValueError, TypeError):
            return None  # Link errors are reported by the navigation check.
    for path, document in parsed.items():
        routes = markdown_routes(path, bodies[path], route_target)
        for code, detail in repeats(routes) + run_together(bodies[path], routes):
            issue(path, code, detail)
        graph[path] = []
        for url in document["links"]:
            try:
                destination, fragment = resolve(path, url, files)
                if destination:
                    graph[path].append(destination)
                    if fragment and destination in parsed and fragment not in parsed[destination]["anchors"]:
                        issue(path, "missing_fragment", url)
            except (ValueError, TypeError) as exc:
                issue(path, "local_link", str(exc))
        if path.endswith("SKILL.md"):
            _, body = frontmatter(files[path].decode("utf-8")) if not any(e["path"] == path and e["code"] == "frontmatter_or_layout" for e in errors) else ({}, "")
            router = body.split("# Context For Open Source", 1)[0]
            for url in markdown.inspect(router)["links"]:
                if path == "SKILL.md" and not url.startswith("references/"):
                    issue(path, "router_outside_references", url)
    for path in files:
        if is_language_selector(path, files):
            issue(path, "language_selector")
        if path.endswith(".json") and "references" in PurePosixPath(path).parts:
            try:
                destinations = inspect_catalog(path, files)
                if destinations is not None:
                    graph[path] = destinations
                    for code, detail in repeats(catalog_routes(loads(files[path].decode("utf-8")), destinations), "topic"):
                        issue(path, code, detail)
            except (ValueError, UnicodeError, KeyError, TypeError, IndexError) as exc:
                issue(path, "catalog", str(exc))
    reachable, pending = set(), ["SKILL.md"]
    while pending:
        path = pending.pop()
        if path not in reachable:
            reachable.add(path)
            pending.extend(graph.get(path, []))
    for path in parsed:
        if "references" in PurePosixPath(path).parts and path not in reachable:
            issue(path, "unreachable_reference")
    accepted = []
    for item in dispositions:
        require(isinstance(item, dict) and all(isinstance(item.get(key), str)
                for key in ("path", "code", "sha256", "reason")), "Invalid contextual disposition fields")
        require(item["code"] in {"suspect_ordinal_or_hash_name", "unrendered_component_or_literal"}, "Hard requirement cannot be waived")
        require(item["path"] in files and digest(files[item["path"]]) == item["sha256"] and item.get("reason", "").strip(), "Stale or unsupported contextual disposition")
        matches = [e for e in errors if e["path"] == item["path"] and e["code"] == item["code"]]
        require(bool(matches), "Disposition does not match a current finding")
        errors = [e for e in errors if e not in matches]
        accepted.append(item)
    return {"passed": not errors, "errors": errors, "warnings": bounds["warnings"], "path_limits": bounds["limits"],
            "skill_type": "collection" if kind["collection"] else "single", "nested_skills": kind["nested_skills"],
            "contextual_dispositions": accepted, "files": len(files), "reference_files": references,
            "line_limit": 100, "line_limit_exempt": sorted(exempt), "longest_reference": maximum, "digest": tree_digest(files),
            "not_proven": ["semantic organization", "source fidelity without mappings", "runtime behavior", "activation quality"]}


def verify(root, roots=(".",), dispositions=(), proposal=None):
    """Verify root, or with proposal, root with the proposal's files laid over it: the stage of a change to root."""
    from .layout import check_empty_directories
    files = tree(root)
    if proposal is not None:
        files.update(tree(proposal))
    report = verify_files(files, root.name, roots, dispositions)
    for folder in (root,) if proposal is None else (root, proposal):
        report["errors"].extend(check_empty_directories(folder, roots, report["warnings"]))
    report["passed"] = not report["errors"]
    return report
