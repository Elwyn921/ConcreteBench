"""Draw the overview figure of README.md from the files in data/ (light and dark variants, PNG).

    python3 scripts/make_overview_figure.py              # writes docs/figures/overview_light.png and overview_dark.png
    python3 scripts/make_overview_figure.py --out DIR    # writes them to DIR instead

The figure is an inventory: counts of rows, tests and deposits, where they come from, and how often each field is
reported. It shows no measured value. Every number is computed from data/ with the loader; nothing is random, so the
output is byte-identical between runs for a given matplotlib. Needs matplotlib and Pillow (installed with matplotlib).
"""

import argparse
import io
import os
import sys

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # run from a clone without installing
from release_numbers import count_countries

import concretebench as cb

matplotlib.use("Agg")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

THEMES = {
    "light": dict(
        bg="#ffffff",
        fg="#1f2328",
        muted="#59636e",
        faint="#d8dee4",
        card="#f6f8fa",
        track="#eaeef2",
        accent="#2f6fb3",
        on_box="#ffffff",
        repo={
            "Mendeley Data": "#2f6fb3",
            "Zenodo": "#1f9e89",
            "Figshare": "#d4882b",
            "GitHub": "#8a63c9",
            "UCI ML Repository": "#c9485b",
            "University of Kassel DaKS": "#7a8f3a",
            "article tables": "#8c959f",
        },
        fam={
            "normal": "#9aa5b1",
            "UHPC": "#2f6fb3",
            "recycled": "#1f9e89",
            "mortar": "#d4882b",
            "fiber": "#8a63c9",
            "HPC": "#c9485b",
            "other": "#b8bfc7",
            "geopolymer": "#7a8f3a",
            "foam": "#d0d7de",
        },
        tier={"core_ccby": "#2f6fb3", "ext_ccbync": "#d4882b", "map_only": "#b8bfc7"},
    ),
    "dark": dict(
        bg="#0d1117",
        fg="#e6edf3",
        muted="#9198a1",
        faint="#30363d",
        card="#161b22",
        track="#21262d",
        accent="#6cb0f5",
        on_box="#0d1117",
        repo={
            "Mendeley Data": "#6cb0f5",
            "Zenodo": "#3fc1a8",
            "Figshare": "#f0a94a",
            "GitHub": "#b08ee8",
            "UCI ML Repository": "#f0717f",
            "University of Kassel DaKS": "#a3b85a",
            "article tables": "#8b949e",
        },
        fam={
            "normal": "#7d8a99",
            "UHPC": "#6cb0f5",
            "recycled": "#3fc1a8",
            "mortar": "#f0a94a",
            "fiber": "#b08ee8",
            "HPC": "#f0717f",
            "other": "#4f5862",
            "geopolymer": "#a3b85a",
            "foam": "#3d444d",
        },
        tier={"core_ccby": "#6cb0f5", "ext_ccbync": "#f0a94a", "map_only": "#4f5862"},
    ),
}
REPO_ORDER = [
    "Mendeley Data",
    "Zenodo",
    "Figshare",
    "GitHub",
    "UCI ML Repository",
    "University of Kassel DaKS",
    "article tables",
]
REPO_SHORT = {"UCI ML Repository": "UCI", "University of Kassel DaKS": "Kassel DaKS"}
FAMILY = {
    "normal": "normal",
    "UHPC": "UHPC",
    "geopolymer": "geopolymer",
    "recycled": "recycled",
    "mortar": "mortar",
    "fiber": "fibre",
    "other": "other",
    "HPC": "HPC",
    "foam": "foamed",
}


def numbers():
    records = cb.load_rows(include_withheld=True)
    r1 = records[records.representative_rank.eq(1)]
    reps = records[records.is_representative]  # one row per independent test with values
    deposits = cb.load_table("deposits").set_index("deposit_id")
    n = dict(
        rows=len(records),
        tests=int(records.obs_cluster.nunique()),
        deposits=int(records.deposit_id.nunique()),
        sources=int(r1.paper_level_source.nunique()),
        traced=int(r1.paper_id_cluster.notna().sum()),
        valued=len(reps),
        countries=count_countries(reps.country),
    )
    n["copies"] = n["rows"] - n["tests"]
    rows_per_deposit = records.groupby("deposit_id").size()
    repo = deposits.repository.reindex(rows_per_deposit.index)
    repo = repo.where(~repo.str.startswith("Journal article"), "article tables")
    dep = [(d, repo[d], int(k)) for d, k in rows_per_deposit.items()]
    cover = [
        ("compressive strength", reps.fc_MPa.notna().mean()),
        ("age", reps.age_d.notna().mean()),
        ("mix proportions in kg/m³", 1 - reps.flag_no_mix_kg.mean()),
        ("specimen shape", reps.specimen_shape.notna().mean()),
        ("country", reps.country.notna().mean()),
        ("curing regime", reps.curing_regime.notna().mean()),
    ]
    return n, reps.material_family.value_counts(), records.license_class.value_counts(), dep, cover


def squarify(values, x, y, w, h):
    """Squarified treemap (Bruls, Huizing and van Wijk): rectangles with areas proportional to `values` (sorted large to
    small) tiling the box (x, y, w, h)."""
    total = float(sum(values))
    vals = [v * w * h / total for v in values]
    out = []

    def worst(row, side):
        s = sum(row)
        return max(max(side * side * r / (s * s), s * s / (side * side * r)) for r in row)

    while vals:
        side = min(w, h)
        row = [vals[0]]
        i = 1
        while i < len(vals) and worst(row + [vals[i]], side) <= worst(row, side):
            row.append(vals[i])
            i += 1
        s = sum(row)
        if w >= h:
            cw, yy = s / h, y
            for r in row:
                out.append((x, yy, cw, r / cw))
                yy += r / cw
            x, w = x + cw, w - cw
        else:
            ch, xx = s / w, x
            for r in row:
                out.append((xx, y, r / ch, ch))
                xx += r / ch
            y, h = y + ch, h - ch
        vals = vals[i:]
    return out


def deposit_label(d):
    """Short public label of a deposit: its identifier in the repository (the colour gives the repository)."""
    p = d.split("_")
    if p[0] in ("MENDELEY", "ZENODO", "FIGSHARE"):
        return p[1]
    if p[0] == "UCI":
        return f"UCI {p[1]}"
    if p[0] == "GITHUB":
        return p[2]
    if p[0] == "DAKS":
        return f"DaKS {p[1]}"
    return "article table"


def label_box(ax, r, x, y, w, h, name, sub, t, m=0.07):
    """Name and row count in a treemap box (inches), horizontal if they fit, else along the long side, else nothing."""
    inch = ax.figure.dpi
    a = ax.text(0, 0, name, fontsize=11, fontweight="bold")
    b = ax.text(0, 0, sub, fontsize=10.5)
    wa, wb = a.get_window_extent(r).width / inch, b.get_window_extent(r).width / inch
    a.remove()
    b.remove()
    kw = dict(color=t["on_box"], clip_on=True)
    if max(wa, wb) + 2 * m <= w and h >= 0.46:
        ax.text(x + m, y + m, name, fontsize=11, fontweight="bold", va="top", **kw)
        ax.text(x + m, y + m + 0.2, sub, fontsize=10.5, va="top", alpha=0.9, **kw)
    elif max(wa, wb) + 2 * m <= h and w >= 0.46:
        ax.text(
            x + m,
            y + h - m,
            name,
            fontsize=11,
            fontweight="bold",
            va="top",
            ha="left",
            rotation=90,
            rotation_mode="anchor",
            **kw,
        )
        ax.text(
            x + m + 0.2,
            y + h - m,
            sub,
            fontsize=10.5,
            va="top",
            ha="left",
            rotation=90,
            rotation_mode="anchor",
            alpha=0.9,
            **kw,
        )


def card(fig, x, y, w, h, t):
    fig.patches.append(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.016",
            transform=fig.transFigure,
            facecolor=t["card"],
            edgecolor=t["faint"],
            linewidth=1.0,
            zorder=0,
        )
    )


def legend(ax, items, y, t, size=11.5, gap_px=26, line=0.1):
    """Coloured squares with labels, left to right in axes coordinates, spaced by the measured width of each label and
    wrapped to a new line (`line` lower) when the next one would not fit. Returns the y of the last line."""
    r = ax.figure.canvas.get_renderer()
    ax_w = ax.get_window_extent(r).width
    ax_h = ax.get_window_extent(r).height
    sq = 0.02 * ax_w / ax_h * 0.9  # square marker: same size in x and y
    x = 0.0
    for color, text in items:
        tx = ax.text(x + 0.03, y, text, color=t["fg"], fontsize=size, va="center")
        wt = 0.03 + tx.get_window_extent(r).width / ax_w
        if x > 0 and x + wt > 1.0:
            x, y = 0.0, y - line
            tx.set_position((x + 0.03, y))
        ax.add_patch(
            FancyBboxPatch(
                (x, y - sq / 2), 0.02 * 0.9, sq, boxstyle="round,pad=0,rounding_size=0.004", color=color, lw=0
            )
        )
        x += wt + gap_px / ax_w
    return y


def draw(theme, n, fam, tier, dep, cover, out):
    t = THEMES[theme]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
    fig_w, fig_h = 12, 8.2  # inches
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=200)
    fig.patch.set_facecolor(t["bg"])

    # -------------------------------------------------- stat cards
    stats = [
        (f"{n['rows']:,}", "records", "reported strength values"),
        (f"{n['tests']:,}", "independent tests", "copies linked, counted once"),
        (f"{n['deposits']}", "public deposits", "rows traced to their source"),
        (f"≥ {n['sources']:,}", "paper-level sources", "articles and datasets"),
    ]
    x0, gap, ch, cy = 0.03, 0.016, 0.135, 0.84
    cw = (0.94 - 3 * gap) / 4
    for i, (num, label, sub) in enumerate(stats):
        x = x0 + i * (cw + gap)
        card(fig, x, cy, cw, ch, t)
        fig.text(
            x + 0.02,
            cy + ch * 0.67,
            num,
            color=t["accent"] if i == 1 else t["fg"],
            fontsize=26,
            fontweight="bold",
            va="center",
        )
        fig.text(x + 0.02, cy + ch * 0.34, label, color=t["fg"], fontsize=13, va="center")
        fig.text(x + 0.02, cy + ch * 0.14, sub, color=t["muted"], fontsize=11.5, va="center")

    # -------------------------------------------------- treemap: every deposit, area = rows, grouped by repository
    fig.text(
        0.03,
        0.775,
        f"{n['deposits']} public deposits, one box each (area = rows)",
        color=t["fg"],
        fontsize=14,
        fontweight="bold",
        va="center",
    )
    lg = fig.add_axes([0.03, 0.70, 0.55, 0.06])
    lg.axis("off")
    lg.set_xlim(0, 1)
    lg.set_ylim(0, 1)
    per_repo = {g: sum(1 for _, r, _ in dep if r == g) for g in REPO_ORDER}
    legend(
        lg,
        [(t["repo"][g], f"{REPO_SHORT.get(g, g)} ({per_repo[g]})") for g in REPO_ORDER],
        0.72,
        t,
        size=11.5,
        gap_px=24,
        line=0.48,
    )
    box = [0.03, 0.29, 0.55, 0.385]
    ax = fig.add_axes(box)
    ax.axis("off")
    bw, bh = box[2] * fig_w, box[3] * fig_h  # inches, so that squares look square
    ax.set_xlim(0, bw)
    ax.set_ylim(bh, 0)
    groups = sorted(REPO_ORDER, key=lambda g: -sum(k for _, r, k in dep if r == g))
    totals = [sum(k for _, r, k in dep if r == g) for g in groups]
    pad = 0.025
    r = fig.canvas.get_renderer()
    for g, (gx, gy, gw, gh) in zip(groups, squarify(totals, 0, 0, bw, bh), strict=True):
        items = sorted([(k, d) for d, rr, k in dep if rr == g], reverse=True)
        for (k, d), (x, y, w, h) in zip(items, squarify([k for k, _ in items], gx, gy, gw, gh), strict=True):
            ax.add_patch(
                FancyBboxPatch(
                    (x + pad, y + pad),
                    max(w - 2 * pad, 0.004),
                    max(h - 2 * pad, 0.004),
                    boxstyle=f"round,pad=0,rounding_size={min(0.04, w / 4, h / 4):.4f}",
                    color=t["repo"][g],
                    lw=0,
                )
            )
            label_box(ax, r, x + pad, y + pad, w - 2 * pad, h - 2 * pad, deposit_label(d), f"{k:,} rows", t)

    # -------------------------------------------------- rows -> independent tests -> traced to a paper
    ax = fig.add_axes([0.62, 0.555, 0.36, 0.235])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.text(0, 1.0, "From rows to independent tests", color=t["fg"], fontsize=14, fontweight="bold", va="top")
    steps = [
        (n["rows"], "rows as reported", t["fam"]["normal"]),
        (n["tests"], "independent tests", t["accent"]),
        (n["traced"], "traced to a paper", t["fam"]["recycled"]),
    ]
    ys, bar_h, bar_w = [0.64, 0.37, 0.10], 0.10, 0.60
    for (v0, _, _), (v1, _, _), y0, y1 in zip(steps[:-1], steps[1:], ys[:-1], ys[1:], strict=True):
        ax.add_patch(
            Polygon(
                [
                    (0, y0 - bar_h / 2),
                    (bar_w * v0 / n["rows"], y0 - bar_h / 2),
                    (bar_w * v1 / n["rows"], y1 + bar_h / 2),
                    (0, y1 + bar_h / 2),
                ],
                closed=True,
                color=t["faint"],
                alpha=0.5,
                lw=0,
            )
        )
    for (v, lab, c), yy in zip(steps, ys, strict=True):
        ax.add_patch(
            FancyBboxPatch(
                (0, yy - bar_h / 2),
                bar_w * v / n["rows"],
                bar_h,
                boxstyle="round,pad=0,rounding_size=0.02",
                color=c,
                lw=0,
            )
        )
        num = ax.text(0, yy + bar_h / 2 + 0.03, f"{v:,}", color=t["fg"], fontsize=14, fontweight="bold", va="bottom")
        ax.text(
            num.get_window_extent(r).width / ax.get_window_extent(r).width + 0.025,
            yy + bar_h / 2 + 0.03,
            lab,
            color=t["muted"],
            fontsize=12,
            va="bottom",
        )
    ax.text(
        bar_w + 0.04,
        (ys[0] + ys[1]) / 2,
        f"{n['copies']:,} copies\nlinked, not deleted",
        color=t["muted"],
        fontsize=11.5,
        va="center",
        linespacing=1.3,
    )
    ax.text(
        bar_w + 0.04,
        (ys[1] + ys[2]) / 2,
        f"{n['traced'] / n['tests']:.1%} of the\nindependent tests",
        color=t["muted"],
        fontsize=11.5,
        va="center",
        linespacing=1.3,
    )

    # -------------------------------------------------- composition: material family, licence tier
    ax = fig.add_axes([0.62, 0.27, 0.36, 0.25])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    order = ["normal", "UHPC", "geopolymer", "recycled", "mortar", "fiber", "other", "HPC", "foam"]
    ax.text(
        0,
        1.0,
        f"Tests by material ({n['valued']:,} with values)",
        color=t["fg"],
        fontsize=14,
        fontweight="bold",
        va="top",
    )
    x, yb = 0, 0.80
    for k in order:
        wv = fam.get(k, 0) / n["valued"]
        ax.add_patch(plt.Rectangle((x, yb), wv, 0.07, color=t["fam"][k], lw=0))
        x += wv
    yl = legend(
        ax,
        [(t["fam"][k], f"{FAMILY[k]} {int(fam.get(k, 0)):,}") for k in order],
        yb - 0.085,
        t,
        size=11.5,
        gap_px=22,
        line=0.1,
    )
    yt = yl - 0.11
    ax.text(0, yt, "Rows by source licence", color=t["fg"], fontsize=14, fontweight="bold", va="top")
    tiers = [("core_ccby", "CC BY / MIT"), ("ext_ccbync", "CC BY-NC"), ("map_only", "lineage only")]
    x, yb = 0, yt - 0.2
    for k, _ in tiers:
        wv = tier.get(k, 0) / n["rows"]
        ax.add_patch(plt.Rectangle((x, yb), wv, 0.07, color=t["tier"][k], lw=0))
        x += wv
    yl = legend(
        ax,
        [(t["tier"][k], f"{lab} {int(tier.get(k, 0)):,}") for k, lab in tiers],
        yb - 0.085,
        t,
        size=11.5,
        gap_px=22,
        line=0.1,
    )
    assert yl > -0.02, "composition panel overflows"

    # -------------------------------------------------- what the independent tests report
    ax = fig.add_axes([0.03, 0.06, 0.95, 0.17])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.text(
        0,
        1.0,
        f"What the {n['valued']:,} independent tests report",
        color=t["fg"],
        fontsize=14,
        fontweight="bold",
        va="top",
    )
    colw, x0s = 0.31, [0.0, 0.345, 0.69]
    for i, (label, share) in enumerate(cover):
        cx, cyy = x0s[i % 3], 0.52 if i < 3 else 0.10
        extra = f" or region  ({n['countries']})" if label == "country" else ""
        ax.text(cx, cyy + 0.2, label + extra, color=t["fg"], fontsize=12, va="center")
        ax.text(
            cx + colw, cyy + 0.2, f"{share:.1%}", color=t["fg"], fontsize=12, fontweight="bold", va="center", ha="right"
        )
        ax.add_patch(
            FancyBboxPatch((cx, cyy), colw, 0.07, boxstyle="round,pad=0,rounding_size=0.012", color=t["track"], lw=0)
        )
        ax.add_patch(
            FancyBboxPatch(
                (cx, cyy),
                max(colw * share, 0.01),
                0.07,
                boxstyle="round,pad=0,rounding_size=0.012",
                color=t["accent"],
                lw=0,
            )
        )

    fig.text(
        0.03,
        0.018,
        "Counts from data/. Shares: independent tests with values that report the field "
        "(mix: at least one component in kg/m³).",
        color=t["muted"],
        fontsize=11.5,
    )
    p = os.path.join(out, f"overview_{theme}.png")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, facecolor=t["bg"])
    plt.close(fig)
    # 256-colour palette without dithering: the same picture at a fraction of the size; deterministic
    Image.open(buf).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        p, optimize=True
    )
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "figures"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    data = numbers()
    for theme in THEMES:
        print(draw(theme, *data, a.out))


if __name__ == "__main__":
    main()
