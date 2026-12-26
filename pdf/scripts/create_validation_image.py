# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Preview entry boxes in red and labels in blue on a full-page image."""

import argparse
import math
from pathlib import Path

from check_bounding_boxes import load_fields


def preview(page, fields_path, image_path, output_path):
    from PIL import Image, ImageDraw

    for source in (image_path, fields_path):
        if output_path.exists() and output_path.samefile(source):
            raise ValueError("Choose a separate preview path")
    sizes, fields = load_fields(fields_path, preview=True)
    if page not in fields:
        raise ValueError(f"No fields on page {page}")
    units, width, height = sizes[page]
    with Image.open(image_path) as original:
        if units == "image" and original.size != (width, height):
            raise ValueError("Use the full-page image at the recorded pixel dimensions")
        if not math.isclose(width / height, original.width / original.height, rel_tol=0.01):
            raise ValueError("The image aspect ratio does not match the recorded page")
        image = original.convert("RGB")
    draw = ImageDraw.Draw(image)
    sx, sy = image.width / width, image.height / height
    for field in fields[page]:
        for key, color in (("label_bounding_box", "blue"), ("entry_bounding_box", "red")):
            if field.get(key) is None:
                continue
            left, top, right, bottom = field[key]
            draw.rectangle(
                (int(left * sx), int(top * sy), math.ceil(right * sx) - 1, math.ceil(bottom * sy) - 1),
                outline=color, width=2,
            )
    image.save(output_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=int, help="1-based page number")
    parser.add_argument("fields_json", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        preview(args.page, args.fields_json, args.image, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
