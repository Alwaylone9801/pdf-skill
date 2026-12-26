# SPDX-License-Identifier: Apache-2.0
# Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

"""Make a transparent one-page text watermark using a local font or Helvetica."""

import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
parser.add_argument("text")
parser.add_argument("--font", help="Embeddable TrueType font for non-ASCII labels")
args = parser.parse_args()

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

if not args.text.strip() or not args.text.isprintable():
    parser.error("Use one visible line of text")
font = "Helvetica-Bold"
if args.font:
    font = "Mark"
    face = TTFont(font, args.font)
    if any(ord(ch) not in face.face.charToGlyph for ch in args.text):
        parser.error("This font lacks a requested character")
    pdfmetrics.registerFont(face)
elif not args.text.isascii():
    parser.error("Supply --font for non-ASCII text")

size = min(40, 260 / pdfmetrics.stringWidth(args.text, font, 1))
if size < 8:
    parser.error("Shorten the mark or adapt the layout")
with args.output.open("xb") as dest:
    c = canvas.Canvas(dest, pagesize=(300, 180))
    c.setFillColorRGB(0.65, 0.14, 0.12)
    c.setFillAlpha(0.28)
    c.setFont(font, size)
    c.drawCentredString(150, 90 - 0.35 * size, args.text)
    c.save()
