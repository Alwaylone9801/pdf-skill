# Fill forms

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Run `python "<skill>/scripts/check_fillable_fields.py" input.pdf` with `pypdf`. Match the requested fields to the actual widgets. One PDF may need both paths below. Use a suitable editor for XFA, signatures or multi-select lists. Do not treat unsupported widgets as blank static fields. Fill only user-supported values.

## Interactive widgets

1. Run `python "<skill>/scripts/extract_form_field_info.py" input.pdf field_info.json`. Filter long lists locally. If names are ambiguous, render the relevant pages. Widget rectangles use native PDF coordinates from the bottom left.
2. Copy [values.json](../examples/forms/values.json) to the workspace. Replace **every** sample entry or remove it. Use the full `field_id`, 1-based `page` and actual string `value`. Use the exported choice value, radio option or checkbox state from the extraction. For example, a label “West Region” may store `r02`.
3. Run `python "<skill>/scripts/fill_fillable_fields.py" input.pdf values.json filled.pdf`. Reopen with `PdfReader("filled.pdf").get_fields()` and compare each `/V`. A shared field has one stored value. Check its widgets on all listed pages. Preserve interactivity unless flattening is requested.

## Static templates and scans

Choose one coordinate system per page. Copy the corresponding JSON to `fields.json` and replace all dimensions, positions, text and marks. Both examples show the same name and checkbox.

- **PDF points** — [points.json](../examples/forms/points.json). Run `python "<skill>/scripts/extract_form_structure.py" input.pdf structure.json --page 2` with `pdfplumber`. Repeat `--page` as needed. Use the visible page dimensions. Labels, long rules, row boundaries and checkbox candidates are hints.
- **Image pixels** — [pixels.json](../examples/forms/pixels.json). [Render](render.md) the relevant full page at its displayed rotation and crop. Use `-cropbox` with Poppler for cropped pages. Record the exact image dimensions.

Use `[left, top, right, bottom]` from the **top left**. Font sizes always use points. Labels are optional and protect their boxes from overlap. Verify that the chosen mark fits the checkbox. For measurements from a detail, undo zoom then add its crop offset. At 2×, (40, 20) inside a crop starting at (180, 110) becomes (200, 120). To combine with points, multiply x by `pdf_width/image_width` and y by `pdf_height/image_height` for both corners.

For a preview use `python "<skill>/scripts/create_validation_image.py" 2 fields.json previews/page_2.png boxes.png` with Pillow. Red boxes are entries, blue are labels. For geometry only use `python "<skill>/scripts/check_bounding_boxes.py" fields.json`.

```sh
python "<skill>/scripts/fill_static_form.py" input.pdf fields.json filled.pdf
```

This uses `pypdf` and `reportlab`, checks overlaps and text fit, and writes page content. Add `--font-file body.ttf` for a suitable embeddable font. Add `--annotations` for editable FreeText notes. Check each note's `/Contents` and `/Rect` in `/Annots`. Some viewers hide notes and text extraction can omit them. Creating interactive fields requires a form editor.

## Verify either path

Render affected pages and check displayed text, glyphs, marks and alignment against labels. If values are stored but invisible, check appearance fonts, shaping and viewer settings. For shifted overlays check rotation, crop and coordinate units.
