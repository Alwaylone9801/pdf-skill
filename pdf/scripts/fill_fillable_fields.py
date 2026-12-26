# SPDX-License-Identifier: Apache-2.0
# Modified from Anthropic's PDF skill for this project. See NOTICE.txt.

"""Fill visible AcroForm fields while preserving their interactivity."""

import argparse
import json
from pathlib import Path

from extract_form_field_info import get_field_info, has_xfa, iter_widgets


def check_value(info, value):
    field_id = info["field_id"]
    field_type = info["type"]
    if info.get("ambiguous"):
        raise ValueError(f"Separate field objects share the name {field_id!r}")
    if info.get("read_only"):
        raise ValueError(f"Field {field_id!r} is marked read-only")
    if not isinstance(value, str):
        raise ValueError(f"Field {field_id!r} requires a string value")
    if field_type == "text":
        return
    if field_type == "checkbox":
        allowed = [info[key] for key in ("checked_value", "unchecked_value") if key in info]
    elif field_type == "radio_group":
        allowed = [option["value"] for option in info["radio_options"]]
    elif field_type == "choice":
        if info.get("multi_select"):
            raise ValueError(f"Field {field_id!r} requires a helper that supports multi-select lists")
        allowed = [option["value"] for option in info["choice_options"]]
        matches = allowed.count(value)
        if matches > 1:
            raise ValueError(f"Field {field_id!r} has more than one option with the same export value")
        if matches == 0 and info.get("editable"):
            return
    else:
        raise ValueError(f"Field type {field_type!r} is unsupported for {field_id!r}")
    if not allowed:
        raise ValueError(f"No supported widget states or options were found for {field_id!r}")
    if value not in allowed:
        raise ValueError(f"Invalid value {value!r} for {field_id!r}. Expected one of {allowed!r}")


def read_values(fields_json_path, fields):
    entries = json.loads(fields_json_path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list):
        raise ValueError("The field values file must contain a JSON list")
    field_info = {entry["field_id"]: entry for entry in fields}
    updates = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("field_id"), str):
            raise ValueError("Every entry needs a string field_id")
        field_id = entry["field_id"]
        if field_id not in field_info:
            raise ValueError(f"Unknown field {field_id!r}")
        info = field_info[field_id]
        page = entry.get("page")
        if type(page) is not int or page not in info.get("pages", [info["page"]]):
            raise ValueError(f"Page {page!r} does not contain a widget for {field_id!r}")
        if "value" not in entry:
            continue
        value = entry["value"]
        check_value(info, value)
        if field_id in updates and updates[field_id][1] != value:
            raise ValueError(f"Conflicting values for {field_id!r}")
        updates[field_id] = info, value
    if not updates:
        raise ValueError("Supply at least one field value")
    return updates


def update_field(writer, info, value, field, auto_regenerate):
    from pypdf.generic import ArrayObject, NameObject, NumberObject, TextStringObject
    from pypdf.constants import FieldDictionaryAttributes

    Ff = FieldDictionaryAttributes.FfBits

    field_id = info["field_id"]
    field_type = info["type"]
    page_numbers = info.get("pages", [info["page"]])
    pages = [writer.pages[number - 1] for number in page_numbers]
    kind, flags_key, opt_key = map(NameObject, ("/FT", "/Ff", "/Opt"))
    temporary = {}

    # Give the writer the resolved field type and flags when inherited.
    for key in (kind, flags_key):
        if key not in field and field.get_inherited(key) is not None:
            field[key] = field.get_inherited(key).get_object()
            temporary[key] = None

    appearance_value = value
    selected_index = None
    try:
        if field_type == "choice":
            options = info["choice_options"]
            for index, option in enumerate(options):
                if option["value"] == value:
                    selected_index, appearance_value = index, option["text"]
                    break
            if not (int(field.get(flags_key, 0)) & Ff.Combo):
                if sum(option["text"] == appearance_value for option in options) > 1:
                    raise ValueError(f"Listbox {field_id!r} has duplicate labels for the selected option")
                # pypdf expects listbox options to be strings when drawing.
                # Keep export values in the stored form, labels in the appearance.
                raw_options = field.get_inherited(opt_key, [])
                if any(isinstance(entry.get_object(), ArrayObject) for entry in raw_options):
                    temporary[opt_key] = field.get(opt_key)
                    field[opt_key] = ArrayObject(TextStringObject(option["text"]) for option in options)

        writer.update_page_form_field_values(pages, {field_id: appearance_value}, auto_regenerate=auto_regenerate)
    finally:
        for key, original in temporary.items():
            if original is None:
                del field[key]
            else:
                field[key] = original

    if field_type in {"checkbox", "radio_group"}:
        field[NameObject("/V")] = NameObject(value)
    elif field_type == "choice":
        field[NameObject("/V")] = TextStringObject(value)
        if selected_index is not None and not (int(field.get_inherited(flags_key, 0)) & Ff.Combo):
            field[NameObject("/I")] = ArrayObject([NumberObject(selected_index)])


def fill_pdf_fields(input_pdf_path, fields_json_path, output_pdf_path):
    from pypdf import PdfReader, PdfWriter

    for input_path in (input_pdf_path, fields_json_path):
        if input_path.exists() and output_pdf_path.exists() and input_path.samefile(output_pdf_path):
            raise ValueError("The output must be a different file from both inputs")

    reader = PdfReader(input_pdf_path)
    if has_xfa(reader):
        raise ValueError("This PDF contains an XFA form. Use a tool that supports XFA")
    updates = read_values(fields_json_path, get_field_info(reader))
    writer = PdfWriter(clone_from=reader)
    need_appearances = reader.root_object["/AcroForm"].get("/NeedAppearances")
    # A source may rely on viewer regeneration for fields we never touch.
    auto_regenerate = None if getattr(need_appearances, "value", False) else False
    writer_fields = {}
    for page, field_id, field, _ in iter_widgets(writer.pages):
        writer_fields[field_id] = field
        local_name = str(field.get("/T", ""))
        if field_id != local_name and local_name in updates:
            other = updates[local_name][0]
            if page in other.get("pages", [other["page"]]):
                raise ValueError(f"The writer cannot distinguish {local_name!r} and {field_id!r} on page {page}")
    for field_id, (info, value) in updates.items():
        update_field(writer, info, value, writer_fields[field_id], auto_regenerate)
    with output_pdf_path.open("wb") as output:
        writer.write(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_pdf", type=Path)
    parser.add_argument("field_values_json", type=Path)
    parser.add_argument("output_pdf", type=Path)
    args = parser.parse_args()
    try:
        fill_pdf_fields(args.input_pdf, args.field_values_json, args.output_pdf)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
