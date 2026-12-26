# Optimize, repair or process a batch

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Work on new copies. Rewriting can invalidate signatures or remove encryption. Confirm the intended handling of signed or protected files before proceeding.

## Compression and web delivery

[Optimize with pikepdf](../examples/advanced/optimize.py) using `input.pdf compact.pdf` for lossless structural changes. Add `--web` only for faster first-page access. Linearization can increase size. CLI alternatives are `qpdf --object-streams=generate --recompress-flate input.pdf compact.pdf` or `qpdf --linearize input.pdf web.pdf`.

Compare sizes, page count, images, text and key features. Keep the original if the result grows and size was the only goal. Inspect `pdfimages -list input.pdf` for already-compressed pictures. Ask before accepting visible quality loss or dropping features. If authorized, test a representative image at the intended size before lowering resolution or JPEG quality broadly. Avoid rasterizing text, forms or vector plots.

## Damaged files

Start with `qpdf --check input.pdf` if available. [Recover with pikepdf](../examples/advanced/recover.py) using `damaged.pdf recovered.pdf`. Keep the diagnostics. A clean syntax check alone cannot establish completeness. Compare expected pages, text, images, links, forms and bookmarks. Check affected pages in a second renderer if needed. Report unrecoverable or uncertain content.

## Batch and memory limits

[Inventory local PDFs](../examples/advanced/inventory.py) with `pdfplumber` using `inputs inventory.jsonl`. Read the summary and inspect error records in the log. Zero extracted characters can flag a scan, blank page or extraction problem. Only declare success for completed files.

For a large document use page ranges with `pdftotext -f ... -l ...`. Release page data and bitmaps as you go. Keep full output on disk. Track file and page for restarting interrupted work. Group field updates per file and reopen each finished document once. Retry only when there is a new diagnostic or method.
