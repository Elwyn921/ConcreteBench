"""Tests of the loader package (release files only)."""

import inspect
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import concretebench as cb
from concretebench import _data, _release, plausibility

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILTER_MARKS = ("flag_volume_impossible", "flag_aggregate_packing")
UNSIZED_AGGREGATE = r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)"


@pytest.fixture(scope="module")
def tests():
    return cb.load_tests()


# ---------------------------------------------------------------- the public API (names, parameters, defaults)
PUBLIC_API = {
    "DEFAULT_DROP_FLAGS",
    "GROUP_KEYS",
    "MIX",
    "DataChecksumError",
    "DataDownloadError",
    "__version__",
    "cache_dir",
    "cite",
    "data_dir",
    "load_rows",
    "load_table",
    "load_tests",
}
#: (parameter, default) of every public function; annotations are not part of the snapshot
SIGNATURES = {
    "load_tests": [
        ("tiers", "all"),
        ("drop_flags", cb.DEFAULT_DROP_FLAGS),
        ("positive_fc", True),
        ("fill_unreported", False),
        ("data", None),
    ],
    "load_rows": [("tiers", "all"), ("include_withheld", False), ("fill_unreported", False), ("data", None)],
    "load_table": [("name", inspect.Parameter.empty), ("data", None)],
    "cite": [("df", inspect.Parameter.empty), ("data", None)],
    "data_dir": [("path", None)],
    "cache_dir": [],
}
PLAUSIBILITY_FUNCTIONS = ["complete", "marks", "mix_type", "volumes"]


def parameters(function):
    return [(p.name, p.default) for p in inspect.signature(function).parameters.values()]


def test_public_namespace():
    """`__all__` is the public API, and importing the package exposes no other public name (submodules aside)."""
    assert set(cb.__all__) == PUBLIC_API
    assert {n for n in dir(cb) if not n.startswith("_")} - {"plausibility"} == PUBLIC_API - {"__version__"}


def test_public_signatures():
    for name, expected in SIGNATURES.items():
        assert parameters(getattr(cb, name)) == expected, name
    for name in PLAUSIBILITY_FUNCTIONS:
        assert parameters(getattr(plausibility, name)) == [("T", inspect.Parameter.empty)], name
    assert set(PLAUSIBILITY_FUNCTIONS) <= set(plausibility.__all__)


def test_public_constants():
    mix = [
        "cement",
        "slag",
        "fly_ash",
        "silica_fume",
        "limestone",
        "calcined_clay",
        "other_scm",
        "water",
        "sp",
        "coarse_agg",
        "fine_agg",
        "inert_filler",
        "activator",
    ]
    drop_flags = (
        "flag_replicate_stats_inconsistent",
        "flag_augmented",
        "flag_error",
        "flag_age_conflict",
        "flag_volume_impossible",
        "flag_aggregate_packing",
    )
    assert mix == cb.MIX
    assert cb.GROUP_KEYS == ["obs_cluster", "paper_level_source", "source_node", "source_cluster", "deposit_id"]
    assert drop_flags == cb.DEFAULT_DROP_FLAGS
    assert issubclass(cb.DataDownloadError, OSError) and issubclass(cb.DataChecksumError, OSError)
    env = ("CONCRETEBENCH_DATA", "CONCRETEBENCH_CACHE", "CONCRETEBENCH_BASE_URL")
    assert env == (_data.ENV_DATA, _data.ENV_CACHE, _data.ENV_BASE_URL)


# ---------------------------------------------------------------- loading
def test_default_tests_one_row_per_cluster(tests):
    assert tests.obs_cluster.is_unique  # one row per independent test
    assert not tests.values_withheld.any()  # no lineage-only rows
    assert tests.is_representative.all()
    assert not tests[list(cb.DEFAULT_DROP_FLAGS)].any().any()
    assert (tests.fc_MPa > 0).all()
    traceable = ["record_id", "deposit_id", "raw_file", "raw_row", "age_d", "fc_MPa"]
    assert set(cb.GROUP_KEYS + cb.MIX + traceable) <= set(tests.columns)


def test_plausibility_default_filter(tests):
    """1.0.0: load_tests drops the two plausibility marks validated as filters and keeps the two hints
    (validation/plausibility/)."""
    assert set(plausibility.FLAGS) & set(cb.DEFAULT_DROP_FLAGS) == set(FILTER_MARKS)
    assert len(tests) == 61790 and not tests[list(FILTER_MARKS)].any().any()
    assert tests.flag_agg_density_atypical.any() and tests.flag_wb_atypical.any()
    keep = cb.load_tests(drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS if f not in FILTER_MARKS])  # as in docs/USAGE.md
    assert len(keep) == 62235
    assert int(keep.flag_volume_impossible.sum()) == 401 and int(keep.flag_aggregate_packing.sum()) == 46
    assert len(keep) - len(tests) == int((keep.flag_volume_impossible | keep.flag_aggregate_packing).sum()) == 445


def test_default_counts(tests):
    rows = cb.load_rows(include_withheld=True)
    reps = rows[rows.is_representative]
    assert len(rows) == 87918 and rows.obs_cluster.nunique() == 69255 and len(reps) == 67967
    flagged = reps[list(cb.DEFAULT_DROP_FLAGS)].any(axis=1)
    assert len(tests) == int((~flagged & reps.fc_MPa.gt(0)).sum())


def test_core_tier():
    core_tests = cb.load_tests(tiers="core")
    assert core_tests.license_class.eq("core_ccby").all()
    assert core_tests.obs_cluster.is_unique and core_tests.is_representative_core.all()
    assert cb.load_rows(tiers="core").license_class.eq("core_ccby").all()


def test_keep_everything():
    every_test = cb.load_tests(drop_flags=(), positive_fc=False)
    assert len(every_test) == 67967 and every_test.obs_cluster.is_unique


def test_rows():
    rows = cb.load_rows()
    assert len(rows) == 86627 and not rows.values_withheld.any()
    assert cb.load_rows(include_withheld=True).values_withheld.sum() == 1291
    with pytest.raises(ValueError):
        cb.load_rows(fill_unreported=True, include_withheld=True)


def test_fill_reuses_release_script(tests):
    filled = cb.load_tests(fill_unreported=True)
    assert filled.record_id.tolist() == tests.record_id.tolist()  # filling changes values, never which tests
    assert {"core_complete", "clean_flags", "scm_known", "sp_known"} <= set(filled.columns)
    na_filled = tests.set_index("record_id")[cb.MIX].isna() & filled.set_index("record_id")[cb.MIX].notna()
    assert na_filled.values.sum() > 0 and filled.clean_flags.notna().sum() > 0


def test_fill_keeps_unsized_aggregate_empty():
    """Corrections A1 and W3 keep an aggregate of unstated size in notes: the fill rule does not set coarse_agg to 0
    there."""
    rows = cb.load_rows()
    unsized = rows.notes.fillna("").str.contains(UNSIZED_AGGREGATE)
    assert int(unsized.sum()) == 29 and rows.coarse_agg[unsized].isna().all()
    assert not rows.flag_rule_coarse_na0[unsized].any()
    filled = cb.load_rows(fill_unreported=True).set_index("record_id")
    ids = rows.record_id[unsized]
    assert filled.loc[ids, "coarse_agg"].isna().all()
    assert not filled.loc[ids, "clean_flags"].fillna("").str.contains("coarse_na0").any()


def test_tables_and_cite(tests):
    assert len(cb.load_table("members")) == 87918
    with pytest.raises(ValueError):
        cb.load_table("legacy_columns")  # no longer released (1.0.1)
    credits = cb.cite(tests)
    assert set(credits.deposit_id) == set(tests.deposit_id) and credits.attribution_text.notna().all()
    with pytest.raises(ValueError):
        cb.load_table("nope")


def test_missing_data_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        cb.load_tests(data=str(tmp_path))


# ---------------------------------------------------------------- first-use download into the cache (no real network)
def test_packaged_checksums_match_release():
    lines = Path(ROOT, "SHA256SUMS").read_text().splitlines()
    sums = {path[len("data/") :]: digest for digest, path in (line.split() for line in lines if line.strip())}
    assert sums == _release.SHA256
    assert cb.__version__ == _release.VERSION


@pytest.fixture
def no_clone(monkeypatch, tmp_path):
    """Behave like an installed package: no clone data/, no CONCRETEBENCH_DATA, cache in tmp_path, files served from
    the repository's data/ through a file:// base URL."""
    monkeypatch.setattr(_data, "clone_data_dir", lambda: None)
    monkeypatch.delenv(_data.ENV_DATA, raising=False)
    monkeypatch.setenv(_data.ENV_CACHE, str(tmp_path / "cache"))
    monkeypatch.setenv(_data.ENV_BASE_URL, Path(ROOT, "data").as_uri() + "/")
    return tmp_path / "cache" / _release.VERSION


def test_download_on_first_use(no_clone, monkeypatch):
    downloaded = cb.load_tests()
    assert len(downloaded) == 61790 and cb.data_dir() == str(no_clone)
    assert sorted(os.listdir(no_clone)) == ["records_core.parquet", "records_ext.parquet"]  # only what the call needs
    assert len(cb.cite(downloaded)) == 73 and (no_clone / "deposits.csv").is_file()  # companion tables on demand
    for f in os.listdir(no_clone):
        if f.endswith((".parquet", ".csv")):
            assert _data.sha256(no_clone / f) == _release.SHA256[f]
    monkeypatch.setattr(_data, "_download", lambda *a: pytest.fail("cached files must not be fetched again"))
    assert len(cb.load_tests()) == 61790


def test_fill_rules_are_never_downloaded(no_clone):
    """fill_unreported=True runs the rule code that comes with the package; only data files reach the cache."""
    filled = cb.load_tests(fill_unreported=True)
    assert len(filled) == 61790 and filled.clean_flags.notna().any()
    assert sorted(os.listdir(no_clone)) == ["records_core.parquet", "records_ext.parquet"]
    assert os.path.realpath(_data.rules_dir()) in {
        os.path.realpath(os.path.join(ROOT, "data", "scripts")),
        os.path.realpath(os.path.join(os.path.dirname(cb.__file__), "_rules")),
    }
    with pytest.raises(ValueError):
        _data.get("scripts/apply_clean_rules.py")


def test_wheel_ships_rules_not_data(tmp_path):
    """The wheel holds the package and the fill rules (built from data/scripts, byte for byte), and no data file."""
    setuptools = pytest.importorskip("setuptools")
    if int(setuptools.__version__.split(".")[0]) < 77:
        pytest.skip("building the wheel needs setuptools >= 77")
    src = tmp_path / "src"
    src.mkdir()
    (src / "docs").mkdir()
    for f in ["pyproject.toml", "LICENSE.md", "docs/README_pypi.md"]:  # the README PyPI shows is pyproject's readme
        shutil.copy(os.path.join(ROOT, f), src / f)
    no_cache = shutil.ignore_patterns("__pycache__")
    shutil.copytree(os.path.join(ROOT, "LICENSES"), src / "LICENSES")
    shutil.copytree(os.path.join(ROOT, "concretebench"), src / "concretebench", ignore=no_cache)
    shutil.copytree(os.path.join(ROOT, "data", "scripts"), src / "data" / "scripts", ignore=no_cache)
    build = [sys.executable, "-m", "pip", "wheel", str(src), "--no-deps", "--no-build-isolation", "--no-index"]
    r = subprocess.run([*build, "-w", str(tmp_path / "dist"), "-q"], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f"wheel could not be built here: {r.stderr[-300:]}")
    with zipfile.ZipFile(next((tmp_path / "dist").glob("*.whl"))) as wheel:
        names = wheel.namelist()
        assert not [n for n in names if n.endswith((".parquet", ".csv"))]
        assert "concretebench/py.typed" in names
        for f in _data.RULES:
            assert wheel.read("concretebench/_rules/" + f) == Path(ROOT, "data", "scripts", f).read_bytes(), f


def test_corrupt_cache_file_is_fetched_again(no_clone):
    os.makedirs(no_clone)
    (no_clone / "records_core.parquet").write_bytes(b"truncated")
    assert len(cb.load_rows(tiers="core")) > 0
    assert _data.sha256(no_clone / "records_core.parquet") == _release.SHA256["records_core.parquet"]


def test_download_unreachable(no_clone, monkeypatch, tmp_path):
    monkeypatch.setenv(_data.ENV_BASE_URL, Path(tmp_path, "nowhere").as_uri() + "/")
    with pytest.raises(cb.DataDownloadError) as e:
        cb.load_tests()
    msg = str(e.value)
    assert "clone the repository" in msg and _data.ENV_DATA in msg and _data.REPOSITORY_URL in msg
    assert not no_clone.exists() or not any(no_clone.iterdir())  # nothing half-written left


def test_download_checksum_mismatch(no_clone, monkeypatch, tmp_path):
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "records_core.parquet").write_bytes(b"not the release file")
    monkeypatch.setenv(_data.ENV_BASE_URL, bad.as_uri() + "/")
    with pytest.raises(cb.DataChecksumError):
        cb.load_rows(tiers="core")
    assert not no_clone.exists() or not any(no_clone.iterdir())  # the bad download is deleted


def test_explicit_data_folder_never_downloads(monkeypatch, tmp_path):
    monkeypatch.setattr(
        _data, "_download", lambda *a: pytest.fail("an explicit data folder must not trigger a download")
    )
    with pytest.raises(FileNotFoundError):
        cb.load_tests(data=str(tmp_path))
    monkeypatch.setenv(_data.ENV_DATA, str(tmp_path))
    with pytest.raises(FileNotFoundError):
        cb.load_tests()
