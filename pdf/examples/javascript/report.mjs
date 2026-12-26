// SPDX-License-Identifier: Apache-2.0
// Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

// node report.mjs rows.json report.pdf [input.pdf]
// rows.json: [{"name":"North","count":14},{"name":"South","count":28}]
import { readFile, writeFile } from "node:fs/promises"
import { PDFDocument, StandardFonts, rgb } from "pdf-lib"

const [data, output, source, ...extra] = process.argv.slice(2)
if (!output || extra.length) throw new Error("Use node report.mjs rows.json report.pdf [input.pdf]")
const rows = JSON.parse(await readFile(data, "utf8"))
if (!Array.isArray(rows) || !rows.length) throw new Error("Supply a nonempty JSON array")
const doc = source ? await PDFDocument.load(await readFile(source)) : await PDFDocument.create()
const font = await doc.embedFont(StandardFonts.HelveticaBold)
for (const row of rows) {
  if (typeof row?.name !== "string" || !Number.isFinite(row.count)) {
    throw new Error("Each row needs a name string and a numeric count")
  }
  // PDF points start at the bottom left. To edit an existing page use doc.getPage(index).
  const page = doc.addPage([595, 842])
  page.drawRectangle({ x: 40, y: 750, width: 515, height: 50, color: rgb(.9, .94, 1) })
  page.drawText(row.name, { x: 50, y: 765, size: 18, font })
  page.drawText("Items", { x: 50, y: 710, size: 12 })
  page.drawText(String(row.count), { x: 240, y: 710, size: 12 })
}
await writeFile(output, await doc.save(), { flag: "wx" })
