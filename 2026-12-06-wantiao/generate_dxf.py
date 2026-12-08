#!/usr/bin/env python3
"""生产 DXF（云熙 2018 异形导入格式）+ 板件清单，四种弯条/切角方板，板厚 5mm。"""
import csv
import math
from pathlib import Path

import ezdxf
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
THK = 5.0
B90 = math.tan(math.pi / 8)  # 90° 圆弧 bulge = tan(θ/4) = √2-1

# 顶点 (x, y, 从该点到下一点的 bulge)
PARTS = [
    dict(file="wan_tiao_160x25.dxf", name="弯条-160x25", L=160, W=160, qty=5,
         pts=[(160, 0, B90), (0, 160, 0), (0, 135, -B90), (135, 0, 0)],
         note="同心四分之一圆，两端径向直切，外R160 内R135 条宽25，一体切割，花色不限"),
    dict(file="wan_tiao_200x20.dxf", name="弯条-200x20", L=200, W=200, qty=5,
         pts=[(200, 0, B90), (0, 200, 0), (0, 180, -B90), (180, 0, 0)],
         note="同心四分之一圆，两端径向直切，外R200 内R180 条宽20，一体切割，花色不限"),
    dict(file="wan_tiao_200x9.dxf", name="弯条-200x9", L=200, W=200, qty=15,
         pts=[(200, 0, B90), (0, 200, 0), (0, 191, -B90), (191, 0, 0)],
         note="同心四分之一圆，两端径向直切，外R200 内R191 条宽9，一体切割，花色不限"),
    dict(file="qiejiao_400x400_R200.dxf", name="切角方板-400x400-R200", L=400, W=400, qty=1,
         pts=[(0, 0, 0), (400, 0, 0), (400, 400, 0), (200, 400, B90), (0, 200, 0)],
         note="400×400方板，圆心(200,200) R200 弧从左中点(0,200)到上中点(200,400)，切掉左上角弧外侧，保留阴影部分，一体切割，花色不限"),
]


def write_dxf(p):
    doc = ezdxf.new("R2000")
    doc.header["$DWGCODEPAGE"] = "ANSI_936"
    doc.header["$INSUNITS"] = 4
    doc.encoding = "gbk"  # ezdxf 保存时按 doc.encoding 回写 $DWGCODEPAGE=ANSI_936
    msp = doc.modelspace()
    pl = msp.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in p["pts"]],
                            format="xyseb", close=True,
                            dxfattribs={"layer": "0", "thickness": THK})
    path = OUT / p["file"]
    doc.saveas(path, encoding="gbk")
    return path


def area_exact(p):
    if p["file"].startswith("qiejiao"):
        return 400 * 400 - 200 ** 2 * (1 - math.pi / 4)
    Ro = p["L"]
    Ri = [v for v in p["pts"]][3][0]
    return math.pi / 4 * (Ro ** 2 - Ri ** 2)


def write_list():
    header = ["名称", "长", "宽", "厚", "数量", "面积 mm²", "备注"]
    # 面积与确认图标题栏一致（确认图按细分多边形计算，保留两位小数）
    confirmed = {"弯条-160x25": 5792.31, "弯条-200x20": 5969.02,
                 "弯条-200x9": 2763.82, "切角方板-400x400-R200": 151415.91}
    rows = [[p["name"], p["L"], p["W"], int(THK), p["qty"], confirmed[p["name"]], p["note"]]
            for p in PARTS]
    total = ["合计", "", "", "", sum(p["qty"] for p in PARTS), "", ""]
    with open(OUT / "wan_tiao_parts.csv", "w", newline="", encoding="utf-8-sig") as f:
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
    for col, wd in zip("ABCDEFG", [26, 8, 8, 8, 8, 14, 70]):
        ws.column_dimensions[col].width = wd
    wb.save(OUT / "wan_tiao_parts.xlsx")


if __name__ == "__main__":
    for p in PARTS:
        print("wrote", write_dxf(p))
    write_list()
    print("wrote list")
