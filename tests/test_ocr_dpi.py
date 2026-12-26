"""Inspect DPI passed to each OCR backend independently of recognition quality."""

from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "pdf/examples/ocr/recognize.py"
CROP = ("--box", "1", "2", "41", "22")


class OCRResolution(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def recognize(self, backend, *options, tagged=True):
        source = self.folder / "scan.png"
        target = self.folder / "draft.txt"
        image = Image.new("RGB", (60, 30), "white")
        image.save(source, **({"dpi": (240, 240)} if tagged else {}))
        argv = [str(SCRIPT), str(source), str(target), "--lang", "eng", "--backend", backend,
                "--tessdata", str(self.folder), *options]
        with patch.object(sys, "argv", argv), redirect_stderr(StringIO()):
            runpy.run_path(str(SCRIPT), run_name="__main__")
        self.assertEqual(target.read_text(encoding="utf-8"), "sample")
        target.unlink()

    def test_cli_crop_uses_original_dpi_unless_overridden(self):
        def respond(command):
            Path(command[2]).with_suffix(".txt").write_text("sample", encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)

        for tagged, options, expected in [(True, CROP, "240"), (True, (*CROP, "--dpi", "300"), "300"),
                                          (False, CROP, None), (False, ("--dpi", "144"), "144")]:
            with self.subTest(tagged=tagged, options=options), patch("shutil.which", return_value="ocr"), \
                    patch("subprocess.run", side_effect=respond) as engine:
                self.recognize("tesseract", *options, tagged=tagged)
                command = engine.call_args.args[0]
                dpi = command[command.index("--dpi") + 1] if "--dpi" in command else None
                self.assertEqual(dpi, expected)

    def test_binding_sets_resolution_after_image(self):
        for tagged, options, expected in [(True, (), 240), (True, (*CROP, "--dpi", "300"), 300),
                                          (True, CROP, 240), (False, CROP, None)]:
            module = MagicMock()
            api = module.PyTessBaseAPI.return_value.__enter__.return_value
            api.GetUTF8Text.return_value = "sample"
            with self.subTest(tagged=tagged, options=options), patch.dict(sys.modules, tesserocr=module):
                self.recognize("tesserocr", *options, tagged=tagged)
                if expected is None:
                    api.SetSourceResolution.assert_not_called()
                else:
                    api.SetSourceResolution.assert_called_once_with(expected)
                    self.assertEqual([call[0] for call in api.method_calls],
                                     ["SetImage", "SetSourceResolution", "GetUTF8Text"])

    def test_reject_invalid_dpi_before_ocr(self):
        for value in ("0", "-1", "abc", "2147483648"):
            with self.subTest(value=value), patch("subprocess.run") as engine:
                with self.assertRaises(SystemExit) as error:
                    self.recognize("tesseract", "--dpi", value)
                self.assertEqual(error.exception.code, 2)
                engine.assert_not_called()
                self.assertFalse((self.folder / "draft.txt").exists())
