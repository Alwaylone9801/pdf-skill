# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Flow a CSV into a multi-page A4 table. Use --font for CJK input."""

import argparse
import csv
from io import BytesIO
from pathlib import Path
import sys
from xml.sax.saxutils import escape

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("csv", type=Path, help="UTF-8 CSV with a header")
parser.add_argument("output", type=Path)
parser.add_argument("--title", required=True)
parser.add_argument("--font", help="Path to an embeddable TrueType font")
args = parser.parse_args()

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

with args.csv.open(encoding="utf-8-sig", newline="") as src:
    rows = [row for row in csv.reader(src) if row]
if len(rows) < 2 or any(len(row) != len(rows[0]) for row in rows):
    parser.error("Expected a header and data rows of equal width")

font = "Helvetica"
if args.font:
    font = "Report"
    pdfmetrics.registerFont(TTFont(font, args.font))
elif any(not value.isascii() for row in rows + [[args.title]] for value in row):
    parser.error("Supply --font for non-ASCII text")


def para(text, size=10):
    style = ParagraphStyle("Cell", fontName=font, fontSize=size, leading=size * 1.4,
                           wordWrap="CJK" if args.font else None)
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def footer(c, doc):
    c.saveState()
    c.setFont(font, 9)
    c.drawRightString(A4[0] - doc.rightMargin, 36, str(doc.page))
    c.restoreState()


def column_widths(available):
    # Leave room for rounding. Tighten padding before breaking any words.
    widths = [max(pdfmetrics.stringWidth(line, font, 10)
                  for value in col for line in value.split("\n")) + 2
              for col in zip(*rows)]
    padding = min(6, max(3, (available - sum(widths)) / (2 * len(widths))))
    widths = [w + 2 * padding for w in widths]
    if sum(widths) <= available + 1e-6:
        extra = (available - sum(widths)) / len(widths)
        return [w + extra for w in widths], padding

    # Cap only the widest columns. A long note should not squeeze short IDs.
    remaining = available
    for count, width in enumerate(sorted(widths), 1):
        cap = remaining / (len(widths) - count + 1)
        if width >= cap:
            break
        remaining -= width
    if cap < 25:
        parser.error("Too many columns for portrait A4. Split the table or adapt the page size.")
    wrapped = [str(i) for i, w in enumerate(widths, 1) if w > cap]
    print("Check wrapping in column(s) " + ", ".join(wrapped), file=sys.stderr)
    return [min(width, cap) for width in widths], padding


if args.output.exists():
    parser.error("Choose a new output path")
with BytesIO() as buffer:
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    widths, padding = column_widths(doc.width - 12)  # Account for the frame's side padding.
    data = [[para(value) for value in row] for row in rows]
    table = LongTable(data, colWidths=widths, repeatRows=1, spaceBefore=14)
    table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9fb1c6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    doc.build([para(args.title, 18), table], onFirstPage=footer, onLaterPages=footer)
    with args.output.open("xb") as dest:
        dest.write(buffer.getbuffer())
