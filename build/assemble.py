"""Stage 3: raw rows + de-duplication output -> release tables (records_core/ext, members, sources, papers).

Publishes raw values only (no cleaned values); cleaning rules become bool flag_rule_* columns and the stand-alone
script data/scripts/apply_clean_rules.py. Rows of non-public origin never enter (stack_input.py keeps whitelisted build layers only).
Usage: python3 -I build/assemble.py [dedup_dir]      (default work/dedup_release)
"""
import os, sys, re, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))    # repository root: concretebench.plausibility
import numpy as np, pandas as pd
from concretebench import plausibility
import paths as P
import clean_rules
import new_sources_config as NSC
import paperlevel as PL

DD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(P.WORK, "dedup_release")
OUT = P.RELEASE
os.makedirs(OUT, exist_ok=True)

MIX = clean_rules.MIX
VALUE_COLS = MIX + ["wb", "wb_reported", "scm_reported_zero", "age_d", "fc_MPa", "fc_unit_src", "specimen_shape",
                    "specimen_size_mm", "aspect_ratio", "curing_T", "curing_RH", "curing_regime", "country",
                    "design_grade", "cement_type", "cement_brand", "cement_fc3d", "cement_fc28d", "slump_mm",
                    "cast_date", "batch_id", "notes", "specimen_note", "lineage_note", "material_subfamily"]
PROV_COLS = ["record_id", "deposit_id", "dataset_origin", "source_id", "sub_source", "raw_file", "raw_sheet",
             "raw_row", "raw_row_key", "v3_table_file", "v3_table_id", "v3_row", "row_source_id", "row_source_kind",
             "build_part"]
LEGACY_COLUMNS = ["lineage_group", "completeness", "flag_mortar", "flag_hidden_var", "flag_error", "flag_unit_converted",
              "flag_duplicate_within_source", "flag_exact_dup_cross_source", "agg_member_of", "flag_parse_dup",
              "parse_dup_reason", "source_level_src", "substudy_id", "source_level", "flag_aggregated", "aggregation_of",
              "agg_raw_available", "lineage_cluster", "lineage_role", "lb_geo", "flag_wb", "flag_mass", "flag_fc",
              "flag_age", "flag_sp", "mass_sum", "flag_implaus", "tier", "tierA_one", "lineage_rep_src",
              "rep_group_strict", "flag_hidden_var_strict", "indep_cluster", "study_unit"]

# deposits whose rows are an unsplit multi-paper compilation without row-level paper ids
UNSPLIT = {"MENDELEY_85r7bh4zsz_v1", "MENDELEY_98583gp5hp_v1", "ZENODO_15473351", "ZENODO_21051633", "ZENODO_19387776"}
MARANI = {"MENDELEY_85r7bh4zsz_v1", "MENDELEY_98583gp5hp_v1", "ZENODO_15473351", "ZENODO_21051633"}
V2_28D_ORIGINS = {"V2_public", "V2_external", "V2_external_upstream"}
# original file per build layer when the raw table has none: the BCC csv; none for the 12 article tables (transcribed from the article)
PROV_FILE = {"BCC": "ZENODO_18080351/blended_cement_concrete_database.csv"}
# build batch names in the release (the raw table uses internal build numbers)
# (any other value of the raw table's build part is the earlier library collection)
BUILD_PART = {"drive_unparsed": "earlier_library_parsed_later", "downloads_1027": "download_2026-10-27",
              "downloads_1029": "download_2026-10-29"}
# the 12 article-table sources: neutral row keys (the transcription's own prefixes removed; unique within each source)
PAPER_KEY_PREFIX = {"DOI_10.1017/dce.2025.10018": "CAMBRIDGE_DCE2025_", "DOI_10.3390/buildings15244464": "BUILDINGS2025_",
                    "DOI_10.3390/ma13071646": "CHEN_MA13071646_", "DOI_10.3989/ic.83314": "GADVE_IC83314_"}
# release column names of the earlier library's table pointers
RENAME = {"v3_table_file": "library_table_file", "v3_table_id": "library_table_id", "v3_row": "library_row"}
# internal wording that must not reach the released free text (note_text_en.csv maps every occurrence to neutral English)
INTERNAL_TEXT = r"\bV2\b|\bV3\b|\bv2\b|\bv3\b|\bV4(?:\.\d)?\b|dataV\d|[c]anonical|\bFINAL\b|loader|quarantin|nine-X|_V2_AUX"


def raw_file_public(rf, deposit):
    """Original file relative to its deposit: '<deposit or source>/<path in the deposit>' (local collection folders removed)."""
    if not isinstance(rf, str): return rf
    rf = re.sub(r"^SH\d{3}_", "", rf)
    rf = rf.replace("/unzipped/", "/")
    if rf.startswith("Concrete/"): rf = deposit + "/" + rf.split("/")[-1]
    return rf


def public_text(R):
    """Free text written by this project's parsers (notes, lineage_note, specimen_note): cells with internal wording are replaced
    by their neutral English version from build/note_text_en.csv, keyed by column and SHA-1 of the original cell (the original
    text is not stored). A released cell that still holds internal wording stops the build."""
    T = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "note_text_en.csv"), keep_default_na=False)
    for col, g in T.groupby("column", sort=False):
        m = dict(zip(g.source_sha1, g.text_en))
        R[col] = R[col].map(lambda v: m.get(hashlib.sha1(v.encode("utf-8")).hexdigest(), v) if isinstance(v, str) else v)
    for col in ["notes", "lineage_note", "specimen_note"]:
        left = R[col].dropna().astype(str)
        left = left[left.str.contains(INTERNAL_TEXT)]
        assert left.empty, f"{col}: {len(left)} cells with internal wording, e.g. {left.iloc[0][:120]!r}"
    return R


def fl(s):
    return s.astype(str).isin(["1.0", "1", "True", "true"])


def norm_doi(x):
    if not isinstance(x, str) or not x.strip(): return None
    x = x.strip()
    x = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", x, flags=re.I)
    return x.lower() if x.startswith("10.") else None


def main():
    D = pd.read_parquet(os.path.join(P.WORK, "raw_release_input.parquet"))
    M = pd.read_csv(os.path.join(DD, "members.csv"), low_memory=False)
    MX = pd.read_csv(os.path.join(DD, "members_ext.csv"), low_memory=False)
    assert (M.record_id.values == D.record_id.values).all() and (MX.record_id.values == D.record_id.values).all()
    D2, _ = clean_rules.clean(D)
    N = len(D)
    src = D.dataset_origin + "::" + D.source_id

    # ------------------------------------------------------------ deposit and licence tier per row
    deposit = PL.deposit_of(D)
    assert deposit.notna().all(), src[deposit.isna()].unique()[:10]
    RD = pd.read_csv(P.RELEASE_DECISION)
    RDn = pd.DataFrame(NSC.NEW_DEPOSITS) if NSC.NEW_DEPOSITS else RD.iloc[:0]
    DEP = pd.concat([RD, RDn], ignore_index=True)
    tier = deposit.map(DEP.set_index("deposit_id").release_tier)
    assert tier.notna().all() and tier.isin(["core_ccby", "ext_ccbync", "map_only"]).all()

    # ------------------------------------------------------------ provenance
    R = pd.DataFrame(index=D.index)
    R["record_id"] = D.record_id; R["deposit_id"] = deposit
    for c in ["dataset_origin", "source_id", "sub_source"]: R[c] = D[c]
    rf = D.raw_file.copy()
    rf = rf.where(rf.notna(), D.dataset_origin.map(PROV_FILE))
    v3 = D.dataset_origin.eq("V3") & D.v3_table_file.notna()
    rf = rf.where(~v3 | rf.notna(), D.source_id + "/" + D.v3_table_file.astype(str))
    R["raw_file"] = [raw_file_public(a, b) for a, b in zip(rf, deposit)]; R["raw_sheet"] = D.raw_sheet
    rr = D.raw_row.copy()
    isbcc = D.dataset_origin.eq("BCC")
    rr[isbcc] = D.record_id[isbcc].str[-6:].astype(int)       # BCC record suffix = csv row (verified 8,979/8,979)
    R["raw_row"] = rr.astype("Int64")
    R["raw_row_key"] = np.where(D.dataset_origin.str.startswith("V2"), D.sub_source, None)
    R["v3_table_file"] = D.v3_table_file; R["v3_table_id"] = D.v3_table_id; R["v3_row"] = D.v3_row.astype("Int64")
    assert D.v42_part.notna().all() and len(set(D.v42_part) - set(BUILD_PART)) == 1
    R["row_source_id"] = D.row_source_id; R["row_source_kind"] = D.row_source_kind
    R["build_part"] = D.v42_part.map(BUILD_PART).fillna("earlier_library")

    # ------------------------------------------------------------ values (raw, never cleaned)
    for c in VALUE_COLS: R[c] = D[c]
    R["material_family"] = D.material_family
    # confirmed corrections (applied to the values in stack_input.py): one sentence in notes on every corrected row
    CN = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corrections.csv"), dtype=str, keep_default_na=False)
    CN = CN[CN.column.eq("notes_append")].set_index("record_id").new
    hit = R.record_id.isin(CN.index)
    add = R.record_id[hit].map(CN)
    R.loc[hit, "notes"] = np.where(R.notes[hit].notna() & R.notes[hit].astype(str).str.len().gt(0), R.notes[hit].astype(str) + "; " + add, add)

    # ------------------------------------------------------------ lineage
    R["source_node"] = M.source_node.values; R["obs_cluster"] = M.obs_cluster.values
    R["source_cluster"] = M.source_cluster.values; R["link_type"] = M.link_type.values
    R["representative_rank"] = MX.rep_order.values.astype(int)
    R["dedup_rep"] = M.is_rep.values.astype(bool)
    R["license_class"] = tier.values
    order = R.sort_values(["obs_cluster", "representative_rank"])
    valued = order[order.license_class != "map_only"]
    rep_any = valued.drop_duplicates("obs_cluster").record_id
    rep_core = valued[valued.license_class == "core_ccby"].drop_duplicates("obs_cluster").record_id
    R["is_representative"] = R.record_id.isin(set(rep_any))
    R["is_representative_core"] = R.record_id.isin(set(rep_core))
    R["n_members"] = R.groupby("obs_cluster").record_id.transform("size")

    # paper-level source: own paper per row, then one paper per obs_cluster (rep's own > most frequent > lexicographic)
    own, how = PL.own_paper(D, deposit)
    R["paper_id"] = own; R["paper_link"] = how
    R["paper_id_cluster"] = PL.cluster_paper(R.obs_cluster, own, R.representative_rank.eq(1))
    rep_node = R[R.representative_rank.eq(1)].set_index("obs_cluster").source_node
    R["paper_level_source"] = PL.paper_level_source(R.obs_cluster, R.paper_id_cluster, rep_node)

    # Marani 2020 Table S2 upstream
    MS = pd.read_csv(P.MARANI_MAP)
    ms = MS.set_index("record_id")
    hit = D.record_id.isin(ms.index[ms.s2_index.notna()])
    R["upstream_ref"] = np.where(hit, "Marani2020_Materials13_4757_TableS2", None)
    R["upstream_row_id"] = D.record_id.map(ms.s2_index.dropna().astype(str)).where(hit, None)
    R["upstream_block"] = D.record_id.map(ms.s2_block).where(hit).astype("Int64")

    # ------------------------------------------------------------ flags (all strict bool, row level, raw values)
    F = pd.DataFrame(index=D.index)
    ln = D.lineage_note.fillna("")
    F["flag_no_age"] = D.age_d.isna()
    F["flag_no_mix_kg"] = ~D[MIX].notna().any(axis=1)
    F["flag_scm_unknown"] = src.isin(clean_rules.SCM_C)
    F["flag_parse_dup"] = fl(D.flag_parse_dup)
    F["flag_error"] = fl(D.flag_error)
    F["flag_age_conflict"] = MX.exclude_reason_row.fillna("").str.contains("age_conflict").values
    F["flag_derived_aggregate"] = fl(D.flag_aggregated)
    F["flag_augmented"] = ln.str.startswith("SUSPECTED AUGMENTED")
    F["flag_replicate_stats_inconsistent"] = D.source_id.eq("ZENODO_10553470")
    F["flag_unsplit_compilation"] = deposit.isin(UNSPLIT)
    F["flag_age_label_unverified"] = D.dataset_origin.isin(V2_28D_ORIGINS) & D.source_id.str.contains("_28D")
    # modelling-side (arXiv v1: flag only, values untouched)
    GD = pd.read_csv(P.GEO_DECOMP, low_memory=False)
    GD["key"] = GD.source_id + "#" + GD.v3_row.astype(int).astype(str)
    v3key = D.source_id + "#" + D.v3_row.astype("Int64").astype(str)
    gd = GD.drop_duplicates("key").set_index("key")
    sus = gd.suspect_ss_water.astype(str).eq("True") | gd.zero_total.astype(str).eq("True")
    F["flag_geo_water_is_extra"] = (D.dataset_origin.eq("V3") & v3key.map(sus).fillna(False).astype(bool)).values
    F["flag_naoh_molarity_implausible"] = (D.dataset_origin.eq("V3") & v3key.map(gd.M_implaus.astype(str).eq("True")).fillna(False).astype(bool)).values
    wr = D.notes.fillna("").str.extract(r"water_reducer=([0-9.]+)", expand=False).astype(float)
    F["flag_water_reducer_not_in_sp"] = D.source_id.eq("ZENODO_8150177") & wr.gt(0)
    F["flag_scm_percent_only"] = D.source_id.eq("MENDELEY_n7fmt6kz2v_v1")
    # cleaning rules as flags (what clean_rules.py would change on this row)
    cf = D2.clean_flags.fillna("")
    F["flag_rule_scm_na0"] = cf.str.contains("scm_na0:")
    F["flag_rule_mk_to_cc"] = cf.str.contains("mk_other_to_cc")
    # corrected rows whose aggregate is kept in notes (size fraction not stated): coarse NA is not "no coarse aggregate"
    unsized = R.notes.fillna("").astype(str).str.contains(r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)")
    F["flag_rule_coarse_na0"] = cf.str.contains("coarse_na0") & ~unsized.values
    F["flag_rule_sp_na0"] = cf.str.contains("sp_na0_")
    F["flag_rule_sp_from_admixture_text"] = cf.str.contains("gp2_sp_converted")
    for c, v in NSC.extra_flags(D).items(): F[c] = (F[c] | v) if c in F else v
    for c in F.columns: F[c] = F[c].astype(bool)
    R = pd.concat([R, F], axis=1)

    # ------------------------------------------------------------ the 12 paper-level transcriptions: name them by paper
    # (the earlier layer names are internal to this project; consistent with dataset_copy_lookup.csv)
    R.insert(R.columns.get_loc("source_id") + 1, "legacy_source_id", None)
    pl = R.dataset_origin.isin(["V2_public_upstream", "V2_external_upstream"])
    assert R.deposit_id[pl].str.startswith("DOI_").all()
    R.loc[pl, "legacy_source_id"] = R.dataset_origin[pl] + "::" + R.source_id[pl]
    doi = R.deposit_id[pl].str.replace("^DOI_", "", regex=True)
    R.loc[pl, "dataset_origin"] = "paper"; R.loc[pl, "source_id"] = doi
    key = R.sub_source[pl].str.replace(r"^[A-Z]+[0-9]+:", "", regex=True)          # the transcription's own prefix
    key = pd.Series([k[len(PAPER_KEY_PREFIX.get(d, "")):] if isinstance(k, str) and k.startswith(PAPER_KEY_PREFIX.get(d, "")) else k
                     for k, d in zip(key, R.deposit_id[pl])], index=key.index)
    assert not key.dropna().groupby(R.deposit_id[pl]).apply(lambda s: s.duplicated().any()).any()
    R.loc[pl, "sub_source"] = key; R.loc[pl & R.raw_row_key.notna(), "raw_row_key"] = key
    R.loc[pl, "source_node"] = "paper::" + doi
    ren = dict(zip("node:" + R.legacy_source_id[pl], "node:" + R.source_node[pl]))
    R["paper_level_source"] = R.paper_level_source.map(lambda v: ren.get(v, v))

    # ------------------------------------------------------------ map_only: keep rows + lineage, blank values
    mo = R.license_class.eq("map_only")
    for c in VALUE_COLS + ["sub_source", "raw_row_key"]: R.loc[mo, c] = None
    R["values_withheld"] = mo
    R = public_text(R)                      # after blanking: only text that is released

    # ------------------------------------------------------------ plausibility marks (concretebench/plausibility.py), on released values
    PM = plausibility.marks(R)
    for c in plausibility.COLUMNS: R.insert(R.columns.get_loc("values_withheld"), c, PM[c])

    # ------------------------------------------------------------ write
    R = R.drop(columns=["dedup_rep"]).rename(columns=RENAME)
    core = R[R.license_class.isin(["core_ccby", "map_only"])].reset_index(drop=True)
    ext = R[R.license_class.eq("ext_ccbync")].reset_index(drop=True)
    for name, T in [("records_core", core), ("records_ext", ext)]:
        T.to_parquet(os.path.join(OUT, name + ".parquet"), index=False)
        T.to_csv(os.path.join(OUT, name + ".csv"), index=False)
    LG = D[["record_id"] + LEGACY_COLUMNS].copy()
    LG.loc[R.license_class.eq("map_only").values, LEGACY_COLUMNS] = None
    LG.to_parquet(os.path.join(OUT, "legacy_columns.parquet"), index=False)
    rep_of = R[R.is_representative].set_index("obs_cluster").record_id
    MEM = R[["record_id", "license_class", "deposit_id", "source_node", "obs_cluster", "representative_rank",
             "is_representative", "is_representative_core", "link_type", "source_cluster", "paper_id",
             "paper_id_cluster", "paper_level_source"]].copy()
    MEM.insert(5, "representative_record_id", MEM.obs_cluster.map(rep_of))
    MEM.to_csv(os.path.join(OUT, "members.csv"), index=False)
    # papers
    reps = R[R.is_representative | (R.groupby("obs_cluster").is_representative.transform("sum") == 0) & (R.representative_rank == 1)]
    PA = R[R.paper_id.notna()].groupby("paper_id").agg(rows_raw=("record_id", "size"), obs_clusters=("obs_cluster", "nunique"),
                                                       nodes=("source_node", lambda s: ";".join(sorted(set(s)))),
                                                       links=("paper_link", lambda s: ";".join(sorted(set(s)))),
                                                       license_classes=("license_class", lambda s: ";".join(sorted(set(s)))))
    PA["is_doi"] = PA.index.str.startswith("10.")
    PA["rep_rows_as_cluster_paper"] = PA.index.map(reps.paper_id_cluster.value_counts()).fillna(0).astype(int)
    PA.reset_index().to_csv(os.path.join(OUT, "papers.csv"), index=False)
    R.to_parquet(os.path.join(P.WORK, "release_all_rows.parquet"), index=False)
    json.dump({"rows": int(N), "core_rows": len(core), "ext_rows": len(ext), "map_only_rows": int(mo.sum()),
               "obs_clusters": int(R.obs_cluster.nunique()), "flags": [c for c in R.columns if c.startswith("flag_")]},
              open(os.path.join(P.WORK, "assemble.json"), "w"), indent=1)
    print("rows", N, "core", len(core), "ext", len(ext), "map_only", int(mo.sum()), "clusters", R.obs_cluster.nunique(),
          "reps", int(R.is_representative.sum()), "reps_core", int(R.is_representative_core.sum()))


if __name__ == "__main__":
    main()
