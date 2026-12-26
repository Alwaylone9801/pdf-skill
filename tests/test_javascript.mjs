// Node 24.4+ with local, optional test packages.
// npm install --prefix tmp/js-recipes --no-save pdf-lib@1.17.1 pdfjs-dist@6.5.438 @napi-rs/canvas@1.2.1
// node tests/test_javascript.mjs
// Optional browser check: npm install --prefix tmp/browser-test --no-save playwright-core
// Set PDF_TEST_BROWSER to a local Chromium-compatible executable.
import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { copyFileSync, existsSync, mkdtempDisposableSync, readFileSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import test from "node:test"

test("run the JavaScript PDF recipes in an isolated folder", async t => {
  const prefix = fileURLToPath(new URL("../tmp/js-recipes/", import.meta.url))
  const work = mkdtempDisposableSync(join(prefix, "check-"))
  t.after(() => work.remove())
  const path = file => join(work.path, file)
  const load = createRequire(path("test.mjs"))
  const { PDFDocument, PDFString } = load("pdf-lib")
  for (const file of ["report.mjs", "assemble.mjs", "inspect.mjs", "browser.mjs"]) {
    copyFileSync(new URL(`../pdf/examples/javascript/${file}`, import.meta.url), path(file))
  }
  const run = (...args) => execFileSync(process.execPath, args, { cwd: work.path, stdio: "pipe" })
  const read = file => readFileSync(path(file))
  const inspect = (dir, n) => JSON.parse(read(`${dir}/page-${n}.json`))
  writeFileSync(path("data file.json"), JSON.stringify([{ name: "North", count: 14 }, { name: "South", count: 28 }]))
  run("report.mjs", "data file.json", "a.pdf")
  const original = read("a.pdf")
  run("report.mjs", "data file.json", "b.pdf", "a.pdf")
  assert.equal((await PDFDocument.load(read("b.pdf"))).getPageCount(), 4)
  run("assemble.mjs", "combined.pdf", "a.pdf", "all", "b.pdf", "2,1")
  run("inspect.mjs", "combined.pdf", "inventory", "all")
  assert.deepEqual([1, 2, 3, 4].map(n => inspect("inventory", n).text[0].text),
                   ["North", "South", "South", "North"])
  run("assemble.mjs", "part.pdf", "a.pdf", "2")
  assert.throws(() => run("assemble.mjs", "bad.pdf", "a.pdf", "0"), /1-2/)
  assert.equal(existsSync(path("bad.pdf")), false)
  assert.throws(() => run("report.mjs", "data file.json", "a.pdf"), /EEXIST/)
  assert.throws(() => run("assemble.mjs", "a.pdf", "b.pdf", "all"), /EEXIST/)
  assert.deepEqual(read("a.pdf"), original)
  const part = await PDFDocument.load(read("part.pdf"))
  assert.equal(part.getPageCount(), 1)
  const page = part.getPage(0)
  const label = part.getForm().createTextField("Field")
  label.setText("Example")
  label.addToPage(page, { x: 50, y: 500, width: 130, height: 20 })
  page.node.addAnnot(part.context.register(part.context.obj({
    Type: "Annot", Subtype: "Link", Rect: [50, 550, 160, 565],
    A: { S: "URI", URI: PDFString.of("https://example.org/") }
  })))
  page.node.addAnnot(part.context.register(part.context.obj({
    Type: "Annot", Subtype: "Link", Rect: [50, 590, 160, 605],
    Dest: [page.ref, "Fit"]
  })))
  writeFileSync(path("input.pdf"), await part.save())
  run("inspect.mjs", "input.pdf", "results", "1", "--png")
  assert.throws(() => run("inspect.mjs", "combined.pdf", "results", "all"), /EEXIST/)
  const { annotations, text } = inspect("results", 1)
  assert.equal(text[0].text, "South")
  assert.deepEqual([text[0].x, text[0].y], [50, 765])
  assert.equal(annotations.find(a => a.type === "Link").url, "https://example.org/")
  assert.equal(annotations.find(a => a.dest != null).targetPage, 1)
  assert.equal(annotations.find(a => a.field === "Field").value, "Example")
  const canvas = load("@napi-rs/canvas")
  const png = await canvas.loadImage(read("results/page-1.png"))
  assert.deepEqual([png.width, png.height], [893, 1263])
  const ctx = canvas.createCanvas(png.width, png.height).getContext("2d")
  ctx.drawImage(png, 0, 0)
  const [r, g, b] = ctx.getImageData(80, 70, 1, 1).data
  assert.ok(r < g && g < b, "expected the report's blue header")
  run("--check", "browser.mjs")
  if (process.env.PDF_TEST_BROWSER) {
    const { chromium } = createRequire(new URL("../tmp/browser-test/run.cjs", import.meta.url))("playwright-core")
    const browser = await chromium.launch({ executablePath: process.env.PDF_TEST_BROWSER, headless: true })
    t.after(() => browser.close())
    const tab = await browser.newPage()
    const location = "https://pdf-fixture.test"
    const routes = new Map([
      ["/", ["text/html", '<body><script type="module" src="/browser.mjs"></script></body>']],
      ["/browser.mjs", ["text/javascript", read("browser.mjs")]],
      ["/input.pdf", ["application/pdf", read("a.pdf")]]
    ])
    for (const file of ["pdf.mjs", "pdf.worker.mjs"]) {
      routes.set("/pdfjs/" + file, ["text/javascript", readFileSync(load.resolve("pdfjs-dist/build/" + file))])
    }
    await tab.context().route("**/*", route => {
      const url = new URL(route.request().url())
      const asset = routes.get(url.pathname)
      if (url.origin !== location || !asset) return route.abort()
      return route.fulfill({ contentType: asset[0], body: asset[1] })
    })
    tab.on("pageerror", err => t.diagnostic(err.message))
    await tab.goto(location, { timeout: 15000 })
    const pixel = await tab.locator("canvas").evaluate(c =>
      Array.from(c.getContext("2d").getImageData(80, 70, 1, 1).data), undefined, { timeout: 10000 })
    assert.ok(pixel[0] < pixel[1] && pixel[1] < pixel[2], "expected a blue header in the browser")
  }
})
