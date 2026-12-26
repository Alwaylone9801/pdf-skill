# SPDX-License-Identifier: Apache-2.0

"""Read one image or a rectangular crop using local Tesseract language data."""

import argparse
import os
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image")
parser.add_argument("output", type=Path)
parser.add_argument("--lang", required=True, help="For example, chi_sim+eng")
parser.add_argument("--tessdata", default=os.getenv("TESSDATA_PREFIX"))
parser.add_argument("--box", nargs=4, type=int, help="left top right bottom in image pixels")
parser.add_argument("--line", action="store_true", help="Only for a single line")
args = parser.parse_args()

from PIL import Image
from tesserocr import PSM, PyTessBaseAPI

if not args.tessdata:
    parser.error("Supply --tessdata or set TESSDATA_PREFIX")
mode = PSM.SINGLE_LINE if args.line else PSM.AUTO
with Image.open(args.image) as image:
    if args.box:
        left, top, right, bottom = args.box
        if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
            parser.error("Invalid crop in image pixels")
        image = image.crop(args.box)
    with PyTessBaseAPI(path=args.tessdata, lang=args.lang, psm=mode) as api:
        api.SetImage(image)
        text = api.GetUTF8Text()
if not text.strip():
    parser.error("No text recognized. Check the language and crop.")
with args.output.open("x", encoding="utf-8") as dest:
    dest.write(text)
