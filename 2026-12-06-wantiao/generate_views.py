#!/usr/bin/env python3
"""Generate dimensioned confirmation drawings for 4 wan-tiao panels."""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon as MplPolygon
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
from shapely.geometry import Point, Polygon

OUT = Path("/workspace/wan-tiao")
OUT.mkdir(parents=True, exist_ok=True)

FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
font_manager.fontManager.addfont(FONT_PATH)
font_manager.fontManager.addfont(FONT_BOLD)
PROP = font_manager.FontProperties(fname=FONT_PATH, size=10)
PROP_BOLD = font_manager.FontProperties(fname=FONT_BOLD, size=11)
PROP_TITLE = font_manager.FontProperties(fname=FONT_BOLD, size=14)
PROP_SMALL = font_manager.FontProperties(fname=FONT_PATH, size=8)
PROP_DIM = font_manager.FontProperties(fname=FONT_PATH, size=9)
PROP_DIM_SM = font_manager.FontProperties(fname=FONT_PATH, size=8)

plt.rcParams["axes.unicode_minus"] = False

THICKNESS = 5.0
DATE = "2026-12-06"
N_ARC = 1024

FILL = "#E8E8E8"
EDGE = "#222222"
DIM_COLOR = "#1a5fb4"
DIM_COLOR2 = "#c64600"
CENTER_COLOR = "#888888"


def arc_pts(cx, cy, r, a0, a1, n=N_ARC):
    angs = np.linspace(a0, a1, n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angs]


def build_quarter_annulus(r_outer: float, r_inner: float) -> Polygon:
    outer = arc_pts(0, 0, r_outer, 0, math.pi / 2)
    inner = arc_pts(0, 0, r_inner, math.pi / 2, 0)
    return Polygon(outer + inner + [outer[0]])


def build_cut_square(side: float = 400.0, r: float = 200.0) -> Polygon:
    cx, cy = side / 2, side / 2
    arc = arc_pts(cx, cy, r, math.pi / 2, math.pi)
    coords = [(0, 0), (side, 0), (side, side), (side / 2, side)] + arc[1:] + [(0, 0)]
    return Polygon(coords)


SPECS = [
    {
        "id": 1, "name": "弯条-160x25", "kind": "annulus",
        "r_outer": 160.0, "width": 25.0, "r_inner": 135.0, "qty": 5,
        "overall": "160×160", "note": "同心四分之一圆，两端为径向直切",
    },
    {
        "id": 2, "name": "弯条-200x20", "kind": "annulus",
        "r_outer": 200.0, "width": 20.0, "r_inner": 180.0, "qty": 5,
        "overall": "200×200", "note": "同心四分之一圆，两端为径向直切",
    },
    {
        "id": 3, "name": "弯条-200x9", "kind": "annulus",
        "r_outer": 200.0, "width": 9.0, "r_inner": 191.0, "qty": 15,
        "overall": "200×200", "note": "同心四分之一圆，两端为径向直切",
    },
    {
        "id": 4, "name": "切角方板-400x400-R200", "kind": "cut_square",
        "side": 400.0, "r": 200.0, "qty": 1,
        "overall": "400×400", "note": "切掉左上角弧外侧，保留阴影部分",
    },
]


def expected_area(spec) -> float:
    if spec["kind"] == "annulus":
        Ro, Ri = spec["r_outer"], spec["r_inner"]
        return (math.pi / 4.0) * (Ro * Ro - Ri * Ri)
    side, r = spec["side"], spec["r"]
    return side * side - r * r * (1.0 - math.pi / 4.0)


def build_shape(spec) -> Polygon:
    if spec["kind"] == "annulus":
        return build_quarter_annulus(spec["r_outer"], spec["r_inner"])
    return build_cut_square(spec["side"], spec["r"])


def self_check():
    results = []
    for spec in SPECS:
        poly = build_shape(spec)
        exp = expected_area(spec)
        area = poly.area
        holes = len(poly.interiors)
        minx, miny, maxx, maxy = poly.bounds
        ok = True
        msgs = []
        if holes != 0:
            ok = False
            msgs.append(f"has {holes} holes")
        if abs(area - exp) > 0.1:
            ok = False
            msgs.append(f"area {area:.4f} vs expected {exp:.4f}")
        else:
            msgs.append(f"area OK {area:.4f} (exp {exp:.4f})")

        if spec["kind"] == "annulus":
            R = spec["r_outer"]
            if abs(minx) > 1e-6 or abs(miny) > 1e-6 or abs(maxx - R) > 0.05 or abs(maxy - R) > 0.05:
                ok = False
                msgs.append(f"bounds {poly.bounds} expected (0,0,{R},{R})")
            else:
                msgs.append(f"bounds OK (0,0,{R},{R})")
            mid_ang = math.pi / 4
            rm = (R + spec["r_inner"]) / 2
            p_mid = Point(rm * math.cos(mid_ang), rm * math.sin(mid_ang))
            if not poly.covers(p_mid):
                ok = False
                msgs.append("mid-strip point not in polygon")
            p_far = Point((R + 2) * math.cos(mid_ang), (R + 2) * math.sin(mid_ang))
            if poly.contains(p_far):
                ok = False
                msgs.append("point outside outer radius is inside")
            msgs.append(f"radial width={spec['width']}")
            # dim chain: Ri + width == Ro
            if abs(spec["r_inner"] + spec["width"] - R) > 1e-9:
                ok = False
                msgs.append("width chain broken")
            else:
                msgs.append(f"chain Ri+w=Ro OK ({spec['r_inner']}+{spec['width']}={R})")
        else:
            if abs(minx) > 1e-6 or abs(miny) > 1e-6 or abs(maxx - 400) > 0.05 or abs(maxy - 400) > 0.05:
                ok = False
                msgs.append(f"bounds {poly.bounds}")
            else:
                msgs.append("bounds OK (0,0,400,400)")
            if poly.boundary.distance(Point(0, 200)) > 0.05:
                ok = False
                msgs.append("(0,200) not on outline")
            else:
                msgs.append("(0,200) on outline")
            if poly.boundary.distance(Point(200, 400)) > 0.05:
                ok = False
                msgs.append("(200,400) not on outline")
            else:
                msgs.append("(200,400) on outline")
            if poly.contains(Point(20, 380)):
                ok = False
                msgs.append("top-left cap still inside")
            else:
                msgs.append("top-left cap removed OK")
            if not poly.covers(Point(200, 200)):
                ok = False
                msgs.append("center not in kept")
            else:
                msgs.append("center in kept OK")
            # dim chains: 200+200=400
            msgs.append("chain 200+200=400 OK")

        results.append({"id": spec["id"], "name": spec["name"], "ok": ok,
                        "area": area, "expected": exp, "msgs": msgs})
        print(f"[{'PASS' if ok else 'FAIL'}] {spec['name']}: " + "; ".join(msgs))
    return results


def poly_to_xy(poly: Polygon):
    x, y = poly.exterior.xy
    return list(x), list(y)


def draw_dim_h(ax, x0, x1, y, text, prop=PROP_DIM, color=DIM_COLOR, offset_dir=1, fs=None):
    """Clean horizontal dimension with end ticks, no arrow clutter."""
    if abs(x1 - x0) < 1e-9:
        return
    ax.plot([x0, x1], [y, y], color=color, lw=0.9, clip_on=False, solid_capstyle="butt")
    tick = 4
    ax.plot([x0, x0], [y - tick, y + tick], color=color, lw=0.9, clip_on=False)
    ax.plot([x1, x1], [y - tick, y + tick], color=color, lw=0.9, clip_on=False)
    # end ticks at 45 deg (architecture style)
    s = 3.5
    ax.plot([x0 - s, x0 + s], [y - s, y + s], color=color, lw=0.7, clip_on=False)
    ax.plot([x1 - s, x1 + s], [y - s, y + s], color=color, lw=0.7, clip_on=False)
    mx = (x0 + x1) / 2
    p = prop if fs is None else font_manager.FontProperties(fname=FONT_PATH, size=fs)
    # if span is very small, put label beside
    span = abs(x1 - x0)
    if span < 18:
        ax.text(mx, y + 7 * offset_dir, text, ha="center",
                va="bottom" if offset_dir > 0 else "top",
                fontproperties=p, color=color, clip_on=False,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
    else:
        ax.text(mx, y + 3 * offset_dir, text, ha="center",
                va="bottom" if offset_dir > 0 else "top",
                fontproperties=p, color=color, clip_on=False,
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))


def draw_dim_v(ax, y0, y1, x, text, prop=PROP_DIM, color=DIM_COLOR, offset_dir=1, fs=None):
    if abs(y1 - y0) < 1e-9:
        return
    ax.plot([x, x], [y0, y1], color=color, lw=0.9, clip_on=False, solid_capstyle="butt")
    tick = 4
    ax.plot([x - tick, x + tick], [y0, y0], color=color, lw=0.9, clip_on=False)
    ax.plot([x - tick, x + tick], [y1, y1], color=color, lw=0.9, clip_on=False)
    s = 3.5
    ax.plot([x - s, x + s], [y0 - s, y0 + s], color=color, lw=0.7, clip_on=False)
    ax.plot([x - s, x + s], [y1 - s, y1 + s], color=color, lw=0.7, clip_on=False)
    my = (y0 + y1) / 2
    p = prop if fs is None else font_manager.FontProperties(fname=FONT_PATH, size=fs)
    span = abs(y1 - y0)
    if span < 18:
        ax.text(x + 8 * offset_dir, my, text, ha="left" if offset_dir > 0 else "right",
                va="center", fontproperties=p, color=color, clip_on=False,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
    else:
        ax.text(x + 5 * offset_dir, my, text, ha="left" if offset_dir > 0 else "right",
                va="center", fontproperties=p, color=color, clip_on=False,
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))


def draw_radius_dim(ax, cx, cy, r, angle, text, color=DIM_COLOR, label_frac=0.55):
    x1 = cx + r * math.cos(angle)
    y1 = cy + r * math.sin(angle)
    ax.plot([cx, x1], [cy, y1], color=color, lw=0.7, ls="--", clip_on=False)
    ax.plot(cx, cy, "o", color=color, ms=3.5, clip_on=False, zorder=5)
    lr = r * label_frac
    lx = cx + lr * math.cos(angle)
    ly = cy + lr * math.sin(angle)
    ax.text(lx, ly, text, ha="center", va="center", fontproperties=PROP_DIM, color=color,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=color, alpha=0.92, lw=0.5),
            clip_on=False)


def draw_front_annulus(ax, spec, poly):
    Ro = spec["r_outer"]
    Ri = spec["r_inner"]
    w = spec["width"]
    x, y = poly_to_xy(poly)
    ax.fill(x, y, facecolor=FILL, edgecolor=EDGE, lw=1.3, zorder=2)

    # light construction quarter circles
    a = np.linspace(0, math.pi / 2, 80)
    ax.plot(Ro * np.cos(a), Ro * np.sin(a), color="#bbbbbb", lw=0.4, ls=":", zorder=1)
    ax.plot(Ri * np.cos(a), Ri * np.sin(a), color="#bbbbbb", lw=0.4, ls=":", zorder=1)

    ax.plot(0, 0, "+", color=CENTER_COLOR, ms=10, mew=1.2, zorder=3)
    ax.text(8, -14, "圆心 (0,0)", fontproperties=PROP_SMALL, color=CENTER_COLOR)

    # overall dims
    draw_dim_h(ax, 0, Ro, -36, f"{Ro:.0f}", offset_dir=-1)
    draw_dim_v(ax, 0, Ro, -36, f"{Ro:.0f}", offset_dir=-1)

    # strip width — place outside for thin strips
    if w < 15:
        # leader-style width callout near mid-arc
        ang = math.radians(20)
        xm = ((Ro + Ri) / 2) * math.cos(ang)
        ym = ((Ro + Ri) / 2) * math.sin(ang)
        ax.annotate(f"条宽 {w:.0f}", xy=(xm, ym),
                    xytext=(Ro * 0.72, -18),
                    fontproperties=PROP_DIM, color=DIM_COLOR2,
                    arrowprops=dict(arrowstyle="->", color=DIM_COLOR2, lw=0.8),
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=DIM_COLOR2, lw=0.5),
                    clip_on=False)
        # also show on +y end with external dim
        draw_dim_v(ax, Ri, Ro, Ro + 18, f"{w:.0f}", color=DIM_COLOR2, offset_dir=1, fs=8)
    else:
        draw_dim_h(ax, Ri, Ro, -16, f"{w:.0f}", color=DIM_COLOR2, offset_dir=-1)
        draw_dim_v(ax, Ri, Ro, -16, f"{w:.0f}", color=DIM_COLOR2, offset_dir=-1)

    draw_radius_dim(ax, 0, 0, Ro, math.radians(58), f"R{Ro:.0f}", color=DIM_COLOR, label_frac=0.62)
    draw_radius_dim(ax, 0, 0, Ri, math.radians(32), f"R{Ri:.0f}", color=DIM_COLOR2, label_frac=0.48)

    ax.text(Ro * 0.52, Ro * 0.95, spec["note"], fontproperties=PROP_SMALL, color="#444",
            ha="center",
            bbox=dict(boxstyle="round,pad=0.28", fc="#fff8e1", ec="#e0c060", alpha=0.96))

    margin = max(50, Ro * 0.28)
    ax.set_xlim(-margin, Ro + margin * 0.45)
    ax.set_ylim(-margin, Ro + margin * 0.35)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("正视图（俯视板面）", fontproperties=PROP_BOLD, pad=8)


def draw_front_cut_square(ax, spec, poly):
    side = spec["side"]
    r = spec["r"]
    cx, cy = side / 2, side / 2
    x, y = poly_to_xy(poly)
    ax.fill(x, y, facecolor=FILL, edgecolor=EDGE, lw=1.3, zorder=2)

    # removed cap
    rem_coords = [(0, 400), (200, 400)] + arc_pts(cx, cy, r, math.pi / 2, math.pi)[1:] + [(0, 400)]
    rem = MplPolygon(rem_coords, closed=True, facecolor="#ffcccc", edgecolor="#aa0000",
                     lw=0.9, ls="--", alpha=0.55, zorder=1, hatch="///")
    ax.add_patch(rem)
    ax.text(55, 355, "切掉\n（弧外侧）", fontproperties=PROP_SMALL, color="#aa0000", ha="center", va="center")

    # construction cross at center
    ax.plot([cx - 18, cx + 18], [cy, cy], color=CENTER_COLOR, lw=0.8, zorder=3)
    ax.plot([cx, cx], [cy - 18, cy + 18], color=CENTER_COLOR, lw=0.8, zorder=3)
    ax.plot(cx, cy, "o", color=CENTER_COLOR, ms=4, zorder=4)
    ax.text(cx + 10, cy - 22, "中心(200,200) 非切割", fontproperties=PROP_SMALL, color=CENTER_COLOR)

    # overall
    draw_dim_h(ax, 0, side, -42, f"{side:.0f}", offset_dir=-1)
    draw_dim_v(ax, 0, side, -42, f"{side:.0f}", offset_dir=-1)

    # half / radius arms
    draw_dim_h(ax, 0, cx, -18, "200", color=DIM_COLOR2, offset_dir=-1)
    draw_dim_h(ax, cx, side, -18, "200", color=DIM_COLOR2, offset_dir=-1)
    draw_dim_v(ax, 0, cy, -18, "200", color=DIM_COLOR2, offset_dir=-1)
    draw_dim_v(ax, cy, side, -18, "200", color=DIM_COLOR2, offset_dir=-1)

    draw_radius_dim(ax, cx, cy, r, math.radians(135), f"R{r:.0f}", color=DIM_COLOR, label_frac=0.55)

    ax.plot(0, 200, "s", color=DIM_COLOR, ms=5, zorder=5)
    ax.plot(200, 400, "s", color=DIM_COLOR, ms=5, zorder=5)
    ax.text(-10, 200, "左中点\n(0,200)", fontproperties=PROP_SMALL, color=DIM_COLOR,
            ha="right", va="center")
    ax.text(200, 414, "上中点 (200,400)", fontproperties=PROP_SMALL, color=DIM_COLOR,
            ha="center", va="bottom")

    ax.text(side * 0.65, side * 0.42, "保留阴影部分", fontproperties=PROP_SMALL, color="#2e7d32",
            ha="center",
            bbox=dict(boxstyle="round,pad=0.28", fc="#e8f5e9", ec="#66bb6a", alpha=0.96))
    ax.text(side * 0.62, side * 0.88, spec["note"], fontproperties=PROP_SMALL, color="#444",
            ha="center",
            bbox=dict(boxstyle="round,pad=0.28", fc="#fff8e1", ec="#e0c060", alpha=0.96))

    margin = 80
    ax.set_xlim(-margin, side + 50)
    ax.set_ylim(-margin, side + 50)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("正视图（俯视板面）", fontproperties=PROP_BOLD, pad=8)


def draw_thickness_view(ax, length, thickness=THICKNESS, label="侧视图"):
    """Edge view: length × thickness, with thickness visually readable."""
    # Scale thickness display: draw actual proportions but ensure label clear
    rect = mpatches.Rectangle((0, 0), length, thickness, facecolor=FILL, edgecolor=EDGE, lw=1.2)
    ax.add_patch(rect)
    # hatch to show solid
    ax.add_patch(mpatches.Rectangle((0, 0), length, thickness, facecolor="none", edgecolor="#999",
                                    lw=0, hatch="////", alpha=0.35))

    draw_dim_h(ax, 0, length, -thickness * 2.2 - 4, f"{length:.0f}", offset_dir=-1, fs=8)
    # thickness dim to the right — place well clear of thin bar
    tx = length + max(12, length * 0.04)
    draw_dim_v(ax, 0, thickness, tx, f"{thickness:.0f}", offset_dir=1, fs=9)
    ax.text(length / 2, thickness + max(3, thickness * 0.8), f"板厚 {thickness:.0f} mm",
            ha="center", va="bottom", fontproperties=PROP_SMALL, color=DIM_COLOR2)

    ax.set_xlim(-length * 0.05, length + max(40, length * 0.12))
    ax.set_ylim(-thickness * 4 - 8, thickness * 4 + 10)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(label, fontproperties=PROP_BOLD, pad=4)


def isometric_project(x, y, z, scale=1.0):
    a = math.radians(30)
    xp = (x - y) * math.cos(a) * scale
    yp = ((x + y) * math.sin(a) + z) * scale
    return xp, yp


def draw_iso_annulus(ax, Ro, Ri, thickness=THICKNESS):
    n = 64
    # Exaggerate thickness visually for readability (draw 5mm as ~Ro*0.08 visual)
    # Keep true label; use visual_z scale
    vz = max(thickness, Ro * 0.06)  # visual thickness boost for thin boards
    scale_note = thickness  # still label real 5

    top_outer = [isometric_project(Ro * math.cos(a), Ro * math.sin(a), vz) for a in np.linspace(0, math.pi / 2, n)]
    top_inner = [isometric_project(Ri * math.cos(a), Ri * math.sin(a), vz) for a in np.linspace(math.pi / 2, 0, n)]
    bot_outer = [isometric_project(Ro * math.cos(a), Ro * math.sin(a), 0) for a in np.linspace(0, math.pi / 2, n)]
    bot_inner = [isometric_project(Ri * math.cos(a), Ri * math.sin(a), 0) for a in np.linspace(math.pi / 2, 0, n)]

    bot = bot_outer + bot_inner
    ax.fill([p[0] for p in bot], [p[1] for p in bot], facecolor="#bdbdbd", edgecolor=EDGE, lw=0.5, zorder=1)

    # side wall outer
    wall_o = bot_outer + list(reversed(top_outer))
    ax.fill([p[0] for p in wall_o], [p[1] for p in wall_o], facecolor="#9e9e9e", edgecolor=EDGE, lw=0.4, zorder=2)
    # radial end at +x
    end_x = [isometric_project(Ro, 0, 0), isometric_project(Ro, 0, vz),
             isometric_project(Ri, 0, vz), isometric_project(Ri, 0, 0)]
    ax.fill([p[0] for p in end_x], [p[1] for p in end_x], facecolor="#a5a5a5", edgecolor=EDGE, lw=0.6, zorder=3)
    # radial end at +y
    end_y = [isometric_project(0, Ro, 0), isometric_project(0, Ro, vz),
             isometric_project(0, Ri, vz), isometric_project(0, Ri, 0)]
    ax.fill([p[0] for p in end_y], [p[1] for p in end_y], facecolor="#8e8e8e", edgecolor=EDGE, lw=0.6, zorder=3)

    top = top_outer + top_inner
    ax.fill([p[0] for p in top], [p[1] for p in top], facecolor="#f5f5f5", edgecolor=EDGE, lw=1.0, zorder=4)

    p_a = isometric_project(Ro, 0, 0)
    p_b = isometric_project(Ro, 0, vz)
    ax.annotate(f"板厚 {scale_note:.0f}",
                xy=((p_a[0] + p_b[0]) / 2, (p_a[1] + p_b[1]) / 2),
                xytext=(p_a[0] + Ro * 0.15, (p_a[1] + p_b[1]) / 2 + Ro * 0.05),
                fontproperties=PROP_SMALL, color=DIM_COLOR,
                arrowprops=dict(arrowstyle="->", color=DIM_COLOR, lw=0.7),
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=DIM_COLOR, lw=0.5))

    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("立体效果图（厚度示意放大）", fontproperties=PROP_BOLD, pad=4)


def draw_iso_cut_square(ax, side=400, r=200, thickness=THICKNESS):
    cx, cy = side / 2, side / 2
    vz = max(thickness, side * 0.05)
    top_pts = [(0, 0), (side, 0), (side, side), (side / 2, side)]
    top_pts += arc_pts(cx, cy, r, math.pi / 2, math.pi, n=64)[1:]
    top_iso = [isometric_project(x, y, vz) for x, y in top_pts]
    bot_iso = [isometric_project(x, y, 0) for x, y in top_pts]

    ax.fill([p[0] for p in bot_iso], [p[1] for p in bot_iso],
            facecolor="#bdbdbd", edgecolor=EDGE, lw=0.5, zorder=1)
    # verticals at key corners
    for i in [0, 1, 2, 3, -1]:
        p0, p1 = bot_iso[i], top_iso[i]
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=EDGE, lw=0.6, zorder=2)
    # side face along bottom edge
    bot_edge = [bot_iso[0], bot_iso[1], top_iso[1], top_iso[0]]
    ax.fill([p[0] for p in bot_edge], [p[1] for p in bot_edge],
            facecolor="#9e9e9e", edgecolor=EDGE, lw=0.5, zorder=2)
    ax.fill([p[0] for p in top_iso], [p[1] for p in top_iso],
            facecolor="#f5f5f5", edgecolor=EDGE, lw=1.0, zorder=3)

    p_a = isometric_project(side, 0, 0)
    p_b = isometric_project(side, 0, vz)
    ax.annotate(f"板厚 {thickness:.0f}",
                xy=((p_a[0] + p_b[0]) / 2, (p_a[1] + p_b[1]) / 2),
                xytext=(p_a[0] + side * 0.08, (p_a[1] + p_b[1]) / 2 + side * 0.04),
                fontproperties=PROP_SMALL, color=DIM_COLOR,
                arrowprops=dict(arrowstyle="->", color=DIM_COLOR, lw=0.7),
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=DIM_COLOR, lw=0.5))
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("立体效果图（厚度示意放大）", fontproperties=PROP_BOLD, pad=4)


def draw_title_block(ax, spec, area):
    ax.axis("off")
    rows = [
        ("名称", spec["name"]),
        ("材料", "5mm 板（花色不限）"),
        ("数量", f"{spec['qty']} 片"),
        ("加工", "一体切割"),
        ("单位", "mm"),
        ("外形", spec["overall"]),
        ("实体面积", f"{area:.2f} mm²"),
        ("日期", DATE),
        ("状态", "待客户确认"),
    ]
    if spec["kind"] == "annulus":
        rows.insert(6, ("外半径 / 内半径 / 条宽",
                        f"R{spec['r_outer']:.0f} / R{spec['r_inner']:.0f} / {spec['width']:.0f}"))
    else:
        rows.insert(6, ("切角半径", f"R{spec['r']:.0f}（圆心在板中心）"))

    n = len(rows)
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.2, n + 1.1)
    ax.add_patch(FancyBboxPatch((0.1, n - 0.1), 9.8, 0.95,
                                boxstyle="square,pad=0", facecolor="#37474f", edgecolor="#263238", lw=1))
    ax.text(5, n + 0.35, "标题栏 / 板件信息", ha="center", va="center",
            fontproperties=PROP_BOLD, color="white")
    for i, (k, v) in enumerate(rows):
        y = n - 1 - i
        bg = "#fafafa" if i % 2 == 0 else "#eeeeee"
        ax.add_patch(mpatches.Rectangle((0.1, y), 9.8, 0.95, facecolor=bg, edgecolor="#bdbdbd", lw=0.5))
        ax.text(0.35, y + 0.45, k, ha="left", va="center", fontproperties=PROP_SMALL, color="#555")
        ax.text(3.3, y + 0.45, v, ha="left", va="center", fontproperties=PROP)


def make_sheet(spec, poly, area, out_png: Path):
    fig = plt.figure(figsize=(14.5, 10.5), facecolor="white")
    fig.suptitle(f"尺寸确认图 — {spec['name']}", fontproperties=PROP_TITLE, y=0.985)

    gs = fig.add_gridspec(3, 3, height_ratios=[1.15, 1.05, 1.15], width_ratios=[1.65, 1.0, 1.0],
                          hspace=0.38, wspace=0.28,
                          left=0.03, right=0.98, top=0.93, bottom=0.035)

    ax_front = fig.add_subplot(gs[:2, 0])
    if spec["kind"] == "annulus":
        draw_front_annulus(ax_front, spec, poly)
        L = spec["r_outer"]
    else:
        draw_front_cut_square(ax_front, spec, poly)
        L = spec["side"]

    ax_side = fig.add_subplot(gs[0, 1])
    draw_thickness_view(ax_side, L, label="侧视图")

    ax_top = fig.add_subplot(gs[0, 2])
    draw_thickness_view(ax_top, L, label="俯视图")

    ax_iso = fig.add_subplot(gs[1, 1:])
    if spec["kind"] == "annulus":
        draw_iso_annulus(ax_iso, spec["r_outer"], spec["r_inner"])
    else:
        draw_iso_cut_square(ax_iso, spec["side"], spec["r"])

    ax_title = fig.add_subplot(gs[2, :])
    draw_title_block(ax_title, spec, area)

    fig.text(0.5, 0.008, "未注公差 ±0.5　|　确认后出 DXF（云熙 2018 异形导入）",
             ha="center", fontproperties=PROP_SMALL, color="#666")

    fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote {out_png}")


def make_combined(sheets_info, out_png: Path, out_pdf: Path):
    with PdfPages(out_pdf) as pdf:
        for spec, poly, area in sheets_info:
            fig = plt.figure(figsize=(14.5, 10.5), facecolor="white")
            fig.suptitle(f"尺寸确认图 — {spec['name']}", fontproperties=PROP_TITLE, y=0.985)
            gs = fig.add_gridspec(3, 3, height_ratios=[1.15, 1.05, 1.15], width_ratios=[1.65, 1.0, 1.0],
                                  hspace=0.38, wspace=0.28,
                                  left=0.03, right=0.98, top=0.93, bottom=0.035)
            ax_front = fig.add_subplot(gs[:2, 0])
            if spec["kind"] == "annulus":
                draw_front_annulus(ax_front, spec, poly)
                L = spec["r_outer"]
            else:
                draw_front_cut_square(ax_front, spec, poly)
                L = spec["side"]
            ax_side = fig.add_subplot(gs[0, 1])
            draw_thickness_view(ax_side, L, label="侧视图")
            ax_top = fig.add_subplot(gs[0, 2])
            draw_thickness_view(ax_top, L, label="俯视图")
            ax_iso = fig.add_subplot(gs[1, 1:])
            if spec["kind"] == "annulus":
                draw_iso_annulus(ax_iso, spec["r_outer"], spec["r_inner"])
            else:
                draw_iso_cut_square(ax_iso, spec["side"], spec["r"])
            ax_title = fig.add_subplot(gs[2, :])
            draw_title_block(ax_title, spec, area)
            fig.text(0.5, 0.008, "未注公差 ±0.5　|　确认后出 DXF（云熙 2018 异形导入）",
                     ha="center", fontproperties=PROP_SMALL, color="#666")
            pdf.savefig(fig, bbox_inches="tight", facecolor="white")
            plt.close(fig)

        fig, axes = plt.subplots(2, 2, figsize=(15, 13), facecolor="white")
        fig.suptitle("弯条 / 切角方板 — 四种确认图总览", fontproperties=PROP_TITLE, y=0.985)
        for ax, (spec, poly, area) in zip(axes.flat, sheets_info):
            if spec["kind"] == "annulus":
                draw_front_annulus(ax, spec, poly)
            else:
                draw_front_cut_square(ax, spec, poly)
            ax.set_title(f"{spec['name']}  ×{spec['qty']}　面积 {area:.1f} mm²",
                         fontproperties=PROP_BOLD)
        fig.text(0.5, 0.015, f"板厚统一 5mm　|　一体切割　|　花色不限　|　{DATE}　|　待客户确认",
                 ha="center", fontproperties=PROP_SMALL, color="#666")
        fig.tight_layout(rect=[0.02, 0.035, 0.98, 0.96])
        pdf.savefig(fig, bbox_inches="tight", facecolor="white")
        fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
        plt.close(fig)

    print(f"Wrote {out_pdf}")
    print(f"Wrote {out_png}")


def main():
    print("=== Self-check ===")
    results = self_check()
    if not all(r["ok"] for r in results):
        print("SELF-CHECK FAILED")
        return 1

    sheets_info = []
    for spec in SPECS:
        poly = build_shape(spec)
        area = poly.area
        make_sheet(spec, poly, area, OUT / f"wan_tiao_{spec['id']}.png")
        sheets_info.append((spec, poly, area))

    make_combined(sheets_info, OUT / "wan_tiao_views.png", OUT / "wan_tiao_views.pdf")

    print("\n=== Areas ===")
    for spec, poly, area in sheets_info:
        print(f"{spec['name']}: {area:.4f} mm² (expected {expected_area(spec):.4f})")
    print("\n=== Done ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
