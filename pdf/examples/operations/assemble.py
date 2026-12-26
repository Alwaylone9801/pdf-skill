# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Assemble ordered page lists and optionally rotate selected output pages clockwise."""

import argparse
from pathlib import Path

from pypdf import PdfReader, PdfWriter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
parser.add_argument("--source", nargs=2, action="append", required=True, metavar=("PDF", "PAGES"),
                    help="Repeat as needed. Use all or 1-based lists such as 3,1,2")
parser.add_argument("--rotate", nargs=2, type=int, action="append", default=[],
                    metavar=("OUTPUT_PAGE", "DEGREES"))
args = parser.parse_args()

out = PdfWriter()
for path, spec in args.source:
    src = PdfReader(path)
    pages = None
    if spec != "all":
        try:
            numbers = [int(value) for value in spec.split(",")]
        except ValueError:
            parser.error("Use all or comma-separated page numbers")
        if any(n < 1 or n > len(src.pages) for n in numbers):
            parser.error(f"Invalid file page in {path}")
        pages = [n - 1 for n in numbers]
    out.append(src, pages=pages)
for n, degrees in args.rotate:
    if not 1 <= n <= len(out.pages) or degrees % 90:
        parser.error("Check output page and rotation in multiples of 90")
    out.pages[n - 1].rotate(degrees)

with args.output.open("xb") as dest:
    out.write(dest)
print(f"Wrote {len(out.pages)} pages")
