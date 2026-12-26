# SPDX-License-Identifier: Apache-2.0

"""Write a separate recovery candidate and show structural warnings."""

import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf")
parser.add_argument("output", type=Path)
args = parser.parse_args()

import pikepdf

with pikepdf.open(args.pdf, attempt_recovery=True) as src:
    if src.is_encrypted:
        parser.error("Check intended output protection before rewriting")
    print("Source diagnostics", src.get_warnings(), src.check_pdf_syntax())
    with args.output.open("xb") as dest:
        src.save(dest)
with pikepdf.open(args.output, attempt_recovery=False) as result:
    print("Recovered pages", len(result.pages))
    issues = result.check_pdf_syntax()
    if issues:
        parser.error(f"Review the recovery candidate: {issues}")
