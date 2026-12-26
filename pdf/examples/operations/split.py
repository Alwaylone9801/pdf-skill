# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Split into numbered PDFs in a new folder. Keep a final shorter group."""

import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("directory", type=Path)
parser.add_argument("--size", type=int, default=1, help="Pages per output, default 1")
args = parser.parse_args()

from pypdf import PdfReader, PdfWriter

if args.size < 1:
    parser.error("Group size must be positive")
src = PdfReader(args.pdf)
args.directory.mkdir()
for first in range(0, len(src.pages), args.size):
    part = PdfWriter()
    part.append(src, pages=(first, min(first + args.size, len(src.pages))))
    part.write(args.directory / f"part-{first // args.size + 1:04}.pdf")
