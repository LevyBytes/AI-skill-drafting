"""Product reference areas use one main skill and shared purpose folders."""
import copy
import json
import unittest
from support import spec
from test_classification import collection_spec
from drafting.markdown import inspect
from drafting.render import render
from drafting.validation import verify_files


class CollectionRoutes(unittest.TestCase):
    def add_route(self, files, destination):
        body = files["SKILL.md"].decode()
        marker = "# Context For Open Source\n"
        files["SKILL.md"] = body.replace(marker, f"- Open when selecting this capability. [Capability]({destination}).\n\n" + marker).encode()

    def test_renderer_routes_to_product_reference_indexes(self):
        value = collection_spec()
        child = copy.deepcopy(spec("product-two")["skills"][0])
        child["root"] = "references/product-two"
        value["skills"].append(child)
        value["skills"][0]["products"].append({"root": child["root"], "label": "Second product", "summary": "Open when using the second product."})
        files, roots = render(value)
        router = files["SKILL.md"].decode().split("# Context For Open Source", 1)[0]
        self.assertEqual(inspect(router)["links"], ["references/service-setup.md", "references/product-one/INDEX.md", "references/product-two/INDEX.md"])
        self.assertEqual(roots, ["."])
        self.assertEqual([p for p in files if p.endswith("SKILL.md")], ["SKILL.md"])
        self.assertTrue(verify_files(files, "example-skill")["passed"])

    def test_product_topics_do_not_gain_an_extra_references_layer(self):
        files, _ = render(collection_spec())
        self.assertIn("references/product-one/service-setup.md", files)
        self.assertNotIn("references/product-one/references/service-setup.md", files)
        self.assertFalse(any(p.startswith("product-one/") for p in files))

    def test_scaffold_exists_only_at_main_root(self):
        files, _ = render(collection_spec())
        self.assertEqual({p for p in files if p.endswith(".gitkeep")}, {"assets/.gitkeep", "scripts/.gitkeep", "evals/.gitkeep"})

    def test_catalog_resolves_inside_its_product_area(self):
        files, _ = render(collection_spec())
        catalog = json.loads(files["references/product-one/topics.json"])
        self.assertEqual(catalog["owner"], "references/product-one")
        self.assertEqual([t["file"] for t in catalog["topics"]], ["service-setup.md"])

    def test_root_cannot_route_outside_references(self):
        for target in ("scripts/action.py", "product-one/SKILL.md", "https://example.test/SKILL.md"):
            files, _ = render(collection_spec())
            self.add_route(files, target)
            self.assertIn("router_outside_references", {e["code"] for e in verify_files(files, "example-skill")["errors"]})

    def test_external_product_scaffold_is_rejected_even_when_explicit(self):
        files, _ = render(collection_spec())
        child, _ = render(spec("product-one"))
        files.update({"product-one/" + p: value for p, value in child.items()})
        errors = {e["code"] for e in verify_files(files, "example-skill", [".", "product-one"])["errors"]}
        self.assertTrue({"nested_skill_outside_references", "product_root_outside_references", "unrecognized_root_folder"} <= errors)

    def test_render_rejects_product_roots_outside_references(self):
        value = collection_spec()
        value["skills"][1]["root"] = value["skills"][0]["products"][0]["root"] = "product-one"
        with self.assertRaisesRegex(ValueError, "Invalid render input"):
            render(value)

    def test_undeclared_product_area_is_rejected(self):
        value = collection_spec()
        value["skills"][0]["products"] = []
        with self.assertRaisesRegex(ValueError, "Declare each product"):
            render(value)

    def test_renderer_writes_no_language_selector(self):
        files, _ = render(collection_spec())
        self.assertFalse(any(p.endswith("languages.md") for p in files))
        self.assertNotIn(b"Language Translations", files["SKILL.md"])
        self.assertNotIn(b"languages.md", files["references/product-one/INDEX.md"])
        value = collection_spec()
        value["skills"][1]["translations"] = [{"source": "references/service-setup.md", "file": "references/es/service-setup.md", "language": "Spanish", "label": "Configuracion", "content": "Configura el servicio.\n"}]
        with self.assertRaisesRegex(ValueError, "Invalid render input"):
            render(value)
