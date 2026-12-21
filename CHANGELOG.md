# Changelog

All notable changes to ConcreteBench are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and release numbers follow MAJOR.MINOR.PATCH.

## [1.0.2] - 2026-12-21

- The data files are byte-identical to 1.0.1 (`SHA256SUMS`).
- The Zenodo record cites the 81 source deposits, 79 of them by DOI, so that citation indexes credit their authors.
- The documentation counts 44 countries and regions, not 61: spellings and abbreviations of one name are counted once.
- A website, <https://elwyn921.github.io/ConcreteBench/>: what the dataset holds by material and by source, the usage
  guide and the FAQ. PyPI, the Hugging Face dataset and the Kaggle dataset are linked from the README.

## [1.0.1] - 2026-12-09

- Identifiers: `record_id` is an opaque serial number (`R000001` … `R087918`); `dataset_origin` takes the values
  `deposit`, `BCC`, `BCC_benchmark` and `paper`, and `source_node` and the ids built from it follow
  (`deposit::<deposit name>` for deposits); `raw_file` is written as `<deposit>/<path>`, and some free-text notes are
  reworded. Rows, tests, clusters, flags and reported values are unchanged.
- Removed: the columns `library_table_file`, `library_table_id`, `library_row` and `legacy_source_id` (records and
  `sources.csv`), `candidate_id` (`deposits.csv`), and the file `legacy_columns.parquet`.
- Documentation reorganised (a short README, `docs/` with a FAQ and notes by deposit); the loader has type annotations
  and `py.typed`; the code is formatted and linted with ruff.
- The validation scripts that regenerate tables from `data/` reproduce them byte for byte under pandas 2 and pandas 3.

## [1.0.0] - 2026-11-28

First public release.

### Data

- 87,918 rows of concrete compressive-strength records from 81 public deposits (74 core-tier, 3 extension-tier and 4
  lineage-only deposits), forming 69,255 independent tests. 101 columns: mix proportions in kg/m³, age and strength as
  reported, provenance (deposit, original file, sheet, row), lineage (observation cluster, representative, link type,
  source cluster, paper-level source), the licence tier of the source deposit, 28 flags and the implied aggregate
  density.
- Files: `records_core` and `records_ext` (Parquet and CSV), `members.csv`, `sources.csv`, `deposits.csv`, `papers.csv`,
  `bcc_paper_licenses.csv`, `dataset_copy_lookup.csv`, `legacy_columns.parquet`, and the optional fill rules in
  `data/scripts/`. Checksums in `SHA256SUMS`.
- Values are as reported, apart from ten confirmed corrections of column-mapping errors (276 rows with changed values,
  4 summary-statistics rows removed). Each correction is listed with its evidence in `build/corrections.csv` and
  `build/corrections_rules.csv`, and each corrected row says so in `notes`. Nothing was cleaned or imputed.

### Plausibility marks

- `agg_density_implied` (the aggregate density each complete mix implies), `flag_volume_impossible`,
  `flag_aggregate_packing`, `flag_agg_density_atypical` and `flag_wb_atypical`, computed from the released values by
  `concretebench/plausibility.py`.
- `load_tests()` drops the tests marked `flag_volume_impossible` or `flag_aggregate_packing` by default (445 tests): mixes
  that no aggregate can explain. The other two marks are hints. The rules and their validation against the original
  files are in `validation/plausibility/`.

### Loader

- `concretebench` (pandas and pyarrow only): `load_tests`, `load_rows`, `load_table`, `cite`, with the grouping keys for
  source-grouped splits (`GROUP_KEYS`).
- Installs with `pip install git+https://github.com/Elwyn921/ConcreteBench`. On first use it downloads the data files of
  this release from the `v1.0.0` tag, checks them against the SHA-256 shipped with the package and caches them; in a
  clone it reads `data/`. The fill rules (`data/scripts/`) are installed with the package; no code is downloaded.

### Documentation and validation

- README in English and Chinese; `docs/USAGE.md`, `docs/PROVENANCE.md`, `docs/LICENSING.md`; column reference in English
  and Chinese (`docs/SCHEMA.md`, `docs/SCHEMA_zh.md`); `DATASHEET.md`; `KNOWN_ISSUES.md`.
- `validation/`: precision audit and recall of the de-duplication, copy ledger, coverage tables, checks of
  replicate statistics, the plausibility validation, and the comparison of `wb` with the ratio each source reports.
- `build/`: the code that produced `data/`, kept as a provenance record (its inputs are not distributed).
- Tests of the release, the loader and the documentation; issue forms for data errors, new sources and licence or
  removal requests.

### Licence

- The repository is released under CC BY-NC 4.0 (`LICENSES/CC-BY-NC-4.0.txt`); each row records the licence tier of its
  source deposit (`docs/LICENSING.md`).

[1.0.1]: https://github.com/Elwyn921/ConcreteBench/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Elwyn921/ConcreteBench/releases/tag/v1.0.0
