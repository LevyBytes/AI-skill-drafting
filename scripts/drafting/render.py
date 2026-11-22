"""Render explicit author decisions through one set of actual asset templates."""
import posixpath
import json
import re
from pathlib import Path, PurePosixPath
from string import Template
import yaml
from .contracts import validate
from .storage import encoded, relative, require, write_tree
from .validation import verify_files

ASSETS = Path(__file__).resolve().parents[2] / "assets"


def template(name, **values):
    return Template((ASSETS / name).read_text(encoding="utf-8")).substitute(values)


def front_matter(front):
    """Owner front matter: name and token licenses stay plain; every other text value is one double-quoted line."""
    def scalar(key, value):
        plain = key == "name" or (key == "license" and re.fullmatch(r"[A-Za-z0-9.+-]+", value))
        return value if plain else json.dumps(value, ensure_ascii=False)
    lines = []
    for key, value in front.items():
        if isinstance(value, dict):
            lines.append(f"{key}:")
            lines.extend(f"  {k}: {scalar(k, v)}" for k, v in value.items())
        else:
            lines.append(f"{key}: {scalar(key, value)}")
    text = "\n".join(lines)
    require(yaml.safe_load(text) == front, "Front matter does not round-trip")
    return text


def render(spec):
    validate("render", spec)
    require(spec.get("schema_version") == 1, "Unknown render schema")
    main = [member for member in spec["skills"] if member["root"] == "."]
    require(len(main) == 1, "One main root required")
    products = main[0].get("products", [])
    declared = [product["root"] for product in products]
    areas = [member["root"] for member in spec["skills"] if member["root"] != "."]
    require(len(set(declared)) == len(declared) and sorted(areas) == sorted(declared), "Declare each product reference area once")
    if products:
        require(main[0]["frontmatter"]["metadata"].get("skill-type") == "collection", "collection_declaration_missing")
    files, roots = {}, []
    def put(path, content):
        relative(path)
        require(path.casefold() not in {p.casefold() for p in files}, "Output collision: " + path)
        files[path] = content if isinstance(content, bytes) else content.encode("utf-8")
    for member in spec["skills"]:
        root = member["root"]
        is_main = root == "."
        require(is_main or root.startswith("references/"), "Product reference areas must be under references/")
        require(is_main or not member.get("products"), "Declare product areas on the main skill")
        prefix = "" if root == "." else relative(root) + "/"
        if is_main:
            roots.append(root)
        front = member["frontmatter"]
        require(is_main or front["name"] == PurePosixPath(root).name, "Product area name must match its folder")
        routes, entries, language_rows = [], [], []
        for item in member["topics"]:
            path = relative(item["file"])
            require(path.startswith("references/") and path.endswith(".md"), "Topic must be reference Markdown")
            path = path if is_main else path.removeprefix("references/")
            require(item["summary"].startswith("Open when "), "Expected topic trigger")
            body = template("reference.md.template", title=item["topic"], content=item["content"].rstrip())
            put(prefix + path, body)
            routes.append(f'- {item["summary"]} [{item["topic"]}]({path}).')
            entries.append({**{k: item[k] for k in ("topic", "summary", "keywords")}, "file": path})
        for row in member.get("translations", []):
            source, translated = relative(row["source"]), relative(row["file"])
            require(source.startswith("references/") and translated.startswith("references/"), "Translation source or path")
            if not is_main:
                source, translated = source.removeprefix("references/"), translated.removeprefix("references/")
            require(prefix + source in files, "Translation source or path")
            put(prefix + translated, row["content"])
            language_rows.append(f'- {row["language"]}: [{row["label"]}]({posixpath.relpath(translated, "references" if is_main else ".")}) for `{source}`.')
        for product in member.get("products", []):
            path = relative(product["root"]) + "/INDEX.md"
            require(path.startswith("references/"), "Product reference areas must be under references/")
            destination = posixpath.relpath(path, prefix or ".")
            routes.append(f'- {product["summary"]} [{product["label"]}]({destination}).')
            entries.append({"topic": product["label"], "file": destination,
                            "summary": product["summary"], "keywords": [product["label"]]})
        area = "references/" if is_main else ""
        put(prefix + area + "languages.md", template("languages.md.template", translations="\n".join(language_rows) or "No translated references are bundled. Use the linked English topics and disclose that fallback.", english="\n".join(f'- [{e["topic"]}]({posixpath.relpath(e["file"], area or ".")})' for e in entries)))
        entries.append({"topic": "Reference Language Selection", "file": area + "languages.md", "summary": "Open when you need a language version of references other than English.", "keywords": ["reference language", "translated references"]})
        put(prefix + area + "topics.json", template("catalog.json.template", owner=json.dumps(root), topics=json.dumps(entries, ensure_ascii=False, indent=2)))
        if is_main:
            put("SKILL.md", template("entrypoint.md.template", frontmatter=front_matter(front), routes="\n".join(routes), source=member["official_source"]))
            for folder in ("assets", "scripts", "evals"):
                put(folder + "/.gitkeep", b"")
        else:
            put(prefix + "INDEX.md", "\n".join(routes) + f'\n\n[Official documentation]({member["official_source"]})\n\n[Reference Language Selection](languages.md)\n')
    for path, content in spec.get("files", {}).items():
        put(path, content)
    require(roots.count(".") == 1, "One main root required")
    name = next(m["frontmatter"]["name"] for m in spec["skills"] if m["root"] == ".")
    report = verify_files(files, name, roots)
    require(report["passed"], "Rendered proposal rejected: " + str(report["errors"][:12]))
    return files, roots


def render_to(spec, output):
    files, roots = render(spec)
    write_tree(output, files)
    return {"output": str(output), "files": len(files), "roots": roots}
