# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Overlay the first page of a transparent PDF, crop margins, or do both."""

import argparse
from math import isfinite
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("output", type=Path)
parser.add_argument("--mark", help="PDF containing the overlay")
parser.add_argument("--inset", type=float, default=0, help="Crop each edge by this many PDF points")
parser.add_argument("--pages", type=int, nargs="+", help="1-based pages. Omit for all pages")
args = parser.parse_args()

from pypdf import PdfReader, PdfWriter, Transformation

if not isfinite(args.inset) or args.inset < 0 or not (args.mark or args.inset):
    parser.error("Supply a mark and/or a positive inset")

out = PdfWriter(clone_from=PdfReader(args.pdf))
markers = {}
for n in dict.fromkeys(args.pages or range(1, len(out.pages) + 1)):
    if not 1 <= n <= len(out.pages):
        parser.error(f"Invalid page {n}")
    page = out.pages[n - 1]
    box = page.cropbox
    if args.inset:
        if 2 * args.inset >= min(float(box.width), float(box.height)):
            parser.error(f"Inset would remove page {n}")
        box.lower_left = (float(box.left) + args.inset, float(box.bottom) + args.inset)
        box.upper_right = (float(box.right) - args.inset, float(box.top) - args.inset)
    if not args.mark:
        continue

    # Counter-rotate only the mark. Keep the target's annotations and rotation intact.
    angle = page.rotation % 360
    if angle not in markers:
        mark = PdfWriter().add_page(PdfReader(args.mark).pages[0])
        mark.rotate(-angle)
        if mark.rotation:
            mark.transfer_rotation_to_content()
        markers[angle] = mark
    mark = markers[angle]
    src = mark.cropbox
    scale = min(float(box.width) / float(src.width), float(box.height) / float(src.height))
    dx = float(box.left) + (float(box.width) - scale * float(src.width)) / 2
    dy = float(box.bottom) + (float(box.height) - scale * float(src.height)) / 2
    move = Transformation().translate(-float(src.left), -float(src.bottom))
    page.merge_transformed_page(mark, move.scale(scale).translate(dx, dy), over=True)

with args.output.open("xb") as dest:
    out.write(dest)
