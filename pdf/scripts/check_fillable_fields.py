# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Identify an AcroForm, XFA, or a PDF without form widgets."""

import argparse
from pathlib import Path

from extract_form_field_info import has_xfa, iter_widgets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_pdf", type=Path)
    args = parser.parse_args()

    from pypdf import PdfReader

    reader = PdfReader(args.input_pdf)
    if has_xfa(reader):
        print("XFA form detected. The AcroForm filling helper does not handle XFA.")
    elif reader.get_fields() or (
        "/AcroForm" in reader.root_object and next(iter_widgets(reader.pages), None)
    ):
        print("This PDF has AcroForm fields. Inspect the field types before filling.")
    else:
        print("No AcroForm fields found. A static form may require visible overlays.")


if __name__ == "__main__":
    main()
