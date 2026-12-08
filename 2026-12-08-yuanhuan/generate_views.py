#!/usr/bin/env python3
"""尺寸确认图 — 圆环 A（圆环-Ø760×15）+ 圆环 B（圆环-Ø690×15），板厚 12，各 1 个。

输出：
  yuanhuan_A_760.png  圆环 A 详图
  yuanhuan_B_690.png  圆环 B 详图
  yuanhuan_views.png  总览图（两环并排）
  yuanhuan_views.pdf  3 页：A 详图 / B 详图 / 总览
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
from shapely.geometry import Point

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)

FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
font_manager.fontManager.addfont(FONT_PATH)
font_manager.fontManager.addfont(FONT_BOLD)
PROP = font_manager.FontProperties(fname=FONT_PATH, size=10)
PROP_BOLD = font_manager.FontProperties(fname=FONT_BOLD, size=11)
PROP_TITLE = font_manager.FontProperties(fname=FONT_BOLD, size=15)
PROP_SMALL = font_manager.FontProperties(fname=FONT_PATH, size=8.5)
PROP_DIM = font_manager.FontProperties(fname=FONT_PATH, size=10)
plt.rcParams["axes.unicode_minus"] = False

THK = 12.0
DATE = "2026-12-08"

RINGS = [
    dict(tag="A", name="圆环-Ø760×15", d_out=760.0, d_in=730.0, qty=1, png="yuanhuan_A_760.png"),
    dict(tag="B", name="圆环-Ø690×15", d_out=690.0, d_in=660.0, qty=1, png="yuanhuan_B_690.png"),
]
for r in RINGS:
    r["ro"], r["ri"] = r["d_out"] / 2, r["d_in"] / 2
    r["width"] = r["ro"] - r["ri"]
    r["area"] = math.pi * (r["ro"] ** 2 - r["ri"] ** 2)

FILL = "#E6E6E6"
EDGE = "#222222"
DIM = "#1a5fb4"
DIM2 = "#c64600"
CENTER = "#7a7a7a"
HIDDEN = "#555555"
ISO_AX = math.radians(30)


def f(x):
    return f"{x:.0f}"


def prop(size, bold=False):
    return font_manager.FontProperties(fname=FONT_BOLD if bold else FONT_PATH, size=size)


def center_lines(ax, RO, ext=25):
    ax.plot([-RO - ext, RO + ext], [0, 0], color=CENTER, lw=0.6, ls=(0, (12, 3, 2, 3)), zorder=1)
    ax.plot([0, 0], [-RO - ext, RO + ext], color=CENTER, lw=0.6, ls=(0, (12, 3, 2, 3)), zorder=1)


def slash(ax, x, y, s=5, color=DIM):
    ax.plot([x - s, x + s], [y - s, y + s], color=color, lw=0.9, clip_on=False)


def arrow(ax, tip, direction, size=9, color=DIM):
    dx, dy = direction
    nx, ny = -dy, dx
    bx, by = tip[0] - dx * size, tip[1] - dy * size
    w = size * 0.16
    ax.fill([tip[0], bx + nx * w, bx - nx * w], [tip[1], by + ny * w, by - ny * w],
            color=color, clip_on=False, zorder=6)


def ext_line(ax, p_obj, p_dim, gap=3, over=8, color=DIM, ls="-"):
    x0, y0 = p_obj
    x1, y1 = p_dim
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    ax.plot([x0 + ux * gap, x1 + ux * over], [y0 + uy * gap, y1 + uy * over],
            color=color, lw=0.6, ls=ls, clip_on=False)


def width_leader(ax, RO, RI, W, angle_deg=50, fs=12):
    """右上方引出线：水平搁线 + 斜线，箭头指向环带中线。"""
    a = math.radians(angle_deg)
    rm = (RO + RI) / 2
    px, py = rm * math.cos(a), rm * math.sin(a)
    lx, ly = RO + 10, RO + 70
    d = math.hypot(px - lx, py - ly)
    ux, uy = (px - lx) / d, (py - ly) / d
    ax.plot([lx + 95, lx, px - ux * 12], [ly, ly, py - uy * 12], color=DIM2, lw=0.9, zorder=6, clip_on=False)
    arrow(ax, (px, py), (ux, uy), size=13, color=DIM2)
    ax.text(lx + 100, ly, f"环宽 {f(W)}", ha="left", va="center", fontproperties=prop(fs, True), color=DIM2)


# ---------------------------------------------------------------- 正视图
def draw_front(ax, ring):
    RO, RI, W = ring["ro"], ring["ri"], ring["width"]
    k = RO / 380.0  # 标注位置随半径缩放（A 为基准）
    ax.add_patch(mpatches.Circle((0, 0), RO, facecolor=FILL, edgecolor=EDGE, lw=1.4, zorder=2))
    ax.add_patch(mpatches.Circle((0, 0), RI, facecolor="white", edgecolor=EDGE, lw=1.4, zorder=3))
    center_lines(ax, RO)
    ax.plot(0, 0, "+", color=CENTER, ms=9, mew=1.0, zorder=4)

    # 外径：水平直径尺寸线（过圆心，在孔内）
    ax.plot([-RO, RO], [0, 0], color=DIM, lw=0.9, zorder=5)
    arrow(ax, (-RO, 0), (-1, 0))
    arrow(ax, (RO, 0), (1, 0))
    ax.text(-190 * k, 16 * k, f"Ø{f(ring['d_out'])}", ha="center", va="bottom",
            fontproperties=prop(12, True), color=DIM,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9), zorder=7)

    # 内径：竖直直径尺寸线（过圆心，在孔内）
    ax.plot([0, 0], [-RI, RI], color=DIM2, lw=0.9, zorder=5)
    arrow(ax, (0, -RI), (0, -1), color=DIM2)
    arrow(ax, (0, RI), (0, 1), color=DIM2)
    ax.text(16 * k, -200 * k, f"Ø{f(ring['d_in'])}", ha="left", va="center", rotation=90,
            fontproperties=prop(12, True), color=DIM2,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9), zorder=7)

    width_leader(ax, RO, RI, W)

    ax.text(-190 * k, 120 * k, "中间圆板不要\n（整环一体切割）", ha="center", va="center",
            fontproperties=prop(11), color="#b71c1c",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fff3f3", ec="#e57373", lw=0.7), zorder=7)

    # 总体外形尺寸（外侧）
    yb = -RO - 70
    ext_line(ax, (-RO, 0), (-RO, yb))
    ext_line(ax, (RO, 0), (RO, yb))
    ax.plot([-RO, RO], [yb, yb], color=DIM, lw=0.8, clip_on=False)
    slash(ax, -RO, yb)
    slash(ax, RO, yb)
    ax.text(0, yb + 8, f"外径 {f(ring['d_out'])}", ha="center", va="bottom", fontproperties=PROP_DIM, color=DIM,
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    xl = -RO - 70
    ext_line(ax, (0, -RO), (xl, -RO))
    ext_line(ax, (0, RO), (xl, RO))
    ax.plot([xl, xl], [-RO, RO], color=DIM, lw=0.8, clip_on=False)
    slash(ax, xl, -RO)
    slash(ax, xl, RO)
    ax.text(xl - 10, 0, f"外径 {f(ring['d_out'])}", ha="center", va="center", rotation=90,
            fontproperties=PROP_DIM, color=DIM, bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    m = 120
    ax.set_xlim(-RO - m, RO + 60)
    ax.set_ylim(-RO - m, RO + 90)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("正视图（俯视板面）", fontproperties=PROP_BOLD, pad=6)


# ---------------------------------------------------------------- 侧视 / 俯视（板边视图）
def draw_edge(ax, ring, label):
    RO, RI = ring["ro"], ring["ri"]
    K = 4.0  # 厚度方向放大倍数
    x0, x1 = -RO, RO
    y0, y1 = 0.0, THK * K
    ax.add_patch(mpatches.Rectangle((x0, y0), ring["d_out"], y1 - y0, facecolor=FILL, edgecolor=EDGE, lw=1.3, zorder=2))
    for x in (-RI, RI):
        ax.plot([x, x], [y0, y1], color=HIDDEN, lw=0.9, ls=(0, (4, 2)), zorder=3)

    yb = -34
    ext_line(ax, (x0, y0), (x0, yb), gap=4, over=8)
    ext_line(ax, (x1, y0), (x1, yb), gap=4, over=8)
    ax.plot([x0, x1], [yb, yb], color=DIM, lw=0.8, clip_on=False)
    slash(ax, x0, yb, s=5)
    slash(ax, x1, yb, s=5)
    ax.text(0, yb - 6, f"总宽 {f(ring['d_out'])}", ha="center", va="top", fontproperties=prop(11, True), color=DIM)

    yb2 = -92
    for x in (-RI, RI):
        ax.plot([x, x], [y0 - 4, yb2 - 8], color=DIM2, lw=0.6, ls=(0, (4, 2)), clip_on=False)
    ax.plot([-RI, RI], [yb2, yb2], color=DIM2, lw=0.8, clip_on=False)
    slash(ax, -RI, yb2, s=5, color=DIM2)
    slash(ax, RI, yb2, s=5, color=DIM2)
    ax.text(0, yb2 - 6, f"内径 {f(ring['d_in'])}（虚线为内孔隐藏轮廓）", ha="center", va="top",
            fontproperties=prop(10), color=DIM2)

    xr = RO + 45
    ext_line(ax, (x1, y0), (xr, y0), gap=6, over=12)
    ext_line(ax, (x1, y1), (xr, y1), gap=6, over=12)
    ax.plot([xr, xr], [y0 - 22, y1 + 22], color=DIM2, lw=0.7, clip_on=False)
    arrow(ax, (xr, y0), (0, -1), size=9, color=DIM2)
    arrow(ax, (xr, y1), (0, 1), size=9, color=DIM2)
    ax.text(xr + 12, (y0 + y1) / 2, f"厚度 {f(THK)}", ha="left", va="center",
            fontproperties=prop(11, True), color=DIM2)

    ax.set_xlim(-RO - 30, RO + 170)
    ax.set_ylim(-150, y1 + 40)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{label}（厚度方向放大 {K:.0f} 倍显示）", fontproperties=PROP_BOLD, pad=6)


# ---------------------------------------------------------------- 立体效果图
def iso(x, y, z):
    return (x - y) * math.cos(ISO_AX), (x + y) * math.sin(ISO_AX) + z


A_RIGHT, A_LEFT = math.radians(-45), math.radians(135)


def arc_iso(r, z, a0, a1, n=240):
    return [iso(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(a0, a1, n)]


def draw_iso(ax, ring):
    RO, RI = ring["ro"], ring["ri"]
    vz = 45.0
    full_o = arc_iso(RO, vz, 0, 2 * math.pi, 600)
    full_i = arc_iso(RI, vz, 0, 2 * math.pi, 600)
    fo_b = arc_iso(RO, 0, A_LEFT, A_RIGHT + 2 * math.pi)
    fo_t = arc_iso(RO, vz, A_LEFT, A_RIGHT + 2 * math.pi)
    fi_b = arc_iso(RI, 0, A_LEFT, A_RIGHT)
    fi_t = arc_iso(RI, vz, A_LEFT, A_RIGHT)

    wall_i = fi_t + list(reversed(fi_b))
    ax.fill([p[0] for p in wall_i], [p[1] for p in wall_i], facecolor="#d2d2d2", edgecolor="none", zorder=1)
    ax.fill([p[0] for p in full_i], [p[1] for p in full_i], facecolor="white", edgecolor="none", zorder=2)
    ax.plot([p[0] for p in fi_b], [p[1] for p in fi_b], color=EDGE, lw=0.9, zorder=2.5)

    wall_o = fo_b + list(reversed(fo_t))
    ax.fill([p[0] for p in wall_o], [p[1] for p in wall_o], facecolor="#a8a8a8", edgecolor="none", zorder=3)
    ax.plot([p[0] for p in fo_b], [p[1] for p in fo_b], color=EDGE, lw=1.0, zorder=3.5)
    for a in (A_LEFT, A_RIGHT):
        p0 = iso(RO * math.cos(a), RO * math.sin(a), 0)
        p1 = iso(RO * math.cos(a), RO * math.sin(a), vz)
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=EDGE, lw=1.0, zorder=3.5)

    top = full_o + list(reversed(full_i))
    ax.fill([p[0] for p in top], [p[1] for p in top], facecolor="#f2f2f2", edgecolor="none", zorder=4)
    for pts in (full_o, full_i):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=EDGE, lw=1.0, zorder=5)

    a = A_RIGHT
    pa = iso(RO * math.cos(a), RO * math.sin(a), 0)
    pb = iso(RO * math.cos(a), RO * math.sin(a), vz)
    ax.annotate(f"板厚 {f(THK)}", xy=((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2),
                xytext=(pb[0] - 60, pa[1] - 190), ha="center",
                fontproperties=PROP_DIM, color=DIM2, va="center",
                arrowprops=dict(arrowstyle="->", color=DIM2, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=DIM2, lw=0.5), zorder=8)

    ax.set_aspect("equal")
    ax.axis("off")
    ax.autoscale_view()
    ax.margins(0.05)
    ax.set_title("立体效果图（厚度示意放大）", fontproperties=PROP_BOLD, pad=6)


# ---------------------------------------------------------------- 标题栏
def table(ax, title, rows, key_x=2.6, fs=10):
    ax.axis("off")
    n = len(rows)
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.1, n + 1.05)
    ax.add_patch(mpatches.Rectangle((0.05, n), 9.9, 0.95, facecolor="#37474f", edgecolor="#263238", lw=1))
    ax.text(5, n + 0.47, title, ha="center", va="center", fontproperties=PROP_BOLD, color="white")
    for i, (k, v) in enumerate(rows):
        y = n - 1 - i
        bg = "#fafafa" if i % 2 == 0 else "#eeeeee"
        ax.add_patch(mpatches.Rectangle((0.05, y), 9.9, 1.0, facecolor=bg, edgecolor="#bdbdbd", lw=0.5))
        ax.text(0.3, y + 0.5, k, ha="left", va="center", fontproperties=PROP_SMALL, color="#555")
        ax.text(key_x, y + 0.5, v, ha="left", va="center", fontproperties=prop(fs))
    ax.plot([key_x - 0.2, key_x - 0.2], [0, n], color="#bdbdbd", lw=0.5)


def draw_title_block(ax, ring):
    rows = [
        ("名称", f"圆环 {ring['tag']}：{ring['name']}"),
        ("板厚", f"{f(THK)} mm"),
        ("数量", f"{ring['qty']} 个"),
        ("单位", "mm"),
        ("外径 / 内径 / 环宽",
         f"Ø{f(ring['d_out'])}（R{f(ring['ro'])}）/ Ø{f(ring['d_in'])}（R{f(ring['ri'])}）/ {f(ring['width'])}"),
        ("面积（单件）", f"{ring['area']:.1f} mm²　= π × ({f(ring['ro'])}² − {f(ring['ri'])}²)"),
        ("加工", "整环一体切割；中间圆板不要"),
        ("花色", "不限"),
        ("日期", DATE),
        ("状态", "待客户确认"),
    ]
    table(ax, "标题栏 / 板件信息", rows)


FOOTER = "单位：mm　|　未注公差 ±0.5　|　确认后出 DXF（云熙 2018 异形导入）"


def make_detail(ring):
    fig = plt.figure(figsize=(16.5, 11.7), facecolor="white")
    fig.suptitle(f"尺寸确认图 — 圆环 {ring['tag']}：{ring['name']}", fontproperties=PROP_TITLE, y=0.975)
    draw_front(fig.add_axes([0.02, 0.37, 0.44, 0.57]), ring)
    draw_edge(fig.add_axes([0.48, 0.66, 0.50, 0.27]), ring, "侧视图")
    draw_edge(fig.add_axes([0.48, 0.38, 0.50, 0.27]), ring, "俯视图")
    draw_iso(fig.add_axes([0.50, 0.03, 0.48, 0.31]), ring)
    draw_title_block(fig.add_axes([0.02, 0.03, 0.45, 0.31]), ring)
    fig.text(0.985, 0.008, FOOTER, ha="right", fontproperties=PROP_SMALL, color="#666")
    return fig


# ---------------------------------------------------------------- 总览
def draw_overview_ring(ax, ring, RO_ref):
    """总览中的单个圆环：正视 + 下方板边（厚度）视图 + 信息。等比例，两环同一比例。"""
    RO, RI, W = ring["ro"], ring["ri"], ring["width"]
    ax.add_patch(mpatches.Circle((0, 0), RO, facecolor=FILL, edgecolor=EDGE, lw=1.4, zorder=2))
    ax.add_patch(mpatches.Circle((0, 0), RI, facecolor="white", edgecolor=EDGE, lw=1.4, zorder=3))
    center_lines(ax, RO)
    ax.plot(0, 0, "+", color=CENTER, ms=9, mew=1.0, zorder=4)

    ax.plot([-RO, RO], [0, 0], color=DIM, lw=0.9, zorder=5)
    arrow(ax, (-RO, 0), (-1, 0))
    arrow(ax, (RO, 0), (1, 0))
    ax.text(-RO * 0.5, 16, f"外径 Ø{f(ring['d_out'])}", ha="center", va="bottom",
            fontproperties=prop(13, True), color=DIM,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9), zorder=7)

    ax.plot([0, 0], [-RI, RI], color=DIM2, lw=0.9, zorder=5)
    arrow(ax, (0, -RI), (0, -1), color=DIM2)
    arrow(ax, (0, RI), (0, 1), color=DIM2)
    ax.text(16, -RO * 0.52, f"内径 Ø{f(ring['d_in'])}", ha="left", va="center", rotation=90,
            fontproperties=prop(13, True), color=DIM2,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9), zorder=7)

    width_leader(ax, RO, RI, W, angle_deg=55, fs=13)

    ax.text(-RO * 0.5, RO * 0.33, "中间圆板不要\n（整环一体切割）", ha="center", va="center",
            fontproperties=prop(11), color="#b71c1c",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fff3f3", ec="#e57373", lw=0.7), zorder=7)

    # ---- 下方板边视图（厚度方向放大 4 倍）
    K = 4.0
    top_e = -RO - 110
    bot_e = top_e - THK * K
    ax.add_patch(mpatches.Rectangle((-RO, bot_e), ring["d_out"], THK * K,
                                    facecolor=FILL, edgecolor=EDGE, lw=1.2, zorder=2))
    for x in (-RI, RI):
        ax.plot([x, x], [bot_e, top_e], color=HIDDEN, lw=0.9, ls=(0, (4, 2)), zorder=3)
    xr = RO + 40
    ext_line(ax, (RO, bot_e), (xr, bot_e), gap=6, over=12, color=DIM2)
    ext_line(ax, (RO, top_e), (xr, top_e), gap=6, over=12, color=DIM2)
    ax.plot([xr, xr], [bot_e - 20, top_e + 20], color=DIM2, lw=0.7, clip_on=False)
    arrow(ax, (xr, bot_e), (0, -1), size=9, color=DIM2)
    arrow(ax, (xr, top_e), (0, 1), size=9, color=DIM2)
    ax.text(xr + 12, (bot_e + top_e) / 2, f"厚度 {f(THK)}", ha="left", va="center",
            fontproperties=prop(12, True), color=DIM2)
    ax.text(-RO, top_e + 14, "板边视图（厚度方向放大 4 倍显示；虚线为内孔隐藏轮廓）",
            ha="left", va="bottom", fontproperties=PROP_SMALL, color=HIDDEN)

    # ---- 信息行
    y_info = bot_e - 75
    info = (f"外径 Ø{f(ring['d_out'])}（R{f(RO)}）　|　内径 Ø{f(ring['d_in'])}（R{f(RI)}）　|　"
            f"环宽 {f(W)}　|　厚度 {f(THK)}　|　数量 {ring['qty']} 个")
    ax.text(0, y_info, info, ha="center", va="center", fontproperties=prop(13, True), color="#222",
            bbox=dict(boxstyle="round,pad=0.35", fc="#fff8e1", ec="#e0c060", lw=0.8))
    ax.text(0, y_info - 62, f"面积（单件）{ring['area']:.1f} mm² = π × ({f(RO)}² − {f(RI)}²)",
            ha="center", va="center", fontproperties=prop(11), color="#444")

    half_w = RO_ref + 230
    ax.set_xlim(-half_w, half_w)
    ax.set_ylim(y_info - 110, RO_ref + 120)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"圆环 {ring['tag']}：{ring['name']}　（数量 {ring['qty']} 个）",
                 fontproperties=prop(14, True), pad=8)


def make_overview():
    fig = plt.figure(figsize=(16.5, 11.7), facecolor="white")
    names = "　+　".join(f"圆环 {r['tag']}：{r['name']} ×{r['qty']}" for r in RINGS)
    fig.suptitle(f"尺寸确认图（总览）— {names}", fontproperties=PROP_TITLE, y=0.975)
    RO_ref = max(r["ro"] for r in RINGS)
    for i, ring in enumerate(RINGS):
        ax = fig.add_axes([0.01 + 0.495 * i, 0.04, 0.485, 0.87])
        draw_overview_ring(ax, ring, RO_ref)
    fig.text(0.5, 0.012, FOOTER, ha="center", fontproperties=PROP_SMALL, color="#666")
    return fig


# ---------------------------------------------------------------- 自检
def self_check():
    ok = True
    for ring in RINGS:
        RO, RI, W = ring["ro"], ring["ri"], ring["width"]
        ring_poly = Point(0, 0).buffer(RO, quad_segs=4096).difference(Point(0, 0).buffer(RI, quad_segs=4096))
        b = ring_poly.bounds
        checks = [
            (f"外径 {f(ring['d_out'])} = 2×R{f(RO)}", 2 * RO == ring["d_out"]),
            (f"内径 {f(ring['d_in'])} = 2×R{f(RI)}", 2 * RI == ring["d_in"]),
            (f"环宽 = {f(RO)} − {f(RI)} = 15", W == 15),
            (f"尺寸链闭合：{f(ring['d_in'])} + 2×15 = {f(ring['d_out'])}", ring["d_in"] + 2 * W == ring["d_out"]),
            (f"shapely 面积 {ring_poly.area:.2f} ≈ 公式 {ring['area']:.2f}", abs(ring_poly.area - ring["area"]) < 1.0),
            (f"外轮廓包络 {f(ring['d_out'])}×{f(ring['d_out'])}",
             abs(b[2] - b[0] - ring["d_out"]) < 0.01 and abs(b[3] - b[1] - ring["d_out"]) < 0.01),
        ]
        print(f"--- 圆环 {ring['tag']} {ring['name']}  数量 {ring['qty']} ---")
        for name, r in checks:
            print(("OK  " if r else "FAIL"), name)
            ok &= r
    total = sum(r["qty"] for r in RINGS)
    print(f"合计数量 {total} 个（A {RINGS[0]['qty']} + B {RINGS[1]['qty']}）")
    return ok


if __name__ == "__main__":
    ok = self_check()
    figs = []
    for ring in RINGS:
        fig = make_detail(ring)
        p = OUT / ring["png"]
        fig.savefig(p, dpi=170, facecolor="white")
        print(f"Wrote {p}")
        figs.append(fig)
    ov = make_overview()
    p = OUT / "yuanhuan_views.png"
    ov.savefig(p, dpi=170, facecolor="white")
    print(f"Wrote {p}")
    pdf = OUT / "yuanhuan_views.pdf"
    with PdfPages(pdf) as pp:
        for fig in figs + [ov]:
            pp.savefig(fig, facecolor="white")
    print(f"Wrote {pdf}")
    for fig in figs + [ov]:
        plt.close(fig)
    print("SELF-CHECK", "PASSED" if ok else "FAILED")
