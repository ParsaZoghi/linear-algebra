"""Phase 4: build linear_algebra_in_gamedev.pptx from notes/slide_outline.md.

1. Parse the outline (single source of truth for titles, bullets, formulas, refs, notes).
2. Render diagrams with matplotlib as transparent PNGs in figures/.
3. Build a 16:9 dark-slate deck with python-pptx.
4. Verify the saved file: slide count, shapes inside the slide, no overlapping
   shapes, text fits its box (measured with the selected fonts),
   every glyph exists in its font, and speaker notes are 100-130 words.
Exits non-zero if verification fails. Use --help for direction, outline, and font options.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import sys
import unicodedata
from itertools import combinations
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402  (installed with matplotlib)
from lxml import etree  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Wedge  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402
from PIL import Image, ImageFont  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Emu, Inches, Pt  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUTLINE = ROOT / "notes" / "slide_outline.md"
FIG_DIR = ROOT / "figures"
OUT = ROOT / "linear_algebra_in_gamedev.pptx"
# Defaults for English; main() selects Persian-friendly defaults for an RTL build.
BODY, MONO = "Calibri", "Consolas"
RTL = False
PERSIAN = False
FONTS: dict = {}


def find_fonts(families, font_dir=None) -> dict:
    """Resolve actual regular/bold files by family, not by a guessed filename."""
    fm = font_manager.fontManager
    # Office's private macOS fonts aren't necessarily visible to the system font manager.
    dirs = [Path('/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts')]
    if font_dir:
        font_dir = Path(font_dir).expanduser().resolve()
        if not font_dir.is_dir():
            raise ValueError(f'Font directory does not exist: {font_dir}')
        dirs.append(font_dir)
    for folder in dirs:
        if folder.is_dir():
            for path in font_manager.findSystemFonts(fontpaths=[str(folder)]):
                fm.addfont(path)
    found = {}
    for name in set(families):
        for bold in (False, True):
            prop = font_manager.FontProperties(family=[name], weight='bold' if bold else 'normal')
            # Prefer the user's files; otherwise look among all registered/system fonts.
            for folder in ([font_dir, None] if font_dir else [None]):
                try:
                    found[name, bold] = Path(fm.findfont(prop, directory=folder,
                                                        fallback_to_default=False))
                    break
                except ValueError:
                    continue
    return found

C = dict(bg="0F172A", panel="1E293B", panel2="172036", border="334155", text="E2E8F0",
         muted="94A3B8", cyan="22D3EE", amber="FBBF24", rose="FB7185", green="34D399",
         violet="A78BFA")
SLIDE_W, SLIDE_H = 13.333, 7.5
NO_STYLE_NO_GRID = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


def hx(k: str) -> str:
    return "#" + C[k]


def rgb(k: str) -> RGBColor:
    return RGBColor.from_string(C[k])


# ----------------------------------------------------------------------------- outline
FIELD_RE = re.compile(r"^(Kicker|Visual|Formula|Refs):[ \t]*(.*)$", re.M)


def parse_outline(path: Path) -> list[dict]:
    slides = []
    for block in re.split(r"^## Slide ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        header, body = block.split("\n", 1)
        num, title = re.match(r"(\d+)\s+—\s+(.+)", header).groups()
        fields = dict(FIELD_RE.findall(body))
        bullet_part, notes_part = body.split("Bullets:\n", 1)[1].split("Notes:\n", 1)
        slides.append(dict(
            num=int(num), title=title.strip(), kicker=fields["Kicker"], visual=fields["Visual"],
            formula=fields["Formula"], refs=fields["Refs"],
            bullets=re.findall(r"^- (.+)$", bullet_part, flags=re.M),
            notes=" ".join(notes_part.split("\n---")[0].split()),
        ))
    return slides


# ----------------------------------------------------------------------------- figures
def setup_matplotlib() -> None:
    plt.rcParams.update({
        "font.family": BODY if (BODY, False) in FONTS else "DejaVu Sans",
        "mathtext.fontset": "dejavusans", "text.color": hx("text"), "font.size": 12,
    })


def new_fig(w=5.6, h=4.85):
    fig = plt.figure(figsize=(w, h))
    fig.patch.set_alpha(0)
    return fig


def save(fig, name: str) -> None:
    fig.savefig(FIG_DIR / f"{name}.png", dpi=220, transparent=True)
    plt.close(fig)


def grid(ax, x0, x1, y0, y1, axes=True):
    for x in range(math.ceil(x0), math.floor(x1) + 1):
        ax.plot([x, x], [y0, y1], color=hx("border"), lw=0.6, alpha=0.6, zorder=0)
    for y in range(math.ceil(y0), math.floor(y1) + 1):
        ax.plot([x0, x1], [y, y], color=hx("border"), lw=0.6, alpha=0.6, zorder=0)
    if axes:
        ax.plot([x0, x1], [0, 0], color=hx("muted"), lw=1.1, zorder=1)
        ax.plot([0, 0], [y0, y1], color=hx("muted"), lw=1.1, zorder=1)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.axis("off")


LABEL_BOX = dict(facecolor=hx("bg"), edgecolor="none", pad=1.5, alpha=0.85)


def arrow(ax, p, q, color, lw=2.6, ls="-", alpha=1.0, z=3):
    ax.annotate("", xy=q, xytext=p, zorder=z, arrowprops=dict(
        arrowstyle="-|>", color=color, lw=lw, ls=ls, alpha=alpha, mutation_scale=18,
        shrinkA=0, shrinkB=0))


def fig_points_vectors():
    fig = new_fig()
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    grid(ax, -1, 7, -1.2, 6)
    A, B = np.array([1, 1]), np.array([5, 4])
    arrow(ax, (0, 0), (4, 3), hx("violet"), lw=2, ls="--", alpha=0.8)
    ax.text(4.3, 0.75, "same v,\ndrawn at origin", color=hx("violet"), fontsize=11)
    arrow(ax, A, B, hx("cyan"), lw=3)
    ax.text(-0.8, 4.75, r"$\vec{v} = B - A = (4,\ 3)$", color=hx("cyan"), fontsize=15, bbox=LABEL_BOX)
    ax.text(-0.8, 4.05, r"$\|\vec{v}\| = \sqrt{4^2 + 3^2} = 5$", color=hx("cyan"), fontsize=13,
            bbox=LABEL_BOX)
    for P, lab, off in ((A, "A (1, 1)", (0.15, -0.55)), (B, "B (5, 4)", (0.2, 0.25))):
        ax.scatter(*P, s=90, color=hx("amber"), zorder=5)
        ax.text(P[0] + off[0], P[1] + off[1], lab, color=hx("amber"), fontsize=14, weight="bold")
    save(fig, "points_vectors")


def fig_movement():
    fig = new_fig()
    ax = fig.add_axes([0.02, 0.40, 0.96, 0.58])
    grid(ax, -1.4, 2.6, -1.25, 1.5)
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(t), np.sin(t), color=hx("muted"), lw=1.2, ls="--")
    v = np.array([2.0, 1.0])
    vh = v / np.linalg.norm(v)
    arrow(ax, (0, 0), v, hx("violet"), lw=2.2)
    arrow(ax, (0, 0), vh, hx("cyan"), lw=3.2, z=4)
    ax.text(1.55, 1.08, r"$\vec{v} = (2,\ 1)$", color=hx("violet"), fontsize=13)
    ax.text(1.05, 0.08, r"$\hat{v} = (0.89,\ 0.45)$", color=hx("cyan"), fontsize=13,
            bbox=LABEL_BOX)
    ax.text(-1.35, -1.17, "unit circle: length 1", color=hx("muted"), fontsize=11)

    ax2 = fig.add_axes([0.02, 0.02, 0.96, 0.34])
    ax2.set_xlim(-0.3, 9.2)
    ax2.set_ylim(-0.9, 2.6)
    ax2.set_aspect("equal")
    ax2.axis("off")
    step = vh * 1.15
    p = np.array([0.2, 0.0])
    for k in range(5):
        ax2.scatter(*p, s=70, color=hx("amber"), zorder=5)
        ax2.text(p[0] - 0.15, p[1] + 0.25, f"f{k}", color=hx("amber"), fontsize=11)
        if k < 4:
            arrow(ax2, p, p + step, hx("cyan"), lw=2.2)
        p = p + step
    ax2.text(4.2, -0.55, r"each frame:  $p \leftarrow p + \hat{v}\cdot speed\cdot \Delta t$",
             color=hx("text"), fontsize=13)
    save(fig, "movement")


def fig_vision_cone():
    fig = new_fig()
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_xlim(-1.0, 6.2)
    ax.set_ylim(-2.4, 4.9)
    ax.set_aspect("equal")
    ax.axis("off")
    R = 5.3
    ax.add_patch(Wedge((0, 0), R, -30, 30, color=hx("cyan"), alpha=0.14, lw=0))
    for a in (-30, 30):
        ax.plot([0, R * math.cos(math.radians(a))], [0, R * math.sin(math.radians(a))],
                color=hx("cyan"), lw=1.2, ls="--", alpha=0.8)
    arc = np.linspace(0, math.radians(30), 30)
    ax.plot(1.3 * np.cos(arc), 1.3 * np.sin(arc), color=hx("muted"), lw=1.2)
    ax.text(2.9, -0.42, "60° field of view", color=hx("muted"), fontsize=12)
    arrow(ax, (0, 0), (2.2, 0), hx("amber"), lw=3.2, z=5)
    ax.text(2.35, -0.12, r"$\hat{e}$", color=hx("amber"), fontsize=15)
    ax.add_patch(Rectangle((-0.32, -0.32), 0.64, 0.64, color=hx("amber"), zorder=6))
    ax.text(-0.9, -0.95, "turret", color=hx("amber"), fontsize=12)
    cases = ((15, 3.9, "green", "A", "seen:    0.97 ≥ 0.866"),
             (60, 3.6, "rose", "B", "hidden:  0.50 < 0.866"))
    for ang, dist, col, lab, _ in cases:
        P = dist * np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        arrow(ax, (0, 0), P * 0.93, hx(col), lw=1.8, ls="--")
        ax.scatter(*P, s=150, color=hx(col), zorder=6)
        ax.text(P[0] + 0.22, P[1] + 0.05, f"player {lab}", color=hx(col), fontsize=13,
                weight="bold")
    ax.text(-0.9, 4.45, r"test:  $\hat{e}\cdot\hat{p} \geq \cos 30° \approx 0.866$",
            color=hx("text"), fontsize=14)
    ax.text(-0.9, -1.75, "A  " + cases[0][4], color=hx("green"), fontsize=13)
    ax.text(-0.9, -2.3, "B  " + cases[1][4], color=hx("rose"), fontsize=13)
    save(fig, "vision_cone")


def fig_cross_product():
    fig = new_fig()
    ax = fig.add_axes([-0.06, -0.04, 1.12, 1.1], projection="3d")
    A, B, Cc = np.array([0, 0, 0.0]), np.array([2.4, 0.3, 0.0]), np.array([0.7, 2.0, 0.0])
    AB, AC = B - A, Cc - A
    n = np.cross(AB, AC)
    D = B + AC
    ax.add_collection3d(Poly3DCollection([[A, B, D, Cc]], facecolor=hx("violet"), alpha=0.12,
                                         edgecolor=hx("violet"), linestyle="--", linewidth=1))
    ax.add_collection3d(Poly3DCollection([[A, B, Cc]], facecolor=hx("cyan"), alpha=0.35,
                                         edgecolor=hx("cyan"), linewidth=1.5))
    ax.quiver(*A, *AB, color=hx("amber"), lw=3, arrow_length_ratio=0.12)
    ax.quiver(*A, *AC, color=hx("rose"), lw=3, arrow_length_ratio=0.12)
    centroid = (A + B + Cc) / 3
    nd = n / np.linalg.norm(n) * 2.0
    ax.quiver(*centroid, *nd, color=hx("green"), lw=3.2, arrow_length_ratio=0.15)
    ax.text(*(AB * 0.55 + [0.0, -0.55, 0]), "AB", color=hx("amber"), fontsize=15, weight="bold")
    ax.text(*(AC * 0.5 + [-0.75, 0.0, 0.0]), "AC", color=hx("rose"), fontsize=15, weight="bold")
    ax.text(*(centroid + nd + [0.1, 0, 0.1]), "n = AB × AC", color=hx("green"), fontsize=15,
            weight="bold")
    ax.text(*(D + [-1.3, -0.2, 0]), "‖n‖ = parallelogram area", color=hx("violet"), fontsize=12)
    ax.text(*(centroid + [-0.15, -0.55, 0]), "½‖n‖", color=hx("cyan"), fontsize=13)
    for P in (A, B, Cc):
        ax.scatter(*P, s=40, color=hx("text"))
    ax.set_xlim(-0.4, 3.4)
    ax.set_ylim(-0.3, 2.9)
    ax.set_zlim(0, 2.3)
    ax.set_box_aspect((3.2, 2.8, 2.2))
    ax.view_init(elev=24, azim=-62)
    ax.set_axis_off()
    save(fig, "cross_product")


def _basis_panel(ax, M, title, mat, p):
    lim = 3.4
    grid(ax, -lim, lim, -lim, lim, axes=False)
    M = np.array(M, dtype=float)
    for k in range(-6, 7):
        for d0, d1 in ((np.array([1, 0]), np.array([0, 1])), (np.array([0, 1]), np.array([1, 0]))):
            pts = np.array([M @ (si * d0 + k * d1) for si in (-8, 8)])
            ax.plot(pts[:, 0], pts[:, 1], color=hx("cyan"), lw=0.8, alpha=0.35, zorder=1)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    arrow(ax, (0, 0), M[:, 0], hx("amber"), lw=2.6)
    arrow(ax, (0, 0), M[:, 1], hx("rose"), lw=2.6)
    q = M @ np.array(p)
    ax.scatter(*p, s=45, facecolors="none", edgecolors=hx("muted"), lw=1.5, zorder=4)
    ax.scatter(*q, s=60, color=hx("green"), zorder=5)
    ax.text(-lim + 0.15, lim - 0.75, title, color=hx("text"), fontsize=13, weight="bold",
            bbox=LABEL_BOX)
    ax.text(-lim + 0.15, -lim + 0.25, mat, color=hx("cyan"), fontsize=11, family=MONO,
            bbox=LABEL_BOX)
    ax.text(-lim + 0.15, -lim + 0.95, f"{tuple(p)} → {tuple(int(v) for v in q)}".replace("-", "−"),
            color=hx("green"), fontsize=11, bbox=LABEL_BOX)


def fig_basis_transforms():
    fig = new_fig()
    specs = [([[0, -1], [1, 0]], "Rotate 90°", "[0 −1; 1 0]", (2, 1)),
             ([[2, 0], [0, 3]], "Scale (2, 3)", "[2 0; 0 3]", (1, 1)),
             ([[-1, 0], [0, 1]], "Mirror in y", "[−1 0; 0 1]", (1, 1)),
             ([[1, 1], [0, 1]], "Shear", "[1 1; 0 1]", (1, 1))]
    for i, (M, title, mat, p) in enumerate(specs):
        ax = fig.add_axes([0.01 + 0.5 * (i % 2), 0.51 - 0.5 * (i // 2), 0.47, 0.47])
        _basis_panel(ax, M, title, mat, p)
    save(fig, "basis_transforms")


def fig_trs_order():
    fig = new_fig()
    stages = {
        "correct": [("model", [(0, 0), (1, 0)]), ("S ×2", [(0, 0), (2, 0)]),
                    ("R 90°", [(0, 0), (0, 2)]), ("T +(2,0)", [(2, 0), (2, 2)])],
        "wrong": [("model", [(0, 0), (1, 0)]), ("S ×2", [(0, 0), (2, 0)]),
                  ("T +(2,0)", [(2, 0), (4, 0)]), ("R 90°", [(0, 2), (0, 4)])],
    }
    heads = {"correct": ("Correct:  S → R → T", "green"), "wrong": ("Wrong:  S → T → R", "rose")}
    for i, key in enumerate(("correct", "wrong")):
        ax = fig.add_axes([0.02 + 0.5 * i, 0.12, 0.46, 0.74])
        grid(ax, -1.3, 4.8, -0.8, 4.8)
        for j, (lab, seg) in enumerate(stages[key]):
            final = j == len(stages[key]) - 1
            col = hx(heads[key][1]) if final else hx("muted")
            seg = np.array(seg, dtype=float)
            ax.plot(seg[:, 0], seg[:, 1], color=col, lw=4 if final else 2,
                    alpha=1 if final else 0.55, solid_capstyle="round", zorder=4 if final else 2)
            ax.scatter(seg[:, 0], seg[:, 1], s=40 if final else 18, color=col, zorder=5)
            mid = seg.mean(axis=0)
            dx, dy = (0.25, 0.15) if seg[0, 1] == seg[1, 1] else (0.2, 0.0)
            ax.text(mid[0] + dx - (0.4 if j == 0 else 0), mid[1] + dy + (0.0 if j else -0.6), lab,
                    color=col, fontsize=11, weight="bold" if final else "normal")
        fig.text(0.04 + 0.5 * i, 0.91, heads[key][0], color=hx(heads[key][1]), fontsize=15,
                 weight="bold")
    fig.text(0.04, 0.04, "ends at (2,0)–(2,2)", color=hx("green"), fontsize=12)
    fig.text(0.54, 0.04, "ends at (0,2)–(0,4)", color=hx("rose"), fontsize=12)
    save(fig, "trs_order")


def _ring(ax, normal, r, color, lw=3.0):
    n = np.array(normal, float) / np.linalg.norm(normal)
    u = np.cross(n, [0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    w = np.cross(n, u)
    t = np.linspace(0, 2 * np.pi, 160)
    pts = r * (np.outer(np.cos(t), u) + np.outer(np.sin(t), w))
    ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], color=color, lw=lw)


def fig_gimbal():
    fig = new_fig()
    sets = [("Independent axes", [((1, 0, 0), 1.0, "amber"), ((0, 1, 0), 0.86, "green"),
                                  ((0, 0, 1), 0.72, "cyan")]),
            ("Pitch 90°: X and Z align", [((0, 0, 1), 1.0, "amber"), ((0, 1, 0), 0.86, "green"),
                                          ((0, 0, 1), 0.72, "cyan")])]
    for i, (title, rings) in enumerate(sets):
        ax = fig.add_axes([-0.04 + 0.5 * i, 0.16, 0.58, 0.7], projection="3d")
        for normal, r, col in rings:
            _ring(ax, normal, r, hx(col))
        for lim in (ax.set_xlim, ax.set_ylim, ax.set_zlim):
            lim(-0.85, 0.85)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=22, azim=-55)
        ax.set_axis_off()
        fig.text(0.04 + 0.5 * i, 0.9, title, color=hx("rose" if i else "text"), fontsize=14,
                 weight="bold")
    fig.text(0.04, 0.09, "X ring", color=hx("amber"), fontsize=12, weight="bold")
    fig.text(0.17, 0.09, "Y ring", color=hx("green"), fontsize=12, weight="bold")
    fig.text(0.30, 0.09, "Z ring", color=hx("cyan"), fontsize=12, weight="bold")
    fig.text(0.04, 0.02, "Two rings now spin the model the same way: one degree of freedom lost.",
             color=hx("muted"), fontsize=11.5)
    save(fig, "gimbal")


# OKLab (Björn Ottosson): two 3×3 matrix multiplies around a cube root.
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])


def _srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def _to_oklab(rgb_):
    return M2 @ np.cbrt(M1 @ _srgb_to_linear(np.asarray(rgb_, float)))


def _from_oklab(lab):
    return _linear_to_srgb(np.linalg.inv(M1) @ (np.linalg.inv(M2) @ lab) ** 3)


def fig_interpolation():
    fig = new_fig()
    ax = fig.add_axes([0.02, 0.30, 0.96, 0.69])
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-0.45, 1.32)
    ax.set_aspect("equal")
    ax.axis("off")
    t = np.linspace(0, np.pi, 200)
    ax.plot(np.cos(t), np.sin(t), color=hx("muted"), lw=1.1, ls="--")
    ax.plot([-1.4, 1.4], [0, 0], color=hx("border"), lw=0.8)
    a0, a1 = math.radians(15), math.radians(165)
    A = np.array([math.cos(a0), math.sin(a0)])
    B = np.array([math.cos(a1), math.sin(a1)])
    ax.plot([A[0], B[0]], [A[1], B[1]], color=hx("rose"), lw=1.2, ls=":")
    for tt in np.linspace(0, 1, 7):
        L = A + tt * (B - A)
        N = L / np.linalg.norm(L)
        ang = a0 + tt * (a1 - a0)
        S = np.array([math.cos(ang), math.sin(ang)])
        ax.plot([0, L[0]], [0, L[1]], color=hx("rose"), lw=1, alpha=0.6)
        ax.scatter(*L, s=28, color=hx("rose"), zorder=4)
        ax.scatter(*N, s=40, color=hx("amber"), zorder=5)
        ax.scatter(*S, s=110, facecolors="none", edgecolors=hx("green"), lw=1.8, zorder=6)
    ax.text(-1.42, -0.2, "● lerp: shrinks toward centre", color=hx("rose"), fontsize=12)
    ax.text(-1.42, -0.38, "● nlerp: unit length, uneven spacing", color=hx("amber"), fontsize=12)
    ax.text(0.28, -0.2, "○ slerp: even, along", color=hx("green"), fontsize=12)
    ax.text(0.28, -0.38, "   the circle", color=hx("green"), fontsize=12)
    ax.text(-1.42, 1.17, "Blending two directions (t = 0 … 1)", color=hx("text"), fontsize=13,
            weight="bold")

    ts = np.linspace(0, 1, 256)
    yellow, blue = np.array([1.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
    rgb_strip = np.array([yellow + x * (blue - yellow) for x in ts])
    la, lb = _to_oklab(yellow), _to_oklab(blue)
    ok_strip = np.array([_from_oklab(la + x * (lb - la)) for x in ts])
    for k, (strip, label) in enumerate(((rgb_strip, "RGB lerp"), (ok_strip, "OKLab lerp"))):
        sax = fig.add_axes([0.25, 0.165 - 0.13 * k, 0.72, 0.1])
        sax.imshow(strip[None, :, :], aspect="auto", extent=(0, 1, 0, 1))
        sax.axis("off")
        fig.text(0.03, 0.195 - 0.13 * k, label, color=hx("text"), fontsize=12, weight="bold")
    save(fig, "interpolation")


def fig_homogeneous():
    fig = new_fig(5.6, 3.3)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 6.6)
    ax.set_aspect("equal")
    ax.axis("off")
    cs, x0, y0 = 0.95, 0.35, 1.75

    def cell(cx, cy, txt, fill, tcol, edge=None):
        ax.add_patch(Rectangle((cx, cy), cs, cs, facecolor=fill, edgecolor=edge or hx("bg"),
                               lw=2 if edge else 1.2))
        ax.text(cx + cs / 2, cy + cs / 2, txt, ha="center", va="center", color=tcol,
                fontsize=13, family=MONO, weight="bold")

    for r in range(4):
        for c in range(4):
            cx, cy = x0 + c * cs, y0 + (3 - r) * cs
            if r < 3 and c < 3:
                cell(cx, cy, "", hx("cyan") + "40", hx("text"))
            elif r < 3:
                cell(cx, cy, "t" + "xyz"[r], hx("amber") + "55", hx("amber"))
            else:
                cell(cx, cy, "1" if c == 3 else "0", hx("panel"), hx("muted"))
    ax.text(x0 + 1.5 * cs, y0 + 2.5 * cs, "R · S", ha="center", va="center", color=hx("cyan"),
            fontsize=17, weight="bold")
    vx = x0 + 4 * cs + 0.55
    for r, lab in enumerate("xyzw"):
        cell(vx, y0 + (3 - r) * cs, lab, hx("panel"), hx("amber") if lab == "w" else hx("text"),
             edge=hx("amber") if lab == "w" else None)
    ax.text(vx + cs + 0.35, y0 + 2 * cs, "=", fontsize=22, color=hx("text"), va="center")
    rx = vx + cs + 1.05
    for r, lab in enumerate(["x′", "y′", "z′", "w"]):
        cell(rx, y0 + (3 - r) * cs, lab, hx("panel"), hx("green"))
    ax.text(x0, y0 + 4 * cs + 0.35, "4×4 affine matrix", color=hx("text"), fontsize=13,
            weight="bold")
    ax.text(rx + cs + 0.3, y0 + 3.2 * cs, "w = 1 point:", color=hx("green"), fontsize=12,
            weight="bold")
    ax.text(rx + cs + 0.3, y0 + 2.6 * cs, "gets + t", color=hx("green"), fontsize=12)
    ax.text(rx + cs + 0.3, y0 + 1.4 * cs, "w = 0 direction:", color=hx("violet"), fontsize=12,
            weight="bold")
    ax.text(rx + cs + 0.3, y0 + 0.8 * cs, "t × 0 vanishes", color=hx("violet"), fontsize=12)
    ax.text(x0, 0.75, "Translation = a shear along the extra w axis", color=hx("muted"),
            fontsize=12)
    save(fig, "homogeneous")


def fig_title_art():
    fig = new_fig(5.6, 5.6)
    ax = fig.add_axes([0, 0, 1, 1])
    grid(ax, -3.2, 3.2, -3.2, 3.2)
    th = math.radians(28)
    M = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]) @ np.array(
        [[1.25, 0.35], [0, 1.1]])
    for k in range(-6, 7):
        for d0, d1 in ((np.array([1, 0]), np.array([0, 1])), (np.array([0, 1]), np.array([1, 0]))):
            pts = np.array([M @ (si * d0 + k * d1) for si in (-8, 8)])
            ax.plot(pts[:, 0], pts[:, 1], color=hx("cyan"), lw=0.9, alpha=0.3)
    ax.set_xlim(-3.2, 3.2)
    ax.set_ylim(-3.2, 3.2)
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(t), np.sin(t), color=hx("muted"), lw=1.2, ls="--")
    arrow(ax, (0, 0), M[:, 0] * 1.6, hx("amber"), lw=3.2)
    arrow(ax, (0, 0), M[:, 1] * 1.6, hx("rose"), lw=3.2)
    arrow(ax, (0, 0), (math.cos(1.1), math.sin(1.1)), hx("green"), lw=2.6)
    ax.add_patch(Polygon([[0.9, -2.2], [2.6, -1.6], [1.4, -0.6]], closed=True,
                         facecolor=hx("violet") + "33", edgecolor=hx("violet"), lw=1.5))
    save(fig, "title_art")


FIGURES = {
    "points_vectors": fig_points_vectors, "movement": fig_movement,
    "vision_cone": fig_vision_cone, "cross_product": fig_cross_product,
    "basis_transforms": fig_basis_transforms, "trs_order": fig_trs_order, "gimbal": fig_gimbal,
    "interpolation": fig_interpolation, "homogeneous": fig_homogeneous, "title_art": fig_title_art,
}


# ----------------------------------------------------------------------------- pptx helpers
def add_box(slide, x, y, w, h, name, fill=None, line=None, rounded=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    if rounded:
        shape.adjustments[0] = 0.12
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def add_text(slide, x, y, w, h, name, paras, **kw):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    fill_text(shape.text_frame, paras, **kw)
    return shape


def has_rtl(text):
    return any(unicodedata.bidirectional(ch) in ('R', 'AL') for ch in text)


# Keep inline Latin identifiers, coordinates and equations in one logical LTR run.
# Spaces/punctuation outside these spans belong to the surrounding Persian prose.
_LATIN_TOKEN = r"[A-Za-z0-9\u00c0-\u02ff\u0300-\u036f\u0370-\u03ff+*/=.,()\[\]<>_⁰-⁹−–·×′‖√≥≤≈²³°½-]+"
_INLINE_LTR = re.compile(rf"{_LATIN_TOKEN}(?: +{_LATIN_TOKEN})*")


def bidi_spans(text, rtl):
    if not rtl:
        yield text, False
        return
    start = 0
    for m in _INLINE_LTR.finditer(text):
        if not any(ch.isalnum() for ch in m[0]):
            continue
        if start < m.start():
            yield text[start:m.start()], True
        yield m[0], False
        start = m.end()
    if start < len(text):
        yield text[start:], True


def paragraph_direction(p, text, align=PP_ALIGN.LEFT):
    rtl = RTL and has_rtl(text)
    p._p.get_or_add_pPr().set('rtl', '1' if rtl else '0')
    # Mirror start/end alignment, not centred text or the contents of an equation.
    p.alignment = ({PP_ALIGN.LEFT: PP_ALIGN.RIGHT, PP_ALIGN.RIGHT: PP_ALIGN.LEFT}.get(align, align)
                   if RTL else align)
    return rtl


def text_runs(p, text, family, rtl):
    for content, complex_script in bidi_spans(text, rtl):
        run = p.add_run()
        run.text = content  # logical Unicode order; no reversal or presentation-form glyphs
        run.font.name = BODY if complex_script else family
        pr = run._r.get_or_add_rPr()
        pr.set('lang', 'fa-IR' if complex_script else 'en-US')
        etree.SubElement(pr, qn('a:cs')).set('typeface', BODY)
        etree.SubElement(pr, qn('a:rtl')).set('val', '1' if complex_script else '0')
        yield run, complex_script


def set_notes(slide, text):
    tf = slide.notes_slide.notes_text_frame
    tf.clear()
    p = tf.paragraphs[0]
    rtl = paragraph_direction(p, text)
    for _ in text_runs(p, text, BODY, rtl):
        pass  # retain the notes master's size and colour


def set_bullet(paragraph, color="cyan", indent=0.32):
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marR" if pPr.get('rtl') == '1' else "marL", str(Inches(indent)))
    pPr.set("indent", str(-Inches(indent)))
    buClr = etree.SubElement(pPr, qn("a:buClr"))
    etree.SubElement(buClr, qn("a:srgbClr")).set("val", C[color])
    etree.SubElement(pPr, qn("a:buFont")).set("typeface", BODY)
    etree.SubElement(pPr, qn("a:buChar")).set("char", "▪")


def fill_text(tf, paras, *, size=18, color="text", font=None, bold=False, align=PP_ALIGN.LEFT,
              anchor=MSO_ANCHOR.TOP, inset=(0.08, 0.04, 0.08, 0.04), bullets=False,
              space_before=0, spacing=0):
    """paras: list of str, or of run lists [(text, {font/size/color/bold/spacing overrides})]."""
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    if RTL:
        inset = (inset[2], inset[1], inset[0], inset[3])
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (Inches(v) for v in inset)
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = [(para, {})] if isinstance(para, str) else para
        rtl = paragraph_direction(p, ''.join(text for text, _ in runs), align)
        if i and space_before:
            p.space_before = Pt(space_before)
        for text, ov in runs:
            for r, complex_script in text_runs(p, text, ov.get('font', font or BODY), rtl):
                f = r.font
                f.size = Pt(ov.get("size", size))
                f.bold = ov.get("bold", bold)
                f.color.rgb = rgb(ov.get("color", color))
                tracking = ov.get('spacing', spacing)
                if tracking and not complex_script:  # never letter-space joined Persian letters
                    r._r.get_or_add_rPr().set('spc', str(int(tracking * 100)))
        if bullets:
            set_bullet(p)


def fit_picture(slide, path, x, y, w, h, name):
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                   Inches(pw), Inches(ph))
    pic.name = name
    return pic


def formula_strip(slide, text, x=0.6, y=5.78, w=6.25, h=0.82, size=15):
    box = add_box(slide, x, y, w, h, "formula_strip", fill="panel", line="border", rounded=True)
    fill_text(box.text_frame, [text], size=size, color="cyan", font=MONO, bold=True,
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, inset=(0.15, 0.05, 0.15, 0.05))
    return box


def source_line(s):
    return ('منابع: ' if PERSIAN else 'Sources: ') + s['refs']


def chrome(prs, s, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb("bg")
    add_box(slide, 0.6, 0.5, 0.07, 1.0, "deco_accent", fill="cyan")
    add_text(slide, 0.85, 0.42, 10.5, 0.36, "kicker", [s["kicker"]], size=12, color="cyan",
             bold=True, spacing=1.5)
    add_text(slide, 0.85, 0.78, 11.9, 0.75, "title", [s["title"]], size=25 if RTL else 30, bold=True,
             anchor=MSO_ANCHOR.MIDDLE)
    add_box(slide, 0.6, 6.83, 12.13, 0.015, "deco_rule", fill="border")
    add_text(slide, 0.6, 6.89, 10.6, 0.33, "refs", [source_line(s)], size=11,
             color="muted")
    add_text(slide, 11.43, 6.89, 1.3, 0.33, "slide_no", [f"{s['num']:02d} / {total:02d}"],
             size=11, color="muted", align=PP_ALIGN.RIGHT)
    set_notes(slide, s['notes'])
    return slide


def two_column(slide, s, right_h=4.85):
    add_text(slide, 0.6, 1.8, 6.25, 3.85, "bullets", s["bullets"], size=17 if RTL else 19,
             bullets=True, space_before=8 if RTL else 11)
    formula_strip(slide, s["formula"])
    return (7.15, 1.75, 5.6, right_h)


def row_list(slide, items, badge_texts, badge_color, y0=1.8, h=0.66, gap=0.14, split=False):
    for i, item in enumerate(items):
        y = y0 + i * (h + gap)
        badge = add_box(slide, 0.6, y, 0.75, h, f"badge_{i}", fill="panel2", line=badge_color,
                        rounded=True)
        fill_text(badge.text_frame, [badge_texts[i]], size=15, color=badge_color, font=MONO,
                  bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                  inset=(0.02, 0.02, 0.02, 0.02))
        if split:
            main, fix = (part.strip() for part in item.split("|"))
            a = add_box(slide, 1.45, y, 6.05, h, f"row_main_{i}", fill="panel")
            fill_text(a.text_frame, [main], size=17, bold=True, anchor=MSO_ANCHOR.MIDDLE,
                      inset=(0.18, 0.04, 0.12, 0.04))
            b = add_box(slide, 7.6, y, 5.13, h, f"row_fix_{i}", fill="panel2")
            fill_text(b.text_frame, [[('راه‌حل: ' if PERSIAN else 'Fix  ', {"color": "amber", "bold": True}), (fix, {})]],
                      size=15, color="muted", anchor=MSO_ANCHOR.MIDDLE,
                      inset=(0.18, 0.04, 0.12, 0.04))
        else:
            a = add_box(slide, 1.45, y, 11.28, h, f"row_main_{i}", fill="panel")
            fill_text(a.text_frame, [item], size=19, anchor=MSO_ANCHOR.MIDDLE,
                      inset=(0.22, 0.04, 0.12, 0.04))


# ----------------------------------------------------------------------------- slides
def build_title(prs, s):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb("bg")
    add_box(slide, 0.8, 1.3, 1.3, 0.07, "deco_accent", fill="cyan")
    add_text(slide, 0.8, 1.55, 6.4, 0.4, "kicker", [s["kicker"]], size=13, color="cyan",
             bold=True, spacing=1.5)
    add_text(slide, 0.8, 2.0, 6.4, 1.95, "title", [s["title"]], size=46, bold=True,
             anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, 0.8, 4.05, 6.4, 0.9, "subtitle", s["bullets"], size=22, color="muted")
    add_text(slide, 0.8, 5.05, 6.4, 0.85, "topics", [s["formula"]], size=15, color="cyan",
             bold=True)
    add_text(slide, 0.8, 6.45, 6.4, 0.62, "refs",
             [source_line(s), 'Lnn = شمارهٔ درس   ·   Q x-y = پاسخ‌نامهٔ تمرین' if PERSIAN else
              'Lnn = course lesson   ·   Q x-y = homework answer sheet'],
             size=11, color="muted")
    fit_picture(slide, FIG_DIR / "title_art.png", 7.4, 0.95, 5.5, 5.6, "title_art")
    set_notes(slide, s['notes'])


def build_pipeline(slide, s):
    x, y, w, _ = two_column(slide, s)
    fit_picture(slide, FIG_DIR / "homogeneous.png", x, y, w, 3.3, "fig_homogeneous")
    labels = ["Local\nspace", "World\nspace", "Camera\nspace", "Clip\nspace"]
    mats = ["× Model", "× View", "× Projection"]
    if PERSIAN:
        labels = ['فضای\nمحلی', 'فضای\nجهان', 'فضای\nدوربین', 'فضای\nبرش']
        mats = ['× مدل', '× دید', '× فرافکنی']
    bw, by = 1.13, 5.2
    gap = (w - 4 * bw) / 3
    for i, lab in enumerate(labels):
        bx = x + i * (bw + gap)
        box = add_box(slide, bx, by, bw, 0.74, f"space_{i}", fill="panel",
                      line="green" if i == 3 else "cyan", rounded=True)
        fill_text(box.text_frame, lab.split("\n"), size=13, bold=True, align=PP_ALIGN.CENTER,
                  anchor=MSO_ANCHOR.MIDDLE, inset=(0.03, 0.02, 0.03, 0.02))
        if i < 3:
            cx = bx + bw + gap / 2
            arrow_type = MSO_SHAPE.LEFT_ARROW if RTL else MSO_SHAPE.RIGHT_ARROW
            arr = slide.shapes.add_shape(arrow_type, Inches(cx - 0.13),
                                         Inches(by + 0.25), Inches(0.26), Inches(0.24))
            arr.name = f"arrow_{i}"
            arr.fill.solid()
            arr.fill.fore_color.rgb = rgb("amber")
            arr.line.fill.background()
            add_text(slide, cx - 0.62, by + 0.8, 1.24, 0.32, f"matlabel_{i}", [mats[i]], size=11,
                     color="amber", font=MONO, bold=True, align=PP_ALIGN.CENTER,
                     inset=(0.01, 0.02, 0.01, 0.02))


def build_quaternion(slide, s):
    x, y, w, h = two_column(slide, s)
    cards = [("COMPOSE  q1 · q2", ["w = w1·w2 − v1·v2", "v = w1·v2 + w2·v1 + v1 × v2"]),
             ("ROTATE A VECTOR", ["v′ = q · (x, y, z, 0) · q⁻¹"]),
             ("BLEND  (SLERP)", ["slerp(q1, q2, t) = (q2·q1⁻¹)^t · q1"]),
             ("IDENTITY · INVERSE", ["(0, 0, 0, 1)    q⁻¹ = (−x, −y, −z, w)"])]
    if PERSIAN:
        labels = ['ترکیب دوران‌ها: q1 · q2', 'چرخاندن بردار', 'درون‌یابی (SLERP)', 'عضو همانی و وارون']
        cards = [(label, lines) for label, (_, lines) in zip(labels, cards)]
    ch = 1.06
    gap = (h - 4 * ch) / 3
    for i, (label, lines) in enumerate(cards):
        box = add_box(slide, x, y + i * (ch + gap), w, ch, f"qcard_{i}", fill="panel",
                      line="border", rounded=True)
        paras = [[(label, {"size": 11, "color": "amber", "bold": True, "font": BODY,
                           "spacing": 1.2})]]
        paras += [[(ln, {})] for ln in lines]
        fill_text(box.text_frame, paras, size=14, color="text", font=MONO, bold=True,
                  anchor=MSO_ANCHOR.MIDDLE, inset=(0.22, 0.05, 0.15, 0.05), space_before=3)


def build_workflow(slide, s):
    rows = [b.split("|") for b in s["bullets"]]
    frame = slide.shapes.add_table(len(rows) + 1, 3, Inches(0.6), Inches(1.8), Inches(12.13),
                                   Inches(0.6 * (len(rows) + 1)))
    frame.name = "workflow_table"
    tbl = frame.table
    frame._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId")).text = NO_STYLE_NO_GRID
    tbl.horz_banding = False
    if RTL:
        tbl._tbl.tblPr.set('rtl', '1')  # first logical column is rightmost; don't reverse the data
    for j, wdt in enumerate((4.0, 3.0, 5.13)):
        tbl.columns[j].width = Inches(wdt)
    for i in range(len(rows) + 1):
        tbl.rows[i].height = Inches(0.6)
    header = (['کاربرد', 'نمایش مناسب', 'دلیل انتخاب'] if PERSIAN else
              ['When you need…', 'Use', 'Why (from the course)'])
    for i, row in enumerate([header] + rows):
        for j, txt in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb("panel" if i == 0 or i % 2 else "panel2")
            cell.margin_left, cell.margin_right = Inches(0.18), Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            color = "cyan" if i == 0 else ("amber" if j == 1 else ("text" if j == 0 else "muted"))
            fill_text(cell.text_frame, [txt.strip()], size=13 if i == 0 else 16, color=color,
                      bold=i == 0 or j == 1, anchor=MSO_ANCHOR.MIDDLE,
                      inset=(0.18, 0.03, 0.12, 0.03), spacing=1.2 if i == 0 else 0)
    formula_strip(slide, s["formula"], x=0.6, y=6.0, w=12.13, h=0.68, size=15)


def build_deck(slides: list[dict]) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    total = len(slides)
    for s in slides:
        v = s["visual"]
        if v == "native:title":
            build_title(prs, s)
            continue
        slide = chrome(prs, s, total)
        if v == "native:pipeline":
            build_pipeline(slide, s)
        elif v == "native:quaternion":
            build_quaternion(slide, s)
        elif v == "native:workflow":
            build_workflow(slide, s)
        elif v == "native:pitfalls":
            row_list(slide, s["bullets"], [f"{i + 1:02d}" for i in range(len(s["bullets"]))],
                     "rose", split=True)
            formula_strip(slide, s["formula"], x=0.6, y=5.95, w=12.13, h=0.7)
        elif v == "native:summary":
            row_list(slide, s["bullets"], ["P→V", "· ×", "TRS", "w", "q"], "cyan")
            formula_strip(slide, s["formula"], x=0.6, y=5.95, w=12.13, h=0.7, size=16)
        else:
            area = two_column(slide, s)
            fit_picture(slide, FIG_DIR / f"{v}.png", *area, f"fig_{v}")
    if RTL:
        prs._element.set('rtl', '1')
        # Mirror placement, not geometry: plot axes, raster labels, and maths stay intact.
        for slide in prs.slides:
            for shape in slide.shapes:
                shape.left = prs.slide_width - shape.left - shape.width
    prs.save(OUT)


# ----------------------------------------------------------------------------- verification
_font_cache: dict = {}
_cmaps: dict = {}


def font_for(name: str, bold: bool, size_pt: float):
    key = (name, bool(bold), size_pt)
    if key not in _font_cache:
        path = FONTS[(name, bool(bold))]
        _font_cache[key] = ImageFont.truetype(str(path), size=max(1, round(size_pt * 10)))
    return _font_cache[key]


def missing_glyphs(name: str, bold: bool, text: str) -> set[str]:
    key = (name, bool(bold))
    if key not in _cmaps:
        _cmaps[key] = set(TTFont(str(FONTS[key]))["cmap"].getBestCmap())
    return {ch for ch in text if not ch.isspace() and unicodedata.category(ch) != 'Cf'
            and ord(ch) not in _cmaps[key]}


def paragraph_height(p, width_pt: float, issues: list, where: str) -> float:
    runs = [r for r in p.runs if r.text]
    if not runs:
        return 0.0
    size = max(r.font.size.pt for r in runs)
    pPr = p._p.pPr
    indent = (sum(Emu(int(pPr.get(side, 0))).pt for side in ('marL', 'marR'))
              if pPr is not None else 0.0)
    if pPr is not None and pPr.find(qn("a:buChar")) is not None:
        miss = missing_glyphs(runs[0].font.name, False, pPr.find(qn("a:buChar")).get("char"))
        if miss:
            issues.append(f"{where}: bullet glyph missing {miss}")
    avail = width_pt - indent
    words = []  # word-wrap simulation with real font metrics (measured at 10x, scaled back)
    for r in runs:
        miss = missing_glyphs(r.font.name, r.font.bold, r.text)
        if miss:
            issues.append(f"{where}: glyphs {miss} missing in {r.font.name}")
        f = font_for(r.font.name, r.font.bold, r.font.size.pt)
        for tok in re.split(r"(\s+)", r.text):
            if tok:
                words.append((tok, f.getlength(tok) / 10))
    lines, cur = 1, 0.0
    for tok, wdt in words:
        if tok.isspace():
            cur += wdt
            continue
        if cur and cur + wdt > avail:
            lines += 1
            cur = wdt
        else:
            cur += wdt
        if wdt > avail:
            issues.append(f"{where}: word '{tok}' wider than box")
    before = p.space_before.pt if p.space_before is not None else 0.0
    return lines * size * 1.2 + before


def check_text_frame(tf, w_emu, h_emu, issues, where):
    width_pt = Emu(w_emu - tf.margin_left - tf.margin_right).pt
    height_pt = Emu(h_emu - tf.margin_top - tf.margin_bottom).pt
    need = sum(paragraph_height(p, width_pt, issues, where) for p in tf.paragraphs)
    if need > height_pt + 0.5:
        issues.append(f"{where}: text needs {need:.0f}pt, box has {height_pt:.0f}pt")
    return need, height_pt


def verify(path: Path, expected: list[dict]) -> bool:
    prs = Presentation(str(path))
    issues: list[str] = []
    W, H = prs.slide_width, prs.slide_height
    n = len(prs.slides)
    print(f"\nVERIFY {path.name}: {n} slides, {Emu(W).inches:.3f}x{Emu(H).inches:.3f} in "
          f"(16:9 = {abs(W / H - 16 / 9) < 0.01})")
    if not 12 <= n <= 14:
        issues.append(f"slide count {n} not in 12-14")
    if n != len(expected):
        issues.append(f"slide count {n} != outline {len(expected)}")
    missing = sorted({name for name in (BODY, MONO) for bold in (False, True)
                      if (name, bold) not in FONTS})
    measure = not missing
    if missing:
        print(f"  WARNING: fonts not found ({', '.join(missing)}); skipping text-fit and glyph "
              "checks. Supply --font-dir or select installed families to enable these checks.")
    margin = Inches(0.25)
    for i, slide in enumerate(prs.slides, 1):
        shapes = list(slide.shapes)
        tight = 0.0
        for sh in shapes:
            where = f"slide {i} [{sh.name}]"
            if sh.left < margin or sh.top < margin or sh.left + sh.width > W - margin \
                    or sh.top + sh.height > H - margin:
                issues.append(f"{where}: outside safe area")
            if measure and sh.has_text_frame and sh.text_frame.text.strip():
                need, have = check_text_frame(sh.text_frame, sh.width, sh.height, issues, where)
                tight = max(tight, need / have if have else 0)
            if measure and sh.has_table:
                tbl = sh.table
                for r, row in enumerate(tbl.rows):
                    for c, cell in enumerate(row.cells):
                        need, have = check_text_frame(cell.text_frame, tbl.columns[c].width,
                                                      row.height, issues, f"{where} cell {r},{c}")
                        tight = max(tight, need / have if have else 0)
        for a, b in combinations(shapes, 2):
            ox = min(a.left + a.width, b.left + b.width) - max(a.left, b.left)
            oy = min(a.top + a.height, b.top + b.height) - max(a.top, b.top)
            if ox > 0 and oy > 0:
                issues.append(f"slide {i}: [{a.name}] overlaps [{b.name}]")
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        words = len(notes.split())
        if not 100 <= words <= 130:
            issues.append(f"slide {i}: speaker notes {words} words")
        title = next((s.text_frame.text for s in shapes if s.name == "title"), "?")
        print(f"  {i:2d}. {title[:52]:52s} shapes={len(shapes):2d} notes={words:3d}w "
              f"max_text_fill={tight:4.0%}")
    total_words = sum(len(s.notes_slide.notes_text_frame.text.split()) for s in prs.slides)
    print(f"  speaker notes total: {total_words} words = {total_words / 130:.1f} min at 130 wpm")
    for msg in issues:
        print("  ISSUE:", msg)
    print("  RESULT:", "PASS" if not issues else f"FAIL ({len(issues)} issues)")
    return not issues


def main() -> int:
    global RTL, PERSIAN, BODY, MONO, FONTS, OUT
    ap = argparse.ArgumentParser(description='Build and verify the linear algebra PowerPoint deck.')
    ap.add_argument('--outline', type=Path, default=OUTLINE, help='Markdown outline (default: notes/slide_outline.md)')
    ap.add_argument('--output', type=Path, default=OUT, help='destination .pptx')
    ap.add_argument('--direction', choices=('auto', 'rtl', 'ltr'), default='auto',
                    help='layout and reading direction (default: auto, from slide titles)')
    ap.add_argument('--body-font', help='font family for prose, titles, notes and complex script')
    ap.add_argument('--mono-font', help='font family for equations and code')
    ap.add_argument('--font-dir', type=Path, default=os.getenv('LA_FONT_DIR'),
                    help='directory of additional fonts (alternatively set LA_FONT_DIR)')
    args = ap.parse_args()
    slides = parse_outline(args.outline)
    PERSIAN = any(has_rtl(s['title']) for s in slides)
    RTL = PERSIAN if args.direction == 'auto' else args.direction == 'rtl'
    BODY = args.body_font or ('DejaVu Sans' if RTL else 'Calibri')
    MONO = args.mono_font or ('DejaVu Sans Mono' if RTL else 'Consolas')
    try:
        FONTS = find_fonts((BODY, MONO), args.font_dir)
    except ValueError as exc:
        ap.error(str(exc))
    for name in (args.body_font, args.mono_font):
        if name and (name, False) not in FONTS:
            ap.error(f'Font family {name!r} not found; install it or supply --font-dir.')
    OUT = args.output.resolve()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print(f"Building {'RTL' if RTL else 'LTR'}: body={BODY}, formulas={MONO}")
    FIG_DIR.mkdir(exist_ok=True)
    setup_matplotlib()
    needed = {s["visual"] for s in slides if not s["visual"].startswith("native:")}
    needed |= {"homogeneous", "title_art"}
    for name in sorted(needed):
        FIGURES[name]()
    print(f"rendered {len(needed)} figures -> {FIG_DIR.relative_to(ROOT)}/")
    build_deck(slides)
    print(f"saved {OUT}")
    return 0 if verify(OUT, slides) else 1


if __name__ == "__main__":
    sys.exit(main())
