# SPDX-License-Identifier: Apache-2.0

"""Use one lossless structural optimization or linearize for web access."""

import argparse
from pathlib import Path

import pikepdf

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--web", action="store_true", help="Optimize first-page access instead of size")
args = parser.parse_args()

with pikepdf.open(args.pdf, attempt_recovery=False) as pdf:
    if pdf.is_encrypted:
        parser.error("Confirm the intended protection for the new file")
    count = len(pdf.pages)
    with args.output.open("xb") as dest:
        if args.web:
            pdf.save(dest, linearize=True)
        else:
            pdf.save(dest, compress_streams=True, recompress_flate=True,
                     object_stream_mode=pikepdf.ObjectStreamMode.generate)
with pikepdf.open(args.output, attempt_recovery=False) as result:
    if count != len(result.pages):
        raise RuntimeError("Page count changed")
    if args.web and not (result.is_linearized and result.check_linearization()):
        raise RuntimeError("Linearization check failed")
print(f"Bytes: {args.pdf.stat().st_size} -> {args.output.stat().st_size}")
