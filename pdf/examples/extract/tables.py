# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Export tables to separate sheets, or join a confirmed continuation by page."""

import argparse
from pathlib import Path

import pdfplumber
from openpyxl import Workbook

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("xlsx", type=Path)
parser.add_argument("--pages", type=int, nargs="+", required=True, help="1-based file pages")
parser.add_argument("--box", type=float, nargs=4, help="left top right bottom in points")
parser.add_argument("--join", action="store_true", help="One table per page with identical header")
parser.add_argument("--borderless", action="store_true", help="Use word alignment on both axes")
args = parser.parse_args()
if len(set(args.pages)) != len(args.pages):
    parser.error("List each page once")

strategy = "text" if args.borderless else "lines"
settings = {"vertical_strategy": strategy, "horizontal_strategy": strategy,
            "snap_tolerance": 3, "join_tolerance": 3}
book = Workbook()
book.remove(book.active)
header = None


def append(sheet, row):
    if any(isinstance(v, str) and len(v) > 32767 for v in row):
        raise ValueError("A cell exceeds Excel's text limit")
    sheet.append(row)
    for cell in sheet[sheet.max_row]:
        if cell.data_type in {"f", "e"}:
            cell.data_type = "s"  # keep source formulas and error-like text literal


with pdfplumber.open(args.pdf) as pdf:
    for n in args.pages:
        if not 1 <= n <= len(pdf.pages):
            parser.error(f"Invalid page {n}")
        page = pdf.pages[n - 1]
        area = page.crop(tuple(args.box)) if args.box else page
        tables = area.extract_tables(settings)
        if not tables or (args.join and len(tables) != 1):
            parser.error(f"Check page {n} and table bounds. Found {len(tables)} tables")
        for i, rows in enumerate(tables, 1):
            if not args.join:
                sheet = book.create_sheet(f"Page {n} Table {i}")
                for row in rows:
                    append(sheet, row)
                continue
            if header is None:
                header = rows[0]
                sheet = book.create_sheet("Joined")
                append(sheet, ["PDF page", *header])
            if rows[0] != header or not all(header) or len(rows) < 2:
                parser.error(f"Check the header and continuation on page {n}")
            for row in rows[1:]:
                if len(row) != len(header):
                    parser.error(f"Different column count on page {n}")
                append(sheet, [n, *row])
        page.close()

with args.xlsx.open("xb") as output:
    book.save(output)
