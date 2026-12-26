import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject
from reportlab.pdfgen import canvas


SCRIPTS = Path(__file__).resolve().parents[1] / "pdf" / "scripts"


class InteractiveFormTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.source = self.work / "source.pdf"
        self.output = self.work / "output.pdf"
        self.values = self.work / "values.json"
        self.info = self.work / "info.json"

        pdf = canvas.Canvas(str(self.source))
        form = pdf.acroForm
        options = [("East Region", "r01"), ("West Region", "r02"), "Other"]
        pdf.drawString(20, 800, "Form example")
        form.textfield(name="name", value="Example", x=20, y=745)
        form.checkbox(name="enabled", x=20, y=710)
        form.choice(name="region", value="r01", options=options, x=20, y=665)
        form.listbox(name="office", value="r01", options=options, x=20, y=615)
        form.radio(name="priority", value="normal", selected=True, x=20, y=580)
        form.radio(name="priority", value="high", x=80, y=580)
        pdf.showPage()
        pdf.save()

    def run_helper(self, script, *args, check=True):
        return subprocess.run(
            [sys.executable, SCRIPTS / script, *args],
            check=check,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_example_values_match_real_widgets(self):
        template = SCRIPTS.parent / "examples" / "forms" / "values.json"
        self.run_helper("fill_fillable_fields.py", self.source, template, self.output)
        saved = PdfReader(self.output).get_fields()
        for entry in json.loads(template.read_text(encoding="utf-8")):
            self.assertEqual(saved[entry["field_id"]]["/V"], entry["value"])

    def test_extracts_options_and_fills_visible_appearances(self):
        detection = self.run_helper("check_fillable_fields.py", self.source)
        self.assertIn("AcroForm fields", detection.stdout)
        self.run_helper("extract_form_field_info.py", self.source, self.info)
        fields = {field["field_id"]: field for field in json.loads(self.info.read_text(encoding="utf-8"))}
        self.assertEqual(fields["name"]["page"], 1)
        self.assertEqual(len(fields["name"]["rect"]), 4)
        self.assertEqual(fields["region"]["choice_options"], [
            {"value": "r01", "text": "East Region"},
            {"value": "r02", "text": "West Region"},
            {"value": "Other", "text": "Other"},
        ])
        self.assertEqual(fields["enabled"]["unchecked_value"], "/Off")
        self.assertEqual({option["value"] for option in fields["priority"]["radio_options"]},
                         {"/normal", "/high"})

        expected = {
            "name": "Morgan Example",
            "enabled": fields["enabled"]["checked_value"],
            "region": "r02",
            "office": "r02",
            "priority": "/high",
        }
        self.values.write_text(json.dumps([
            {"field_id": name, "page": 1, "value": value} for name, value in expected.items()
        ]), encoding="utf-8")
        original = self.source.read_bytes()
        self.run_helper("fill_fillable_fields.py", self.source, self.values, self.output)
        self.assertEqual(self.source.read_bytes(), original)

        result = PdfReader(self.output)
        actual = result.get_fields()
        self.assertEqual({field: value.get("/V") for field, value in actual.items()}, expected)
        self.assertFalse(result.root_object["/AcroForm"]["/NeedAppearances"].value)
        self.assertIsInstance(actual["enabled"]["/V"], NameObject)
        self.assertIsInstance(actual["priority"]["/V"], NameObject)

        widgets = [reference.get_object() for reference in result.pages[0]["/Annots"]]
        widgets_by_name = {widget.get("/T"): widget for widget in widgets if "/T" in widget}
        self.assertIn(b"Morgan Example", widgets_by_name["name"]["/AP"]["/N"].get_data())
        self.assertEqual(widgets_by_name["enabled"]["/AS"], expected["enabled"])
        self.assertEqual(widgets_by_name["region"]["/Opt"][1], ["r02", "West Region"])
        self.assertIn(b"West Region", widgets_by_name["region"]["/AP"]["/N"].get_data())
        self.assertNotIn(b"r02", widgets_by_name["region"]["/AP"]["/N"].get_data())
        self.assertEqual(widgets_by_name["office"]["/Opt"][1], ["r02", "West Region"])
        self.assertEqual(list(widgets_by_name["office"]["/I"]), [1])
        self.assertIn(b"West Region", widgets_by_name["office"]["/AP"]["/N"].get_data())
        self.assertEqual({widget["/AS"] for widget in widgets if "/T" not in widget}, {"/Off", "/high"})

        previews = []
        for name, path in (("before", self.source), ("after", self.output)):
            directory = self.work / name
            self.run_helper("convert_pdf_to_images.py", path, directory, "--pages", "1", "--dpi", "72")
            with Image.open(directory / "page_1.png") as png:
                previews.append(png.convert("RGB"))
        difference = ImageChops.difference(*previews)
        page_height = difference.height
        left, bottom, right, top = fields["name"]["rect"]
        self.assertIsNotNone(difference.crop((left, page_height - top, right, page_height - bottom)).getbbox())
        self.assertIsNone(difference.crop((0, 0, 200, page_height - 790)).getbbox())

    def test_rejects_invalid_input_before_producing_output(self):
        for entry in (
            {"field_id": "name", "page": 2, "value": "wrong page"},
            {"field_id": "unknown", "page": 1, "value": "unknown field"},
            {"field_id": "region", "page": 1, "value": "West Region"},
        ):
            with self.subTest(entry=entry):
                self.values.write_text(json.dumps([entry]), encoding="utf-8")
                result = self.run_helper("fill_fillable_fields.py", self.source, self.values, self.output, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.output.exists())

        original = self.source.read_bytes()
        result = self.run_helper("extract_form_field_info.py", self.source, self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.source.read_bytes(), original)

    def test_fills_each_widget_for_a_shared_field(self):
        raw = self.work / "raw.pdf"
        multi_page = self.work / "shared.pdf"
        pdf = canvas.Canvas(str(raw))
        for page in (1, 2):
            pdf.drawString(20, 800, f"Page {page}")
            pdf.acroForm.textfield(name="shared", value="Original", x=20, y=745)
            pdf.showPage()
        pdf.save()
        writer = PdfWriter(clone_from=raw)
        widgets = [page["/Annots"][0] for page in writer.pages]
        shared = DictionaryObject({
            NameObject("/Kids"): ArrayObject(widgets),
            NameObject("/FT"): NameObject("/Tx"),
            NameObject("/T"): TextStringObject("shared"),
            NameObject("/V"): TextStringObject("Original"),
        })
        shared_ref = writer._add_object(shared)
        writer.root_object["/AcroForm"][NameObject("/Fields")] = ArrayObject([shared_ref])
        for widget in widgets:
            item = widget.get_object()
            for key in ("/FT", "/T", "/V", "/DV"):
                item.pop(key, None)
            item[NameObject("/Parent")] = shared_ref
        writer.set_need_appearances_writer(True)
        writer.write(multi_page)

        self.run_helper("extract_form_field_info.py", multi_page, self.info)
        data = json.loads(self.info.read_text(encoding="utf-8"))
        self.assertEqual([field["field_id"] for field in data], ["shared"])
        self.assertEqual(data[0]["pages"], [1, 2])
        self.values.write_text(json.dumps([{"field_id": "shared", "page": 2, "value": "Both pages"}]), encoding="utf-8")
        self.run_helper("fill_fillable_fields.py", multi_page, self.values, self.output)
        result = PdfReader(self.output)
        self.assertEqual(result.get_fields()["shared"]["/V"], "Both pages")
        self.assertTrue(result.root_object["/AcroForm"]["/NeedAppearances"].value)
        for page in result.pages:
            widget = page["/Annots"][0].get_object()
            self.assertIn(b"Both pages", widget["/AP"]["/N"].get_data())

    def test_distinguishes_static_and_xfa_inputs(self):
        static = self.work / "static.pdf"
        pdf = canvas.Canvas(str(static))
        pdf.drawString(20, 700, "Name __________________")
        pdf.showPage()
        pdf.save()
        self.assertIn("No AcroForm fields", self.run_helper("check_fillable_fields.py", static).stdout)

        xfa = self.work / "xfa.pdf"
        writer = PdfWriter(clone_from=self.source)
        writer.root_object["/AcroForm"][NameObject("/XFA")] = TextStringObject("test sentinel")
        writer.write(xfa)
        self.assertIn("XFA form detected", self.run_helper("check_fillable_fields.py", xfa).stdout)
        self.assertNotEqual(
            self.run_helper("extract_form_field_info.py", xfa, self.info, check=False).returncode, 0
        )
        self.assertFalse(self.info.exists())


if __name__ == "__main__":
    unittest.main()
