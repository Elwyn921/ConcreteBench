"""Paper-level source of a row and of an observation cluster (shared by assemble.py and counts.py).

Row: compilation reference map (row_paper_map, tier A/B) > BCC DOI > BCC_benchmark DOI > paper-level deposit (DOI_*)
     > row-level DOI > 2026-10-29 row sources (new_sources_config.row_paper) > none.
Cluster: representative's own paper > most frequent paper among members (ties lexicographic) > none, in which case the
         paper-level source is the representative's source_node.
"""

import re
import numpy as np, pandas as pd
import paths as P
import new_sources_config as NSC


def norm_doi(x):
    if not isinstance(x, str) or not x.strip():
        return None
    x = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", x.strip(), flags=re.I)
    return x.lower() if x.startswith("10.") else None


def deposit_of(D):
    SM = pd.read_csv(P.SOURCE_MAP)
    dep = pd.concat(
        [pd.Series(SM.deposit_id.values, index=SM.dataset_origin + "::" + SM.source_id), pd.Series(NSC.DEPOSIT_OF)]
    )
    return (D.dataset_origin + "::" + D.source_id).map(dep)


def own_paper(D, deposit):
    own = pd.Series(None, index=D.index, dtype=object)
    how = pd.Series(None, index=D.index, dtype=object)
    RPM = pd.read_csv(P.ROW_PAPER_MAP).set_index("record_id")
    rp = D.record_id.map(RPM.paper)
    rt = D.record_id.map(RPM.tier)
    m = rp.notna()
    own[m] = rp[m]
    how[m] = "compilation_ref_tier" + rt[m].astype(str)
    m = own.isna() & D.dataset_origin.eq("BCC")
    own[m] = D.source_id[m].map(norm_doi)
    how[m] = "bcc_doi"
    m = own.isna() & D.dataset_origin.eq("BCC_benchmark")
    own[m] = D.row_source_id[m].map(norm_doi)
    how[m] = "bcc_benchmark_doi"
    dep = deposit.fillna("")
    m = own.isna() & dep.str.startswith("DOI_")
    own[m] = dep[m].str[4:].map(norm_doi)
    how[m] = "paper_level_deposit"
    rd = D.row_source_id.map(norm_doi)
    m = own.isna() & D.row_source_kind.eq("doi") & rd.notna()
    own[m] = rd[m]
    how[m] = "row_doi"
    np_, nl_ = NSC.row_paper(D)
    m = own.isna() & np_.notna()
    own[m] = np_[m]
    how[m] = nl_[m]
    own = own.where(own.notna(), None)
    return own, how.where(own.notna(), None)


def cluster_paper(obs_cluster, own, is_first):
    """is_first: bool Series, the cluster representative (rank 1)."""
    g = pd.DataFrame({"oc": obs_cluster, "p": own, "first": is_first}).dropna(subset=["p"])
    first = g[g["first"]].drop_duplicates("oc").set_index("oc").p
    cnt = (
        g.groupby(["oc", "p"])
        .size()
        .rename("n")
        .reset_index()
        .sort_values(["oc", "n", "p"], ascending=[True, False, True])
    )
    cp = cnt.drop_duplicates("oc").set_index("oc").p
    cp.update(first)
    return obs_cluster.map(cp)


def paper_level_source(obs_cluster, cluster_paper_s, rep_node_by_cluster):
    return pd.Series(
        np.where(
            cluster_paper_s.notna(),
            "paper:" + cluster_paper_s.astype(str),
            "node:" + obs_cluster.map(rep_node_by_cluster).astype(str),
        ),
        index=obs_cluster.index,
    )
