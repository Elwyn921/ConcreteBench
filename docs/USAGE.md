# Using ConcreteBench

How to load the data, what the loader does by default and why, how to split without leakage, and how to check the
release. Column definitions are in [SCHEMA.md](SCHEMA.md); problems and their filters in
[KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Install

```sh
pip install git+https://github.com/Elwyn921/ConcreteBench     # the loader; needs only pandas and pyarrow
```

or work from a clone (the loader then reads the clone's `data/` folder):

```sh
git clone https://github.com/Elwyn921/ConcreteBench && cd ConcreteBench
pip install -e .                                                # optional: import concretebench from anywhere
```

## Where the data come from

The loader looks for the release files in this order:

1. the `data=` argument of any loading function;
2. the environment variable `CONCRETEBENCH_DATA`;
3. the `data/` folder of the repository the package sits in (a clone, or an editable install);
4. a per-user cache, filled on first use from the release tag on GitHub
   (`https://raw.githubusercontent.com/Elwyn921/ConcreteBench/v1.0.1/data/<file>`).

Only data files are downloaded, and only those a call needs: the two record tables (about 3 MB) for `load_tests` and
`load_rows`, and a companion table when it is asked for. No code is downloaded: the fill rules used by
`fill_unreported=True` are installed with the package (built from `data/scripts/`, the same files).

Each download is checked against the SHA-256 shipped with the package; a file that does not match is deleted and the
call fails.

| System | Cache folder |
|---|---|
| macOS | `~/Library/Caches/concretebench/1.0.1` |
| Linux | `$XDG_CACHE_HOME/concretebench/1.0.1` (default `~/.cache/concretebench/1.0.1`) |
| Windows | `%LOCALAPPDATA%\concretebench\Cache\1.0.1` |

`CONCRETEBENCH_CACHE` sets another folder, and `cb.cache_dir()` shows the one in use. Offline, use a clone or pass
`data=` with a folder holding the release files.

## Functions

| Function | Returns |
|---|---|
| `cb.load_tests(tiers="all", drop_flags=DEFAULT_DROP_FLAGS, positive_fc=True, fill_unreported=False)` | one row per independent test (the representative of each observation cluster), all 97 columns |
| `cb.load_rows(tiers="all", include_withheld=False, fill_unreported=False)` | every released row, copies included |
| `cb.load_table(name)` | a companion table: `members`, `sources`, `deposits`, `papers`, `bcc_paper_licenses`, `dataset_copy_lookup` |
| `cb.cite(df)` | attribution text and licence of the deposits behind the rows of `df` |
| `cb.MIX`, `cb.GROUP_KEYS`, `cb.DEFAULT_DROP_FLAGS` | the 13 mix columns; the grouping keys; the flags dropped by default |
| `cb.data_dir()`, `cb.cache_dir()` | the folder the files are read from; the download cache |

Every returned row keeps `record_id`, `deposit_id`, `raw_file`, `raw_sheet` and `raw_row`, so it can be traced to the
original ([PROVENANCE.md](PROVENANCE.md)).

## Defaults, and why

- **One row per test** (`load_tests`). 18,663 rows are copies of another row; counting or splitting rows would count those
  tests more than once.
- **`tiers="all"`**: core and extension tiers. The whole repository is CC BY-NC 4.0, so the extension tier adds no
  further restriction here. `tiers="core"` keeps only rows whose source deposit is CC BY 4.0 or MIT and picks the
  representative among those rows (`is_representative_core`); see [LICENSING.md](LICENSING.md).
- **`drop_flags=DEFAULT_DROP_FLAGS`** drops tests whose representative carries one of six flags:
  - `flag_replicate_stats_inconsistent`: replicate statistics unlike laboratory replicates (5,350 rows of two
    deposits);
  - `flag_augmented`: 300 rows equal to other rows of the same deposit multiplied by factors between 0.95 and 1.05;
  - `flag_error`: rows marked as wrong in an earlier version of this collection;
  - `flag_age_conflict`: none in this release;
  - `flag_volume_impossible` and `flag_aggregate_packing`: mixes that no aggregate can explain (masses that do not fit
    into 1 m³ with an aggregate of any density, or more of one aggregate fraction than a normal aggregate can pack).

  The first four mark rows that the default selection does not count as independent tests: replicate statistics unlike
  laboratory replicates, scaled repeats of other rows, rows marked as errors earlier, and age conflicts. The last two
  are not proof of an error: the values are as the source reports them, and the marks say only that no real material
  fits them. In a hand check of 80 marked tests against the original files none was a real mix (73 judged impossible,
  7 could not be judged; [validation/plausibility/](../validation/plausibility/)). By default they remove 445 tests from
  12 deposits. To keep them:

  ```python
  tests = cb.load_tests(drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS
                                    if f not in ("flag_volume_impossible", "flag_aggregate_packing")])
  ```

  Flags for incomplete or differently reported data (`flag_no_age`, `flag_no_mix_kg`, `flag_unsplit_compilation`, the
  modelling cautions) are kept, and so are the plausibility hints `flag_agg_density_atypical` and `flag_wb_atypical`,
  which mark unusual real mixes (light or heavy aggregate, lean mixes) as often as errors. Filter on them for your task.
  `drop_flags=()` keeps everything.
- **`positive_fc=True`** drops tests reported with a strength of 0 MPa (5 tests; one is also flagged as an error).
- **Rows without values are never returned by `load_tests`.** 1,291 lineage-only rows from 4 deposits carry no values;
  the 1,288 tests made only of such rows are left out. `load_rows(include_withheld=True)` returns them with their lineage.
- **`fill_unreported=False`**: values as reported, NA kept. `fill_unreported=True` applies the optional fill rules of
  `data/scripts/apply_clean_rules.py` (the loader runs that code, installed with the package or read from a clone; it
  does not reimplement the rules): NA → 0 where a source's convention says the component is absent, sp from one
  deposit's admixture text, water from w/b × binder for another; it adds `scm_known`, `sp_known`, `core_complete` and
  `clean_flags`.

## Splitting without leakage

21.2 % of the rows are copies of another row: the same test often appears in more than one deposit, sometimes with
renamed columns or a rescaled strength. Split independent tests (`load_tests`), never raw rows, and keep groups on one
side:

| Key | Groups | Use it to keep together |
|---|---|---|
| `obs_cluster` | copies of one test | rows (when working with `load_rows`) |
| `paper_level_source` | the cluster's paper, or its dataset when no paper is known | tests from the same study |
| `source_node` | dataset | tests from the same dataset |
| `source_cluster` | datasets linked by shared tests | datasets that share tests |
| `deposit_id` | public deposit | tests from the same deposit |

```python
from sklearn.model_selection import GroupKFold
tests = cb.load_tests()
for train, test in GroupKFold(n_splits=5).split(tests, groups=tests["paper_level_source"]):
    ...
```

Compilations without row-level papers count as one source (`flag_unsplit_compilation`). 1.0.1 ships no official split;
official splits and baseline models are planned for a later version.

## Without the package

The tables are plain Parquet and CSV (the same content; Parquet keeps the types):

```python
import pandas as pd
rows = pd.concat([pd.read_parquet("data/records_core.parquet"), pd.read_parquet("data/records_ext.parquet")])
tests = rows[rows.is_representative]          # one row per independent test (lineage-only rows are never representatives)
```

`python3 data/scripts/apply_clean_rules.py data/records_core.parquet data/records_ext.parquet -o cleaned.parquet` applies
the fill rules from the command line.

## Checks you can run

| Command | What it does |
|---|---|
| `python3 -m pytest -q tests` | tests of the release, the loader and the documentation links; tests that need the non-public build inputs are skipped with the reason shown |
| `python3 scripts/release_numbers.py` | prints every number used in the documentation |
| `python3 scripts/quickstart.py` | the README example |
| `shasum -a 256 -c SHA256SUMS` | checks the files in `data/` |
| `python3 validation/coverage/coverage.py`, `python3 validation/replicate_statistics/replicate_statistics.py` | regenerate two validation tables from `data/` |
| `python3 scripts/make_overview_figure.py`, `python3 scripts/make_banner.py` | redraw the figures in `docs/figures/` (need matplotlib) |
