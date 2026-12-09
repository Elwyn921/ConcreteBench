# Known issues

What a user of release 1.0.1 needs to know, with the columns that let you filter. Values are as reported, except ten
confirmed corrections of column-mapping errors (section 10); every issue below is marked by a flag or a lineage column.
All counts are printed by `python3 scripts/release_numbers.py`. `concretebench.load_tests()` already drops the rows of
section 1, the tests marked `flag_volume_impossible` or `flag_aggregate_packing` (section 9; together
`DEFAULT_DROP_FLAGS`) and the tests reported at 0 MPa; it keeps the other two plausibility marks, which are hints.

This page describes each kind of issue and the column that filters it. Every flag is a boolean column, so one line shows
which deposits it concerns:

```python
import concretebench as cb
rows = cb.load_rows()
rows.groupby("deposit_id")["flag_replicate_stats_inconsistent"].sum().loc[lambda s: s > 0]   # any flag column
```

Deposit-specific notes (which deposits each flag and correction concerns, and what was seen in their files) are in
[SOURCE_NOTES.md](SOURCE_NOTES.md).

## 1. Replicate statistics, scaled repeats and earlier error marks

| Flag | Rows | What it marks |
|---|---|---|
| `flag_replicate_stats_inconsistent` | 5,350 (two deposits) | replicate statistics unlike laboratory replicates: a very small spread among the replicates of one mix at one age, or specimen values of one mix and age that form an exact arithmetic progression |
| `flag_augmented` | 300 (one deposit) | rows equal to other rows of the same deposit multiplied by factors between 0.95 and 1.05 |

The rows stay in the release with their values; `load_tests()` drops them. The replicate statistics behind the first
flag, with three specimen-level sources for comparison, are in `validation/replicate_statistics/`. To exclude these rows
from `load_rows()`:

```python
rows = rows[~rows.flag_replicate_stats_inconsistent & ~rows.flag_augmented]      # or: concretebench.load_tests()
```

Also consider `flag_error` (104 rows marked as erroneous in an earlier version of this collection) and `flag_depositor_excluded`
(5 rows the depositor excluded from their own analysis). `flag_age_conflict` (rows rejected by the de-duplication
because they conflict with another age of the same test) is False on every row of this release.

## 2. The same test appears in several deposits

18,663 of the 87,918 rows (21.2 %) are further copies of a test that another row already reports. Counting rows, or
splitting rows at random into training and test sets, counts these tests more than once. Use `is_representative` (or
`is_representative_core` among core-tier rows) to keep one row per test, and `obs_cluster` to keep all copies of a
test on the same side of a split.

- Some deposits consist mostly of rows that also appear in other deposits. `data/dataset_copy_lookup.csv` gives, per
  dataset, the number and share of rows that copy another dataset (`rows_copy_of_other_dataset`, `share_rows_copy`) and
  the datasets they copy.
- 419 duplicate rows differ from their representative by a constant factor (270 of them by 0.85, a usual
  cube-to-cylinder conversion). They are matched by `const_ratio` / `const_ratio_noage` and other link types; the
  representative keeps the unconverted value. Compute the factor as `fc_MPa / fc_MPa of the rank-1 row`.
- Known residual copies: 44 rows that equal 0.85 × a value of another deposit stay separate tests, because the cluster
  they would join already holds another row of the same dataset (a cluster admits one row per dataset).

## 3. How reliable the matching is

- **Recall** on 16 documented copy relations between datasets (one deposit known to contain another): median 0.996,
  12 of 16 at or above 0.95, lowest 0.857 (`validation/recall/known_copy_recall.csv`).
- **Precision**: a stratified sample of 242 merged clusters, oversampling the weaker rules, was checked side by side:
  235 correct, 0 wrong, 7 uncertain (pooled 95 % upper bound on wrong merges 1.5 %). The same decision rules applied to
  all 10,902 clusters with more than one row give 0 wrong and 171 uncertain (1.6 %)
  (`validation/precision_audit/`).
- **Limit of the precision check**: the audit rules use the same kind of evidence as the matching rules (components,
  strength, age, how many matches a pair of sources shares). The audit shows that merges are consistent with those rules
  and that none breaks them (two different ages, a strength gap without a constant factor, different cement or water);
  it is not an independent check against the original articles.
- **Where the uncertainty sits**: most uncertain clusters are `lineage_relaxed` merges (128 of 631 such clusters) and
  `age_imputed_*` merges (33 of 312): cement, water and strength agree, but superplasticiser or aggregate columns differ,
  inside a pair of sources with few shared matches. The 171 clusters are listed in
  `validation/precision_audit/census_not_correct.csv`. One known questionable case: 2 clusters join plant batches with
  a self-compacting concrete compilation on integer mixes (400 kg cement / 180 kg water, 7 d) without SCMs on either
  side. For a conservative count, treat clusters whose rows joined by `lineage_relaxed` or `age_imputed_relaxed` as
  separate tests.

## 4. Unsplit compilations

8,260 rows (6,147 tests) come from five multi-paper compilations that give no paper for each row
(`flag_unsplit_compilation`). Their rows count as one source each. Four of them trace back to the supplementary table
of one article; `upstream_ref`, `upstream_row_id` and `upstream_block` align each of their rows with that table.

## 5. Only 30 % of the tests are traced to a paper

30.0 % of the independent tests have a paper-level source (`paper_id_cluster`). The others count at dataset level
(`paper_level_source = node:<dataset>`), so the 1,141 paper-level sources are a lower bound on the number of independent
sources, and grouping by `paper_level_source` keeps a whole unresolved compilation together. Paper ids are DOIs where
possible, otherwise a title (`T:`), an author–year label (`AY:`) or a deposit-specific source id (e.g. the anonymised
plants of a deposit of plant batches).

## 6. Missing fields

Share of independent tests with the field: age 81.1 % (14,780 rows have `flag_no_age`), specimen shape 28.9 %, country
15.2 %, curing regime 13.7 %. 17,772 rows give no component in kg/m³ (`flag_no_mix_kg`; strength-only rows such as
field cubes, or ratio-only sources). Specimen shape and size are reported, never converted: cube, cylinder and prism
strengths sit in the same `fc_MPa` column.

Missing values are NA, not 0. Many sources leave an unused SCM, superplasticiser or coarse aggregate blank; the optional
fill rules in `data/scripts/apply_clean_rules.py` (`load_tests(fill_unreported=True)`) fill these by source-level
conventions, and `flag_rule_*` shows each row they change.

Specific gaps and oddities:

- 5 independent tests are reported with a compressive strength of 0 MPa (one of them also flagged `flag_error`). The
  loader drops them (`positive_fc=True`).
- In two deposits a column is empty on every row: age on all 1,456 rows of one deposit that describes 28-day strengths
  (lost when the table was mapped), and water on all 534 rows of another.
- 17 rows of one compilation hold text in `specimen_size_mm` that is not a size (sand types, and one literature
  reference); treat these as not reported.
- `flag_scm_unknown` (1,349 rows over three deposits): SCMs were used, but their type and amount are not given.
- `flag_base_recipe_unreported` (390 rows): design-of-experiments deposits give only the varied ingredients; cement and
  water of the base recipe are not reported.
- `flag_water_derived_from_wb` (796 rows): the source gives total binder and w/b; `water` is NA and can be derived
  (`data/scripts/water_from_wb.py`).
- `flag_scm_type_unknown` (181 rows): plant batches whose `other_scm` is an unspecified addition.

## 7. Modelling cautions (flagged, values untouched)

- `flag_geo_water_is_extra` (328 geopolymer rows): `water` is probably extra water only, or recorded as 0. More
  generally, geopolymer sources differ on what `water` holds: some give the total water including the water of the
  activator solution, others only the water added on top. Only the rows above are identified; for the other geopolymer
  rows read `water` together with `activator` (section 10).
- `flag_naoh_molarity_implausible` (84 rows): NaOH molarity above saturation; concentration or mass is mis-recorded.
- `flag_water_reducer_not_in_sp` (309 rows): a water reducer is reported but not included in `sp`.
- `flag_scm_percent_only` (386 rows): replacement given only in %.

## 8. Not in this release

- Four deposits are lineage-only (`map_only`, 1,291 rows): their values are withheld. One of them was open when obtained
  and has since been restricted by its authors.
- One earlier source is absent: its original files were never obtained, so it is listed in `deposits.csv` as
  `removed_from_scope` with no rows.
- The four summary-statistics rows (AVE, STD, MIN, MAX) of one compressive-strength sheet are not tests and were removed
  (correction B1).
- Eight screened deposits are listed in `deposits.csv` (`release_tier = registered_only`) with the reason they were not
  ingested.

## 9. Plausibility marks

Four marks test whether the reported masses can fill 1 m³ (`docs/SCHEMA.md`, "records: plausibility marks"):

| Mark | Rows | Independent tests | Meaning | `load_tests` |
|---|---|---|---|---|
| `flag_volume_impossible` | 420 | 401 | no aggregate of any density explains the masses | dropped |
| `flag_aggregate_packing` | 52 | 46 | one aggregate fraction above 2,000 kg/m³ (heavy aggregate excepted) | dropped |
| `flag_agg_density_atypical` | 4,933 | 4,396 | the aggregate would need a density outside 2.1–3.0 g/cm³ | kept |
| `flag_wb_atypical` | 49 | 49 | w/b outside 0.10–1.5 | kept |

`agg_density_implied` gives the density the aggregate would need; it is 2.1–3.0 on 91.4 % of the 60,455 rows where it
can be computed (median 2.694), which is what normal aggregates are.

**The loader drops the tests marked `flag_volume_impossible` or `flag_aggregate_packing`** (445 tests from 12
deposits, most of them from two deposits). These are mixes that no aggregate can explain. They are not proof of an
error: the values are released as the source reports them. The rules went through three versions, each checked against
the original files on a new sample (`validation/plausibility/`). In the third round, 0 of 73 judgeable marked tests were
real mixes (Clopper–Pearson 95 % 0–4.9 %), within the 5 % fixed beforehand for a default filter; 7 packing tests could
not be judged, and counting them as real mixes gives 7 of 80 (8.8 %, 3.6–17.2 %). To keep the marked tests:

```python
tests = cb.load_tests(drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS
                                   if f not in ("flag_volume_impossible", "flag_aggregate_packing")])
```

- A row whose fine and coarse aggregate are both empty is an incomplete mix: rules (c) and (d) do not check it. Version 2
  of the rules read such `mortar` and `UHPC` rows as pastes; version 3 does not, which removed the mark from 324 rows:
  28 whose aggregate is in `notes` (correction A1), 30 whose source names an aggregate but gives no amount, and the 266
  rows of a cement-paste file. The paste rows fill 0.17–0.45 m³ without aggregate; the second validation round judged
  four of them impossible. Whether the file gives a paste in other units or a mortar whose sand it leaves out cannot be
  told from the deposit.
- `flag_agg_density_atypical` cannot tell an unusual aggregate from an error: in the second round, 5 of 13 judgeable
  tests were real mixes (heavyweight aggregate, lightweight coarse aggregate, total water that includes the aggregate's
  absorbed water) and 8 were errors.
- `flag_aggregate_packing` marks mostly lean mortars with 2,001–2,357 kg/m³ of sand: their volume closes, but one sand
  fraction would fill 0.76–0.89 of the volume. Above 0.80 this is beyond the packing of a sand; between 0.75 and 0.80 it
  depends on a grading the sources do not give. Rounds 2 and 3 checked 40 of the 46 tests: 19 beyond packing, 21 in the
  range that cannot be judged, none shown to be a real mix.
- Blind spots: about 30 % of the rows have an incomplete mix and can only be checked for overfilling; errors that hardly
  change the volume (a wrong w/b, a mistyped binder) are not caught; there is no aggregate type in the data.

## 10. Column meaning that differs by source

**Corrected in 1.0.0.** Ten confirmed problems of the column mapping, each with its evidence in
`build/corrections_rules.csv` and the cell-level changes in `build/corrections.csv`; every corrected row carries a
sentence in `notes` ("Corrected in 1.0.0: …"), so `rows[rows.notes.str.contains("Corrected in 1.0.0", na=False)]`
selects the 276 changed rows.

| Id | Rows | Problem and correction |
|---|---|---|
| A1 | 28 | a source column named as a binder holds an aggregate (the source's own W/B never includes it): removed from `slag`, `coarse_agg` / `fine_agg` left empty (size fraction not stated), value in `notes`, `wb` recomputed; the optional fill rule leaves `coarse_agg` empty on these rows (no `flag_rule_coarse_na0`) |
| A2 | 21 | `wb` had been computed without cement (not reported); `wb` empty, the source's ratio in `wb_reported` |
| S1, S2 | 60, 2 | copper slag or steel slag used as a sand replacement, moved from `slag` to `fine_agg` |
| S3 | 29 | glass used as a sand replacement, moved from `other_scm` to `fine_agg` |
| S4 | 122 | aggregates entered in a source column "Filler" (manufactured sand, glass sand, recycled fine aggregate, glass cullet, steel slag aggregate), moved from `inert_filler` to `fine_agg` |
| W1, W2 | 3, 10 | a `fly_ash` value that the source's own note calls fine aggregate, and sand replacements recorded as `other_scm`, moved to `fine_agg` |
| W3 | 1 | a lightweight aggregate recorded as `other_scm`: removed, value in `notes` (size fraction not stated); the optional fill rule leaves `coarse_agg` empty |
| B1 | 4 removed | summary-statistics rows (AVE, STD, MIN, MAX) |

The corrections change no cluster: rows that only differed by the amount moved stay separate tests. They were found by
three checks: the source's own w/b against `wb`, replacement series (X + sand constant within a series), and type labels
next to binder columns.

**Not decided, values unchanged.** Cases where the role of a material or the meaning of a column cannot be settled from
the source: powders entered in a filler column that several series use to replace cement (whether they count as binder
is a convention; moving them would change `wb`); steel slag powder replacing cement, recorded as `slag`; mix labels that
name a sand replacement while the sand amount does not decrease; glass replacing cement and sand at once, all in
`other_scm`; tailings used as powder in some series and as sand in others; a vitrified clay with a sand-sized fraction
that the source counts as binder; SBR latex recorded as `other_scm` on source rows without a strength (none released);
and a deposit whose columns are unnamed numbers, mapped by inference from a later version of the deposit.

**Units not stated by the source.** Some sources give masses without units; they are released as kg/m³ like the rest of
each deposit, and several are marked by the plausibility flags. One deposit states kg/m³ in all its files, but the rows
of its mortar file fill 0.12–0.18 m³ (marked `flag_volume_impossible`), and its cement-paste file (no aggregate columns)
fills 0.17–0.45 m³; the paste rows count as incomplete and are not marked (section 9).

**Seen in the plausibility checks** (values as reported; most of these rows are marked `flag_volume_impossible` and
dropped by `load_tests()`; `validation/plausibility/round3_sample.csv` has the evidence): the same quartz
sand listed both as quartz powder and as fine aggregate; 465 kg/m³ of water with 600 kg/m³ of cement; mixes whose
cement, SCMs and water alone exceed 1 m³, with no aggregate; binder, water and superplasticiser that leave 0.07–0.35 m³
for 556–1,994 kg of aggregate, in amounts converted from ratios; a mortar file whose masses fill 0.12–0.18 m³; paste rows
without units.

**Ratios.** `wb` is computed with one definition for all sources (`docs/SCHEMA.md`); `wb_reported` is the source's own
ratio, whose definition varies: w/c instead of w/b, water / powder with fillers, limestone or quartz powder left out of
the binder, "other filler" counted as binder, effective water while `water` holds total water. The comparison, one row
per original table, is `validation/wb_consistency/`: on 13,758 rows of 22 tables, 82.7 % agree to the rounding of the
source's ratio; the source's own definition reproduces 95.7 % of the 4,577 rows of the 5 tables with a different
definition; in 7 tables (3,962 rows) 90 % agree and in the rest the source's own masses do not give its own ratio.

**What the checks could not reach.** The check against the source's own w/b covers 13,758 of the 63,469 rows with a
computable w/b (17 of the 57 deposits that have them); most sources report no ratio. The series check needs a source that
varies one constituent at a time; it does not resolve large compilations without series structure, where constant sums
also occur by chance. Mapping errors in those sources are only found through type labels or notes.

## 11. Compatibility columns, identifiers and language

- `flag_parse_dup`, `flag_derived_aggregate` and `flag_age_label_unverified` are False on every row; they are kept for
  compatibility with earlier versions.
- The metadata tables are in English. Values copied from sources keep the source's language: author names, original
  file names, and some sub-source labels (e.g. Chinese publication titles in one deposit). The column reference is in
  English ([SCHEMA.md](SCHEMA.md)) and Chinese ([SCHEMA_zh.md](SCHEMA_zh.md)).
- `record_id` is an opaque serial number (`R000001` …). `source_node` (`deposit::<deposit name>`, `BCC::<doi>`, …) and
  the ids built from it (`node:…` in `paper_level_source`, dataset ids in `dataset_copy_lookup.csv`) carry no meaning
  beyond their definitions in [SCHEMA.md](SCHEMA.md).
