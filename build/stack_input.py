"""Stage 1: public rows of the earlier raw table + parsed 2026-10-29 deposits + corrections -> work/raw_release_input.parquet.

Only rows of the public build layers (paths.PUBLIC_BUILD_ORIGINS, a whitelist) are kept; rows of any other origin (private
plant records, not distributed) are dropped here, before any de-duplication or count. In the earlier build such rows only ever merged
with each other, so the public partition is unchanged by dropping them.
Usage: python3 -I build/stack_input.py
"""

import os, sys, json, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import paths as P


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def release_scope(D):
    SM = pd.read_csv(P.SOURCE_MAP)
    dep = (D.dataset_origin + "::" + D.source_id).map(
        pd.Series(SM.deposit_id.values, index=SM.dataset_origin + "::" + SM.source_id)
    )
    v2 = D.dataset_origin.isin(["V2_public", "V2_external", "V2_public_upstream", "V2_external_upstream"])
    paper_level = D.dataset_origin.isin(["V2_public_upstream", "V2_external_upstream"]) & dep.fillna("").str.startswith(
        "DOI_"
    )
    keep = ~v2 | paper_level
    # same principle (decision 2026-10-29): parse duplicates of the earlier library are artefacts of this project's own parsing
    # (group means copied onto specimen rows, concatenated files parsed twice, repeated raw rows) -> removed too
    keep = keep & ~D.flag_parse_dup.astype(str).eq("1.0")
    orig = set(dep[~v2])
    rep = (
        pd.DataFrame({"dataset_origin": D.dataset_origin, "source_id": D.source_id, "deposit_id": dep, "kept": keep})[
            v2
        ]
        .groupby(["dataset_origin", "source_id", "deposit_id", "kept"])
        .size()
        .rename("rows")
        .reset_index()
    )
    rep["original_deposit_in_library"] = rep.deposit_id.isin(orig)
    pdp = D.flag_parse_dup.astype(str).eq("1.0")
    rp = (
        pd.DataFrame({"dataset_origin": D.dataset_origin, "source_id": D.source_id, "deposit_id": dep})[pdp]
        .groupby(["dataset_origin", "source_id", "deposit_id"])
        .size()
        .rename("rows")
        .reset_index()
    )
    rp["kept"] = False
    rp["original_deposit_in_library"] = True
    rp["layer"] = "parse_duplicates"
    rep["layer"] = "earlier_transcription"
    rep = pd.concat([rep, rp], ignore_index=True)
    return keep.values, rep


CORR_NUM = [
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
    "wb",
]


def apply_corrections(X):
    """The confirmed corrections of build/corrections.csv (rules in corrections_rules.csv): column-mapping errors of the parse and
    four summary-statistics rows. Each value is changed only if the input still holds the recorded old value; 'row' / 'drop'
    removes the row. 'notes_append' entries are added to notes by assemble.py (after de-duplication). Returns (X, removed rows)."""
    C = pd.read_csv(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "corrections.csv"), dtype=str, keep_default_na=False
    )
    assert not C.duplicated(["record_id", "column"]).any()
    X = X.copy()
    idx = pd.Series(X.index, index=X.record_id)
    missing = set(C.record_id) - set(idx.index)
    assert not missing, f"corrected records not in the input: {sorted(missing)[:5]}"
    for r in C[C.column.isin(CORR_NUM)].itertuples():
        i = idx[r.record_id]
        cur = X.at[i, r.column]
        old = float(r.old) if r.old != "" else np.nan
        assert (pd.isna(cur) and np.isnan(old)) or (
            pd.notna(cur) and np.isclose(float(cur), old, rtol=1e-12, atol=0)
        ), (r.record_id, r.column, cur, r.old)
        X.at[i, r.column] = float(r.new) if r.new != "" else np.nan
    for r in C[C.column.eq("wb_reported")].itertuples():
        i = idx[r.record_id]
        cur = X.at[i, "wb_reported"]
        assert (pd.isna(cur) and r.old == "") or str(cur) == r.old, (r.record_id, cur, r.old)
        X.at[i, "wb_reported"] = r.new if r.new != "" else None
    assert set(C.column) <= set(CORR_NUM) | {"wb_reported", "notes_append", "row"}, set(C.column)
    drop = set(C.record_id[C.column.eq("row") & C.new.eq("drop")])
    removed = X[X.record_id.isin(drop)]
    return X[~X.record_id.isin(drop)].reset_index(drop=True), removed


def main():
    os.makedirs(P.WORK, exist_ok=True)
    D = P.rename_input(pd.read_parquet(P.EARLIER_RAW))
    n_all = len(D)
    D = D[D.dataset_origin.isin(P.PUBLIC_BUILD_ORIGINS)].reset_index(drop=True)
    D.to_parquet(
        os.path.join(P.WORK, "raw_public_all_layers.parquet"), index=False
    )  # reconciliation with the earlier build only
    # release scope "public deposits as published" (decision 2026-10-29): the earlier transcription layer is this project's own
    # build (transcriptions of public deposits + 28 d median tables) and is removed, except the transcriptions of the 12
    # paper-level sources that have no data deposit (*_upstream rows of that layer whose deposit_id starts with DOI_).
    keep, rep = release_scope(D)
    rep.to_csv(os.path.join(P.WORK, "scope_report.csv"), index=False)
    n_v2_drop = int((~keep).sum())
    D = D[keep].reset_index(drop=True)
    D.to_parquet(os.path.join(P.WORK, "raw_public.parquet"), index=False)  # release scope without new deposits
    parts = [D]
    new_p = os.path.join(P.WORK, "new_sources_raw.parquet")
    n_new = 0
    if os.path.exists(new_p):
        N = pd.read_parquet(new_p)
        assert list(N.columns) == list(D.columns), "new-source rows must use the raw-table schema"
        assert not N.record_id.isin(D.record_id).any()
        n_new = len(N)
        parts.append(N)
    X = pd.concat(parts, ignore_index=True)
    assert X.record_id.is_unique and X.dataset_origin.isin(P.PUBLIC_BUILD_ORIGINS).all()
    # confirmed corrections (release input only; the earlier build states in counts_ladder.csv are left as they were built)
    X, removed = apply_corrections(X)
    if len(removed):
        SMP = pd.read_csv(P.SOURCE_MAP)
        dep = (removed.dataset_origin + "::" + removed.source_id).map(
            pd.Series(SMP.deposit_id.values, index=SMP.dataset_origin + "::" + SMP.source_id)
        )
        rs = (
            pd.DataFrame({"dataset_origin": removed.dataset_origin, "source_id": removed.source_id, "deposit_id": dep})
            .groupby(["dataset_origin", "source_id", "deposit_id"])
            .size()
            .rename("rows")
            .reset_index()
        )
        rs["kept"] = False
        rs["original_deposit_in_library"] = True
        rs["layer"] = "source_summary_rows"
        pd.concat([rep, rs], ignore_index=True).to_csv(os.path.join(P.WORK, "scope_report.csv"), index=False)
    out = os.path.join(P.WORK, "raw_release_input.parquet")
    X.to_parquet(out, index=False)
    man = {
        "earlier_raw": os.path.basename(P.EARLIER_RAW),
        "earlier_raw_md5": md5(P.EARLIER_RAW),
        "earlier_raw_rows": n_all,
        "public_rows": len(D),
        "project_layer_rows_removed (earlier transcription layer + parse duplicates)": n_v2_drop,
        "new_rows": n_new,
        "summary_rows_removed": len(removed),
        "total_rows": len(X),
        "new_sources_md5": md5(new_p) if n_new else None,
        "external_inputs_md5": {
            os.path.basename(f): md5(f)
            for f in [
                P.RELEASE_DECISION,
                P.SOURCE_MAP,
                P.MARANI_MAP,
                P.ROW_PAPER_MAP,
                P.GEO_DECOMP,
                P.BCC_DOI_LICENSE,
                os.path.join(P.EARLIER_DEDUP, "clean_rules.py"),
                P.EARLIER_DEDUP_SCRIPT,
            ]
        },
    }
    json.dump(man, open(os.path.join(P.WORK, "stack_input.json"), "w"), indent=1)
    print(man)


if __name__ == "__main__":
    main()
