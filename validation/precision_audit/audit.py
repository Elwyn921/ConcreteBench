"""De-duplication precision audit. Stratified sample of >= 200 multi-member observation clusters, side-by-side
table, rule-based verdict (correct / mismerge / uncertain), Clopper-Pearson upper bounds. Uncertain clusters are left for manual review.

Strata (a cluster goes to the first that applies): S5 const_ratio > S4 lineage_relaxed with an SCM hard conflict >
S3 lineage_relaxed > S6 age_imputed > S2 strict_round > S8 pointer / gp2_sp_ignored > S7 within_source > S1 strict_exact.
Judgement of every member against its best-matching other member (single-linkage edges) (cleaned values, clean_rules + water_from_wb):
  correct   : components compatible (NA~0, |d|<=1 kg) and |dfc|<=0.05 and ages equal or one NA  [exact copy]
              pointer link (builder-documented same observation)
              const_ratio member with |fc - r*fc_rep| <= 0.12 for its node-pair ratio and compatible components [converted copy]
              cement & water equal, |dfc|<=0.10, only SCM / aggregate / sp columns differ, node pair has >= 20 K-matched rows
              [column swap or dropped column inside an established lineage]
  mismerge  : two different non-NA ages; or |dfc| > 0.10 without a const_ratio link; or cement or water differ by > 1 kg while
              the node pair has < 20 K matches
  uncertain : everything else (left for manual review)
Works with the build's internal identifiers; the written tables carry the public ones (build/relabel.py), so it runs after
build/run_all.sh. Usage (from the repository root): python3 -I validation/precision_audit/audit.py
"""

import os, sys, json

HERE0 = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE0))
HERE = os.environ.get("AUDIT_OUT", HERE0)
os.makedirs(HERE, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "build"))
import numpy as np, pandas as pd
from scipy.stats import beta
import paths as P, clean_rules, water_from_wb, relabel

DED = os.environ.get("AUDIT_DEDUP", os.path.join(P.WORK, "dedup_release"))

MIX = clean_rules.MIX
SCM = clean_rules.SCM
D = pd.read_parquet(os.path.join(P.WORK, "raw_release_input.parquet"))
C, _ = relabel.clean_internal(D)
C = water_from_wb.derive(C)
M = pd.read_csv(os.path.join(DED, "members.csv"), low_memory=False)
MX = pd.read_csv(os.path.join(DED, "members_ext.csv"), low_memory=False)
C["obs_cluster"] = M.obs_cluster.values
C["link_type"] = M.link_type.values
C["node"] = M.source_node.values
C["rank_in_cluster"] = MX.rep_order.values
NP = pd.read_csv(os.path.join(DED, "diag", "node_pairs.csv"))
pc = {(a, b): c for a, b, c in NP[["n1", "n2", "c"]].values}
CRN = pd.read_csv(os.path.join(DED, "diag", "const_ratio_nodepairs.csv"))
CRN = CRN[CRN.accepted]
cr = {(a, b): r for a, b, r in CRN[["node_a", "node_b", "ln_ratio"]].values}
p2 = os.path.join(DED, "diag", "const_ratio_noage_nodepairs.csv")
CRN2 = (
    pd.read_csv(p2)
    if os.path.exists(p2) and os.path.getsize(p2) > 1
    else pd.DataFrame(columns=["node_noage", "node_aged", "ln_ratio", "accepted"])
)
cr2 = {(a, b): r for a, b, r, ok in CRN2[["node_noage", "node_aged", "ln_ratio", "accepted"]].values if ok}
multi = C[C.groupby("obs_cluster").record_id.transform("size") > 1].copy()
REP = multi[multi.rank_in_cluster.eq(1)].set_index("obs_cluster")


def pair_c(u, v):
    return pc.get((u, v) if u < v else (v, u), 0)


def judge(m, r):
    """member row m vs representative row r -> (verdict, reason)"""
    a, b = m[MIX].values.astype(float), r[MIX].values.astype(float)
    na, nb = np.isnan(a), np.isnan(b)
    both = ~na & ~nb
    hard = both & (np.abs(a - b) > 1.0)
    soft = (na & ~nb & (b != 0)) | (nb & ~na & (a != 0))
    diff_cols = [MIX[i] for i in np.where(hard | soft)[0]]
    agem, ager = m.age_d, r.age_d
    if pd.notna(agem) and pd.notna(ager) and agem != ager:
        return "mismerge", "different ages"
    dfc = abs(m.fc_MPa - r.fc_MPa)
    if m.link_type.startswith("pointer"):
        return "correct", "builder pointer (same observation)"
    if not diff_cols and dfc <= 0.05 + 1e-6:
        return "correct", "exact copy"
    k = pair_c(m.node, r.node)
    for (u, v_), (fa2, fb2) in [((m.node, r.node), (m.fc_MPa, r.fc_MPa)), ((r.node, m.node), (r.fc_MPa, m.fc_MPa))]:
        if (u, v_) in cr2 and (pd.isna(agem) or pd.isna(ager)):
            if abs(fa2 - np.exp(cr2[(u, v_)]) * fb2) <= 0.12:
                return (
                    ("correct", f"converted copy, age-less side x{np.exp(cr2[(u, v_)]):.4f}")
                    if not diff_cols
                    else ("uncertain", f"age-less converted copy but columns differ: {','.join(diff_cols)}")
                )
    if m.link_type.startswith("const_ratio") or (dfc > 0.1 + 1e-6):
        key = (m.node, r.node) if m.node < r.node else (r.node, m.node)
        if key in cr:
            lr = cr[key]
            fa, fb = (m.fc_MPa, r.fc_MPa) if m.node < r.node else (r.fc_MPa, m.fc_MPa)
            if abs(fa - np.exp(lr) * fb) <= 0.12 and not diff_cols:
                return "correct", f"converted copy x{np.exp(lr):.4f}"
            if abs(fa - np.exp(lr) * fb) <= 0.12:
                return "uncertain", f"converted copy x{np.exp(lr):.4f} but columns differ: {','.join(diff_cols)}"
        if dfc > 0.1 + 1e-6 and m.node != r.node:
            return "mismerge", f"fc differs {dfc:.2f} MPa without a constant-ratio link"
    cw_eq = all(c not in diff_cols for c in ["cement", "water"])
    if (
        cw_eq
        and dfc <= 0.10 + 1e-6
        and set(diff_cols) <= set(SCM + ["coarse_agg", "fine_agg", "sp", "inert_filler", "activator"])
    ):
        if m.node == r.node:
            return "uncertain", f"same source, columns differ: {','.join(diff_cols)}"
        if k >= 20:
            return "correct", f"column swap/drop inside established lineage (K matches {k}): {','.join(diff_cols)}"
        return "uncertain", f"K equal, columns differ ({','.join(diff_cols)}), weak lineage (K matches {k})"
    if not cw_eq and k < 20 and m.node != r.node:
        return "mismerge", f"cement/water differ, weak lineage (K matches {k})"
    return "uncertain", f"columns differ: {','.join(diff_cols)}; dfc {dfc:.2f}; K matches {k}"


# strata
lt = multi.groupby("obs_cluster").link_type.agg(set)


def scm_conf(g):
    r = g[g.rank_in_cluster.eq(1)].iloc[0]
    s_r = (r[SCM].fillna(0) > 1).values
    for _, m in g[g.link_type.eq("lineage_relaxed")].iterrows():
        s_m = (m[SCM].fillna(0) > 1).values
        if (s_m != s_r).any():
            return True
    return False


rel = multi[multi.obs_cluster.isin(lt.index[lt.map(lambda s: "lineage_relaxed" in s)])]
conf = rel.groupby("obs_cluster").apply(scm_conf, include_groups=False)


def stratum(oc):
    s = lt[oc]
    if "const_ratio_noage" in s:
        return "S9_const_ratio_noage"
    if "const_ratio" in s:
        return "S5_const_ratio"
    if "lineage_relaxed" in s:
        return "S4_relaxed_scm_conflict" if conf.get(oc, False) else "S3_relaxed"
    if any(x.startswith("age_imputed") for x in s):
        return "S6_age_imputed"
    if "strict_round" in s:
        return "S2_strict_round"
    if any(x.startswith("pointer") or x == "gp2_sp_ignored" for x in s):
        return "S8_pointer_gp2"
    if "within_source" in s:
        return "S7_within_source"
    return "S1_strict_exact"


ST = pd.Series({oc: stratum(oc) for oc in lt.index}, name="stratum")
NS = {
    "S1_strict_exact": 30,
    "S2_strict_round": 20,
    "S3_relaxed": 30,
    "S4_relaxed_scm_conflict": 40,
    "S5_const_ratio": 40,
    "S6_age_imputed": 25,
    "S7_within_source": 25,
    "S8_pointer_gp2": 12,
    "S9_const_ratio_noage": 20,
}
rng = np.random.default_rng(20261029)
pick = []
for s, n in NS.items():
    ocs = ST.index[ST.eq(s)].values
    pick += list(rng.choice(ocs, size=min(n, len(ocs)), replace=False))
rows, verdict = [], {}
for oc in pick:
    g = multi[multi.obs_cluster.eq(oc)].sort_values("rank_in_cluster")
    r = g.iloc[0]
    vs = []
    order = {"mismerge": 2, "uncertain": 1, "correct": 0}
    for i_, m in g.iloc[1:].iterrows():
        # single linkage: a member is supported if it is a valid copy of at least one other member (best match)
        cands = [judge(m, x) for j_, x in g.iterrows() if j_ != i_]
        v, why = min(cands, key=lambda t: order[t[0]])
        vs.append((v, why))
        rows.append(
            dict(
                obs_cluster=oc,
                stratum=ST[oc],
                record_id=m.record_id,
                node=m.node,
                link_type=m.link_type,
                verdict=v,
                reason=why,
                **{c: m[c] for c in MIX + ["age_d", "fc_MPa"]},
            )
        )
    rows.append(
        dict(
            obs_cluster=oc,
            stratum=ST[oc],
            record_id=r.record_id,
            node=r.node,
            link_type="rep",
            verdict="",
            reason="representative",
            **{c: r[c] for c in MIX + ["age_d", "fc_MPa"]},
        )
    )
    worst = max(vs, key=lambda t: order[t[0]])
    verdict[oc] = dict(stratum=ST[oc], n_members=len(g), verdict=worst[0], reason=worst[1])
A = pd.DataFrame(rows)
# public identifiers in the written table (build/relabel.py; run after build/run_all.sh)
RID = relabel.record_map()
A_pub = A.assign(record_id=A.record_id.map(RID), node=relabel.nodes(A.node))
assert A_pub.record_id.notna().all()
A_pub.to_csv(os.path.join(HERE, "audit_table.csv"), index=False)
V = pd.DataFrame(verdict).T.rename_axis("obs_cluster").reset_index()
V.to_csv(os.path.join(HERE, "audit_verdicts.csv"), index=False)
V[V.verdict.ne("correct")].to_csv(os.path.join(HERE, "audit_not_correct.csv"), index=False)


def cp_upper(x, n, a=0.05):
    return 1.0 if n == 0 else (1.0 if x == n else float(beta.ppf(1 - a / 2, x + 1, n - x)))


pop = ST.value_counts()
out = []
for s, g in V.groupby("stratum"):
    n = len(g)
    x = int(g.verdict.eq("mismerge").sum())
    u = int(g.verdict.eq("uncertain").sum())
    out.append(
        dict(
            stratum=s,
            population_clusters=int(pop[s]),
            sampled=n,
            correct=n - x - u,
            mismerge=x,
            uncertain=u,
            cp95_upper_mismerge=round(cp_upper(x, n), 3),
            cp95_upper_mismerge_plus_uncertain=round(cp_upper(x + u, n), 3),
        )
    )
T = pd.DataFrame(out)
w = T.population_clusters / T.population_clusters.sum()
tot = dict(
    stratum="ALL (population-weighted)",
    population_clusters=int(T.population_clusters.sum()),
    sampled=int(T.sampled.sum()),
    correct=int(T.correct.sum()),
    mismerge=int(T.mismerge.sum()),
    uncertain=int(T.uncertain.sum()),
    weighted_mismerge_rate=round(float((w * T.mismerge / T.sampled).sum()), 4),
    weighted_cp95_upper_mismerge=round(float((w * T.cp95_upper_mismerge).sum()), 4),
    weighted_cp95_upper_mismerge_plus_uncertain=round(float((w * T.cp95_upper_mismerge_plus_uncertain).sum()), 4),
    pooled_unweighted_cp95_upper=round(cp_upper(int(T.mismerge.sum()), int(T.sampled.sum())), 4),
)
T = pd.concat([T, pd.DataFrame([tot])], ignore_index=True)
T.to_csv(os.path.join(HERE, "audit_summary.csv"), index=False)
print(T.to_string())
print(V[V.verdict.ne("correct")].reason.value_counts().head(20).to_string())


# ---------------------------------------------------------------- census: the same rules on every multi-member cluster
cen = []
order = {"mismerge": 2, "uncertain": 1, "correct": 0}
for oc, g in multi.groupby("obs_cluster"):
    g = g.sort_values("rank_in_cluster")
    vs = []
    recs = list(g.iterrows())
    for i_, m in recs[1:]:
        best = None
        for j_, x in recs:
            if j_ == i_:
                continue
            v = judge(m, x)
            if best is None or order[v[0]] < order[best[0]]:
                best = v
            if best[0] == "correct":
                break
        vs.append(best)
    w = max(vs, key=lambda t: order[t[0]])
    cen.append(dict(obs_cluster=oc, stratum=ST[oc], n_members=len(g), verdict=w[0], reason=w[1]))
CE = pd.DataFrame(cen)
CE.to_csv(os.path.join(HERE, "census_verdicts.csv"), index=False)
cs = CE.groupby("stratum").verdict.value_counts().unstack(fill_value=0)
cs["n"] = cs.sum(axis=1)
cs.loc["ALL"] = cs.sum()
cs["mismerge_rate"] = (cs.get("mismerge", 0) / cs.n).round(4)
cs["uncertain_rate"] = (cs.get("uncertain", 0) / cs.n).round(4)
cs.to_csv(os.path.join(HERE, "census_summary.csv"))
print(cs.to_string())
CE[CE.verdict.ne("correct")].to_csv(os.path.join(HERE, "census_not_correct.csv"), index=False)
