import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
import reportlab
from reportlab.pdfgen import canvas


SCRIPTS = Path(__file__).resolve().parents[1] / "pdf" / "scripts"


class StaticFormTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.input = self.root / "static form.pdf"
        doc = canvas.Canvas(str(self.input), pagesize=(300, 400))
        for i in range(3):
            doc.drawString(50, 335, f"Name {i + 1}")
            doc.rect(48, 280, 10, 10)
            doc.line(40, 320, 250, 320)
            doc.line(40, 300, 250, 300)
            doc.showPage()
        doc.save()
        self.fields = self.root / "fields.json"
        self.output = self.root / "filled form.pdf"

    def call(self, script, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / script), *map(str, args)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def write_fields(self, page, size, box, label=None, text="Ada Example"):
        field = {
            "page_number": page, "entry_bounding_box": box,
            "entry_text": {"text": text, "font_size": 12, "font_color": "cc0000"},
        }
        if label:
            field["label_bounding_box"] = label
        self.fields.write_text(json.dumps({
            "pages": [{"page_number": page, **size}], "form_fields": [field]
        }), encoding="utf-8")

    def assert_red_in_box(self, path, box):
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            marks = [
                (i % rgb.width, i // rgb.width)
                for i, (r, g, b) in enumerate(rgb.get_flattened_data())
                if r > 120 and r > g * 1.8 and r > b * 1.8
            ]
        self.assertGreater(len(marks), 40)
        x0, y0, x1, y1 = box
        self.assertTrue(all(x0 <= x < x1 and y0 <= y < y1 for x, y in marks))

    def test_point_and_pixel_examples_match_in_page_space(self):
        rectangles = []
        for name in ("points", "pixels"):
            fields = SCRIPTS.parent / "examples" / "forms" / (name + ".json")
            output = self.root / (name + ".pdf")
            self.call("fill_static_form.py", self.input, fields, output, "--annotations")
            annotations = PdfReader(output).pages[1]["/Annots"]
            self.assertEqual([r.get_object()["/Contents"] for r in annotations], ["Ada Example", "X"])
            rectangles.append([list(r.get_object()["/Rect"]) for r in annotations])
        self.assertEqual(rectangles[0], rectangles[1])
        self.assertEqual(rectangles[0][1], [49, 281, 57, 289])

    def test_extract_fill_and_render_selected_page(self):
        structure = self.root / "structure.json"
        self.call("extract_form_structure.py", self.input, structure, "--page", 2)
        data = json.loads(structure.read_text(encoding="utf-8"))
        self.assertEqual(data["pages"], [{"page_number": 2, "pdf_width": 300, "pdf_height": 400}])
        self.assertIn("Name", [item["text"] for item in data["labels"]])
        self.assertEqual(data["checkboxes"][0]["box"], [48, 110, 58, 120])
        self.assertEqual(data["row_boundaries"], [
            {"page_number": 2, "row_top": 80, "row_bottom": 100, "row_height": 20}
        ])

        box = [112, 51, 218, 71]
        self.write_fields(2, {"pdf_width": 300, "pdf_height": 400}, box, [50, 53, 94, 68])
        self.call("check_bounding_boxes.py", self.fields)
        self.call("fill_static_form.py", self.input, self.fields, self.output)
        pdf = PdfReader(self.output)
        self.assertEqual(len(pdf.pages), 3)
        self.assertIn("Ada Example", pdf.pages[1].extract_text())
        self.assertNotIn("Ada Example", pdf.pages[0].extract_text())
        self.assertNotIn("Ada Example", PdfReader(self.input).pages[1].extract_text())

        images = self.root / "rendered"
        self.call("convert_pdf_to_images.py", self.output, images, "--pages", "2", "--dpi", 144)
        self.assertEqual(sorted(p.name for p in images.iterdir()), ["page_2.png"])
        image = images / "page_2.png"
        with Image.open(image) as png:
            self.assertEqual(png.size, (600, 800))
        self.assert_red_in_box(image, [2 * x for x in box])

    def test_fill_using_pixel_coordinates_on_rotated_cropped_page(self):
        writer = PdfWriter(clone_from=PdfReader(self.input))
        page = writer.pages[0]
        page.cropbox = RectangleObject((20, 40, 280, 360))
        page.rotate(90)
        rotated = self.root / "rotated.pdf"
        with rotated.open("wb") as f:
            writer.write(f)

        images = self.root / "before"
        self.call("convert_pdf_to_images.py", rotated, images, "--pages", "1", "--dpi", 144)
        with Image.open(images / "page_1.png") as png:
            width, height = png.size
        self.assertEqual((width, height), (640, 520))
        box = [58, 84, 272, 135]
        self.write_fields(1, {"image_width": width, "image_height": height}, box)
        self.call("fill_static_form.py", rotated, self.fields, self.output)
        after = self.root / "after"
        self.call("convert_pdf_to_images.py", self.output, after, "--pages", "1", "--dpi", 144)
        self.assert_red_in_box(after / "page_1.png", box)

    def test_preview_scales_points_and_supports_pixel_coordinates(self):
        image = self.root / "before.png"
        preview = self.root / "preview.png"
        Image.new("RGB", (600, 800), "white").save(image)
        for units, scale in (("pdf", 1), ("image", 2)):
            dimensions = {units + "_width": 300 * scale, units + "_height": 400 * scale}
            box = [v * scale for v in [120, 32, 250, 65]]
            label = [v * scale for v in [50, 35, 110, 60]]
            self.write_fields(3, dimensions, box, label)
            self.call("create_validation_image.py", 3, self.fields, image, preview)
            with Image.open(preview) as out:
                self.assertEqual(out.getpixel((240, 64)), (255, 0, 0))
                self.assertEqual(out.getpixel((100, 70)), (0, 0, 255))
                self.assertEqual(out.getpixel((270, 80)), (255, 255, 255))
        self.call("create_validation_image.py", 1, self.fields, image, preview, ok=False)
        self.call("create_validation_image.py", 3, self.fields, image, image, ok=False)
        self.write_fields(3, {"image_width": 300, "image_height": 400}, [90, 40, 250, 60])
        self.call("create_validation_image.py", 3, self.fields, image, preview, ok=False)

    def test_editable_annotations_and_structure_with_asymmetric_crops_and_rotations(self):
        writer = PdfWriter(clone_from=PdfReader(self.input))
        writer.add_page(PdfReader(self.input).pages[0])
        source = self.root / "cropped.pdf"
        for i, page in enumerate(writer.pages):
            page.cropbox = RectangleObject((25, 36, 263, 356))
            page.rotate(i * 90)
        with source.open("wb") as stream:
            writer.write(stream)
        structure = self.root / "structure.json"
        self.call("extract_form_structure.py", source, structure)
        data = json.loads(structure.read_text(encoding="utf-8"))
        self.assertEqual([obj["box"] for obj in data["checkboxes"]], [
            [23, 66, 33, 76], [244, 23, 254, 33], [205, 244, 215, 254], [66, 205, 76, 215]
        ])
        box = [62, 110, 196, 135]
        fields = []
        for page in data["pages"]:
            fields.append({
                "page_number": page["page_number"], "entry_bounding_box": box,
                "entry_text": {"text": "Ada Example", "font_size": 12, "font_color": "cc0000"},
            })
        fields.append({
            "page_number": 1, "entry_bounding_box": [60, 150, 200, 170],
            "entry_text": {"text": "A second note"},
        })
        self.fields.write_text(json.dumps({"pages": data["pages"], "form_fields": fields}))
        self.call("fill_static_form.py", source, self.fields, self.output, "--annotations")
        reader = PdfReader(self.output)
        self.assertEqual(reader.pages[0]["/Annots"][1].get_object()["/Contents"], "A second note")
        for i, page in enumerate(reader.pages):
            note = page["/Annots"][0].get_object()
            self.assertEqual(note["/Subtype"], "/FreeText")
            self.assertEqual(note["/Contents"], "Ada Example")
            self.assertEqual(note["/Rotate"], i * 90)
            self.assertFalse(int(note["/F"]) & (64 | 128))  # No ReadOnly or Locked flags.
            self.assertEqual(note["/Rect"], note["/AP"]["/N"]["/BBox"])
            self.assertNotIn("Ada Example", page.extract_text())
        rendered = self.root / "annotated"
        self.call("convert_pdf_to_images.py", self.output, rendered, "--dpi", 144)
        files = [rendered / f"page_{p}.png" for p in range(1, 5)]
        if shutil.which("pdftoppm"):
            subprocess.run(
                ["pdftoppm", "-png", "-cropbox", "-r", "144", self.output, rendered / "poppler"],
                check=True, capture_output=True,
            )
            files.extend(rendered / f"poppler-{p}.png" for p in range(1, 5))
        for path in files:
            with self.subTest(path=path.name):
                self.assert_red_in_box(path, [2 * v for v in box])

    def test_annotation_uses_embedded_font_and_pixel_box(self):
        font = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
        if not font.exists():
            self.skipTest("ReportLab has no bundled Vera font")
        box = [100, 144, 450, 190]
        self.write_fields(1, {"image_width": 600, "image_height": 800}, box, text="Łukasz")
        self.call("fill_static_form.py", self.input, self.fields, self.output,
                  "--annotations", "--font-file", font)
        note = PdfReader(self.output).pages[0]["/Annots"][0].get_object()
        self.assertEqual(note["/Contents"], "Łukasz")
        fonts = note["/AP"]["/N"]["/Resources"]["/Font"]
        self.assertTrue(any(f.get_object()["/Subtype"] == "/TrueType" for f in fonts.values()))
        rendered = self.root / "embedded"
        self.call("convert_pdf_to_images.py", self.output, rendered, "--pages", "1", "--dpi", 144)
        self.assert_red_in_box(rendered / "page_1.png", box)

    def test_invalid_overlap_or_text_that_cannot_fit_does_not_write(self):
        size = {"pdf_width": 300, "pdf_height": 400}
        self.write_fields(1, size, [40, 40, 100, 60], [30, 30, 60, 50])
        result = self.call("check_bounding_boxes.py", self.fields, ok=False)
        self.assertIn("overlaps", result.stderr)
        self.call("fill_static_form.py", self.input, self.fields, self.output, ok=False)
        self.assertFalse(self.output.exists())

        self.write_fields(1, size, [100, 100, 110, 110])
        result = self.call("fill_static_form.py", self.input, self.fields, self.output, ok=False)
        self.assertIn("too large", result.stderr)
        self.assertFalse(self.output.exists())

    def test_invalid_page_selection_does_not_render(self):
        images = self.root / "rendered"
        self.call("convert_pdf_to_images.py", self.input, images, "--pages", "1,4", ok=False)
        self.assertFalse(images.exists())


if __name__ == "__main__":
    unittest.main()
