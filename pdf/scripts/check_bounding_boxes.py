# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Check static-form bounding boxes before filling."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def valid_rect(rect, width, height):
    return (
        isinstance(rect, list)
        and len(rect) == 4
        and all(number(v) for v in rect)
        and 0 <= rect[0] < rect[2] <= width
        and 0 <= rect[1] < rect[3] <= height
    )


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def validate(data, *, preview=False):
    """Preview mode permits overlapping boxes and fields awaiting text."""
    if not isinstance(data, dict) or not isinstance(data.get("pages"), list):
        raise ValueError("Expected an object with a pages array")
    if not isinstance(data.get("form_fields"), list) or not data["form_fields"]:
        raise ValueError("Expected a nonempty form_fields array")
    sizes = {}
    for page in data["pages"]:
        if not isinstance(page, dict):
            raise ValueError("Each page must be an object")
        index = page.get("page_number")
        if type(index) is not int or index < 1 or index in sizes:
            raise ValueError(f"Invalid or repeated page number {index!r}")
        kinds = [
            kind for kind in ("pdf", "image")
            if any(f"{kind}_{axis}" in page for axis in ("width", "height"))
        ]
        if len(kinds) != 1:
            raise ValueError(f"Page {index} needs either PDF or image dimensions")
        kind = kinds[0]
        width, height = page.get(f"{kind}_width"), page.get(f"{kind}_height")
        if not all(number(v) and v > 0 for v in (width, height)):
            raise ValueError(f"Invalid dimensions on page {index}")
        sizes[index] = (kind, width, height)

    fields = defaultdict(list)
    boxes = defaultdict(list)
    for i, field in enumerate(data["form_fields"], 1):
        if not isinstance(field, dict):
            raise ValueError(f"Field {i} must be an object")
        page = field.get("page_number")
        name = f"field {i} ({field.get('description', 'unnamed')})"
        if type(page) is not int or page not in sizes:
            raise ValueError(f"{name} refers to an unknown page")
        _, width, height = sizes[page]
        entry = field.get("entry_bounding_box")
        label = field.get("label_bounding_box")
        if not valid_rect(entry, width, height):
            raise ValueError(f"Invalid or out-of-page entry box for {name}")
        if label is not None and not valid_rect(label, width, height):
            raise ValueError(f"Invalid or out-of-page label box for {name}")
        fields[page].append(field)
        if preview:
            continue
        style = field.get("entry_text")
        if not isinstance(style, dict) or not isinstance(style.get("text"), str) or not style["text"]:
            raise ValueError(f"Expected nonempty entry_text.text for {name}")
        font_size = style.get("font_size", 10)
        if not number(font_size) or font_size <= 0:
            raise ValueError(f"Invalid font size for {name}")
        if label is not None and intersects(entry, label):
            raise ValueError(f"Entry overlaps its label for {name}")
        for previous_entry, previous_label, previous_name in boxes[page]:
            if (intersects(entry, previous_entry)
                or (previous_label is not None and intersects(entry, previous_label))
                or (label is not None and intersects(label, previous_entry))):
                raise ValueError(f"Overlapping entry and field boxes for {name} and {previous_name}")
        boxes[page].append((entry, label, name))
    return sizes, fields


def load_fields(path, *, preview=False):
    return validate(json.loads(path.read_text(encoding="utf-8-sig")), preview=preview)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fields_json", type=Path)
    args = parser.parse_args()
    try:
        _, fields = load_fields(args.fields_json)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Validated {sum(map(len, fields.values()))} fields on {len(fields)} pages")


if __name__ == "__main__":
    main()
