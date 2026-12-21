# Contributing to ConcreteBench

Please use the [GitHub issue forms](https://github.com/Elwyn921/ConcreteBench/issues/new/choose) of this repository, so
that questions and answers stay public. For anything that cannot be public, write to the author: Yuyue Zhang,
Department of Statistics, Purdue University, zhan6013@purdue.edu.

## Report a data error

Open a **Data error** issue and give:

- the `record_id` (or the `deposit_id` if the problem affects a whole deposit);
- the column;
- the value in this dataset and the value it should be;
- a link to the evidence: the original deposit file, or the table or page of the article.

Corrections are checked against the original source and go into the next release. A value is only changed when the
release misreads its source (a column mapped to the wrong component, a summary row taken as a test); an error in the
source itself is marked with a flag, not changed. Each correction is listed with its evidence in `build/corrections.csv`
and `build/corrections_rules.csv`, and the corrected rows say so in `notes`.

## Suggest a new source

Open a **New source** issue with the URL or DOI of the deposit, its licence as stated on the deposit page, and its size
(rows, and whether mix proportions, ages and measured strengths are given).

Sources need mix proportions convertible to kg/m³, an age and a measured compressive strength, under a licence that
allows redistribution.

## Licence questions and removal requests

If you are the author or rights holder of a source and want its rows withdrawn or its licence information corrected, open
a **Licence or removal request** issue with the `deposit_id` and the reason. Rows can be withdrawn to lineage only (values
removed, identifiers kept) or removed entirely in the next release.

## Why data pull requests are not merged directly

The tables in `data/` are produced by the build in `build/`, which reads the original deposit files and working tables
that are not distributed, and every source carries its own licence terms. A change made directly to `data/` could
not be reproduced by the build and could not be checked against the licences.

Please report the problem in an issue instead; the fix is made in the build and released with a new version. Pull
requests that improve the documentation, the loader (`concretebench/`) or the tests are welcome.

## Working on the code

```sh
pip install -e ".[dev]"                      # the loader, pytest and ruff
python -m pytest -q tests                    # tests of the release, the loader and the documentation
ruff check . && ruff format --check .        # the checks the workflow runs
```

## Repository layout

| Path | Content |
|---|---|
| [`data/`](data/) | the release: `records_core` and `records_ext` (Parquet and CSV, 97 columns), `members.csv` (lineage), `sources.csv`, `deposits.csv`, `papers.csv`, two companion tables, `scripts/` (optional fill rules) |
| [`concretebench/`](concretebench/) | the Python loader (pandas and pyarrow only) |
| [`docs/`](docs/) | usage, column reference (English and Chinese), known issues, provenance, licensing, datasheet, FAQ, Chinese README, figures |
| [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md) | problems a user needs to know, each with its filter |
| [`docs/DATASHEET.md`](docs/DATASHEET.md) | motivation, composition, collection, uses, distribution, maintenance |
| [`validation/`](validation/) | the evidence tables behind every quality statement |
| [`scripts/`](scripts/) | `release_numbers.py` (every number in the documentation), `quickstart.py`, figure scripts |
| [`site/`](site/) | the website: `python3 site/build.py` writes it to `site/dist` from `data/` and `docs/` |
| [`build/`](build/) | the code that produced `data/` (a provenance record; its inputs are not distributed) |
| [`tests/`](tests/) | tests of the release, the loader and the documentation links |
| [`SHA256SUMS`](SHA256SUMS) | checksums of the files in `data/` |
| [`LICENSE.md`](LICENSE.md), [`LICENSES/`](LICENSES/) | licence statement, CC BY-NC 4.0 legal code, MIT notice of one source |
| [`CITATION.cff`](CITATION.cff), [`CHANGELOG.md`](CHANGELOG.md), [`CONTRIBUTING.md`](CONTRIBUTING.md) | citation metadata, release notes, how to report problems |

Commands that check the release, the loader and the documentation: [docs/USAGE.md](docs/USAGE.md#checks-you-can-run).
