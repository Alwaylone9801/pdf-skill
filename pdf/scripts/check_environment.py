# SPDX-License-Identifier: Apache-2.0

"""Locate PDF dependencies for one task or all tasks. No installation or changes."""

import argparse
from importlib.util import find_spec
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


TASKS = {
    "read": ("pypdf pdfplumber", "pdftotext pdfimages"),
    "tables": ("pdfplumber openpyxl", ""),
    "forms": ("pypdf pdfplumber reportlab Pillow", ""),
    "create": ("reportlab", ""),
    "render": ("pypdfium2 Pillow", "pdftoppm"),
    "advanced": ("pikepdf pdfplumber", "qpdf"),
    "javascript": ("", "node"),
    "ocr": ("tesserocr pypdf pypdfium2 Pillow", "tesseract ocrmypdf"),
}


def probe(command):
    try:
        result = subprocess.run(command, capture_output=True, timeout=10, check=True,
                                encoding="utf-8", errors="replace")
        return result.stdout + "\n" + result.stderr
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        print(f"  Could not query {command[0]} ({type(exc).__name__})")
        return ""


def check_node(node):
    # Resolve from the working directory without loading project code.
    names = ["pdf-lib", "@pdf-lib/fontkit", "pdfjs-dist/legacy/build/pdf.mjs", "@napi-rs/canvas"]
    script = """for (const name of process.argv.slice(1)) {
        try { require.resolve(name); console.log(name) } catch {}
    }"""
    found = probe([node, "-e", script, *names]).splitlines()
    for name in names:
        print(f"  {name}  {'found' if name in found else 'missing from current project'}")


def check_ocr(args, packages, cli):
    wanted = set(args.lang.split("+"))
    routes = []
    data = args.tessdata
    if cli:
        cmd = [cli, "--list-langs"]
        if data:
            cmd.extend(["--tessdata-dir", str(data)])
        output = probe(cmd)
        # Windows builds may report script models with a backslash.
        languages = {line.strip().replace("\\", "/") for line in output.splitlines()
                     if re.fullmatch(r"[\w/\\-]+", line.strip())}
        if languages:
            sample = sorted(languages & wanted) + sorted(languages - wanted)[:10]
            print(f"  CLI languages ({len(languages)})  " + ", ".join(sample)
                  + (" ..." if len(sample) < len(languages) else ""))
        directory = re.search(r'List of available languages in "([^"]+)"', output)
        cli_data = data or (Path(directory[1]) if directory else None)
        if not data and cli_data:
            print(f"  CLI tessdata  {cli_data}")
        if not output:
            print("  CLI languages unverified")
        elif wanted - languages:
            print("  CLI languages missing  " + ", ".join(sorted(wanted - languages)))
        else:
            routes.append(("Tesseract CLI", cli_data))
    if "tesserocr" in packages:
        if not data:
            print("  tesserocr needs --tessdata or TESSDATA_PREFIX")
        else:
            missing = [lang for lang in sorted(wanted) if not (data / (lang + ".traineddata")).is_file()]
            if missing:
                print("  tesserocr languages missing  " + ", ".join(missing))
            elif "Pillow" in packages:
                routes.append(("tesserocr", data))
            else:
                print("  tesserocr image text needs Pillow")
    text = [name for name, _ in routes]
    print(f"  Image text ({args.lang})  {', '.join(text) or 'unavailable'}")
    if "Pillow" not in packages:
        print("  Image crop needs Pillow")
    missing = {"pypdf", "pypdfium2", "Pillow"} - packages
    if missing:
        print("  Selected-page PDF also needs " + ", ".join(sorted(missing)))
    elif routes:
        pdf = [name for name, folder in routes if folder and (folder / "pdf.ttf").is_file()]
        print("  Selected-page PDF  " + (", ".join(pdf) or "check --tessdata and pdf.ttf"))
    else:
        print("  Selected-page PDF needs an image text route")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--task", choices=TASKS)
    scope.add_argument("--all", action="store_true")
    parser.add_argument("--tesseract", default="tesseract", help="CLI name or full executable path")
    parser.add_argument("--tessdata", type=Path, default=os.getenv("TESSDATA_PREFIX") or None)
    parser.add_argument("--lang", default="eng", help="OCR language codes such as chi_sim+eng")
    args = parser.parse_args()
    if not all(re.fullmatch(r"[\w-]+(?:/[\w-]+)*", lang) for lang in args.lang.split("+")):
        parser.error("Use language codes such as chi_sim+eng")
    print(f"Python {sys.version.split()[0]}  {sys.executable}")
    print("Discovery only. Optional alternatives may be missing. Test the chosen route on a sample.")
    for task in TASKS if args.all else [args.task]:
        print(f"[{task}]")
        modules, commands = TASKS[task]
        packages = set()
        tools = {}
        for name in modules.split():
            if find_spec("PIL" if name == "Pillow" else name) is not None:
                packages.add(name)
            print(f"  {name}  {'found' if name in packages else 'missing'}")
        for name in commands.split():
            tools[name] = shutil.which(args.tesseract if name == "tesseract" else name)
            print(f"  {name}  {tools[name] or 'missing'}")
        if task == "ocr":
            check_ocr(args, packages, tools["tesseract"])
        if task == "javascript" and tools["node"]:
            check_node(tools["node"])


if __name__ == "__main__":
    main()
