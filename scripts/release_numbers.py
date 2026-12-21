"""Print every number quoted in README.md, docs/DATASHEET.md and docs/KNOWN_ISSUES.md, computed from the files in this
repository.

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

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # run from a clone without installing
import concretebench as cb
from concretebench import plausibility

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("CONCRETE_RELEASE_DIR", os.path.join(ROOT, "data"))
VAL = os.path.join(ROOT, "validation")


COUNTRY = {  # spellings used by the sources -> one name; the data keep the source's spelling
    "AR": "Argentina",
    "AU": "Australia",
    "BH": "Bahrain",
    "BR": "Brazil",
    "CA": "Canada",
    "CHINA": "China",
    "CL": "Chile",
    "CN": "China",
    "CZ": "Czechia",
    "DE": "Germany",
    "FI": "Finland",
    "FR": "France",
    "GB": "United Kingdom",
    "HR": "Croatia",
    "IL": "Israel",
    "IR": "Iran",
    "IT": "Italy",
    "JP": "Japan",
    "KR": "Korea",
    "NL": "Netherlands",
    "NO": "Norway",
    "NZ": "New Zealand",
    "PT": "Portugal",
    "SE": "Sweden",
    "SG": "Singapore",
    "TH": "Thailand",
    "TR": "Turkey",
    "UK": "United Kingdom",
    "US": "United States",
    "USA": "United States",
}


def count_countries(country) -> int:
    """Number of countries and regions in a `country` column, each counted once however the sources spell it."""
    return len({COUNTRY.get(c.upper(), c) for c in country.dropna()})


def load():
    """The two record tables (stacked), members, deposits, papers and the BCC per-paper licences."""
    rows = pd.concat(
        [pd.read_parquet(os.path.join(DATA, f"records_{k}.parquet")) for k in ("core", "ext")], ignore_index=True
    )
    return (
        rows,
        pd.read_csv(os.path.join(DATA, "members.csv"), low_memory=False),
        pd.read_csv(os.path.join(DATA, "deposits.csv")),
        pd.read_csv(os.path.join(DATA, "papers.csv")),
        pd.read_csv(os.path.join(DATA, "bcc_paper_licenses.csv")),
    )


def numbers():
    rows, members, deposits, papers, bcc_papers = load()
    n = {}
    n["rows"] = len(rows)
    n["columns_records"] = int(rows.shape[1])
    n["flag_columns"] = int(sum(c.startswith("flag_") for c in rows.columns))
    n["rows_by_license_class"] = rows.license_class.value_counts().to_dict()
    n["rows_records_core_file"] = int(rows.license_class.isin(["core_ccby", "map_only"]).sum())
    n["rows_records_ext_file"] = int(rows.license_class.eq("ext_ccbync").sum())
    n["observation_clusters"] = int(rows.obs_cluster.nunique())
    n["duplicate_rows"] = n["rows"] - n["observation_clusters"]
    n["duplicate_share"] = round(n["duplicate_rows"] / n["rows"], 6)
    n["clusters_with_values"] = int(rows.is_representative.sum())
    n["clusters_map_only_only"] = n["observation_clusters"] - n["clusters_with_values"]
    n["clusters_with_core_representative"] = int(rows.is_representative_core.sum())

    # deposits
    with_rows = deposits[deposits.rows_raw > 0]
    n["deposits_with_rows"] = int(rows.deposit_id.nunique())
    n["deposits_with_rows_by_tier"] = rows.groupby("license_class").deposit_id.nunique().to_dict()
    n["deposits_csv_rows"] = len(deposits)
    n["deposits_csv_by_ingest_status"] = deposits.ingest_status.value_counts().to_dict()
    n["deposits_licence_registry_before_2026_10_29"] = int(deposits.checked_date.lt("2026-10-29").sum())
    article = with_rows.repository.str.startswith("Journal article")
    repository = with_rows.repository.where(~article, "Journal article (data table)")
    n["deposits_by_repository"] = repository.value_counts().to_dict()
    n["rows_by_repository"] = with_rows.groupby(repository).rows_raw.sum().astype(int).to_dict()
    n["datasets"] = int((rows.dataset_origin + "::" + rows.source_id).nunique())
    n["source_nodes"] = int(rows.source_node.nunique())
    n["source_clusters"] = int(rows.source_cluster.nunique())

    # paper-level sources
    rank1 = members[members.representative_rank.eq(1)]
    sources = rank1.paper_level_source
    n["paper_level_sources_lower_bound"] = int(sources.nunique())
    n["paper_level_sources_resolved_papers"] = int(sources[sources.str.startswith("paper:")].nunique())
    n["paper_level_sources_node_fallback"] = int(sources[sources.str.startswith("node:")].nunique())
    cluster_papers = rank1.paper_id_cluster.dropna().unique()
    n["resolved_papers_doi"] = int(sum(str(p).startswith("10.") for p in cluster_papers))
    n["resolved_papers_non_doi"] = int(len(cluster_papers) - n["resolved_papers_doi"])
    n["clusters_with_paper_share"] = round(float(rank1.paper_id_cluster.notna().mean()), 6)
    n["papers_csv_rows"] = len(papers)
    n["papers_csv_doi"] = int(papers.is_doi.sum())
    n["papers_csv_only_on_non_representative_rows"] = int((~papers.paper_id.isin(set(cluster_papers))).sum())

    # composition
    valued = rows[~rows.values_withheld]
    reps = rows[rows.is_representative]
    family = pd.DataFrame(
        {
            "rows": valued.material_family.fillna("unknown").value_counts(),
            "independent_tests": reps.material_family.fillna("unknown").value_counts(),
        }
    )
    family = family.fillna(0).astype(int)
    n["by_material_family"] = family.sort_values("rows", ascending=False).to_dict(orient="index")
    n["link_type_of_duplicate_rows"] = rows.link_type[rows.representative_rank > 1].value_counts().to_dict()
    # converted copies counted by value: duplicate rows whose fc differs from the rank-1 row by a factor
    # (|ln ratio| > 0.02)
    fc_rank1 = rows[rows.representative_rank.eq(1)].set_index("obs_cluster").fc_MPa
    duplicates = rows[rows.representative_rank > 1]
    ratio = np.exp(np.log(duplicates.fc_MPa / duplicates.obs_cluster.map(fc_rank1)))
    converted = ratio[(np.log(ratio)).abs() > 0.02]
    n["converted_copies_by_value"] = int(len(converted))
    n["converted_copies_factor_0p85"] = int(converted.round(3).eq(0.85).sum())

    def in_deposit(deposit_id):
        return rows.deposit_id.eq(deposit_id)

    n["mendeley_npwgdyy4np_rows_without_age"] = int(rows.age_d[in_deposit("MENDELEY_npwgdyy4np_v2")].isna().sum())
    n["mendeley_c8g7smdgzs_rows_duplicating_other_datasets"] = int(
        (in_deposit("MENDELEY_c8g7smdgzs_v1") & rows.representative_rank.gt(1)).sum()
    )
    n["mendeley_c8g7smdgzs_rows"] = int(in_deposit("MENDELEY_c8g7smdgzs_v1").sum())
    n["mendeley_7chtgrwkv3_rows_without_water"] = int(rows.water[in_deposit("MENDELEY_7chtgrwkv3_v2")].isna().sum())

    # coverage of fields (over independent tests with values)
    n["tests_with_age_share"] = round(float(reps.age_d.notna().mean()), 4)
    n["tests_with_specimen_shape_share"] = round(float(reps.specimen_shape.notna().mean()), 4)
    n["rows_with_specimen_shape_share"] = round(float(valued.specimen_shape.notna().mean()), 4)
    n["tests_with_country_share"] = round(float(reps.country.notna().mean()), 6)
    n["countries"] = count_countries(reps.country)
    n["tests_with_curing_regime_share"] = round(float(reps.curing_regime.notna().mean()), 4)
    n["tests_with_mix_kg_share"] = round(float(1 - valued[valued.is_representative].flag_no_mix_kg.mean()), 6)

    # flags
    flags = [c for c in rows.columns if c.startswith("flag_")]
    n["flag_rows"] = {c: int(rows[c].sum()) for c in flags if rows[c].any()}
    n["flag_independent_tests"] = {c: int(reps[c].sum()) for c in flags if rows[c].any()}
    replicate_flagged = rows[rows.flag_replicate_stats_inconsistent]
    n["flag_replicate_stats_inconsistent_by_deposit"] = replicate_flagged.deposit_id.value_counts().to_dict()
    n["flag_augmented_by_deposit"] = rows[rows.flag_augmented].deposit_id.value_counts().to_dict()
    n["flag_unsplit_compilation_by_deposit"] = rows[rows.flag_unsplit_compilation].deposit_id.value_counts().to_dict()

    # plausibility marks, the default filter of load_tests, and the 1.0.0 corrections
    density = valued.agg_density_implied.dropna()
    n["agg_density_implied"] = dict(
        rows=int(len(density)),
        median=round(float(density.median()), 3),
        share_2p1_3p0=round(float(density.between(2.1, 3.0).mean()), 3),
    )
    v_lo, v_typ, v_hi = plausibility.volumes(valued)
    # rows that rule (d) marked when version 2 read a mortar / UHPC row without aggregate columns as a paste
    # (version 3 no longer marks them)
    as_paste = valued.assign(fine_agg=valued.fine_agg.fillna(0.0), coarse_agg=valued.coarse_agg.fillna(0.0))
    no_aggregate_columns = valued.fine_agg.isna() & valued.coarse_agg.isna()
    read_as_paste = (
        no_aggregate_columns
        & valued.material_family.isin(["mortar", "UHPC"])
        & plausibility.complete(as_paste)
        & (v_hi < 0.88)
    )
    unmarked = valued[read_as_paste & ~valued.flag_volume_impossible]
    n["unmarked_since_rules_version_3"] = unmarked.deposit_id.value_counts().to_dict()
    n["share_rows_incomplete_mix"] = round(float(1 - plausibility.complete(valued).mean()), 3)
    tests = cb.load_tests(data=DATA)
    tests_without_filter = cb.load_tests(
        data=DATA, drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS if f not in plausibility.FLAGS]
    )
    gone = tests_without_filter[~tests_without_filter.record_id.isin(set(tests.record_id))]
    n["default_tests"] = dict(
        tests=len(tests), source_groups=int(tests.paper_level_source.nunique()), deposits=len(cb.cite(tests))
    )
    n["default_drop_plausibility"] = dict(
        tests=len(gone), deposits=int(gone.deposit_id.nunique()), by_deposit=gone.deposit_id.value_counts().to_dict()
    )
    corrections = pd.read_csv(os.path.join(ROOT, "build", "corrections.csv"), dtype=str, keep_default_na=False)
    n["corrections"] = dict(
        corrections=int(corrections.correction_id.nunique()),
        rows_changed=int(corrections.record_id[corrections.column.eq("notes_append")].nunique()),
        rows_removed=int(corrections.record_id[corrections.column.eq("row")].nunique()),
        rows_by_correction=corrections.groupby("correction_id").record_id.nunique().to_dict(),
    )

    # BCC per-paper licences (ext package)
    by_licence = bcc_papers.groupby("crossref_license_class").agg(papers=("doi", "size"), rows=("raw_rows", "sum"))
    n["bcc_paper_licences"] = by_licence.to_dict(orient="index")
    n["clusters_with_paper"] = int(rank1.paper_id_cluster.notna().sum())

    # the two best-known public datasets, as they appear in this library (rows, tests, overlap with other deposits)
    for key, deposit_id in [("uci_yeh1998", "UCI_165"), ("bcc", "ZENODO_18080351")]:
        own = rows[rows.deposit_id.eq(deposit_id)]
        mates = rows[rows.obs_cluster.isin(set(own.obs_cluster)) & rows.deposit_id.ne(deposit_id)]
        n[key] = dict(
            deposit_id=deposit_id,
            rows=len(own),
            independent_tests=int(own.obs_cluster.nunique()),
            tests_also_in_other_deposits=int(mates.obs_cluster.nunique()),
            other_deposits=int(mates.deposit_id.nunique()),
            rows_in_other_deposits=len(mates),
            papers=int(own.paper_id.nunique()),
        )

    # validation tables shipped in validation/ (not recomputed here; see validation/README.md)
    audit = pd.read_csv(os.path.join(VAL, "precision_audit", "audit_summary.csv")).set_index("stratum")
    a = audit.loc["ALL (population-weighted)"]
    n["precision_audit_sample"] = dict(
        clusters=int(a.sampled),
        correct=int(a.correct),
        mismerge=int(a.mismerge),
        uncertain=int(a.uncertain),
        pooled_cp95_upper_mismerge=float(a.pooled_unweighted_cp95_upper),
    )
    census = pd.read_csv(os.path.join(VAL, "precision_audit", "census_summary.csv")).set_index("stratum").loc["ALL"]
    n["precision_census"] = dict(
        multi_member_clusters=int(census.n),
        mismerge=int(round(census.mismerge_rate * census.n)),
        uncertain=int(census.uncertain),
    )
    known_copies = pd.read_csv(os.path.join(VAL, "recall", "known_copy_recall.csv"))
    recall = known_copies[known_copies.applicability.str.startswith("cross-source")].recall
    n["known_copy_recall"] = dict(
        checks=int(len(recall)),
        median=round(float(recall.median()), 3),
        at_least_0p95=int((recall >= 0.95).sum()),
        minimum=round(float(recall.min()), 3),
    )
    replicates = pd.read_csv(os.path.join(VAL, "replicate_statistics", "replicate_statistics.csv")).set_index("source")
    n["replicate_statistics"] = replicates[["rows", "median_group_cv", "heldout_r2", "chi2_p"]].to_dict(orient="index")
    round3 = pd.read_csv(os.path.join(VAL, "plausibility", "round3_sample.csv"))
    judged = round3[round3.stratum.ne("unflagged")].judgement.value_counts()
    n["plausibility_round3"] = dict(
        marked_tests=int(judged.sum()),
        impossible=int(judged.get("impossible", 0)),
        plausible=int(judged.get("plausible", 0)),
        cannot_judge=int(judged.get("cannot_judge", 0)),
    )
    wb = pd.read_csv(os.path.join(VAL, "wb_consistency", "wb_consistency.csv"))
    n["wb_consistency"] = dict(
        tables=len(wb),
        deposits=int(wb.deposit_id.nunique()),
        rows=int(wb.rows_compared.sum()),
        share_agree=round(float((wb.share_agree_with_wb * wb.rows_compared).sum() / wb.rows_compared.sum()), 3),
    )
    return n


def line(key, value, width=52):
    print(f"  {key:<{width}} {value}")


def report(n):
    """The readable report."""
    print("Rows and observations")
    t, g = n["default_tests"], n["default_drop_plausibility"]
    line("load_tests(): tests / source groups / deposits", f"{t['tests']:,} / {t['source_groups']:,} / {t['deposits']}")
    line("  dropped by the two plausibility filter marks", f"{g['tests']} tests from {g['deposits']} deposits")
    line("rows (reported strength values)", f"{n['rows']:,}")
    line("columns of records_core / records_ext (of which flags)", f"{n['columns_records']} ({n['flag_columns']})")
    for k, v in n["rows_by_license_class"].items():
        line(f"  rows {k}", f"{v:,}")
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
    for k, v in n["deposits_by_repository"].items():
        line(f"  {k}", f"{v} deposits, {n['rows_by_repository'][k]:,} rows")
    line(
        "paper-level sources (lower bound)",
        f"{n['paper_level_sources_lower_bound']:,} = {n['paper_level_sources_resolved_papers']:,} resolved papers "
        f"+ {n['paper_level_sources_node_fallback']} dataset-level units",
    )
    line("  resolved papers: DOI / other source id", f"{n['resolved_papers_doi']} / {n['resolved_papers_non_doi']}")
    line("independent tests traced to a paper", f"{n['clusters_with_paper_share']:.1%}")
    line(
        "papers.csv rows (row-level paper ids, all rows)",
        f"{n['papers_csv_rows']:,} ({n['papers_csv_doi']} DOIs; "
        f"{n['papers_csv_only_on_non_representative_rows']} only on duplicate rows)",
    )

    print("By material family (rows with values / independent tests)")
    for k, v in n["by_material_family"].items():
        line(f"  {k}", f"{v['rows']:,} / {v['independent_tests']:,}")

    print("Field coverage (independent tests with values)")
    for k in [
        "tests_with_age_share",
        "tests_with_mix_kg_share",
        "tests_with_specimen_shape_share",
        "rows_with_specimen_shape_share",
        "tests_with_country_share",
        "tests_with_curing_regime_share",
    ]:
        line(k, f"{n[k]:.1%}")
    line("countries", n["countries"])

    print("Duplicate rows by link_type")
    for k, v in n["link_type_of_duplicate_rows"].items():
        line(f"  {k}", f"{v:,}")

    print("Flags (rows / independent tests)")
    for k, v in n["flag_rows"].items():
        line(f"  {k}", f"{v:,} / {n['flag_independent_tests'][k]:,}")
    line("flag_replicate_stats_inconsistent by deposit", n["flag_replicate_stats_inconsistent_by_deposit"])
    line("flag_augmented by deposit", n["flag_augmented_by_deposit"])
    line("flag_unsplit_compilation by deposit", n["flag_unsplit_compilation_by_deposit"])
    a = n["agg_density_implied"]
    line(
        "agg_density_implied: rows / median / share 2.1-3.0",
        f"{a['rows']:,} / {a['median']} / {a['share_2p1_3p0']:.1%}",
    )
    line("rows unmarked since rules version 3 (no aggregate columns)", n["unmarked_since_rules_version_3"])
    line("rows with an incomplete mix", f"{n['share_rows_incomplete_mix']:.1%}")
    c = n["corrections"]
    line(
        "1.0.0 corrections: corrections / rows changed / removed",
        f"{c['corrections']} / {c['rows_changed']} / {c['rows_removed']}",
    )

    print("Copies and known gaps")
    line(
        "duplicate rows that are converted copies (by value)",
        f"{n['converted_copies_by_value']} ({n['converted_copies_factor_0p85']} at factor 0.85)",
    )
    line(
        "Mendeley c8g7smdgzs rows duplicating other datasets",
        f"{n['mendeley_c8g7smdgzs_rows_duplicating_other_datasets']} of {n['mendeley_c8g7smdgzs_rows']}",
    )
    line("Mendeley npwgdyy4np rows without age", n["mendeley_npwgdyy4np_rows_without_age"])
    line("Mendeley 7chtgrwkv3 rows without water", n["mendeley_7chtgrwkv3_rows_without_water"])

    print("Two well-known datasets inside this library")
    for k in ["uci_yeh1998", "bcc"]:
        v = n[k]
        line(
            f"  {k} ({v['deposit_id']})",
            f"{v['rows']:,} rows -> {v['independent_tests']:,} tests; {v['tests_also_in_other_deposits']:,} tests "
            f"also in {v['other_deposits']} other deposits ({v['rows_in_other_deposits']:,} rows); "
            f"papers {v['papers']}",
        )
    line("independent tests traced to a paper (count)", f"{n['clusters_with_paper']:,}")

    print("BCC source papers by Crossref licence (papers / rows)")
    for k, v in n["bcc_paper_licences"].items():
        line(f"  {k}", f"{v['papers']} / {v['rows']:,}")

    print("Validation tables (validation/)")
    a = n["precision_audit_sample"]
    line(
        "precision audit sample: clusters / correct / wrong / uncertain",
        f"{a['clusters']} / {a['correct']} / {a['mismerge']} / {a['uncertain']}"
        f" (pooled 95% upper bound on wrong merges {a['pooled_cp95_upper_mismerge']:.1%})",
    )
    c = n["precision_census"]
    line(
        "same rules on all multi-member clusters",
        f"{c['multi_member_clusters']:,} clusters, {c['mismerge']} wrong, {c['uncertain']} uncertain "
        f"({c['uncertain'] / c['multi_member_clusters']:.1%})",
    )
    k = n["known_copy_recall"]
    line(
        "recall on documented copy relations",
        f"{k['checks']} checks, median {k['median']}, {k['at_least_0p95']} >= 0.95, min {k['minimum']}",
    )
    for s, v in n["replicate_statistics"].items():
        line(
            f"  {s}",
            f"rows {v['rows']:,}, group CV {v['median_group_cv']:.1%}, held-out R2 {v['heldout_r2']}, "
            f"last-digit p {v['chi2_p']:.1g}",
        )
    p3 = n["plausibility_round3"]
    line(
        "plausibility round 3: marked / impossible / plausible / cannot judge",
        f"{p3['marked_tests']} / {p3['impossible']} / {p3['plausible']} / {p3['cannot_judge']} "
        f"({p3['plausible']} of {p3['impossible'] + p3['plausible']} judgeable tests plausible)",
    )
    wbc = n["wb_consistency"]
    line(
        "w/b against the source's ratio: tables / deposits / rows / agree",
        f"{wbc['tables']} / {wbc['deposits']} / {wbc['rows']:,} / {wbc['share_agree']:.1%}",
    )


def main():
    n = numbers()
    if "--json" in sys.argv:
        print(json.dumps(n, indent=1, default=int))
    else:
        report(n)


if __name__ == "__main__":
    main()
