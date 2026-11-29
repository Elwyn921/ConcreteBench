"""Draw the overview figure of README.md from the files in data/ (light and dark variants, PNG).

    python3 scripts/make_overview_figure.py          # writes docs/figures/overview_light.png and overview_dark.png

Needs matplotlib (not a dependency of the loader). The output is deterministic for a given matplotlib version.
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import concretebench as cb

OUT = os.path.join(ROOT, "docs", "figures")
THEMES = {"light": dict(bg="#ffffff", fg="#1f2328", muted="#59636e", grid="#d1d9e0"),
          "dark": dict(bg="#0d1117", fg="#e6edf3", muted="#9198a1", grid="#3d444d")}
BLUE, TEAL, ORANGE, GREY = "#4c8ed9", "#2fa38c", "#e08a3c", "#8b949e"


def numbers():
    R = cb.load_rows(include_withheld=True)
    r1 = R[R.representative_rank.eq(1)]
    reps = R[R.is_representative]
    n = dict(rows=len(R), tests=R.obs_cluster.nunique(), tests_values=len(reps),
             tests_paper=int(r1.paper_id_cluster.notna().sum()))
    fam = reps.material_family.value_counts()
    tier = R.license_class.value_counts()
    dep = R.groupby("license_class").deposit_id.nunique()
    return n, fam, tier, dep


def fmt(v): return f"{v:,}"


def draw(theme, n, fam, tier, dep):
    t = THEMES[theme]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "svg.hashsalt": "concretebench"})
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4), gridspec_kw=dict(width_ratios=[1.2, 1.0, 0.9], wspace=0.62))
    fig.patch.set_facecolor(t["bg"])
    for ax in axes:
        ax.set_facecolor(t["bg"])
        for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(t["grid"])
        ax.tick_params(colors=t["fg"], length=0, labelsize=13)
        ax.xaxis.set_visible(False)

    # ---------------------------------------------------------------- 1: rows -> independent tests -> traced to a paper
    ax = axes[0]
    labels = ["Reported rows", "Independent tests", "Tests traced\nto a paper"]
    vals = [n["rows"], n["tests"], n["tests_paper"]]
    ys = [2, 1, 0]
    ax.barh(ys, vals, color=[GREY, BLUE, TEAL], height=0.62)
    ax.set_yticks(ys, labels)
    for y, v in zip(ys, vals):
        ax.text(v + n["rows"] * 0.02, y, fmt(v), va="center", color=t["fg"], fontsize=14, fontweight="bold")
    dup = n["rows"] - n["tests"]
    ax.text(0, 1 - 0.47, f"{dup:,} rows ({dup / n['rows']:.1%}) are copies of another row",
            va="center", color=t["muted"], fontsize=11.5)
    ax.text(0, 0 - 0.47, f"{n['tests_paper'] / n['tests']:.1%} of the independent tests",
            va="center", color=t["muted"], fontsize=11.5)
    ax.set_xlim(0, n["rows"] * 1.3)
    ax.set_ylim(-0.8, 2.5)
    ax.set_title("Rows \u2192 independent tests", color=t["fg"], fontsize=15, fontweight="bold", loc="left", pad=12)

    # ---------------------------------------------------------------- 2: material family of the independent tests
    ax = axes[1]
    f = fam.sort_values()
    ax.barh(range(len(f)), f.values, color=BLUE, height=0.7)
    ax.set_yticks(range(len(f)), [s if s != "fiber" else "fibre" for s in f.index])
    for i, v in enumerate(f.values):
        ax.text(v + f.max() * 0.02, i, fmt(int(v)), va="center", color=t["fg"], fontsize=12)
    ax.set_xlim(0, f.max() * 1.35)
    ax.set_title("Tests by material", color=t["fg"], fontsize=15, fontweight="bold", loc="left", pad=12)

    # ---------------------------------------------------------------- 3: licence tier of the source deposits (rows)
    ax = axes[2]
    order = [("core_ccby", "Core\n(CC BY / MIT sources)", BLUE), ("ext_ccbync", "Extension\n(CC BY-NC sources)", ORANGE),
             ("map_only", "Lineage only\n(values withheld)", GREY)]
    ys = [2, 1, 0]
    vals = [int(tier.get(k, 0)) for k, _, _ in order]
    ax.barh(ys, vals, color=[c for _, _, c in order], height=0.62)
    ax.set_yticks(ys, [l for _, l, _ in order])
    for y, (k, _, _), v in zip(ys, order, vals):
        ax.text(v + max(vals) * 0.02, y, f"{fmt(v)} rows\n{int(dep.get(k, 0))} deposits", va="center", color=t["fg"], fontsize=12)
    ax.set_xlim(0, max(vals) * 1.6)
    ax.set_ylim(-0.8, 2.5)
    ax.set_title("Source licence tier", color=t["fg"], fontsize=15, fontweight="bold", loc="left", pad=12)

    fig.text(0.01, 0.015, f"Data: this repository (data/), {n['rows']:,} rows from {int(dep.sum())} public deposits. "
             "The repository as a whole is released under CC BY-NC 4.0.", color=t["muted"], fontsize=11)
    fig.subplots_adjust(left=0.12, right=0.975, top=0.86, bottom=0.12)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"overview_{theme}.png")
    fig.savefig(p, dpi=150, facecolor=t["bg"], metadata={"Software": None})
    plt.close(fig)
    return p


def main():
    n, fam, tier, dep = numbers()
    for theme in THEMES:
        print(draw(theme, n, fam, tier, dep))


if __name__ == "__main__":
    main()
