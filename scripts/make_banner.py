"""Draw the README banner: docs/figures/banner_light.svg and banner_dark.svg (python3 scripts/make_banner.py; needs matplotlib).

The wordmark is converted to outlines (DejaVu Sans Bold, shipped with matplotlib), so the SVGs need no font and no
external resource and look the same everywhere. The mark is a test cube seen from above, its faces showing aggregate.
"""
import os
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "figures")
THEMES = {
    "light": dict(text="#1f2328", accent="#2f6fb3", top="#d8dce0", left="#b3b9c0", right="#959ca5", stone="#7d858e"),
    "dark": dict(text="#e6edf3", accent="#6cb0f5", top="#7d8590", left="#5f6873", right="#4b535d", stone="#a7b0ba"),
}
W, H = 760, 150
FONT = FontProperties(family="DejaVu Sans", weight="bold")


def path_d(tp, x0, y0):
    """SVG path data of a matplotlib TextPath placed with its baseline at (x0, y0) (SVG y axis points down)."""
    out, i = [], 0
    verts, codes = tp.vertices, tp.codes
    while i < len(codes):
        c = codes[i]
        if c == Path.MOVETO:
            out.append(f"M{x0 + verts[i][0]:.2f} {y0 - verts[i][1]:.2f}"); i += 1
        elif c == Path.LINETO:
            out.append(f"L{x0 + verts[i][0]:.2f} {y0 - verts[i][1]:.2f}"); i += 1
        elif c == Path.CURVE3:
            (a, b), (e, f) = verts[i], verts[i + 1]
            out.append(f"Q{x0 + a:.2f} {y0 - b:.2f} {x0 + e:.2f} {y0 - f:.2f}"); i += 2
        elif c == Path.CURVE4:
            (a, b), (e, f), (g, h) = verts[i], verts[i + 1], verts[i + 2]
            out.append(f"C{x0 + a:.2f} {y0 - b:.2f} {x0 + e:.2f} {y0 - f:.2f} {x0 + g:.2f} {y0 - h:.2f}"); i += 3
        elif c == Path.CLOSEPOLY:
            out.append("Z"); i += 1
        else:
            i += 1
    return "".join(out)


def cube(t, cx, cy, s):
    """Isometric cube centred at (cx, cy) with edge s, and a few aggregate particles on its two side faces."""
    dx, dy = s * 0.866, s * 0.5
    T, L, R, B = (cx, cy - s), (cx - dx, cy - s + dy), (cx + dx, cy - s + dy), (cx, cy - s + 2 * dy)   # top face corners
    L2, R2, B2 = (L[0], L[1] + s), (R[0], R[1] + s), (B[0], B[1] + s)                                 # bottom corners
    poly = lambda pts, fill: f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}"/>'
    def on(p0, p1, p3, u, v):           # point at (u, v) of the parallelogram p0-p1-(p1+p3-p0)-p3
        return p0[0] + u * (p1[0] - p0[0]) + v * (p3[0] - p0[0]), p0[1] + u * (p1[1] - p0[1]) + v * (p3[1] - p0[1])
    stones = [(L, B, L2, u, v, r) for u, v, r in [(0.22, 0.28, 0.075), (0.6, 0.5, 0.095), (0.3, 0.75, 0.055), (0.78, 0.18, 0.04),
                                                   (0.8, 0.82, 0.045), (0.12, 0.55, 0.03)]] + \
             [(B, R, B2, u, v, r) for u, v, r in [(0.32, 0.36, 0.085), (0.72, 0.25, 0.05), (0.58, 0.72, 0.07), (0.18, 0.84, 0.04),
                                                   (0.86, 0.6, 0.035), (0.42, 0.08, 0.03)]]
    dots = "".join('<circle cx="{:.1f}" cy="{:.1f}" r="{:.1f}" fill="{}"/>'.format(*on(p0, p1, p3, u, v), r * s, t["stone"])
                   for p0, p1, p3, u, v, r in stones)
    return poly([T, R, B, L], t["top"]) + poly([L, B, B2, L2], t["left"]) + poly([B, R, R2, B2], t["right"]) + dots


def banner(name, t):
    size, base = 64, 98
    a = TextPath((0, 0), "Concrete", size=size, prop=FONT)
    b = TextPath((0, 0), "Bench", size=size, prop=FONT)
    x0 = 150
    xb = x0 + a.get_extents().x1 + 2
    width = xb + b.get_extents().x1
    pad = (W - width - 30) / 2
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-labelledby="t"><title id="t">ConcreteBench</title>'
           f'<g transform="translate({pad - 30:.1f} 0)">{cube(t, 92, 72, 44)}'
           f'<path d="{path_d(a, x0, base)}" fill="{t["text"]}"/><path d="{path_d(b, xb, base)}" fill="{t["accent"]}"/></g></svg>\n')
    with open(os.path.join(OUT, f"banner_{name}.svg"), "w") as f:
        f.write(svg)


if __name__ == "__main__":
    for k, v in THEMES.items():
        banner(k, v)
