"""Copy ledger (merged rows by bucket), Sankey / genealogy edge tables, two source-clustering modes.
Works with the build's internal identifiers: writes work/copy_ledger/ and work/release_internal/dataset_copy_lookup.csv;
build/relabel.py writes validation/copy_ledger/ and data/dataset_copy_lookup.csv from them.
Usage (from the repository root): python3 -I validation/copy_ledger/ledger.py
"""

import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "build"))
import numpy as np, pandas as pd
import paths as P

OUT = os.path.join(P.WORK, "copy_ledger")
os.makedirs(OUT, exist_ok=True)

R = pd.read_parquet(os.path.join(P.WORK, "release_all_rows.parquet"))
R["dataset"] = R.dataset_origin + "::" + R.source_id
# release scope: the only rows of the earlier transcription layer left are transcriptions of 12 paper-level sources without a deposit -> name them by paper
v2 = R.dataset_origin.str.startswith("V2")
R.loc[v2, "dataset"] = "paper::" + R.deposit_id[v2].str.replace("^DOI_", "", regex=True)
first = R[R.representative_rank.eq(1)].set_index("obs_cluster")
R["rep_node"] = R.obs_cluster.map(first.source_node)
R["rep_dataset"] = R.obs_cluster.map(first.dataset)
R["rep_deposit"] = R.obs_cluster.map(first.deposit_id)
cp = R[R.representative_rank > 1].copy()
CROSS = {
    "strict_exact": "cross_copy",
    "strict_round": "cross_copy",
    "lineage_relaxed": "cross_copy",
    "age_imputed_strict": "cross_copy",
    "age_imputed_relaxed": "cross_copy",
    "const_ratio": "converted_copy",
    "const_ratio_noage": "converted_copy",
    "pointer_dd62_v3_v2": "pointer",
    "within_source": "within_reissue",
    "gp2_sp_ignored": "within_reissue",
}
b = cp.link_type.map(CROSS)
b = np.where(
    cp.flag_derived_aggregate,
    "derived_aggregate",
    np.where(cp.source_node.eq(cp.rep_node) & ~b.eq("pointer"), "within_reissue", b),
)
cp["bucket"] = b
LAB = {
    "cross_copy": "copy of a row of another dataset",
    "converted_copy": "copy with fc converted by a constant factor (const_ratio)",
    "within_reissue": "re-issue within the same dataset",
    "derived_aggregate": "derived aggregate (median row)",
    "pointer": "pointer to the same observation, documented in the earlier library",
}
# second view: converted copies counted by value (|ln fc / fc_representative| > 0.02), whatever edge first linked the row;
# link_type keeps only the first accepted edge, so converted rows chained through an exact copy carry strict_exact etc.
cp["ln_to_rep"] = np.log(cp.fc_MPa / cp.obs_cluster.map(first.fc_MPa))
conv_val = cp.ln_to_rep.abs() > 0.02
cp["bucket_by_ratio"] = np.where(
    conv_val, "converted_copy", np.where(cp.bucket.eq("converted_copy"), "cross_copy", cp.bucket)
)
tot = cp.bucket.value_counts().rename("rows_by_link_type").to_frame()
tot["rows_by_fc_ratio"] = cp.bucket_by_ratio.value_counts()
tot = tot.fillna(0).astype(int)
tot["share_by_fc_ratio"] = (tot.rows_by_fc_ratio / len(cp)).round(4)
tot["label"] = tot.index.map(LAB)
moved = cp[conv_val & cp.bucket.ne("converted_copy")]
tot.to_csv(os.path.join(OUT, "buckets.csv"))
moved.groupby(["bucket", "link_type"]).size().rename("rows").to_csv(os.path.join(OUT, "converted_rows_relabelled.csv"))
print(len(R), "raw rows,", len(cp), "merged away")
print(tot.to_string())
print(
    "converted by value:",
    int(conv_val.sum()),
    "| of which link_type not const_ratio*:",
    len(moved),
    moved.groupby(["bucket", "link_type"]).size().to_dict(),
)
assert tot.rows_by_link_type.sum() == tot.rows_by_fc_ratio.sum() == len(cp)
# Sankey: copy deposit -> bucket -> representative deposit
SK = (
    cp.groupby(["dataset", "bucket", "rep_dataset"])
    .size()
    .rename("rows")
    .reset_index()
    .sort_values("rows", ascending=False)
)
SK.to_csv(os.path.join(OUT, "sankey_dataset_bucket_rep.csv"), index=False)
top = SK.groupby("bucket").head(10)
top.to_csv(os.path.join(OUT, "top10_pairs_by_bucket.csv"), index=False)
# genealogy edges, dataset level and deposit level (copy -> representative)
X = cp[cp.dataset != cp.rep_dataset]
E = (
    X.groupby(["dataset", "rep_dataset"])
    .agg(
        rows=("record_id", "size"),
        link_types=("link_type", lambda s: ";".join(f"{k}:{v}" for k, v in s.value_counts().items())),
    )
    .reset_index()
)
E = E.rename(columns={"dataset": "copy_dataset", "rep_dataset": "upstream_dataset"}).sort_values(
    "rows", ascending=False
)
E.to_csv(os.path.join(OUT, "genealogy_edges_dataset.csv"), index=False)
Xd = cp[cp.deposit_id != cp.rep_deposit]
Ed = (
    Xd.groupby(["deposit_id", "rep_deposit"])
    .agg(
        rows=("record_id", "size"),
        link_types=("link_type", lambda s: ";".join(f"{k}:{v}" for k, v in s.value_counts().items())),
    )
    .reset_index()
)
Ed = Ed.rename(columns={"deposit_id": "copy_deposit", "rep_deposit": "upstream_deposit"}).sort_values(
    "rows", ascending=False
)
Ed.to_csv(os.path.join(OUT, "genealogy_edges_deposit.csv"), index=False)
print("dataset edges", len(E), "deposit edges", len(Ed))

# ---------------------------------------------------------------- two source-clustering modes
SE = pd.read_csv(os.path.join(P.WORK, "dedup_release", "diag", "source_edges.csv"))
SE = SE[SE.edge]
ren = (
    R.dropna(subset=["legacy_source_id"]).drop_duplicates("legacy_source_id").set_index("legacy_source_id").source_node
)
SE["node_a"] = SE.node_a.map(lambda n: ren.get(n, n))
SE["node_b"] = SE.node_b.map(lambda n: ren.get(n, n))  # paper::DOI names
S = pd.read_csv(os.path.join(P.INTERNAL_RELEASE, "sources.csv")).set_index("source_node")
nodes = list(S.index)
rows = S.rows_raw
hub = S.source_rank.fillna(3).ge(3)  # compilations / upstream transcriptions / redistributions / derived aggregates


def comps(edges, nodes):
    par = {n: n for n in nodes}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for u, v in edges:
        par[f(u)] = f(v)
    return {n: f(n) for n in nodes}


single = comps(SE[["node_a", "node_b"]].values, nodes)
nh = SE[~SE.node_a.map(hub) & ~SE.node_b.map(hub)]
base = comps(nh[["node_a", "node_b"]].values, nodes)
assign = {n: base[n] for n in nodes if not hub[n]}
adj = {}
for u, v, w in SE[["node_a", "node_b", "shared_obs"]].values:
    adj.setdefault(u, []).append((v, w))
    adj.setdefault(v, []).append((u, w))
for h in sorted([n for n in nodes if hub[n]], key=lambda n: -rows[n]):
    sc = {}
    for v, w in adj.get(h, []):
        if v in assign:
            sc[assign[v]] = sc.get(assign[v], 0) + w
    assign[h] = max(sc, key=sc.get) if sc else h  # a hub joins one family, never bridges two
N = len(R)
out = {}
for name, mp in [("single_link", single), ("hub_non_transitive", assign)]:
    fam = R.source_node.map(mp)
    size = fam.value_counts()
    uci = mp["V3::UCI_165"]
    reps = R[R.is_representative]
    out[name] = dict(
        families=int(fam.nunique()),
        largest_rows=int(size.iloc[0]),
        largest_share=round(size.iloc[0] / N, 4),
        largest_nodes=int(sum(1 for n in nodes if mp[n] == size.index[0])),
        uci_family_rows=int(size[uci]),
        uci_family_share=round(size[uci] / N, 4),
        uci_family_nodes=int(sum(1 for n in nodes if mp[n] == uci)),
        uci_family_obs=int(reps.source_node.map(mp).eq(uci).sum()),
        multi_node_families=int((pd.Series(mp).value_counts() >= 2).sum()),
    )
    pd.Series(mp, name="family").rename_axis("source_node").to_csv(os.path.join(OUT, f"families_{name}.csv"))
json.dump(out, open(os.path.join(OUT, "families_summary.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1))

# ---------------------------------------------------------------- dataset_copy_lookup.csv (no row data)
FL = [
    "flag_replicate_stats_inconsistent",
    "flag_augmented",
    "flag_unsplit_compilation",
]  # withdrawn / emptied flags not listed
g = R.groupby("dataset")
L = pd.DataFrame(
    {
        "deposit_id": g.deposit_id.first(),
        "license_class": g.license_class.first(),
        "rows_raw": g.size(),
        "rows_representative": g.is_representative.sum(),
    }
)
oth = R[R.representative_rank > 1]
L["rows_copy_of_other_dataset"] = oth[oth.dataset != oth.rep_dataset].groupby("dataset").size()
L["rows_reissued_within_dataset"] = oth[oth.dataset == oth.rep_dataset].groupby("dataset").size()
L["rows_copied_by_other_datasets"] = oth[oth.dataset != oth.rep_dataset].groupby("rep_dataset").size()
up = (
    E.sort_values("rows", ascending=False)
    .groupby("copy_dataset")
    .apply(
        lambda t: "; ".join(f"{a} ({b})" for a, b in zip(t.upstream_dataset.head(3), t.rows.head(3))),
        include_groups=False,
    )
)
L["main_representative_datasets_of_its_copies"] = up
L["copy_link_types"] = (
    oth[oth.dataset != oth.rep_dataset]
    .groupby("dataset")
    .link_type.agg(lambda s: ";".join(f"{k}:{v}" for k, v in s.value_counts().items()))
)
for f in FL:
    L[f.replace("flag_", "rows_flag_")] = g[f].sum()
L["family_single_link"] = L.index.map(lambda d: single.get(R.source_node[R.dataset == d].iloc[0]))
L["family_hub_non_transitive"] = L.index.map(lambda d: assign.get(R.source_node[R.dataset == d].iloc[0]))
L = L.fillna({c: 0 for c in L.columns if c.startswith("rows_")}).astype(
    {c: int for c in L.columns if c.startswith("rows_")}
)
nlab = R.drop_duplicates("source_node").set_index("source_node").dataset
for c_ in ["family_single_link", "family_hub_non_transitive"]:
    L[c_] = L[c_].map(lambda n: nlab.get(n, n))
L["share_rows_copy"] = (L.rows_copy_of_other_dataset / L.rows_raw).round(3)
L.rename_axis("dataset").reset_index().sort_values("rows_raw", ascending=False).to_csv(
    os.path.join(P.INTERNAL_RELEASE, "dataset_copy_lookup.csv"), index=False
)
print("lookup rows", len(L))
