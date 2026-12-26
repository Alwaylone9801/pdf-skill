# Render and review

*Modified from the Anthropic and OpenAI PDF skills. See NOTICE.txt.*

## Produce previews

Use any renderer that displays the document correctly. Create the preview directory first. Choose one of these alternatives for pages 3–5.

```sh
pdftoppm -png -r 160 -f 3 -l 5 "output.pdf" "previews/page"
python "<skill>/scripts/convert_pdf_to_images.py" "output.pdf" "previews" --pages 3-5 --dpi 160
```

The Python helper uses `pypdfium2` and `Pillow`, accepts page lists such as `1,3-5`, and writes `page_<number>.png`. Omit `--pages` to render all pages. With Poppler, replace `-png` with `-jpeg -jpegopt quality=85` for compact photographic previews. Use lossless PNG for text and line work. Switch viewers if a form or annotation appears missing.

## Choose the scope

- **Local edit.** Re-render changed pages after each meaningful layout change. Include pages affected by reflow or shared styles. Discard stale previews when page order changes.
- **Formal delivery or full review.** Inspect every page in scope on the final version. Use thumbnails for overall balance and larger views for details. Work in batches. Reuse checks for pages known to be unchanged. Fix defects and recheck affected pages before signing off.
- **Spot check.** When appropriate to the request, inspect representative layouts and likely trouble spots. Report which pages were inspected. Never substitute a sample for a full review without agreement.

## Inspect the latest output

Check clipped or overlapping text, missing glyphs, margins, hierarchy, alignment, headings, section breaks, headers, footers and numbering. Inspect long table cells and page transitions. Check chart sharpness, labels and image aspect ratios. Verify each inserted form value is visible at its intended location.

Check citations for readable source names, unresolved placeholders and stray tool references. If a font drops a hyphen or dash, use a suitable font or an ASCII hyphen where the meaning permits. Preserve required typography.

If the renderer or visual input is unavailable, try an available alternative. State which checks remain incomplete. Text extraction alone cannot establish layout quality. If the requested standard cannot be verified, label the output accordingly.
