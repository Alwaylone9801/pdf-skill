# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Fill a static PDF as page content or editable FreeText annotations."""

import argparse
from io import BytesIO
import math
from pathlib import Path
import re

from check_bounding_boxes import load_fields


def page_geometry(page):
    media, crop = page.mediabox, page.cropbox
    left = float(max(media.left, crop.left))
    bottom = float(max(media.bottom, crop.bottom))
    right = float(min(media.right, crop.right))
    top = float(min(media.top, crop.top))
    width, height = right - left, top - bottom
    if width <= 0 or height <= 0:
        raise ValueError("The page has no visible area")
    rotation = page.rotation % 360
    if rotation == 0:
        return width, height, (1, 0, 0, 1, left, bottom)
    if rotation == 90:
        return height, width, (0, 1, -1, 0, right, bottom)
    if rotation == 180:
        return width, height, (-1, 0, 0, -1, right, top)
    if rotation == 270:
        return height, width, (0, -1, 1, 0, left, top)
    raise ValueError(f"Unsupported page rotation {rotation}")


def draw_field(layer, field, box, font, embedded_font):
    from reportlab.pdfbase import pdfmetrics

    x0, y0, x1, y1 = box
    style = field["entry_text"]
    size = style.get("font_size", 10)
    lines = style["text"].splitlines()
    name = field.get("description", field["entry_bounding_box"])
    for line in lines:
        allowed = all(ch.isprintable() for ch in line)
        if embedded_font is None:
            try:
                line.encode("cp1252")
            except UnicodeEncodeError:
                allowed = False
        else:
            allowed &= all(ord(ch) in embedded_font.face.charToGlyph for ch in line)
        if not allowed:
            raise ValueError(f"Unsupported character in {name!r}. Use a suitable font or PDF authoring tool.")
    color = style.get("font_color", "000000")
    if not isinstance(color, str) or not re.fullmatch(r"#?[0-9a-fA-F]{6}", color):
        raise ValueError(f"Expected a six-digit RGB color in {name!r}")
    if not lines or not any(line.strip() for line in lines):
        raise ValueError(f"No visible text for {name!r}")
    ascent, descent = pdfmetrics.getAscentDescent(font, size)
    leading = max(size * 1.2, ascent - descent)
    height = ascent - descent + leading * (len(lines) - 1)
    width = max(pdfmetrics.stringWidth(line, font, size) for line in lines)
    if height > y1 - y0 or width > x1 - x0:
        raise ValueError(f"Text is too large for the entry box in {name!r}")
    color = color.lstrip("#")
    layer.setFillColorRGB(*(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    layer.setFont(font, size)
    # Font ascents can omit accents. Leave headroom within the annotation clip.
    padding = min(size * 0.25, (y1 - y0 - height) / 2)
    for n, line in enumerate(lines):
        layer.drawString(x0, y1 - ascent - padding - n * leading, line)


def add_annotations(writer, page, overlay, specs, embedded_font):
    """Keep each appearance independent, including its original font resources."""
    from pypdf.annotations import FreeText
    from pypdf.generic import DictionaryObject, NameObject, NumberObject, TextStringObject
    from reportlab.pdfbase.pdfdoc import xObjectName

    appearances = overlay["/Resources"]["/XObject"]
    for name, rect, style in specs:
        appearance = appearances["/" + xObjectName(name)].clone(writer)
        size = style.get("font_size", 10)
        fonts = appearance["/Resources"]["/Font"]
        # ReportLab includes Helvetica in the page preamble even for a custom font.
        font_key = next(
            key for key, ref in fonts.items()
            if (ref.get_object()["/Subtype"] == "/TrueType") == (embedded_font is not None)
        )
        family = fonts[font_key]["/BaseFont"].lstrip("/").split("+", 1)[-1]
        note = FreeText(
            text=style["text"], rect=rect, font=family, font_size=f"{size}pt",
            font_color=style.get("font_color", "000000").lstrip("#"),
            border_color=None, background_color=None,
        )
        note[NameObject("/DA")] = TextStringObject(f"{note['/DA']} {font_key} {size} Tf")
        note[NameObject("/F")] = NumberObject(4)  # Print with the page.
        note[NameObject("/Rotate")] = NumberObject(page.rotation % 360)
        note[NameObject("/AP")] = DictionaryObject({NameObject("/N"): appearance.indirect_reference})
        writer.add_annotation(page, note)


def fill(pdf_path, fields_path, output_path, font_path=None, annotations=False):
    from pypdf import PdfReader, PdfWriter, Transformation
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    for source in (pdf_path, fields_path, font_path):
        if source is not None and output_path.exists() and source.exists() and output_path.samefile(source):
            raise ValueError("Choose a separate output path")
    sizes, fields = load_fields(fields_path)
    font = "Helvetica"
    embedded_font = None
    if font_path is not None:
        font = "FormFont"
        embedded_font = TTFont(font, str(font_path))
        pdfmetrics.registerFont(embedded_font)
    writer = PdfWriter(clone_from=PdfReader(pdf_path))
    if max(fields) > len(writer.pages):
        raise ValueError(f"Field page is outside 1-{len(writer.pages)}")

    for index, entries in fields.items():
        page = writer.pages[index - 1]
        width, height, matrix = page_geometry(page)
        units, declared_width, declared_height = sizes[index]
        if units == "pdf":
            if not (math.isclose(width, declared_width, abs_tol=0.1)
                    and math.isclose(height, declared_height, abs_tol=0.1)):
                raise ValueError(f"PDF point dimensions do not match page {index}")
        elif not math.isclose(width / height, declared_width / declared_height, rel_tol=0.01):
            raise ValueError(f"Image aspect ratio does not match page {index}")
        sx, sy = width / declared_width, height / declared_height
        buffer = BytesIO()
        layer = canvas.Canvas(buffer, pagesize=(width, height))
        specs = []
        transform = Transformation(matrix)
        for i, field in enumerate(entries):
            left, top, right, bottom = field["entry_bounding_box"]
            box = (left * sx, height - bottom * sy, right * sx, height - top * sy)
            if annotations:
                # Form BBox and annotation Rect both use unrotated page coordinates.
                x0, y0 = transform.apply_on(box[:2])
                x1, y1 = transform.apply_on(box[2:])
                rect = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
                name = f"entry{i}"
                layer.beginForm(name, *rect)
                layer.transform(*matrix)
            draw_field(layer, field, box, font, embedded_font)
            if annotations:
                layer.endForm()
                layer.doForm(name)
                specs.append((name, rect, field["entry_text"]))
        layer.save()
        buffer.seek(0)
        overlay = PdfReader(buffer).pages[0]
        if annotations:
            add_annotations(writer, page, overlay, specs, embedded_font)
        else:
            page.merge_transformed_page(overlay, matrix)

    with output_path.open("wb") as output:
        writer.write(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("fields_json", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font-file", type=Path, help="Embeddable TrueType font")
    parser.add_argument("--annotations", action="store_true", help="Write editable FreeText annotations")
    args = parser.parse_args()
    try:
        fill(args.pdf, args.fields_json, args.output, args.font_file, args.annotations)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
