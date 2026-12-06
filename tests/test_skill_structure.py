import ast
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from library import Invalid, load_release, validate_links, validate_release_manifest, validate_skill


class StructureTests(unittest.TestCase):
    def test_release_and_repository_links(self):
        manifest, files = load_release()
        self.assertEqual(set(manifest["skills"]), files.keys())
        markdown = list(ROOT.glob("*.md")) + list((ROOT / "docs").glob("*.md"))
        markdown += list((ROOT / "evaluations").rglob("*.md"))
        for path in markdown:
            with self.subTest(path=path):
                validate_links(path, path.read_text(encoding="utf-8"), ROOT)

    def test_catalog_covers_the_original_48_topics(self):
        release, _ = load_release()
        rows = (ROOT / "docs" / "skill-catalog.md").read_text(encoding="utf-8").splitlines()
        mapped = {}
        for row in rows:
            if row.startswith("| `"):
                requested, target, *_ = row.split("|")[1:]
                name = requested.strip().strip("`")
                self.assertNotIn(name, mapped)
                mapped[name] = target.strip().split("]")[0].removeprefix("[")
        self.assertEqual(len(mapped), 48)
        self.assertEqual(set(mapped.values()), set(release["skills"]))
        self.assertEqual({request: target for request, target in mapped.items() if request != target}, {
            "hardware-software-debugging": "embedded-debugging",
            "watchdog-recovery": "firmware-reliability",
            "critical-thinking": "system-design-review",
        })

    def test_bad_metadata_links_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            skill = Path(folder) / "test-skill"
            skill.mkdir()
            entry = skill / "SKILL.md"
            invalid = (
                "name: wrong\ndescription: Scope", "name: test-skill\ndescription: [invalid yaml",
                "name: test-skill\nname: test-skill\ndescription: Scope",
                "name: test-skill", "name: test-skill\ndescription: [invalid, type]",
            )
            for metadata in invalid:
                with self.subTest(metadata=metadata):
                    entry.write_text(f"---\n{metadata}\n---\n# Sample\n")
                    with self.assertRaises(Invalid):
                        validate_skill(skill)
            entry.write_text("---\nname: test-skill\ndescription: Scope\n---\n[Missing](scripts/missing.py)\n")
            with self.assertRaisesRegex(Invalid, "Broken"):
                validate_skill(skill)
            entry.write_text("---\nname: test-skill\ndescription: Scope\n---\n# Sample\n[Missing](#typo)\n")
            with self.assertRaisesRegex(Invalid, "Broken Markdown anchor"):
                validate_skill(skill)
            entry.write_text("---\nname: test-skill\ndescription: Scope\n---\n# Sample\n")
            try:
                (skill / "unexpected").symlink_to(entry)
            except OSError as exc:
                if getattr(exc, "winerror", None) != 1314:
                    raise
                from _winapi import CreateJunction
                CreateJunction(str(skill), str(skill / "unexpected"))
            with self.assertRaisesRegex(Invalid, "Symlink"):
                validate_skill(skill)

    def test_markdown_anchors_through_directory_alias(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            docs = root / "source \u2603"
            docs.mkdir()
            entry = docs / "index.md"
            entry.write_text("# Local section\n", encoding="utf-8")
            (docs / "guide notes.md").write_text("# Remote section\n", encoding="utf-8")
            outside = root / "outside.md"
            outside.write_text("# Outside section\n", encoding="utf-8")
            alias = root / "docs alias \u2603"
            if os.name == "nt":
                from _winapi import CreateJunction
                CreateJunction(str(docs), str(alias))
            else:
                alias.symlink_to(docs, target_is_directory=True)

            for path in (entry, alias / entry.name):
                for boundary in (docs, alias):
                    with self.subTest(path=path, boundary=boundary):
                        validate_links(path, "[Here](#local-section) [Guide](guide%20notes.md#remote-section)", boundary)
                        for link in ("#typo", "guide%20notes.md#typo"):
                            with self.assertRaisesRegex(Invalid, "Broken Markdown anchor"):
                                validate_links(path, f"[Invalid]({link})", boundary)
                        for link in ("../outside.md#outside-section", "missing.md#section"):
                            with self.assertRaisesRegex(Invalid, "Broken or out-of-scope link"):
                                validate_links(path, f"[Invalid]({link})", boundary)
            with self.assertRaisesRegex(Invalid, "Broken or out-of-scope link"):
                validate_links(outside, "[Outside](#outside-section)", alias)

    def test_bad_profile_and_duplicate_inventory_are_rejected(self):
        release = json.loads((ROOT / "manifest.json").read_text())
        release["skills"].append(release["skills"][0])
        with self.assertRaisesRegex(Invalid, "Duplicate"):
            validate_release_manifest(release)
        release["skills"].pop()
        release["profiles"]["core"].append("physical-magic")
        with self.assertRaisesRegex(Invalid, "Invalid profile"):
            validate_release_manifest(release)

    def test_python_dependencies_are_declared(self):
        for scope in ("scripts", "skills"):
            for path in (ROOT / scope).rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                imports = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        imports.update(alias.name.split(".")[0] for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        imports.add(node.module.split(".")[0])
                local = {module.stem for module in path.parent.glob("*.py")}
                declared = {"yaml"} if scope == "scripts" else set()
                self.assertFalse(imports - sys.stdlib_module_names - local - declared, path)

    def test_evaluation_definitions(self):
        manifest, inventory = load_release()
        seen = set()
        for grade in ("skill-activation", "engineering-scenarios"):
            path = ROOT / "evaluations" / grade / "cases.json"
            cases = json.loads(path.read_text())
            self.assertGreaterEqual(len(cases), 20 if grade == "engineering-scenarios" else 1)
            for case in cases:
                with self.subTest(case=case["id"]):
                    self.assertNotIn(case["id"], seen)
                    seen.add(case["id"])
                    self.assertTrue(case["prompt"].strip())
                    self.assertIsInstance(case["expected_skills"], list)
                    self.assertLessEqual(set(case["expected_skills"]), set(manifest["skills"]))
                    for field in ("expected_behavior", "required_evidence",
                                  "common_incorrect_behavior", "evaluation_criteria"):
                        self.assertIsInstance(case[field], list)
                        self.assertTrue(case[field] and all(item.strip() for item in case[field]))
                    for resource in case.get("expected_resources", []):
                        self.assertTrue(any(
                            resource in files
                            for name, files in inventory.items() if name in case["expected_skills"]
                        ), resource)
                    self.assertEqual(case["actual_status"], "not-run")


if __name__ == "__main__":
    unittest.main()
