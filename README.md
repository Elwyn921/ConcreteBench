<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/banner_dark.svg">
  <img alt="ConcreteBench" src="docs/figures/banner_light.svg" width="600">
</picture>

**Public concrete compressive-strength records, de-duplicated across datasets and traced row by row to their sources.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637120.svg)](https://doi.org/10.5281/zenodo.24637120)
[![Licence: CC BY-NC 4.0](https://img.shields.io/badge/licence-CC%20BY--NC%204.0-lightgrey)](LICENSE.md)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-blue)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![Rows: 87,918](https://img.shields.io/badge/rows-87%2C918-informational)](#data)
[![Independent tests: 69,255](https://img.shields.io/badge/independent%20tests-69%2C255-informational)](#data)

[Quickstart](#quickstart) · [Data](#data) · [Documentation](#documentation) · [Citation](#citation) · [中文](README_zh.md)

</div>

ConcreteBench gathers 87,918 compressive-strength records from 81 public data deposits into one table with harmonised
mix columns (kg/m³), age and strength. Compilations copy each other, so the same test often appears several times: these
copies are linked rather than deleted, leaving 69,255 independent tests that can be counted once and split by source.
Every row points back to its deposit, original file and row, and records the licence of the deposit it came from.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/overview_dark.png">
  <img alt="Overview of ConcreteBench 1.0.0: 87,918 records, 69,255 independent tests, 81 public deposits, at least 1,141 paper-level sources. A treemap shows the 81 deposits as boxes sized by their rows and coloured by repository: Mendeley Data (34 deposits), Zenodo (22), Figshare (6), GitHub (2), UCI (2), Kassel DaKS (2) and article tables (13); the largest is Zenodo 18080351 with 8,979 rows. 87,918 rows become 69,255 independent tests, with 18,663 copies linked rather than deleted; 20,745 tests (30.0%) are traced to a paper. Bars show the 67,967 tests with values by material, the rows by source licence (74,092 CC BY or MIT, 12,535 CC BY-NC, 1,291 lineage only), and how often the tests report compressive strength (100%), age (81.1%), mix proportions in kg/m³ (75.7%), specimen shape (28.9%), country (15.2%, 61 countries) and curing regime (13.7%)." src="docs/figures/overview_light.png">
</picture>

## Quickstart

```sh
pip install git+https://github.com/Elwyn921/ConcreteBench
```

```python
import concretebench as cb

tests = cb.load_tests()                            # one row per independent test; suspect rows dropped
X, y = tests[cb.MIX + ["age_d"]], tests["fc_MPa"]  # mix in kg/m3 (NA = not reported), age in days; strength in MPa
groups = tests["paper_level_source"]               # keep each source on one side of a train/test split
print(f"{len(tests):,} tests, {groups.nunique():,} source groups, {len(cb.cite(tests))} deposits to credit")
```

```
61,790 tests, 1,129 source groups, 73 deposits to credit
```

The first call downloads the two record tables (about 3 MB) from the `v1.0.0` tag, checks their SHA-256 and caches them
(`~/.cache/concretebench` on Linux, `~/Library/Caches/concretebench` on macOS, `%LOCALAPPDATA%\concretebench\Cache` on
Windows); a clone reads `data/` directly. Options, defaults and splits: [docs/USAGE.md](docs/USAGE.md).

## Why ConcreteBench

- **Every row is traceable**: deposit, original file, sheet and row, and the MD5 of each original file as obtained. → [Provenance](docs/PROVENANCE.md)
- **Copies are linked, not deleted**: 18,663 rows (21.2 %) repeat a test reported elsewhere; grouping keys keep a test, paper or dataset on one side of a split. → [Splitting](docs/USAGE.md#splitting-without-leakage)
- **Licence tier per row**: each row records whether its source deposit is CC BY / MIT, CC BY-NC, or lineage only, with an attribution text per deposit. → [Licensing](docs/LICENSING.md)
- **Plausibility checked against the originals**: an absolute-volume check marks mixes that no aggregate can explain, validated in three rounds against the original files. → [Validation](validation/plausibility/)
- **Suspected generated data are flagged**: 5,350 rows with replicate statistics unlike laboratory replicates and 300 augmented rows are marked and left out by default. → [Known issues](KNOWN_ISSUES.md#1-rows-that-are-probably-not-independent-physical-tests)
- **Broad coverage**: normal, UHPC, geopolymer, recycled-aggregate, mortar, fibre-reinforced, HPC and foamed concretes from at least 1,141 paper-level sources. → [Datasheet](DATASHEET.md)

## Data

| | UCI Concrete Compressive Strength (Yeh 1998) | Blended Cement Concrete database (Zenodo 18080351) | ConcreteBench 1.0.0 |
|---|---|---|---|
| Rows | 1,030 | 8,979, from 260 papers | 87,918, from 81 deposits (both on the left included) |
| Licence | CC BY 4.0 | CC BY-NC 4.0 | CC BY-NC 4.0; each row keeps its source's licence tier |
| Source given per row | none | article DOI | deposit, original file and row; article where resolved |
| Independent tests, as found here | 938; all of them also appear in 7 other deposits | 8,576; 3,210 of them also appear in 22 other deposits | 69,255; every copy linked to its test |

Independent tests by material family: normal 39,361 · UHPC 8,045 · geopolymer 6,473 · recycled aggregate 6,015 ·
mortar 3,479 · fibre-reinforced 1,943 · HPC 1,020 · foamed 34 · other 1,597. 30.0 % of the independent tests are traced
to a paper. Columns: [docs/SCHEMA.md](docs/SCHEMA.md).

### Data quality at a glance

| Check | Result | Evidence |
|---|---|---|
| De-duplication precision | 0 wrong and 7 uncertain merges in 242 sampled clusters | [precision_audit](validation/precision_audit/) |
| Plausibility marks | 0 of 73 judgeable marked tests were real mixes (third round) | [plausibility](validation/plausibility/) |
| Source's own w/b | the released `wb` agrees with the source's ratio on 82.7 % of 13,758 rows | [wb_consistency](validation/wb_consistency/) |
| Known problems | each documented with the column that filters it; ten mapping errors corrected | [KNOWN_ISSUES.md](KNOWN_ISSUES.md) |

## What is in the repository

| Path | Content |
|---|---|
| [`data/`](data/) | the release: `records_core` and `records_ext` (Parquet and CSV, 101 columns), `members.csv` (lineage), `sources.csv`, `deposits.csv`, `papers.csv`, three companion tables, `scripts/` (optional fill rules) |
| [`concretebench/`](concretebench/) | the Python loader (pandas and pyarrow only) |
| [`docs/`](docs/) | column reference (English and Chinese), usage, provenance, licensing, figures |
| [`validation/`](validation/) | the evidence tables behind every quality statement |
| [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) | problems a user needs to know, each with its filter |
| [`DATASHEET.md`](DATASHEET.md) | motivation, composition, collection, uses, distribution, maintenance |
| [`scripts/`](scripts/) | `release_numbers.py` (every number in the documentation), `quickstart.py`, figure scripts |
| [`build/`](build/) | the code that produced `data/` (a provenance record; its inputs are not distributed) |
| [`tests/`](tests/) | tests of the release, the loader and the documentation links |
| [`SHA256SUMS`](SHA256SUMS) | checksums of the files in `data/` |
| [`LICENSE.md`](LICENSE.md), [`LICENSES/`](LICENSES/) | licence statement, CC BY-NC 4.0 legal code, MIT notice of one source |
| [`CITATION.cff`](CITATION.cff), [`CHANGELOG.md`](CHANGELOG.md), [`CONTRIBUTING.md`](CONTRIBUTING.md) | citation metadata, release notes, how to report problems |

## Documentation

| Page | What it covers |
|---|---|
| [docs/USAGE.md](docs/USAGE.md) | installing, where the data come from, loader functions and defaults, splitting without leakage, checks |
| [docs/SCHEMA.md](docs/SCHEMA.md) · [中文](docs/SCHEMA_zh.md) | every column and flag, the plausibility marks |
| [docs/PROVENANCE.md](docs/PROVENANCE.md) | tracing a row to its original, observation clusters and link types, matching quality, rebuilding |
| [docs/LICENSING.md](docs/LICENSING.md) | licence tiers, commercial use, notices, source articles |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | suspected generated data, unsplit compilations, missing fields, plausibility, corrections |
| [validation/README.md](validation/README.md) | what each evidence table shows and how it was produced |

## Roadmap

1.0.0 is the database itself: records, provenance, lineage, flags, and the grouping keys (`cb.GROUP_KEYS`) for splits
that keep a test, a paper or a dataset on one side. Official train/test splits and baseline models will be added in a
later version, together with the accompanying paper ([CHANGELOG.md](CHANGELOG.md) lists the releases).

## Citation

```bibtex
@misc{zhang2026concretebench,
  author       = {Zhang, Yuyue},
  title        = {{ConcreteBench}: Public Concrete Compressive-Strength Records, De-duplicated and Traced to Their Sources},
  year         = {2026},
  version      = {1.0.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24637121},
  howpublished = {\url{https://github.com/Elwyn921/ConcreteBench}},
  note         = {Dataset, CC BY-NC 4.0}
}
```

Please also credit the original deposits behind the rows you use: `cb.cite(tests)` returns the attribution text and
licence of each (`attribution_text` in `data/deposits.csv`). Same metadata: [CITATION.cff](CITATION.cff).
DOI of release 1.0.0: [10.5281/zenodo.24637121](https://doi.org/10.5281/zenodo.24637121); the DOI in the badge above always points to the latest release.

## Licence

| Part | Licence |
|---|---|
| This repository: compilation, annotations, code, documentation | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) |
| Values from the 74 core-tier deposits | CC BY 4.0 or MIT at the source |
| Values from the 3 extension-tier deposits | CC BY-NC 4.0 or 3.0 at the source |
| The 4 lineage-only deposits | no values distributed |

Commercial use of this repository is not permitted; values from CC BY and MIT deposits can be taken from the original
deposits under their own licences. Details: [docs/LICENSING.md](docs/LICENSING.md) and [LICENSE.md](LICENSE.md).

## Reporting data errors and contributing

Found a wrong value? Open a [Data error issue](https://github.com/Elwyn921/ConcreteBench/issues/new/choose) with the
`record_id`, the column, the value here, the value it should be, and a link to the evidence. New sources, licence
questions and removal requests have their own forms. See [CONTRIBUTING.md](CONTRIBUTING.md).

Contact: Yuyue Zhang, Department of Statistics, Purdue University · [zhan6013@purdue.edu](mailto:zhan6013@purdue.edu)

## FAQ

<details>
<summary><b>Can I use it commercially?</b></summary>

Not this repository: it is CC BY-NC 4.0. That does not restrict your rights in the original deposits. Most core-tier
deposits are CC BY 4.0; take the values from those deposits (URLs in `data/deposits.csv`) under their own licences.
`cb.load_tests(tiers="core")` shows which tests are available from them.
</details>

<details>
<summary><b>How do I split training and test data without leakage?</b></summary>

Split independent tests (`load_tests`), never raw rows, and keep groups on one side: `paper_level_source`,
`source_node` or `source_cluster` for tests from the same source, for example with scikit-learn's `GroupKFold`.
Compilations without row-level papers count as one source (`flag_unsplit_compilation`). See
[docs/USAGE.md](docs/USAGE.md#splitting-without-leakage).
</details>

<details>
<summary><b>What does <code>load_tests()</code> leave out, and how do I keep everything?</b></summary>

Copies (one row per test is returned), lineage-only rows, tests at 0 MPa, and tests flagged in `cb.DEFAULT_DROP_FLAGS`:
suspected generated data, augmented rows, known errors, and mixes that no aggregate can explain (445 tests). The last
are not proven errors; the values are as the source reports them. `cb.load_tests(drop_flags=(), positive_fc=False)`
keeps all 67,967 tests with values. Details: [docs/USAGE.md](docs/USAGE.md#defaults-and-why).
</details>

<details>
<summary><b>Does it work offline?</b></summary>

After the first download, yes: the data stay in the cache (`cb.cache_dir()`); the code, fill rules included, is installed
with the package and never downloaded. Offline before that, use a clone or pass `data="<folder with the release files>"`.
</details>

<details>
<summary><b>Why do some rows have no values?</b></summary>

1,291 rows from 4 deposits are lineage-only: one deposit was restricted by its authors, one is no-derivatives, one has a
software licence, one has no resolvable licence (`tier_reason` in `data/deposits.csv`). Their lineage stays visible.
</details>

<details>
<summary><b>Can I rebuild the dataset myself?</b></summary>

Not from this repository alone: the build starts from inputs that are not distributed ([build/README.md](build/README.md)).
You can check any row against its original deposit, rerun the tests and `scripts/release_numbers.py`, and regenerate two
validation tables from `data/` ([docs/PROVENANCE.md](docs/PROVENANCE.md#rebuilding)).
</details>
