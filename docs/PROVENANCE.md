# Provenance and lineage

Every released row can be traced back to its deposit and original file, and to its sheet and row where they are
recorded; every copy of a test is linked to the others. This page shows how, and what can and cannot be rebuilt. Column definitions: [SCHEMA.md](SCHEMA.md).

## From a row back to the original

- `deposit_id` joins `data/deposits.csv`: `url` / `doi_or_url`, `license_as_stated`, `acquired_date`, and `files_md5`
  (`file:md5;…`) for every original file as obtained.
- `raw_file`, `raw_sheet`, `raw_row` give the file as `<deposit>/<path in the deposit>` (its last path component is the
  original file name), sheet and 0-based data row. For the BCC database, `raw_row` is the row of the BCC csv. For the
  deposit rows obtained for an earlier version of this collection (`build_part = earlier_library`), only the file is
  recorded.
- `row_source_id` / `row_source_kind` and `sub_source` carry the row-level source the deposit gives (DOI, reference label,
  laboratory, plant); `notes` records every unit conversion, the original value of any field that was not mapped, and for
  the rows changed by one of the ten corrections of 1.0.0 a sentence starting "Corrected in 1.0.0".

To check a value: download the deposit from its URL, compare the file's MD5 with `files_md5` (a different MD5 means the
deposit changed since it was obtained), and open `raw_file` at `raw_sheet` / `raw_row` (where these are empty, find the
row by its values). The original files are not
redistributed here: several deposits do not allow it, and for the lineage-only deposits the originals contain exactly the
values that are withheld.

## Raw row → observation cluster → representative

- **`obs_cluster`**: all rows that report the same physical test share one id; 87,918 rows form 69,255 clusters.
- **`representative_rank`** orders the rows of a cluster; rank 1 is the row the rules prefer (primary source > literature
  extraction > compilation > redistribution). **`is_representative`** marks one row per cluster among rows with values;
  **`is_representative_core`** does the same among core-tier rows.
- **`link_type`** says how a row joined its cluster:
  - `strict_exact` / `strict_round`: all components and strength equal, or equal after rounding;
  - `within_source`: re-issue inside one dataset;
  - `lineage_relaxed`: cement, water and strength equal inside a source pair with corroborated copying; other columns
    may differ;
  - `const_ratio` / `const_ratio_noage`: strength differing by a factor that is constant across at least three mixes of
    the source pair, e.g. 0.85;
  - `age_imputed_*`: one side has no age;
  - `pointer_*`: two versions of one deposit.

  419 duplicate rows differ from their representative by a constant factor; the representative keeps the original value.
  The full list of link types is in [SCHEMA.md](SCHEMA.md#records-lineage).
- **Grouping keys** (`cb.GROUP_KEYS`): `obs_cluster`, `paper_level_source`, `source_node`, `source_cluster`, `deposit_id`
  ([USAGE.md](USAGE.md#splitting-without-leakage)).
- `data/dataset_copy_lookup.csv` summarises, per dataset, how many rows copy other datasets and which ones;
  [validation/copy_ledger/](../validation/copy_ledger/) has the full copy ledger.

Example: following the rows of one deposit to the representatives of their tests.

```python
import concretebench as cb
m = cb.load_table("members")
x = m[m.deposit_id.eq("MENDELEY_c8g7smdgzs_v1")]                        # one deposit: 471 rows
rep = m.set_index("record_id").loc[x.representative_record_id.dropna()]  # the representative of each of its tests
print(x.link_type.value_counts().to_dict())                              # {'strict_exact': 469, 'rep': 2}
print(rep.deposit_id.value_counts().to_dict())                           # {'UCI_165': 302, 'ZENODO_18080351': 167, 'MENDELEY_c8g7smdgzs_v1': 2}
```

## How well the matching works

| Check | Result | Table |
|---|---|---|
| Precision: 242 multi-row clusters sampled by the weakest link in the cluster | 235 correct, 0 wrong, 7 uncertain | [validation/precision_audit/](../validation/precision_audit/) |
| The same decision rules on all 10,902 multi-row clusters | 0 wrong, 171 uncertain (1.6 %) | [validation/precision_audit/](../validation/precision_audit/) |
| Recall on 16 documented copy relations (one dataset known to contain another) | median 0.996, minimum 0.857 | [validation/recall/](../validation/recall/) |

The audit uses the same kind of evidence as the matching rules, so it checks consistency, not agreement with the
original articles ([KNOWN_ISSUES.md](KNOWN_ISSUES.md#3-how-reliable-the-matching-is), section 3).

## Rebuilding

`build/` holds the code that produced `data/`, as a provenance record. It starts from inputs that are not distributed (a raw
table that also holds rows from non-public sources, the original deposit files, working tables of the build);
[build/README.md](../build/README.md) lists them. With those inputs, `sh build/run_all.sh` reproduces every table in
`data/` byte for byte. Without them you can check any row against its original deposit (above), rerun the tests and
`scripts/release_numbers.py`, and regenerate the coverage and replicate-statistics tables in `validation/` from `data/`.
