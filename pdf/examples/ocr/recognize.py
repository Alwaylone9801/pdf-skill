# SPDX-License-Identifier: Apache-2.0

"""Read an image or crop. Verify important fields against the image."""

import argparse
from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--lang", required=True, help="For example, chi_sim+eng")
parser.add_argument("--tessdata", default=os.getenv("TESSDATA_PREFIX"))
parser.add_argument("--backend", choices=("auto", "tesseract", "tesserocr"), default="auto")
parser.add_argument("--tesseract", help="Tesseract executable (selects CLI in auto mode)")
parser.add_argument("--dpi", type=int, help="Override image DPI for OCR without resizing the image")
parser.add_argument("--box", type=int, nargs=4, help="left top right bottom in image pixels")
parser.add_argument("--line", action="store_true", help="Only for a single line")
parser.add_argument("--expect", action="append", default=[], help="Require literal text before saving. Repeatable.")
parser.add_argument("--min-confidence", type=int, help="Report words below this score (0-100)")
args = parser.parse_args()
if args.output.exists():
    parser.error("Choose a new output path")
if args.min_confidence is not None and not 0 <= args.min_confidence <= 100:
    parser.error("Confidence threshold must be between 0 and 100")
if args.dpi is not None and not 0 < args.dpi <= 2**31 - 1:
    parser.error("DPI must be a positive 32-bit integer")
if any(not value.strip() for value in args.expect):
    parser.error("Expected text cannot be empty")


def image_dpi(image):
    if args.dpi is not None:
        return args.dpi
    # Tesseract takes a single vertical resolution. PNG values can be fractional.
    dpi = image.info.get("dpi")
    try:
        value = round(float(dpi[1] if isinstance(dpi, (tuple, list)) else dpi))
        if 0 < value <= 2**31 - 1:
            return value
    except (IndexError, TypeError, ValueError, OverflowError):
        pass
    print("Missing or invalid image DPI. Pass --dpi if known, otherwise OCR may estimate it.",
          file=sys.stderr)
    return None


def read_cli(source, dpi):
    exe = shutil.which(args.tesseract or "tesseract")
    if not exe:
        parser.error("Tesseract CLI missing. Supply --tesseract PATH or use tesserocr with --tessdata.")
    with TemporaryDirectory() as tmp:
        base = Path(tmp) / "result"
        command = [exe, str(source.resolve()), str(base), "-l", args.lang,
                   "--psm", "7" if args.line else "3", "-c", "tessedit_create_txt=1"]
        if dpi is not None:
            command.extend(["--dpi", str(dpi)])
        if args.tessdata:
            command.extend(["--tessdata-dir", args.tessdata])
        if args.min_confidence is not None:
            command.extend(["-c", "tessedit_create_tsv=1"])
        if subprocess.run(command).returncode:
            parser.error("Tesseract failed. Check the input image, language and tessdata.")
        scores = []
        if args.min_confidence is not None:
            for line in base.with_suffix(".tsv").read_text(encoding="utf-8").splitlines()[1:]:
                fields = line.split("\t", 11)
                if len(fields) == 12 and fields[0] == "5":
                    scores.append((fields[11], float(fields[10])))
        return base.with_suffix(".txt").read_text(encoding="utf-8"), scores


def read_image():
    use_binding = args.backend == "tesserocr" or (
        args.backend == "auto" and not args.tesseract and args.tessdata
        and find_spec("tesserocr") and find_spec("PIL"))
    if not use_binding and not args.box:
        # The CLI reads embedded resolution directly, even without Pillow.
        return read_cli(args.image, args.dpi)
    try:
        from PIL import Image
    except ImportError:
        parser.error("Cropping and tesserocr require Pillow")
    with Image.open(args.image) as original:
        dpi = image_dpi(original)
        image = original
        if args.box:
            left, top, right, bottom = args.box
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                parser.error("Invalid crop in image pixels")
            image = original.crop(args.box)
        if not use_binding:
            with TemporaryDirectory() as tmp:
                crop = Path(tmp) / "crop.png"
                image.save(crop)
                return read_cli(crop, dpi)
        if not args.tessdata:
            parser.error("Supply --tessdata or set TESSDATA_PREFIX for tesserocr")
        try:
            from tesserocr import PSM, PyTessBaseAPI
        except ImportError:
            parser.error("Cannot load tesserocr. Try --backend tesseract.")
        mode = PSM.SINGLE_LINE if args.line else PSM.AUTO
        with PyTessBaseAPI(path=args.tessdata, lang=args.lang, psm=mode) as api:
            api.SetImage(image)
            if dpi is not None:
                api.SetSourceResolution(dpi)
            return api.GetUTF8Text(), api.MapWordConfidences() if args.min_confidence is not None else []


try:
    text, scores = read_image()
except (OSError, RuntimeError) as exc:
    parser.error(str(exc))
if not text.strip():
    parser.error("No text recognized. Check the language and crop.")
if args.min_confidence is not None:
    low = [(word, score) for word, score in scores if score < args.min_confidence]
    print(f"Low-confidence words: {len(low)} of {len(scores)}. First 20: {low[:20]}", file=sys.stderr)
for i, value in enumerate(args.expect, 1):
    if value not in text:
        parser.error(f"Expected text #{i} missing. Review the source image before saving.")
with args.output.open("x", encoding="utf-8") as dest:
    dest.write(text)
print("OCR draft. Verify names, IDs, amounts and units against the source image.", file=sys.stderr)
