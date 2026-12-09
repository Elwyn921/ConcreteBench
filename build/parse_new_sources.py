"""Stage 0b: parse the 2026-10-29 deposits into the schema of the earlier raw table -> work/new_sources_raw.parquet + work/new_sources_ingest.csv

Raw principle (as in the earlier raw table): column mapping and unit conversion only; no cleaning, no imputation, no row dropped
except rows that carry no compressive strength, and SH041's UCI copies (Yeh 1998 + Yeh 2007 rows are stripped first).
Reads downloaded files read-only (python3 -I, paths as arguments via paths.py). Never executes deposit code.
Usage: python3 -I build/parse_new_sources.py
"""

import os, sys, glob, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import paths as P

SCHEMA = pd.read_parquet(P.EARLIER_RAW).iloc[:0].rename(columns=P.INPUT_COLUMNS)
B = P.DL1029
LOG = []


def rel(p):
    return os.path.relpath(p, B)


def frame(rows, dep, origin_file, sheet):
    d = pd.DataFrame(rows)
    out = pd.DataFrame(index=range(len(d)), columns=SCHEMA.columns)
    for c in d.columns:
        if c in out.columns:
            out[c] = d[c].values
    out["dataset_origin"] = "DL1029"
    out["source_id"] = dep
    out["build_part"] = "download_2026-10-29"
    out["raw_file"] = rel(origin_file)
    out["raw_sheet"] = sheet
    out["record_id"] = [f"V43-{dep}-{i:05d}" for i in range(len(d))]
    if "fc_unit_src" not in d:
        out["fc_unit_src"] = "MPa"
    return out


def num(s):
    return pd.to_numeric(s, errors="coerce")


# ---------------------------------------------------------------- SH001 Sardone ready-mix trial batches (CC BY 4.0 data)
def sh001():
    f = glob.glob(f"{B}/SH001_ZENODO_23438204/unzipped/*/*/data/industrial_trial_batches.csv")[0]
    t = pd.read_csv(f)
    rows = []
    for i, r in t.iterrows():
        for age, col in [(7, "R7_cube_MPa"), (28, "R28_cube_MPa")]:
            if pd.isna(r[col]):
                continue
            rows.append(
                dict(
                    raw_row=i,
                    age_d=age,
                    fc_MPa=r[col],
                    cement=r.cement_kg_m3,
                    water=r.effective_water_l_m3,
                    other_scm=r.addition_kg_m3,
                    sub_source=r.source_id,
                    batch_id=r.batch_id,
                    cast_date=(f"{int(r.year)}" if pd.notna(r.year) else None),
                    cement_type=f"{r.cement_family} {r.cement_class}",
                    slump_mm=r.slump_mm,
                    specimen_shape="cube",
                    material_family="normal",
                    country=None,
                    wb_reported=r.w_b,
                    row_source_id=r.source_id,
                    row_source_kind="station",
                    notes=(
                        f"addition_kg_m3 (type not stated: filler/fly ash/silica fume) stored in other_scm; "
                        f"water = declared effective water (SSD); aggregate_kg_m3={r.aggregate_kg_m3} "
                        f"(estimated={r.aggregate_estimated}); dmax={r.dmax_mm}; mix_id={r.mix_id}; "
                        f"admixture_1={r.admixture_1} {r.admixture_1_pct_cement}% of cement; admixture_2={r.admixture_2}; "
                        f"strength = mean of cubes (EN 12390-3), cube size not stated"
                    ),
                )
            )
    return frame(rows, "ZENODO_23438204", f, None)


# ---------------------------------------------------------------- SH039 pavement concrete (DOT reports, compiled)
def sh039():
    f = f"{B}/SH039_MENDELEY_pz38ys9pdx_v1/Pavement_Concrete_Compressive_Strength_Dataset.xlsx"
    t = pd.read_excel(f, sheet_name="Sheet1")
    c = t.columns
    rows = [
        dict(
            raw_row=i,
            water=r[c[0]],
            cement=r[c[1]],
            slag=r[c[2]],
            fly_ash=r[c[3]],
            coarse_agg=r[c[4]],
            fine_agg=r[c[5]],
            age_d=r[c[6]],
            slump_mm=r[c[7]],
            fc_MPa=r[c[10]],
            material_family="normal",
            material_subfamily="pavement",
            notes=f"air_content_pct={r[c[8]]}; alpha_u={r[c[9]]}; compiled from US DOT reports, units harmonised by depositors",
        )
        for i, r in t.iterrows()
        if pd.notna(r[c[10]])
    ]
    return frame(rows, "MENDELEY_pz38ys9pdx_v1", f, "Sheet1")


# ---------------------------------------------------------------- SH040 ultra low-carbon concrete (one lab, S1-S5 specimens)
def sh040():
    f = glob.glob(f"{B}/SH040_MENDELEY_gz6xh68z3x_v2/unzipped/*/*.xlsx")[0]
    mx = pd.read_excel(f, sheet_name="Mix ID and mix proportioning", header=None)
    mix = {}
    for _, r in mx.iterrows():
        mid = str(r[1]).strip()
        if mid.startswith("M") and mid[1:].isdigit():
            mix[mid] = dict(
                cement=num(r[2]),
                slag=num(r[3]),
                fly_ash=num(r[4]),
                silica_fume=num(r[5]),
                fine_agg=num(r[6]),
                nca=num(r[7]),
                rca=num(r[8]),
                sp_pct=r[9],
                water=num(r[10]),
                act_pct=r[11],
            )
    m = pd.read_excel(f, sheet_name="Mechanical properties", header=None)
    rows, cur = [], None
    for i, r in m.iterrows():
        if str(r[1]).startswith("Curing age"):
            cur = str(r[2]).strip()
            continue
        age = num(pd.Series([r[1]])).iloc[0]
        if pd.isna(age) or cur not in mix:
            continue
        s = num(pd.Series(r[2:7].values))
        d_ = np.diff(s.values)
        ap = bool(s.notna().all() and np.ptp(d_) < 0.015)
        x = mix[cur]
        for k, v in enumerate(s.values):
            if pd.isna(v):
                continue
            rows.append(
                dict(
                    raw_row=i,
                    age_d=age,
                    fc_MPa=v,
                    cement=x["cement"],
                    slag=x["slag"],
                    fly_ash=x["fly_ash"],
                    silica_fume=x["silica_fume"],
                    fine_agg=x["fine_agg"],
                    coarse_agg=x["nca"] + x["rca"],
                    water=x["water"],
                    sub_source=cur,
                    batch_id=f"{cur}|S{k + 1}",
                    material_family="recycled" if x["rca"] > 0 else "normal",
                    notes=(
                        f"specimen S{k + 1}; NCA={x['nca']}, RCA={x['rca']} (coarse_agg = NCA + RCA); SP={x['sp_pct']}% "
                        f"and Na2SiO3.5H2O={x['act_pct']}% as recorded (basis not stated, not converted); "
                        f"S1-S5 exact arithmetic progression in this block: {ap}"
                    ),
                )
            )
    return frame(rows, "MENDELEY_gz6xh68z3x_v2", f, "Mechanical properties")


# ---------------------------------------------------------------- SH002 BF-RAC (20 studies, row-level source)
SCM_MAP = {"fly ash": "fly_ash", "GGBFS": "slag", "silica fume": "silica_fume"}
SPEC = {"cube100": ("cube", "100.0"), "cube150": ("cube", "150.0"), "cyl150x300": ("cylinder", "150x300")}


def sh002():
    f = f"{B}/SH002_ZENODO_23432580/bf_rac_records.csv"
    t = pd.read_csv(f)
    src = pd.read_csv(glob.glob(f"{B}/SH002_ZENODO_23432580/unzipped/*/*/data/sources.csv")[0]).set_index("Source_ID")
    rows = []
    for i, r in t.iterrows():
        if pd.isna(r.fc_MPa):
            continue
        d = dict(
            raw_row=i,
            cement=r.Cement_kg,
            water=r.Water_kg,
            fine_agg=r.FineNA_kg + r.FineRA_kg,
            coarse_agg=r.CoarseNA_kg + r.CoarseRCA_kg,
            sp=r.SP_kg,
            age_d=r.Age_days,
            fc_MPa=r.fc_MPa,
            slump_mm=r.Slump_mm,
            sub_source=r.Mix_label,
            material_family="recycled",
            row_source_id=src.doi_or_url.get(r.Source_ID),
            row_source_kind="doi",
        )
        for c in ["slag", "fly_ash", "silica_fume", "other_scm"]:
            d[c] = 0.0
        if r.SCM_type in SCM_MAP:
            d[SCM_MAP[r.SCM_type]] = r.SCM_kg
        elif r.SCM_type != "none":
            d["other_scm"] = r.SCM_kg
        sh = SPEC.get(r.fc_specimen)
        if sh:
            d["specimen_shape"], d["specimen_size_mm"] = sh
        d["notes"] = (
            f"source={r.Source_ID}; SCM_type={r.SCM_type}; FineNA={r.FineNA_kg}, FineRA={r.FineRA_kg}, CoarseNA={r.CoarseNA_kg}, "
            f"CoarseRCA={r.CoarseRCA_kg}; basalt fibre {r.BF_kg} kg/m3 (Vf {r['BF_Vf_%']}%); fc_specimen={r.fc_specimen}; "
            f"extraction={r.Extraction}; excluded_by_depositor={r.Excluded_from_analysis} {r.Exclusion_reason if pd.notna(r.Exclusion_reason) else ''}"
        )
        d["specimen_note"] = r.fc_specimen if pd.notna(r.fc_specimen) else None
        rows.append(d)
    return frame(rows, "ZENODO_23432580", f, None)


# ---------------------------------------------------------------- SH041 multi-source modified concrete (strip UCI)
UCI_SOURCES = {"I-Cheng Yeh", "Yeh, I-Cheng"}


def sh041():
    f = f"{B}/SH041_MENDELEY_3ph7nk4jzz_v1/Multi-source Modified Concrete Mechanical and Durability Dataset.xlsx"
    t = pd.read_excel(f, sheet_name="Origin dataset", header=None).iloc[5:]
    t[0] = t[0].ffill()
    rows, n_uci, n_uci_fc = [], 0, 0
    for i, r in t.iterrows():
        fc = num(pd.Series([r[30]])).iloc[0]
        if str(r[2]).strip() in UCI_SOURCES:
            n_uci += 1
            n_uci_fc += int(pd.notna(fc))
            continue
        if pd.isna(fc):
            continue
        rows.append(
            dict(
                raw_row=i,
                cement=num(pd.Series([r[5]]))[0],
                fly_ash=num(pd.Series([r[7]]))[0],
                slag=num(pd.Series([r[9]]))[0],
                silica_fume=num(pd.Series([r[11]]))[0],
                other_scm=num(pd.Series([r[13]]))[0],
                water=num(pd.Series([r[17]]))[0],
                fine_agg=num(pd.Series([r[19]]))[0],
                coarse_agg=num(pd.Series([r[21]]))[0],
                sp=num(pd.Series([r[25]]))[0],
                age_d=num(pd.Series([r[28]]))[0],
                fc_MPa=fc,
                slump_mm=num(pd.Series([r[29]]))[0],
                material_family="normal",
                sub_source=f"{r[0]} {r[2]} {r[3]}",
                row_source_id=f"{r[0]}|{r[2]}|{r[3]}",
                row_source_kind="ref",
                notes=f"other_scm = desulfurised gypsum (DG); ref {r[0]}; mixture {r[4]}; source as given: {r[2]} ({r[3]})",
            )
        )
    LOG.append(dict(deposit="MENDELEY_3ph7nk4jzz_v1", note="UCI rows stripped", rows=n_uci, rows_with_fc=n_uci_fc))
    return frame(rows, "MENDELEY_3ph7nk4jzz_v1", f, "Origin dataset")


# ---------------------------------------------------------------- SH125 / SH126 Kassel fixed-recipe production variability
def kassel(f, dep, fam, comp, ages):
    t = pd.read_csv(f)
    rows = []
    k = 1000.0 / 15.0  # kg per 15 L batch -> kg/m3 (assumes 15 L of fresh concrete)
    for i, r in t.iterrows():
        for age, col in ages:
            v = num(pd.Series([r[col]]))[0]
            if pd.isna(v):
                continue
            d = dict(
                raw_row=i,
                age_d=age,
                fc_MPa=v,
                material_family=fam,
                sub_source=str(r.iloc[0]),
                batch_id=f"exp{r.iloc[0]}",
                curing_T=num(pd.Series([r[[c for c in t.columns if c.startswith("Curing temperature days 2-28")][0]]]))[
                    0
                ],
            )
            for tgt, cols in comp.items():
                d[tgt] = sum(num(pd.Series([r[c]]))[0] for c in cols) * k
            others = [
                c for c in t.columns if ("Kg/(15" in c or "kg/(15" in c) and not any(c in v_ for v_ in comp.values())
            ]
            d["notes"] = (
                "base recipe (cement, water, binder) not reported; per-batch variables in kg/(15 L) x 66.67 = kg/m3; "
                + "; ".join(f"{c}={r[c]}" for c in others)
                + f"; fc = mean of 6 half-prisms (README)"
            )
            rows.append(d)
    return frame(rows, dep, f, None)


def sh125():
    f = f"{B}/SH125_DAKS_56.2/Ultra_High_Performance_Concrete_UHPC.csv"
    return kassel(
        f,
        "DAKS_56.2",
        "UHPC",
        {
            "fine_agg": ["Sand type I in Kg/(15 liter)", "Sand type II in Kg/(15 liter)"],
            "sp": ["Superplasticizer in Kg/(15 liter)"],
        },
        [(1, "Compressive strength day 1 in MPa"), (28, "Compressive strength day 28 in MPa")],
    )


def sh126():
    f = f"{B}/SH126_DAKS_491/Normal_Concrete.csv"
    return kassel(
        f,
        "DAKS_491",
        "normal",
        {
            "fine_agg": ["Sand (0–4 mm) in kg/(15 L)"],
            "coarse_agg": ["Fine aggregate (2–8 mm) in kg/(15 L)", "Coarse aggregate (8–16 mm) in kg/(15 L)"],
            "sp": ["Superplasticizer in kg/(15 L)"],
        },
        [
            (1, "Compressive strength day 1 in MPa"),
            (7, "Compressive strength day 7 in MPa"),
            (28, "Compressive strength day 28 in MPa"),
        ],
    )


# ---------------------------------------------------------------- SH008 / SH042 single-table FA concrete sets
def simple(f, dep, sheet, cols):
    t = pd.read_excel(f, sheet_name=sheet)
    c = t.columns
    rows = []
    for i, r in t.iterrows():
        d = {tgt: num(pd.Series([r[c[j]]]))[0] for tgt, j in cols.items()}
        if pd.isna(d["fc_MPa"]):
            continue
        d["raw_row"] = i
        d["material_family"] = "normal"
        rows.append(d)
    return frame(rows, dep, f, sheet)


def sh008():
    return simple(
        f"{B}/SH008_ZENODO_18239422/Dataset.xlsx",
        "ZENODO_18239422",
        "Sheet1",
        dict(cement=0, fly_ash=1, water=2, coarse_agg=3, fine_agg=4, sp=5, age_d=6, fc_MPa=7),
    )


def sh042():
    return simple(
        f"{B}/SH042_MENDELEY_c8g7smdgzs_v1/Dataset_FA_concrete.xlsx",
        "MENDELEY_c8g7smdgzs_v1",
        "Sheet1",
        dict(cement=0, fly_ash=1, water=2, sp=3, coarse_agg=4, fine_agg=5, age_d=6, fc_MPa=7),
    )


# ---------------------------------------------------------------- SH024 RILEM TC 306-CFR fire spalling library (decision:
# ingest; composition = total binder + w/(c+b); water derived only by the cleaning step, raw water stays NA)
NONE_BINDER = {"-", "none", "no", "nan", ""}


def sh024():
    f = glob.glob(f"{B}/SH024_ZENODO_22641358/unzipped/*/*/*.csv")[0]
    t = pd.read_csv(f, encoding="latin-1", low_memory=False)
    c = list(t.columns)
    rows = []
    for i, r in t.iterrows():
        binder = num(pd.Series([r[c[12]]]))[0]
        add = str(r[c[10]]).strip()
        add_none = add.lower() in NONE_BINDER and add != "nan"  # explicit '-' only; NaN = not reported
        wb = num(pd.Series([r[c[14]]]))[0]
        if pd.isna(wb) and add_none:
            wb = num(pd.Series([r[c[13]]]))[0]
        fib = str(r[c[31]])
        doi = str(r[c[2]])
        isdoi = "doi.org/10." in doi
        ca = sum(v for v in [num(pd.Series([r[c[21]]]))[0], num(pd.Series([r[c[24]]]))[0]] if pd.notna(v)) or np.nan
        for slot, ac, cyl, cub in [("A", 60, 61, 62), ("B", 65, 66, 67), ("C", 70, 71, 72)]:
            agetxt = str(r[c[ac]]).strip()
            if "after" in agetxt.lower():
                continue  # residual strength after fire: not an fc test
            age = num(pd.Series([agetxt]))[0]
            for shape, col in [("cylinder", cyl), ("cube", cub)]:
                fc = num(pd.Series([r[c[col]]]))[0]
                if pd.isna(fc) or fc <= 0:
                    continue
                rows.append(
                    dict(
                        raw_row=i,
                        sub_source=str(r[c[0]]),
                        fc_MPa=fc,
                        age_d=age,
                        specimen_shape=shape,
                        cement=binder if (add_none and pd.notna(binder)) else np.nan,
                        wb_reported=None if pd.isna(wb) else str(wb),
                        coarse_agg=ca,
                        fine_agg=num(pd.Series([r[c[26]]]))[0],
                        curing_T=num(pd.Series([r[c[46]]]))[0],
                        material_family="fiber" if fib not in ("No fibres", "nan") else "normal",
                        row_source_id=doi.split("doi.org/")[-1] if isdoi else f"{r[c[1]]}|{r[c[4]]}",
                        row_source_kind="doi" if isdoi else "ref",
                        notes=(
                            f"binder_total_kg_m3={binder}; additional_binders={add}; w/c={r[c[13]]}; w/(c+b)={r[c[14]]}; "
                            f"physical prop {slot}, age as given: {agetxt}; age of fire specimen [months]={r[c[85]]}; "
                            f"fibre={fib}; test lab={r[c[6]]}; fire-test specimen row (fc is a property of the concrete, "
                            f"repeated across specimens of the same concrete)"
                        ),
                    )
                )
    return frame(rows, "ZENODO_22641358", f, None)


PARSERS = [
    ("SH001", sh001),
    ("SH039", sh039),
    ("SH040", sh040),
    ("SH002", sh002),
    ("SH041", sh041),
    ("SH125", sh125),
    ("SH126", sh126),
    ("SH008", sh008),
    ("SH042", sh042),
    ("SH024", sh024),
]


def main():
    parts = []
    for cid, fn in PARSERS:
        x = fn()
        x["lineage_note"] = None
        parts.append(x)
        LOG.append(
            dict(candidate=cid, deposit=x.source_id.iloc[0], rows_ingested=len(x), with_age=int(x.age_d.notna().sum()))
        )
        print(cid, x.source_id.iloc[0], len(x))
    X = pd.concat(parts, ignore_index=True)
    num_cols = [c for c in SCHEMA.columns if SCHEMA[c].dtype.kind in "fi"]
    for c in SCHEMA.columns:
        if c in num_cols:
            X[c] = pd.to_numeric(X[c], errors="coerce").astype(SCHEMA[c].dtype)
        elif str(SCHEMA[c].dtype) == "boolean":
            X[c] = X[c].astype("boolean")
        elif SCHEMA[c].dtype == bool:
            X[c] = X[c].fillna(False).astype(bool)
        else:
            X[c] = X[c].astype(object).where(X[c].notna(), None)
    X["flag_duplicate_within_source"] = False
    for c in ["sub_source", "batch_id", "row_source_id", "cast_date", "specimen_size_mm", "wb_reported"]:
        X[c] = X[c].map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(v))
    assert X.record_id.is_unique and (X.fc_MPa > 0).all()
    X.to_parquet(os.path.join(P.WORK, "new_sources_raw.parquet"), index=False)
    pd.DataFrame(LOG).to_csv(os.path.join(P.WORK, "new_sources_ingest_log.csv"), index=False)


if __name__ == "__main__":
    main()
