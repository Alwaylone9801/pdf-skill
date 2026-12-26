---
name: pdf
description: Read, create, edit, and verify PDF files. Use when a PDF must be inspected, transformed or delivered, including scans, forms and layout reviews.
license: Apache-2.0
---

# PDF

*Modified from the Anthropic and OpenAI PDF skills. See NOTICE.txt.*

Use 1-based file pages. Distinguish printed labels. `<skill>` is this file's directory. Resolve links relative to each guide.

- **Read or look up.** Go to known pages. Otherwise search locally and check matches in context. Use reliable text. For whole documents work in batches. Keep large extracts in files.
- **Merge, split, rotate, reorder.** Use `pypdf` or `qpdf`. Reopen and check count, order, rotation and required links, bookmarks or fields. Render if appearance matters.

Handle simple tasks directly. For other tasks open only the matching guide. Run helpers in `scripts/` directly. For a linked Python example use `python "<skill>/examples/topic/file.py" ...` with the given arguments and real paths. Check `--help` if needed. For custom work copy just that example into the workspace. Replace all sample values with user data.

| When needed | Guide |
| --- | --- |
| Search, broken text, extract tables, metadata, images, figures or coordinates | [Extract](references/extract.md) |
| Scans or searchable copies | [OCR](references/ocr.md) results are drafts. Check key fields against the scan. |
| Page selection, crop, watermark, password or permissions | [Operations](references/operations.md) |
| Fill fields, write on static forms, add editable form notes or preview boxes | [Forms](references/forms.md) |
| Create PDFs, typeset reports, design or style tables | [Create](references/create.md) |
| Render pages, check layout or sign off a finished design | [Render](references/render.md) |
| Compress, linearize, repair, batch jobs or memory limits | [Advanced](references/advanced.md) |
| JavaScript, Node, browser canvas, PDF.js or pdf-lib | [JavaScript](references/javascript.md) |
| Missing tools, dependencies or failed workflows | [Troubleshooting](references/troubleshooting.md) |

## Scope and cost

Proceed with routine work. Estimate the total pages, images, and repeat passes before expanding. If one clue could avoid a large search, ask for it. Before substantial unbudgeted work, explain the scale and tradeoffs and wait for the user's choice. Reuse prior decisions unless the cost or scope changes materially. Get agreement before substituting sampling or heuristics for requested judgments, even on a tight budget.

Preserve inputs unless asked to edit in place. Follow the user's paths or workspace conventions. Keep intermediates separate. Add dependencies only as needed. Reuse unchanged extracts and previews. Check saved values and affected pages after edits, including reflow. Cover every requested page for a full review. Report sampling or gaps and stop when the requested work and checks are complete.
