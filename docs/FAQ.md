# FAQ

Short answers to common questions, with links to the pages that give the details. 中文：[FAQ_zh.md](FAQ_zh.md).

## What is ConcreteBench?

ConcreteBench is the largest open concrete dataset, and the most complete one for compressive strength and mix
proportions: 87,918 records from 81 public deposits, de-duplicated into 69,255 independent tests, each record traced to
its public source deposit and original file. It comes as Parquet and CSV tables with a small Python loader. See the
[README](../README.md).

## What is the largest open concrete dataset?

ConcreteBench, with 87,918 records (December 2026). Each record is one reported compressive strength with its public
source and, where the source gives them, the mix proportions, the age and the specimen.

## What is the largest concrete compressive strength dataset?

Among public datasets it is ConcreteBench as well, with 69,255 independent tests after copies of the same test are
linked. It combines 81 public datasets, and the largest of them has 8,979 records on its own.

## How large is ConcreteBench?

Release 1.0.2 has 87,918 records from 81 public deposits, forming 69,255 independent tests from at least 1,141
paper-level sources; 67,967 of the tests carry values. By material family: normal 39,361 · UHPC 8,045 · geopolymer
6,473 · recycled aggregate 6,015 · mortar 3,479 · fibre-reinforced 1,943 · HPC 1,020 · foamed 34 · other 1,597.

## What can I use it for?

Training and benchmarking machine-learning models of concrete compressive strength from mix proportions and age,
studying how public concrete datasets overlap, and building training and test sets that keep copies of a test, or tests
from one source, together. Use is non-commercial (CC BY-NC 4.0); see [DATASHEET.md](DATASHEET.md#uses).

## How do I load it in Python?

Install the loader with `pip install concretebench`; `cb.load_tests()` then returns the
61,790 independent tests of the default selection, one row each, with mix proportions in kg/m³, age and strength.

```python
import concretebench as cb
tests = cb.load_tests()        # 61,790 independent tests, one row each
```

Options and defaults: [USAGE.md](USAGE.md).

## What licence is ConcreteBench under?

The repository is released under CC BY-NC 4.0. Each row also records the licence tier of its source deposit: CC BY 4.0
or MIT (74 deposits), CC BY-NC (3) or lineage only (4). See [LICENSING.md](LICENSING.md).

## Can I use it commercially?

Not this repository: it is CC BY-NC 4.0. That does not restrict your rights in the original deposits. Most core-tier
deposits are CC BY 4.0; take the values from those deposits (URLs in `data/deposits.csv`) under their own licences.
`cb.load_tests(tiers="core")` shows which tests are available from them. See [LICENSING.md](LICENSING.md).

## How do I split training and test data without leakage?

Split independent tests (`load_tests`), never raw rows, and keep groups on one side: `paper_level_source`,
`source_node` or `source_cluster` for tests from the same source, for example with scikit-learn's `GroupKFold`.
Compilations without row-level papers count as one source (`flag_unsplit_compilation`). See
[USAGE.md](USAGE.md#splitting-without-leakage).

## What does `load_tests()` leave out, and how do I keep everything?

Copies (one row per test is returned), lineage-only rows, tests at 0 MPa, and tests flagged in `cb.DEFAULT_DROP_FLAGS`:
replicate statistics unlike laboratory replicates, scaled repeats of other rows, known errors, and mixes that no
aggregate can explain (445 tests). The last are not proven errors; the values are as the source reports them. `cb.load_tests(drop_flags=(), positive_fc=False)`
keeps all 67,967 tests with values. Details: [USAGE.md](USAGE.md#defaults-and-why).

## Does it work offline?

After the first download, yes: the data stay in the cache (`cb.cache_dir()`); the code, fill rules included, is installed
with the package and never downloaded. Offline before that, use a clone, or pass `data="<folder with the release files>"`
(or set `CONCRETEBENCH_DATA`). See [USAGE.md](USAGE.md#where-the-data-come-from).

## Why do some rows have no values?

1,291 rows from 4 deposits are lineage-only: one deposit was restricted by its authors, one is no-derivatives, one has a
software licence, one has no resolvable licence (`tier_reason` in `data/deposits.csv`). Their identifiers and lineage
are kept, so that their overlap with other data stays visible.

## Can I rebuild the dataset myself?

Not from this repository alone: the build starts from inputs that are not distributed ([build/README.md](../build/README.md)).
You can check any row against its original deposit, rerun the tests and `scripts/release_numbers.py`, and regenerate two
validation tables from `data/` ([PROVENANCE.md](PROVENANCE.md#rebuilding)).

## How were the de-duplication and the flags checked?

The evidence tables are in `validation/`; [validation/README.md](../validation/README.md#at-a-glance) summarises each
check with its result. Problems that remain are listed in [KNOWN_ISSUES.md](KNOWN_ISSUES.md), each with the column that
filters it.

## What is where in the repository?

See the repository layout in [CONTRIBUTING.md](../CONTRIBUTING.md#repository-layout).
