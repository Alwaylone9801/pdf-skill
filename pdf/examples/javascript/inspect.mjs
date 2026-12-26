// SPDX-License-Identifier: Apache-2.0
// Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

// node inspect.mjs input.pdf new-directory 3 --png
// node inspect.mjs input.pdf new-directory all
import { mkdir, readFile, writeFile } from "node:fs/promises"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { getDocument } from "pdfjs-dist/legacy/build/pdf.mjs"

const [path, output, selection, preview, ...extra] = process.argv.slice(2)
if (!selection || (preview && preview !== "--png") || extra.length) {
  throw new Error("Use node inspect.mjs input.pdf new-directory page-number-or-all [--png]")
}
const base = import.meta.resolve("pdfjs-dist/package.json")
const task = getDocument({
  data: new Uint8Array(await readFile(path)),
  standardFontDataUrl: fileURLToPath(new URL("standard_fonts/", base)).replaceAll("\\", "/")
})
try {
  const pdf = await task.promise
  const first = selection === "all" ? 1 : Number(selection)
  const last = selection === "all" ? pdf.numPages : first
  if (!Number.isInteger(first) || first < 1 || first > pdf.numPages) {
    throw new RangeError(`Choose a page in 1-${pdf.numPages} or all`)
  }
  await mkdir(output) // Fail on existing output to avoid overwrites and stale previews.
  for (let n = first; n <= last; n++) {
    const page = await pdf.getPage(n)
    const { items } = await page.getTextContent()
    const text = items.filter(t => "str" in t).map(t => ({
      text: t.str, x: t.transform[4], y: t.transform[5], width: t.width, height: t.height
    }))
    const annotations = []
    for (const a of await page.getAnnotations()) {
      const item = { type: a.subtype, rect: a.rect, url: a.url, dest: a.dest,
        field: a.fieldName, value: a.fieldValue, contents: a.contentsObj?.str }
      if (a.subtype === "Link" && a.dest != null) {
        try {
          const dest = typeof a.dest === "string" ? await pdf.getDestination(a.dest) : a.dest
          const ref = dest?.[0]
          const index = Number.isInteger(ref) ? ref : await pdf.getPageIndex(ref)
          item.targetPage = index >= 0 && index < pdf.numPages ? index + 1 : null
        } catch { item.targetPage = null }
      }
      annotations.push(item)
    }
    const prefix = join(output, `page-${n}`)
    await writeFile(prefix + ".json", JSON.stringify({ page: n, text, annotations }), { flag: "wx" })
    if (preview === "--png") {
      const viewport = page.getViewport({ scale: 1.5 })
      const surface = pdf.canvasFactory.create(Math.ceil(viewport.width), Math.ceil(viewport.height))
      try {
        await page.render({ canvasContext: surface.context, viewport }).promise
        await writeFile(prefix + ".png", surface.canvas.toBuffer("image/png"), { flag: "wx" })
      } finally {
        pdf.canvasFactory.destroy(surface)
      }
    }
    page.cleanup()
  }
} finally {
  await task.destroy()
}
