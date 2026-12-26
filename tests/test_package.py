"""Check that the deployed skill remains small, self-contained and reachable."""

from pathlib import Path
import re
import unittest

SKILL = Path(__file__).resolve().parents[1] / "pdf"
ENTRY = SKILL / "SKILL.md"

# Keep this inventory independent of the notices themselves so that removing
# a notice cannot silently drop a file from the check.
ADAPTED_FILES = {
    "Modified from the Anthropic and OpenAI PDF skills": (
        "SKILL.md",
        "references/create.md",
        "references/render.md",
        "references/troubleshooting.md",
    ),
    "Modified from Anthropic's PDF skill": (
        "references/advanced.md",
        "references/extract.md",
        "references/forms.md",
        "references/javascript.md",
        "references/ocr.md",
        "references/operations.md",
        "scripts/check_bounding_boxes.py",
        "scripts/check_fillable_fields.py",
        "scripts/convert_pdf_to_images.py",
        "scripts/create_validation_image.py",
        "scripts/extract_form_field_info.py",
        "scripts/extract_form_structure.py",
        "scripts/fill_fillable_fields.py",
        "scripts/fill_static_form.py",
    ),
    "Adapted from examples in Anthropic's PDF skill": (
        "examples/advanced/inventory.py",
        "examples/create/mark.py",
        "examples/create/multipage_table.py",
        "examples/extract/find_text.py",
        "examples/extract/region.py",
        "examples/extract/tables.py",
        "examples/javascript/assemble.mjs",
        "examples/javascript/browser.mjs",
        "examples/javascript/inspect.mjs",
        "examples/javascript/report.mjs",
        "examples/operations/assemble.py",
        "examples/operations/passwords.py",
        "examples/operations/split.py",
        "examples/operations/watermark.py",
    ),
}


class PackageTests(unittest.TestCase):
    def test_standalone_license_and_notice_match_repository(self):
        for name in ("LICENSE", "NOTICE"):
            with self.subTest(name=name):
                root_text = (SKILL.parent / name).read_text(encoding="utf-8")
                bundled_text = (SKILL / (name + ".txt")).read_text(encoding="utf-8")
                self.assertTrue(root_text.strip())
                self.assertEqual(bundled_text, root_text)

    def test_upstream_links_pin_revisions(self):
        notice = (SKILL / "NOTICE.txt").read_text(encoding="utf-8")
        for owner, path in (("anthropics", "skills/pdf"), ("openai", "skills/.curated/pdf")):
            with self.subTest(owner=owner):
                base = f"https://github.com/{owner}/skills/tree/"
                self.assertRegex(notice, rf"(?m)^{re.escape(base)}[0-9a-f]{{40}}/{re.escape(path)}$")

    def test_adapted_files_keep_prominent_notices(self):
        for declaration, paths in ADAPTED_FILES.items():
            for relative in paths:
                with self.subTest(path=relative):
                    path = SKILL / relative
                    lines = path.read_text(encoding="utf-8").splitlines()
                    header = lines[:12] if path.suffix == ".md" else lines[:3]
                    self.assertTrue(
                        any(declaration in line and "NOTICE.txt" in line for line in header),
                        f"Missing modification notice near the top of {relative}",
                    )

    def test_entry_budget_and_direct_routes(self):
        text = ENTRY.read_text(encoding="utf-8")
        # A maintenance budget for this repository, measured with LF newlines.
        self.assertLessEqual(len(text), 3000)
        links = set(re.findall(r"\]\((references/[^)]+\.md)\)", text))
        # Only the create guide should bring table styling into context.
        create = (SKILL / "references/create.md").read_text(encoding="utf-8")
        self.assertIn("](table-styles.md)", create)
        self.assertIn("references/create.md", links)
        self.assertEqual(links, {p.relative_to(SKILL).as_posix()
                                 for p in (SKILL / "references").glob("*.md")
                                 if p.name != "table-styles.md"})

    def test_references_and_helpers_resolve_inside_skill(self):
        helpers = set()
        examples = set()
        for guide in SKILL.rglob("*.md"):
            text = guide.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if "://" in link or link.startswith("#"):
                    continue
                path = (guide.parent / link.split("#")[0]).resolve()
                self.assertTrue(path.is_relative_to(SKILL) and path.is_file(), (guide, link))
                if guide.parent == SKILL / "references" and path.is_relative_to(SKILL / "examples"):
                    examples.add(path)
            for ref in re.findall(r"<skill>/(scripts/[\w.-]+\.py)", text):
                path = SKILL / ref
                self.assertTrue(path.is_file(), ref)
                helpers.add(path.name)
        self.assertEqual(helpers, {p.name for p in (SKILL / "scripts").glob("*.py")})
        self.assertEqual(examples, {p for p in (SKILL / "examples").rglob("*")
                                    if p.is_file() and "__pycache__" not in p.parts})


if __name__ == "__main__":
    unittest.main()
