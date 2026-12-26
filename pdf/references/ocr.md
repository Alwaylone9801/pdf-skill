# Scans and OCR

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Check which pages have reliable text, scans or a digital header over a scanned body. Keep good pages intact. Read a few ambiguous details visually when possible. For many pages prefer local OCR. Confirm the scope before an unusually expensive run.

## Text only

Render relevant pages with `python "<skill>/scripts/convert_pdf_to_images.py" input.pdf scans --pages 3-5 --dpi 300`. Choose installed languages. Use `chi_sim+eng` for simplified Chinese and English.

- CLI with Tesseract installed: check `tesseract --list-langs`. Run `tesseract scans/page_3.png scans/page_3 -l eng --dpi 300` for `page_3.txt`. In Python, `pytesseract.image_to_string(image, lang="eng")` uses the executable.
- [Recognize a page or crop](../examples/ocr/recognize.py) with `tesserocr` and Pillow. Use `scans/page_3.png page_3.txt --lang chi_sim+eng --tessdata "path/to/tessdata"`. Add `--box 50 30 910 140 --line` for a known single line in image pixels.

If automatic layout splits a single line, try `--line` or Tesseract CLI `--psm 7`. Keep full-page mode for mixed layouts. Correct skew or orientation where useful. Retain page numbers and check names, dates and digits visually.

## Searchable copy

- OCRmyPDF: `ocrmypdf --pages 3-5 --output-type pdf --optimize 0 -l eng input.pdf searchable.pdf`. Use `--skip-text` for cleanly separated digital and scanned pages. A digital header can make this miss the scanned body.
- [Add a text layer](../examples/ocr/searchable.py) on known upright image-only pages with `tesserocr`, `pypdf`, `pypdfium2` and Pillow. It renders each selected page itself.

```sh
python "<skill>/examples/ocr/searchable.py" input.pdf searchable.pdf --pages 3 4 5 --lang eng --tessdata "path/to/tessdata"
```

The data folder needs the selected trained language files and, for the PDF layer, `pdf.ttf`. Set `TESSDATA_PREFIX` instead of passing `--tessdata` if desired. For partial scans or rotated pages choose a workflow that maps the correct region and orientation. Avoid forced OCR over good text.

Reopen the result. Compare page count and appearance, search known terms on affected pages, and check alignment of selected words. Confirm original text remains searchable elsewhere. Report failed pages and unresolved readings.
