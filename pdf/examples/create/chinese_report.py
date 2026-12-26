# SPDX-License-Identifier: Apache-2.0

"""Create an A4 report using an embeddable Chinese TrueType font and ReportLab.

Run: python chinese_report.py body.ttf report.pdf --csv measurements.csv
Omitting --csv produces a labeled demo. Never use demo values for real measurements.
Adapt the title, formulas, columns and units together when changing the experiment.
"""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path


TITLE = "矩形试片面积测量报告"


def measurements(path):
    if path is None:  # Demo only. Pass --csv to replace every row.
        return [(Decimal(3250 + i * 7 % 29).scaleb(-2), Decimal(1510 + i * 3 % 17).scaleb(-2))
                for i in range(48)]
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        for n, row in enumerate(csv.DictReader(source), 2):
            try:
                length, width = Decimal(row["length_mm"]), Decimal(row["width_mm"])
            except (KeyError, InvalidOperation, TypeError):
                raise ValueError(f"Row {n} needs numeric length_mm and width_mm") from None
            if not all(x.is_finite() and 0 < x < 1_000_000 for x in (length, width)):
                raise ValueError(f"Row {n} falls outside this layout's supported range")
            if any(x.as_tuple().exponent < -16 for x in (length, width)):
                raise ValueError(f"Row {n} needs more decimal places than this table supports")
            rows.append((length, width))
    if not rows:
        raise ValueError("The CSV contains no measurements")
    return rows


def report(font, source, style="screen", bold_font=None):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import CondPageBreak, LongTable, Paragraph, SimpleDocTemplate, TableStyle

    screen = style == "screen"
    academic = style == "academic"
    ink = HexColor("#243447" if screen else "#202020")
    accent = HexColor("#34495E") if screen else ink
    muted = HexColor("#526478" if screen else "#555555")
    rows = measurements(source)
    label = "示例数据" if source is None else "测量数据"
    pdfmetrics.registerFont(TTFont("Body", str(font)))
    if bold_font:
        pdfmetrics.registerFont(TTFont("Heading", str(bold_font)))
    heading = "Heading" if bold_font else "Body"
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=TITLE, leftMargin=50, rightMargin=50,
                            topMargin=64, bottomMargin=62)

    def para(text, size=11, color=ink, align=0, face="Body", keep=False):
        paragraph = ParagraphStyle("Body", fontName=face, fontSize=size, textColor=color,
                                   leading=size * 1.6, alignment=align, wordWrap="CJK",
                                   spaceAfter=9, keepWithNext=keep)
        return Paragraph(text, paragraph)

    def margins(c, doc):
        c.saveState()
        c.setFont("Body", 10)
        c.setFillColor(accent)
        c.drawString(50, A4[1] - 41, f"实验记录  /  {label}")
        c.setStrokeColor(accent)
        c.line(50, A4[1] - 52, A4[0] - 50, A4[1] - 52)
        c.setFillColor(muted)
        c.drawString(50, 37, TITLE)
        c.drawRightString(A4[0] - 50, 37, f"第 {doc.page} 页")
        c.restoreState()

    class AcademicTable(LongTable):
        def draw(self):
            super().draw()
            # Each page fragment has its own height and repeated header.
            c = self.canv
            c.saveState()
            c.setStrokeColor(ink)
            c.setLineWidth(1)
            c.line(0, 0, self._width, 0)
            c.line(0, self._height, self._width, self._height)
            c.setLineWidth(0.5)
            y = self._height - self._rowHeights[0]
            c.line(0, y, self._width, y)
            c.restoreState()

    mean = sum(length * width for length, width in rows) / len(rows)
    story = [
        para(TITLE, 22, face=heading),
        para(f"共 {len(rows)} 件试片，平均面积为 {mean:.2f} mm<super>2</super>。", 13, accent),
        para("01  计算方法", 14, face=heading, keep=True),
        para("对第 i 件试片，将长度 L<sub>i</sub> 与宽度 W<sub>i</sub> 相乘，得到面积 "
             "S<sub>i</sub>。平均面积按各件试片的未舍入面积计算。面积保留两位小数。"),
        CondPageBreak(100),
        para("表 1  矩形试片尺寸与面积" if academic else "02  逐件测量结果",
             12 if academic else 14, align=1 if academic else 0, face=heading),
    ]
    # Keep the unit on the same baseline for table extraction when the font allows.
    unit = "mm²" if ord("²") in pdfmetrics.getFont(heading).face.charWidths else "mm<super>2</super>"
    heads = ["序号", "长度 (mm)", "宽度 (mm)", f"面积 ({unit})"]
    data = [[para(h, 10, HexColor("#FFFFFF") if screen else ink, 1, heading) for h in heads]]
    for i, (length, width) in enumerate(rows, 1):
        readings = [f"{length:f}", f"{width:f}"]
        if any(pdfmetrics.stringWidth(value, "Body", 10) > 105 for value in readings):
            raise ValueError(f"Measurement {i} exceeds the column width. Adapt the layout.")
        data.append([str(i), *readings, f"{length * width:.2f}"])
    table_class = AcademicTable if academic else LongTable
    table = table_class(data, colWidths=[60, 125, 125, 166], repeatRows=1)
    commands = [
        ("FONT", (0, 0), (-1, -1), "Body", 10, 14),
        ("TEXTCOLOR", (0, 1), (-1, -1), ink),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("RIGHTPADDING", (1, 1), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 5 if screen else 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5 if screen else 4),
        ("TOPPADDING", (0, 0), (-1, 0), 7 if screen else 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 7 if screen else 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    if screen:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), accent),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#FFFFFF"), HexColor("#F4F7FA")]),
            ("GRID", (0, 0), (-1, -1), 0.4, HexColor("#CBD5DF")),
        ])
    elif not academic:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#E2E2E2")),
            ("BACKGROUND", (-1, 1), (-1, -1), HexColor("#F2F2F2")),
            ("GRID", (0, 0), (-1, -1), 0.45, HexColor("#919191")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, HexColor("#696969")),
        ])
    table.setStyle(TableStyle(commands))
    doc.build(story + [table], onFirstPage=margins, onLaterPages=margins)
    return buffer.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--csv", type=Path, help="UTF-8 columns length_mm,width_mm")
    parser.add_argument("--style", choices=("screen", "print", "academic"), default="screen",
                        help="Table style (default: screen)")
    parser.add_argument("--bold-font", type=Path, help="Optional matching TrueType font for headings")
    args = parser.parse_args()
    try:
        result = report(args.font, args.csv, args.style, args.bold_font)
        with args.output.open("xb") as dest:
            dest.write(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
