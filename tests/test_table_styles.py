"""Check both table examples from a folder containing only the copied script."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pdfplumber
import pypdfium2 as pdfium


CREATE = Path(__file__).resolve().parents[1] / "pdf/examples/create"


def pixels(path):
    with pdfium.PdfDocument(path) as doc:
        return [page.render(scale=1).to_pil().tobytes() for page in doc]


def fills(page):
    return {"".join(f"{round(v * 255):02X}" for v in rect["non_stroking_color"])
            for rect in page.rects if rect["fill"]}


class TableStyles(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def render(self, script, *options):
        standalone = shutil.copyfile(CREATE / script, self.folder / script)
        if script == "multipage_table.py":
            data = "ID,Material,Area\n" + "".join(f"{i:04},Sample {i},12.50\n" for i in range(1, 81))
            args = ["data.csv", "result.pdf", "--title", "Table 1. Sample areas", "--note", "Test note."]
        else:
            data = "length_mm,width_mm\n" + "2.500,5.00\n" * 80
            args = [os.environ["PDF_TEST_FONT"], "result.pdf", "--csv", "data.csv"]
        (self.folder / "data.csv").write_text(data, encoding="utf-8")
        output = self.folder / "result.pdf"
        output.unlink(missing_ok=True)
        subprocess.run([sys.executable, standalone, *args, *options], cwd=self.folder,
                       check=True, capture_output=True, timeout=30)
        return output

    def verify_styles(self, script, *print_args):
        is_csv = script == "multipage_table.py"
        expected = ([[f"{i:04}", f"Sample {i}", "12.50"] for i in range(1, 81)] if is_csv
                    else [[str(i), "2.500", "5.00", "12.50"] for i in range(1, 81)])
        default = pixels(self.render(script))
        self.assertGreater(len(default), 2)
        for style in ("screen", "print", "academic"):
            with self.subTest(style=style):
                extra = print_args if style == "print" else ()
                path = self.render(script, "--style", style, *extra)
                if style == "screen":
                    self.assertEqual(default, pixels(path))
                with pdfplumber.open(path) as pdf:
                    rows = []
                    for page in pdf.pages:
                        text = page.extract_text()
                        self.assertIn("ID" if is_csv else "序号", text)
                        if style == "academic":
                            # Ignore the separate running header on the Chinese report.
                            rules = sorted(line["top"] for line in page.lines if line["top"] > 55)
                            self.assertEqual(len(rules), 3)
                            self.assertLess(rules[0], rules[1])
                            self.assertGreater(rules[2] - rules[1], 10)
                            self.assertFalse(fills(page))
                            # Three rules don't define a grid. Check the text in reading order.
                            rows.extend(line for line in text.splitlines() if line.endswith(" 12.50"))
                            continue
                        if style == "print":
                            self.assertEqual(fills(page), {"E2E2E2", "F2F2F2"})
                        else:
                            self.assertEqual(fills(page), {"34495E", "F4F7FA", "FFFFFF"})
                        table = page.extract_table()
                        self.assertEqual(len(table[0]), len(expected[0]))
                        rows.extend(table[1:])
                    if is_csv:
                        self.assertIn("Test note.", pdf.pages[-1].extract_text())
                    if style == "academic":
                        self.assertEqual(rows, [" ".join(row) for row in expected])
                    else:
                        self.assertEqual(rows, expected)

    def test_csv_styles(self):
        self.verify_styles("multipage_table.py", "--computed-columns", "3")
        path = self.render("multipage_table.py", "--style", "print")
        with pdfplumber.open(path) as pdf:
            self.assertEqual(fills(pdf.pages[0]), {"E2E2E2"})

    def test_invalid_computed_column(self):
        for index in ("0", "4"):
            with self.subTest(index=index):
                with self.assertRaises(subprocess.CalledProcessError) as err:
                    self.render("multipage_table.py", "--style", "print", "--computed-columns", index)
                self.assertIn(b"1-based positions", err.exception.stderr)
                self.assertFalse((self.folder / "result.pdf").exists())

    @unittest.skipUnless(os.getenv("PDF_TEST_FONT"), "optional CJK font")
    def test_report_styles(self):
        self.verify_styles("chinese_report.py")
