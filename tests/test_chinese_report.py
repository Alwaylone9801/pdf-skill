"""Exercise the optional Chinese report example with a local TrueType font."""

import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfReader


EXAMPLE = Path(__file__).resolve().parents[1] / "pdf/examples/create/chinese_report.py"


@unittest.skipUnless(os.getenv("PDF_TEST_FONT"), "set PDF_TEST_FONT to a CJK TrueType font")
class ChineseReportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder / "report.pdf"
        self.font = Path(os.environ["PDF_TEST_FONT"]).resolve()

    def run_example(self, *args, success=True):
        proc = subprocess.run([sys.executable, EXAMPLE, self.font, self.output, *args],
                              cwd=self.folder, capture_output=True, timeout=30)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)

    def test_demo_repeats_heading_and_preserves_all_rows(self):
        self.run_example()
        pages = PdfReader(self.output).pages
        self.assertGreater(len(pages), 1)
        numbers = []
        for n, page in enumerate(pages, 1):
            text = page.extract_text()
            self.assertIn("示例数据", text)
            self.assertIn("序号", text)
            self.assertIn(f"第 {n} 页", text)
            numbers.extend(map(int, re.findall(r"^(\d+)\s+\d+\.\d{2}\s+", text, re.M)))
        self.assertEqual(numbers, list(range(1, 49)))

    def test_csv_replaces_demo_and_protects_existing_output(self):
        source = self.folder / "measurements.csv"
        source.write_text("length_mm,width_mm\n3,4\n5,6\n", encoding="utf-8-sig")
        self.run_example("--csv", source)
        text = PdfReader(self.output).pages[0].extract_text()
        self.assertIn("测量数据", text)
        self.assertNotIn("示例数据", text)
        self.assertIn("平均面积为 21.00", text)
        saved = self.output.read_bytes()
        self.run_example(success=False)
        self.assertEqual(saved, self.output.read_bytes())

    def test_invalid_csv_does_not_fall_back_to_demo(self):
        source = self.folder / "input.csv"
        source.write_text("length_mm,width_mm\n2,\n", encoding="utf-8")
        self.run_example("--csv", source, success=False)
        self.assertFalse(self.output.exists())
