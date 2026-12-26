# Scans and OCR

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Check which pages have reliable text, scans or a digital header over a scanned body. Keep good pages intact. Read a few ambiguous details visually when possible. For many pages prefer local OCR. Confirm the scope before an unusually expensive run.

**Treat OCR as a draft.** Even an unchanged scan can hide errors in its searchable layer. Mixed scripts, handwriting and blurred pages can cause substitutions, omissions and misplaced rows. Check names, IDs, dates, amounts, units and row associations against the image before relying on them. Flag unresolved fields and agree on scope before extensive review.

## Pick one local route

Both examples accept `--backend auto` (default), `tesseract` or `tesserocr`. Auto uses the binding when available with a data path, otherwise the CLI. Set `--tesseract "path/to/tesseract.exe"` to select the CLI explicitly in auto mode. Check [tools](troubleshooting.md) if unsure. Use `--tessdata` or `TESSDATA_PREFIX` for the binding or to override CLI language data. Check installed languages before choosing `--lang`.

## Text only

Render relevant pages with `python "<skill>/scripts/convert_pdf_to_images.py" input.pdf scans --pages 3-5 --dpi 300`. The PNG records the render DPI. Choose installed languages. Use `chi_sim+eng` for simplified Chinese and English.

- CLI with Tesseract installed: check `tesseract --list-langs`. Run `tesseract scans/page_3.png scans/page_3 -l eng --dpi 300` for `page_3.txt`. In Python, `pytesseract.image_to_string(image, lang="eng")` uses the executable.
- [Recognize a page or crop](../examples/ocr/recognize.py) with `scans/page_3.png page_3.txt --lang chi_sim+eng`. The CLI can process a whole image with standard Python. Cropping and the binding require Pillow. For a known single line add `--box 50 30 910 140 --line` in image pixels.
- Both backends use image DPI when available. A crop keeps the same resolution. For missing or incorrect metadata, pass the known DPI to `recognize.py` (e.g. `--dpi 300` for a 300 DPI render). This overrides metadata without resampling. Leave it unset if unknown.
- Add `--min-confidence 80` to flag uncertain words for review (up to 20 printed). High scores can still be wrong. Avoid printing sensitive words in shared logs. Use repeatable `--expect "INV-2026-0426"` only for independently known literal text. A missing substring blocks the output. Matching substrings do not verify other fields or their positions.

If results conflict, inspect the original and retry only the affected region with a suitable language or single-line mode (CLI `--psm 7`). Changing language or segmentation can corrupt previously correct numbers. Keep full-page mode for mixed layouts.

## Searchable copy

- OCRmyPDF: `ocrmypdf --pages 3-5 --output-type pdf --optimize 0 -l eng input.pdf searchable.pdf`. Use `--skip-text` for cleanly separated digital and scanned pages. A digital header can make this miss the scanned body.
- [Add a text layer](../examples/ocr/searchable.py) on known upright image-only pages with either backend plus `pypdf`, `pypdfium2` and Pillow. It renders each selected page itself. Add `--expect "3=8135"` to require a known substring on page 3 before saving. Repeat for other checks.

```sh
python "<skill>/examples/ocr/searchable.py" input.pdf searchable.pdf --pages 3 4 5 --lang eng
```

The data folder needs the selected trained language files and, for the PDF layer, `pdf.ttf`. Set `TESSDATA_PREFIX` instead of passing `--tessdata` if desired. For partial scans or rotated pages choose a workflow that maps the correct region and orientation. Avoid forced OCR over good text.

Reopen the result. Compare page count and appearance, search known terms on affected pages, and check alignment of selected words. Confirm original text remains searchable elsewhere. Report failed pages and unresolved readings.

A failed search or literal `--expect` check cannot establish absence. Extracted text may contain `实验 记录` for `实验记录`. Use [find_text.py](../examples/extract/find_text.py) with `--ignore-whitespace` on a saved PDF to locate candidates. Verify the scan before joining words or digits.
