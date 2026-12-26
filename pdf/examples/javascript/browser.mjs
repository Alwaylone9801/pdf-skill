// SPDX-License-Identifier: Apache-2.0
// Adapted from examples in Anthropic's PDF skill. See NOTICE.txt.

// Place <script type="module" src="/browser.mjs"></script> in the HTML body.
// Serve pdfjs-dist/build/ at /pdfjs/ and use a same-origin or CORS-enabled PDF.
import { getDocument, GlobalWorkerOptions } from "/pdfjs/pdf.mjs"

const input = "/input.pdf"
const pageNumber = 1
GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.mjs"
const task = getDocument({ url: new URL(input, document.baseURI).href })
try {
  const doc = await task.promise
  const page = await doc.getPage(pageNumber)
  const viewport = page.getViewport({ scale: 1.5 })
  const canvas = document.createElement("canvas")
  canvas.width = Math.ceil(viewport.width)
  canvas.height = Math.ceil(viewport.height)
  await page.render({ canvasContext: canvas.getContext("2d"), viewport }).promise
  document.body.append(canvas)
} finally {
  await task.destroy()
}
