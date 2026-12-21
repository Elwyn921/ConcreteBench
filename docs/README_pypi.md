<!-- The project description on PyPI. Generated from README.md by scripts/make_pypi_readme.py: edit README.md, then rerun the script. -->

<div align="center">

<img alt="ConcreteBench: the largest open concrete dataset, compressive strengths and mix designs" src="https://raw.githubusercontent.com/Elwyn921/ConcreteBench/v1.0.2/docs/figures/banner_light.svg" width="600">

**The largest open concrete dataset: compressive strengths and mix designs, de-duplicated and traced to their public sources.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637120.svg)](https://doi.org/10.5281/zenodo.24637120)
[![Licence: CC BY-NC 4.0](https://img.shields.io/badge/licence-CC%20BY--NC%204.0-lightgrey)](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/LICENSE.md)
[![PyPI](https://img.shields.io/pypi/v/concretebench)](https://pypi.org/project/concretebench/)
[![Hugging Face dataset](https://img.shields.io/badge/Hugging%20Face-dataset-ffcc4d)](https://huggingface.co/datasets/EWAN921/ConcreteBench)
[![Kaggle dataset](https://img.shields.io/badge/Kaggle-dataset-20beff)](https://www.kaggle.com/datasets/yuyuezhang1/concretebench)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/pyproject.toml)
[![Independent tests: 69,255](https://img.shields.io/badge/independent%20tests-69%2C255-informational)](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/README.md#dataset-at-a-glance)

[Website](https://elwyn921.github.io/ConcreteBench/) · [Search the tests](https://elwyn921.github.io/ConcreteBench/search/) · [Quickstart](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/README.md#quickstart-load-the-data-in-python) · [At a glance](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/README.md#dataset-at-a-glance) · [Docs](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/README.md#documentation) · [FAQ](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/FAQ.md) · [Citation](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/README.md#how-to-cite) · [中文](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/README_zh.md)

</div>

ConcreteBench is the largest and most complete open concrete compressive strength dataset, built for machine learning
and benchmarking: 87,918 records from 81 public deposits, de-duplicated into 69,255 independent tests. It covers normal,
high-performance and ultra-high-performance concrete (UHPC), self-compacting, recycled-aggregate, fibre-reinforced,
geopolymer and alkali-activated concrete, and mortar. Every record is traced to its public source deposit and original
file (sheet and row where recorded); copies of a test across deposits are linked, so each test is counted once.

**Use the data.** One table in common units (mix in kg/m³, age in days, strength in MPa), selectable by material
family. → [Column reference](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/SCHEMA.md)

**Evaluate models.** `load_tests()` gives the independent tests directly, one row each with flagged rows dropped, plus
grouping keys (`cb.GROUP_KEYS`) that keep tests from one source on the same side of a train/test split. Release 1.0.2
provides these keys; official splits and baseline models are planned for a later version.
→ [Splitting without leakage](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/USAGE.md#splitting-without-leakage)

## Quickstart: load the data in Python

```sh
pip install concretebench
```

```python
import concretebench as cb

tests = cb.load_tests()                            # one row per independent test; flagged rows dropped
X, y = tests[cb.MIX + ["age_d"]], tests["fc_MPa"]  # mix in kg/m3 (NA = not reported), age in days; strength in MPa
groups = tests["paper_level_source"]               # keep each source on one side of a train/test split
print(f"{len(tests):,} tests, {groups.nunique():,} source groups, {len(cb.cite(tests))} deposits to credit")
```

```
61,790 tests, 1,129 source groups, 73 deposits to credit
```

The first call downloads the two record tables (about 3 MB) from the `v1.0.2` tag, checks their SHA-256 and caches them;
in a clone the loader reads `data/` directly. Options, defaults and cache locations: [docs/USAGE.md](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/USAGE.md).

<img alt="Overview of the ConcreteBench concrete compressive-strength dataset: 87,918 records, 69,255 independent tests, 81 public deposits, at least 1,141 paper-level sources. A treemap shows the 81 deposits as boxes sized by their rows and coloured by repository: Mendeley Data (34 deposits), Zenodo (22), Figshare (6), GitHub (2), UCI (2), Kassel DaKS (2) and article tables (13); the largest is Zenodo 18080351 with 8,979 rows. 87,918 rows become 69,255 independent tests, with 18,663 copies linked rather than deleted; 20,745 tests (30.0%) are traced to a paper. Bars show the 67,967 tests with values by material, the rows by source licence (74,092 CC BY or MIT, 12,535 CC BY-NC, 1,291 lineage only), and how often the tests report compressive strength (100%), age (81.1%), mix proportions in kg/m³ (75.7%), specimen shape (28.9%), country (15.2%, 44 countries and regions) and curing regime (13.7%)." src="https://raw.githubusercontent.com/Elwyn921/ConcreteBench/v1.0.2/docs/figures/overview_light.png">

## What the dataset provides

- **Provenance on every row**: its deposit and original file, the sheet and row where they are recorded, and the MD5 of each original file as obtained. → [Provenance](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/PROVENANCE.md)
- **Each test counted once**: 18,663 copies are linked to their test rather than deleted. → [Usage](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/USAGE.md#splitting-without-leakage)
- **Licence tier on every row**: CC BY / MIT, CC BY-NC or lineage only, and an attribution text per deposit. → [Licensing](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/LICENSING.md)
- **Quality flags on every row**: each flag is a column to filter on, with a description of what it marks. → [Known issues](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/KNOWN_ISSUES.md)
- **Checks with evidence**: a de-duplication audit, and plausibility marks validated against the original files. → [Validation](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/validation/README.md)

## Dataset at a glance

| | Release 1.0.2 |
|---|---|
| Records | 87,918 rows, each one reported compressive strength |
| Independent tests | 69,255; the other 18,663 rows are linked copies |
| Public deposits | 81: Mendeley Data 34, Zenodo 22, article data tables 13, Figshare 6, GitHub 2, UCI 2, Kassel DaKS 2 |
| Paper-level sources | at least 1,141; 30.0 % of the independent tests are traced to a paper |
| Material families | normal, UHPC, geopolymer, recycled aggregate, mortar, fibre-reinforced, HPC, foamed, other |
| Licence tiers | CC BY 4.0 or MIT: 74 deposits, 74,092 rows · CC BY-NC: 3, 12,535 · lineage only, no values: 4, 1,291 |

Independent tests with values by material family (67,967 in all): [normal](https://elwyn921.github.io/ConcreteBench/normal-concrete-dataset/) 39,361 ·
[UHPC](https://elwyn921.github.io/ConcreteBench/uhpc-dataset/) 8,045 ·
[geopolymer](https://elwyn921.github.io/ConcreteBench/geopolymer-concrete-dataset/) 6,473 ·
[recycled aggregate](https://elwyn921.github.io/ConcreteBench/recycled-aggregate-concrete-dataset/) 6,015 ·
[mortar](https://elwyn921.github.io/ConcreteBench/mortar-3d-printed-concrete-dataset/) 3,479 ·
[fibre-reinforced](https://elwyn921.github.io/ConcreteBench/fiber-reinforced-concrete-dataset/) 1,943 ·
[HPC](https://elwyn921.github.io/ConcreteBench/self-compacting-concrete-dataset/) 1,020 · foamed 34 · other 1,597.

## Documentation

| Page | What it covers |
|---|---|
| [Usage](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/USAGE.md) | installing, where the data come from, loader functions and defaults, splitting without leakage, checks |
| [Column reference](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/SCHEMA.md) · [中文](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/SCHEMA_zh.md) | every column and flag, the plausibility marks |
| [Known issues](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/KNOWN_ISSUES.md) | problems a user needs to know, each with the column that filters it |
| [Provenance](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/PROVENANCE.md) | tracing a row to its original, how copies are linked, rebuilding |
| [Licensing](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/LICENSING.md) | licence tiers, commercial use, notices, source articles |
| [Datasheet](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/DATASHEET.md) | motivation, composition, collection, uses, distribution, maintenance |
| [Validation](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/validation/README.md) | the evidence tables behind each quality statement |
| [FAQ](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/FAQ.md) | commercial use, splits, loader defaults, offline use, rows without values, rebuilding |

## How to cite

```bibtex
@misc{zhang2026concretebench,
  author       = {Zhang, Yuyue},
  title        = {{ConcreteBench}: Public Concrete Compressive-Strength Records, De-duplicated and Traced to Their Sources},
  year         = {2026},
  version      = {1.0.2},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24637120},
  howpublished = {\url{https://github.com/Elwyn921/ConcreteBench}},
  note         = {Dataset, CC BY-NC 4.0}
}
```

Please also credit the deposits behind the rows you use: `cb.cite(tests)` returns their attribution texts and licences.
Metadata: [CITATION.cff](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/CITATION.cff). The DOI above and the badge resolve to the latest release; release 1.0.2 is [10.5281/zenodo.25506449](https://doi.org/10.5281/zenodo.25506449), 1.0.1 is [10.5281/zenodo.25025613](https://doi.org/10.5281/zenodo.25025613) and 1.0.0 is [10.5281/zenodo.24637121](https://doi.org/10.5281/zenodo.24637121).

## Licence

The repository is released under [CC BY-NC 4.0](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/LICENSE.md); commercial use is not permitted. Each row records the
licence tier of its source deposit; values from CC BY and MIT deposits can be taken from the original deposits under
their own licences. Details: [docs/LICENSING.md](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/docs/LICENSING.md).

## Contributing and contact

Report a wrong value, suggest a source or raise a licence question through the
[issue forms](https://github.com/Elwyn921/ConcreteBench/issues/new/choose); see [CONTRIBUTING.md](https://github.com/Elwyn921/ConcreteBench/blob/v1.0.2/CONTRIBUTING.md).<br>
Contact: Yuyue Zhang, Department of Statistics, Purdue University · [zhan6013@purdue.edu](mailto:zhan6013@purdue.edu)
