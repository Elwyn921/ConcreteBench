# w/b consistency: the released `wb` against the ratio each source reports

`wb` in the release is computed with one definition for every source: `water` / (`cement` + `slag` + `fly_ash` +
`silica_fume` + `limestone` + `calcined_clay` + `other_scm`). Some sources also report a water ratio of their own. That
ratio states which columns the source counts as binder and which water it means, so comparing the two shows where the
column mapping or the source's conventions differ. `wb_consistency.csv` has one row per original table.

## Method

- `wb` is recomputed from the released kg/m³ columns with the formula above, so tables whose `wb` column is left empty
  (geopolymers, the deposits added on 2026-10-29) are covered too.
- The source's ratio is taken from the released `wb_reported` column, or from a w/b-, w/c-, water/powder- or
  liquid/binder-type column of the original file, read on the original row of each released row (row pointer checked
  against the released water and cement).
- A row agrees when |`wb` − ratio| ≤ max(2 % of the ratio, 0.006), which allows for a ratio rounded to two decimals.
- For each table, every combination of the reported binder columns (with and without `inert_filler`, and water with and
  without superplasticiser) is tried; the one that reproduces the source's ratio on most rows is `best_definition`.

| Column | Meaning |
|---|---|
| `deposit_id`, `table` | deposit and original file (sheet where the file has several) |
| `rows_compared` | released rows with both a computable `wb` and a reported ratio |
| `ratio_reported_as` | what the source's ratio is: w/b, w/c, water / powder (fillers included) |
| `ratio_taken_from` | `wb_reported` as released, or the ratio column of the deposit file |
| `share_agree_with_wb` | share of rows where `wb` equals the source's ratio to its rounding |
| `median_relative_difference` | median of (`wb` − ratio) / ratio |
| `best_definition`, `share_reproduced_by_best` | the binder / water definition that reproduces the source's ratio best, and on what share of rows |
| `classification`, `note` | why the two differ where they do |

## Result

13,758 rows of 22 tables in 17 deposits have both values; `wb` agrees with the source's ratio on 82.7 % of them.

| Classification | Tables | Rows | Meaning |
|---|---|---|---|
| agrees | 6 | 3,933 | every row agrees |
| agrees by construction | 2 | 194 | the released mix was derived from the source's ratio |
| different definition | 5 | 4,577 | w/c instead of w/b (2), water / powder (1), limestone and quartz powder left out of the binder (1), "other filler" counted as binder (1); the source's own definition reproduces 95.7 % of these rows |
| water basis | 2 | 1,092 | total water including the absorption of recycled aggregate, against a ratio on effective water (76.9 % agree) |
| source inconsistent in some rows | 7 | 3,962 | 90 % agree; in the rest, the source's own water, cement or binder total does not give its own ratio |

Before the corrections of 1.0.0 two more causes appeared: an aggregate column of Mendeley 2myr3k8n4g counted as
binder (now agrees on all 198 rows) and sand replacements of Mendeley 7wk5nd9jz8 recorded as binder (corrections W1–W3;
[KNOWN_ISSUES.md](../../docs/KNOWN_ISSUES.md#10-column-meaning-that-differs-by-source), section 10).

## What this check cannot reach

63,469 released rows have a computable `wb`; 13,758 of them (21.7 %) also have a ratio from the source, so most sources
cannot be checked this way. Ratios given only in the text of an article, and sources that report a ratio but no masses,
are not covered. The check also cannot see a mapping error that the source shares (a source that computes its own ratio
from the same wrong binder) or an error that leaves the ratio unchanged.
