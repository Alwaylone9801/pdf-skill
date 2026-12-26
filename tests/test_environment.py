"""Test discovery without requiring PDF dependencies or installed OCR tools."""

from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "pdf/scripts/check_environment.py"
spec = spec_from_file_location("check_environment", SCRIPT)
envcheck = module_from_spec(spec)
spec.loader.exec_module(envcheck)


class EnvironmentTests(unittest.TestCase):
    def test_help_without_third_party_packages(self):
        for path in sorted(SCRIPT.parents[1].rglob("*.py")):
            with self.subTest(script=path.name):
                result = subprocess.run(
                    [sys.executable, "-E", "-S", "-B", path, "--help"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--help", result.stdout)

    def test_isolated_python_uses_no_site_packages(self):
        result = subprocess.run(
            [sys.executable, "-I", "-S", SCRIPT, "--all"], check=True,
            env={**os.environ, "PATH": "", "TESSDATA_PREFIX": ""}, capture_output=True, text=True,
        )
        for message in ("[tables]", "openpyxl  missing", "[forms]", "Pillow  missing",
                        "Image text (eng)  unavailable", "node  missing"):
            self.assertIn(message, result.stdout)

    def diagnostic(self, *args, modules=(), cli=None, response=""):
        output = StringIO()
        with patch.object(sys, "argv", [str(SCRIPT), *args]), redirect_stdout(output), \
                patch.dict(os.environ, {"TESSDATA_PREFIX": ""}), \
                patch.object(envcheck, "find_spec", lambda name: True if name in modules else None), \
                patch.object(envcheck.shutil, "which", lambda name: cli if name == cli else None), \
                patch.object(envcheck, "probe", return_value=response) as probe:
            envcheck.main()
        return output.getvalue(), probe

    def test_tables_do_not_probe_other_tasks(self):
        output, probe = self.diagnostic("--task", "tables", modules=["pdfplumber"])
        probe.assert_not_called()
        self.assertIn("pdfplumber  found", output)
        self.assertIn("openpyxl  missing", output)
        self.assertNotIn("tesseract", output)

    def test_cli_image_ocr_needs_languages_even_without_python_binding(self):
        cli = "OCR Tools/tesseract.exe"
        args = ["--task", "ocr", "--tesseract", cli, "--lang", "chi_sim+eng"]
        output, _ = self.diagnostic(*args, cli=cli, response="eng")
        self.assertIn("CLI languages missing  chi_sim", output)
        self.assertIn("Image text (chi_sim+eng)  unavailable", output)
        output, probe = self.diagnostic(*args, cli=cli, response="eng\nchi_sim\nscript\\Latin\n")
        probe.assert_called_once_with([cli, "--list-langs"])
        self.assertIn("script/Latin", output)
        self.assertIn("Image text (chi_sim+eng)  Tesseract CLI", output)
        self.assertIn("Image crop needs Pillow", output)
        self.assertIn("Selected-page PDF also needs", output)

    def test_searchable_pdf_checks_data_per_backend(self):
        modules = ["pypdf", "pypdfium2", "PIL", "tesserocr"]
        with TemporaryDirectory() as tmp:
            data = Path(tmp) / "language data"
            data.mkdir()
            args = ["--task", "ocr", "--tessdata", str(data)]
            output, _ = self.diagnostic(*args, modules=modules)
            self.assertIn("tesserocr languages missing  eng", output)
            (data / "eng.traineddata").touch()
            output, _ = self.diagnostic(*args, modules=modules)
            self.assertIn("check --tessdata and pdf.ttf", output)
            (data / "pdf.ttf").touch()
            output, probe = self.diagnostic(*args, modules=modules, cli="tesseract", response="eng")
            probe.assert_called_once_with(["tesseract", "--list-langs", "--tessdata-dir", str(data)])
            self.assertIn("Selected-page PDF  Tesseract CLI, tesserocr", output)
            output, _ = self.diagnostic("--task", "ocr", modules=modules, cli="tesseract",
                                        response=f'List of available languages in "{data}" (1):\neng')
            self.assertIn("tesserocr needs --tessdata", output)
            self.assertIn("Selected-page PDF  Tesseract CLI\n", output)


if __name__ == "__main__":
    unittest.main()
