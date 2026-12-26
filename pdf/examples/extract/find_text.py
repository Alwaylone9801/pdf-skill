# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Find literal text in a local PDF, with page numbers and bounded context."""

import argparse
import re

from pypdf import PdfReader

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("phrase", help="Literal phrase, ignoring case and whitespace runs")
parser.add_argument("--limit", type=int, default=8, help="Maximum excerpts to display")
args = parser.parse_args()
needle = " ".join(args.phrase.split())
if not needle or args.limit < 1:
    parser.error("Supply a phrase and a positive limit")
pattern = re.compile(re.escape(needle), re.IGNORECASE)

hits = 0
empty = []
for n, page in enumerate(PdfReader(args.pdf).pages, 1):
    text = " ".join((page.extract_text() or "").split())
    if not text:
        empty.append(n)
        continue
    # Search the normalized text but retain the original case for identifiers.
    for match in pattern.finditer(text):
        hits += 1
        if hits <= args.limit:
            excerpt = text[max(0, match.start() - 60):match.end() + 60]
            print(f"Page {n} | {excerpt}")

print(f"{hits} text matches, {min(hits, args.limit)} shown")
if empty:
    print(f"{len(empty)} pages without extracted text. First 20: {empty[:20]}")
