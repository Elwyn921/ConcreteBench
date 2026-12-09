"""K-key overlap of the 2026-10-29 deposits with BCC, czb7, 7wk5, GLOBAL_SCM and the whole library, vs what de-duplication merged.
K = (cement, water) or (fly_ash, slag, water) rounded to 1 kg, same age, |dfc| <= 0.05 MPa (corroboration key of the de-duplication).
Usage: python3 -I validation/new_sources/kcheck.py   (from the repository root; writes validation/new_sources/*.csv)
"""

import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "build"))
import numpy as np, pandas as pd
import paths as P

OUT = os.path.join(P.VALIDATION, "new_sources")  # default: this folder
os.makedirs(OUT, exist_ok=True)

D = pd.read_parquet(os.path.join(P.WORK, "raw_release_input.parquet"))
M = pd.read_csv(os.path.join(P.WORK, "dedup_release", "members.csv"), low_memory=False)
R = pd.read_parquet(
    os.path.join(P.WORK, "release_all_rows.parquet"),
    columns=[
        "record_id",
        "paper_level_source",
        "is_representative",
        "material_family",
        "material_subfamily",
        "build_part",
    ],
)
okC = D.cement.notna() & (D.cement > 0) & D.water.notna()
okG = ~okC & D.water.notna() & ((D.fly_ash.fillna(0) + D.slag.fillna(0)) > 0)
k = pd.Series(None, index=D.index, dtype=object)
k[okC] = (
    "C|"
    + D.cement.round().astype("Int64").astype(str)
    + "|"
    + D.water.round().astype("Int64").astype(str)
    + "|"
    + D.age_d.astype(str)
)
k[okG] = (
    "G|"
    + D.fly_ash.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.slag.fillna(0).round().astype(int).astype(str)
    + "|"
    + D.water.round().astype("Int64").astype(str)
    + "|"
    + D.age_d.astype(str)
)
X = pd.DataFrame(
    {
        "k": k,
        "fc": D.fc_MPa,
        "node": M.source_node,
        "oc": M.obs_cluster,
        "new": D.dataset_origin.eq("DL1029"),
        "dep": D.source_id,
    }
)
X = X[X.k.notna() & D.age_d.notna()]
REF = {
    "BCC": X.node.str.startswith("BCC::"),
    "czb7": X.node.eq("V3::MENDELEY_czb7ww5pkz_v2"),
    "7wk5": X.node.eq("DL1027::MENDELEY_7wk5nd9jz8_v1"),
    "GLOBAL_SCM": X.node.str.contains("ADDED_GLOBAL_SCM_28D"),
    "UCI_family": X.node.isin(
        ["V3::UCI_165", "V3::MENDELEY_7ns5bvy6ry_v1", "V3::FIGSHARE_7028369", "V2_public_upstream::UCI_Yeh_1998"]
    ),
    "earlier_library": ~X.new,
}
newX = X[X.new]
out = []
for dep, g in newX.groupby("dep"):
    row = dict(deposit=dep, rows_keyable=len(g))
    for name, mask in REF.items():
        ref = X[mask][["k", "fc", "oc"]]
        mm = g.reset_index().merge(ref, on="k", suffixes=("", "_r"))
        mm = mm[(mm.fc - mm.fc_r).abs() <= 0.05]
        hit = set(mm["index"])
        same = set(mm["index"][mm.oc == mm.oc_r])
        row[f"K_{name}"] = len(hit)
        row[f"merged_{name}"] = len(same)
    out.append(row)
T = pd.DataFrame(out)
T.to_csv(os.path.join(OUT, "kcheck.csv"), index=False)
print(T.to_string())
# ingest table
mem = M[D.dataset_origin.eq("DL1029").values].copy()
mem = mem.merge(R, on="record_id")
oc_nodes = M.groupby("obs_cluster").source_node.agg(set)
rows = []
for dep, g in mem.groupby("source_id"):
    node = g.source_node.iloc[0]
    cross = g.obs_cluster.map(lambda o: len(oc_nodes[o] - {node}) > 0)
    plsrc = set(g.paper_level_source[g.is_representative])
    old_pls = set(R.paper_level_source[R.is_representative & R.build_part.ne("download_2026-10-29")])
    rows.append(
        dict(
            deposit=dep,
            rows_ingested=len(g),
            obs_clusters=g.obs_cluster.nunique(),
            merged_away=len(g) - int(g.is_rep.sum()),
            merged_within_source=int((~g.is_rep & g.link_type.isin(["within_source"])).sum()),
            merged_cross_source=int((~g.is_rep & ~g.link_type.isin(["within_source", "rep"])).sum()),
            rows_in_clusters_with_other_sources=int(cross.sum()),
            new_independent_obs=int(g.is_rep.sum()),
            new_paper_level_sources=len(plsrc - old_pls),
            families=";".join(sorted(set(g.material_family.dropna()))),
            subfamilies=";".join(sorted(set(g.material_subfamily.dropna()))),
        )
    )
I = pd.DataFrame(rows)
I.to_csv(os.path.join(OUT, "ingest_table.csv"), index=False)
print(I.to_string())
