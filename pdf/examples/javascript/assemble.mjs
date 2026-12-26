// SPDX-License-Identifier: Apache-2.0
// Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

// node assemble.mjs combined.pdf a.pdf all b.pdf 2,1
// node assemble.mjs part.pdf a.pdf 2
import { readFile, writeFile } from "node:fs/promises"
import { PDFDocument } from "pdf-lib"

const [output, ...inputs] = process.argv.slice(2)
if (!inputs.length || inputs.length % 2 !== 0) {
  throw new Error("Use node assemble.mjs output.pdf input.pdf all [second.pdf 2,1]")
}
const out = await PDFDocument.create()
for (let i = 0; i < inputs.length; i += 2) {
  const file = inputs[i], selection = inputs[i + 1]
  const src = await PDFDocument.load(await readFile(file))
  const indices = selection === "all" ? src.getPageIndices() : selection.split(",").map(value => {
    const n = Number(value)
    if (!Number.isInteger(n) || n < 1 || n > src.getPageCount()) {
      throw new RangeError(`${file} needs pages in 1-${src.getPageCount()}`)
    }
    return n - 1
  })
  for (const page of await out.copyPages(src, indices)) out.addPage(page)
}
await writeFile(output, await out.save(), { flag: "wx" })
