# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Extract visible text and candidate controls from selected static-form pages."""

import argparse
import json
from pathlib import Path


def visible_box(page):
    """Apply the raw crop margins to pdfplumber's displayed media rectangle."""
    media, crop = page.page_obj.mediabox, page.page_obj.cropbox
    margins = (
        max(0, crop[0] - media[0]), max(0, media[3] - crop[3]),
        max(0, media[2] - crop[2]), max(0, crop[1] - media[1]),
    )
    turns = page.rotation // 90
    left, top, right, bottom = margins[-turns:] + margins[:-turns]
    x0, y0, x1, y1 = page.mediabox
    return x0 + left, y0 + top, x1 - right, y1 - bottom


def extract(pdf_path, pages=None):
    import pdfplumber

    output = {"pages": [], "labels": [], "lines": [], "checkboxes": [], "row_boundaries": []}
    with pdfplumber.open(pdf_path) as doc:
        numbers = range(1, len(doc.pages) + 1) if pages is None else dict.fromkeys(pages)
        for index in numbers:
            if not 1 <= index <= len(doc.pages):
                raise ValueError(f"Page {index} is outside 1-{len(doc.pages)}")
            page = doc.pages[index - 1]
            x0, top, x1, bottom = visible_box(page)
            page = page.crop((x0, top, x1, bottom))
            output["pages"].append({
                "page_number": index, "pdf_width": x1 - x0, "pdf_height": bottom - top
            })

            def rect(item):
                return [
                    round(item["x0"] - x0, 2),
                    round(item["top"] - top, 2),
                    round(item["x1"] - x0, 2),
                    round(item["bottom"] - top, 2),
                ]

            for word in page.extract_words():
                output["labels"].append({
                    "page_number": index, "text": word["text"], "box": rect(word)
                })
            rules = set()
            for line in page.horizontal_edges:
                left, upper, right, lower = rect(line)
                if right - left >= 12 and lower - upper <= 1:
                    output["lines"].append({
                        "page_number": index, "from": [left, upper], "to": [right, lower]
                    })
                    if right - left >= page.width / 2:
                        rules.add(upper)
            rules = sorted(rules)
            for upper, lower in zip(rules, rules[1:]):
                output["row_boundaries"].append({
                    "page_number": index, "row_top": upper, "row_bottom": lower,
                    "row_height": round(lower - upper, 2),
                })
            for shape in page.rects:
                left, upper, right, lower = box = rect(shape)
                w, h = right - left, lower - upper
                if 5 <= w <= 16 and 5 <= h <= 16 and abs(w - h) <= 2:
                    output["checkboxes"].append({"page_number": index, "box": box})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--page", type=int, action="append", help="1-based page, repeatable")
    args = parser.parse_args()
    try:
        if args.output.exists() and args.output.samefile(args.pdf):
            raise ValueError("The output must be separate from the input PDF")
        data = extract(args.pdf, args.page)
        args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
