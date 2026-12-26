# Extract content

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

## Find and locate

For page 8 use `pdftotext -f 8 -l 8 "input.pdf" -`. Add `-layout` for columns or use `pdftotext -bbox-layout input.pdf words.html` for word boxes. A PDFium alternative is `page.get_textpage().get_text_bounded()`. For known pages skip whole-file searches.

- [Find text](../examples/extract/find_text.py) with `pypdf`. Try `input.pdf "order number" --limit 5`. It ignores case and collapses runs of whitespace to one space. The limit caps excerpts only. For missed line wraps retry with `--ignore-whitespace`. This finds `En glish` for `English` but can also join `12 34` into `1234`. Check these candidates on the page before quoting. It cannot recover reordered columns or image-only text.
- [Inspect a region](../examples/extract/region.py) with `pdfplumber` and `pypdf`. Start with `input.pdf 2` for metadata, page bounds and word coordinates. Add `--box 40 40 280 110` for text in a region. Coordinates are left, top, right, bottom in page points. Check column order visually if ambiguous. Metadata can be absent or stale.

## Tables to Excel

[Export tables](../examples/extract/tables.py) uses `pdfplumber` and `openpyxl`.

```sh
python "<skill>/examples/extract/tables.py" "input.pdf" "tables.xlsx" --pages 2 3
```

Default output has one sheet per detected table. Use `--join` only after confirming a single continuing table with one repeated header row, matching columns and units. Joined rows retain source page numbers. Verify page breaks for split rows. Check blanks, zeros and ambiguous values against the original.

Use known counts, e.g. `--join --expected-columns 7 --expected-rows 48 --strict`. Count business columns only and total exported rows excluding the first row of each detected table (assumed header). Mismatches stop export. Read per-table counts and warnings even on success. Strict mode rejects suspicious single columns (unless explicitly expected), empty tables, retained blank rows and very sparse rows. Check fragments against the PDF before merging anything.

Use `--box` to isolate the table. For unruled tables try `--borderless` (text on both axes). Text-based row detection drops fully blank separators and reports how many. Use `--keep-empty-rows` for intentional blanks or `--drop-empty-rows` to remove them on ruled tables. For shaded rows without vertical rules try `--vertical text --horizontal lines --intersection-y-tolerance 10` and check the first and last row on every page. Tune in points. Use `lines_strict` to ignore rectangle edges.

## Original image or visible figure

Use `pdfimages -list "input.pdf"` for dimensions. For embedded pictures, create `images/` and run `pdfimages -f 1 -l 1 -p -all "input.pdf" "images/img"`. Check masks and duplicates.

For a composite plot, labels or caption use [region.py](../examples/extract/region.py) with `input.pdf 1 --box 40 200 320 385 --png figure.png --dpi 216`. Inspect edges, legend and caption. For many figures use image boxes or caption positions to locate candidates.

Empty pages, garbled glyphs or a digital header without body text can indicate missing content. Inspect the affected region and use [OCR](ocr.md) as needed. Keep reliable text intact.
