# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Inspect page words or export a visible figure, including vector labels."""

import argparse
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("page", type=int, help="1-based file page")
parser.add_argument("--box", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
parser.add_argument("--png", type=Path, help="New PNG file for the selected region")
parser.add_argument("--dpi", type=int, default=216)
args = parser.parse_args()

doc = PdfReader(args.pdf)
info = doc.metadata or {}
print(len(doc.pages), info.get("/Title"), info.get("/Author"))
if not 1 <= args.page <= len(doc.pages) or args.dpi <= 0:
    parser.error("Check the file page and DPI")
with pdfplumber.open(args.pdf) as pdf:
    page = pdf.pages[args.page - 1]
    print("Page box", page.bbox)
    area = page.crop(tuple(args.box)) if args.box else page
    if args.png:
        with args.png.open("xb") as dest:
            area.to_image(resolution=args.dpi).save(dest, format="PNG")
    else:
        # Use the first words to locate a smaller region before extracting more.
        for word in area.extract_words()[:20]:
            print(word["text"], *(round(word[k], 1) for k in ("x0", "top", "x1", "bottom")))
        if args.box:
            print(area.extract_text())
