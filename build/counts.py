"""Stage 5: three-level counting ladder for four states -> work/counts_ladder.csv.

States: A earlier build as built (all rows, incl. non-public origins; reference only) | B earlier rules, public rows only | C release
rules, public rows, no new deposits | D release rules, public rows + 2026-10-29 deposits + corrections (= the release).
Independent mixes: clean representatives, the fill rules below, single-link Chebyshev <= 1 kg within source_node.
Usage: python3 -I build/counts.py
"""

import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
import paths as P
import paperlevel as PL

SCM = ["slag", "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm"]
COMP = ["cement"] + SCM + ["water", "sp", "coarse_agg", "fine_agg"]
C_SCM = ["V3::MENDELEY_7chtgrwkv3_v2", "V3::MENDELEY_n6g74dcgvm_v1", "V3::MENDELEY_545xsxk8h7_v1"]
SP_ZERO = [
    "V3::FIGSHARE_21431478",
    "V3::MENDELEY_hpnrd55h4c_v2",
    "V3::GITHUB_Moutamanro_ConcreteML_53c38ad28183",
    "V3::MENDELEY_2myr3k8n4g_v1",
    "V3::MENDELEY_ksvb32cvw6_v1",
    "DL1027::ZENODO_8150177",
    "DL1027::MENDELEY_7wk5nd9jz8_v1",
    "V3::ZENODO_19387776",
]
COARSE_ZERO = [
    "V3::MENDELEY_czb7ww5pkz_v2",
    "DL1027::MENDELEY_7wk5nd9jz8_v1",
    "V3::MENDELEY_98583gp5hp_v1",
    "V3::ZENODO_21051633",
    "V3::ZENODO_11211974",
    "V3::MENDELEY_vcnngh2nch_v1",
]


def independent_mixes(rec):
    """Load the clean representative rows of a records table (cleaned values) and collapse them into independent mixes."""
    c = rec[rec.exclude_reason.isna()].copy()
    c = c[~c.source_node.isin(C_SCM)]
    for s in SCM:
        c[s] = c[s].fillna(0.0)
    c = c[c.water.notna() & (c.water > 0)]
    geo = c.material_family == "geopolymer"
    c.loc[geo & c.cement.isna(), "cement"] = 0.0
    c = c[c.cement.notna() & c.fine_agg.notna()]
    cz = c.coarse_agg.isna() & c.source_node.isin(COARSE_ZERO)
    c.loc[cz, "coarse_agg"] = 0.0
    c = c[c.coarse_agg.notna()]
    sz = c.sp.isna() & c.source_node.isin(SP_ZERO)
    c.loc[sz, "sp"] = 0.0
    c = c[c.sp.notna()]
    c = c[(c.cement + c[SCM].sum(axis=1)) > 0]
    n_mix = 0
    for _, idx in c.groupby("source_node").indices.items():
        X = c[COMP].values[idx]
        n = len(idx)
        parent = np.arange(n)

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for a, b in cKDTree(X).query_pairs(r=1.0 + 1e-9, p=np.inf, output_type="ndarray"):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
        n_mix += len(set(find(a) for a in range(n)))
    return len(c), n_mix, c.source_node.nunique()


def state(name, raw_path, ded, private_in=False):
    D = pd.read_parquet(raw_path)
    M = pd.read_csv(os.path.join(ded, "members.csv"), low_memory=False)
    rec = pd.read_parquet(os.path.join(ded, "records.parquet"))
    SC = pd.read_csv(os.path.join(ded, "source_clusters.csv"))
    assert (M.record_id.values == D.record_id.values).all()
    pub = D.dataset_origin.isin(P.PUBLIC_BUILD_ORIGINS)
    deposit = PL.deposit_of(D)
    own, _ = PL.own_paper(D, deposit)
    cp = PL.cluster_paper(M.obs_cluster, own, M.is_rep.astype(bool))
    rep_node = M[M.is_rep.astype(bool)].set_index("obs_cluster").source_node
    pls = PL.paper_level_source(M.obs_cluster, cp, rep_node)
    rep = M.is_rep.astype(bool).values
    rr = rec.set_index("record_id")
    clean = M.rep_record_id.map(rr.exclude_reason.isna())
    cc = M.rep_record_id.map(rr.core_complete)
    n_rows_mix, n_mix, _ = independent_mixes(rec)
    big = SC.sort_values("rows_raw", ascending=False).iloc[0]
    ccm = rep & clean.values & cc.values.astype(bool)
    out = dict(
        state=name,
        raw_rows=len(D),
        raw_rows_private=int((~pub).sum()),
        datasets=int((D.dataset_origin + "::" + D.source_id).nunique()),
        deposits=int(deposit[pub].nunique()),
        source_nodes=int(M.source_node.nunique()),
        obs_clusters=int(M.obs_cluster.nunique()),
        merged_away=int(len(D) - M.obs_cluster.nunique()),
        obs_share=round(M.obs_cluster.nunique() / len(D), 4),
        clean=int((rep & clean.values).sum()),
        clean_core_complete=int(ccm.sum()),
        mix_rows=n_rows_mix,
        independent_mixes=n_mix,
        source_nodes_clean=int(M.source_node[rep & clean.values].nunique()),
        source_clusters_clean=int(M.source_cluster[rep & clean.values].nunique()),
        source_clusters=len(SC),
        multi_node_clusters=int((SC.n_nodes >= 2).sum()),
        multi_origin_clusters=int((SC.n_origins >= 2).sum()),
        largest_cluster=big.source_cluster,
        largest_cluster_nodes=int(big.n_nodes),
        largest_cluster_rows_raw=int(big.rows_raw),
        paper_level_sources_all=int(pls[rep].nunique()),
        paper_level_sources_clean_cc=int(pls[ccm].nunique()),
        papers_resolved_all=int(cp[rep].nunique()),
        reps_with_paper_share=round(float(cp[rep].notna().mean()), 4),
    )
    print(out)
    return out


def main():
    W = P.WORK
    rows = [
        state("A_earlier_build_all_rows", P.EARLIER_RAW, P.EARLIER_DEDUP),
        state(
            "B_earlier_rules_public",
            os.path.join(W, "raw_public.parquet"),
            os.path.join(W, "dedup_earlier_rules_public"),
        ),
        state(
            "C_release_rules_public_no_new",
            os.path.join(W, "raw_public.parquet"),
            os.path.join(W, "dedup_release_rules_no_new"),
        ),
        state("D_release", os.path.join(W, "raw_release_input.parquet"), os.path.join(W, "dedup_release")),
    ]
    T = pd.DataFrame(rows).set_index("state").T
    T.to_csv(os.path.join(W, "counts_ladder.csv"))
    print(T.to_string())


if __name__ == "__main__":
    main()
