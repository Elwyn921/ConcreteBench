"""Plausibility marks computed from the released mix columns (used by the build, the loader's documentation and the
tests).

Absolute volume: the constituents of 1 m3 of concrete, mortar or paste, plus air, fill 1 m3. With
V = sum(m / (1000 * SG)) over the non-aggregate columns (m in kg/m3, NA counted 0) and a range of specific gravities
for each column (`SG`):

    V_typ   every non-aggregate column at its typical SG
    V_lo    every non-aggregate column at the highest SG of its range (most compact)
    V_hi    every non-aggregate column at the lowest SG of its range (bulkiest)

Geopolymer rows: the `water` column of some sources already holds the water of the activator solution, so up to
min(water, 0.7 x activator) is subtracted from V_typ and V_lo (the lenient reading).

The columns returned by `marks`:

agg_density_implied
    Specific gravity the aggregate (fine_agg + coarse_agg) must have for the mix to fill 1 m3 with 2 % air at the
    typical SGs. Set on complete mixes with aggregate that are not foamed / EPS-lightweight.
flag_volume_impossible
    No aggregate of any density explains the reported masses:
    (a) the non-aggregate constituents alone exceed 1.02 m3 at the highest SGs;
    (b) with no air and the most compact non-aggregate constituents, the aggregate would still need an SG > 5.5;
    (c) complete mix: with 10 % air and the bulkiest non-aggregate constituents, the aggregate would need an SG < 0.5;
    (d) complete paste (both aggregate columns reported as 0): less than 0.88 m3 even at the lowest SGs. A row with
        both aggregate columns NA is an incomplete mix, not a paste.
flag_agg_density_atypical
    agg_density_implied outside the normal-aggregate range 2.1-3.0 (and not impossible): light or heavy aggregate, or
    an entry error. The data carry no aggregate type, so the two cannot be told apart.
flag_aggregate_packing
    One aggregate fraction above 2,000 kg/m3, except when agg_density_implied is in (3.0, 5.5] (heavy aggregate).
flag_wb_atypical
    Cement reported, not geopolymer, and wb outside 0.10-1.5.

Blind spots: incomplete mixes (an aggregate or the water not reported) can only be checked by (a) and (b); errors that
do not change the volume much (a wrong w/b, a mistyped binder) are not caught; the aggregate type is not in the data,
so a light or heavy aggregate and an entry error look the same (hence a hint, not a filter).

Use: concretebench.load_tests drops flag_volume_impossible and flag_aggregate_packing by default (DEFAULT_DROP_FLAGS);
the other two marks are hints. The rules are version 3 of three; each version was checked against the original files
(validation/plausibility/).

The public functions take `T`, a table with the release columns (one row per record), and return values aligned with
its index.
"""

import numpy as np
import pandas as pd

__all__ = [
    "AGG_LIMITS",
    "AIR_MAX",
    "AIR_TYP",
    "COLUMNS",
    "FLAGS",
    "LIGHT",
    "NORMAL_AGG",
    "NO_COARSE_FAMILIES",
    "SCM",
    "SG",
    "complete",
    "marks",
    "mix_type",
    "volumes",
]

#: Specific gravity (low, typical, high) of the non-aggregate mix columns.
SG: dict[str, tuple[float, float, float]] = {
    "cement": (2.85, 3.15, 3.20),
    "slag": (2.80, 2.90, 3.00),
    "fly_ash": (1.90, 2.30, 2.80),
    "silica_fume": (2.10, 2.20, 2.40),
    "limestone": (2.60, 2.70, 2.80),
    "calcined_clay": (2.30, 2.50, 2.70),
    "other_scm": (1.90, 2.50, 3.40),
    "inert_filler": (2.20, 2.65, 3.20),
    "water": (1.00, 1.00, 1.00),
    "sp": (1.00, 1.10, 1.40),
    "activator": (1.20, 1.45, 1.60),
}
#: Supplementary cementitious materials; with cement, the binder.
SCM = ["slag", "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm"]
#: Air content in m3 per m3: typical (agg_density_implied) and highest (rule c).
AIR_TYP, AIR_MAX = 0.02, 0.10
#: Specific-gravity range of normal aggregate (flag_agg_density_atypical outside it).
NORMAL_AGG = (2.1, 3.0)
#: Lowest and highest specific gravity of any aggregate (rules c and b).
AGG_LIMITS = (0.5, 5.5)
#: The four flags, and every column `marks` returns.
FLAGS = ["flag_volume_impossible", "flag_agg_density_atypical", "flag_aggregate_packing", "flag_wb_atypical"]
COLUMNS = ["agg_density_implied"] + FLAGS
#: Families without coarse aggregate by definition.
NO_COARSE_FAMILIES = ("mortar", "UHPC")
#: Foamed and lightweight rows, for which no agg_density_implied is computed.
LIGHT = dict(material_family=("foam",), material_subfamily=("EPS_lightweight_block",))


def _numeric(table: pd.DataFrame, column: str) -> pd.Series:
    return pd.to_numeric(table[column], errors="coerce")


def volumes(T: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:  # noqa: N803 - public parameter name
    """(V_lo, V_typ, V_hi) of the non-aggregate columns in m3 per row; NA counted as 0."""
    masses = pd.DataFrame({c: _numeric(T, c) for c in SG}).fillna(0)
    v_lo, v_typ, v_hi = [(masses / (1000 * pd.Series({c: SG[c][k] for c in SG}))).sum(axis=1) for k in (2, 1, 0)]
    geopolymer = T.material_family.eq("geopolymer")
    # water that may already be counted inside the activator solution
    activator_water = (np.minimum(masses.water, 0.7 * masses.activator) / 1000).where(geopolymer, 0)
    return v_lo - activator_water, v_typ - activator_water, v_hi


def mix_type(T: pd.DataFrame) -> pd.Series:  # noqa: N803 - public parameter name
    """paste / mortar_like / concrete / incomplete, from the aggregate columns (NA = not reported, never 0).

    - paste: fine and coarse aggregate both reported as 0;
    - mortar_like: fine > 0 and coarse 0 (or coarse NA in a family without coarse aggregate by definition, mortar /
      UHPC);
    - concrete: coarse > 0 and fine reported;
    - incomplete otherwise, in particular whenever both aggregate columns are NA (the aggregate may exist without being
      reported).
    """
    fine, coarse = _numeric(T, "fine_agg"), _numeric(T, "coarse_agg")
    no_coarse = T.material_family.isin(NO_COARSE_FAMILIES)
    kind = np.select(
        [
            fine.eq(0) & coarse.eq(0),
            fine.gt(0) & (coarse.eq(0) | (coarse.isna() & no_coarse)),
            coarse.gt(0) & fine.notna(),
        ],
        ["paste", "mortar_like", "concrete"],
        "incomplete",
    )
    return pd.Series(kind, index=T.index)


def complete(T: pd.DataFrame) -> pd.Series:  # noqa: N803 - public parameter name
    """Whether a row reports water, a binder and the aggregates its mix type needs.

    For geopolymer rows the activator counts as water and as binder.
    """
    geopolymer = T.material_family.eq("geopolymer")
    binder = pd.DataFrame({c: _numeric(T, c) for c in ["cement"] + SCM}).sum(axis=1, min_count=1).fillna(0)
    activator = _numeric(T, "activator")
    has_water = _numeric(T, "water").notna() | (geopolymer & activator.notna())
    has_binder = binder.gt(0) | (geopolymer & activator.gt(0))
    return has_water & has_binder & mix_type(T).ne("incomplete")


def marks(T: pd.DataFrame) -> pd.DataFrame:  # noqa: N803 - public parameter name
    """agg_density_implied and the four flags (`COLUMNS`) for a table with the release columns (one row per record)."""
    v_lo, v_typ, v_hi = volumes(T)
    agg = _numeric(T, "fine_agg").fillna(0) + _numeric(T, "coarse_agg").fillna(0)
    light = T.material_family.isin(LIGHT["material_family"]) | T.material_subfamily.isin(LIGHT["material_subfamily"])
    checkable = complete(T) & ~light
    room = 1 - AIR_TYP - v_typ  # m3 left for the aggregate at the typical SGs and 2 % air
    density = (agg / (1000 * room)).where(checkable & agg.gt(0) & room.ge(0.05)).round(3)
    room_lo, room_hi = 1 - v_lo, 1 - AIR_MAX - v_hi  # most room (no air, compact) and least (10 % air, bulky)
    sg_min = (agg / (1000 * room_lo)).where(room_lo > 0, np.inf)
    sg_max = (agg / (1000 * room_hi)).where(room_hi > 0, np.inf)
    rule_a = v_lo > 1.02
    rule_b = agg.gt(0) & (sg_min > AGG_LIMITS[1])
    rule_c = checkable & agg.gt(0) & (sg_max < AGG_LIMITS[0])
    rule_d = checkable & mix_type(T).eq("paste") & (v_hi < 0.88)

    out = pd.DataFrame(index=T.index)
    out["agg_density_implied"] = density
    out["flag_volume_impossible"] = rule_a | rule_b | rule_c | rule_d
    out["flag_agg_density_atypical"] = density.notna() & ~out.flag_volume_impossible & ~density.between(*NORMAL_AGG)
    fine, coarse = _numeric(T, "fine_agg"), _numeric(T, "coarse_agg")
    heavy = density.gt(NORMAL_AGG[1]) & density.le(AGG_LIMITS[1])
    out["flag_aggregate_packing"] = (fine.gt(2000) | coarse.gt(2000)) & ~heavy
    wb = _numeric(T, "wb")
    has_cement = _numeric(T, "cement").notna()
    not_geopolymer = T.material_family.ne("geopolymer")
    out["flag_wb_atypical"] = wb.notna() & has_cement & not_geopolymer & ~wb.between(0.10, 1.5)
    for flag in FLAGS:
        out[flag] = out[flag].fillna(False).astype(bool)
    return out
