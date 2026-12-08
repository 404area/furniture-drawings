#!/usr/bin/env python3
"""读回生产 DXF 自检。"""
import csv, math
from pathlib import Path
import ezdxf
from ezdxf.path import make_path
from shapely.geometry import Polygon, Point

D = Path(__file__).resolve().parent
EXPECT = {
    "wan_tiao_160x25.dxf": dict(bbox=(160, 160), area=5792.31, qty=5),
    "wan_tiao_200x20.dxf": dict(bbox=(200, 200), area=5969.02, qty=5),
    "wan_tiao_200x9.dxf": dict(bbox=(200, 200), area=2763.82, qty=15),
    "qiejiao_400x400_R200.dxf": dict(bbox=(400, 400), area=151415.91, qty=1),
}
allok = True
for fn, ex in EXPECT.items():
    raw = (D / fn).read_bytes()
    doc = ezdxf.readfile(D / fn)
    msp = list(doc.modelspace())
    ok = []
    ok.append(("R2000", doc.dxfversion == "AC1015", doc.dxfversion))
    cp = doc.header.get("$DWGCODEPAGE")
    ok.append(("codepage ANSI_936", cp == "ANSI_936", cp))
    ok.append(("INSUNITS 4", doc.header.get("$INSUNITS") == 4, doc.header.get("$INSUNITS")))
    ok.append(("仅1个实体", len(msp) == 1, [e.dxftype() for e in msp]))
    e = msp[0]
    ok.append(("LWPOLYLINE", e.dxftype() == "LWPOLYLINE", e.dxftype()))
    ok.append(("0层", e.dxf.layer == "0", e.dxf.layer))
    ok.append(("thickness 5", e.dxf.get("thickness", 0) == 5.0, e.dxf.get("thickness", None)))
    ok.append(("闭合", e.closed, e.closed))
    pts = list(e.get_points("xyb"))
    nb = sum(1 for p in pts if abs(p[2]) > 1e-12)
    ok.append(("含bulge圆弧", nb >= 1, [(round(p[0],3), round(p[1],3), round(p[2],6)) for p in pts]))
    # 展平为多边形（真圆弧细分，误差 1e-4）
    poly = Polygon([(v.x, v.y) for v in make_path(e).flattening(0.0001)])
    minx, miny, maxx, maxy = poly.bounds
    bw, bh = maxx - minx, maxy - miny
    ok.append(("包围盒", abs(minx) < 1e-6 and abs(miny) < 1e-6 and abs(bw - ex["bbox"][0]) < 0.01 and abs(bh - ex["bbox"][1]) < 0.01,
               (round(minx,4), round(miny,4), round(maxx,4), round(maxy,4))))
    dev = abs(poly.area - ex["area"]) / ex["area"] * 100
    ok.append(("面积", poly.interiors.__len__() == 0 and dev < 0.5, f"{poly.area:.2f} vs {ex['area']} 偏差 {dev:.5f}%"))
    if fn.startswith("qiejiao"):
        ok.append(("(0,400)已切掉", not poly.covers(Point(20, 380)), ""))
        ok.append(("中心保留", poly.covers(Point(200, 200)), ""))
        # bulge 对应圆心检验：bulge 段 (200,400)->(0,200)
        b = [p[2] for p in pts if abs(p[2]) > 1e-12][0]
        ok.append(("bulge=√2-1(90°)", abs(abs(b) - (math.sqrt(2)-1)) < 1e-9, b))
    res = all(o[1] for o in ok)
    allok &= res
    print(f"[{'PASS' if res else 'FAIL'}] {fn}")
    for n, good, v in ok:
        print(f"    {'ok ' if good else 'BAD'} {n}: {v}")

rows = list(csv.reader(open(D / "wan_tiao_parts.csv", encoding="utf-8-sig")))
qtys = [int(r[4]) for r in rows[1:] if r[0] != "合计"]
print("清单数量:", qtys, "合计", sum(qtys), "PASS" if qtys == [5,5,15,1] and sum(qtys) == 26 else "FAIL")
from openpyxl import load_workbook
ws = load_workbook(D / "wan_tiao_parts.xlsx").active
xr = [[c.value for c in r] for r in ws.iter_rows()]
for r in xr: print("  xlsx:", r)
print("ALL", "PASS" if allok and sum(qtys) == 26 else "FAIL")
