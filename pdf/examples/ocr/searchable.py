# SPDX-License-Identifier: Apache-2.0

"""Add text layers to specified upright, image-only pages. Keep the original scans."""

import argparse
from contextlib import closing, ExitStack
from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("output", type=Path)
parser.add_argument("--pages", type=int, nargs="+", required=True, help="1-based image-only pages")
parser.add_argument("--lang", required=True, help="Installed language codes such as chi_sim+eng")
parser.add_argument("--tessdata", default=os.getenv("TESSDATA_PREFIX"))
parser.add_argument("--backend", choices=("auto", "tesseract", "tesserocr"), default="auto")
parser.add_argument("--tesseract", help="Tesseract executable (selects CLI in auto mode)")
parser.add_argument("--expect", action="append", default=[], metavar="PAGE=TEXT",
                    help="Require literal text on a selected page before saving. Repeatable.")
args = parser.parse_args()

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter, Transformation

if args.output.exists():
    parser.error("Choose a new output path")
out = PdfWriter(clone_from=PdfReader(args.pdf))
selected = sorted(set(args.pages))
expected = {}
for item in args.expect:
    number, _, value = item.partition("=")
    if not number.isdecimal() or int(number) not in selected or not value.strip():
        parser.error("Use --expect PAGE=TEXT for a selected page")
    expected.setdefault(int(number), []).append(value)
for n in selected:
    if not 1 <= n <= len(out.pages):
        parser.error(f"Invalid page {n}")
    page = out.pages[n - 1]
    if page.rotation or (page.extract_text() or "").strip():
        parser.error(f"Page {n} is rotated or already contains text. Review it separately.")

with pdfium.PdfDocument(args.pdf) as doc, ExitStack() as stack:
    api = None
    if args.backend == "tesserocr" or (
            args.backend == "auto" and not args.tesseract and args.tessdata and find_spec("tesserocr")):
        if not args.tessdata:
            parser.error("Supply --tessdata or set TESSDATA_PREFIX for tesserocr")
        try:
            from tesserocr import PyTessBaseAPI
            api = stack.enter_context(PyTessBaseAPI(path=args.tessdata, lang=args.lang))
        except (ImportError, RuntimeError) as exc:
            parser.error(f"Cannot load tesserocr or its models. Try --backend tesseract. {exc}")
        for key in ("tessedit_create_pdf", "textonly_pdf"):
            if not api.SetVariable(key, "1"):
                parser.error(f"Cannot set {key}")
    else:
        exe = shutil.which(args.tesseract or "tesseract")
        if not exe:
            parser.error("Tesseract CLI missing. Supply --tesseract PATH or use tesserocr with --tessdata.")
    for n in selected:
        # Render and process one matching full page at a time to keep memory bounded.
        with TemporaryDirectory() as tmp:
            png = Path(tmp) / "scan.png"
            base = Path(tmp) / "layer"
            with closing(doc[n - 1]) as page, closing(page.render(scale=300 / 72)) as bitmap:
                bitmap.to_pil().save(png, dpi=(300, 300))
            if api is None:
                command = [exe, str(png), str(base), "-l", args.lang, "--dpi", "300",
                           "-c", "tessedit_create_pdf=1", "-c", "textonly_pdf=1"]
                if args.tessdata:
                    command.extend(["--tessdata-dir", args.tessdata])
                if subprocess.run(command).returncode:
                    parser.error(f"OCR failed on page {n}. Check languages and pdf.ttf.")
            elif not api.ProcessPages(str(base), str(png)):
                parser.error(f"OCR failed on page {n}")
            layer = PdfReader(base.with_suffix(".pdf")).pages[0]
            if layer.images or not (layer.extract_text() or "").strip():
                raise ValueError(f"Inspect the OCR layer on page {n}")
            target = out.pages[n - 1]
            box, src = target.cropbox, layer.mediabox
            scale = Transformation().scale(float(box.width) / float(src.width),
                                           float(box.height) / float(src.height))
            target.merge_transformed_page(layer, scale.translate(float(box.left), float(box.bottom)))
            text = target.extract_text() or ""
            for i, value in enumerate(expected.get(n, []), 1):
                if value not in text:
                    parser.error(f"Expected text #{i} missing on page {n}. Review the scan before saving.")

with args.output.open("xb") as dest:
    out.write(dest)
print("Verify the OCR layer against the scans, especially names, IDs, amounts and units.", file=sys.stderr)
