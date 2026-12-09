"""Release tests. Run from the repository root:

    python3 -m pytest -q tests                     # release-only tests run anywhere; build-dependent tests are skipped
    python3 -m pytest -q tests -m "not slow"       # skip the full rebuilds

Two groups:
  * release tests read only data/, docs/ and scripts/: schema, flags, privacy, licence tiers, map_only blanking, cluster
    closure.
  * build tests also read the non-public build inputs (build/README.md) and the build intermediates in work/ written by
    `sh build/run_all.sh`. They are skipped, with the reason shown, when those inputs are not reachable
    (CONCRETE_BUILD_CONFIG / CONCRETE_BUILD_INPUTS / CONCRETE_WORK_DIR, see build/paths.py). The build works with the
    identifiers of its inputs; work/record_id_map.csv (written by build/relabel.py) links them to the released record
    ids. The slow ones (full rebuild) are marked `slow`; the byte-identical rebuild also needs the pinned environment.
"""

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from concretebench import plausibility

# build/ holds the build's path configuration and the fill rules it applied
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build"))
import clean_rules
import paths as build_paths
import relabel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE, WORK = build_paths.RELEASE, build_paths.WORK
PY = sys.executable

needs_build = pytest.mark.skipif(
    not build_paths.build_inputs_available(),
    reason="non-public build inputs not available (set CONCRETE_BUILD_CONFIG; see build/README.md)",
)
needs_work = pytest.mark.skipif(
    not (
        build_paths.build_inputs_available()
        and os.path.exists(os.path.join(WORK, "raw_release_input.parquet"))
        and os.path.exists(relabel.RECORD_MAP)
    ),
    reason="build intermediates not available (run build/run_all.sh with the build inputs, or set CONCRETE_WORK_DIR)",
)
# the environment in which the build reproduces data/ byte for byte (the parquet files record the writing versions)
PINNED = {"pandas": "2.3.3", "pyarrow": "20.0.0"}


def pinned_environment():
    import pyarrow

    return pd.__version__ == PINNED["pandas"] and pyarrow.__version__ == PINNED["pyarrow"]


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def corrections():
    return pd.read_csv(os.path.join(ROOT, "build", "corrections.csv"), dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def rows():
    core = pd.read_parquet(os.path.join(RELEASE, "records_core.parquet"))
    ext = pd.read_parquet(os.path.join(RELEASE, "records_ext.parquet"))
    return pd.concat([core, ext], ignore_index=True)


@pytest.fixture(scope="module")
def raw_input():
    return pd.read_parquet(os.path.join(WORK, "raw_release_input.parquet"))


@pytest.fixture(scope="module")
def record_ids():
    """internal record id of the build -> released record id (work/record_id_map.csv)"""
    return relabel.record_map()


# ================================================================ release tests (data/ only)
REQUIRED = [
    "record_id",
    "deposit_id",
    "dataset_origin",
    "source_id",
    "raw_file",
    "raw_sheet",
    "raw_row",
    "row_source_id",
    "obs_cluster",
    "is_representative",
    "representative_rank",
    "is_representative_core",
    "source_node",
    "source_cluster",
    "paper_id",
    "paper_level_source",
    "link_type",
    "license_class",
    "upstream_row_id",
    "upstream_block",
    "fc_MPa",
    "age_d",
] + clean_rules.MIX


def test_checksums():
    """data/ matches SHA256SUMS (the published files are byte-identical to the release build)."""
    lines = [line.split(None, 1) for line in Path(ROOT, "SHA256SUMS").read_text().splitlines() if line.strip()]
    listed = {f.strip().lstrip("*") for _, f in lines}
    present = {
        os.path.relpath(os.path.join(dirpath, f), ROOT)
        for dirpath, _, files in os.walk(os.path.join(ROOT, "data"))
        for f in files
        if "__pycache__" not in dirpath and not f.startswith(".")
    }
    assert listed == present, listed ^ present  # every file in data/ is covered, nothing else
    for digest, f in lines:
        assert sha256(os.path.join(ROOT, f.strip().lstrip("*"))) == digest, f


def test_schema_columns(rows):
    missing = [c for c in REQUIRED if c not in rows.columns]
    assert not missing, missing
    assert rows.record_id.is_unique
    for name in ["SCHEMA.md", "SCHEMA_zh.md"]:  # every column documented in both languages
        doc = Path(ROOT, "docs", name).read_text(encoding="utf-8")
        undocumented = [c for c in rows.columns if f"`{c}`" not in doc]
        assert not undocumented, f"columns missing from docs/{name}: {undocumented}"


def test_flags_strict_bool(rows):
    flags = [c for c in rows.columns if c.startswith("flag_")]
    assert len(flags) >= 20
    bad = [c for c in flags if rows[c].dtype != bool]
    assert not bad, bad
    for c in ["is_representative", "is_representative_core", "values_withheld"]:
        assert rows[c].dtype == bool


# ---------------------------------------------------------------- privacy: everything released is on a public whitelist
RECORD_COLUMNS = [
    "record_id", "deposit_id", "dataset_origin", "source_id", "sub_source", "raw_file", "raw_sheet", "raw_row",
    "raw_row_key", "row_source_id", "row_source_kind", "build_part", "cement", "slag", "fly_ash", "silica_fume",
    "limestone", "calcined_clay",
    "other_scm", "water", "sp", "coarse_agg", "fine_agg", "inert_filler", "activator", "wb", "wb_reported",
    "scm_reported_zero", "age_d", "fc_MPa", "fc_unit_src", "specimen_shape", "specimen_size_mm", "aspect_ratio",
    "curing_T", "curing_RH", "curing_regime", "country", "design_grade", "cement_type", "cement_brand", "cement_fc3d",
    "cement_fc28d", "slump_mm", "cast_date", "batch_id", "notes", "specimen_note", "lineage_note", "material_subfamily",
    "material_family", "source_node", "obs_cluster", "source_cluster", "link_type", "representative_rank",
    "license_class", "is_representative", "is_representative_core", "n_members", "paper_id", "paper_link",
    "paper_id_cluster", "paper_level_source", "upstream_ref", "upstream_row_id", "upstream_block", "flag_no_age",
    "flag_no_mix_kg", "flag_scm_unknown", "flag_parse_dup", "flag_error", "flag_age_conflict", "flag_derived_aggregate",
    "flag_augmented", "flag_replicate_stats_inconsistent", "flag_unsplit_compilation", "flag_age_label_unverified",
    "flag_geo_water_is_extra", "flag_naoh_molarity_implausible", "flag_water_reducer_not_in_sp",
    "flag_scm_percent_only", "flag_rule_scm_na0", "flag_rule_mk_to_cc", "flag_rule_coarse_na0", "flag_rule_sp_na0",
    "flag_rule_sp_from_admixture_text", "flag_base_recipe_unreported", "flag_scm_type_unknown",
    "flag_depositor_excluded", "flag_water_derived_from_wb", "agg_density_implied", "flag_volume_impossible",
    "flag_agg_density_atypical", "flag_aggregate_packing", "flag_wb_atypical", "values_withheld",
]  # fmt: skip
MEMBER_COLUMNS = [
    "record_id", "license_class", "deposit_id", "source_node", "obs_cluster", "representative_record_id",
    "representative_rank", "is_representative", "is_representative_core", "link_type", "source_cluster", "paper_id",
    "paper_id_cluster", "paper_level_source",
]  # fmt: skip
BUILD_PARTS = {"earlier_library", "earlier_library_parsed_later", "download_2026-10-27", "download_2026-10-29"}
ROW_SOURCE_KINDS = {"doi", "ref", "station", "lab", "none"}
PAPER_LINKS = {
    "compilation_ref_tierA",
    "compilation_ref_tierB",
    "bcc_doi",
    "bcc_benchmark_doi",
    "paper_level_deposit",
    "row_doi",
    "anonymised_plant_source",
    "compilation_ref_list",
}
LINK_TYPES = {
    "rep",
    "within_source",
    "gp2_sp_ignored",
    "pointer_dd62_v3_v2",
    "strict_exact",
    "strict_round",
    "lineage_relaxed",
    "const_ratio",
    "const_ratio_noage",
    "age_imputed_strict",
    "age_imputed_relaxed",
}


def test_release_is_whitelisted(rows):
    """Every row, column and enumerated value of the release is on a public whitelist (no row of any other origin)."""
    origins = build_paths.RELEASE_ORIGINS
    assert list(rows.columns) == RECORD_COLUMNS
    assert rows.dataset_origin.isin(origins).all(), set(rows.dataset_origin) - origins
    assert rows.source_node.str.split("::").str[0].isin(origins).all()
    node = rows.paper_level_source[rows.paper_level_source.str.startswith("node:")].str[5:]
    assert node.str.split("::").str[0].isin(origins).all()
    assert rows.paper_level_source.str.startswith(("node:", "paper:")).all()
    # source_node = <dataset_origin>::<source_id> (BCC_benchmark adds the paper DOI; paper rows are named by their DOI)
    key = rows.dataset_origin + "::" + rows.source_id
    bench = rows.dataset_origin.eq("BCC_benchmark")
    assert (rows.source_node[~bench] == key[~bench]).all()
    assert (rows.source_node[bench] == key[bench] + "::" + rows.row_source_id[bench]).all()
    assert rows.build_part.isin(BUILD_PARTS).all()
    assert rows.row_source_kind.dropna().isin(ROW_SOURCE_KINDS).all()
    assert rows.paper_link.dropna().isin(PAPER_LINKS).all()
    assert rows.link_type.isin(LINK_TYPES).all()
    assert rows.license_class.isin(["core_ccby", "ext_ccbync", "map_only"]).all()
    # record ids: R + 6 digits, one per row, numbered without gaps (opaque; the order is the build's assembled table)
    assert rows.record_id.str.fullmatch(r"R\d{6}").all()
    assert set(rows.record_id) == {f"R{i:06d}" for i in range(1, len(rows) + 1)}
    # every deposit with rows is a public repository record with a URL
    deposits = pd.read_csv(os.path.join(RELEASE, "deposits.csv")).set_index("deposit_id")
    assert rows.deposit_id.isin(deposits.index).all()
    assert deposits.loc[rows.deposit_id.unique(), "url"].str.match(r"https?://").all()
    # companion tables describe exactly the released rows / sources
    members = pd.read_csv(os.path.join(RELEASE, "members.csv"), low_memory=False)
    assert list(members.columns) == MEMBER_COLUMNS and set(members.record_id) == set(rows.record_id)
    assert set(members.source_node) == set(rows.source_node) and set(members.deposit_id) == set(rows.deposit_id)
    sources = pd.read_csv(os.path.join(RELEASE, "sources.csv"))
    assert set(sources.source_node) == set(rows.source_node) and sources.dataset_origin.isin(origins).all()
    papers = pd.read_csv(os.path.join(RELEASE, "papers.csv"))
    assert {n for s in papers.nodes for n in s.split(";")} <= set(rows.source_node)
    assert not os.path.exists(os.path.join(RELEASE, "legacy_columns.parquet"))  # no longer released (1.0.1)
    lookup = pd.read_csv(os.path.join(RELEASE, "dataset_copy_lookup.csv"))
    assert lookup.dataset.str.split("::").str[0].isin(origins).all()


def test_no_machine_paths_or_emails(rows):
    """No absolute local path and no e-mail address in any released file."""
    rx_path = r"(?<![\w.])/(?:Users|home|Volumes|private|mnt|root)/"
    rx_mail = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    for dirpath, _, files in os.walk(RELEASE):
        for f in files:
            if f.endswith((".csv", ".md", ".py")):
                text = Path(dirpath, f).read_text(encoding="utf-8", errors="replace")
                assert not re.search(rx_path, text) and not re.search(rx_mail, text), f
    text = [rows[c].dropna().astype(str) for c in rows.columns if rows[c].dtype == object]
    text_cells = pd.concat(text, ignore_index=True)
    assert not text_cells.str.contains(rx_path).any() and not text_cells.str.contains(rx_mail).any()


@needs_work
def test_no_private_record_ids(rows, record_ids):
    """No released row comes from a row of the raw table whose origin is outside the public build layers."""
    raw = pd.read_parquet(build_paths.EARLIER_RAW, columns=["record_id", "dataset_origin"])
    private_ids = set(raw.record_id[~raw.dataset_origin.isin(build_paths.PUBLIC_BUILD_ORIGINS)])
    assert len(private_ids) > 0  # the raw table does hold such rows ...
    assert set(record_ids.values()) == set(rows.record_id)
    assert not set(record_ids) & private_ids  # ... and none of them is released


# ---------------------------------------------------------------- licence tiers
def test_tier_consistent_across_files(rows):
    tier = rows.deposit_id.map(pd.read_csv(os.path.join(RELEASE, "deposits.csv")).set_index("deposit_id").release_tier)
    assert (tier == rows.license_class).all()
    core = pd.read_parquet(os.path.join(RELEASE, "records_core.parquet"), columns=["license_class"])
    ext = pd.read_parquet(os.path.join(RELEASE, "records_ext.parquet"), columns=["license_class"])
    assert core.license_class.isin(["core_ccby", "map_only"]).all() and ext.license_class.eq("ext_ccbync").all()


@needs_work
def test_tier_rows_match_decision(rows):
    """Per deposit: rows = release_decision raw_rows minus the removed rows (earlier transcription layer, parse
    duplicates, summary rows; work/scope_report.csv)."""
    decisions = pd.read_csv(build_paths.RELEASE_DECISION)
    scope = pd.read_csv(os.path.join(WORK, "scope_report.csv"))
    # earlier transcription layer + parse duplicates + summary rows
    removed = scope[~scope.kept].groupby("deposit_id").rows.sum()
    old = rows[rows.build_part.ne("download_2026-10-29")]
    got = old.groupby("deposit_id").size()
    exp = decisions.set_index("deposit_id").raw_rows.sub(removed, fill_value=0)
    exp = exp[exp > 0]
    diff = got.reindex(exp.index).fillna(0) - exp
    assert (diff == 0).all(), diff[diff != 0]
    assert set(got.index) == set(exp.index)
    by_tier = old.groupby("license_class").size().to_dict()
    tier_of = decisions.set_index("deposit_id").release_tier
    removed_by_tier = removed.groupby(removed.index.map(tier_of)).sum()
    decided = {"core_ccby": 81551, "ext_ccbync": 12535, "map_only": 1317}
    expected = {t: int(n - removed_by_tier.get(t, 0)) for t, n in decided.items()}
    assert by_tier == expected, (by_tier, expected)


def test_v2_layer_removed(rows):
    """Release scope: no median rows and no transcription of a data deposit from the earlier layer; only the 12
    paper-level sources remain."""
    assert not rows.dataset_origin.str.startswith("V2").any() and not rows.source_node.str.startswith("V2").any()
    pap = rows[rows.dataset_origin.eq("paper")]
    assert pap.deposit_id.str.startswith("DOI_").all() and pap.deposit_id.nunique() == 12
    assert (pap.source_node == "paper::" + pap.deposit_id.str[4:]).all()
    assert not rows.flag_parse_dup.any()  # parse duplicates removed (project artefacts)
    sources = pd.read_csv(os.path.join(RELEASE, "sources.csv"))
    assert not sources.source_node.str.startswith("V2").any()
    assert not rows.flag_derived_aggregate.any()
    lookup = pd.read_csv(os.path.join(RELEASE, "dataset_copy_lookup.csv"))
    assert not lookup.astype(str).apply(lambda c: c.str.contains("V2_")).any().any()


# ---------------------------------------------------------------- map_only: lineage only, values withheld everywhere
def test_map_only_values_blank(rows):
    map_only = rows[rows.license_class.eq("map_only")]
    assert map_only.values_withheld.all() and rows.values_withheld.eq(rows.license_class.eq("map_only")).all()
    dep = pd.read_csv(os.path.join(RELEASE, "deposits.csv"))
    assert len(map_only) == int(dep.rows_raw[dep.release_tier.eq("map_only")].sum())
    values = clean_rules.MIX + ["fc_MPa", "age_d", "wb", "wb_reported", "notes", "lineage_note"]
    assert map_only[values].isna().all().all()
    assert not rows.is_representative[rows.license_class.eq("map_only")].any()
    # every value / context column (not only the mix, fc and age) is empty on map_only rows
    identifiers = {
        "record_id", "deposit_id", "dataset_origin", "source_id", "raw_file", "raw_sheet", "raw_row",
        "row_source_id", "row_source_kind", "build_part", "material_family", "source_node", "obs_cluster",
        "source_cluster", "link_type",
        "representative_rank", "license_class", "is_representative", "is_representative_core", "n_members", "paper_id",
        "paper_link", "paper_id_cluster", "paper_level_source", "upstream_ref", "upstream_row_id", "upstream_block",
        "values_withheld",
    }  # fmt: skip
    rest = [c for c in rows.columns if c not in identifiers and not c.startswith("flag_")]
    assert map_only[rest].isna().all().all(), [c for c in rest if map_only[c].notna().any()]
    # no map_only row shares an observation cluster with a row that carries values (nothing to read off a copy)
    assert not rows.obs_cluster[~rows.values_withheld].isin(set(map_only.obs_cluster)).any()


@needs_work
def test_map_only_row_count_matches_decision(rows):
    map_only = rows[rows.license_class.eq("map_only")]
    decisions = pd.read_csv(build_paths.RELEASE_DECISION)
    scope = pd.read_csv(os.path.join(WORK, "scope_report.csv"))
    map_only_deposits = set(decisions.deposit_id[decisions.release_tier.eq("map_only")])
    assert len(map_only) == 1317 - int(scope[~scope.kept & scope.deposit_id.isin(map_only_deposits)].rows.sum())


# ---------------------------------------------------------------- raw values untouched / closure
VAL = clean_rules.MIX + [
    "wb",
    "age_d",
    "fc_MPa",
    "specimen_shape",
    "specimen_size_mm",
    "curing_T",
    "curing_RH",
    "material_family",
]


@needs_work
def test_values_equal_raw_input(rows, raw_input, record_ids):
    released = rows[~rows.values_withheld].set_index("record_id")[VAL]
    raw = raw_input.assign(record_id=raw_input.record_id.map(record_ids)).set_index("record_id")
    raw = raw.loc[released.index, VAL]
    for c in VAL:
        a, b = released[c], raw[c]
        same = (a == b) | (a.isna() & b.isna())
        assert same.all(), (c, int((~same).sum()))


@needs_work
def test_values_equal_earlier_raw(rows, record_ids):
    """Released values equal the raw table, except the cells of build/corrections.csv, which hold the corrected
    value."""
    raw = pd.read_parquet(build_paths.EARLIER_RAW)
    raw = raw[raw.record_id.isin(record_ids)]
    raw = raw.assign(record_id=raw.record_id.map(record_ids)).set_index("record_id")
    released = rows[~rows.values_withheld & rows.build_part.ne("download_2026-10-29")].set_index("record_id")
    raw_released = raw.loc[released.index]
    fixes = corrections()
    fixes = fixes[fixes.column.ne("row")].assign(record_id=lambda t: t.record_id.map(record_ids))
    for c in VAL:
        fixed = set(fixes.record_id[fixes.column.eq(c)])
        keep = ~released.index.isin(fixed)
        same = (released[c] == raw_released[c]) | (released[c].isna() & raw_released[c].isna())
        assert same[keep].all(), c
        for r in fixes[fixes.column.eq(c)].itertuples():
            v = released.at[r.record_id, c]
            assert (pd.isna(v) and r.new == "") or np.isclose(float(v), float(r.new)), (r.record_id, c)


def test_cluster_closure(rows):
    g = rows.groupby("obs_cluster")
    assert (g.representative_rank.min() == 1).all()
    assert (g.representative_rank.agg(lambda s: s.is_unique)).all()
    n_representatives = g.is_representative.sum()
    has_values = g.values_withheld.agg(lambda s: (~s).any())
    assert (n_representatives[has_values] == 1).all() and (n_representatives[~has_values] == 0).all()
    assert (g.is_representative_core.sum() <= 1).all()
    core_representatives = rows[rows.is_representative_core]
    assert core_representatives.license_class.eq("core_ccby").all()
    members = pd.read_csv(os.path.join(RELEASE, "members.csv"), low_memory=False)
    assert len(members) == len(rows) and set(members.record_id) == set(rows.record_id)


def test_mass_balance_report(rows):
    """Not a hard rule on data (values are raw): report the share of complete mixes with total mass in 1,800-2,900
    kg/m3."""
    valued = rows[~rows.values_withheld]
    full = valued[["cement", "water", "fine_agg", "coarse_agg"]].notna().all(axis=1) & valued.coarse_agg.gt(0)
    total = valued.loc[full, clean_rules.MIX].fillna(0).sum(axis=1)
    share = float(total.between(1800, 2900).mean())
    print(
        f"\n[mass balance] complete concrete mixes {int(full.sum())}, share with total mass 1,800-2,900 kg/m3: "
        f"{share:.3f}"
    )
    assert share > 0.8


def test_clean_rules_script_is_build_copy():
    # the shipped script is a byte copy of the rules used by the build
    assert md5(os.path.join(RELEASE, "scripts", "clean_rules.py")) == md5(os.path.join(ROOT, "build", "clean_rules.py"))
    assert md5(os.path.join(RELEASE, "scripts", "water_from_wb.py")) == md5(
        os.path.join(ROOT, "build", "water_from_wb.py")
    )


def code_ast(path, strings=None):
    """AST dump of a module without docstrings: equal for files that differ only in comments and docstrings.
    strings: optional function applied to every other string constant (e.g. the source keys of the release)."""
    tree = ast.parse(Path(path).read_text())
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(body, list)
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(getattr(body[0], "value", None), ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            node.body = body[1:]
    if strings is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                node.value = strings(node.value)
    return ast.dump(tree)


@needs_work
def test_clean_rules_script_reproduces_earlier_dedup(rows, record_ids):
    # ... and the same code as the rules of the earlier build (comments and docstrings were edited for publication; the
    # source keys are written in their public form, build/relabel.py)
    earlier_script = os.path.join(build_paths.EARLIER_DEDUP, "clean_rules.py")
    assert code_ast(os.path.join(RELEASE, "scripts", "clean_rules.py")) == code_ast(earlier_script, relabel.node)
    assert code_ast(os.path.join(RELEASE, "scripts", "clean_rules.py")) != code_ast(earlier_script)
    earlier_rows = rows[~rows.values_withheld & rows.build_part.ne("download_2026-10-29")].copy()
    earlier_rows["flag_unit_converted"] = None
    earlier_rows["flag_mortar"] = None
    cleaned, _ = clean_rules.clean(earlier_rows.reset_index(drop=True))
    expected = pd.read_parquet(os.path.join(build_paths.EARLIER_DEDUP, "records.parquet"))
    expected = expected.assign(record_id=expected.record_id.map(record_ids)).dropna(subset=["record_id"])
    expected = expected.set_index("record_id")
    cleaned = cleaned.set_index("record_id")
    # corrected rows differ by design
    ids = cleaned.index.intersection(expected.index).difference(set(corrections().record_id.map(record_ids)))
    assert len(ids) > 60000
    for c in clean_rules.MIX:
        a, b = cleaned.loc[ids, c], expected.loc[ids, c]
        same = (np.isclose(a, b) & a.notna() & b.notna()) | (a.isna() & b.isna())
        assert same.all(), (c, int((~same).sum()))


def test_apply_clean_rules_script_runs(tmp_path):
    """The stand-alone cleaning script runs on the published table (release-only)."""
    out = tmp_path / "clean.parquet"
    script = os.path.join(RELEASE, "scripts", "apply_clean_rules.py")
    records = os.path.join(RELEASE, "records_core.parquet")
    subprocess.run([PY, "-I", "-B", script, records, "--out", str(out)], check=True, capture_output=True)
    cleaned = pd.read_parquet(out)
    core = pd.read_parquet(records, columns=["record_id", "values_withheld"])
    assert len(cleaned) == int((~core.values_withheld).sum())  # map_only rows have no values and are dropped
    assert {"core_complete", "clean_flags"} <= set(cleaned.columns)


# ---------------------------------------------------------------- lineage specifics
def test_marani_unsplit_flag(rows):
    compilations = [
        "MENDELEY_85r7bh4zsz_v1",
        "MENDELEY_98583gp5hp_v1",
        "ZENODO_15473351",
        "ZENODO_21051633",
        "ZENODO_19387776",
    ]
    assert rows.flag_unsplit_compilation[rows.deposit_id.isin(compilations)].all()
    u = rows[rows.upstream_row_id.notna() & ~rows.upstream_row_id.astype(str).str.contains(";")]
    assert u.groupby("upstream_row_id").obs_cluster.nunique().max() == 1  # one S2 row -> one observation cluster


@needs_work
def test_marani_s2_rows_share_cluster(rows, record_ids):
    s2_map = pd.read_csv(build_paths.MARANI_MAP)
    u = s2_map[(s2_map.n_s2_matches == 1) & s2_map.s2_index.notna()]
    oc = rows.set_index("record_id").obs_cluster
    g = u.assign(oc=u.record_id.map(record_ids).map(oc)).groupby("s2_index").oc.nunique()
    assert (g == 1).all(), int((g > 1).sum())
    x = rows[rows.upstream_ref.notna()]
    assert len(x) == int(s2_map.s2_index.notna().sum())


def test_named_flags(rows):
    assert rows.flag_replicate_stats_inconsistent[rows.source_id.eq("ZENODO_10553470")].all()
    augmented = rows.flag_augmented
    assert int(augmented.sum()) == 300 and augmented[augmented].eq(rows.source_id.eq("ZENODO_4620872")[augmented]).all()
    # round 2 (decisions 2026-10-29)
    w = rows[rows.flag_water_derived_from_wb]
    assert len(w) > 0 and w.source_id.eq("ZENODO_22641358").all() and w.water.isna().all()
    assert "flag_strength_converted_suspected" not in rows.columns  # withdrawn 2026-10-29
    k = rows[rows.deposit_id.isin(["DAKS_56.2", "DAKS_491"])]
    assert k.flag_base_recipe_unreported.all() and k.cement.isna().all()


@needs_work
def test_relaxed_scm_conflict_rule():
    """No lineage_relaxed edge across an SCM hard conflict unless the node pair has >= 20 K-matched rows (gated
    rule)."""
    log = Path(WORK, "dedup_release.log").read_text()
    assert "candidates blocked by SCM hard conflict" in log
    members = pd.read_csv(os.path.join(WORK, "dedup_release", "members.csv"), low_memory=False)
    scm_columns = ["silica_fume", "fly_ash", "slag"]
    raw = pd.read_parquet(os.path.join(WORK, "raw_release_input.parquet"), columns=scm_columns)
    scm = raw[scm_columns].fillna(0).sum(axis=1).values > 1
    plant_batches = members[members.source_id.eq("ZENODO_23438204")]
    with_scm = set(members.obs_cluster[members.source_id.eq("ZENODO_23397622_core").values & scm])
    # first-round merges of ZENODO_23438204 rows with ZENODO_23397622 rows across an SCM conflict are gone
    assert not plant_batches.obs_cluster.isin(with_scm).any()


@needs_work
def test_const_ratio_edges_are_constant():
    edges = pd.read_csv(os.path.join(WORK, "dedup_release", "diag", "const_ratio_edges.csv"))
    accepted = edges[edges.outcome.eq("accepted")]
    assert len(accepted) > 0
    resid = np.abs(accepted.fc_a - np.exp(accepted.ln_ratio_nodepair) * accepted.fc_b)
    assert (resid <= 0.12 + 1e-9).all()


@needs_work
def test_counts_match_dedup(rows):
    c = json.loads(Path(WORK, "dedup_release", "diag", "counts.json").read_text())
    assert c["n_raw"] == len(rows) and c["n_obs_clusters"] == rows.obs_cluster.nunique()
    ladder = pd.read_csv(os.path.join(WORK, "counts_ladder.csv"), index_col=0)
    assert int(ladder.loc["obs_clusters", "D_release"]) == rows.obs_cluster.nunique()
    c42 = json.loads(Path(WORK, "dedup_earlier_rules_all_layers", "diag", "counts.json").read_text())
    assert c42["n_obs_clusters"] == 64288  # earlier rules on all public rows incl. the earlier transcription layer


def test_release_numbers_script(rows):
    """scripts/release_numbers.py reproduces the numbers quoted in README.md from data/ alone."""
    script = os.path.join(ROOT, "scripts", "release_numbers.py")
    out = subprocess.run([PY, "-I", "-B", script, "--json"], check=True, capture_output=True, text=True).stdout
    n = json.loads(out)
    assert n["rows"] == len(rows) == 87918
    assert n["observation_clusters"] == rows.obs_cluster.nunique() == 69255
    assert n["deposits_with_rows"] == 81 and n["paper_level_sources_lower_bound"] == 1141


# ================================================================ reconciliation and idempotence (slow, build inputs)
@pytest.mark.slow
@needs_work
def test_public_partition_is_subset_of_full():
    full = pd.read_csv(os.path.join(build_paths.EARLIER_DEDUP, "members.csv"), low_memory=False)
    public = pd.read_csv(os.path.join(WORK, "dedup_earlier_rules_all_layers", "members.csv"), low_memory=False)
    full = full[full.dataset_origin.isin(build_paths.PUBLIC_BUILD_ORIGINS)]
    m = full.merge(public, on="record_id", suffixes=("_a", "_b"))
    assert len(m) == len(public)
    assert m.groupby("obs_cluster_a").obs_cluster_b.nunique().max() == 1
    assert m.groupby("obs_cluster_b").obs_cluster_a.nunique().max() == 1
    assert (m.rep_record_id_a == m.rep_record_id_b).all() and (m.link_type_a == m.link_type_b).all()


@pytest.mark.slow
@needs_build
@pytest.mark.skipif(
    not pinned_environment(),
    reason=f"the byte-identical rebuild needs pandas {PINNED['pandas']} and pyarrow {PINNED['pyarrow']} "
    f"(this Python has pandas {pd.__version__}); see build/README.md",
)
def test_rebuild_idempotent(tmp_path):
    """Full rebuild reproduces every table of data/ and the build-written validation tables byte for byte. Everything
    the rebuild writes goes under tmp_path (release, work, validation); the repository is not touched."""
    out = {k: tmp_path / k for k in ["release", "work", "validation"]}
    subprocess.run(
        ["sh", os.path.join(ROOT, "build", "run_all.sh")],
        check=True,
        capture_output=True,
        env=dict(
            os.environ,
            PY=PY,
            CONCRETE_RELEASE_DIR=str(out["release"]),
            CONCRETE_WORK_DIR=str(out["work"]),
            CONCRETE_VALIDATION_DIR=str(out["validation"]),
        ),
    )
    written = sorted(os.listdir(out["release"]))
    shipped = sorted(f for f in os.listdir(RELEASE) if os.path.isfile(os.path.join(RELEASE, f)))
    assert written == shipped
    for f in written:
        assert sha256(out["release"] / f) == sha256(os.path.join(RELEASE, f)), f
    for sub in ["new_sources", "copy_ledger"]:
        for f in os.listdir(out["validation"] / sub):
            assert sha256(out["validation"] / sub / f) == sha256(os.path.join(ROOT, "validation", sub, f)), (sub, f)


@needs_work
def test_const_ratio_noage():
    """npwgdyy4np (no age) rows that are 0.85 x a BCC value are merged by the age-less constant-ratio rule."""
    edges = pd.read_csv(os.path.join(WORK, "dedup_release", "diag", "const_ratio_noage_edges.csv"))
    accepted = edges[edges.outcome.eq("accepted")]
    resid = np.abs(accepted.fc_noage - np.exp(accepted.ln_ratio_nodepair) * accepted.fc_aged)
    assert len(accepted) > 0 and (resid <= 0.12 + 1e-9).all()
    members = pd.read_csv(os.path.join(WORK, "dedup_release", "members.csv"), low_memory=False)
    assert members.link_type.eq("const_ratio_noage").sum() > 0


# ================================================================ 1.0.0 corrections, plausibility marks, public wording
def test_corrections_listed(rows):
    """build/corrections.csv (record ids of the build, see build/README.md): ten corrections, rows per correction."""
    corr = corrections()
    rules = pd.read_csv(os.path.join(ROOT, "build", "corrections_rules.csv"))
    assert (
        set(corr.correction_id)
        == set(rules.correction_id)
        == {"A1", "A2", "S1", "S2", "S3", "S4", "W1", "W2", "W3", "B1"}
    )
    n = corr.groupby("correction_id").record_id.nunique()
    assert (n == rules.set_index("correction_id").release_rows.reindex(n.index)).all()
    rows_by_correction = {
        "A1": 28,
        "A2": 21,
        "S1": 60,
        "S2": 2,
        "S3": 29,
        "S4": 122,
        "W1": 3,
        "W2": 10,
        "W3": 1,
        "B1": 4,
    }
    assert dict(corr.groupby("correction_id").record_id.nunique()) == rows_by_correction
    sentences = corr[corr.column.eq("notes_append")].new
    assert int(rows.notes.fillna("").str.contains("Corrected in 1.0.0: ", regex=False).sum()) == sentences.size
    assert len(rows) == 87918


@needs_work
def test_corrections_in_release(rows, record_ids):
    """Every confirmed correction of build/corrections.csv is in the release: new values, one sentence in notes, rows
    removed."""
    corr = corrections()
    by_record = rows.set_index("record_id")
    gone = set(corr.record_id[corr.column.eq("row")])
    assert not gone & set(record_ids) and len(gone) == 4
    corr = corr[corr.column.ne("row")].assign(record_id=lambda t: t.record_id.map(record_ids))
    assert corr.record_id.notna().all()
    for r in corr[~corr.column.isin(["row", "notes_append"])].itertuples():
        v = by_record.at[r.record_id, r.column]
        if r.column == "wb_reported":
            assert (pd.isna(v) and r.new == "") or str(v) == r.new, (r.record_id, r.column)
        else:
            assert (pd.isna(v) and r.new == "") or np.isclose(float(v), float(r.new)), (r.record_id, r.column, v, r.new)
    for r in corr[corr.column.eq("notes_append")].itertuples():
        assert str(by_record.at[r.record_id, "notes"]).endswith(r.new), r.record_id
    assert len(rows) == 87918


def test_plausibility_marks(rows):
    """agg_density_implied and the four plausibility flags equal concretebench.plausibility on the released values;
    counts locked."""
    computed = plausibility.marks(rows)
    assert np.allclose(computed.agg_density_implied.fillna(-1), rows.agg_density_implied.fillna(-1))
    for f in plausibility.FLAGS:
        assert (computed[f] == rows[f]).all(), f
    counts = {f: int(rows[f].sum()) for f in plausibility.FLAGS}
    assert counts == {
        "flag_volume_impossible": 420,
        "flag_agg_density_atypical": 4933,
        "flag_aggregate_packing": 52,
        "flag_wb_atypical": 49,
    }, counts
    reps = rows[rows.is_representative]
    assert {f: int(reps[f].sum()) for f in plausibility.FLAGS} == {
        "flag_volume_impossible": 401,
        "flag_agg_density_atypical": 4396,
        "flag_aggregate_packing": 46,
        "flag_wb_atypical": 49,
    }
    d = rows.agg_density_implied.dropna()
    assert len(d) == 60455 and abs(d.median() - 2.694) < 1e-9
    withheld = rows.values_withheld
    assert rows.loc[withheld, plausibility.FLAGS].sum().sum() == 0 and rows.agg_density_implied[withheld].isna().all()
    assert not (rows.flag_volume_impossible & rows.flag_agg_density_atypical).any()
    both_na = rows.fine_agg.isna() & rows.coarse_agg.isna()  # version 3: no aggregate columns = incomplete, not a paste
    assert not plausibility.mix_type(rows)[both_na].eq("paste").any()


def test_unsized_aggregate_not_filled(rows):
    """Rows whose aggregate is kept in notes (corrections A1, W3) carry no flag_rule_coarse_na0."""
    unsized_note = r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)"
    unsized = rows.notes.fillna("").astype(str).str.contains(unsized_note)
    assert int(unsized.sum()) == 29 and rows.coarse_agg[unsized].isna().all()
    assert not rows.flag_rule_coarse_na0[unsized].any()


def test_public_wording(rows):
    """No internal build wording in the released free text, sub_source keys or raw_file paths; no internal identifier
    (record ids, build-layer codes, screening numbers, table ids of the earlier library) in any released table; no
    qualitative wording about third-party deposits and no working-note wording in the descriptive text."""
    rx = r"\bV2\b|\bV3\b|\bv2\b|\bv3\b|\bV4(?:\.\d)?\b|dataV\d|[c]anonical|\bFINAL\b|loader|quarantin|nine-X|_V2_AUX"
    for c in ["notes", "lineage_note", "specimen_note"]:
        assert not rows[c].dropna().astype(str).str.contains(rx).any(), c
    internal_ids = r"\bV4[23]?-|\bV3(?:_unparsed)?::|\bDL10(?:27|29)\b|\bV2_|\bSH0\d\d\b|EXTV2|PUBV2|\b[0-9a-f]{20}\b"
    qualitative = r"(?i)\bsuspected\b|implausible|impossible|\bregistry\b|registration|to be (?:checked|confirmed)"
    qualitative += r"|post-generation|decision 20\d\d|by the compiler"
    tables = {"records": rows}
    for name in ["members", "sources", "deposits", "papers", "dataset_copy_lookup"]:
        tables[name] = pd.read_csv(os.path.join(RELEASE, f"{name}.csv"), dtype=str)
    for name, table in tables.items():
        for c in table.columns:
            if table[c].dtype == object:
                text = table[c].dropna().astype(str)
                hit = text.str.contains(internal_ids)
                assert not hit.any(), (name, c, text[hit].iloc[0] if hit.any() else None)
    described = {
        "records": ["notes", "lineage_note", "specimen_note"],
        "sources": ["rank_reason", "upstream"],
        "deposits": ["tier_reason", "ingest_reason", "upstream_caveat", "local_copy", "licence_snapshot"],
    }
    for name, columns in described.items():
        for c in columns:
            text = tables[name][c].dropna().astype(str)
            hit = text.str.contains(qualitative)
            assert not hit.any(), (name, c, text[hit].iloc[0] if hit.any() else None)
    paper_keys = rows.sub_source[rows.dataset_origin.eq("paper")].dropna().astype(str)
    assert not paper_keys.str.match(r"[A-Z]+[0-9]+:").any()  # no transcription prefix
    assert not rows.raw_row_key.dropna().astype(str).str.match(r"[A-Z]+[0-9]+:").any()
    raw_files = rows.raw_file.dropna().astype(str)
    assert not raw_files.str.contains(r"^dataV|^Concrete/|^SH\d{3}_|/unzipped/").any()
    dep = pd.read_csv(os.path.join(RELEASE, "deposits.csv"))
    assert set(dep.ingest_status) <= {"ingested", "not_ingested", "removed_from_scope"}
    for c in ["local_copy", "licence_snapshot", "files_md5"]:
        assert not dep[c].dropna().astype(str).str.contains(r"dataV|WITH_PROVENANCE|SH\d{3}_").any(), c
    assert "origin_type" in pd.read_csv(os.path.join(RELEASE, "sources.csv"), nrows=1).columns
