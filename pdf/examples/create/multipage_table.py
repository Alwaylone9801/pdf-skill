# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Flow a CSV into a multi-page A4 table. Use --font for CJK input."""

import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("csv", type=Path, help="UTF-8 CSV with a header")
parser.add_argument("output", type=Path)
parser.add_argument("--title", required=True)
parser.add_argument("--font", help="Path to an embeddable TrueType font")
args = parser.parse_args()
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


with args.output.open("xb") as dest:
    doc = SimpleDocTemplate(dest, pagesize=A4)
    # Adjust widths for the actual data. Allow for the frame's two side paddings.
    widths = [(doc.width - 12) / len(rows[0])] * len(rows[0])
    data = [[para(value) for value in row] for row in rows]
    table = LongTable(data, colWidths=widths, repeatRows=1, spaceBefore=14)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    doc.build([para(args.title, 18), table], onFirstPage=footer, onLaterPages=footer)
