"""De-duplication of the release rows (2026-10-29), derived from the de-duplication script of the earlier build
(md5 of that script d61bdafa2a51e27f963a1c1ebe3e6bab). Rules that only applied to rows of non-public origin were removed:
this script accepts only rows of the public build layers (paths.PUBLIC_BUILD_ORIGINS).

Modes (env DEDUP_MODE):
  earlier  the rules of the earlier build (on public rows the output equals that build restricted to those rows)
  release  + rule "const_ratio" (cross-node same mix, same age, fc ratio constant within a node pair, e.g. 1/0.85 cylinder->cube
           conversion copies), + source-rank / specimen-level entries for the 2026-10-29 sources
           (build/new_sources_config.py), + extra outputs members_ext.csv (rep_order) and diag/const_ratio_*.csv.
Env: DEDUP_INPUT (input parquet, raw schema; default work/raw_release_input.parquet), DEDUP_OUT (output dir).

Writes  members.csv, members_ext.csv, source_rank.csv, source_clusters.csv
        diag/*.csv, diag/build.log, diag/counts.json   (diagnostics: chance test, node pairs, blocked edges, known-copy check,
                                                         source-cluster sensitivity)

Raw rows first pass through clean_rules.clean() (gp2 admixture -> sp kg, SCM/coarse/sp NA rules); de-duplication then
compares the filled component values. Raw files are never modified.

Rules:
  duplicate = the same physical observation transcribed twice, NOT the same mix tested twice.
  No row is dropped. Every raw row maps to exactly one obs_cluster (members.csv); one representative per cluster.
"""

import os, re, sys, json, collections
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script dir from sys.path
import clean_rules

HERE = os.path.dirname(os.path.abspath(__file__))
import paths as _P  # build layers allowed as input, see build/paths.py
import relabel  # the fill rules match public source keys

RAW = os.environ.get("DEDUP_INPUT", os.path.join(_P.WORK, "raw_release_input.parquet"))
OUT = os.environ["DEDUP_OUT"]
os.makedirs(OUT, exist_ok=True)
DIAG = os.path.join(OUT, "diag")
os.makedirs(DIAG, exist_ok=True)
LOGF = open(os.path.join(DIAG, "build.log"), "w")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_colwidth", 70)
RNG = np.random.default_rng(20261027)


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOGF.write(s + "\n")
    LOGF.flush()


# ------------------------------------------------------------------ parameters
TOL_KG = 1.0  # component tolerance, kg/m3 (absolute)
TOL_FC_WITHIN = 0.001  # same source: fc must be identical as stored (float noise only)
TOL_FC_STRICT = 0.05  # cross source, all components compatible: covers rounding to 0.1 MPa
TOL_FC_RELAX = 0.10  # cross source, lineage-supported (corroborated node pair) only
MIN_EQ_INFORMATIVE = 4  # strict cross-source edge without corroboration needs >=4 equal non-NA components
CORR_MIN_ROWS = 3  # node-pair corroboration: >=3 rows matched on each side ...
CORR_MIN_RATIO = 4.0  # ... and matches >= 4x the shifted-fc chance level
SC_MIN_SHARED = 3  # source-level edge: >=3 shared obs clusters ...
SC_MIN_FRAC = 0.10  # ... and (>=10% of the smaller node's rows ...
SC_MIN_ABS = 100  #      ... or >=100 shared clusters)
SC_MIN_CONTAINED = 0.5  # ... or >=50% of a (small) node's rows are shared with the other node, whatever the count

MIX = [
    "cement",
    "slag",
    "fly_ash",
    "silica_fume",
    "limestone",
    "calcined_clay",
    "other_scm",
    "water",
    "sp",
    "coarse_agg",
    "fine_agg",
    "inert_filler",
    "activator",
]
CONTEXT = [
    "material_subfamily",
    "specimen_shape",
    "specimen_size_mm",
    "curing_regime",
    "curing_T",
    "curing_RH",
    "cement_type",
    "design_grade",
]
DESCRIPTIVE = MIX + [
    "wb_reported",
    "age_d",
    "specimen_shape",
    "specimen_size_mm",
    "aspect_ratio",
    "curing_T",
    "curing_RH",
    "curing_regime",
    "country",
    "design_grade",
    "cement_type",
    "cement_brand",
    "cement_fc3d",
    "cement_fc28d",
    "slump_mm",
    "cast_date",
    "batch_id",
    "row_source_id",
    "sub_source",
    "material_subfamily",
    "specimen_note",
]
PUBLIC = _P.PUBLIC_BUILD_ORIGINS
# specimen- or batch-level sources: a within-source duplicate also needs identical identity columns (report id, date,
# batch, specimen id); identical fc alone is not enough because replicate specimens/batches can share a value.
SPECIMEN_LEVEL = {
    "DL1027::MENDELEY_gp2nvxn6zg_v1": "Sudan mix-design reports: one row per report (report id + date)",
    "DL1027::ZENODO_12200570": "RILEM 3DP interlab: one row per specimen (specimen id)",
    "V3::MENDELEY_9jds3s6bp6_v1": "Sudan field cubes: one row per test (no mix)",
    "V3_unparsed::ZENODO_10553470": "ConcreteXAI: one row per sample",
    "V3_unparsed::ZENODO_4620872": "Du et al. HS-SCC: one row per specimen (R, UPV in notes)",
}
MODE = os.environ.get("DEDUP_MODE", "earlier")
assert MODE in ("earlier", "release")
if MODE == "release":
    import new_sources_config as NSC

    SPECIMEN_LEVEL.update(NSC.SPECIMEN_LEVEL)
# const_ratio rule parameters (release mode only)
CR_MIN_ABS_LN = 0.02  # |ln fc_a/fc_b| below this is left to the existing equal-fc rules
CR_TOL_MPA = 0.12  # |fc_a - r*fc_b| for a supporting pair: rounding to 0.1 MPa on both sides
CR_MIN_MIX = 3  # >= 3 distinct mixes support the same ratio in one node pair ...
CR_MIN_RATIO = 4.0  # ... and support >= 4x the support at shifted ratios (chance level)
CR_STRONG_K = (
    20  # lineage_relaxed across an SCM hard conflict only for node pairs with >= 20 K-matched rows (gated rule)
)
CR_MIN_PURITY = 0.10  # ... and >= 10% of the node pair's off-unity candidate mixes support r* (one converted block)
CR_GRID = np.concatenate([np.arange(-0.4, -0.0199, 0.005), np.arange(0.02, 0.4001, 0.005)])  # background ratios (ln)

# ------------------------------------------------------------------ load
D_RAW = pd.read_parquet(RAW)
assert D_RAW.dataset_origin.isin(PUBLIC).all(), (
    "input holds rows outside the public build layers (run stack_input.py first)"
)
# ------------------------------------------------------------------ cleaning rules: before de-duplication
D, CLEAN_DIAG = relabel.clean_internal(D_RAW)
if os.environ.get("DEDUP_MODE", "earlier") == "release":
    import water_from_wb

    D = water_from_wb.derive(D)  # SH024: water = reported w/b x total binder (release keeps raw NA + flag)
CLEAN_DIAG["gp2_sp_conversion"].to_csv(os.path.join(DIAG, "gp2_sp_conversion.csv"), index=False)
CLEAN_DIAG["clean_rules_by_source"].to_csv(os.path.join(DIAG, "clean_rules_by_source.csv"), index=False)
N = len(D)
assert D.record_id.is_unique
log("raw rows", N, "cols", D.shape[1])
RAWCOLS = list(D.columns)


def fl(s):
    m = {"0.0": 0.0, "1.0": 1.0, "True": 1.0, "False": 0.0, "0": 0.0, "1": 1.0, True: 1.0, False: 0.0}
    return s.map(
        lambda v: m.get(v, np.nan) if v is not None and not (isinstance(v, float) and np.isnan(v)) else np.nan
    ).astype(float)


W = pd.DataFrame(index=D.index)
W["src"] = D.dataset_origin + "::" + D.source_id
W["node"] = np.where(D.dataset_origin.eq("BCC_benchmark"), W.src + "::" + D.row_source_id.astype(str), W.src)
W["sub_source_n"] = D.sub_source.astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
W["id_batch"] = D.batch_id.astype(str)
W["id_date"] = D.cast_date.astype(str).replace({"None": "nan", "NaT": "nan"})
for c in ["flag_error", "flag_parse_dup", "flag_aggregated"]:
    W[c] = fl(D[c])
W["spec_level"] = W.src.isin(list(SPECIMEN_LEVEL))
W["has_mix"] = D[MIX].notna().any(axis=1)
okC = D.cement.notna() & (D.cement > 0) & D.water.notna()
okG = ~okC & D.water.notna() & ((D.fly_ash.fillna(0) + D.slag.fillna(0)) > 0)
W["keyable"] = okC | okG
ln = D.lineage_note.fillna("")

# pointers: dd62 v3 -> v2 row (builder note "same obs as ...")
ptr = []
v2 = D[D.source_id == "MENDELEY_dd62d5hyzr_v2"]
v2map = pd.Series(v2.index, index=v2.sub_source)
for i, t in ln.items():
    m = re.match(r"same obs as MENDELEY_dd62d5hyzr_v2 (row\d+)", t)
    if m:
        ptr.append((i, int(v2map[m.group(1)]), "pointer_dd62_v3_v2"))
log("pointer edges", collections.Counter(p[2] for p in ptr))
W["ctx"] = D[CONTEXT].astype(str).agg("|".join, axis=1)
# corrected rows (build/corrections.csv, applied in stack_input.py): the material moved out of a binder / filler column is no
# longer visible in the mix columns (e.g. copper slag 85 vs 170 kg/m3 replacing sand gives the same fine_agg), so its original
# amount is part of the context: two corrected rows are only the same test if they moved the same amounts.
_C = pd.read_csv(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "corrections.csv"), dtype=str, keep_default_na=False
)
_C = _C[_C.column.isin(["slag", "other_scm", "inert_filler", "fly_ash"])]
if len(_C):
    _sig = _C.assign(s=_C.column + "=" + _C.old).groupby("record_id").s.agg(lambda s: "moved:" + ";".join(sorted(s)))
    _hit = D.record_id.isin(_sig.index)
    W.loc[_hit, "ctx"] = W.ctx[_hit] + "|" + D.record_id[_hit].map(_sig)


# row-level identity for specimen/batch-level sources ("" = no row identity available -> identity cannot justify a merge)
def ident_row(i):
    s_ = W.src[i]
    # gp2 (Sudan reports): no row identity on purpose. The same trial result re-appears under other report ids/dates and
    # with other densities far above chance (R~88, also within one sheet), so report id/date/density are not identity.
    if s_ == "DL1027::ZENODO_12200570":
        return W.sub_source_n[i] + "|" + str(D.row_source_id[i]) + "|" + W.id_date[i]
    if s_ in ("V3_unparsed::ZENODO_10553470", "V3_unparsed::ZENODO_4620872"):
        return W.sub_source_n[i] + "|" + str(D.notes[i])
    if MODE == "release" and s_ in NSC.IDENT_BATCH:
        return str(D.batch_id[i])  # 2026-10-29 batch/specimen-level deposits
    return ""  # 9jds: region only, no row identity


W["ident"] = ""
for i in np.where(W.spec_level)[0]:
    W.iat[i, W.columns.get_loc("ident")] = ident_row(i)

# high-precision fc: not explained by a small-denominator lattice (k*fc integer for some k<=120). Exact equality of such
# values is evidence of copying; equality on a coarse lattice can be chance.
KS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 100, 120]
fcv = D.fc_MPa.values
W["fc_hp"] = ~np.any([np.abs(fcv * k - np.round(fcv * k)) < 1e-3 for k in KS], axis=0)

# source-level chance test for coarse values. Within identical-mix groups, n0 = pairs with equal fc. Under a smooth fc
# density on a value lattice of step d, equal pairs are as frequent as pairs one lattice step apart, so
#   d >= 0.2 MPa:  R = 2*n0 / n(|dfc| = d)
#   d <  0.2 MPa:  R = 2*n0 / n(0 < |dfc| <= 0.1) * (0.1/d)     (d = 0.01 if no lattice fits: conservative)
# R ~ 1 -> equal values are chance (replicates / hidden variables); R >= 3 -> mostly copies, coarse equal pairs may merge.
LATT = [1.0, 0.5, 0.2, 0.1, 0.05, 1 / 30, 0.025, 1 / 60, 0.01]


def lattice(v):
    for dlt in LATT:
        if np.mean(np.abs(v / dlt - np.round(v / dlt)) < 1e-3) >= 0.85:
            return dlt
    return None


grpkey = (
    pd.Series(
        np.where(
            W.has_mix,
            D[MIX].round(0).astype(str).agg("|".join, axis=1),
            W.sub_source_n + "|" + D.notes.astype(str) + "|" + D.wb_reported.astype(str),
        ),
        index=D.index,
    )
    + "#"
    + D.age_d.astype(str)
    + "#"
    + W.ctx
)
RT = []
for s_, idx in W.groupby("src").groups.items():
    v = fcv[idx]
    dlt = lattice(v)
    dd_ = dlt if dlt else 0.01
    n0 = n_cmp = 0
    for _, gi in pd.Series(np.arange(len(idx))).groupby(grpkey[idx].values):
        if len(gi) < 2:
            continue
        vv = np.sort(np.round(v[gi.values], 4))
        n0 += int(sum(c * (c - 1) // 2 for c in pd.Series(vv).value_counts().values))
        if dd_ < 0.2:
            n_cmp += int(
                (
                    np.searchsorted(vv, vv + 0.1 + 1e-6, side="right") - np.searchsorted(vv, vv + 1e-6, side="right")
                ).sum()
            )
        else:
            n_cmp += int(
                (
                    np.searchsorted(vv, vv + dd_ + 1e-6, side="right")
                    - np.searchsorted(vv, vv + dd_ - 1e-6, side="left")
                ).sum()
            )
    scale = (0.1 / dd_) if dd_ < 0.2 else 1.0
    R = 2 * n0 / n_cmp * scale if n_cmp > 0 else (np.inf if n0 > 0 else np.nan)
    RT.append(
        dict(
            src=s_,
            rows=len(idx),
            fc_lattice=round(dlt, 4) if dlt else "none(0.01 assumed)",
            n_equal_pairs=n0,
            n_compare_pairs=n_cmp,
            R=R,
        )
    )
RT = pd.DataFrame(RT)
RT["spec_level"] = RT.src.map(W.groupby("src").spec_level.first())
RT["coarse_merge_allowed"] = (RT.R >= 3) | ((RT.n_equal_pairs < 3) & ~RT.spec_level)
RT.sort_values("n_equal_pairs", ascending=False).to_csv(
    os.path.join(DIAG, "within_source_chance_test.csv"), index=False
)
coarse_ok = W.src.map(RT.set_index("src").coarse_merge_allowed).values.astype(bool)
log(
    "within-source chance test: sources with equal-value pairs",
    int((RT.n_equal_pairs > 0).sum()),
    "| coarse-value merges disabled for",
    RT.loc[~RT.coarse_merge_allowed & (RT.n_equal_pairs > 0), "src"].tolist(),
)

# ------------------------------------------------------------------ candidate pairs, mix channel
x = D.loc[W.has_mix, ["age_d", "fc_MPa"]].copy()
x["i"] = x.index
x["age_f"] = x.age_d.fillna(-1).round(3)
x["fcb"] = np.floor(x.fc_MPa * 10 + 0.5).astype(int)
parts = []
for sh in (0, 1):
    y = x[["i", "age_f", "fcb"]].copy()
    y["fcb"] += sh
    p = x[["i", "age_f", "fcb"]].merge(y, on=["age_f", "fcb"], suffixes=("_a", "_b"))
    p = p[p.i_a < p.i_b] if sh == 0 else p[p.i_a != p.i_b]
    parts.append(p[["i_a", "i_b"]])
P = pd.concat(parts, ignore_index=True)
ia, ib = P.i_a.values, P.i_b.values
fc = D.fc_MPa.values
P["adfc"] = np.abs(fc[ia] - fc[ib])
P = P[P.adfc <= TOL_FC_RELAX + 1e-9].reset_index(drop=True)
ia, ib = P.i_a.values, P.i_b.values
A = D[MIX].values.astype(float)
a = A[ia]
b = A[ib]
na_a, na_b = np.isnan(a), np.isnan(b)
both = ~na_a & ~na_b
d = np.abs(a - b)
P["n_eq"] = (both & (d <= TOL_KG + 1e-9)).sum(1)
P["n_hard"] = (both & (d > TOL_KG + 1e-9)).sum(1)
P["n_soft"] = ((na_a & ~na_b & (b != 0)) | (na_b & ~na_a & (a != 0))).sum(1)
P["n_na0"] = ((na_a & (b == 0)) | (na_b & (a == 0))).sum(1)
ci, wi, fi, si = (MIX.index(c) for c in ["cement", "water", "fly_ash", "slag"])
kc = okC.values[ia] & okC.values[ib] & (d[:, ci] <= TOL_KG + 1e-9) & (d[:, wi] <= TOL_KG + 1e-9)
fa0, fb0 = np.nan_to_num(a[:, fi]), np.nan_to_num(b[:, fi])
sa0, sb0 = np.nan_to_num(a[:, si]), np.nan_to_num(b[:, si])
kg = (
    okG.values[ia]
    & okG.values[ib]
    & (np.abs(fa0 - fb0) <= TOL_KG + 1e-9)
    & (np.abs(sa0 - sb0) <= TOL_KG + 1e-9)
    & (d[:, wi] <= TOL_KG + 1e-9)
)
P["K_ok"] = kc | kg
P["strict"] = (P.n_hard == 0) & (P.n_soft == 0) & (P.n_eq >= 1)
srcv, nodev = W.src.values, W.node.values
P["same_src"] = srcv[ia] == srcv[ib]
log("candidate pairs (mix rows, same age, |dfc|<=0.1)", len(P), "same-src", int(P.same_src.sum()))

# ------------------------------------------------------------------ within-source edges
# common conditions: same source, same age, |dfc|<=0.01, identical context columns (NA==NA), and
#   mix rows: every component compatible;  no-mix rows: same sub_source, notes, wb_reported, row_source_id
# evidence gate (any): earlier-library parse_dup flag | both fc high-precision | specimen/batch source: same non-empty row identity |
#                      source passes the chance test (equal values >=3x more frequent than lattice neighbours) AND the
#                      two rows do not carry different row identities (different batch/specimen = different observation)
ctx, ident, hp, pdup, spec = (
    W.ctx.values,
    W.ident.values,
    W.fc_hp.values,
    W.flag_parse_dup.eq(1).values,
    W.spec_level.values,
)


def gate(i, j):
    idc = spec[i] & (ident[i] != "") & (ident[j] != "")
    same_id = idc & (ident[i] == ident[j])
    id_conflict = idc & (ident[i] != ident[j])
    return (pdup[i] | pdup[j]) | (hp[i] & hp[j]) | same_id | (~id_conflict & coarse_ok[i])


base_w = (P.same_src & P.strict & (P.adfc <= TOL_FC_WITHIN + 1e-9)).values & (ctx[ia] == ctx[ib])
wm = base_w & gate(ia, ib)
E_within_mix = P.loc[wm, ["i_a", "i_b"]].assign(kind="within_mix")
# gp2 only (decided 2026-10-27): adjacent report numbers carrying the same mix, age and fc but different admixture text
# are one re-issued trial result -> within-source compatibility ignores sp for gp2. All other conditions unchanged.
spi = MIX.index("sp")
nh_nosp = (both & (d > TOL_KG + 1e-9) & (np.arange(len(MIX)) != spi)).sum(1)
ns_nosp = (((na_a & ~na_b & (b != 0)) | (na_b & ~na_a & (a != 0))) & (np.arange(len(MIX)) != spi)).sum(1)
pub_srcv = relabel.nodes(W.src).values  # public source keys, for the source lists of clean_rules.py
isg2 = (pub_srcv[ia] == clean_rules.GP2) & (pub_srcv[ib] == clean_rules.GP2)
base_g2 = (
    isg2
    & (nh_nosp == 0)
    & (ns_nosp == 0)
    & (P.n_eq.values >= 1)
    & (P.adfc.values <= TOL_FC_WITHIN + 1e-9)
    & (ctx[ia] == ctx[ib])
)
g2m = base_g2 & ~wm & gate(ia, ib)
E_gp2_sp = P.loc[g2m, ["i_a", "i_b"]].assign(kind="gp2_sp_ignored")
nmx = D.loc[~W.has_mix, ["age_d", "fc_MPa"]].copy()
nmx["i"] = nmx.index
nmx["k"] = (
    W.src
    + "#"
    + W.sub_source_n
    + "#"
    + D.notes.astype(str)
    + "#"
    + D.wb_reported.astype(str)
    + "#"
    + D.row_source_id.astype(str)
    + "#"
    + D.age_d.astype(str)
    + "#"
    + W.ctx
)[~W.has_mix]
nmx["fb"] = np.round(nmx.fc_MPa * 100).astype(np.int64)
pp = []
for sh_ in (0, 1):
    y = nmx[["i", "k", "fb"]].copy()
    y["fb"] += sh_
    q = nmx[["i", "k", "fb"]].merge(y, on=["k", "fb"], suffixes=("_a", "_b"))
    pp.append(q[q.i_a < q.i_b] if sh_ == 0 else q[q.i_a != q.i_b])
Q = pd.concat(pp)[["i_a", "i_b"]]
qa, qb = Q.i_a.values, Q.i_b.values
qbase = np.abs(fcv[qa] - fcv[qb]) <= TOL_FC_WITHIN + 1e-9
qm = qbase & gate(qa, qb)
E_within_nomix = Q[qm].assign(kind="within_nomix")
rej = pd.Series(np.concatenate([srcv[ia[base_w & ~wm]], srcv[qa[qbase & ~qm]]])).value_counts()
log(
    "within edges: mix",
    len(E_within_mix),
    "no-mix",
    len(E_within_nomix),
    "| identical same-source pairs rejected by evidence gate:",
    int(rej.sum()),
    rej.head(12).to_dict(),
)
rej.rename("pairs_rejected").rename_axis("src").reset_index().to_csv(
    os.path.join(DIAG, "within_rejected_by_gate.csv"), index=False
)


class UF:
    def __init__(s, n):
        s.p = np.arange(n)

    def f(s, x):
        r = x
        while s.p[r] != r:
            r = s.p[r]
        while s.p[x] != r:
            s.p[x], x = r, s.p[x]
        return r


uf = UF(N)
for i, j in pd.concat([E_within_mix, E_within_nomix])[["i_a", "i_b"]].values:
    ri, rj = uf.f(i), uf.f(j)
    if ri != rj:
        uf.p[max(ri, rj)] = min(ri, rj)
W["wgroup1"] = [uf.f(i) for i in range(N)]  # within-source groups before the gp2 sp-ignored edges
for i, j in E_gp2_sp[["i_a", "i_b"]].values:
    ri, rj = uf.f(i), uf.f(j)
    if ri != rj:
        uf.p[max(ri, rj)] = min(ri, rj)
W["wgroup"] = [uf.f(i) for i in range(N)]
g2p = E_gp2_sp.assign(w_a=W.wgroup1.values[E_gp2_sp.i_a], w_b=W.wgroup1.values[E_gp2_sp.i_b])
g2p = g2p.assign(k=[tuple(sorted(t)) for t in zip(g2p.w_a, g2p.w_b)]).drop_duplicates("k")
_add = D.notes.str.extract(r"additive=(.*?); coarse_type=", expand=False)
pd.DataFrame(
    {
        "record_a": D.record_id.values[g2p.i_a],
        "record_b": D.record_id.values[g2p.i_b],
        "report_a": D.sub_source.values[g2p.i_a],
        "report_b": D.sub_source.values[g2p.i_b],
        "date_a": D.cast_date.astype(str).values[g2p.i_a],
        "date_b": D.cast_date.astype(str).values[g2p.i_b],
        "additive_a": _add.values[g2p.i_a],
        "additive_b": _add.values[g2p.i_b],
        "sp_a": D.sp.values[g2p.i_a],
        "sp_b": D.sp.values[g2p.i_b],
        "cement": D.cement.values[g2p.i_a],
        "water": D.water.values[g2p.i_a],
        "age_d": D.age_d.values[g2p.i_a],
        "fc_MPa": D.fc_MPa.values[g2p.i_a],
    }
).to_csv(os.path.join(DIAG, "gp2_sp_ignored_pairs.csv"), index=False)
log("gp2 sp-ignored within-source edges", len(E_gp2_sp), "| distinct group pairs joined", len(g2p))
log("within-source groups", W.wgroup.nunique(), "rows merged within source", N - W.wgroup.nunique())

# ------------------------------------------------------------------ node-pair corroboration
# Two source nodes are "lineage-corroborated" when their K matches (cement/binder, water, age, |dfc|<=0.05) clearly exceed
# a local chance level. Null = K pairs whose fc differ by 0.95-1.05 MPa (same mix region, different strength): under chance
# n_null ~ 2 * n_match, so ratio = n_match / (n_null/2) ~ 1. Corroborated: n_match >= 3 rows on each side and ratio >= 4,
# or the two nodes carry the same DOI (BCC paper vs its BCC_benchmark re-annotation).
kk = pd.Series(None, index=D.index, dtype=object)
kk[okC] = (
    "C|"
    + D.cement.round().astype("Int64").astype(str)
    + "|"
    + D.water.round().astype("Int64").astype(str)
    + "|"
    + D.age_d.astype(str)
)[okC]
kk[okG] = (
    "G|"
    + D.fly_ash.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.slag.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.water.round().astype("Int64").astype(str)
    + "|"
    + D.age_d.astype(str)
)[okG]
xk = pd.DataFrame({"k": kk, "node": W.node, "fc": D.fc_MPa, "i": D.index})[kk.notna()]
pk = xk.merge(xk, on="k", suffixes=("_a", "_b"))
pk = pk[pk.node_a < pk.node_b]
pk["adfc"] = (pk.fc_a - pk.fc_b).abs()


def _cnt(q):
    return q.groupby(["node_a", "node_b"]).agg(ca=("i_a", "nunique"), cb=("i_b", "nunique"))


NP = (
    _cnt(pk[pk.adfc <= TOL_FC_STRICT + 1e-9])
    .join(_cnt(pk[(pk.adfc >= 0.95) & (pk.adfc <= 1.05)]), rsuffix="_null", how="left")
    .fillna(0)
    .reset_index()
)
NP = NP.rename(columns={"node_a": "n1", "node_b": "n2"})
nkey = W[W.keyable].groupby("node").size()
NP["k1"] = NP.n1.map(nkey)
NP["k2"] = NP.n2.map(nkey)
NP["c"] = np.minimum(NP.ca, NP.cb)
NP["c_null"] = np.minimum(NP.ca_null, NP.cb_null)
NP["frac_smaller"] = np.maximum(NP.ca / NP.k1, NP.cb / NP.k2)
NP["ratio"] = NP.c / np.maximum(NP.c_null / 2, 0.5)
doi = lambda n: n.split("::")[-1].lower() if (n.startswith("BCC::") or n.startswith("BCC_benchmark::")) else None
NP["same_doi"] = [doi(a_) is not None and doi(a_) == doi(b_) for a_, b_ in zip(NP.n1, NP.n2)]
NP["corroborated"] = ((NP.c >= CORR_MIN_ROWS) & (NP.ratio >= CORR_MIN_RATIO)) | NP.same_doi
corr = set(zip(NP.n1[NP.corroborated], NP.n2[NP.corroborated]))
log("node pairs with K matches", len(NP), "corroborated", int(NP.corroborated.sum()))
NP.sort_values("c", ascending=False).to_csv(os.path.join(DIAG, "node_pairs.csv"), index=False)


# ------------------------------------------------------------------ source rank
# (the reason texts are released verbatim in sources.csv, column rank_reason)
def src_rank(origin, sid, level_src):
    s = origin + "::" + sid
    redistrib = {
        "V3_unparsed::MENDELEY_85r7bh4zsz_v1": "full copy of 98583gp5hp (810/810)",
        "DL1027::ZENODO_15313953": "FA-AAC: 100% inside ZENODO_7805018 (and 96% in 7ns5)",
        "BCC_benchmark::ZENODO_22132837": "manual re-annotation of BCC papers",
        "DL1027::PLOSONE_Tran2021_GGBFS": "re-release of BCC paper 10.1016/j.cemconcomp.2007.01.001 data (168/200)",
        "V3::FIGSHARE_7028369": "Figshare redistribution of UCI Yeh 1998 (83% UCI_165)",
    }
    primary = {
        "DL1027::MENDELEY_gp2nvxn6zg_v1": "Sudan UofK lab mix-design reports",
        "DL1027::ZENODO_12200570": "RILEM 3DP interlab specimen data",
        "V3_unparsed::ZENODO_14796002": "single study (seawater), author data",
        "V3_unparsed::ZENODO_13947118": "single study (EPS blocks), author data",
        "V3_unparsed::MENDELEY_4wg28f2352_v1": "single study (SCC-FA), author data",
        "V3_unparsed::ZENODO_4620872": "single study (HS-SCC), author data",
        "V3_unparsed::ZENODO_10553470": "single lab (ConcreteXAI)",
    }
    if MODE == "release" and s in NSC.RANK:
        return NSC.RANK[s]
    if s in redistrib:
        return 4, "redistributed copy: " + redistrib[s]
    if s in primary:
        return 1, "primary: " + primary[s]
    if origin == "V3" and level_src == "study":
        return 1, "primary: single-lab/study public dataset (classified as a study in the earlier library)"
    if origin == "BCC":
        return 2, "literature extraction (BCC, one DOI)"
    if origin in ("V2_public", "V2_external"):
        return 5, "derived: 28 d median aggregate row of the earlier transcription layer"
    if origin in ("V2_public_upstream", "V2_external_upstream"):
        return 3, "article table transcribed in an earlier library version"
    return 3, "compilation (secondary)"


SR = (
    D.groupby(["dataset_origin", "source_id"])
    .agg(rows=("record_id", "size"), level_src=("source_level_src", "first"))
    .reset_index()
)
SR[["rank", "rank_reason"]] = [src_rank(o, s, l) for o, s, l in zip(SR.dataset_origin, SR.source_id, SR.level_src)]
SR["src"] = SR.dataset_origin + "::" + SR.source_id
W["rank"] = W.src.map(SR.set_index("src")["rank"])

# ------------------------------------------------------------------ cross-source edges
C = P[~P.same_src].copy()
na_, nb_ = nodev[C.i_a.values], nodev[C.i_b.values]
C["corrob"] = [((u, v) if u < v else (v, u)) in corr for u, v in zip(na_, nb_)]
C["kind"] = None
C.loc[C.strict & (C.adfc <= TOL_FC_WITHIN + 1e-9) & ((C.n_eq >= MIN_EQ_INFORMATIVE) | C.corrob), "kind"] = (
    "strict_exact"
)
C.loc[
    C.kind.isna() & C.strict & (C.adfc <= TOL_FC_STRICT + 1e-9) & ((C.n_eq >= MIN_EQ_INFORMATIVE) | C.corrob), "kind"
] = "strict_round"
if MODE == "release":
    # release mode (decision 2026-10-29): lineage_relaxed across an SCM hard conflict (some SCM column > 1 kg/m3 on one side,
    # 0 or NA on the other). Variants (env RELAXED_SCM_RULE; compared before the release, which uses gated):
    #   none      no SCM rule (earlier-build behaviour)
    #   literal   block every conflicted relaxed edge
    #   explicit0 block only if the side without the SCM reports it explicitly: raw value 0, or raw NA in a source node that
    #             reports this column elsewhere (blank = not used); a column the node never reports is missing
    #   gated     block unless the node pair has >= RELAXED_GATE_K K-matched rows (default 20)  [release default]
    #   chance    block unless K-matched rows >= max(3, 4 x expected chance matches); expected = (K-equal cross pairs of the
    #             node pair) x q, q = share of |dfc| <= 0.05 among K-equal pairs of uncorroborated node pairs
    #   direction allow only if the SCM side has the better source rank (upstream / primary) than the 0-or-NA side
    RULE = os.environ.get("RELAXED_SCM_RULE", "gated")
    sc_i = [MIX.index(c) for c in clean_rules.SCM]
    ia_, ib_ = C.i_a.values, C.i_b.values
    aa, bb = A[ia_][:, sc_i], A[ib_][:, sc_i]
    RAWS = D_RAW[clean_rules.SCM].values.astype(float)
    ra, rb = RAWS[ia_], RAWS[ib_]
    has = pd.DataFrame(D_RAW[clean_rules.SCM].notna().values, index=D.index).groupby(W.node.values).any()
    ha, hb = has.loc[nodev[ia_]].values, has.loc[nodev[ib_]].values
    pa_, pb_ = np.nan_to_num(aa) > TOL_KG, np.nan_to_num(bb) > TOL_KG
    ca_, cb_ = pa_ & ~pb_, pb_ & ~pa_  # a has the SCM, b not / vice versa
    exb = (rb == 0) | (np.isnan(rb) & hb)
    exa = (ra == 0) | (np.isnan(ra) & ha)
    C["scm_conflict_lit"] = (ca_ | cb_).any(axis=1)
    C["scm_conflict_explicit"] = ((ca_ & exb) | (cb_ & exa)).any(axis=1)
    pc_ = NP.assign(k=list(zip(NP.n1, NP.n2))).set_index("k")
    keyp = [(u, v) if u < v else (v, u) for u, v in zip(na_, nb_)]
    C["pair_c"] = [pc_.c.get(k_, 0) for k_ in keyp]
    rk_ = W["rank"].values
    side_a, side_b = ca_.any(axis=1) & ~cb_.any(axis=1), cb_.any(axis=1) & ~ca_.any(axis=1)
    C["direction_ok"] = (side_a & (rk_[ia_] < rk_[ib_])) | (side_b & (rk_[ib_] < rk_[ia_]))
    lit = C.scm_conflict_lit.values
    if RULE == "none":
        blk = np.zeros(len(C), bool)
    elif RULE == "literal":
        blk = lit
    elif RULE == "explicit0":
        blk = C.scm_conflict_explicit.values
    elif RULE == "gated":
        blk = lit & (C.pair_c.values < int(os.environ.get("RELAXED_GATE_K", CR_STRONG_K)))
    elif RULE == "chance":
        kp = pk[pk.node_a != pk.node_b].groupby(["node_a", "node_b"]).size()  # K-equal cross pairs per node pair
        un = NP[~NP.corroborated]
        unset = set(zip(un.n1, un.n2))
        pku = pk[[(u, v) in unset for u, v in zip(pk.node_a, pk.node_b)]]
        q = float((pku.adfc <= TOL_FC_STRICT + 1e-9).mean()) if len(pku) else 0.0
        expct = np.array([kp.get(k_, 0) * q for k_ in keyp])
        C["expected_chance"] = expct
        blk = lit & ~(C.pair_c.values >= np.maximum(3, 4 * expct))
        log("chance rule: q =", round(q, 4))
    elif RULE == "direction":
        blk = lit & ~C.direction_ok.values
    else:
        raise ValueError(RULE)
    C["scm_conflict"] = blk
    C.loc[C.kind.isna() & C.corrob & (C.strict | C.K_ok) & ~C.scm_conflict, "kind"] = "lineage_relaxed"
    log(
        "lineage_relaxed SCM rule",
        RULE,
        "| candidates blocked by SCM hard conflict:",
        int((C.kind.isna() & C.corrob & C.K_ok & C.scm_conflict).sum()),
    )
    cand = C[C.corrob & C.K_ok & C.scm_conflict_lit & ~C.strict]
    pd.DataFrame(
        {
            "record_a": D.record_id.values[cand.i_a],
            "record_b": D.record_id.values[cand.i_b],
            "node_a": nodev[cand.i_a],
            "node_b": nodev[cand.i_b],
            "pair_c": cand.pair_c.values,
            "explicit_zero": cand.scm_conflict_explicit.values,
            "direction_ok": cand.direction_ok.values,
            "adfc": cand.adfc.values,
            "blocked": cand.scm_conflict.values,
        }
    ).to_csv(os.path.join(DIAG, "relaxed_scm_conflict_candidates.csv"), index=False)
else:
    C.loc[C.kind.isna() & C.corrob & (C.strict | C.K_ok), "kind"] = "lineage_relaxed"
# unaccepted candidates kept for reporting
C["why_not"] = np.where(
    C.kind.notna(),
    "",
    np.where(
        C.strict & (C.adfc <= TOL_FC_STRICT + 1e-9),
        "strict_uninformative_uncorroborated",
        np.where(C.K_ok, "K_only_uncorroborated", "conflict"),
    ),
)
if MODE == "release":
    C.loc[C.kind.isna() & C.corrob & C.K_ok & C.scm_conflict, "why_not"] = "relaxed_blocked_scm_conflict"
log("cross candidates by kind", C.kind.value_counts(dropna=False).to_dict())
log("cross candidates not accepted", C[C.kind.isna()].why_not.value_counts().to_dict())
C.assign(n1=np.minimum(na_, nb_), n2=np.maximum(na_, nb_))[
    C.kind.isin(["strict_exact", "strict_round"]) & ~C.corrob
].groupby(["n1", "n2"]).size().rename("strict_pairs_uncorroborated").sort_values(ascending=False).reset_index().to_csv(
    os.path.join(DIAG, "strict_uncorroborated_pairs.csv"), index=False
)
C.groupby(["kind", "why_not"], dropna=False).size().rename("pairs").reset_index().to_csv(
    os.path.join(DIAG, "edges_summary.csv"), index=False
)
order = {"strict_exact": 1, "strict_round": 2, "lineage_relaxed": 3}
EC = C[C.kind.notna()].assign(o=lambda t: t.kind.map(order), conf=lambda t: t.n_hard + t.n_soft)
EC = EC.sort_values(["o", "adfc", "conf", "n_eq"], ascending=[True, True, True, False])
EP = pd.DataFrame(ptr, columns=["i_a", "i_b", "kind"])


# constrained union-find over within-source groups. Constraints when two clusters would merge:
#   (1) at most one within-source group per source node (a copy is one-to-one; near-identical twins stay apart);
#   (2) no two different non-NA ages in one cluster (only age-imputed edges can violate this).
members = collections.defaultdict(dict)  # root -> {node: wgroup}
ages = {}  # root -> set of non-NA ages
parent = {}


def find(x_):
    r = x_
    while parent[r] != r:
        r = parent[r]
    while parent[x_] != r:
        parent[x_], x_ = r, parent[x_]
    return r


agev = D.age_d.values
for i_, (wg, s) in enumerate(zip(W.wgroup.values, W.node.values)):
    parent.setdefault(wg, wg)
    members[wg][s] = wg
    ages.setdefault(wg, set())
    if not np.isnan(agev[i_]):
        ages[wg].add(float(agev[i_]))
link_type = {}  # wgroup -> first accepted cross edge kind
acc = collections.Counter()
blocked = collections.Counter()
blocked_ex = []


def try_union(i, j, kind):
    gi, gj = W.wgroup.values[i], W.wgroup.values[j]
    ri, rj = find(gi), find(gj)
    if ri == rj:
        acc[kind + "|redundant"] += 1
        return "redundant"
    mi, mj = members[ri], members[rj]
    if set(mi) & set(mj):
        blocked[kind] += 1
        blocked_ex.append((D.record_id[i], D.record_id[j], kind, W.node[i], W.node[j], "one_group_per_node"))
        return "blocked"
    if ages[ri] and ages[rj] and ages[ri] != ages[rj]:
        blocked[kind + "|age_conflict"] += 1
        blocked_ex.append((D.record_id[i], D.record_id[j], kind, W.node[i], W.node[j], "age_conflict"))
        return "age_conflict"
    if len(mi) < len(mj):
        ri, rj, mi, mj = rj, ri, mj, mi
    parent[rj] = ri
    mi.update(mj)
    del members[rj]
    ages[ri] |= ages.pop(rj)
    acc[kind] += 1
    link_type.setdefault(gi, kind)
    link_type.setdefault(gj, kind)
    return "accepted"


EP["outcome"] = [try_union(i, j, k) for i, j, k in EP[["i_a", "i_b", "kind"]].values]
EC["outcome"] = [try_union(i, j, k) for i, j, k in EC[["i_a", "i_b", "kind"]].values]

# ------------------------------------------------------------------ release mode: constant-ratio copies (1/0.85 etc.)
# A copy whose fc was multiplied by a fixed factor (cylinder->cube 1/0.85, unit or specimen conversions) has all
# components equal and the same age, but fc differs by the same ratio for every mix of the node pair. Candidates:
# cross-node row pairs with equal K key and age, all 13 components compatible (strict) with >= MIN_EQ_INFORMATIVE equal
# non-NA components, |ln ratio| >= CR_MIN_ABS_LN. Per node pair the ratio r* with most supporting pairs
# (|fc_a - r* fc_b| <= CR_TOL_MPA) is accepted when >= CR_MIN_MIX distinct mixes support it and support >= CR_MIN_RATIO
# times the background support (95th percentile over a grid of other ratios; look-elsewhere corrected). Edges = supporting pairs; same union constraints.
CRP = pd.DataFrame()
CRN = pd.DataFrame()
if MODE == "release":
    kk2 = pd.Series(None, index=D.index, dtype=object)
    agev_ = D.age_d
    okA = agev_.notna() & (D.fc_MPa > 0) & ~W.flag_aggregated.eq(1)  # a median row is not a copy of one observation
    kk2[okC & okA] = (
        "C|"
        + D.cement.round().astype("Int64").astype(str)
        + "|"
        + D.water.round().astype("Int64").astype(str)
        + "|"
        + agev_.astype(str)
    )[okC & okA]
    kk2[okG & okA] = (
        "G|"
        + D.fly_ash.fillna(0).round().astype(int).astype(str)
        + "|"
        + D.slag.fillna(0).round().astype(int).astype(str)
        + "|"
        + D.water.round().astype("Int64").astype(str)
        + "|"
        + agev_.astype(str)
    )[okG & okA]
    xr = pd.DataFrame({"k": kk2, "i": D.index})[kk2.notna()]
    pr = xr.merge(xr, on="k", suffixes=("_a", "_b"))
    pr = pr[nodev[pr.i_a.values] < nodev[pr.i_b.values]].reset_index(drop=True)  # oriented: node_a < node_b
    ra_, rb_ = pr.i_a.values, pr.i_b.values
    a3, b3 = A[ra_], A[rb_]
    n3a, n3b = np.isnan(a3), np.isnan(b3)
    bo3 = ~n3a & ~n3b
    d3 = np.abs(a3 - b3)
    pr["n_eq"] = (bo3 & (d3 <= TOL_KG + 1e-9)).sum(1)
    pr["n_hard"] = (bo3 & (d3 > TOL_KG + 1e-9)).sum(1)
    pr["n_soft"] = ((n3a & ~n3b & (b3 != 0)) | (n3b & ~n3a & (a3 != 0))).sum(1)
    pr["fa"], pr["fb"] = fc[ra_], fc[rb_]
    pr["d"] = np.log(pr.fa / pr.fb)
    pr["n1"], pr["n2"] = nodev[ra_], nodev[rb_]
    pr = pr[(pr.n_hard == 0) & (pr.n_soft == 0) & (pr.n_eq >= MIN_EQ_INFORMATIVE)].reset_index(drop=True)
    mixkey = D[MIX].round(0).astype(str).agg("|".join, axis=1).values
    rowsN, keepP = [], []
    for (u, v), g in pr.groupby(["n1", "n2"]):
        dv, fa_, fb_ = g.d.values, g.fa.values, g.fb.values
        cand = np.unique(np.round(dv[np.abs(dv) >= CR_MIN_ABS_LN], 4))
        if len(cand) == 0:
            continue
        sup = np.array([(np.abs(fa_ - np.exp(c) * fb_) <= CR_TOL_MPA).sum() for c in cand])
        c0 = cand[sup.argmax()]
        m0 = np.abs(fa_ - np.exp(c0) * fb_) <= CR_TOL_MPA
        c = float(np.median(dv[m0]))
        m = (np.abs(fa_ - np.exp(c) * fb_) <= CR_TOL_MPA) & (np.abs(dv) >= CR_MIN_ABS_LN)
        s = int(m.sum())
        mk_a = mixkey[g.i_a.values]
        nmix = len(set(mk_a[m]))
        # chance level in distinct mixes, corrected for having picked the best of many ratios (look-elsewhere): 95th
        # percentile of the support over a grid of other ratios (|ln r| in [CR_MIN_ABS_LN, 0.4], away from r* by >= 0.01).
        # Dense replicate grids (same mix, same age, several fc) give a high background and are rejected.
        grid = CR_GRID[(np.abs(CR_GRID - c) >= 0.01)]
        bgs = np.array(
            [
                len(set(mk_a[(np.abs(fa_ - np.exp(c_) * fb_) <= CR_TOL_MPA) & (np.abs(dv) >= CR_MIN_ABS_LN)]))
                for c_ in grid
            ]
        )
        chance = float(np.percentile(bgs, 95))
        r_over = nmix / max(chance, 0.5)
        nmix_cand = len(set(mk_a[np.abs(dv) >= CR_MIN_ABS_LN]))
        purity = nmix / max(nmix_cand, 1)
        ok_ = (nmix >= CR_MIN_MIX) and (r_over >= CR_MIN_RATIO) and (purity >= CR_MIN_PURITY)
        rowsN.append(
            dict(
                node_a=u,
                node_b=v,
                n_candidate_pairs=len(g),
                n_candidate_mixes=len(set(mk_a)),
                ln_ratio=round(c, 5),
                ratio=round(float(np.exp(c)), 5),
                support_pairs=s,
                support_mixes=nmix,
                chance_mixes=round(float(chance), 3),
                support_over_chance=round(r_over, 2),
                purity=round(purity, 3),
                accepted=ok_,
            )
        )
        if ok_ and s:
            keepP.append(g[m].assign(ln_ratio=c, r_over=r_over, resid=np.abs(fa_[m] - np.exp(c) * fb_[m])))
    CRN = pd.DataFrame(rowsN).sort_values("support_pairs", ascending=False)
    CRN.to_csv(os.path.join(DIAG, "const_ratio_nodepairs.csv"), index=False)
    if keepP:
        CRP = pd.concat(keepP).sort_values(["r_over", "resid"], ascending=[False, True]).reset_index(drop=True)
        CRP["kind"] = "const_ratio"
        CRP["outcome"] = [try_union(i, j, k) for i, j, k in CRP[["i_a", "i_b", "kind"]].values]
        pd.DataFrame(
            {
                "record_a": D.record_id.values[CRP.i_a],
                "record_b": D.record_id.values[CRP.i_b],
                "node_a": CRP.n1,
                "node_b": CRP.n2,
                "age_d": D.age_d.values[CRP.i_a],
                "fc_a": CRP.fa,
                "fc_b": CRP.fb,
                "ln_ratio_pair": CRP.d.round(5),
                "ln_ratio_nodepair": CRP.ln_ratio.round(5),
                "outcome": CRP.outcome,
            }
        ).to_csv(os.path.join(DIAG, "const_ratio_edges.csv"), index=False)
    log(
        "const_ratio: node pairs evaluated",
        len(CRN),
        "accepted",
        int(CRN.accepted.sum()) if len(CRN) else 0,
        "| edges",
        CRP.outcome.value_counts().to_dict() if len(CRP) else {},
    )

# ------------------------------------------------------------------ age-imputed edges (one side has no age)
# Several no-age compilations (npwgdyy4np, b5s8, 16400488, 4wg2 ...) are copies of observations whose age is reported
# elsewhere (the earlier transcription layer even stamped "28D" on them). Match on (cement/binder, water, fc) ignoring
# age, only between a no-age row and an aged row, only for corroborated node pairs (same null-ratio test on the age-free
# key), and never into a cluster that already holds a different age. Processed last; aged partner of better source rank first.
kna = pd.Series(None, index=D.index, dtype=object)
kna[okC] = ("C|" + D.cement.round().astype("Int64").astype(str) + "|" + D.water.round().astype("Int64").astype(str))[
    okC
]
kna[okG] = (
    "G|"
    + D.fly_ash.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.slag.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.water.round().astype("Int64").astype(str)
)[okG]
xa = pd.DataFrame({"k": kna, "node": W.node, "fc": D.fc_MPa, "i": D.index})[kna.notna()]
qa_ = xa[D.age_d[xa.index].isna()]
qb_ = xa[D.age_d[xa.index].notna()]
PA = qa_.merge(qb_, on="k", suffixes=("_a", "_b"))
PA = PA[PA.node_a != PA.node_b]
PA["adfc"] = (PA.fc_a - PA.fc_b).abs()


def _cnt2(q):
    return q.groupby(["node_a", "node_b"]).agg(ca=("i_a", "nunique"), cb=("i_b", "nunique"))


NPA = (
    _cnt2(PA[PA.adfc <= TOL_FC_STRICT + 1e-9])
    .join(_cnt2(PA[(PA.adfc >= 0.95) & (PA.adfc <= 1.05)]), rsuffix="_null", how="left")
    .fillna(0)
)
NPA["c"] = np.minimum(NPA.ca, NPA.cb)
NPA["ratio"] = NPA.c / np.maximum(np.minimum(NPA.ca_null, NPA.cb_null) / 2, 0.5)
NPA["corroborated"] = (NPA.c >= CORR_MIN_ROWS) & (NPA.ratio >= CORR_MIN_RATIO)
NPA.reset_index().sort_values("c", ascending=False).to_csv(
    os.path.join(DIAG, "node_pairs_age_imputed.csv"), index=False
)
corrA = set(NPA.index[NPA.corroborated])
PA = PA[
    (PA.adfc <= TOL_FC_RELAX + 1e-9) & pd.Series(list(zip(PA.node_a, PA.node_b)), index=PA.index).isin(corrA)
].copy()
ia2, ib2 = PA.i_a.values, PA.i_b.values
a2, b2 = A[ia2], A[ib2]
na2, nb2 = np.isnan(a2), np.isnan(b2)
bo2 = ~na2 & ~nb2
d2 = np.abs(a2 - b2)
PA["n_hard"] = (bo2 & (d2 > TOL_KG + 1e-9)).sum(1)
PA["n_soft"] = ((na2 & ~nb2 & (b2 != 0)) | (nb2 & ~na2 & (a2 != 0))).sum(1)
PA["strict"] = (PA.n_hard == 0) & (PA.n_soft == 0) & (PA.adfc <= TOL_FC_STRICT + 1e-9)
PA["kind"] = np.where(PA.strict, "age_imputed_strict", "age_imputed_relaxed")
PA = PA.assign(o=(~PA.strict).astype(int), conf=PA.n_hard + PA.n_soft)
log("age-imputed candidate pairs (corroborated node pairs)", len(PA), "node pairs corroborated", len(corrA))
PA["rank_b"] = W["rank"].values[ib2]
PA = PA.sort_values(["rank_b", "o", "adfc", "conf"])  # trust the age of the better-ranked source first
PA["outcome"] = [try_union(i, j, k) for i, j, k in PA[["i_a", "i_b", "kind"]].values]
age_conf_rows = set(PA.i_b[PA.outcome.eq("age_conflict")]) - set(PA.i_b[PA.outcome.isin(["accepted", "redundant"])])
log(
    "age-imputed edges:",
    PA.groupby(["kind", "outcome"]).size().to_dict(),
    "| aged rows refused for age conflict:",
    len(age_conf_rows),
)
# ------------------------------------------------------------------ release mode: constant-ratio copies where one side has no age
# (decision 2026-10-29; e.g. MENDELEY_npwgdyy4np stores 0.85 x BCC values without age). Same evidence as const_ratio:
# all 13 components compatible with >= MIN_EQ_INFORMATIVE equal non-NA components, ratio constant on >= CR_MIN_MIX distinct
# mixes, >= CR_MIN_RATIO x look-elsewhere background, purity >= CR_MIN_PURITY; the age-less side is not required to match an
# age (key without age). Node pairs are ordered (age-less node, aged node). Processed after the age-imputed edges.
CRN2 = pd.DataFrame()
CRP2 = pd.DataFrame()
if MODE == "release":
    okv = kna.notna() & (D.fc_MPa > 0) & ~W.flag_aggregated.eq(1)
    xn = pd.DataFrame({"k": kna, "i": D.index})[okv]
    agd = D.age_d.notna().values
    q2 = xn[~agd[xn.i.values]].merge(xn[agd[xn.i.values]], on="k", suffixes=("_a", "_b"))
    q2 = q2[nodev[q2.i_a.values] != nodev[q2.i_b.values]].reset_index(drop=True)
    ra2, rb2 = q2.i_a.values, q2.i_b.values
    a4, b4 = A[ra2], A[rb2]
    n4a, n4b = np.isnan(a4), np.isnan(b4)
    bo4 = ~n4a & ~n4b
    d4 = np.abs(a4 - b4)
    q2["n_eq"] = (bo4 & (d4 <= TOL_KG + 1e-9)).sum(1)
    q2["n_bad"] = (bo4 & (d4 > TOL_KG + 1e-9)).sum(1) + ((n4a & ~n4b & (b4 != 0)) | (n4b & ~n4a & (a4 != 0))).sum(1)
    q2["fa"], q2["fb"] = fc[ra2], fc[rb2]
    q2["d"] = np.log(q2.fa / q2.fb)
    q2["n1"], q2["n2"] = nodev[ra2], nodev[rb2]
    q2 = q2[(q2.n_bad == 0) & (q2.n_eq >= MIN_EQ_INFORMATIVE)].reset_index(drop=True)
    rows2, keep2 = [], []
    for (u, v), g in q2.groupby(["n1", "n2"]):
        dv, fa_, fb_ = g.d.values, g.fa.values, g.fb.values
        cand = np.unique(np.round(dv[np.abs(dv) >= CR_MIN_ABS_LN], 4))
        if len(cand) == 0:
            continue
        mk_a = mixkey[g.i_a.values]
        sup = np.array([len(set(mk_a[np.abs(fa_ - np.exp(c) * fb_) <= CR_TOL_MPA])) for c in cand])
        c0 = cand[sup.argmax()]
        m0 = np.abs(fa_ - np.exp(c0) * fb_) <= CR_TOL_MPA
        c = float(np.median(dv[m0]))
        m = (np.abs(fa_ - np.exp(c) * fb_) <= CR_TOL_MPA) & (np.abs(dv) >= CR_MIN_ABS_LN)
        nmix = len(set(mk_a[m]))
        grid = CR_GRID[(np.abs(CR_GRID - c) >= 0.01)]
        bgs = np.array(
            [
                len(set(mk_a[(np.abs(fa_ - np.exp(c_) * fb_) <= CR_TOL_MPA) & (np.abs(dv) >= CR_MIN_ABS_LN)]))
                for c_ in grid
            ]
        )
        chance = float(np.percentile(bgs, 95))
        r_over = nmix / max(chance, 0.5)
        purity = nmix / max(len(set(mk_a[np.abs(dv) >= CR_MIN_ABS_LN])), 1)
        ok_ = (nmix >= CR_MIN_MIX) and (r_over >= CR_MIN_RATIO) and (purity >= CR_MIN_PURITY)
        rows2.append(
            dict(
                node_noage=u,
                node_aged=v,
                n_candidate_pairs=len(g),
                ln_ratio=round(c, 5),
                ratio=round(float(np.exp(c)), 5),
                support_pairs=int(m.sum()),
                support_mixes=nmix,
                chance_mixes=round(chance, 3),
                support_over_chance=round(r_over, 2),
                purity=round(purity, 3),
                accepted=ok_,
            )
        )
        if ok_:
            keep2.append(g[m].assign(ln_ratio=c, r_over=r_over, resid=np.abs(fa_[m] - np.exp(c) * fb_[m])))
    CRN2 = pd.DataFrame(rows2)
    if len(CRN2):
        CRN2 = CRN2.sort_values("support_mixes", ascending=False)
    CRN2.to_csv(os.path.join(DIAG, "const_ratio_noage_nodepairs.csv"), index=False)
    if keep2:
        CRP2 = pd.concat(keep2).sort_values(["r_over", "resid"], ascending=[False, True]).reset_index(drop=True)
        CRP2["kind"] = "const_ratio_noage"
        CRP2["outcome"] = [try_union(i, j, k) for i, j, k in CRP2[["i_a", "i_b", "kind"]].values]
        pd.DataFrame(
            {
                "record_noage": D.record_id.values[CRP2.i_a],
                "record_aged": D.record_id.values[CRP2.i_b],
                "node_noage": CRP2.n1,
                "node_aged": CRP2.n2,
                "age_aged": D.age_d.values[CRP2.i_b],
                "fc_noage": CRP2.fa,
                "fc_aged": CRP2.fb,
                "ln_ratio_pair": CRP2.d.round(5),
                "ln_ratio_nodepair": CRP2.ln_ratio.round(5),
                "outcome": CRP2.outcome,
            }
        ).to_csv(os.path.join(DIAG, "const_ratio_noage_edges.csv"), index=False)
    log(
        "const_ratio_noage: node pairs evaluated",
        len(CRN2),
        "accepted",
        int(CRN2.accepted.sum()) if len(CRN2) else 0,
        "| edges",
        CRP2.outcome.value_counts().to_dict() if len(CRP2) else {},
    )
log("cross edges accepted", dict(acc))
log("cross edges blocked", dict(blocked))
pd.DataFrame(blocked_ex, columns=["record_a", "record_b", "kind", "node_a", "node_b", "why"]).to_csv(
    os.path.join(DIAG, "blocked_edges.csv"), index=False
)
W["root"] = [find(g_) for g_ in W.wgroup]

# ------------------------------------------------------------------ exclude reasons (row level)
ex = pd.DataFrame(index=D.index)
ex["replicate_stats_inconsistent"] = ln.str.contains(_P.LINEAGE_MARK_REPLICATE_STATS)
ex["augmented"] = ln.str.startswith(_P.LINEAGE_MARK_AUGMENTED)
ex["median_row"] = W.flag_aggregated.eq(1)
ex["parse_dup"] = W.flag_parse_dup.eq(1)
ex["flag_error"] = W.flag_error.eq(1)
ex["age_conflict"] = D.index.isin(age_conf_rows)
ex["no_age"] = D.age_d.isna()
ex["no_mix_kg"] = ~W.has_mix  # recomputed on the cleaned columns
ex["scm_unknown"] = relabel.nodes(W.src).isin(clean_rules.SCM_C)  # class C sources: SCM used, amount/type unknown
EXCL_ORDER = list(ex.columns)
W["exclude_reason"] = ex.apply(lambda r: ";".join(c for c in EXCL_ORDER if r[c]) or None, axis=1)
W["hard_excl"] = ex[
    ["replicate_stats_inconsistent", "augmented", "median_row", "parse_dup", "flag_error", "age_conflict"]
].any(axis=1)

# ------------------------------------------------------------------ representative per cluster
role_o = {"original": 0, "partial_overlap": 1, "transcription": 3}
W["role_o"] = D.lineage_role.map(role_o).fillna(2)
W["n_desc"] = D_RAW[DESCRIPTIVE].notna().sum(axis=1)  # raw values: imputed zeros are not information
assert set(D.build_part.dropna()) <= set(_P.BUILD_PART_NAMES.values()) | {_P.EARLIER_LIBRARY}  # set in stack_input.py
W["in_earlier_library"] = D.build_part.eq(_P.EARLIER_LIBRARY)
W["tier_o"] = D.tier.map({"A": 0, "B": 1, "C": 2, "D": 3}).fillna(4)
W["record_id"] = D.record_id
W["age_na"] = D.age_d.isna()
# after rank: gp2 is rank 1, so this only reorders gp2 rows among themselves (clusters with other sources keep their representatives)
W["g2_no_add"] = relabel.nodes(W.src).eq(clean_rules.GP2) & ~D.clean_flags.fillna("").str.contains("gp2_sp_converted")
S = W.sort_values(
    [
        "root",
        "hard_excl",
        "age_na",
        "rank",
        "g2_no_add",
        "role_o",
        "n_desc",
        "in_earlier_library",
        "tier_o",
        "record_id",
    ],
    ascending=[True, True, True, True, True, True, False, False, True, True],
)
rep_idx = S.drop_duplicates("root")[["root"]].reset_index().set_index("root")["index"]
W["rep_i"] = W.root.map(rep_idx)
# cluster ids ordered by representative row position
rep_sorted = np.sort(rep_idx.values)
oc_id = {r: f"OC{k + 1:06d}" for k, r in enumerate(rep_sorted)}
W["obs_cluster"] = W.rep_i.map(oc_id)
W["rep_record_id"] = D.record_id.values[W.rep_i.values]
W["is_rep"] = W.index == W.rep_i
W["link_type"] = np.where(W.is_rep, "rep", W.wgroup.map(link_type).fillna("within_source"))
# rows that joined their representative only through a gp2 sp-ignored edge
g2l = ~W.is_rep & W.link_type.eq("within_source") & (W.wgroup1.values != W.wgroup1.values[W.rep_i.values])
W.loc[g2l, "link_type"] = "gp2_sp_ignored"
log("obs clusters", W.obs_cluster.nunique())

# ------------------------------------------------------------------ source-level clusters
nodes = sorted(W.node.unique())
nsz = W.groupby("node").size()
sh = W[["obs_cluster", "node"]].drop_duplicates()
multi = sh[sh.obs_cluster.duplicated(keep=False)]
ec = collections.Counter()
for oc, g_ in multi.groupby("obs_cluster").node:
    ns = sorted(g_)
    for k1 in range(len(ns)):
        for k2 in range(k1 + 1, len(ns)):
            ec[(ns[k1], ns[k2])] += 1
SE = pd.DataFrame([(u, v, c) for (u, v), c in ec.items()], columns=["node_a", "node_b", "shared_obs"])
SE["n_a"] = SE.node_a.map(nsz)
SE["n_b"] = SE.node_b.map(nsz)
SE["frac_smaller"] = SE.shared_obs / np.minimum(SE.n_a, SE.n_b)
SE["edge"] = ((SE.shared_obs >= SC_MIN_SHARED) & ((SE.frac_smaller >= SC_MIN_FRAC) | (SE.shared_obs >= SC_MIN_ABS))) | (
    SE.frac_smaller >= SC_MIN_CONTAINED
)
SE.sort_values("shared_obs", ascending=False).to_csv(os.path.join(DIAG, "source_edges.csv"), index=False)
sp_ = {n_: n_ for n_ in nodes}


def sfind(x_):
    while sp_[x_] != x_:
        sp_[x_] = sp_[sp_[x_]]
        x_ = sp_[x_]
    return x_


for u, v in SE.loc[SE.edge, ["node_a", "node_b"]].values:
    sp_[sfind(u)] = sfind(v)
sroot = {n_: sfind(n_) for n_ in nodes}
# ids: SC#### by cluster size
csize = W.groupby(W.node.map(sroot)).size().sort_values(ascending=False)
sc_id = {r: f"SC{k + 1:04d}" for k, r in enumerate(csize.index)}
W["source_cluster_row"] = W.node.map(sroot).map(sc_id)
log("source nodes", len(nodes), "source-level edges", int(SE.edge.sum()), "source clusters", len(sc_id))
# sensitivity of the number of source clusters to the thresholds
sens = []
for mn, fr, ab, ct in [
    (3, 0.10, 100, 0.5),
    (3, 0.10, 100, 9),
    (3, 0.05, 100, 0.5),
    (3, 0.20, 10**9, 0.5),
    (10, 0.50, 10**9, 9),
    (1, 0.0, 0, 9),
]:
    e_ = ((SE.shared_obs >= mn) & ((SE.frac_smaller >= fr) | (SE.shared_obs >= ab))) | (SE.frac_smaller >= ct)
    pp = {n_: n_ for n_ in nodes}

    def f2(x_):
        while pp[x_] != x_:
            pp[x_] = pp[pp[x_]]
            x_ = pp[x_]
        return x_

    for u, v in SE.loc[e_, ["node_a", "node_b"]].values:
        pp[f2(u)] = f2(v)
    rr = pd.Series({n_: f2(n_) for n_ in nodes})
    big = W.node.map(rr).value_counts()
    sens.append(
        dict(
            min_shared=mn,
            min_frac=fr,
            or_abs=ab if ab < 10**9 else "-",
            or_contained=ct if ct <= 1 else "-",
            clusters=rr.nunique(),
            largest_rows=int(big.iloc[0]),
            largest_share=round(big.iloc[0] / N, 3),
        )
    )
SENS = pd.DataFrame(sens)
log(SENS.to_string())

# ------------------------------------------------------------------ assemble outputs
W["n_members"] = W.groupby("obs_cluster").record_id.transform("size")
mem_ids = W.groupby("obs_cluster").record_id.agg(lambda s: ";".join(s))
mem_src = W.groupby("obs_cluster").src.agg(lambda s: ";".join(sorted(set(s))))
mem_link = W.groupby("obs_cluster").link_type.agg(lambda s: ";".join(sorted(set(s) - {"rep"})) or None)
R = D.loc[W.is_rep].copy()
Wr = W.loc[W.is_rep]
R["obs_cluster"] = Wr.obs_cluster.values
R["source_cluster"] = Wr.source_cluster_row.values
R["source_node"] = Wr.node.values
R["n_members"] = Wr.n_members.values
R["member_record_ids"] = Wr.obs_cluster.map(mem_ids).values
R["member_sources"] = Wr.obs_cluster.map(mem_src).values
R["merge_evidence"] = Wr.obs_cluster.map(mem_link).values
R["rep_rank"] = Wr["rank"].values
R["exclude_reason"] = Wr.exclude_reason.values
R["is_private"] = ~R.dataset_origin.isin(PUBLIC).values  # always False: input is checked at load time
R["cluster_has_private"] = Wr.obs_cluster.map(
    W.assign(p=~D.dataset_origin.isin(PUBLIC)).groupby("obs_cluster").p.any()
).values
R = R.reset_index(drop=True)
assert len(R) == W.obs_cluster.nunique() and R.record_id.isin(D.record_id).all()
R.to_parquet(os.path.join(OUT, "records.parquet"), index=False)
R.to_csv(os.path.join(OUT, "records.csv"), index=False)
M = pd.DataFrame(
    {
        "record_id": D.record_id,
        "dataset_origin": D.dataset_origin,
        "source_id": D.source_id,
        "build_part": D.build_part,
        "source_node": W.node,
        "obs_cluster": W.obs_cluster,
        "rep_record_id": W.rep_record_id,
        "is_rep": W.is_rep,
        "link_type": W.link_type,
        "source_rank": W["rank"],
        "source_cluster": W.source_cluster_row,
        "exclude_reason_row": W.exclude_reason,
    }
)
assert len(M) == N
M.to_csv(os.path.join(OUT, "members.csv"), index=False)
if MODE == "release":
    ro = S.groupby("root").cumcount() + 1  # priority order inside the cluster (1 = representative)
    MX = pd.DataFrame(
        {
            "record_id": D.record_id,
            "obs_cluster": W.obs_cluster,
            "rep_order": ro.reindex(W.index).values,
            "hard_excl": W.hard_excl,
            "age_na": W.age_na,
            "rank": W["rank"],
            "n_desc": W.n_desc,
            "exclude_reason_row": W.exclude_reason,
        }
    )
    MX.to_csv(os.path.join(OUT, "members_ext.csv"), index=False)
SR = SR.merge(W.groupby("src").agg(reps=("is_rep", "sum")).reset_index(), on="src")
SR.sort_values(["rank", "dataset_origin", "source_id"]).to_csv(os.path.join(OUT, "source_rank.csv"), index=False)
# source clusters table
fam = D.groupby(W.node).material_family.agg(lambda s: s.mode().iloc[0])
orig = D.groupby(W.node).dataset_origin.first()
SCt = []
for r_, g_ in W.groupby("source_cluster_row"):
    nds = sorted(g_.node.unique())
    fams = sorted(set(fam[n_] for n_ in nds))
    SCt.append(
        dict(
            source_cluster=r_,
            n_nodes=len(nds),
            rows_raw=len(g_),
            rows_rep=int(g_.is_rep.sum()),
            n_origins=len(set(orig[n_] for n_ in nds)),
            origins=";".join(sorted(set(orig[n_] for n_ in nds))),
            families=";".join(fams),
            cross_family=len(fams) > 1,
            has_private=bool((~D.dataset_origin[g_.index].isin(PUBLIC)).any()),
            nodes=";".join(f"{n_}({nsz[n_]})" for n_ in sorted(nds, key=lambda n_: -nsz[n_])),
        )
    )
SCt = pd.DataFrame(SCt).sort_values("rows_raw", ascending=False)
SCt.to_csv(os.path.join(OUT, "source_clusters.csv"), index=False)
SENS.to_csv(os.path.join(DIAG, "source_cluster_sensitivity.csv"), index=False)

# ------------------------------------------------------------------ known-copy check (documented copies)
C["outcome"] = EC["outcome"].reindex(C.index)
L = pd.concat(
    [
        C[["i_a", "i_b", "kind", "why_not", "outcome"]],
        C[["i_b", "i_a", "kind", "why_not", "outcome"]].rename(columns={"i_b": "i_a", "i_a": "i_b"}),
    ],
    ignore_index=True,
)
rr_ = lambda v, n: v.round(n).map(lambda z: "NA" if pd.isna(z) else repr(float(z)))
Kp = pd.Series(None, index=D.index, dtype=object)
Kp[okC] = ("C|" + rr_(D.cement, 0) + "|" + rr_(D.water, 0) + "|" + rr_(D.age_d, 1) + "|" + rr_(D.fc_MPa, 1))[okC]
Kp[okG] = (
    "G|"
    + rr_(D.fly_ash.fillna(0), 0)
    + "|"
    + rr_(D.slag.fillna(0), 0)
    + "|"
    + rr_(D.water, 0)
    + "|"
    + rr_(D.age_d, 1)
    + "|"
    + rr_(D.fc_MPa, 1)
)[okG]
ocl = W.obs_cluster


def check(name, mA, mB, note=""):
    A_ = D.index[mA]
    Bset = set(D.index[mB])
    cl_B = set(ocl[mB])
    cap = ocl[A_].isin(cl_B)
    kB = set(Kp[mB].dropna())
    kexp = Kp[A_].isin(kB)
    unc = A_[~cap.values & kexp.values]
    reasons = collections.Counter()
    if len(unc):
        l = L[L.i_a.isin(set(unc)) & L.i_b.isin(Bset)]
        pri = {"blocked": 0, "K_only_uncorroborated": 1, "strict_uninformative_uncorroborated": 2, "conflict": 3}
        l = l.assign(r=np.where(l.outcome.eq("blocked"), "blocked", l.why_not.fillna("")))
        best = l.assign(p=l.r.map(pri).fillna(9)).sort_values("p").drop_duplicates("i_a").set_index("i_a").r
        for u in unc:
            reasons[best.get(u, "no_candidate(|dfc|>0.1 or rounding)")] += 1
    return dict(
        check=name,
        rows_A=len(A_),
        K_expected=int(kexp.sum()),
        captured=int(cap.sum()),
        captured_of_K_expected=int((cap.values & kexp.values).sum()),
        capture_rate_vs_K=round((cap.values & kexp.values).sum() / max(kexp.sum(), 1), 3),
        missed_K_rows_reasons="; ".join(f"{k}={v}" for k, v in reasons.most_common()),
        note=note,
    )


S_ = W.src
KC = []
KC.append(
    check(
        "85r7 in 98583 (UHPC full copy)",
        S_.eq("V3_unparsed::MENDELEY_85r7bh4zsz_v1"),
        S_.eq("V3::MENDELEY_98583gp5hp_v1"),
    )
)
KC.append(check("FA-AAC 15313953 in 7805018", S_.eq("DL1027::ZENODO_15313953"), S_.eq("V3::ZENODO_7805018")))
KC.append(check("FA-AAC 15313953 in 7ns5", S_.eq("DL1027::ZENODO_15313953"), S_.eq("V3::MENDELEY_7ns5bvy6ry_v1")))
bccd = set(D.source_id[D.dataset_origin.eq("BCC")])
mBB = D.dataset_origin.eq("BCC_benchmark") & D.row_source_id.isin(bccd)
# same-DOI capture for BCC_benchmark: cluster must contain a BCC row with the same DOI
bb_cap = (
    [
        any(D.source_id[j] == D.row_source_id[i] and D.dataset_origin[j] == "BCC" for j in W.index[ocl == ocl[i]])
        for i in D.index[mBB]
    ]
    if False
    else None
)
oc_doi = set(zip(ocl[D.dataset_origin.eq("BCC")], D.source_id[D.dataset_origin.eq("BCC")]))
bbA = D.index[mBB]
bbcap = np.array([(ocl[i], D.row_source_id[i]) in oc_doi for i in bbA])
kbb = set(zip(Kp[D.dataset_origin.eq("BCC")], D.source_id[D.dataset_origin.eq("BCC")]))
bbk = np.array([(Kp[i], D.row_source_id[i]) in kbb for i in bbA])
KC.append(
    dict(
        check="BCC_benchmark in BCC (same DOI)",
        rows_A=len(bbA),
        K_expected=int(bbk.sum()),
        captured=int(bbcap.sum()),
        captured_of_K_expected=int((bbcap & bbk).sum()),
        capture_rate_vs_K=round((bbcap & bbk).sum() / max(bbk.sum(), 1), 3),
        missed_K_rows_reasons="",
        note=f"benchmark rows whose DOI is in BCC: {int(mBB.sum())}; any-BCC capture: "
        f"{int(ocl[bbA].isin(set(ocl[D.dataset_origin.eq('BCC')])).sum())}",
    )
)
KC.append(
    check(
        "Tran 2021 in BCC cemconcomp.2007.01.001",
        S_.eq("DL1027::PLOSONE_Tran2021_GGBFS"),
        S_.eq("BCC::10.1016/j.cemconcomp.2007.01.001"),
    )
)
KC.append(
    check(
        "BCC conbuildmat.2010.04.015 in Unal SCC core",
        S_.eq("BCC::10.1016/j.conbuildmat.2010.04.015"),
        S_.eq("DL1027::ZENODO_23397622_core"),
    )
)
KC.append(check("Unal SCC core in any BCC paper", S_.eq("DL1027::ZENODO_23397622_core"), D.dataset_origin.eq("BCC")))
KC.append(check("15473351 in 98583 (UHPC)", S_.eq("V3::ZENODO_15473351"), S_.eq("V3::MENDELEY_98583gp5hp_v1")))
KC.append(check("21051633 in 15473351 (UHPC)", S_.eq("V3::ZENODO_21051633"), S_.eq("V3::ZENODO_15473351")))
KC.append(
    check(
        "V2pub_up UHPC_AUX in czb7",
        S_.eq("V2_public_upstream::UHPC_GLOBAL_2025_V2_AUX"),
        S_.eq("V3::MENDELEY_czb7ww5pkz_v2"),
    )
)
KC.append(
    check(
        "V2pub UHPC_AUX (median) in czb7",
        S_.eq("V2_public::UHPC_GLOBAL_2025_V2_AUX"),
        S_.eq("V3::MENDELEY_czb7ww5pkz_v2"),
    )
)
KC.append(
    check(
        "dd62 v2 in earlier-library UHPC sets (98583/15473351/czb7/transcription)",
        S_.eq("V3_unparsed::MENDELEY_dd62d5hyzr_v2"),
        S_.isin(
            [
                "V3::MENDELEY_98583gp5hp_v1",
                "V3::ZENODO_15473351",
                "V3::MENDELEY_czb7ww5pkz_v2",
                "V2_public_upstream::UHPC_GLOBAL_2025_V2_AUX",
            ]
        ),
    )
)
mv3 = ln.str.startswith("same obs as MENDELEY_dd62d5hyzr_v2")
KC.append(
    check(
        "dd62 v3 -> v2 (pointer)",
        mv3,
        S_.eq("V3_unparsed::MENDELEY_dd62d5hyzr_v2"),
        "no mix in v3: K not defined, pointer only",
    )
)
KC.append(check("7805018 in 7ns5 (AAC)", S_.eq("V3::ZENODO_7805018"), S_.eq("V3::MENDELEY_7ns5bvy6ry_v1")))
KC.append(check("36m9 GPC in 7ns5", S_.eq("V3::MENDELEY_36m95n7294_v1"), S_.eq("V3::MENDELEY_7ns5bvy6ry_v1")))
KC.append(
    check(
        "V2ext_up GPC_274 in 36m9",
        S_.eq("V2_external_upstream::ADDED_GPC_274_28D"),
        S_.eq("V3::MENDELEY_36m95n7294_v1"),
    )
)
KC.append(check("36m9 in 7805018", S_.eq("V3::MENDELEY_36m95n7294_v1"), S_.eq("V3::ZENODO_7805018")))
KC.append(
    check("V2pub_up UCI in FIGSHARE_7028369", S_.eq("V2_public_upstream::UCI_Yeh_1998"), S_.eq("V3::FIGSHARE_7028369"))
)
KC.append(check("UCI_165 in 7ns5", S_.eq("V3::UCI_165"), S_.eq("V3::MENDELEY_7ns5bvy6ry_v1")))
KC.append(check("BCC cscm.2024.e03868 in UCI_165", S_.eq("BCC::10.1016/j.cscm.2024.e03868"), S_.eq("V3::UCI_165")))
KC.append(
    check(
        "V2pub_up GUANGXI in zrsb",
        S_.eq("V2_public_upstream::DATA_002_GUANGXI_2024_NormalConcrete"),
        S_.eq("V3::MENDELEY_zrsbhndz9f_v1"),
    )
)
KC.append(
    check(
        "V2pub_up HPC_2024 in FIGSHARE_25139018",
        S_.eq("V2_public_upstream::FIGSHARE_HPC_2024"),
        S_.eq("V3::FIGSHARE_25139018"),
    )
)
KC.append(
    check("FIGSHARE_31792477 in wc898 (RAC)", S_.eq("V3::FIGSHARE_31792477"), S_.eq("V3::MENDELEY_wc898ff5pj_v2"))
)
KC.append(
    check(
        "V2ext_up GLOBAL_SCM in V2pub GLOBAL_SCM",
        S_.eq("V2_external_upstream::ADDED_GLOBAL_SCM_28D"),
        S_.eq("V2_public::ADDED_GLOBAL_SCM_28D"),
    )
)
KC.append(
    check(
        "V2_public medians in V2_public_upstream",
        D.dataset_origin.eq("V2_public"),
        D.dataset_origin.eq("V2_public_upstream"),
        "median equals a raw row only for odd group sizes",
    )
)
KC.append(
    check(
        "V2_external medians in V2_external_upstream",
        D.dataset_origin.eq("V2_external"),
        D.dataset_origin.eq("V2_external_upstream"),
        "median equals a raw row only for odd group sizes",
    )
)
pdm = W.flag_parse_dup.eq(1)
pd_cap = ocl[pdm].isin(set(ocl[W.flag_parse_dup.eq(0)]))
KC.append(
    dict(
        check="earlier-library parse_dup rows merged with an unflagged row",
        rows_A=int(pdm.sum()),
        K_expected=np.nan,
        captured=int(pd_cap.sum()),
        captured_of_K_expected=np.nan,
        capture_rate_vs_K=round(pd_cap.mean(), 3),
        missed_K_rows_reasons="",
        note="FIGSHARE_25690489 group means; vcnngh concatenation",
    )
)
g2 = S_.eq("DL1027::MENDELEY_gp2nvxn6zg_v1")
KC.append(
    dict(
        check="gp2nvxn6zg within-source (sheet copies)",
        rows_A=int(g2.sum()),
        K_expected=np.nan,
        captured=int(g2.sum() - ocl[g2].nunique()),
        captured_of_K_expected=np.nan,
        capture_rate_vs_K=np.nan,
        missed_K_rows_reasons="",
        note=f"distinct obs clusters {ocl[g2].nunique()} (raw table: ~1,207 distinct mix+age+fc keys)",
    )
)
ta = fl(D.tierA_one).eq(1)
Kt = Kp[ta]
nsA = pd.DataFrame({"K": Kt, "s": S_[ta]}).dropna().groupby("K").s.nunique()
resA = ta & Kp.map(nsA).gt(1)
KC.append(
    dict(
        check="earlier-library tier A residual cross-source dups",
        rows_A=int(resA.sum()),
        K_expected=int(resA.sum()),
        captured=int(ocl[resA].map(ocl[ta].value_counts()).gt(1).sum()),
        captured_of_K_expected=np.nan,
        capture_rate_vs_K=round(ocl[resA].map(ocl[ta].value_counts()).gt(1).mean(), 3),
        missed_K_rows_reasons="",
        note="rows whose cluster holds >=2 tierA_one rows",
    )
)
KC = pd.DataFrame(KC)
KC.to_csv(os.path.join(DIAG, "known_copies.csv"), index=False)
log(KC.drop(columns=["note"]).to_string())


# ------------------------------------------------------------------ diagnostics for summary
def tab_counts(by):
    g_ = pd.DataFrame({"by": by, "rep": W.is_rep}).groupby("by").agg(raw=("rep", "size"), reps=("rep", "sum"))
    g_["merged_away"] = g_.raw - g_.reps
    return g_


diag = {}
diag["by_part"] = tab_counts(D.build_part)
diag["by_origin"] = tab_counts(D.dataset_origin)
er = R.exclude_reason.fillna("NA")
diag["excl"] = pd.Series(
    {k: int(R.exclude_reason.fillna("").str.contains(k).sum()) for k in EXCL_ORDER}
    | {"(none)": int(R.exclude_reason.isna().sum())}
)
diag["nmem"] = R.n_members.value_counts().sort_index()
json.dump(
    {
        "version": "rules " + MODE,
        "n_core_complete": int(R.core_complete.sum()),
        "n_clean_core_complete": int((R.exclude_reason.isna() & R.core_complete).sum()),
        "n_raw": N,
        "n_rep": int(len(R)),
        "n_obs_clusters": int(W.obs_cluster.nunique()),
        "n_source_clusters": len(sc_id),
        "n_clean": int(R.exclude_reason.isna().sum()),
    },
    open(os.path.join(DIAG, "counts.json"), "w"),
    indent=1,
)
for k, v in diag.items():
    log("== ", k)
    log(v.to_string())
LOGF.close()
