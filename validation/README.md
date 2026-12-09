# validation/: evidence tables

Tables that back the statements in the [README](../README.md), the [datasheet](../docs/DATASHEET.md) and the
[known issues](../docs/KNOWN_ISSUES.md) (release 1.0.1). Cluster ids and record ids are those of `data/`.

Each table is one of two kinds:

- **build**: produced from the build intermediates and shipped as produced. Their scripts are included as a record; they
  need the non-public build inputs ([build/README.md](../build/README.md)).
- **release**: regenerated from `data/` alone by the script next to them; the regenerated files are byte-identical to the
  shipped ones.

## At a glance

| Check | Result | Evidence |
|---|---|---|
| De-duplication precision | 0 wrong and 7 uncertain merges in 242 sampled clusters | [precision_audit/](#precision_audit) |
| Plausibility marks | 0 of 73 judgeable marked tests were real mixes (third round) | [plausibility/](plausibility/README.md) |
| Source's own w/b | the released `wb` agrees with the source's ratio on 82.7 % of 13,758 rows | [wb_consistency/](wb_consistency/README.md) |
| Known problems | each documented with the column that filters it; ten mapping errors corrected | [KNOWN_ISSUES.md](../docs/KNOWN_ISSUES.md) |

## Folders

| Folder | What it covers | Produced from |
|---|---|---|
| [`precision_audit/`](#precision_audit) | precision of the de-duplication | build (`audit.py`) |
| [`recall/`](#recall) | recall of the matching on documented copy relations | build (`dedup.py` diagnostics) |
| [`copy_ledger/`](#copy_ledger) | where the 18,663 duplicate rows come from | build (`ledger.py`) |
| [`coverage/`](#coverage) | rows, tests and field coverage by material family and flag | release (`coverage.py`) |
| [`replicate_statistics/`](#replicate_statistics) | replicate statistics behind `flag_replicate_stats_inconsistent` | release (`replicate_statistics.py`) |
| [`plausibility/`](#plausibility) | validation of the plausibility marks in three rounds | release values, judged by hand against the original files |
| [`wb_consistency/`](#wb_consistency) | the released `wb` against the water ratio each source reports | release values and the original files |
| [`new_sources/`](#new_sources) | the deposits added on 2026-10-29 | build (`kcheck.py`) |

### `precision_audit/`

Precision of the de-duplication.

- `audit_verdicts.csv`: 242 multi-row clusters sampled by stratum (the weakest link type in the cluster; weaker rules
  oversampled), each judged correct / wrong / uncertain with the reason.
- `audit_table.csv`: the rows of those clusters side by side (13 components, age, fc after the optional cleaning rules).
- `audit_summary.csv`: counts and Clopper–Pearson 95 % upper bounds per stratum.
- `census_verdicts.csv`, `census_summary.csv`, `census_not_correct.csv`: the same decision rules on all 10,902 multi-row
  clusters.

The decision rules are written at the top of `audit.py`. They use the same kind of evidence as the matching rules, so
this checks consistency, not agreement with the original articles.

### `recall/`

`known_copy_recall.csv`: recall of the matching on documented copy relations (one dataset known to contain another):
rows expected to match on the mix key (`K_expected`), rows captured, `recall`. It also holds a pointer check between two
versions of one deposit, a within-source count, and the residual of duplicates already known in an earlier version of
this collection. Checks that refer to rows not in this release were removed from this table.

### `copy_ledger/`

Where the 18,663 duplicate rows come from.

- `buckets.csv`: duplicate rows by kind (cross-dataset copy, re-issue within a dataset, converted copy, pointer), counted
  by link type and by strength ratio; `label` describes each bucket.
- `converted_rows_relabelled.csv`: rows that move between the two counts.
- `genealogy_edges_dataset.csv` / `genealogy_edges_deposit.csv`: copy → representative dataset edges with row counts.
  The arrow points to the dataset holding the representative; between two compilations it shows priority, not who
  copied whom.
- `sankey_dataset_bucket_rep.csv`, `top10_pairs_by_bucket.csv`.
- `families_single_link.csv`, `families_hub_non_transitive.csv`, `families_summary.json`: copy families of datasets
  under two clustering modes (single-link, and one where compilations do not join families).

### `coverage/`

- `table1_by_family.csv`: rows, independent tests, sources, strength percentiles and age range by material family.
- `flag_counts.csv`: rows and independent tests per flag.
- `coverage.json`: shares with specimen shape and country; plant / field records; families spanning several deposits.

### `replicate_statistics/`

`replicate_statistics.csv`: for the two deposits marked `flag_replicate_stats_inconsistent` and three specimen-level
sources used for comparison, the last-digit distribution of the strengths at the source's reporting precision and the
median within-group coefficient of variation (same mix and age).

### `plausibility/`

Validation of the plausibility marks in three rounds, one per version of the rules; the final choice is version 3, with
`flag_volume_impossible` and `flag_aggregate_packing` filtered by default.

- `README.md`: each version, why it changed, the sample and the decision rule fixed before it, the results, and the
  final choice.
- Round 1: 120 tests (80 flagged, 40 unflagged); 10 of 80 flagged tests were real mixes, mostly heavy- or
  lightweight-aggregate concretes.
- Round 2: 150 tests; 8 of 66 judged tests of the two filter candidates plausible, all from one reading of rule (d).
- Round 3: 100 tests; 0 of 73 judged plausible, 7 cannot judge.
- `round1_sample.csv`, `round2_sample.csv`, `round3_sample.csv`: every sampled test with its released values, the
  matching cells of the original file, the judgement (impossible / plausible / cannot judge) and the reason.

### `wb_consistency/`

The released `wb` against the water ratio each source reports.

- `wb_consistency.csv`: one row per original table (22 tables, 17 deposits, 13,758 rows) with the rows compared, the type
  of the source's ratio, the share that agrees to the ratio's rounding, the binder definition that reproduces the
  source's ratio and a classification.
- `README.md`: method, results and what the check cannot reach.

### `new_sources/`

- `ingest_table.csv`: per deposit added on 2026-10-29, rows ingested, clusters, rows merged within / across sources, new
  paper-level sources.
- `kcheck.csv`: mix-key overlap of those deposits with large compilations before and after merging.
