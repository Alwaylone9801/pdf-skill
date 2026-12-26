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
        return [(Decimal(3250 + i * 7 % 29) / 100, Decimal(1510 + i * 3 % 17) / 100)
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
            rows.append((length, width))
    if not rows:
        raise ValueError("The CSV contains no measurements")
    return rows


def report(font, source):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

    INK, TEAL, MUTED = map(HexColor, ("#163049", "#006C69", "#476279"))
    rows = measurements(source)
    label = "示例数据" if source is None else "测量数据"
    pdfmetrics.registerFont(TTFont("Body", str(font)))
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title=TITLE, leftMargin=50, rightMargin=50,
                            topMargin=64, bottomMargin=62)

    def para(text, size=11, color=INK, align=0):
        style = ParagraphStyle("Body", fontName="Body", fontSize=size, textColor=color,
                               leading=size * 1.6, alignment=align, wordWrap="CJK",
                               spaceAfter=9)
        return Paragraph(text, style)

    def margins(c, doc):
        c.saveState()
        c.setFont("Body", 10)
        c.setFillColor(TEAL)
        c.drawString(50, A4[1] - 41, f"实验记录  /  {label}")
        c.setStrokeColor(TEAL)
        c.line(50, A4[1] - 52, A4[0] - 50, A4[1] - 52)
        c.setFillColor(MUTED)
        c.drawString(50, 37, TITLE)
        c.drawRightString(A4[0] - 50, 37, f"第 {doc.page} 页")
        c.restoreState()

    mean = sum(length * width for length, width in rows) / len(rows)
    story = [
        para(TITLE, 22),
        para(f"共 {len(rows)} 件试片，平均面积为 {mean:.2f} mm<super>2</super>。", 13, TEAL),
        para("01  计算方法", 14),
        para("对第 i 件试片，将长度 L<sub>i</sub> 与宽度 W<sub>i</sub> 相乘，得到面积 "
             "S<sub>i</sub>。平均面积按各件试片的未舍入面积计算。表中数值保留两位小数。"),
        para("02  逐件测量结果", 14),
    ]
    heads = ["序号", "长度 (mm)", "宽度 (mm)", "面积 (mm<super>2</super>)"]
    data = [[para(h, 10, HexColor("#FFFFFF"), 2) for h in heads]]
    for i, (length, width) in enumerate(rows, 1):
        data.append([str(i), f"{length:.2f}", f"{width:.2f}", f"{length * width:.2f}"])
    table = LongTable(data, colWidths=[60, 125, 125, 166], repeatRows=1)
    table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Body", 10, 14),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#EDF5F6"), HexColor("#FFFFFF")]),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    doc.build(story + [table], onFirstPage=margins, onLaterPages=margins)
    return buffer.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--csv", type=Path, help="UTF-8 columns length_mm,width_mm")
    args = parser.parse_args()
    try:
        result = report(args.font, args.csv)
        with args.output.open("xb") as dest:
            dest.write(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
