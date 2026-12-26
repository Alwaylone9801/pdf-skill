# Create or revise a PDF

*Modified from the Anthropic and OpenAI PDF skills. See NOTICE.txt.*

Keep the user's authoring workflow. For changes affecting layout or reading order, edit the source document if available and export a fresh PDF. For a fixed template see [Forms](forms.md) or [Operations](operations.md).

For tables, follow the user's style or template first. Choose `screen` for digital reading or unspecified use, `print` for paper or handwritten records, and `academic` for journal tables. See [Table styles](table-styles.md) when designing or adapting a table.

## Choose a ReportLab example

| Requested output | Example and arguments |
| --- | --- |
| Transparent one-page mark | [mark.py](../examples/create/mark.py) `mark.pdf "DRAFT"`. Add `--font body.ttf` for Chinese. See [Operations](operations.md) to overlay it. |
| Table from an arbitrary UTF-8 CSV | [multipage_table.py](../examples/create/multipage_table.py) `data.csv report.pdf --title "Area by sample"`. First row is the repeated header. Add `--font body.ttf` for non-ASCII input. |
| Chinese experiment report with calculated areas, units and page numbers | [chinese_report.py](../examples/create/chinese_report.py) `body.ttf report.pdf --csv measurements.csv`. Use only for the matching experiment or adapt a copy. |

Both table scripts default to `--style screen`. For paper use `--style print`, for three rules use `--style academic`. Supply `--bold-font bold.ttf` for a matching heading face. With a custom body font alone the heading uses the same font.

The CSV table measures each column with the selected font. If A4 is too narrow, it wraps the widest columns and prints their numbers. In print style use `--computed-columns 4 5` only for confirmed results (1-based). Use `--title` for a caption and `--note` for text below. Check identifiers, long words and page breaks. For machine-readable delivery, [extract](extract.md) and compare the cells with the source CSV.

The Chinese example expects positive decimal `length_mm,width_mm` columns. It multiplies dimensions and averages unrounded areas. Omitting `--csv` creates a labeled layout demo. For another experiment change the title, inputs, formula, units and columns together. Never use the demo as a real report.

## Adapt and check

ReportLab canvas positions use points from the bottom left. Set the font again after `showPage()`. Use paragraphs for wrapping and escape user text before inserting markup. Use `<sub>` and `<super>` for indices, or adjust the baseline and size for canvas labels.

Embed a font covering the required characters and weights in headings, cells and footers. Use an authoring tool with appropriate text shaping where needed. Check longest rows, headers and margins. Adjust widths, page orientation or row splits if necessary. Follow [Render and review](render.md) for the latest output.
