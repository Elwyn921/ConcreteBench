"""Print every number quoted in README.md, DATASHEET.md and KNOWN_ISSUES.md, computed from the files in this repository.

    python3 scripts/release_numbers.py            # readable report
    python3 scripts/release_numbers.py --json     # machine-readable (used by tests/test_release.py)

Definitions
  row                       one reported strength value (records_core + records_ext, including map_only rows)
  observation cluster       all rows that report the same physical test (obs_cluster); one per independent test
  duplicate rows            rows - observation clusters
  deposit                   one record in a public repository, or a data table published with an article (deposit_id)
  paper-level source        unit used to count independent sources: the cluster's paper (paper_id_cluster) when it could
                            be resolved, otherwise the representative row's source_node ("node:<...>"); counted over the
                            rank-1 row of every observation cluster. A lower bound: unresolved compilations count once.
"""
import os, sys, json
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("CONCRETE_RELEASE_DIR", os.path.join(ROOT, "data"))
VAL = os.path.join(ROOT, "validation")


def load():
    R = pd.concat([pd.read_parquet(os.path.join(DATA, f"records_{k}.parquet")) for k in ("core", "ext")], ignore_index=True)
    return (R, pd.read_csv(os.path.join(DATA, "members.csv"), low_memory=False), pd.read_csv(os.path.join(DATA, "deposits.csv")),
            pd.read_csv(os.path.join(DATA, "papers.csv")), pd.read_csv(os.path.join(DATA, "bcc_paper_licenses.csv")))


def numbers():
    R, M, DEP, PAP, BCC = load()
    n = {}
    n["rows"] = len(R)
    n["columns_records"] = int(R.shape[1])
    n["flag_columns"] = int(sum(c.startswith("flag_") for c in R.columns))
    n["rows_by_license_class"] = R.license_class.value_counts().to_dict()
    n["rows_records_core_file"] = int(R.license_class.isin(["core_ccby", "map_only"]).sum())
    n["rows_records_ext_file"] = int(R.license_class.eq("ext_ccbync").sum())
    n["observation_clusters"] = int(R.obs_cluster.nunique())
    n["duplicate_rows"] = n["rows"] - n["observation_clusters"]
    n["duplicate_share"] = round(n["duplicate_rows"] / n["rows"], 6)
    n["clusters_with_values"] = int(R.is_representative.sum())
    n["clusters_map_only_only"] = n["observation_clusters"] - n["clusters_with_values"]
    n["clusters_with_core_representative"] = int(R.is_representative_core.sum())
    # deposits
    withrows = DEP[DEP.rows_raw > 0]
    n["deposits_with_rows"] = int(R.deposit_id.nunique())
    n["deposits_with_rows_by_tier"] = R.groupby("license_class").deposit_id.nunique().to_dict()
    n["deposits_csv_rows"] = len(DEP)
    n["deposits_csv_by_ingest_status"] = DEP.ingest_status.value_counts().to_dict()
    n["deposits_licence_registry_before_2026_10_29"] = int(DEP.candidate_id.isna().sum())
    rep = withrows.repository.where(~withrows.repository.str.startswith("Journal article"), "Journal article (data table)")
    n["deposits_by_repository"] = rep.value_counts().to_dict()
    n["rows_by_repository"] = withrows.groupby(rep).rows_raw.sum().astype(int).to_dict()
    n["datasets"] = int((R.dataset_origin + "::" + R.source_id).nunique())
    n["source_nodes"] = int(R.source_node.nunique())
    n["source_clusters"] = int(R.source_cluster.nunique())
    # paper-level sources
    r1 = M[M.representative_rank.eq(1)]
    pls = r1.paper_level_source
    n["paper_level_sources_lower_bound"] = int(pls.nunique())
    n["paper_level_sources_resolved_papers"] = int(pls[pls.str.startswith("paper:")].nunique())
    n["paper_level_sources_node_fallback"] = int(pls[pls.str.startswith("node:")].nunique())
    cp = r1.paper_id_cluster.dropna().unique()
    n["resolved_papers_doi"] = int(sum(str(p).startswith("10.") for p in cp))
    n["resolved_papers_non_doi"] = int(len(cp) - n["resolved_papers_doi"])
    n["clusters_with_paper_share"] = round(float(r1.paper_id_cluster.notna().mean()), 6)
    n["papers_csv_rows"] = len(PAP)
    n["papers_csv_doi"] = int(PAP.is_doi.sum())
    n["papers_csv_only_on_non_representative_rows"] = int((~PAP.paper_id.isin(set(cp))).sum())
    # composition
    V = R[~R.values_withheld]; reps = R[R.is_representative]
    fam = pd.DataFrame({"rows": V.material_family.fillna("unknown").value_counts(),
                        "independent_tests": reps.material_family.fillna("unknown").value_counts()}).fillna(0).astype(int)
    n["by_material_family"] = fam.sort_values("rows", ascending=False).to_dict(orient="index")
    n["link_type_of_duplicate_rows"] = R.link_type[R.representative_rank > 1].value_counts().to_dict()
    # converted copies counted by value: duplicate rows whose fc differs from the rank-1 row by a factor (|ln ratio| > 0.02)
    fc1 = R[R.representative_rank.eq(1)].set_index("obs_cluster").fc_MPa
    dup = R[R.representative_rank > 1]
    ratio = np.exp(np.log(dup.fc_MPa / dup.obs_cluster.map(fc1)))
    conv = ratio[(np.log(ratio)).abs() > 0.02]
    n["converted_copies_by_value"] = int(len(conv))
    n["converted_copies_factor_0p85"] = int(conv.round(3).eq(0.85).sum())
    n["mendeley_npwgdyy4np_rows_without_age"] = int(R.age_d[R.deposit_id.eq("MENDELEY_npwgdyy4np_v2")].isna().sum())
    n["mendeley_c8g7smdgzs_rows_duplicating_other_datasets"] = int((R.deposit_id.eq("MENDELEY_c8g7smdgzs_v1") & R.representative_rank.gt(1)).sum())
    n["mendeley_c8g7smdgzs_rows"] = int(R.deposit_id.eq("MENDELEY_c8g7smdgzs_v1").sum())
    n["mendeley_7chtgrwkv3_rows_without_water"] = int(R.water[R.deposit_id.eq("MENDELEY_7chtgrwkv3_v2")].isna().sum())
    # coverage of fields (over independent tests with values)
    n["tests_with_age_share"] = round(float(reps.age_d.notna().mean()), 4)
    n["tests_with_specimen_shape_share"] = round(float(reps.specimen_shape.notna().mean()), 4)
    n["rows_with_specimen_shape_share"] = round(float(V.specimen_shape.notna().mean()), 4)
    n["tests_with_country_share"] = round(float(reps.country.notna().mean()), 6)
    n["countries"] = int(reps.country.dropna().nunique())
    n["tests_with_curing_regime_share"] = round(float(reps.curing_regime.notna().mean()), 4)
    # flags
    F = [c for c in R.columns if c.startswith("flag_")]
    n["flag_rows"] = {c: int(R[c].sum()) for c in F if R[c].any()}
    n["flag_independent_tests"] = {c: int(reps[c].sum()) for c in F if R[c].any()}
    rs = R[R.flag_replicate_stats_inconsistent]
    n["flag_replicate_stats_inconsistent_by_deposit"] = rs.deposit_id.value_counts().to_dict()
    n["flag_augmented_by_deposit"] = R[R.flag_augmented].deposit_id.value_counts().to_dict()
    n["flag_unsplit_compilation_by_deposit"] = R[R.flag_unsplit_compilation].deposit_id.value_counts().to_dict()
    # plausibility marks, the default filter of load_tests, and the 1.0.0 corrections
    d = V.agg_density_implied.dropna()
    n["agg_density_implied"] = dict(rows=int(len(d)), median=round(float(d.median()), 3), share_2p1_3p0=round(float(d.between(2.1, 3.0).mean()), 3))
    sys.path.insert(0, ROOT)
    from concretebench import plausibility as PLM
    v_lo, v_typ, v_hi = PLM.volumes(V)
    # rows that rule (d) marked when version 2 read a mortar / UHPC row without aggregate columns as a paste (not marked now)
    as_paste = V.assign(fine_agg=V.fine_agg.fillna(0.0), coarse_agg=V.coarse_agg.fillna(0.0))
    v2 = V.fine_agg.isna() & V.coarse_agg.isna() & V.material_family.isin(["mortar", "UHPC"]) & PLM.complete(as_paste) & (v_hi < 0.88)
    n["unmarked_since_rules_version_3"] = V[v2 & ~V.flag_volume_impossible].deposit_id.value_counts().to_dict()
    n["share_rows_incomplete_mix"] = round(float(1 - PLM.complete(V).mean()), 3)
    import concretebench as cb
    T = cb.load_tests(data=DATA)
    T0 = cb.load_tests(data=DATA, drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS if f not in PLM.FLAGS])
    gone = T0[~T0.record_id.isin(set(T.record_id))]
    n["default_tests"] = dict(tests=len(T), source_groups=int(T.paper_level_source.nunique()), deposits=len(cb.cite(T)))
    n["default_drop_plausibility"] = dict(tests=len(gone), deposits=int(gone.deposit_id.nunique()),
                                          by_deposit=gone.deposit_id.value_counts().to_dict())
    pts = T[T.wb.notna() & T.fc_MPa.notna()]                     # the point cloud of the overview figure
    inside = pts.wb.between(0.1, 1.0)
    n["overview_points"] = dict(tests=int(inside.sum()), outside_wb_0p1_1p0=int((~inside).sum()),
                                by_family=pts[inside].material_family.value_counts().to_dict(),
                                geopolymer_tests_without_wb=int(T.material_family.eq("geopolymer").sum()))
    C = pd.read_csv(os.path.join(ROOT, "build", "corrections.csv"), dtype=str, keep_default_na=False)
    n["corrections"] = dict(corrections=int(C.correction_id.nunique()), rows_changed=int(C.record_id[C.column.eq("notes_append")].nunique()),
                            rows_removed=int(C.record_id[C.column.eq("row")].nunique()),
                            rows_by_correction=C.groupby("correction_id").record_id.nunique().to_dict())
    # BCC per-paper licences (ext package)
    g = BCC.groupby("crossref_license_class").agg(papers=("doi", "size"), rows=("raw_rows", "sum"))
    n["bcc_paper_licences"] = g.to_dict(orient="index")
    n["clusters_with_paper"] = int(r1.paper_id_cluster.notna().sum())
    # the two best-known public datasets, as they appear in this library (rows, tests, overlap with other deposits)
    for key, dep in [("uci_yeh1998", "UCI_165"), ("bcc", "ZENODO_18080351")]:
        x = R[R.deposit_id.eq(dep)]
        mates = R[R.obs_cluster.isin(set(x.obs_cluster)) & R.deposit_id.ne(dep)]
        n[key] = dict(deposit_id=dep, rows=len(x), independent_tests=int(x.obs_cluster.nunique()),
                      tests_also_in_other_deposits=int(mates.obs_cluster.nunique()), other_deposits=int(mates.deposit_id.nunique()),
                      rows_in_other_deposits=len(mates), papers=int(x.paper_id.nunique()))
    # validation tables shipped in validation/ (not recomputed here; see validation/README.md)
    A = pd.read_csv(os.path.join(VAL, "precision_audit", "audit_summary.csv")).set_index("stratum")
    a = A.loc["ALL (population-weighted)"]
    n["precision_audit_sample"] = dict(clusters=int(a.sampled), correct=int(a.correct), mismerge=int(a.mismerge),
                                       uncertain=int(a.uncertain), pooled_cp95_upper_mismerge=float(a.pooled_unweighted_cp95_upper))
    c = pd.read_csv(os.path.join(VAL, "precision_audit", "census_summary.csv")).set_index("stratum").loc["ALL"]
    n["precision_census"] = dict(multi_member_clusters=int(c.n), mismerge=int(round(c.mismerge_rate * c.n)), uncertain=int(c.uncertain))
    K = pd.read_csv(os.path.join(VAL, "recall", "known_copy_recall.csv"))
    k = K[K.applicability.str.startswith("cross-source")].recall
    n["known_copy_recall"] = dict(checks=int(len(k)), median=round(float(k.median()), 3), at_least_0p95=int((k >= 0.95).sum()),
                                  minimum=round(float(k.min()), 3))
    Fz = pd.read_csv(os.path.join(VAL, "synthetic_forensics", "forensics.csv")).set_index("source")
    n["forensics"] = Fz[["rows", "median_group_cv", "heldout_r2", "chi2_p"]].to_dict(orient="index")
    S3 = pd.read_csv(os.path.join(VAL, "plausibility", "round3_sample.csv"))
    f3 = S3[S3.stratum.ne("unflagged")].judgement.value_counts()
    n["plausibility_round3"] = dict(marked_tests=int(f3.sum()), impossible=int(f3.get("impossible", 0)), plausible=int(f3.get("plausible", 0)),
                                    cannot_judge=int(f3.get("cannot_judge", 0)))
    WB = pd.read_csv(os.path.join(VAL, "wb_consistency", "wb_consistency.csv"))
    n["wb_consistency"] = dict(tables=len(WB), deposits=int(WB.deposit_id.nunique()), rows=int(WB.rows_compared.sum()),
                               share_agree=round(float((WB.share_agree_with_wb * WB.rows_compared).sum() / WB.rows_compared.sum()), 3))
    return n


def main():
    n = numbers()
    if "--json" in sys.argv:
        print(json.dumps(n, indent=1, default=int)); return
    w = 52
    def line(k, v): print(f"  {k:<{w}} {v}")
    print("Rows and observations")
    t = n["default_tests"]; g = n["default_drop_plausibility"]
    line("load_tests(): tests / source groups / deposits", f"{t['tests']:,} / {t['source_groups']:,} / {t['deposits']}")
    line("  dropped by the two plausibility filter marks", f"{g['tests']} tests from {g['deposits']} deposits")
    line("rows (reported strength values)", f"{n['rows']:,}")
    line("columns of records_core / records_ext (of which flags)", f"{n['columns_records']} ({n['flag_columns']})")
    for k, v in n["rows_by_license_class"].items(): line(f"  rows {k}", f"{v:,}")
    line("rows in records_core / records_ext", f"{n['rows_records_core_file']:,} / {n['rows_records_ext_file']:,}")
    line("observation clusters (independent tests)", f"{n['observation_clusters']:,}")
    line("duplicate rows (rows - clusters)", f"{n['duplicate_rows']:,} ({n['duplicate_share']:.1%})")
    line("clusters with a valued representative", f"{n['clusters_with_values']:,}")
    line("clusters made only of map_only rows", f"{n['clusters_map_only_only']:,}")
    print("Sources")
    line("deposits with rows", f"{n['deposits_with_rows']} {n['deposits_with_rows_by_tier']}")
    line("rows in deposits.csv", f"{n['deposits_csv_rows']} {n['deposits_csv_by_ingest_status']}")
    line("deposits in the pre-2026-10-29 licence registry", n["deposits_licence_registry_before_2026_10_29"])
    line("datasets / source nodes / source clusters", f"{n['datasets']} / {n['source_nodes']} / {n['source_clusters']}")
    for k, v in n["deposits_by_repository"].items(): line(f"  {k}", f"{v} deposits, {n['rows_by_repository'][k]:,} rows")
    line("paper-level sources (lower bound)", f"{n['paper_level_sources_lower_bound']:,} = {n['paper_level_sources_resolved_papers']:,} resolved papers "
         f"+ {n['paper_level_sources_node_fallback']} dataset-level units")
    line("  resolved papers: DOI / other source id", f"{n['resolved_papers_doi']} / {n['resolved_papers_non_doi']}")
    line("independent tests traced to a paper", f"{n['clusters_with_paper_share']:.1%}")
    line("papers.csv rows (row-level paper ids, all rows)", f"{n['papers_csv_rows']:,} ({n['papers_csv_doi']} DOIs; "
         f"{n['papers_csv_only_on_non_representative_rows']} only on duplicate rows)")
    print("By material family (rows with values / independent tests)")
    for k, v in n["by_material_family"].items(): line(f"  {k}", f"{v['rows']:,} / {v['independent_tests']:,}")
    print("Field coverage (independent tests with values)")
    for k in ["tests_with_age_share", "tests_with_specimen_shape_share", "rows_with_specimen_shape_share",
              "tests_with_country_share", "tests_with_curing_regime_share"]: line(k, f"{n[k]:.1%}")
    line("countries", n["countries"])
    print("Duplicate rows by link_type")
    for k, v in n["link_type_of_duplicate_rows"].items(): line(f"  {k}", f"{v:,}")
    print("Flags (rows / independent tests)")
    for k, v in n["flag_rows"].items(): line(f"  {k}", f"{v:,} / {n['flag_independent_tests'][k]:,}")
    line("flag_replicate_stats_inconsistent by deposit", n["flag_replicate_stats_inconsistent_by_deposit"])
    line("flag_augmented by deposit", n["flag_augmented_by_deposit"])
    line("flag_unsplit_compilation by deposit", n["flag_unsplit_compilation_by_deposit"])
    a = n["agg_density_implied"]
    line("agg_density_implied: rows / median / share 2.1-3.0", f"{a['rows']:,} / {a['median']} / {a['share_2p1_3p0']:.1%}")
    line("rows unmarked since rules version 3 (no aggregate columns)", n["unmarked_since_rules_version_3"])
    line("rows with an incomplete mix", f"{n['share_rows_incomplete_mix']:.1%}")
    o = n["overview_points"]
    line("overview figure: tests with w/b 0.1-1.0 and strength", f"{o['tests']:,} ({o['outside_wb_0p1_1p0']} outside) {o['by_family']}")
    c = n["corrections"]
    line("1.0.0 corrections: corrections / rows changed / removed", f"{c['corrections']} / {c['rows_changed']} / {c['rows_removed']}")
    print("Copies and known gaps")
    line("duplicate rows that are converted copies (by value)", f"{n['converted_copies_by_value']} ({n['converted_copies_factor_0p85']} at factor 0.85)")
    line("Mendeley c8g7smdgzs rows duplicating other datasets", f"{n['mendeley_c8g7smdgzs_rows_duplicating_other_datasets']} of {n['mendeley_c8g7smdgzs_rows']}")
    line("Mendeley npwgdyy4np rows without age", n["mendeley_npwgdyy4np_rows_without_age"])
    line("Mendeley 7chtgrwkv3 rows without water", n["mendeley_7chtgrwkv3_rows_without_water"])
    print("Two well-known datasets inside this library")
    for k in ["uci_yeh1998", "bcc"]:
        v = n[k]
        line(f"  {k} ({v['deposit_id']})", f"{v['rows']:,} rows -> {v['independent_tests']:,} tests; {v['tests_also_in_other_deposits']:,} tests "
             f"also in {v['other_deposits']} other deposits ({v['rows_in_other_deposits']:,} rows); papers {v['papers']}")
    line("independent tests traced to a paper (count)", f"{n['clusters_with_paper']:,}")
    print("BCC source papers by Crossref licence (papers / rows)")
    for k, v in n["bcc_paper_licences"].items(): line(f"  {k}", f"{v['papers']} / {v['rows']:,}")
    print("Validation tables (validation/)")
    a = n["precision_audit_sample"]
    line("precision audit sample: clusters / correct / wrong / uncertain", f"{a['clusters']} / {a['correct']} / {a['mismerge']} / {a['uncertain']}"
         f" (pooled 95% upper bound on wrong merges {a['pooled_cp95_upper_mismerge']:.1%})")
    c = n["precision_census"]
    line("same rules on all multi-member clusters", f"{c['multi_member_clusters']:,} clusters, {c['mismerge']} wrong, {c['uncertain']} uncertain "
         f"({c['uncertain'] / c['multi_member_clusters']:.1%})")
    k = n["known_copy_recall"]
    line("recall on documented copy relations", f"{k['checks']} checks, median {k['median']}, {k['at_least_0p95']} >= 0.95, min {k['minimum']}")
    for s, v in n["forensics"].items():
        line(f"  {s}", f"rows {v['rows']:,}, group CV {v['median_group_cv']:.1%}, held-out R2 {v['heldout_r2']}, last-digit p {v['chi2_p']:.1g}")
    p3 = n["plausibility_round3"]
    line("plausibility round 3: marked / impossible / plausible / cannot judge",
         f"{p3['marked_tests']} / {p3['impossible']} / {p3['plausible']} / {p3['cannot_judge']} "
         f"({p3['plausible']} of {p3['impossible'] + p3['plausible']} judgeable tests plausible)")
    wbc = n["wb_consistency"]
    line("w/b against the source's ratio: tables / deposits / rows / agree",
         f"{wbc['tables']} / {wbc['deposits']} / {wbc['rows']:,} / {wbc['share_agree']:.1%}")


if __name__ == "__main__":
    main()
