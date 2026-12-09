"""Coverage numbers (by material family, flags, specimen / country coverage) and the multi-deposit family count.

Reads only the published release (data/records_core.parquet + records_ext.parquet) and
validation/copy_ledger/families_*.csv; writes table1_by_family.csv, flag_counts.csv and coverage.json next to this
script.

Usage (from the repository root): python3 -I validation/coverage/coverage.py
"""

import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "build"))
import paths as build_paths  # where the release tables are (data/, or CONCRETE_RELEASE_DIR)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

#: Records from plants or the field, and laboratory reports of commercial mixes, by source node.
PLANT = {
    "deposit::MENDELEY_9jds3s6bp6_v1": "field (Sudan site cubes)",
    "deposit::ZENODO_23438204": "ready-mix plant trial batches (Sardone)",
}
LABREP = {"deposit::MENDELEY_gp2nvxn6zg_v1": "commercial mix-design lab reports (Sudan UofK)"}
COUNTS = ["rows", "independent_tests", "independent_sources_lower_bound"]


def by_family(valued, reps):
    """Table 1: rows with values, independent tests (representative rows), sources, strength and age by family."""
    family = valued.material_family.fillna("unknown")
    table = pd.DataFrame(
        {"rows": family.value_counts(), "independent_tests": reps.material_family.fillna("unknown").value_counts()}
    )
    g = reps.groupby(reps.material_family.fillna("unknown"))
    table["independent_sources_lower_bound"] = g.paper_level_source.nunique()
    table["fc_p01"] = g.fc_MPa.quantile(0.01).round(1)
    table["fc_median"] = g.fc_MPa.median().round(1)
    table["fc_p99"] = g.fc_MPa.quantile(0.99).round(1)
    table["age_min"] = g.age_d.min()
    table["age_median"] = g.age_d.median()
    table["age_max"] = g.age_d.max()
    table["share_tests_with_age"] = g.age_d.agg(lambda s: round(s.notna().mean(), 3))
    table[COUNTS] = table[COUNTS].fillna(0)
    table = table.sort_values("rows", ascending=False)
    table.loc["ALL"] = [
        len(valued),
        len(reps),
        reps.paper_level_source.nunique(),
        round(reps.fc_MPa.quantile(0.01), 1),
        round(reps.fc_MPa.median(), 1),
        round(reps.fc_MPa.quantile(0.99), 1),
        reps.age_d.min(),
        reps.age_d.median(),
        reps.age_d.max(),
        round(reps.age_d.notna().mean(), 3),
    ]
    # counts as floats, as the published table has them (pandas < 3 turns them into floats when the ALL row is added;
    # pandas 3 keeps them as integers)
    return table.astype({c: float for c in COUNTS})


def main():
    rows = pd.concat(
        [pd.read_parquet(os.path.join(build_paths.RELEASE, f"records_{k}.parquet")) for k in ("core", "ext")],
        ignore_index=True,
    )
    valued = rows[~rows.values_withheld]
    reps = rows[rows.is_representative]
    out = {}

    table = by_family(valued, reps)
    table.to_csv(os.path.join(HERE, "table1_by_family.csv"))
    print(table.to_string())
    out["countries_in_independent_tests"] = int(reps.country.dropna().nunique())
    out["share_tests_with_country"] = round(float(reps.country.notna().mean()), 3)

    # flags
    flags = [c for c in rows.columns if c.startswith("flag_")]
    flag_counts = pd.DataFrame({"rows": rows[flags].sum(), "independent_tests": reps[flags].sum()}).astype(int)
    flag_counts.to_csv(os.path.join(HERE, "flag_counts.csv"))
    print(flag_counts.to_string())

    # specimen shape
    out["share_rows_with_specimen_shape"] = round(float(valued.specimen_shape.notna().mean()), 3)
    out["share_tests_with_specimen_shape"] = round(float(reps.specimen_shape.notna().mean()), 3)
    out["share_tests_with_specimen_size"] = round(float(reps.specimen_size_mm.notna().mean()), 3)
    out["specimen_shape_counts_tests"] = reps.specimen_shape.fillna("not recorded").value_counts().head(6).to_dict()

    # plant / field records
    for name, sources in [("plant_or_field", PLANT), ("lab_reports_of_commercial_mixes", LABREP)]:
        in_rows, in_tests = rows.source_node.isin(sources), reps.source_node.isin(sources)
        out[name] = dict(
            sources=sources,
            rows=int(in_rows.sum()),
            share_rows=round(float(in_rows.mean()), 4),
            independent_tests=int(in_tests.sum()),
            share_tests=round(float(in_tests.mean()), 4),
        )

    # multi-deposit families (BCC benchmark folded into BCC; the earlier transcription layer is not in the release)
    for mode in ["single_link", "hub_non_transitive"]:
        families = pd.read_csv(os.path.join(ROOT, "validation", "copy_ledger", f"families_{mode}.csv"))
        family = families.set_index("source_node").family
        deposit = rows.drop_duplicates("source_node").set_index("source_node").deposit_id
        deposit = deposit.replace({"ZENODO_22132837": "ZENODO_18080351"})
        n_deposits = deposit.groupby(family.reindex(deposit.index)).nunique()
        out[f"families_spanning_ge2_public_deposits_{mode}"] = int((n_deposits >= 2).sum())
        out[f"families_spanning_ge3_public_deposits_{mode}"] = int((n_deposits >= 3).sum())

    with open(os.path.join(HERE, "coverage.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str)
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
