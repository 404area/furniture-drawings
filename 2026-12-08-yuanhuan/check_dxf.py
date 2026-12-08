#!/usr/bin/env python3
"""读回生产 DXF 自检（云熙 2018 异形导入格式）。"""
import csv
import math
from pathlib import Path

import ezdxf
from ezdxf.math import Vec2, bulge_center, bulge_radius
from openpyxl import load_workbook

D = Path(__file__).resolve().parent
EXPECT = {
    "yuanhuan_A_760x15.dxf": dict(size=760.0, radii=(380.0, 365.0)),
    "yuanhuan_B_690x15.dxf": dict(size=690.0, radii=(345.0, 330.0)),
}

allok = True
for fn, ex in EXPECT.items():
    size = ex["size"]
    doc = ezdxf.readfile(D / fn)
    msp = list(doc.modelspace())
    ok = []
    ok.append(("R2000 (AC1015)", doc.dxfversion == "AC1015", doc.dxfversion))
    cp = doc.header.get("$DWGCODEPAGE")
    ok.append(("codepage ANSI_936", cp == "ANSI_936", cp))
    ok.append(("INSUNITS 4 (mm)", doc.header.get("$INSUNITS") == 4, doc.header.get("$INSUNITS")))
    types = [e.dxftype() for e in msp]
    ok.append(("仅 2 个实体，均为 LWPOLYLINE", types == ["LWPOLYLINE", "LWPOLYLINE"], types))
    circles = []
    for i, e in enumerate(msp):
        pts = list(e.get_points("xyb"))
        good_closed = e.closed
        good_layer = e.dxf.layer == "0"
        th = e.dxf.get("thickness", 0)
        bulges = [p[2] for p in pts]
        good_b = len(pts) == 2 and all(abs(b - 1.0) < 1e-12 for b in bulges)
        p1, p2 = Vec2(pts[0][:2]), Vec2(pts[1][:2])
        c = bulge_center(p1, p2, pts[0][2])
        r = bulge_radius(p1, p2, pts[0][2])
        # 第二段也反算
        c2 = bulge_center(p2, p1, pts[1][2])
        r2 = bulge_radius(p2, p1, pts[1][2])
        same = (c - c2).magnitude < 1e-9 and abs(r - r2) < 1e-9
        circles.append((r, (c.x, c.y)))
        ok.append((f"实体{i + 1} 闭合/0层/thickness12", good_closed and good_layer and th == 12.0,
                   (good_closed, e.dxf.layer, th)))
        ok.append((f"实体{i + 1} 两顶点、两段 bulge=1", good_b, [(round(p[0], 4), round(p[1], 4), p[2]) for p in pts]))
        ok.append((f"实体{i + 1} bulge 反算 圆心/半径", same, (round(c.x, 6), round(c.y, 6), round(r, 6))))
    circles.sort(key=lambda t: -t[0])
    (ro, co), (ri, ci) = circles
    exp_ro, exp_ri = ex["radii"]
    center_ok = all(abs(v - size / 2) < 1e-6 for v in co + ci)
    ok.append(("外/内半径正确，圆心均为 (R外,R外)",
               abs(ro - exp_ro) < 1e-6 and abs(ri - exp_ri) < 1e-6 and center_ok,
               (round(ro, 6), round(ri, 6), co, ci)))
    minx, miny = co[0] - ro, co[1] - ro
    bw, bh = 2 * ro, 2 * ro
    ok.append((f"包围盒 {size:.0f}×{size:.0f}，起点 (0,0)",
               abs(minx) < 1e-6 and abs(miny) < 1e-6 and abs(bw - size) < 1e-6 and abs(bh - size) < 1e-6,
               (round(minx, 6), round(miny, 6), round(bw, 6), round(bh, 6))))
    area = math.pi * (ro ** 2 - ri ** 2)
    exp_area = math.pi * (exp_ro ** 2 - exp_ri ** 2)
    dev = abs(area - exp_area) / exp_area * 100
    ok.append(("环形面积（外圆−内圆）误差<0.5%", dev < 0.5, f"{area:.2f} vs {exp_area:.2f} 偏差 {dev:.6f}%"))
    res = all(o[1] for o in ok)
    allok &= res
    print(f"[{'PASS' if res else 'FAIL'}] {fn}")
    for n, good, v in ok:
        print(f"    {'ok ' if good else 'BAD'} {n}: {v}")

rows = list(csv.reader(open(D / "yuanhuan_parts.csv", encoding="utf-8-sig")))
qtys = [int(r[4]) for r in rows[1:] if r[0] != "合计"]
for r in rows:
    print("  csv:", r)
ws = load_workbook(D / "yuanhuan_parts.xlsx").active
xr = [[c.value for c in r] for r in ws.iter_rows()]
for r in xr:
    print("  xlsx:", r)
def norm(v):
    if v in (None, ""):
        return ""
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v)
list_ok = qtys == [1, 1] and sum(qtys) == 2 and [[norm(v) for v in r] for r in xr] == [[norm(v) for v in r] for r in rows]
for r in rows[1:3]:
    list_ok &= float(r[5]) in (35107.3, 31808.6)
print("清单数量:", qtys, "合计", sum(qtys), "csv/xlsx 一致" if list_ok else "清单不一致",
      "PASS" if list_ok else "FAIL")
print("ALL", "PASS" if allok and list_ok else "FAIL")
