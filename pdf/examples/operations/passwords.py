# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Protect a PDF or save an authorized copy using a known password. Run interactively."""

import argparse
from getpass import getpass
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", choices=["protect", "open-copy"])
parser.add_argument("pdf")
parser.add_argument("output", type=Path)
parser.add_argument("--no-print", action="store_true", help="Disable printing in compliant viewers")
args = parser.parse_args()

from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions as P

src = PdfReader(args.pdf)
if args.action == "protect":
    if src.is_encrypted:
        parser.error("Expected an unprotected input")
    user = getpass("New opening password: ")
    owner = getpass("New owner password: ")
    if not user or not owner or user == owner:
        parser.error("Use separate nonempty passwords")
    rights = P.all()
    if args.no_print:
        rights &= ~P.PRINT & ~P.PRINT_TO_REPRESENTATION
    out = PdfWriter(clone_from=src)
    out.encrypt(user, owner, algorithm="AES-256", permissions_flag=rights)
else:
    if args.no_print:
        parser.error("--no-print requires protect")
    if not src.is_encrypted or not src.decrypt(getpass("Existing password: ")):
        parser.error("Expected a protected input and its correct password")
    out = PdfWriter(clone_from=src)

with args.output.open("xb") as dest:
    out.write(dest)
