# SPDX-License-Identifier: Apache-2.0

"""Add text layers to specified upright, image-only pages. Keep the original scans."""

import argparse
from contextlib import closing
import os
from pathlib import Path
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("output", type=Path)
parser.add_argument("--pages", type=int, nargs="+", required=True, help="1-based image-only pages")
parser.add_argument("--lang", required=True, help="Installed language codes such as chi_sim+eng")
parser.add_argument("--tessdata", default=os.getenv("TESSDATA_PREFIX"))
args = parser.parse_args()

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter, Transformation
from tesserocr import PyTessBaseAPI

if not args.tessdata:
    parser.error("Supply --tessdata or set TESSDATA_PREFIX")
if args.output.exists():
    parser.error("Choose a new output path")
out = PdfWriter(clone_from=PdfReader(args.pdf))
selected = sorted(set(args.pages))
for n in selected:
    if not 1 <= n <= len(out.pages):
        parser.error(f"Invalid page {n}")
    page = out.pages[n - 1]
    if page.rotation or (page.extract_text() or "").strip():
        parser.error(f"Page {n} is rotated or already contains text. Review it separately.")

with pdfium.PdfDocument(args.pdf) as doc, PyTessBaseAPI(path=args.tessdata, lang=args.lang) as api:
    for key in ("tessedit_create_pdf", "textonly_pdf"):
        if not api.SetVariable(key, "1"):
            raise RuntimeError(key)
    for n in selected:
        # Render and process one matching full page at a time to keep memory bounded.
        with TemporaryDirectory() as tmp:
            png = Path(tmp) / "scan.png"
            base = Path(tmp) / "layer"
            with closing(doc[n - 1]) as page, closing(page.render(scale=300 / 72)) as bitmap:
                bitmap.to_pil().save(png, dpi=(300, 300))
            if not api.ProcessPages(str(base), str(png)):
                raise RuntimeError(f"OCR failed on page {n}")
            layer = PdfReader(base.with_suffix(".pdf")).pages[0]
            if layer.images or not (layer.extract_text() or "").strip():
                raise ValueError(f"Inspect the OCR layer on page {n}")
            target = out.pages[n - 1]
            box, src = target.cropbox, layer.mediabox
            scale = Transformation().scale(float(box.width) / float(src.width),
                                           float(box.height) / float(src.height))
            target.merge_transformed_page(layer, scale.translate(float(box.left), float(box.bottom)))

with args.output.open("xb") as dest:
    out.write(dest)
