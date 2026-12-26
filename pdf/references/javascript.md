# JavaScript PDFs

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Copy only the linked example into a project or scratch directory with local dependencies. Run Node examples there (tested on Node 24). Use 1-based file pages, quote paths containing spaces, and choose new output paths.

## Write with `pdf-lib`

- [Create or append report pages](../examples/javascript/report.mjs) with `node report.mjs rows.json report.pdf`. Each row in `[{"name":"North","count":14},{"name":"South","count":28}]` creates a page. Append `input.pdf` to the command to add the pages to a copy of that document. Change the drawing calls for the desired layout. For text outside Helvetica's coverage, embed a suitable font with `@pdf-lib/fontkit`. Render and check the result.
- [Merge, reorder or split](../examples/javascript/assemble.mjs) with `node assemble.mjs combined.pdf a.pdf all b.pdf 2,1`. Supply an output followed by input/page-list pairs. Use `node assemble.mjs part.pdf a.pdf 2` for page 2 alone. Check count and order, plus required bookmarks, links and fields which page copying may lose.

## Read or render with `pdfjs-dist`

- [Inspect text, links and forms](../examples/javascript/inspect.mjs) with `node inspect.mjs input.pdf results 3`. Use `all` instead of `3` for every page. Add `--png` for previews with `@napi-rs/canvas`. Each run creates a directory with `page-N.json` and optional PNGs. Check reading order before joining text. Coordinates are PDF baselines. Convert with `viewport.convertToViewportPoint(x, y)` for screen positions.
- For active links, filter the JSON's `annotations` by `type === "Link"`. Keep the source `page` and external `url` or internal `targetPage`. Review unresolved destinations. Search text separately for printed URLs without annotations.
- [Render in a browser](../examples/javascript/browser.mjs) with `<script type="module" src="/browser.mjs"></script>` in the page body. Serve the matching PDF.js build and worker at `/pdfjs/`. Set the document URL and page near the top of the example. Check the visible canvas and worker loading.
