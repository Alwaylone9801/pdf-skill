# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Find literal text in a local PDF, with page numbers and bounded context."""

import argparse
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("phrase", help="Literal phrase, ignoring case and collapsing whitespace to one space")
parser.add_argument("--limit", type=int, default=8, help="Maximum excerpts to display")
parser.add_argument("--ignore-whitespace", action="store_true",
                    help="Ignore all whitespace. Check candidates for false joins across words or fields.")
args = parser.parse_args()

from pypdf import PdfReader

separator = "" if args.ignore_whitespace else " "
needle = separator.join(args.phrase.split())
if not needle or args.limit < 1:
    parser.error("Supply a phrase and a positive limit")
pattern = re.compile(re.escape(needle), re.IGNORECASE)

hits = 0
empty = []
if args.ignore_whitespace:
    print("Whitespace-insensitive candidates only. Verify word and field boundaries on the page.")
for n, page in enumerate(PdfReader(args.pdf).pages, 1):
    raw = page.extract_text() or ""
    text = separator.join(raw.split())
    if not text:
        empty.append(n)
        continue
    positions = None
    for match in pattern.finditer(text):
        hits += 1
        if hits <= args.limit:
            start, end = match.span()
            source = text
            if args.ignore_whitespace:
                # Only build the index for pages with an excerpt to display.
                if positions is None:
                    positions = [i for i, char in enumerate(raw) if not char.isspace()]
                start, end = positions[start], positions[end - 1] + 1
                source = raw
            excerpt = source[max(0, start - 60):end + 60].replace("\n", r"\n").replace("\r", r"\r")
            print(f"Page {n} | {excerpt}")

kind = "candidates" if args.ignore_whitespace else "text matches"
print(f"{hits} {kind}, {min(hits, args.limit)} shown")
if empty:
    print(f"{len(empty)} pages without extracted text. First 20: {empty[:20]}")
