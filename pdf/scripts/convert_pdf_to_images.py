# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Render selected PDF pages to PNG with PDFium."""

import argparse
from contextlib import closing
from pathlib import Path


def page_numbers(spec, count):
    if spec is None:
        return range(1, count + 1)
    numbers = []
    for part in spec.split(","):
        start, sep, end = part.strip().partition("-")
        try:
            first, last = int(start), int(end) if sep else int(start)
        except ValueError:
            raise ValueError(f"Invalid page or range {part!r}") from None
        if not 1 <= first <= last <= count:
            raise ValueError(f"Page range {part!r} is outside 1-{count} or reversed")
        numbers.extend(range(first, last + 1))
    return list(dict.fromkeys(numbers))


def render(pdf_path, output_dir, pages=None, dpi=160):
    import pypdfium2 as pdfium

    if dpi <= 0:
        raise ValueError("DPI must be positive")
    with pdfium.PdfDocument(pdf_path) as doc:
        doc.init_forms()
        selected = page_numbers(pages, len(doc))
        output_dir.mkdir(parents=True, exist_ok=True)
        for number in selected:
            with closing(doc[number - 1]) as page:
                with closing(page.render(scale=dpi / 72, draw_annots=True)) as bitmap:
                    path = output_dir / f"page_{number}.png"
                    bitmap.to_pil().save(path, dpi=(dpi, dpi))
                    print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--pages", help="1-based pages or ranges, e.g. 1,3-5")
    parser.add_argument("--dpi", type=int, default=160)
    args = parser.parse_args()

    import pypdfium2 as pdfium

    try:
        render(args.pdf, args.output_dir, args.pages, args.dpi)
    except (OSError, ValueError, pdfium.PdfiumError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
