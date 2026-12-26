# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Flow a CSV into a multi-page A4 table. Use --font for CJK input."""

import argparse
import csv
from io import BytesIO
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("csv", type=Path, help="UTF-8 CSV with a header")
parser.add_argument("output", type=Path)
parser.add_argument("--title", required=True)
parser.add_argument("--font", help="Path to an embeddable TrueType font")
parser.add_argument("--bold-font", help="Optional matching TrueType font for headings")
parser.add_argument("--style", choices=("screen", "print", "academic"), default="screen",
                    help="Table style (default: screen)")
parser.add_argument("--computed-columns", nargs="+", type=int, default=[], metavar="N",
                    help="Shade these 1-based result columns in print style")
parser.add_argument("--note", help="Optional note below the table")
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
if any(n < 1 or n > len(rows[0]) for n in args.computed_columns):
    parser.error("Computed columns must be 1-based positions within the CSV")

font = "Helvetica"
if args.font:
    font = "Report"
    pdfmetrics.registerFont(TTFont(font, args.font))
elif any(not value.isascii() for row in rows + [[args.title, args.note or ""]] for value in row):
    parser.error("Supply --font for non-ASCII text")
bold = font if args.font else "Helvetica-Bold"
if args.bold_font:
    pdfmetrics.registerFont(TTFont("Heading", args.bold_font))
    bold = "Heading"

screen = args.style == "screen"
academic = args.style == "academic"
ink = colors.HexColor("#243447" if screen else "#202020")
header_ink = colors.white if screen else ink


def column_alignment(heading, values):
    key = heading.strip().casefold()
    if key in {"id", "no", "no.", "#", "index", "code", "序号", "编号", "学号", "代码", "样品编号"}:
        return 1
    populated = [v.strip() for v in values if v.strip()]
    if populated and all(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?%?", v)
                         for v in populated):
        return 2
    return 0


def para(text, size=10, align=0, face=font, color=ink, **options):
    style = ParagraphStyle("Cell", fontName=face, fontSize=size, leading=size * 1.4,
                           textColor=color, alignment=align, wordWrap="CJK" if args.font else None,
                           **options)
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


class AcademicTable(LongTable):
    def draw(self):
        super().draw()
        # Each page fragment has its own height and repeated header.
        c = self.canv
        c.saveState()
        c.setStrokeColor(ink)
        c.setLineWidth(1)
        c.line(0, 0, self._width, 0)
        c.line(0, self._height, self._width, self._height)
        c.setLineWidth(0.5)
        y = self._height - self._rowHeights[0]
        c.line(0, y, self._width, y)
        c.restoreState()


def footer(c, doc):
    c.saveState()
    c.setFont(font, 9)
    c.setFillColor(ink)
    c.drawRightString(A4[0] - doc.rightMargin - 6, 36, str(doc.page))
    c.restoreState()


def column_widths(available):
    # Leave room for rounding. Tighten padding before breaking any words.
    widths = [max(pdfmetrics.stringWidth(line, bold if i == 0 else font, 10)
                  for i, value in enumerate(col) for line in value.split("\n")) + 2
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
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=args.title,
                            leftMargin=50, rightMargin=50, topMargin=52, bottomMargin=54)
    widths, padding = column_widths(doc.width - 12)  # Account for the frame's side padding.
    alignments = [column_alignment(col[0], col[1:]) for col in zip(*rows)]
    data = [[para(h, align=1, face=bold, color=header_ink) for h in rows[0]]]
    data.extend([para(v, align=a) for v, a in zip(row, alignments)] for row in rows[1:])
    table_class = AcademicTable if academic else LongTable
    table = table_class(data, colWidths=widths, repeatRows=1, spaceBefore=10 if academic else 16)
    commands = [
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), 5 if screen else 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5 if screen else 4),
        ("TOPPADDING", (0, 0), (-1, 0), 7 if screen else 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 7 if screen else 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    if screen:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495E")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5DF")),
        ])
    elif not academic:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E2E2")),
            ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#919191")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#696969")),
        ])
        for i in set(args.computed_columns):
            commands.append(("BACKGROUND", (i - 1, 1), (i - 1, -1), colors.HexColor("#F2F2F2")))
    table.setStyle(TableStyle(commands))
    title = para(args.title, 12 if academic else 18, 1 if academic else 0, bold)
    story = [title, table]
    if args.note:
        story.append(para(args.note, 9, spaceBefore=10))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    with args.output.open("xb") as dest:
        dest.write(buffer.getbuffer())
