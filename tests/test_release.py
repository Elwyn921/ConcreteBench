"""Release tests. Run from the repository root:

    python3 -m pytest -q tests                     # release-only tests run anywhere; build-dependent tests are skipped
    python3 -m pytest -q tests -m "not slow"       # skip the full rebuilds

Two groups:
  * release tests read only data/, docs/ and scripts/: schema, flags, privacy, licence tiers, map_only blanking, cluster closure.
  * build tests also read the non-public build inputs (build/README.md) and the build intermediates in work/ written by
    `sh build/run_all.sh`. They are skipped, with the reason shown, when those inputs are not reachable
    (CONCRETE_BUILD_CONFIG / CONCRETE_BUILD_INPUTS / CONCRETE_WORK_DIR, see build/paths.py). The slow ones (full rebuild)
    are marked `slow`.
"""
import os, sys, json, hashlib, subprocess, shutil
import numpy as np, pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import paths as P
import clean_rules

REL, WORK = P.RELEASE, P.WORK
PY = sys.executable

needs_build = pytest.mark.skipif(not P.build_inputs_available(),
                                 reason="non-public build inputs not available (set CONCRETE_BUILD_CONFIG; see build/README.md)")
needs_work = pytest.mark.skipif(not (P.build_inputs_available() and os.path.exists(os.path.join(WORK, "raw_release_input.parquet"))),
                                reason="build intermediates not available (run build/run_all.sh with the build inputs, or set CONCRETE_WORK_DIR)")


def md5(p):
    h = hashlib.md5(); h.update(open(p, "rb").read()); return h.hexdigest()


def CORR():
    return pd.read_csv(os.path.join(ROOT, "build", "corrections.csv"), dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def R():
    a = pd.read_parquet(os.path.join(REL, "records_core.parquet")); b = pd.read_parquet(os.path.join(REL, "records_ext.parquet"))
    return pd.concat([a, b], ignore_index=True)


@pytest.fixture(scope="module")
def RAW():
    return pd.read_parquet(os.path.join(WORK, "raw_release_input.parquet"))


# ================================================================ release tests (data/ only)
REQUIRED = ["record_id", "deposit_id", "dataset_origin", "source_id", "raw_file", "raw_sheet", "raw_row", "row_source_id",
            "obs_cluster", "is_representative", "representative_rank", "is_representative_core", "source_node", "source_cluster",
            "paper_id", "paper_level_source", "link_type", "license_class", "upstream_row_id", "upstream_block",
            "fc_MPa", "age_d"] + clean_rules.MIX


def test_checksums():
    """data/ matches SHA256SUMS (the published files are byte-identical to the release build)."""
    lines = [l.split(None, 1) for l in open(os.path.join(ROOT, "SHA256SUMS")).read().splitlines() if l.strip()]
    listed = {f.strip().lstrip("*") for _, f in lines}
    present = {os.path.relpath(os.path.join(dp, f), ROOT) for dp, _, fs in os.walk(os.path.join(ROOT, "data")) for f in fs
               if "__pycache__" not in dp and not f.startswith(".")}
    assert listed == present, (listed ^ present)                 # every file in data/ is covered, nothing else
    for h, f in lines:
        p = os.path.join(ROOT, f.strip().lstrip("*"))
        d = hashlib.sha256()
        with open(p, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 20), b""): d.update(b)
        assert d.hexdigest() == h, f


def test_schema_columns(R):
    miss = [c for c in REQUIRED if c not in R.columns]
    assert not miss, miss
    assert R.record_id.is_unique
    for name in ["SCHEMA.md", "SCHEMA_zh.md"]:                        # every column documented in both languages
        doc = open(os.path.join(ROOT, "docs", name), encoding="utf-8").read()
        undocumented = [c for c in R.columns if f"`{c}`" not in doc]
        assert not undocumented, f"columns missing from docs/{name}: {undocumented}"


def test_flags_strict_bool(R):
    F = [c for c in R.columns if c.startswith("flag_")]
    assert len(F) >= 20
    bad = [c for c in F if R[c].dtype != bool]
    assert not bad, bad
    for c in ["is_representative", "is_representative_core", "values_withheld"]:
        assert R[c].dtype == bool


# ---------------------------------------------------------------- privacy: everything released is on a public whitelist
RECORD_COLUMNS = [
    "record_id", "deposit_id", "dataset_origin", "source_id", "legacy_source_id", "sub_source", "raw_file", "raw_sheet", "raw_row",
    "raw_row_key", "library_table_file", "library_table_id", "library_row", "row_source_id", "row_source_kind", "build_part", "cement", "slag",
    "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm", "water", "sp", "coarse_agg", "fine_agg", "inert_filler",
    "activator", "wb", "wb_reported", "scm_reported_zero", "age_d", "fc_MPa", "fc_unit_src", "specimen_shape", "specimen_size_mm",
    "aspect_ratio", "curing_T", "curing_RH", "curing_regime", "country", "design_grade", "cement_type", "cement_brand",
    "cement_fc3d", "cement_fc28d", "slump_mm", "cast_date", "batch_id", "notes", "specimen_note", "lineage_note",
    "material_subfamily", "material_family", "source_node", "obs_cluster", "source_cluster", "link_type", "representative_rank",
    "license_class", "is_representative", "is_representative_core", "n_members", "paper_id", "paper_link", "paper_id_cluster",
    "paper_level_source", "upstream_ref", "upstream_row_id", "upstream_block", "flag_no_age", "flag_no_mix_kg",
    "flag_scm_unknown", "flag_parse_dup", "flag_error", "flag_age_conflict", "flag_derived_aggregate", "flag_augmented",
    "flag_replicate_stats_inconsistent", "flag_unsplit_compilation", "flag_age_label_unverified", "flag_geo_water_is_extra",
    "flag_naoh_molarity_implausible", "flag_water_reducer_not_in_sp", "flag_scm_percent_only", "flag_rule_scm_na0",
    "flag_rule_mk_to_cc", "flag_rule_coarse_na0", "flag_rule_sp_na0", "flag_rule_sp_from_admixture_text",
    "flag_base_recipe_unreported", "flag_scm_type_unknown", "flag_depositor_excluded", "flag_water_derived_from_wb",
    "agg_density_implied", "flag_volume_impossible", "flag_agg_density_atypical", "flag_aggregate_packing", "flag_wb_atypical",
    "values_withheld"]
MEMBER_COLUMNS = ["record_id", "license_class", "deposit_id", "source_node", "obs_cluster", "representative_record_id",
                  "representative_rank", "is_representative", "is_representative_core", "link_type", "source_cluster",
                  "paper_id", "paper_id_cluster", "paper_level_source"]
BUILD_PARTS = {"earlier_library", "earlier_library_parsed_later", "download_2026-10-27", "download_2026-10-29"}
ROW_SOURCE_KINDS = {"doi", "ref", "station", "lab", "none"}
PAPER_LINKS = {"compilation_ref_tierA", "compilation_ref_tierB", "bcc_doi", "bcc_benchmark_doi", "paper_level_deposit", "row_doi",
               "anonymised_plant_source", "compilation_ref_list"}
LINK_TYPES = {"rep", "within_source", "gp2_sp_ignored", "pointer_dd62_v3_v2", "strict_exact", "strict_round", "lineage_relaxed",
              "const_ratio", "const_ratio_noage", "age_imputed_strict", "age_imputed_relaxed"}
LEGACY_LAYERS = {"V2_public_upstream", "V2_external_upstream"}        # earlier names of the 12 article-table sources


def test_release_is_whitelisted(R):
    """Every row, column and enumerated value of the release is on a public whitelist (no row of any other origin)."""
    assert list(R.columns) == RECORD_COLUMNS
    assert R.dataset_origin.isin(P.RELEASE_ORIGINS).all(), set(R.dataset_origin) - P.RELEASE_ORIGINS
    assert R.source_node.str.split("::").str[0].isin(P.RELEASE_ORIGINS).all()
    node = R.paper_level_source[R.paper_level_source.str.startswith("node:")].str[5:]
    assert node.str.split("::").str[0].isin(P.RELEASE_ORIGINS).all()
    assert R.paper_level_source.str.startswith(("node:", "paper:")).all()
    assert R.legacy_source_id.dropna().str.split("::").str[0].isin(LEGACY_LAYERS).all()
    assert R.build_part.isin(BUILD_PARTS).all()
    assert R.row_source_kind.dropna().isin(ROW_SOURCE_KINDS).all()
    assert R.paper_link.dropna().isin(PAPER_LINKS).all()
    assert R.link_type.isin(LINK_TYPES).all()
    assert R.license_class.isin(["core_ccby", "ext_ccbync", "map_only"]).all()
    # record ids: V4-<layer>-n for the earlier library, V42-/V43-<deposit...>-n for later additions
    p = R.record_id.str.extract(r"^(V4|V42|V43)-(.+)-(\d+)$")
    assert p.notna().all().all()
    v4 = p[0].eq("V4")
    assert p[1][v4].isin(P.RELEASE_ORIGINS | LEGACY_LAYERS).all()
    assert all(a.startswith(d) or a == s_ for a, d, s_ in zip(p[1][~v4], R.deposit_id[~v4], R.source_id[~v4]))
    # every deposit with rows is a public repository record with a URL
    dep = pd.read_csv(os.path.join(REL, "deposits.csv")).set_index("deposit_id")
    assert R.deposit_id.isin(dep.index).all()
    assert dep.loc[R.deposit_id.unique(), "url"].str.match(r"https?://").all()
    # companion tables describe exactly the released rows / sources
    M = pd.read_csv(os.path.join(REL, "members.csv"), low_memory=False)
    assert list(M.columns) == MEMBER_COLUMNS and set(M.record_id) == set(R.record_id)
    assert set(M.source_node) == set(R.source_node) and set(M.deposit_id) == set(R.deposit_id)
    S = pd.read_csv(os.path.join(REL, "sources.csv"))
    assert set(S.source_node) == set(R.source_node) and S.dataset_origin.isin(P.RELEASE_ORIGINS).all()
    PA = pd.read_csv(os.path.join(REL, "papers.csv"))
    assert set(n for s in PA.nodes for n in s.split(";")) <= set(R.source_node)
    L = pd.read_parquet(os.path.join(REL, "legacy_columns.parquet"))
    assert set(L.record_id) == set(R.record_id)
    lk = pd.read_csv(os.path.join(REL, "dataset_copy_lookup.csv"))
    assert lk.dataset.str.split("::").str[0].isin(P.RELEASE_ORIGINS).all()


def test_no_machine_paths_or_emails(R):
    """No absolute local path and no e-mail address in any released file."""
    rx_path = r"(?<![\w.])/(?:Users|home|Volumes|private|mnt|root)/"
    rx_mail = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    import re
    for dp, _, fs in os.walk(REL):
        for f in fs:
            if f.endswith((".csv", ".md", ".py")):
                t = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
                assert not re.search(rx_path, t) and not re.search(rx_mail, t), f
    obj = pd.concat([R[c].dropna().astype(str) for c in R.columns if R[c].dtype == object], ignore_index=True)
    assert not obj.str.contains(rx_path).any() and not obj.str.contains(rx_mail).any()


@needs_build
def test_no_private_record_ids(R):
    """No released record id belongs to a row of the raw table whose origin is outside the public build layers."""
    raw = pd.read_parquet(P.V42_RAW, columns=["record_id", "dataset_origin"])
    priv_ids = set(raw.record_id[~raw.dataset_origin.isin(P.PUBLIC_BUILD_ORIGINS)])
    assert len(priv_ids) > 0                                   # the raw table does hold such rows ...
    assert not set(R.record_id) & priv_ids                     # ... and none of them is released


# ---------------------------------------------------------------- licence tiers
def test_tier_consistent_across_files(R):
    tier = R.deposit_id.map(pd.read_csv(os.path.join(REL, "deposits.csv")).set_index("deposit_id").release_tier)
    assert (tier == R.license_class).all()
    core = pd.read_parquet(os.path.join(REL, "records_core.parquet"), columns=["license_class"])
    ext = pd.read_parquet(os.path.join(REL, "records_ext.parquet"), columns=["license_class"])
    assert core.license_class.isin(["core_ccby", "map_only"]).all() and ext.license_class.eq("ext_ccbync").all()


@needs_work
def test_tier_rows_match_decision(R):
    """Per deposit: rows = release_decision raw_rows minus the removed rows (earlier transcription layer, parse duplicates,
    summary rows; work/scope_report.csv)."""
    RD = pd.read_csv(P.RELEASE_DECISION)
    SR = pd.read_csv(os.path.join(WORK, "scope_report.csv"))
    removed = SR[~SR.kept].groupby("deposit_id").rows.sum()          # earlier transcription layer + parse duplicates + summary rows
    old = R[R.build_part.ne("download_2026-10-29")]
    got = old.groupby("deposit_id").size()
    exp = RD.set_index("deposit_id").raw_rows.sub(removed, fill_value=0)
    exp = exp[exp > 0]
    diff = got.reindex(exp.index).fillna(0) - exp
    assert (diff == 0).all(), diff[diff != 0]
    assert set(got.index) == set(exp.index)
    by_tier = old.groupby("license_class").size().to_dict()
    tier_of = RD.set_index("deposit_id").release_tier
    rem_t = removed.groupby(removed.index.map(tier_of)).sum()
    exp_t = {t: int(n - rem_t.get(t, 0)) for t, n in {"core_ccby": 81551, "ext_ccbync": 12535, "map_only": 1317}.items()}
    assert by_tier == exp_t, (by_tier, exp_t)


def test_v2_layer_removed(R):
    """Release scope: no median rows and no transcription of a data deposit from the earlier layer; only the 12 paper-level
    sources remain."""
    assert not R.dataset_origin.str.startswith("V2").any() and not R.source_node.str.startswith("V2").any()
    pap = R[R.dataset_origin.eq("paper")]
    assert pap.deposit_id.str.startswith("DOI_").all() and pap.deposit_id.nunique() == 12
    assert pap.legacy_source_id.str.startswith("V2_").all() and R.legacy_source_id[R.dataset_origin.ne("paper")].isna().all()
    assert (pap.source_node == "paper::" + pap.deposit_id.str[4:]).all()
    assert not R.flag_parse_dup.any()                                    # parse duplicates removed (project artefacts)
    S = pd.read_csv(os.path.join(REL, "sources.csv"))
    assert not S.source_node.str.startswith("V2").any()
    assert not R.flag_derived_aggregate.any()
    lk = pd.read_csv(os.path.join(REL, "dataset_copy_lookup.csv"))
    assert not lk.astype(str).apply(lambda c: c.str.contains("V2_")).any().any()


# ---------------------------------------------------------------- map_only: lineage only, values withheld everywhere
def test_map_only_values_blank(R):
    mo = R[R.license_class.eq("map_only")]
    assert mo.values_withheld.all() and R.values_withheld.eq(R.license_class.eq("map_only")).all()
    dep = pd.read_csv(os.path.join(REL, "deposits.csv"))
    assert len(mo) == int(dep.rows_raw[dep.release_tier.eq("map_only")].sum())
    vals = clean_rules.MIX + ["fc_MPa", "age_d", "wb", "wb_reported", "notes", "lineage_note"]
    assert mo[vals].isna().all().all()
    assert not R.is_representative[R.license_class.eq("map_only")].any()
    # every value / context column (not only the mix, fc and age) is empty on map_only rows
    ident = {"record_id", "deposit_id", "dataset_origin", "source_id", "legacy_source_id", "raw_file", "raw_sheet", "raw_row",
             "library_table_file", "library_table_id", "library_row", "row_source_id", "row_source_kind", "build_part", "material_family",
             "source_node", "obs_cluster", "source_cluster", "link_type", "representative_rank", "license_class",
             "is_representative", "is_representative_core", "n_members", "paper_id", "paper_link", "paper_id_cluster",
             "paper_level_source", "upstream_ref", "upstream_row_id", "upstream_block", "values_withheld"}
    rest = [c for c in R.columns if c not in ident and not c.startswith("flag_")]
    assert mo[rest].isna().all().all(), [c for c in rest if mo[c].notna().any()]
    # no map_only row shares an observation cluster with a row that carries values (nothing to read off a copy)
    assert not R.obs_cluster[~R.values_withheld].isin(set(mo.obs_cluster)).any()
    # the legacy columns are blank for map_only rows too
    L = pd.read_parquet(os.path.join(REL, "legacy_columns.parquet"))
    assert set(L.record_id) == set(R.record_id)
    assert L[L.record_id.isin(set(mo.record_id))].drop(columns="record_id").isna().all().all()


@needs_work
def test_map_only_row_count_matches_decision(R):
    mo = R[R.license_class.eq("map_only")]
    RD = pd.read_csv(P.RELEASE_DECISION); SR = pd.read_csv(os.path.join(WORK, "scope_report.csv"))
    mo_dep = set(RD.deposit_id[RD.release_tier.eq("map_only")])
    assert len(mo) == 1317 - int(SR[~SR.kept & SR.deposit_id.isin(mo_dep)].rows.sum())


# ---------------------------------------------------------------- raw values untouched / closure
VAL = clean_rules.MIX + ["wb", "age_d", "fc_MPa", "specimen_shape", "specimen_size_mm", "curing_T", "curing_RH", "material_family"]


@needs_work
def test_values_equal_raw_input(R, RAW):
    X = R[~R.values_withheld].set_index("record_id")[VAL]
    Y = RAW.set_index("record_id").loc[X.index, VAL]
    for c in VAL:
        a, b = X[c], Y[c]
        same = (a == b) | (a.isna() & b.isna())
        assert same.all(), (c, int((~same).sum()))


@needs_build
def test_v42_values_equal_v42_raw(R):
    """Released values equal the raw table, except the cells of build/corrections.csv, which hold the corrected value."""
    raw = pd.read_parquet(P.V42_RAW).set_index("record_id")
    X = R[~R.values_withheld & R.build_part.ne("download_2026-10-29")].set_index("record_id")
    Y = raw.loc[X.index]
    C = CORR()
    for c in VAL:
        fixed = set(C.record_id[C.column.eq(c)])
        keep = ~X.index.isin(fixed)
        same = (X[c] == Y[c]) | (X[c].isna() & Y[c].isna())
        assert same[keep].all(), c
        for r in C[C.column.eq(c)].itertuples():
            v = X.at[r.record_id, c]
            assert (pd.isna(v) and r.new == "") or np.isclose(float(v), float(r.new)), (r.record_id, c)


def test_cluster_closure(R):
    g = R.groupby("obs_cluster")
    assert (g.representative_rank.min() == 1).all()
    assert (g.representative_rank.agg(lambda s: s.is_unique)).all()
    nrep = g.is_representative.sum()
    has_val = g.values_withheld.agg(lambda s: (~s).any())
    assert (nrep[has_val] == 1).all() and (nrep[~has_val] == 0).all()
    assert (g.is_representative_core.sum() <= 1).all()
    core_rep = R[R.is_representative_core]
    assert core_rep.license_class.eq("core_ccby").all()
    M = pd.read_csv(os.path.join(REL, "members.csv"), low_memory=False)
    assert len(M) == len(R) and set(M.record_id) == set(R.record_id)


def test_mass_balance_report(R):
    """Not a hard rule on data (values are raw): report the share of complete mixes with total mass in 1,800-2,900 kg/m3."""
    X = R[~R.values_withheld]
    comp = clean_rules.MIX
    full = X[["cement", "water", "fine_agg", "coarse_agg"]].notna().all(axis=1) & X.coarse_agg.gt(0)
    tot = X.loc[full, comp].fillna(0).sum(axis=1)
    share = float(tot.between(1800, 2900).mean())
    print(f"\n[mass balance] complete concrete mixes {int(full.sum())}, share with total mass 1,800-2,900 kg/m3: {share:.3f}")
    assert share > 0.8


def test_clean_rules_script_is_build_copy():
    # the shipped script is a byte copy of the rules used by the build
    assert md5(os.path.join(REL, "scripts", "clean_rules.py")) == md5(os.path.join(ROOT, "build", "clean_rules.py"))
    assert md5(os.path.join(REL, "scripts", "water_from_wb.py")) == md5(os.path.join(ROOT, "build", "water_from_wb.py"))


def code_ast(path):
    """AST dump of a module without docstrings: equal for files that differ only in comments and docstrings."""
    import ast
    t = ast.parse(open(path).read())
    for n in ast.walk(t):
        b = getattr(n, "body", None)
        if isinstance(b, list) and b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant) \
                and isinstance(b[0].value.value, str):
            n.body = b[1:]
    return ast.dump(t)


@needs_build
def test_clean_rules_script_reproduces_v42_exp(R):
    # ... and the same code as the rules of the earlier build (comments and docstrings were edited for publication)
    assert code_ast(os.path.join(REL, "scripts", "clean_rules.py")) == code_ast(os.path.join(P.V42_EXP, "clean_rules.py"))
    cr = clean_rules
    X = R[~R.values_withheld & R.build_part.ne("download_2026-10-29")].copy()
    X["flag_unit_converted"] = None; X["flag_mortar"] = None
    C, _ = cr.clean(X.reset_index(drop=True))
    E = pd.read_parquet(os.path.join(P.V42_EXP, "records.parquet")).set_index("record_id")
    C = C.set_index("record_id")
    ids = C.index.intersection(E.index).difference(set(CORR().record_id))       # corrected rows differ by design
    assert len(ids) > 60000
    for c in clean_rules.MIX:
        a, b = C.loc[ids, c], E.loc[ids, c]
        same = (np.isclose(a, b) & a.notna() & b.notna()) | (a.isna() & b.isna())
        assert same.all(), (c, int((~same).sum()))


def test_apply_clean_rules_script_runs(tmp_path):
    """The stand-alone cleaning script runs on the published table (release-only)."""
    out = tmp_path / "clean.parquet"
    subprocess.run([PY, "-I", "-B", os.path.join(REL, "scripts", "apply_clean_rules.py"), os.path.join(REL, "records_core.parquet"),
                    "--out", str(out)], check=True, capture_output=True)
    C = pd.read_parquet(out)
    core = pd.read_parquet(os.path.join(REL, "records_core.parquet"), columns=["record_id", "values_withheld"])
    assert len(C) == int((~core.values_withheld).sum())        # map_only rows have no values and are dropped by the script
    assert {"core_complete", "clean_flags"} <= set(C.columns)


# ---------------------------------------------------------------- lineage specifics
def test_marani_unsplit_flag(R):
    assert R.flag_unsplit_compilation[R.deposit_id.isin(["MENDELEY_85r7bh4zsz_v1", "MENDELEY_98583gp5hp_v1", "ZENODO_15473351",
                                                         "ZENODO_21051633", "ZENODO_19387776"])].all()
    u = R[R.upstream_row_id.notna() & ~R.upstream_row_id.astype(str).str.contains(";")]
    assert u.groupby("upstream_row_id").obs_cluster.nunique().max() == 1   # one S2 row -> one observation cluster


@needs_build
def test_marani_s2_rows_share_cluster(R):
    MS = pd.read_csv(P.MARANI_MAP)
    u = MS[(MS.n_s2_matches == 1) & MS.s2_index.notna()]
    oc = R.set_index("record_id").obs_cluster
    g = u.assign(oc=u.record_id.map(oc)).groupby("s2_index").oc.nunique()
    assert (g == 1).all(), int((g > 1).sum())
    x = R[R.upstream_ref.notna()]
    assert len(x) == int(MS.s2_index.notna().sum())


def test_named_flags(R):
    assert R.flag_replicate_stats_inconsistent[R.source_id.eq("ZENODO_10553470")].all()
    assert int(R.flag_augmented.sum()) == 300 and R.flag_augmented[R.flag_augmented].eq(R.source_id.eq("ZENODO_4620872")[R.flag_augmented]).all()
    # round 2 (decisions 2026-10-29)
    w = R[R.flag_water_derived_from_wb]
    assert len(w) > 0 and w.source_id.eq("ZENODO_22641358").all() and w.water.isna().all()
    assert "flag_strength_converted_suspected" not in R.columns            # withdrawn 2026-10-29
    k = R[R.deposit_id.isin(["DAKS_56.2", "DAKS_491"])]
    assert k.flag_base_recipe_unreported.all() and k.cement.isna().all()


@needs_work
def test_relaxed_scm_conflict_rule():
    """No lineage_relaxed edge across an SCM hard conflict unless the node pair has >= 20 K-matched rows (gated rule)."""
    log = open(os.path.join(WORK, "dedup_release.log")).read()
    assert "candidates blocked by SCM hard conflict" in log
    M = pd.read_csv(os.path.join(WORK, "dedup_release", "members.csv"), low_memory=False)
    D = pd.read_parquet(os.path.join(WORK, "raw_release_input.parquet"), columns=["silica_fume", "fly_ash", "slag"])
    scm = D[["silica_fume", "fly_ash", "slag"]].fillna(0).sum(axis=1).values > 1
    sh001 = M[M.source_id.eq("ZENODO_23438204")]
    unal_scm = set(M.obs_cluster[M.source_id.eq("ZENODO_23397622_core").values & scm])
    assert not sh001.obs_cluster.isin(unal_scm).any()      # round-1 SH001-Unal merges across an SCM conflict are gone


@needs_work
def test_const_ratio_edges_are_constant():
    E = pd.read_csv(os.path.join(WORK, "dedup_release", "diag", "const_ratio_edges.csv"))
    acc = E[E.outcome.eq("accepted")]
    assert len(acc) > 0
    resid = np.abs(acc.fc_a - np.exp(acc.ln_ratio_nodepair) * acc.fc_b)
    assert (resid <= 0.12 + 1e-9).all()


@needs_work
def test_counts_match_dedup(R):
    c = json.load(open(os.path.join(WORK, "dedup_release", "diag", "counts.json")))
    assert c["n_raw"] == len(R) and c["n_obs_clusters"] == R.obs_cluster.nunique()
    L = pd.read_csv(os.path.join(WORK, "counts_ladder.csv"), index_col=0)
    assert int(L.loc["obs_clusters", "D_release"]) == R.obs_cluster.nunique()
    c42 = json.load(open(os.path.join(WORK, "dedup_earlier_rules_all_layers", "diag", "counts.json")))
    assert c42["n_obs_clusters"] == 64288                     # earlier rules on all public rows incl. the earlier transcription layer


def test_release_numbers_script(R):
    """scripts/release_numbers.py reproduces the numbers quoted in README.md from data/ alone."""
    out = subprocess.run([PY, "-I", "-B", os.path.join(ROOT, "scripts", "release_numbers.py"), "--json"], check=True,
                         capture_output=True, text=True).stdout
    n = json.loads(out)
    assert n["rows"] == len(R) == 87918
    assert n["observation_clusters"] == R.obs_cluster.nunique() == 69255
    assert n["deposits_with_rows"] == 81 and n["paper_level_sources_lower_bound"] == 1141


# ================================================================ reconciliation and idempotence (slow, build inputs)
@pytest.mark.slow
@needs_work
def test_public_partition_is_subset_of_full():
    A = pd.read_csv(os.path.join(P.V42_EXP, "members.csv"), low_memory=False)
    B = pd.read_csv(os.path.join(WORK, "dedup_earlier_rules_all_layers", "members.csv"), low_memory=False)
    A = A[A.dataset_origin.isin(P.PUBLIC_BUILD_ORIGINS)]
    m = A.merge(B, on="record_id", suffixes=("_a", "_b"))
    assert len(m) == len(B)
    assert m.groupby("obs_cluster_a").obs_cluster_b.nunique().max() == 1
    assert m.groupby("obs_cluster_b").obs_cluster_a.nunique().max() == 1
    assert (m.rep_record_id_a == m.rep_record_id_b).all() and (m.link_type_a == m.link_type_b).all()


@pytest.mark.slow
@needs_build
def test_rebuild_idempotent(tmp_path):
    """Full rebuild reproduces the published release tables byte for byte. The rebuild writes its tables to a copy of data/
    under tmp_path (data/ itself is not touched); it still writes CONCRETE_WORK_DIR and validation/new_sources, copy_ledger."""
    files = ["records_core.parquet", "records_ext.parquet", "members.csv", "papers.csv", "sources.csv"]
    out = tmp_path / "release"
    shutil.copytree(REL, out)
    before = {f: md5(os.path.join(REL, f)) for f in files}
    subprocess.run(["sh", os.path.join(ROOT, "build", "run_all.sh")], check=True, capture_output=True,
                   env=dict(os.environ, PY=PY, CONCRETE_RELEASE_DIR=str(out), CONCRETE_WORK_DIR=WORK))
    after = {f: md5(os.path.join(out, f)) for f in files}
    assert before == after


@needs_work
def test_const_ratio_noage():
    """npwgdyy4np (no age) rows that are 0.85 x a BCC value are merged by the age-less constant-ratio rule."""
    E = pd.read_csv(os.path.join(WORK, "dedup_release", "diag", "const_ratio_noage_edges.csv"))
    acc = E[E.outcome.eq("accepted")]
    assert len(acc) > 0 and (np.abs(acc.fc_noage - np.exp(acc.ln_ratio_nodepair) * acc.fc_aged) <= 0.12 + 1e-9).all()
    M = pd.read_csv(os.path.join(WORK, "dedup_release", "members.csv"), low_memory=False)
    assert M.link_type.eq("const_ratio_noage").sum() > 0


# ================================================================ 1.0.0 corrections, plausibility marks, public wording
def test_corrections_in_release(R):
    """Every confirmed correction of build/corrections.csv is in the release: new values, one sentence in notes, rows removed."""
    C = CORR(); RU = pd.read_csv(os.path.join(ROOT, "build", "corrections_rules.csv"))
    assert set(C.correction_id) == set(RU.correction_id) == {"A1", "A2", "S1", "S2", "S3", "S4", "W1", "W2", "W3", "B1"}
    n = C.groupby("correction_id").record_id.nunique()
    assert (n == RU.set_index("correction_id").release_rows.reindex(n.index)).all()
    assert dict(C.groupby("correction_id").record_id.nunique()) == {"A1": 28, "A2": 21, "S1": 60, "S2": 2, "S3": 29, "S4": 122,
                                                                     "W1": 3, "W2": 10, "W3": 1, "B1": 4}
    X = R.set_index("record_id")
    gone = set(C.record_id[C.column.eq("row")])
    assert not gone & set(X.index) and len(gone) == 4
    for r in C[~C.column.isin(["row", "notes_append"])].itertuples():
        v = X.at[r.record_id, r.column]
        if r.column == "wb_reported":
            assert (pd.isna(v) and r.new == "") or str(v) == r.new, (r.record_id, r.column)
        else:
            assert (pd.isna(v) and r.new == "") or np.isclose(float(v), float(r.new)), (r.record_id, r.column, v, r.new)
    for r in C[C.column.eq("notes_append")].itertuples():
        assert str(X.at[r.record_id, "notes"]).endswith(r.new), r.record_id
    assert len(R) == 87918


def test_plausibility_marks(R):
    """agg_density_implied and the four plausibility flags equal concretebench.plausibility on the released values; counts locked."""
    sys.path.insert(0, ROOT)
    from concretebench import plausibility as PLM
    M = PLM.marks(R)
    assert np.allclose(M.agg_density_implied.fillna(-1), R.agg_density_implied.fillna(-1))
    for f in PLM.FLAGS:
        assert (M[f] == R[f]).all(), f
    counts = {f: int(R[f].sum()) for f in PLM.FLAGS}
    assert counts == {"flag_volume_impossible": 420, "flag_agg_density_atypical": 4933, "flag_aggregate_packing": 52,
                      "flag_wb_atypical": 49}, counts
    reps = R[R.is_representative]
    assert {f: int(reps[f].sum()) for f in PLM.FLAGS} == {"flag_volume_impossible": 401, "flag_agg_density_atypical": 4396,
                                                         "flag_aggregate_packing": 46, "flag_wb_atypical": 49}
    d = R.agg_density_implied.dropna()
    assert len(d) == 60455 and abs(d.median() - 2.694) < 1e-9
    assert R.loc[R.values_withheld, PLM.FLAGS].sum().sum() == 0 and R.agg_density_implied[R.values_withheld].isna().all()
    assert not (R.flag_volume_impossible & R.flag_agg_density_atypical).any()
    both_na = R.fine_agg.isna() & R.coarse_agg.isna()                  # version 3: no aggregate columns = incomplete, never a paste
    assert not PLM.mix_type(R)[both_na].eq("paste").any()


def test_unsized_aggregate_not_filled(R):
    """Rows whose aggregate is kept in notes (corrections A1, W3) carry no flag_rule_coarse_na0."""
    unsized = R.notes.fillna("").astype(str).str.contains(r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)")
    assert int(unsized.sum()) == 29 and R.coarse_agg[unsized].isna().all() and not R.flag_rule_coarse_na0[unsized].any()


def test_public_wording(R):
    """No internal build wording in the released free text, sub_source keys or raw_file paths."""
    rx = r"\bV2\b|\bV3\b|\bv2\b|\bv3\b|\bV4(?:\.\d)?\b|dataV\d|[c]anonical|\bFINAL\b|loader|quarantin|nine-X|_V2_AUX"
    for c in ["notes", "lineage_note", "specimen_note"]:
        assert not R[c].dropna().astype(str).str.contains(rx).any(), c
    assert not R.sub_source[R.dataset_origin.eq("paper")].dropna().astype(str).str.match(r"[A-Z]+[0-9]+:").any()      # no transcription prefix
    assert not R.raw_row_key.dropna().astype(str).str.match(r"[A-Z]+[0-9]+:").any()
    rf = R.raw_file.dropna().astype(str)
    assert not rf.str.contains(r"^dataV|^Concrete/|^SH\d{3}_|/unzipped/").any()
    dep = pd.read_csv(os.path.join(REL, "deposits.csv"))
    assert set(dep.ingest_status) <= {"ingested", "not_ingested", "removed_from_scope"}
    for c in ["local_copy", "licence_snapshot", "files_md5"]:
        assert not dep[c].dropna().astype(str).str.contains(r"dataV|WITH_PROVENANCE|SH\d{3}_").any(), c
    assert "origin_type" in pd.read_csv(os.path.join(REL, "sources.csv"), nrows=1).columns
