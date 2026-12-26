# Page operations

*Modified from Anthropic's PDF skill. See NOTICE.txt.*

Use `pypdf`. Run a linked Python file with the example arguments below, replacing names and file page numbers. Choose a new output path. Reopen results and compare page anchors such as titles or images. A page count cannot catch swaps.

## Select, merge, split or rotate

- [Assemble](../examples/operations/assemble.py) with `merged.pdf --source a.pdf 1,3,4 --source b.pdf all --rotate 1 90`. The optional rotation applies clockwise to **output** page 1. Repeat `--source` and `--rotate` as needed. Use a single source to reorder or extract pages.
- [Split](../examples/operations/split.py) with `a.pdf parts --size 3` to write groups of three into a new directory. Omit `--size` for individual pages.

Page selection can lose document-level features. Check bookmarks, links and forms where relevant. Before merging independent forms with duplicate field names, give each reader a unique group with `reader.add_form_topname("group1")` and verify the resulting IDs.

CLI alternatives include `qpdf --empty --pages a.pdf 1,3-4 b.pdf 1-z -- merged.pdf` and `pdftk a.pdf b.pdf cat output joined.pdf`.

## Crop or watermark

[Crop or overlay](../examples/operations/watermark.py) takes an existing mark or a [transparent text mark](../examples/create/mark.py). Example invocations:

```sh
python "<skill>/examples/create/mark.py" "mark.pdf" "DRAFT"
python "<skill>/examples/operations/watermark.py" "a.pdf" "marked.pdf" --mark "mark.pdf" --pages 1 3
python "<skill>/examples/operations/watermark.py" "a.pdf" "cropped.pdf" --inset 12
```

Omitting `--pages` targets all pages. Inset hides equal margins in PDF points. Hidden content remains in the file. Use a redaction workflow for sensitive content. Verify placement on rotated pages, margins, and any untouched pages.

## Passwords

[Passwords](../examples/operations/passwords.py) uses `pypdf[crypto]` and interactive prompts. Keep passwords out of arguments, files and logs. Use an interactive terminal or a secure existing input channel.

- `protect a.pdf protected.pdf` sets separate opening and owner passwords. Add `--no-print` only if requested.
- `open-copy protected.pdf plain.pdf` saves an unprotected copy with the supplied password when authorized.

Check `is_encrypted` on a fresh reader, test the intended password and inspect `reader.user_access_permissions`. Viewer permissions are separate from the opening password.
