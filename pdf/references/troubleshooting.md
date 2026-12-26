# Tools and recovery

*Modified from the Anthropic and OpenAI PDF skills. See NOTICE.txt.*

## Missing dependencies

Check what is already available in the current interpreter and on PATH. Use an existing project environment when possible. Add only the tools needed for the chosen workflow.

If the environment is unclear, run `python "<skill>/scripts/check_environment.py" --task tables` with the intended interpreter. Choose `read`, `tables`, `forms`, `create`, `render`, `advanced`, `javascript` or `ocr`. Use `--all` for setup only. Python scripts accept `--help` without third-party packages. Discovery cannot prove a package will load. Test the chosen route on one relevant input.

For OCR add `--lang chi_sim+eng` and optionally `--tesseract "path/to/tesseract.exe"` or `--tessdata "path/to/tessdata"`. A running process may have an old PATH. Use full paths or start a new session. For JavaScript check from the project containing the examples.

| Task | Python packages or local tools |
| --- | --- |
| Inspect, split, merge, interact with forms | `pypdf`, with `pypdf[crypto]` for AES |
| Extract positioned text or static form structure | `pdfplumber` |
| Export Excel tables | `pdfplumber` and `openpyxl` |
| Generate PDFs or fill static pages | `reportlab` and `pypdf` for overlays |
| Render pages or preview boxes | `pypdfium2` and `Pillow` for the renderer, `Pillow` alone for the preview |
| CLI rendering, text or images | Poppler's `pdftoppm`, `pdftotext` or `pdfimages` |
| OCR, repair, JavaScript | See [OCR](ocr.md), [Advanced](advanced.md), or [JavaScript](javascript.md) for the specific route |

For example, use `uv pip install pypdfium2 Pillow` in a virtual environment or `python -m pip install pypdfium2 Pillow` with the intended interpreter. When system installation is appropriate, Poppler is available through `brew install poppler` on macOS or `apt-get install poppler-utils` on Debian/Ubuntu. On Windows, prefer the Python renderer if CLI tools are absent. Confirm the chosen executable is accessible in the environment running the task. If installation is unavailable, try an existing equivalent and report the unmet requirement if still blocked.

## Diagnose before retrying

- **Unreadable text.** Compare a small region with the rendered page. Try positional extraction or another text engine before OCR. A font mapping error can affect only certain characters.
- **Cannot open.** Check that the input is actually a PDF, is complete, and opens in another reader. For passwords see [Operations](operations.md). For structural errors see [Advanced](advanced.md).
- **Absent form entries.** Compare stored values with appearance streams and rendered pages. Check widget type, supported characters, CropBox, rotation and whether annotations are displayed. Use [Forms](forms.md) for coordinate checks.
- **Unexpected page count or stale render.** Check zero-based indices, inclusive file ranges, and that previews come from the latest output. Use a fresh preview directory for changed page ranges.

## Workspace

Follow user and project paths. Otherwise `tmp/pdfs/` for intermediates and `output/pdf/` for deliverables are convenient defaults. Use descriptive names and avoid collisions. Remove only scratch files created for this task when no longer needed. Keep user inputs and requested intermediate deliverables.
