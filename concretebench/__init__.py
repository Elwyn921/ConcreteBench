"""ConcreteBench: public concrete compressive-strength records, de-duplicated, with provenance and lineage.

    import concretebench as cb
    tests = cb.load_tests()      # one row per independent test, suspect rows dropped, grouping keys included

Where the data come from (see `data_dir`): the `data=` argument, else the environment variable CONCRETEBENCH_DATA, else
the data/ folder of a clone of the repository, else a per-user cache filled on first use from the release tag on GitHub
(only the files a call needs; each checked against the SHA-256 shipped with the package). Only pandas and pyarrow are
needed.
"""
import importlib.util
import os

import pandas as pd

from . import _data
from ._data import DataChecksumError, DataDownloadError, cache_dir
from ._release import VERSION as __version__

#: Mix components, kg/m3. NA means "not reported" (not 0); `fill_unreported=True` applies the optional rules that fill NA by source.
MIX = ["cement", "slag", "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm", "water", "sp",
       "coarse_agg", "fine_agg", "inert_filler", "activator"]

#: Grouping keys, from finest to coarsest. Copies of one test share `obs_cluster`; tests reported by one paper share
#: `paper_level_source`; datasets that share tests are joined in one `source_cluster`.
GROUP_KEYS = ["obs_cluster", "paper_level_source", "source_node", "source_cluster", "deposit_id"]

#: Flags whose rows `load_tests` drops by default:
#:   flag_replicate_stats_inconsistent  replicate statistics unlike laboratory replicates (suspected generated data)
#:   flag_augmented                     rows made by scaling other rows of the same deposit
#:   flag_error                         rows marked as erroneous in an earlier library version
#:   flag_age_conflict                  rows rejected by the de-duplication for an age conflict (none in 1.0.0)
#:   flag_volume_impossible             mixes whose reported masses no aggregate of any density can fit into 1 m3
#:   flag_aggregate_packing             one aggregate fraction above 2,000 kg/m3 without a heavy aggregate to explain it
#: The last two are not proven errors but mixes that no real material fits as reported; in a check of 80 marked tests
#: against the original files none was a real mix (73 impossible, 7 not judgeable; validation/plausibility/).
#: flag_agg_density_atypical and flag_wb_atypical are hints and are kept. Pass drop_flags=... to change the selection.
DEFAULT_DROP_FLAGS = ("flag_replicate_stats_inconsistent", "flag_augmented", "flag_error", "flag_age_conflict",
                      "flag_volume_impossible", "flag_aggregate_packing")

_TIERS = {"all": ("core_ccby", "ext_ccbync"), "core": ("core_ccby",)}
_TABLES = {"members": "members.csv", "sources": "sources.csv", "deposits": "deposits.csv", "papers": "papers.csv",
           "bcc_paper_licenses": "bcc_paper_licenses.csv", "dataset_copy_lookup": "dataset_copy_lookup.csv",
           "legacy_columns": "legacy_columns.parquet"}


def data_dir(path=None):
    """Folder the release files are read from: `path` if given, else the environment variable CONCRETEBENCH_DATA, else
    the data/ folder of the repository this package sits in (a clone, or an editable install of it), else the download
    cache (`cache_dir()`), where files are fetched on first use."""
    return _data.locate(path)[0]


def _records(d, tiers, include_withheld):
    if tiers not in _TIERS:
        raise ValueError(f"tiers must be one of {sorted(_TIERS)}, not {tiers!r}")
    parts = [pd.read_parquet(_data.get("records_core.parquet", d))]
    if "ext_ccbync" in _TIERS[tiers]:
        parts.append(pd.read_parquet(_data.get("records_ext.parquet", d)))
    R = pd.concat(parts, ignore_index=True)
    keep = R.license_class.isin(_TIERS[tiers]) | (include_withheld & R.license_class.eq("map_only"))
    return R[keep].reset_index(drop=True)


def _fill(d, R):
    """The optional fill rules of data/scripts/apply_clean_rules.py. The code comes with the package (installed as
    concretebench/_rules from data/scripts, or data/scripts itself in a clone); it is never downloaded."""
    p = os.path.join(_data.rules_dir(), "apply_clean_rules.py")
    spec = importlib.util.spec_from_file_location("_concretebench_apply_clean_rules", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.apply(R)


def load_rows(tiers="all", include_withheld=False, fill_unreported=False, data=None):
    """All released rows: one row per reported strength value, copies of the same test included.

    tiers            "all" (default): core and extension tiers; "core": only rows whose source deposit is CC BY 4.0 or
                     MIT. The tier is the licence of the source deposit; the repository itself is CC BY-NC 4.0.
    include_withheld False (default): leave out the lineage-only rows (license_class map_only), which carry no values.
                     True: include them (identifiers and lineage only); cannot be combined with fill_unreported=True.
    fill_unreported  False (default): values as reported. True: apply the optional fill rules, which fill values the source
                     did not report: NA -> 0 where the source's convention says the component is absent, sp from the
                     admixture text of one deposit, water from the reported w/b and total binder of another. Apart from
                     moving one deposit's metakaolin from other_scm to calcined_clay, reported values are not changed.
                     Adds scm_known, sp_known, core_complete and clean_flags (what was filled on each row).
    data             folder of the release files (see `data_dir`).
    """
    if fill_unreported and include_withheld:
        raise ValueError("fill_unreported=True needs values; it cannot be combined with include_withheld=True")
    d = data
    if fill_unreported:                         # rules run on all rows with values, then the tier is selected
        C = _fill(d, _records(d, "all", False))
        return C[C.license_class.isin(_TIERS[tiers])].reset_index(drop=True)
    return _records(d, tiers, include_withheld)


def load_tests(tiers="all", drop_flags=DEFAULT_DROP_FLAGS, positive_fc=True, fill_unreported=False, data=None):
    """Independent tests: one row per observation cluster (the cluster's representative), ready for modelling.

    Every row keeps all release columns, so it can be traced back to its deposit, file and row (record_id, deposit_id,
    raw_file, raw_sheet, raw_row) and grouped (GROUP_KEYS). n_members is the number of released rows (copies) of the
    test. Clusters made only of lineage-only rows have no values and are not returned.

    tiers        "all" (default): the representative is chosen among all rows with values (`is_representative`).
                 "core": among core-tier rows only (`is_representative_core`); tests without a core-tier row are left out.
    drop_flags   flags whose representatives are dropped; default DEFAULT_DROP_FLAGS (suspected generated data, augmented
                 rows, known errors, age conflicts, and mixes whose masses cannot fill 1 m3: flag_volume_impossible,
                 flag_aggregate_packing). Pass () to keep everything. Flags that describe incomplete or differently
                 reported data (flag_no_age, flag_no_mix_kg, flag_unsplit_compilation, modelling cautions, flag_rule_*) and
                 the hints flag_agg_density_atypical and flag_wb_atypical are kept: filter on them, or on missing values,
                 for your task.
    positive_fc  True (default): drop tests whose fc_MPa is 0 or negative, which is not a strength measurement.
    fill_unreported  apply the optional fill rules (see `load_rows`).
    data         folder of the release files (see `data_dir`).
    """
    R = load_rows(tiers="all", fill_unreported=fill_unreported, data=data)
    rep = "is_representative" if tiers == "all" else "is_representative_core"
    if tiers not in _TIERS:
        raise ValueError(f"tiers must be one of {sorted(_TIERS)}, not {tiers!r}")
    T = R[R[rep]]
    drop_flags = list(drop_flags)
    if drop_flags:
        T = T[~T[drop_flags].any(axis=1)]
    if positive_fc:
        T = T[T.fc_MPa > 0]
    return T.reset_index(drop=True)


def load_table(name, data=None):
    """A companion table by name: members, sources, deposits, papers, bcc_paper_licenses, dataset_copy_lookup,
    legacy_columns."""
    if name not in _TABLES:
        raise ValueError(f"unknown table {name!r}; one of {sorted(_TABLES)}")
    p = _data.get(_TABLES[name], data)
    return pd.read_parquet(p) if p.endswith(".parquet") else pd.read_csv(p, low_memory=False)


def cite(df, data=None):
    """The deposits behind the rows of `df`, with the attribution text and licence each one asks for."""
    dep = load_table("deposits", data)
    cols = ["deposit_id", "attribution_text", "license_as_stated", "url"]
    return dep.loc[dep.deposit_id.isin(set(df.deposit_id)), cols].reset_index(drop=True)
