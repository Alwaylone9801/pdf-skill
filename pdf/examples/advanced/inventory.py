# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Write per-page text lengths and per-file failures to a local JSONL file."""

import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path, help="Input folder, non-recursive")
parser.add_argument("log", type=Path)
args = parser.parse_args()

import pdfplumber

files = sorted(p for p in args.directory.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
if not files:
    parser.error("No input PDFs found")
failed = 0
with args.log.open("x", encoding="utf-8") as log:
    for path in files:
        n = None
        try:
            with pdfplumber.open(path) as pdf:
                for n, page in enumerate(pdf.pages, 1):
                    text = page.extract_text() or ""
                    print(json.dumps(dict(file=path.name, page=n, chars=len(text))), file=log)
                    page.close()
        except Exception as exc:
            failed += 1
            print(json.dumps(dict(file=path.name, page=n, error=str(exc))), file=log)
print(f"{len(files)} files, {failed} failed. Inspect failures in {args.log}")
