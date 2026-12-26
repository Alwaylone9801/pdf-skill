# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Export tables to separate sheets, or join a confirmed continuation by page."""

import argparse
import math
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("xlsx", type=Path)
parser.add_argument("--pages", type=int, nargs="+", required=True, help="1-based file pages")
parser.add_argument("--box", type=float, nargs=4, help="left top right bottom in points")
parser.add_argument("--join", action="store_true", help="One table per page with identical header")
parser.add_argument("--borderless", action="store_true", help="Use word alignment on both axes")
for axis in ("vertical", "horizontal"):
    parser.add_argument(f"--{axis}", choices=("lines", "lines_strict", "text"),
                        help="Override the detection strategy on this axis")
parser.add_argument("--intersection-y-tolerance", type=float, default=3, help="In PDF points")
parser.add_argument("--expected-columns", type=int, help="Columns per table excluding PDF page")
parser.add_argument("--expected-rows", type=int, help="Total data rows excluding each first row")
parser.add_argument("--strict", action="store_true", help="Reject suspicious structures before saving")
empty_policy = parser.add_mutually_exclusive_group()
empty_policy.add_argument("--keep-empty-rows", action="store_true")
empty_policy.add_argument("--drop-empty-rows", action="store_true")
args = parser.parse_args()

import pdfplumber
from openpyxl import Workbook

if len(set(args.pages)) != len(args.pages):
    parser.error("List each page once")
if args.expected_columns is not None and args.expected_columns < 1:
    parser.error("Expected columns must be positive")
if args.expected_rows is not None and args.expected_rows < 0:
    parser.error("Expected rows cannot be negative")
if not math.isfinite(args.intersection_y_tolerance) or args.intersection_y_tolerance < 0:
    parser.error("Supply a finite non-negative tolerance")

strategy = "text" if args.borderless else "lines"
settings = {"vertical_strategy": args.vertical or strategy,
            "horizontal_strategy": args.horizontal or strategy,
            "intersection_y_tolerance": args.intersection_y_tolerance,
            "snap_tolerance": 3, "join_tolerance": 3}
drop_empty = args.drop_empty_rows or (settings["horizontal_strategy"] == "text"
                                      and not args.keep_empty_rows)
book = Workbook()
book.remove(book.active)
header = None
total = 0
warnings = 0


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
            label = f"Page {n} Table {i}"
            if not rows or not rows[0]:
                parser.error(f"{label} has no cells")
            columns = len(rows[0])
            if any(len(row) != columns for row in rows):
                parser.error(f"{label} has inconsistent column counts")
            if args.expected_columns is not None and columns != args.expected_columns:
                parser.error(f"{label} expected {args.expected_columns} columns, found {columns}")

            data = []
            empty = sparse = 0
            for row in rows[1:]:
                filled = sum(bool((value or "").strip()) for value in row)
                if not filled:
                    empty += 1
                    if drop_empty:
                        continue
                elif columns >= 3 and filled * 3 <= columns:
                    sparse += 1
                data.append(row)
            total += len(data)
            print(f"{label} | columns={columns} data_rows={len(data)} empty={empty} "
                  f"dropped={empty if drop_empty else 0} sparse={sparse}")
            issues = []
            if columns == 1 and args.expected_columns != 1:
                issues.append("single column")
            if empty == len(rows) - 1:
                issues.append("no populated data rows")
            if sparse:
                issues.append("sparse rows may be fragments")
            if empty and not drop_empty:
                issues.append("empty rows retained")
            if issues:
                warnings += 1
                print(f"WARNING: {label} | {', '.join(issues)}. Check against the PDF.", file=sys.stderr)

            if args.join:
                if header is None:
                    header = rows[0]
                    sheet = book.create_sheet("Joined")
                    append(sheet, ["PDF page", *header])
                if rows[0] != header or not all((h or "").strip() for h in header) or not data:
                    parser.error(f"Check the header and continuation on page {n}")
            else:
                sheet = book.create_sheet(label)
                append(sheet, rows[0])
            for row in data:
                append(sheet, [n, *row] if args.join else row)
        page.close()

print(f"Total data rows={total} | tables with warnings={warnings}")
if args.expected_rows is not None and total != args.expected_rows:
    parser.error(f"Expected {args.expected_rows} data rows, found {total}")
if args.strict and warnings:
    parser.error("Resolve table warnings before exporting in strict mode")
with args.xlsx.open("xb") as output:
    book.save(output)
