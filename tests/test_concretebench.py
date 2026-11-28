"""Tests of the loader package (release files only)."""
import os, sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import concretebench as cb


@pytest.fixture(scope="module")
def tests():
    return cb.load_tests()


def test_default_tests_one_row_per_cluster(tests):
    assert tests.obs_cluster.is_unique                         # one row per independent test
    assert not tests.values_withheld.any()                     # no lineage-only rows
    assert tests.is_representative.all()
    assert not tests[list(cb.DEFAULT_DROP_FLAGS)].any().any()
    assert (tests.fc_MPa > 0).all()
    assert set(cb.GROUP_KEYS + cb.MIX + ["record_id", "deposit_id", "raw_file", "raw_row", "age_d", "fc_MPa"]) <= set(tests.columns)


FILTER_MARKS = ("flag_volume_impossible", "flag_aggregate_packing")


def test_plausibility_default_filter(tests):
    """1.0.0: load_tests drops the two plausibility marks validated as filters and keeps the two hints (validation/plausibility/)."""
    from concretebench import plausibility as PLM
    assert set(PLM.FLAGS) & set(cb.DEFAULT_DROP_FLAGS) == set(FILTER_MARKS)
    assert len(tests) == 61790 and not tests[list(FILTER_MARKS)].any().any()
    assert tests.flag_agg_density_atypical.any() and tests.flag_wb_atypical.any()
    keep = cb.load_tests(drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS if f not in FILTER_MARKS])   # as in README.md
    assert len(keep) == 62235 and int(keep.flag_volume_impossible.sum()) == 401 and int(keep.flag_aggregate_packing.sum()) == 46
    assert len(keep) - len(tests) == int((keep.flag_volume_impossible | keep.flag_aggregate_packing).sum()) == 445


def test_default_counts(tests):
    R = cb.load_rows(include_withheld=True)
    reps = R[R.is_representative]
    assert len(R) == 87918 and R.obs_cluster.nunique() == 69255 and len(reps) == 67967
    flagged = reps[list(cb.DEFAULT_DROP_FLAGS)].any(axis=1)
    assert len(tests) == int((~flagged & reps.fc_MPa.gt(0)).sum())


def test_core_tier():
    T = cb.load_tests(tiers="core")
    assert T.license_class.eq("core_ccby").all() and T.obs_cluster.is_unique and T.is_representative_core.all()
    R = cb.load_rows(tiers="core")
    assert R.license_class.eq("core_ccby").all()


def test_keep_everything():
    T = cb.load_tests(drop_flags=(), positive_fc=False)
    assert len(T) == 67967 and T.obs_cluster.is_unique


def test_rows():
    R = cb.load_rows()
    assert len(R) == 86627 and not R.values_withheld.any()
    assert cb.load_rows(include_withheld=True).values_withheld.sum() == 1291
    with pytest.raises(ValueError):
        cb.load_rows(fill_unreported=True, include_withheld=True)


def test_fill_reuses_release_script(tests):
    C = cb.load_tests(fill_unreported=True)
    assert C.record_id.tolist() == tests.record_id.tolist()     # filling changes values, never which tests are returned
    assert {"core_complete", "clean_flags", "scm_known", "sp_known"} <= set(C.columns)
    na_filled = tests.set_index("record_id")[cb.MIX].isna() & C.set_index("record_id")[cb.MIX].notna()
    assert na_filled.values.sum() > 0 and C.clean_flags.notna().sum() > 0


def test_fill_keeps_unsized_aggregate_empty():
    """Corrections A1 and W3 keep an aggregate of unstated size in notes: the fill rule does not set coarse_agg to 0 there."""
    R = cb.load_rows()
    unsized = R.notes.fillna("").str.contains(r"Corrected in 1\.0\.0: .*(?:unstated size fraction|size fraction not stated)")
    assert int(unsized.sum()) == 29 and R.coarse_agg[unsized].isna().all() and not R.flag_rule_coarse_na0[unsized].any()
    C = cb.load_rows(fill_unreported=True).set_index("record_id")
    ids = R.record_id[unsized]
    assert C.loc[ids, "coarse_agg"].isna().all()
    assert not C.loc[ids, "clean_flags"].fillna("").str.contains("coarse_na0").any()


def test_tables_and_cite(tests):
    assert len(cb.load_table("members")) == 87918
    assert len(cb.load_table("legacy_columns")) == 87918
    c = cb.cite(tests)
    assert set(c.deposit_id) == set(tests.deposit_id) and c.attribution_text.notna().all()
    with pytest.raises(ValueError):
        cb.load_table("nope")


def test_missing_data_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        cb.load_tests(data=str(tmp_path))


# ---------------------------------------------------------------- first-use download into the cache (no real network)
from concretebench import _data, _release


def test_packaged_checksums_match_release():
    sums = {p[len("data/"):]: h for h, p in (l.split() for l in open(os.path.join(ROOT, "SHA256SUMS")) if l.strip())}
    assert _release.SHA256 == sums
    assert cb.__version__ == _release.VERSION


@pytest.fixture
def no_clone(monkeypatch, tmp_path):
    """Behave like an installed package: no clone data/, no CONCRETEBENCH_DATA, cache in tmp_path, files served from
    the repository's data/ through a file:// base URL."""
    from pathlib import Path
    monkeypatch.setattr(_data, "clone_data_dir", lambda: None)
    monkeypatch.delenv(_data.ENV_DATA, raising=False)
    monkeypatch.setenv(_data.ENV_CACHE, str(tmp_path / "cache"))
    monkeypatch.setenv(_data.ENV_BASE_URL, Path(ROOT, "data").as_uri() + "/")
    return tmp_path / "cache" / _release.VERSION


def test_download_on_first_use(no_clone, monkeypatch):
    T = cb.load_tests()
    assert len(T) == 61790 and cb.data_dir() == str(no_clone)
    assert sorted(os.listdir(no_clone)) == ["records_core.parquet", "records_ext.parquet"]     # only what the call needs
    assert len(cb.cite(T)) == 73 and (no_clone / "deposits.csv").is_file()                     # companion tables on demand
    for f in os.listdir(no_clone):
        if f.endswith((".parquet", ".csv")):
            assert _data.sha256(no_clone / f) == _release.SHA256[f]
    monkeypatch.setattr(_data, "_download", lambda *a: pytest.fail("cached files must not be fetched again"))
    assert len(cb.load_tests()) == 61790


def test_fill_rules_are_never_downloaded(no_clone):
    """fill_unreported=True runs the rule code that comes with the package; only data files reach the cache."""
    C = cb.load_tests(fill_unreported=True)
    assert len(C) == 61790 and C.clean_flags.notna().any()
    assert sorted(os.listdir(no_clone)) == ["records_core.parquet", "records_ext.parquet"]
    assert os.path.realpath(_data.rules_dir()) in {os.path.realpath(os.path.join(ROOT, "data", "scripts")),
                                                   os.path.realpath(os.path.join(os.path.dirname(cb.__file__), "_rules"))}
    with pytest.raises(ValueError):
        _data.get("scripts/apply_clean_rules.py")


def test_wheel_ships_rules_not_data(tmp_path):
    """The wheel holds the package and the fill rules (built from data/scripts, byte for byte), and no data file."""
    import shutil, subprocess, zipfile
    setuptools = pytest.importorskip("setuptools")
    if int(setuptools.__version__.split(".")[0]) < 77:
        pytest.skip("building the wheel needs setuptools >= 77")
    src = tmp_path / "src"
    for f in ["pyproject.toml", "README.md", "LICENSE.md"]:
        os.makedirs(src, exist_ok=True); shutil.copy(os.path.join(ROOT, f), src / f)
    shutil.copytree(os.path.join(ROOT, "LICENSES"), src / "LICENSES")
    shutil.copytree(os.path.join(ROOT, "concretebench"), src / "concretebench", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(ROOT, "data", "scripts"), src / "data" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    r = subprocess.run([sys.executable, "-m", "pip", "wheel", str(src), "--no-deps", "--no-build-isolation", "--no-index",
                        "-w", str(tmp_path / "dist"), "-q"], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f"wheel could not be built here: {r.stderr[-300:]}")
    z = zipfile.ZipFile(next((tmp_path / "dist").glob("*.whl")))
    names = z.namelist()
    assert not [n for n in names if n.endswith((".parquet", ".csv"))]
    for f in _data.RULES:
        assert z.read("concretebench/_rules/" + f) == open(os.path.join(ROOT, "data", "scripts", f), "rb").read(), f


def test_corrupt_cache_file_is_fetched_again(no_clone):
    os.makedirs(no_clone)
    (no_clone / "records_core.parquet").write_bytes(b"truncated")
    assert len(cb.load_rows(tiers="core")) > 0
    assert _data.sha256(no_clone / "records_core.parquet") == _release.SHA256["records_core.parquet"]


def test_download_unreachable(no_clone, monkeypatch, tmp_path):
    from pathlib import Path
    monkeypatch.setenv(_data.ENV_BASE_URL, Path(tmp_path, "nowhere").as_uri() + "/")
    with pytest.raises(cb.DataDownloadError) as e:
        cb.load_tests()
    msg = str(e.value)
    assert "clone the repository" in msg and _data.ENV_DATA in msg and _data.REPOSITORY_URL in msg
    assert not no_clone.exists() or not any(no_clone.iterdir())                                # nothing half-written left


def test_download_checksum_mismatch(no_clone, monkeypatch, tmp_path):
    from pathlib import Path
    bad = tmp_path / "bad"; bad.mkdir()
    (bad / "records_core.parquet").write_bytes(b"not the release file")
    monkeypatch.setenv(_data.ENV_BASE_URL, bad.as_uri() + "/")
    with pytest.raises(cb.DataChecksumError):
        cb.load_rows(tiers="core")
    assert not no_clone.exists() or not any(no_clone.iterdir())                                # the bad download is deleted


def test_explicit_data_folder_never_downloads(monkeypatch, tmp_path):
    monkeypatch.setattr(_data, "_download", lambda *a: pytest.fail("an explicit data folder must not trigger a download"))
    with pytest.raises(FileNotFoundError):
        cb.load_tests(data=str(tmp_path))
    monkeypatch.setenv(_data.ENV_DATA, str(tmp_path))
    with pytest.raises(FileNotFoundError):
        cb.load_tests()
