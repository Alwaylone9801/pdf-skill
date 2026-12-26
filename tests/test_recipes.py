"""Exercise the standalone Python examples in a workspace separate from the skill."""

import csv
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from pypdf import PdfReader
from pypdf.constants import UserAccessPermissions
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "pdf" / "examples"


def fixture(path, count, label, image=None):
    c = canvas.Canvas(str(path), pagesize=(400, 500))
    c.setTitle("Field notes")
    for i in range(1, count + 1):
        c.drawString(50, 435, f"{label} {i}")
        if image:
            c.grid([50, 144, 226], [320, 344, 368, 392])
            for y, row in zip((375, 351, 327), (("Name", "Value"), ("=abc", "0"), ("Null", ""))):
                c.drawString(55, y, row[0])
                c.drawString(149, y, row[1])
            c.drawImage(str(image), 60, 160, width=200, height=120)
            c.drawString(60, 139, "Figure 1. Example")
        c.showPage()
    c.save()


class Recipes(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        img = self.d / "plot.png"
        Image.new("RGB", (100, 60), "navy").save(img)
        fixture(self.d / "input.pdf", 1, "Region", img)
        fixture(self.d / "a.pdf", 4, "A")
        fixture(self.d / "b.pdf", 2, "B")

    def run_cmd(self, *args):
        result = subprocess.run(args, cwd=self.d, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=40)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def example(self, name, *args):
        return self.run_cmd(sys.executable, "-X", "utf8", EXAMPLES / name, *args)

    def test_search_caps_display_without_losing_count(self):
        text = self.example("extract/find_text.py", "a.pdf", "a", "--limit", "1")
        self.assertIn("4 text matches, 1 shown", text)
        self.assertIn("Page 1 | A 1", text)
        self.assertNotIn("Page 2", text)

    def test_loose_search_marks_candidates_and_keeps_source_boundaries(self):
        c = canvas.Canvas(str(self.d / "wrap.pdf"))
        c.drawString(30, 700, "Notes En")
        c.drawString(30, 670, "glish 12 34")
        c.save()
        def search(query, *args):
            return self.example("extract/find_text.py", "wrap.pdf", query, *args)
        self.assertIn("0 text matches", search("English"))
        self.assertIn("1 text matches", search("En   glish"))
        self.assertIn("0 text matches", search("1234"))
        loose = search("Eng lish", "--ignore-whitespace")
        self.assertIn(r"En\nglish", loose)
        self.assertIn("1 candidates", loose)
        self.assertIn("12 34", search("1234", "--ignore-whitespace"))

    def test_text_region_metadata_and_figure(self):
        result = self.example("extract/region.py", "input.pdf", "1", "--box", "40", "40", "280", "110")
        self.assertIn("Field notes", result)
        self.assertIn("Region 1", result)
        self.example("extract/region.py", "input.pdf", "1", "--box", "40", "200", "320", "385",
                     "--png", "figure.png")
        with Image.open(self.d / "figure.png") as im:
            self.assertEqual(im.size, (840, 555))
            self.assertLess(im.convert("RGB").getpixel((300, 150))[0], 50)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "optional openpyxl")
    def test_table_export(self):
        from openpyxl import load_workbook
        self.example("extract/tables.py", "input.pdf", "table.xlsx", "--pages", "1")
        book = load_workbook(self.d / "table.xlsx")
        self.assertEqual(list(book.active.values), [("Name", "Value"), ("=abc", "0"), ("Null", None)])
        self.assertEqual(book.active["A2"].data_type, "s")
        book.close()
        fixture(self.d / "long.pdf", 2, "Data", self.d / "plot.png")
        self.example("extract/tables.py", "long.pdf", "long.xlsx", "--pages", "1", "2", "--join")
        book = load_workbook(self.d / "long.xlsx")
        self.assertEqual(list(book.active.values), [
            ("PDF page", "Name", "Value"), (1, "=abc", "0"), (1, "Null", None),
            (2, "=abc", "0"), (2, "Null", None)])
        book.close()

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "optional openpyxl")
    def test_table_guards_and_mixed_axes(self):
        from openpyxl import load_workbook
        c = canvas.Canvas(str(self.d / "shaded.pdf"), pagesize=(300, 400))
        rows = [("ID", "Name", "Score")] + [(f"S{i:02}", "Ben", "0") for i in range(20)]
        for i, row in enumerate(rows):
            y = 360 - 17 * i
            c.setFillGray(1 if i % 2 else 0.9)
            c.rect(20, y, 260, 17, fill=1, stroke=0)
            c.setFillGray(0)
            for x, value in zip((26, 100, 200), row):
                c.drawString(x, y + 4, value)
        c.save()
        for flags in (["--strict"], ["--expected-columns", "3"],
                      ["--borderless", "--expected-rows", "19"]):
            result = subprocess.run([sys.executable, EXAMPLES / "extract/tables.py",
                                     "shaded.pdf", "bad.xlsx", "--pages", "1", *flags],
                                    cwd=self.d, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"error:", result.stderr)
            self.assertFalse((self.d / "bad.xlsx").exists())
        for name, flags in (("text", ["--borderless"]),
                            ("mixed", ["--vertical", "text", "--intersection-y-tolerance", "10"])):
            out = name + ".xlsx"
            summary = self.example("extract/tables.py", "shaded.pdf", out, "--pages", "1",
                                   "--strict", "--expected-columns", "3", "--expected-rows", "20", *flags)
            self.assertIn("data_rows=20", summary)
            book = load_workbook(self.d / out)
            self.assertEqual(list(book.active.values), rows)
            book.close()

    @unittest.skipUnless(importlib.util.find_spec("openpyxl") and os.getenv("PDF_TEST_FONT"),
                         "optional openpyxl and CJK TrueType font")
    def test_chinese_table_round_trip_and_search(self):
        from openpyxl import load_workbook
        rows = [["编号", "姓名", "组别", "读数甲", "读数乙", "读数丙", "备注"]]
        for i in range(1, 49):
            rows.append([f"{i:07}", "测试员", "实验室(1)组", str(i), "0", "88",
                         "含中文、English 与数字 0426" if i % 9 == 0 else "已核"])
        with (self.d / "source.csv").open("w", encoding="utf-8-sig", newline="") as out:
            csv.writer(out).writerows(rows)
        self.example("create/multipage_table.py", "source.csv", "table.pdf",
                     "--title", "分组测量记录", "--font", os.environ["PDF_TEST_FONT"])
        pages = PdfReader(self.d / "table.pdf").pages
        self.assertGreater(len(pages), 1)
        numbers = [str(n) for n in range(1, len(pages) + 1)]
        self.example("extract/tables.py", "table.pdf", "roundtrip.xlsx", "--pages", *numbers,
                     "--join", "--strict", "--expected-columns", "7", "--expected-rows", "48")
        book = load_workbook(self.d / "roundtrip.xlsx")
        exported = list(book.active.values)
        book.close()
        self.assertEqual([list(row[1:]) for row in exported], rows)
        self.assertEqual(exported[0][0], "PDF page")
        source = [page.extract_text() for page in pages]
        for page_number, identifier, *_ in exported[1:]:
            self.assertIn(identifier, source[page_number - 1])
        for query, count in (("实验室(1)组", 48), ("English", 5)):
            result = self.example("extract/find_text.py", "table.pdf", query, "--limit", "1")
            self.assertIn(f"{count} text matches, 1 shown", result)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "optional openpyxl")
    def test_fragmented_rows_are_reported_without_guessing_a_join(self):
        from openpyxl import load_workbook
        c = canvas.Canvas(str(self.d / "fragments.pdf"))
        c.grid([30, 100, 170, 240], [300, 320, 340, 360, 380])
        for x, value in zip([34, 104, 174], ["ID", "Name", "Score"]):
            c.drawString(x, 366, value)
        c.drawString(34, 346, "001")
        c.drawString(104, 346, "Long")
        c.drawString(104, 326, "name")
        c.save()
        args = [sys.executable, EXAMPLES / "extract/tables.py", "fragments.pdf", "out.xlsx",
                "--pages", "1", "--join", "--drop-empty-rows"]
        strict = subprocess.run([*args, "--strict"], cwd=self.d, capture_output=True)
        self.assertNotEqual(strict.returncode, 0)
        self.assertIn(b"sparse rows", strict.stderr)
        self.assertFalse((self.d / "out.xlsx").exists())
        loose = subprocess.run(args, cwd=self.d, check=True, capture_output=True)
        self.assertIn(b"dropped=1 sparse=1", loose.stdout)
        self.assertIn(b"WARNING", loose.stderr)
        book = load_workbook(self.d / "out.xlsx")
        self.assertEqual(list(book.active.values)[1:], [
            (1, "001", "Long", None), (1, None, "name", None)])
        book.close()

    def test_page_selection_and_rotation(self):
        self.example("operations/assemble.py", "merged.pdf", "--source", "a.pdf", "1,3,4",
                     "--source", "b.pdf", "all", "--rotate", "1", "90")
        self.example("operations/split.py", "a.pdf", "parts", "--size", "3")
        merged = PdfReader(self.d / "merged.pdf")
        self.assertEqual([p.extract_text().strip() for p in merged.pages],
                         ["A 1", "A 3", "A 4", "B 1", "B 2"])
        self.assertEqual([p.rotation for p in merged.pages], [90, 0, 0, 0, 0])
        self.assertEqual(len(PdfReader(self.d / "parts/part-0001.pdf").pages), 3)
        self.assertEqual(PdfReader(self.d / "parts/part-0002.pdf").pages[0].extract_text().strip(), "A 4")

    def test_rejects_overwrite_and_invalid_page_before_output(self):
        source = self.d / "a.pdf"
        original = source.read_bytes()
        for output, page in (("a.pdf", "1"), ("invalid.pdf", "0")):
            with self.subTest(output=output):
                result = subprocess.run(
                    [sys.executable, EXAMPLES / "operations/assemble.py",
                     output, "--source", "a.pdf", page], cwd=self.d, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
        self.assertEqual(source.read_bytes(), original)
        self.assertFalse((self.d / "invalid.pdf").exists())

    def test_crop_and_mark(self):
        self.example("create/mark.py", "mark.pdf", "DRAFT")
        self.example("operations/watermark.py", "a.pdf", "marked.pdf", "--mark", "mark.pdf",
                     "--inset", "12", "--pages", "1")
        pages = PdfReader(self.d / "marked.pdf").pages
        self.assertEqual(list(pages[0].cropbox), [12, 12, 388, 488])
        self.assertIn("DRAFT", pages[0].extract_text())
        self.assertEqual(list(pages[1].cropbox), [0, 0, 400, 500])
        self.assertEqual(pages[1].extract_text().strip(), "A 2")

    def test_watermark_on_rotated_pages(self):
        import pdfplumber
        self.example("operations/assemble.py", "rotated.pdf", "--source", "a.pdf", "all",
                     "--rotate", "2", "90", "--rotate", "3", "180", "--rotate", "4", "270")
        self.example("create/mark.py", "stamp.pdf", "DRAFT")
        self.example("operations/watermark.py", "rotated.pdf", "result.pdf", "--mark", "stamp.pdf")
        with pdfplumber.open(self.d / "result.pdf") as pdf:
            for i, page in enumerate(pdf.pages):
                self.assertEqual(page.rotation, i * 90)
                word = next(w for w in page.extract_words() if w["text"] == "DRAFT")
                self.assertTrue(word["upright"])
                self.assertAlmostEqual((word["x0"] + word["x1"]) / 2, page.width / 2, delta=2)
                self.assertAlmostEqual((word["top"] + word["bottom"]) / 2, page.height / 2, delta=10)

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional pypdf crypto extra")
    def test_password_and_authorized_copy(self):
        # Replace the local prompt with disposable fixture inputs.
        runner = """import getpass, sys, runpy
answers = iter(["reader-example", "owner-example"] if sys.argv[2] == "protect" else ["owner-example"])
getpass.getpass = lambda prompt: next(answers)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")"""
        command = [sys.executable, "-c", runner, EXAMPLES / "operations/passwords.py"]
        self.run_cmd(*command, "protect", "a.pdf", "protected.pdf", "--no-print")
        protected = PdfReader(self.d / "protected.pdf")
        self.assertTrue(protected.is_encrypted)
        self.assertTrue(protected.decrypt("reader-example"))
        self.assertFalse(protected.user_access_permissions & UserAccessPermissions.PRINT)
        self.run_cmd(*command, "open-copy", "protected.pdf", "unprotected.pdf")
        plain = PdfReader(self.d / "unprotected.pdf")
        self.assertFalse(plain.is_encrypted)
        self.assertEqual(plain.pages[0].extract_text().strip(), "A 1")

    def test_report_page_breaks(self):
        (self.d / "data.csv").write_text("Sample,Area\n" + "".join(
            f"{n},{n * 0.13:.2f}\n" for n in range(1, 81)), encoding="utf-8")
        self.example("create/multipage_table.py", "data.csv", "report.pdf", "--title", "Sample areas")
        pages = PdfReader(self.d / "report.pdf").pages
        self.assertGreater(len(pages), 1)
        for i, page in enumerate(pages, 1):
            lines = page.extract_text().splitlines()
            self.assertIn("Sample", " ".join(lines))
            self.assertIn(str(i), lines)
        self.assertIn("10.40", pages[-1].extract_text())

    @unittest.skipUnless(os.getenv("PDF_TEST_FONT"), "optional PDF_TEST_FONT CJK TrueType path")
    def test_cjk(self):
        shutil.copyfile(os.environ["PDF_TEST_FONT"], self.d / "body.ttf")
        (self.d / "data.csv").write_text("名称,编号\n样本,001\n", encoding="utf-8-sig")
        self.example("create/multipage_table.py", "data.csv", "cjk.pdf", "--title", "中文排版示例",
                     "--font", "body.ttf")
        self.assertIn("中文排版示例", PdfReader(self.d / "cjk.pdf").pages[0].extract_text())

    @unittest.skipUnless(all(shutil.which(c) for c in ("pdfimages", "pdftotext", "pdftoppm")),
                         "optional Poppler command-line tools")
    def test_poppler(self):
        (self.d / "images").mkdir()
        self.run_cmd("pdfimages", "-f", "1", "-l", "1", "-p", "-all", "input.pdf", "images/img")
        pics = list((self.d / "images").glob("*"))
        self.assertEqual(len(pics), 1)
        with Image.open(pics[0]) as image:
            self.assertEqual(image.size, (100, 60))
        self.run_cmd("pdftotext", "-bbox-layout", "input.pdf", "words.html")
        self.assertIn("Region", (self.d / "words.html").read_text(encoding="utf-8"))
        self.run_cmd("pdftoppm", "-f", "3", "-l", "4", "-jpeg", "-jpegopt", "quality=85",
                     "-r", "100", "a.pdf", "preview")
        self.assertEqual(len(list(self.d.glob("preview*.jpg"))), 2)

    def test_render_records_dpi_metadata(self):
        render = ROOT / "pdf" / "scripts" / "convert_pdf_to_images.py"
        for dpi in (144, 300):
            with self.subTest(dpi=dpi):
                self.run_cmd(sys.executable, render, "input.pdf", str(dpi), "--dpi", str(dpi))
                with Image.open(self.d / str(dpi) / "page_1.png") as image:
                    self.assertAlmostEqual(image.info["dpi"][0], dpi, delta=0.1)
                    self.assertAlmostEqual(image.info["dpi"][1], dpi, delta=0.1)

    def test_batch_isolates_a_damaged_document(self):
        batch = self.d / "inputs"
        batch.mkdir()
        shutil.copyfile(self.d / "a.pdf", batch / "a.pdf")
        (batch / "bad.pdf").write_bytes(b"not a PDF")
        shutil.copyfile(self.d / "b.pdf", batch / "c.pdf")
        self.example("advanced/inventory.py", "inputs", "inventory.jsonl")
        rows = [json.loads(row) for row in (self.d / "inventory.jsonl").read_text().splitlines()]
        self.assertEqual([r["file"] for r in rows if "error" in r], ["bad.pdf"])
        self.assertEqual([r["page"] for r in rows if "chars" in r], [1, 2, 3, 4, 1, 2])

    @unittest.skipUnless(importlib.util.find_spec("pikepdf"), "optional pikepdf")
    def test_optimization_and_structural_recovery(self):
        import pikepdf
        self.example("advanced/optimize.py", "input.pdf", "compact.pdf")
        self.example("advanced/optimize.py", "input.pdf", "web.pdf", "--web")
        # Point startxref at the wrong offset. The pages themselves are intact.
        source = (self.d / "input.pdf").read_bytes()
        damaged = re.sub(rb"startxref\s+\d+", b"startxref\n1", source)
        self.assertNotEqual(source, damaged)
        (self.d / "damaged.pdf").write_bytes(damaged)
        with self.assertRaises(pikepdf.PdfError):
            pikepdf.open(self.d / "damaged.pdf", attempt_recovery=False)
        self.example("advanced/recover.py", "damaged.pdf", "recovered.pdf")
        for name in ("recovered.pdf", "web.pdf", "compact.pdf"):
            with pikepdf.open(self.d / name, attempt_recovery=False) as pdf:
                self.assertEqual(pdf.check_pdf_syntax(), [])
            page = PdfReader(self.d / name).pages[0]
            self.assertIn("Region 1", page.extract_text())
            self.assertEqual(len(page.images), 1)

    @unittest.skipUnless(os.getenv("PDF_TEST_TESSDATA") and importlib.util.find_spec("tesserocr"),
                         "optional tesserocr, eng.traineddata and pdf.ttf")
    def test_add_searchable_scan_to_mixed_pdf(self):
        self.check_searchable("--backend", "tesserocr", "--tessdata", os.environ["PDF_TEST_TESSDATA"])

    @unittest.skipUnless(os.getenv("PDF_TEST_TESSERACT"), "optional Tesseract CLI")
    def test_cli_recognition_and_searchable_scan(self):
        exe = os.environ["PDF_TEST_TESSERACT"]
        self.check_searchable("--tesseract", exe)
        # With site packages disabled, a full image only needs the CLI.
        command = [sys.executable, "-I", "-S", EXAMPLES / "ocr/recognize.py", "img/page_1.png"]
        flags = ["--lang", "eng", "--tesseract", exe, "--min-confidence", "80", "--line"]
        for expected in ("no-such-label", "8135"):
            result = subprocess.run([*command, "result.txt", *flags, "--expect", expected],
                                    cwd=self.d, capture_output=True)
            self.assertIn(b"Low-confidence words", result.stderr)
            if expected == "8135":
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("8135", (self.d / "result.txt").read_text(encoding="utf-8"))
            else:
                self.assertIn(b"Expected text", result.stderr)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.d / "result.txt").exists())
        self.run_cmd(exe, "img/page_1.png", "control", "-l", "eng", "--psm", "7", "--dpi", "300")
        self.run_cmd(*command, "explicit.txt", *flags, "--dpi", "300")
        control = (self.d / "control.txt").read_text(encoding="utf-8").strip()
        for output in ("result.txt", "explicit.txt"):
            self.assertEqual((self.d / output).read_text(encoding="utf-8").strip(), control)

    def check_searchable(self, *options):
        from pypdf import PdfWriter
        # Rasterize a synthetic label so the third page initially has no text.
        render = ROOT / "pdf" / "scripts" / "convert_pdf_to_images.py"
        c = canvas.Canvas(str(self.d / "label.pdf"), pagesize=(400, 200))
        c.setFont("Helvetica", 28)
        c.drawString(50, 117, "Invoice number 8135")
        c.save()
        self.run_cmd(sys.executable, render, "label.pdf", "img", "--dpi", "300")
        c = canvas.Canvas(str(self.d / "image.pdf"), pagesize=(400, 200))
        c.drawImage(str(self.d / "img" / "page_1.png"), 0, 0, width=400, height=200)
        c.save()
        writer = PdfWriter()
        writer.append(self.d / "b.pdf")
        writer.append(self.d / "image.pdf")
        writer.write(self.d / "input.pdf")
        self.run_cmd(sys.executable, render, "input.pdf", "scans", "--dpi", "300", "--pages", "3")
        args = ["input.pdf", "searchable.pdf", "--pages", "3", "--lang", "eng", *options]
        failed = subprocess.run([sys.executable, EXAMPLES / "ocr/searchable.py", *args,
                                 "--expect", "3=missing-token"], cwd=self.d, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b"Expected text", failed.stderr)
        self.assertFalse((self.d / "searchable.pdf").exists())
        self.example("ocr/searchable.py", *args, "--expect", "3=8135")
        pages = PdfReader(self.d / "searchable.pdf").pages
        self.assertEqual(len(pages), 3)
        self.assertEqual(pages[1].extract_text().strip(), "B 2")
        self.assertIn("8135", pages[2].extract_text())
        self.run_cmd(sys.executable, render, "searchable.pdf", "check", "--dpi", "300", "--pages", "3")
        with Image.open(self.d / "scans/page_3.png") as old, Image.open(self.d / "check/page_3.png") as new:
            self.assertEqual(old.size, new.size)
            self.assertTrue(old.tobytes() == new.tobytes(), "The OCR layer changed the visible scan")

    @unittest.skipUnless(os.getenv("PDF_TEST_FONT") and os.getenv("PDF_TEST_TESSDATA")
                         and importlib.util.find_spec("tesserocr"), "optional CJK OCR fixture")
    def test_chinese_single_line_ocr(self):
        from PIL import ImageDraw, ImageFont
        models = Path(os.environ["PDF_TEST_TESSDATA"])
        if not (models / "chi_sim.traineddata").is_file():
            self.skipTest("optional chi_sim language data")
        text = "合同编号 8135"
        image = Image.new("RGB", (1640, 630), "white")
        font = ImageFont.truetype(os.environ["PDF_TEST_FONT"], 96)
        ImageDraw.Draw(image).text((100, 180), text, font=font, fill="black")
        image.save(self.d / "sample.png")
        self.example("ocr/recognize.py", "sample.png", "text.txt", "--lang", "chi_sim+eng",
                     "--line", "--tessdata", models, "--min-confidence", "80", "--expect", "8135")
        result = (self.d / "text.txt").read_text(encoding="utf-8")
        self.assertEqual("".join(result.split()), text.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
