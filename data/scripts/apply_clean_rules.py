"""Apply the optional fill rules to the released records (they fill values the source did not report; the release itself
keeps NA).

    python3 apply_clean_rules.py records_core.parquet [records_ext.parquet ...] -o cleaned.parquet

Rules (clean_rules.py: the rules the build applies before de-duplication): (1) gp2 admixture text -> sp kg/m3; (2) SCM NA -> 0 except
three class-C sources, 8150177 metakaolin other_scm -> calcined_clay; (3) coarse_agg NA -> 0 for mortar/UHPC/SIFCON,
sp NA -> 0 by source-level rule; (4) water_from_wb.py: Zenodo 22641358 water = reported w/b x total binder. Rows corrected in
1.0.0 whose aggregate is kept in notes because its size fraction is not stated keep coarse_agg NA (rule 3 does not hold for
them). Output = input rows (values not withheld) with filled MIX columns plus scm_known, sp_known, core_complete,
clean_flags. The flag_rule_* columns in the release mark the rows each rule changes.
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import clean_rules
import water_from_wb


#: notes sentence of the rows corrected in 1.0.0 whose aggregate is kept in notes (size fraction not stated)
UNSIZED_AGGREGATE = r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)"


def unsized_aggregate(R):
    """Rows whose aggregate exists but is only in notes (corrections A1 and W3): coarse_agg NA there is not 'no coarse aggregate'."""
    return R.notes.fillna("").astype(str).str.contains(UNSIZED_AGGREGATE)


def apply(R):
    """Apply the fill rules to released records (a DataFrame with the release columns). Rows with withheld values are
    dropped; the returned rows carry filled MIX columns plus scm_known, sp_known, core_complete and clean_flags."""
    X = R[~R.values_withheld].reset_index(drop=True).copy()
    added = [c for c in ["flag_unit_converted", "flag_mortar"] if c not in X]   # columns the rules expect from older tables
    for c in added: X[c] = None
    C, _ = clean_rules.clean(X)
    C = water_from_wb.derive(C)          # water = w/b x total binder (Zenodo 22641358)
    keep = unsized_aggregate(X) & X.coarse_agg.isna() & C.clean_flags.fillna("").str.contains("coarse_na0")
    C.loc[keep, "coarse_agg"] = np.nan
    cf = C.clean_flags[keep].str.replace(r"(^|;)coarse_na0(?=;|$)", "", regex=True).str.strip(";")
    C.loc[keep, "clean_flags"] = cf.where(cf.str.len() > 0, None)
    C.loc[keep, "core_complete"] = C.loc[keep, clean_rules.CORE].notna().all(axis=1)
    return C.drop(columns=added)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("records", nargs="+"); ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    C = apply(pd.concat([pd.read_parquet(p) for p in a.records], ignore_index=True))
    C.to_parquet(a.out, index=False)
    print("rows", len(C), "rows changed by any rule", int(C.clean_flags.notna().sum()))


if __name__ == "__main__":
    main()
