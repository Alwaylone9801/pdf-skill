# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Inspect the fields attached to AcroForm widgets."""

import argparse
import json
from pathlib import Path


def has_xfa(reader):
    acroform = reader.root_object.get("/AcroForm")
    return acroform is not None and "/XFA" in acroform.get_object()


def field_name(field):
    parts = []
    visited = set()
    while field is not None:
        if id(field) in visited:
            raise ValueError("Cycle in AcroForm field hierarchy")
        visited.add(id(field))
        if "/TM" in field:
            parts.append(str(field["/TM"]))
            break
        if "/T" in field:
            parts.append(str(field["/T"]))
        parent = field.get("/Parent")
        field = parent.get_object() if parent is not None else None
    return ".".join(reversed(parts))


def iter_widgets(pages):
    from pypdf.generic import ArrayObject

    for page_num, page in enumerate(pages, 1):
        annotations = page.get("/Annots")
        if annotations is None:
            continue
        annotations = annotations.get_object()
        if not isinstance(annotations, ArrayObject):
            continue
        for reference in annotations:
            widget = reference.get_object()
            if widget.get("/Subtype") != "/Widget":
                continue
            parent = widget.get("/Parent")
            field = widget if "/T" in widget or parent is None else parent.get_object()
            field_id = field_name(field)
            if field_id and "/Rect" in widget:
                yield page_num, field_id, field, widget


def button_states(widget):
    from pypdf.generic import DictionaryObject, StreamObject

    appearance = widget.get("/AP")
    if appearance is not None:
        normal = appearance.get_object().get("/N")
        if normal is not None:
            normal = normal.get_object()
            if isinstance(normal, DictionaryObject) and not isinstance(normal, StreamObject):
                return {str(key) for key in normal}
    return set()


def build_field_info(field_id, field):
    from pypdf.constants import FieldDictionaryAttributes
    from pypdf.generic import ArrayObject

    Ff = FieldDictionaryAttributes.FfBits

    info = {"field_id": field_id}
    field_type = field.get_inherited("/FT")
    flags = Ff(int(field.get_inherited("/Ff", 0)))
    if flags & Ff.ReadOnly:
        info["read_only"] = True
    if field_type == "/Tx":
        info["type"] = "text"
    elif field_type == "/Btn":
        if flags & Ff.Pushbutton:
            info["type"] = "push_button"
        elif flags & Ff.Radio:
            info.update(type="radio_group", radio_options=[])
        else:
            info["type"] = "checkbox"
    elif field_type == "/Ch":
        options = []
        for option in field.get_inherited("/Opt", []):
            option = option.get_object()
            if isinstance(option, ArrayObject) and len(option) == 2:
                value, label = map(str, option)
            elif isinstance(option, str):
                value = label = str(option)
            else:
                continue
            options.append({"value": value, "text": label})
        info.update(type="choice", choice_options=options)
        if flags & Ff.MultiSelect:
            info["multi_select"] = True
        if flags & Ff.Combo and flags & Ff.Edit:
            info["editable"] = True
    else:
        info["type"] = "signature" if field_type == "/Sig" else "unsupported"
    return info


def get_field_info(reader):
    fields, owners, states = {}, {}, {}
    for page, field_id, field, widget in iter_widgets(reader.pages):
        if field_id not in fields:
            fields[field_id] = build_field_info(field_id, field)
            owners[field_id] = field
        info = fields[field_id]
        if owners[field_id] is not field:
            info["ambiguous"] = True
        rect = [float(value) for value in widget["/Rect"]]
        info.setdefault("page", page)
        info.setdefault("rect", rect)
        if page != info["page"] and page not in info.setdefault("pages", [info["page"]]):
            info["pages"].append(page)
        if info["type"] == "radio_group":
            for value in sorted(button_states(widget) - {"/Off"}):
                info["radio_options"].append({"value": value, "page": page, "rect": rect})
        elif info["type"] == "checkbox":
            states.setdefault(field_id, []).append(button_states(widget))

    for field_id, widget_states in states.items():
        on_values = set.union(*widget_states) - {"/Off"}
        if len(on_values) == 1 and all(options == on_values | {"/Off"} for options in widget_states):
            fields[field_id].update(checked_value=next(iter(on_values)), unchecked_value="/Off")
    return sorted(fields.values(), key=lambda item: (item["page"], -item["rect"][1], item["rect"][0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_pdf", type=Path)
    parser.add_argument("output_json", type=Path)
    args = parser.parse_args()

    from pypdf import PdfReader

    if args.input_pdf.exists() and args.output_json.exists() and args.input_pdf.samefile(args.output_json):
        parser.error("The output must be a different file from the input PDF")
    reader = PdfReader(args.input_pdf)
    if has_xfa(reader):
        parser.error("This PDF contains an XFA form. Use a tool that supports XFA")
    fields = get_field_info(reader)
    args.output_json.write_text(json.dumps(fields, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(fields)} fields to {args.output_json}")


if __name__ == "__main__":
    main()
