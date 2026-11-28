"""Coverage numbers (by material family, flags, specimen / country coverage) and the multi-deposit family count.
Reads only the published release (data/records_core.parquet + records_ext.parquet) and validation/copy_ledger/families_*.csv.
Usage (from the repository root): python3 -I validation/coverage/coverage.py
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "build"))
import numpy as np, pandas as pd
import paths as P
R = pd.concat([pd.read_parquet(os.path.join(P.RELEASE, f"records_{k}.parquet")) for k in ("core", "ext")], ignore_index=True)
V = R[~R.values_withheld]
reps = R[R.is_representative]
out = {}
# Table 1: by material family (rows with values; independent tests = representative rows)
fam = V.material_family.fillna("unknown")
T = pd.DataFrame({"rows": fam.value_counts(), "independent_tests": reps.material_family.fillna("unknown").value_counts()})
g = reps.groupby(reps.material_family.fillna("unknown"))
T["independent_sources_lower_bound"] = g.paper_level_source.nunique()
T["fc_p01"] = g.fc_MPa.quantile(0.01).round(1); T["fc_median"] = g.fc_MPa.median().round(1); T["fc_p99"] = g.fc_MPa.quantile(0.99).round(1)
T["age_min"] = g.age_d.min(); T["age_median"] = g.age_d.median(); T["age_max"] = g.age_d.max()
T["share_tests_with_age"] = g.age_d.agg(lambda s: round(s.notna().mean(), 3))
T[["rows", "independent_tests", "independent_sources_lower_bound"]] = T[["rows", "independent_tests", "independent_sources_lower_bound"]].fillna(0)
T = T.sort_values("rows", ascending=False)
T.loc["ALL"] = [len(V), len(reps), reps.paper_level_source.nunique(), round(reps.fc_MPa.quantile(.01), 1), round(reps.fc_MPa.median(), 1),
                round(reps.fc_MPa.quantile(.99), 1), reps.age_d.min(), reps.age_d.median(), reps.age_d.max(), round(reps.age_d.notna().mean(), 3)]
T.to_csv(os.path.join(HERE, "table1_by_family.csv")); print(T.to_string())
cn = reps.country.dropna(); out["countries_in_independent_tests"] = int(cn.nunique()); out["share_tests_with_country"] = round(float(reps.country.notna().mean()), 3)
# flags
F = [c for c in R.columns if c.startswith("flag_")]
fl = pd.DataFrame({"rows": R[F].sum(), "independent_tests": reps[F].sum()}).astype(int)
fl.to_csv(os.path.join(HERE, "flag_counts.csv")); print(fl.to_string())
# specimen shape
out["share_rows_with_specimen_shape"] = round(float(V.specimen_shape.notna().mean()), 3)
out["share_tests_with_specimen_shape"] = round(float(reps.specimen_shape.notna().mean()), 3)
out["share_tests_with_specimen_size"] = round(float(reps.specimen_size_mm.notna().mean()), 3)
out["specimen_shape_counts_tests"] = reps.specimen_shape.fillna("not recorded").value_counts().head(6).to_dict()
# plant / field records
PLANT = {"V3::MENDELEY_9jds3s6bp6_v1": "field (Sudan site cubes)", "DL1029::ZENODO_23438204": "ready-mix plant trial batches (Sardone)"}
LABREP = {"DL1027::MENDELEY_gp2nvxn6zg_v1": "commercial mix-design lab reports (Sudan UofK)"}
for name, d in [("plant_or_field", PLANT), ("lab_reports_of_commercial_mixes", LABREP)]:
    m = R.source_node.isin(d); mr = reps.source_node.isin(d)
    out[name] = dict(sources=d, rows=int(m.sum()), share_rows=round(float(m.mean()), 4), independent_tests=int(mr.sum()), share_tests=round(float(mr.mean()), 4))
# multi-deposit families (BCC benchmark folded into BCC; the earlier transcription layer is not in the release)
for mode in ["single_link", "hub_non_transitive"]:
    f = pd.read_csv(os.path.join(ROOT, "validation", "copy_ledger", f"families_{mode}.csv")).set_index("source_node").family
    dep = R.drop_duplicates("source_node").set_index("source_node").deposit_id.replace({"ZENODO_22132837": "ZENODO_18080351"})
    nd = dep.groupby(f.reindex(dep.index)).nunique()
    out[f"families_spanning_ge2_public_deposits_{mode}"] = int((nd >= 2).sum())
    out[f"families_spanning_ge3_public_deposits_{mode}"] = int((nd >= 3).sum())
json.dump(out, open(os.path.join(HERE, "coverage.json"), "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
