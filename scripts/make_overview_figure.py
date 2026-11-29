"""Draw the overview figure of README.md from the files in data/ (light and dark variants, PNG).

    python3 scripts/make_overview_figure.py              # writes docs/figures/overview_light.png and overview_dark.png
    python3 scripts/make_overview_figure.py --out DIR    # writes them to DIR instead

Needs matplotlib (not a dependency of the loader) and Pillow (installed with matplotlib). Every number is computed from data/ with the loader; the points are
drawn in a fixed order and nothing is random, so the output is byte-identical between runs for a given matplotlib.
"""
import io, os, sys, argparse
import numpy as np
from PIL import Image                               # installed with matplotlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import concretebench as cb

THEMES = {
    "light": dict(bg="#ffffff", fg="#1f2328", muted="#59636e", faint="#d8dee4", card="#f6f8fa", accent="#2f6fb3", normal_text="#6e7781",
                  fam={"normal": "#9aa5b1", "UHPC": "#2f6fb3", "recycled": "#1f9e89", "mortar": "#d4882b", "fiber": "#8a63c9",
                       "HPC": "#c9485b", "other": "#b8bfc7", "geopolymer": "#7a8f3a", "foam": "#d0d7de"},
                  tier={"core_ccby": "#2f6fb3", "ext_ccbync": "#d4882b", "map_only": "#b8bfc7"}),
    "dark": dict(bg="#0d1117", fg="#e6edf3", muted="#9198a1", faint="#30363d", card="#161b22", accent="#6cb0f5", normal_text="#aab4bf",
                 fam={"normal": "#7d8a99", "UHPC": "#6cb0f5", "recycled": "#3fc1a8", "mortar": "#f0a94a", "fiber": "#b08ee8",
                      "HPC": "#f0717f", "other": "#4f5862", "geopolymer": "#a3b85a", "foam": "#3d444d"},
                 tier={"core_ccby": "#6cb0f5", "ext_ccbync": "#f0a94a", "map_only": "#4f5862"}),
}
NAME = {"normal": "normal", "UHPC": "UHPC", "recycled": "recycled aggregate", "mortar": "mortar", "fiber": "fibre-reinforced",
        "HPC": "HPC", "other": "other", "geopolymer": "geopolymer", "foam": "foamed"}
DRAW_ORDER = ["normal", "other", "recycled", "mortar", "fiber", "HPC", "UHPC"]     # most numerous first, UHPC on top
WB_RANGE = (0.1, 1.0)


def numbers():
    R = cb.load_rows(include_withheld=True)
    r1 = R[R.representative_rank.eq(1)]
    reps = R[R.is_representative]
    n = dict(rows=len(R), tests=int(R.obs_cluster.nunique()), deposits=int(R.deposit_id.nunique()),
             sources=int(r1.paper_level_source.nunique()), traced=int(r1.paper_id_cluster.notna().sum()))
    n["copies"] = n["rows"] - n["tests"]
    fam = reps.material_family.value_counts()
    tier = R.license_class.value_counts()
    tier_dep = R.groupby("license_class").deposit_id.nunique()
    T = cb.load_tests()
    P = T[T.wb.notna() & T.fc_MPa.notna()]
    n["default_tests"], n["plotted_with_wb"] = len(T), len(P)
    n["geopolymer_default"] = int(T.material_family.eq("geopolymer").sum())
    inside = P.wb.between(*WB_RANGE)
    n["outside_range"] = int((~inside).sum())
    P = P[inside].sort_values(["material_family", "record_id"])
    return n, fam, tier, tier_dep, P


def card(fig, x, y, w, h, t):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.018", transform=fig.transFigure,
                                      facecolor=t["card"], edgecolor=t["faint"], linewidth=1.0, zorder=0))


def peak(q):
    """Centre of the densest 0.05 x 10 MPa cell of a family's points (where its label points to)."""
    H, xe, ye = np.histogram2d(q.wb, q.fc_MPa, bins=[np.arange(0.1, 1.0001, 0.05), np.arange(0, 261, 10)])
    i, j = np.unravel_index(H.argmax(), H.shape)
    return (xe[i] + xe[i + 1]) / 2, (ye[j] + ye[j + 1]) / 2


# label position (w/b, MPa) of each family; None: the label sits next to its points without a line
LABELS = {"UHPC": ((0.24, 204), None), "HPC": ((0.255, 140), "line"), "fiber": ((0.37, 118), "line"),
          "normal": ((0.585, 96), "line"), "recycled": ((0.68, 70), "line"), "mortar": ((0.80, 40), None)}


def legend(ax, items, y, t, size=11.5, gap_px=30, line=0.1):
    """Coloured squares with labels, left to right in axes coordinates, spaced by the measured width of each label and
    wrapped to a new line (`line` lower) when the next one would not fit. Returns the y of the last line."""
    fig = ax.figure; r = fig.canvas.get_renderer()
    ax_w = ax.get_window_extent(r).width
    x = 0.0
    for color, text in items:
        tx = ax.text(x + 0.03, y, text, color=t["fg"], fontsize=size, va="center")
        wt = 0.03 + tx.get_window_extent(r).width / ax_w
        if x > 0 and x + wt > 1.0:
            x, y = 0.0, y - line
            tx.set_position((x + 0.03, y))
        ax.add_patch(FancyBboxPatch((x, y - 0.028), 0.02, 0.056, boxstyle="round,pad=0,rounding_size=0.005", color=color, lw=0))
        x += wt + gap_px / ax_w
    return y


def draw(theme, n, fam, tier, tier_dep, P, out):
    t = THEMES[theme]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "svg.hashsalt": "concretebench"})
    fig = plt.figure(figsize=(12, 7.4), dpi=200)
    fig.patch.set_facecolor(t["bg"])

    # ---------------------------------------------------------------- stat cards
    stats = [(f"{n['rows']:,}", "records", "reported strength values"),
             (f"{n['tests']:,}", "independent tests", "copies linked, counted once"),
             (f"{n['deposits']}", "public deposits", "every row traced to its file"),
             (f"≥ {n['sources']:,}", "paper-level sources", "articles and datasets")]
    x0, gap, h, y = 0.03, 0.016, 0.155, 0.815
    w = (0.94 - 3 * gap) / 4
    for i, (num, label, sub) in enumerate(stats):
        x = x0 + i * (w + gap)
        card(fig, x, y, w, h, t)
        fig.text(x + 0.02, y + h * 0.66, num, color=t["accent"] if i == 1 else t["fg"], fontsize=26, fontweight="bold", va="center")
        fig.text(x + 0.02, y + h * 0.33, label, color=t["fg"], fontsize=13, va="center")
        fig.text(x + 0.02, y + h * 0.14, sub, color=t["muted"], fontsize=11, va="center")

    # ---------------------------------------------------------------- strength against w/b, every test with both
    ax = fig.add_axes([0.075, 0.14, 0.49, 0.565])
    ax.set_facecolor(t["bg"])
    for f in DRAW_ORDER:
        q = P[P.material_family.eq(f)]
        big = f in ("HPC", "fiber")
        ax.scatter(q.wb, q.fc_MPa, s=5.0 if big else 3.4, color=t["fam"][f], alpha=0.34 if f in ("normal", "other") else 0.62,
                   linewidths=0, rasterized=True)
    ax.set_xlim(*WB_RANGE); ax.set_ylim(0, 260)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]: ax.spines[s].set_color(t["faint"])
    ax.tick_params(colors=t["muted"], labelsize=11.5, length=0, pad=6)
    ax.set_xticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]); ax.set_yticks([0, 50, 100, 150, 200, 250])
    ax.set_xlabel("water / binder", color=t["muted"], fontsize=12, labelpad=6)
    ax.set_ylabel("compressive strength (MPa)", color=t["muted"], fontsize=12, labelpad=6)
    for f, ((lx, ly), style) in LABELS.items():
        q = P[P.material_family.eq(f)]
        if style == "line":
            px, py = peak(q)
            ax.plot([px, lx], [py, ly - 8], color=t["normal_text"] if f == "normal" else t["fam"][f], lw=1.2, alpha=0.95,
                solid_capstyle="round")
        ax.text(lx, ly, NAME[f], color=t["normal_text"] if f == "normal" else t["fam"][f], fontsize=13.5, fontweight="bold",
                va="bottom", ha="left")
        ax.text(lx, ly - 2, f"{len(q):,} tests", color=t["muted"], fontsize=11.5, va="top", ha="left")
    ax.set_title(f"{len(P):,} independent tests: strength against w/b", color=t["fg"], fontsize=14, fontweight="bold",
                 loc="left", pad=12)

    # ---------------------------------------------------------------- rows -> independent tests -> traced to a paper
    ax = fig.add_axes([0.615, 0.455, 0.365, 0.27]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.text(0, 1.0, "From rows to independent tests", color=t["fg"], fontsize=14, fontweight="bold", va="top")
    steps = [(n["rows"], "rows as reported", t["fam"]["normal"]), (n["tests"], "independent tests", t["accent"]),
             (n["traced"], "traced to a paper", t["fam"]["recycled"])]
    ys, bh, W = [0.66, 0.39, 0.12], 0.10, 0.60
    for (v0, _, _), (v1, _, _), y0, y1 in zip(steps[:-1], steps[1:], ys[:-1], ys[1:]):
        ax.add_patch(Polygon([(0, y0 - bh / 2), (W * v0 / n["rows"], y0 - bh / 2), (W * v1 / n["rows"], y1 + bh / 2),
                              (0, y1 + bh / 2)], closed=True, color=t["faint"], alpha=0.5, lw=0))
    for (v, lab, c), yy in zip(steps, ys):
        ax.add_patch(FancyBboxPatch((0, yy - bh / 2), W * v / n["rows"], bh, boxstyle="round,pad=0,rounding_size=0.02", color=c, lw=0))
        num = ax.text(0, yy + bh / 2 + 0.03, f"{v:,}", color=t["fg"], fontsize=14, fontweight="bold", va="bottom")
        r = fig.canvas.get_renderer()
        ax.text(num.get_window_extent(r).width / ax.get_window_extent(r).width + 0.025, yy + bh / 2 + 0.03, lab,
                color=t["muted"], fontsize=12, va="bottom")
    ax.text(W + 0.04, (ys[0] + ys[1]) / 2, f"{n['copies']:,} copies\nlinked, not deleted", color=t["muted"], fontsize=11.5,
            va="center", linespacing=1.3)
    ax.text(W + 0.04, (ys[1] + ys[2]) / 2, f"{n['traced'] / n['tests']:.1%} of the\nindependent tests", color=t["muted"],
            fontsize=11.5, va="center", linespacing=1.3)

    # ---------------------------------------------------------------- composition: material family, licence tier
    ax = fig.add_axes([0.615, 0.085, 0.365, 0.33]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    order = ["normal", "UHPC", "geopolymer", "recycled", "mortar", "fiber", "other", "HPC", "foam"]
    short = {"fiber": "fibre", "foam": "foamed"}
    total = sum(int(fam.get(k, 0)) for k in order)
    ax.text(0, 1.0, f"Tests by material ({total:,} with values)", color=t["fg"], fontsize=14, fontweight="bold", va="top")
    x, yb = 0, 0.83
    for k in order:
        wv = fam.get(k, 0) / total
        ax.add_patch(plt.Rectangle((x, yb), wv, 0.06, color=t["fam"][k], lw=0)); x += wv
    yl = legend(ax, [(t["fam"][k], f"{short.get(k, k)} {int(fam.get(k, 0)):,}") for k in order], yb - 0.075, t,
                size=11.5, gap_px=22, line=0.085)
    yt = yl - 0.09
    ax.text(0, yt, "Rows by source licence", color=t["fg"], fontsize=14, fontweight="bold", va="top")
    tiers = [("core_ccby", "CC BY / MIT"), ("ext_ccbync", "CC BY-NC"), ("map_only", "lineage only")]
    x, yb = 0, yt - 0.165
    for k, _ in tiers:
        wv = tier.get(k, 0) / n["rows"]
        ax.add_patch(plt.Rectangle((x, yb), wv, 0.06, color=t["tier"][k], lw=0)); x += wv
    yl = legend(ax, [(t["tier"][k], f"{lab} {int(tier.get(k, 0)):,}") for k, lab in tiers], yb - 0.075, t,
                size=11.5, gap_px=22, line=0.085)
    assert yl > 0.02, "composition panel overflows"

    fig.text(0.03, 0.038, f"Points: the {len(P):,} tests returned by load_tests() with both w/b and strength "
             f"({n['outside_range']} more lie outside w/b {WB_RANGE[0]}–{WB_RANGE[1]}).", color=t["muted"], fontsize=11.5)
    fig.text(0.03, 0.014, f"Geopolymers ({n['geopolymer_default']:,} tests) have no w/b and are not plotted. Raw values as "
             "released; no curve is fitted.", color=t["muted"], fontsize=11.5)
    p = os.path.join(out, f"overview_{theme}.png")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, facecolor=t["bg"])
    plt.close(fig)
    # 256-colour palette without dithering: the same picture at a third of the size; deterministic
    Image.open(buf).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(p, optimize=True)
    return p


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(ROOT, "docs", "figures"))
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    data = numbers()
    for theme in THEMES:
        print(draw(theme, *data, a.out))


if __name__ == "__main__":
    main()
