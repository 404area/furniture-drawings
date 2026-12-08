#!/usr/bin/env python3
"""生产 DXF（云熙 2018 异形导入格式）+ 板件清单：圆环 A Ø760×15、圆环 B Ø690×15，板厚 12mm。

每个圆 = 一条闭合 LWPOLYLINE，两个顶点（左、右），两段半圆 bulge=1。
圆心在 (R外, R外)，包围盒从 (0,0) 开始。
"""
import csv
import math
from pathlib import Path

import ezdxf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

OUT = Path(__file__).resolve().parent
THK = 12.0

RINGS = [
    dict(file="yuanhuan_A_760x15.dxf", name="圆环-Ø760×15", ro=380.0, ri=365.0, qty=1),
    dict(file="yuanhuan_B_690x15.dxf", name="圆环-Ø690×15", ro=345.0, ri=330.0, qty=1),
]


def circle_polyline(msp, cx, cy, r):
    # 左点 -> 右点（下半圆）bulge=1；右点 -> 左点（上半圆）bulge=1，逆时针闭合
    pts = [(cx - r, cy, 0, 0, 1.0), (cx + r, cy, 0, 0, 1.0)]
    return msp.add_lwpolyline(pts, format="xyseb", close=True,
                              dxfattribs={"layer": "0", "thickness": THK})


def write_dxf(p):
    doc = ezdxf.new("R2000")
    doc.header["$DWGCODEPAGE"] = "ANSI_936"
    doc.header["$INSUNITS"] = 4
    doc.encoding = "gbk"  # 保存时按 doc.encoding 回写 $DWGCODEPAGE=ANSI_936
    msp = doc.modelspace()
    c = p["ro"]
    circle_polyline(msp, c, c, p["ro"])  # 外轮廓
    circle_polyline(msp, c, c, p["ri"])  # 内孔
    path = OUT / p["file"]
    doc.saveas(path, encoding="gbk")
    return path


def write_list():
    header = ["名称", "长", "宽", "厚", "数量", "面积 mm²", "备注"]
    rows = []
    for p in RINGS:
        area = round(math.pi * (p["ro"] ** 2 - p["ri"] ** 2), 1)
        d = int(2 * p["ro"])
        rows.append([p["name"], d, d, int(THK), p["qty"], area,
                     f"外径Ø{d}（R{int(p['ro'])}）/ 内径Ø{int(2 * p['ri'])}（R{int(p['ri'])}）/ 环宽{int(p['ro'] - p['ri'])}；"
                     "整环一体切割，中间圆板不要，花色不限"])
    total = ["合计", "", "", "", sum(p["qty"] for p in RINGS), "", ""]
    with open(OUT / "yuanhuan_parts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows + [total])
    wb = Workbook()
    ws = wb.active
    ws.title = "板件清单"
    ws.append(header)
    for r in rows + [total]:
        ws.append(r)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center")
    for col, wd in zip("ABCDEFG", [20, 8, 8, 8, 8, 14, 70]):
        ws.column_dimensions[col].width = wd
    wb.save(OUT / "yuanhuan_parts.xlsx")


if __name__ == "__main__":
    for p in RINGS:
        print("wrote", write_dxf(p))
    write_list()
    print("wrote list")
