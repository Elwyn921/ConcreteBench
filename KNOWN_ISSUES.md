# Known issues

What a user of release 1.0.0 needs to know, with the columns that let you filter. Values are as reported, except ten
confirmed corrections of column-mapping errors (section 10); every issue below is marked by a flag or a lineage column.
All counts are printed by `python3 scripts/release_numbers.py`. `concretebench.load_tests()` already drops the rows of
section 1, the tests marked `flag_volume_impossible` or `flag_aggregate_packing` (section 9; together
`DEFAULT_DROP_FLAGS`) and the tests reported at 0 MPa; it keeps the other two plausibility marks, which are hints.

## 1. Rows that are probably not independent physical tests

| Deposit | Rows | Flag | What is wrong |
|---|---|---|---|
| ConcreteXAI, Zenodo 10553470 | 4,420 (all) | `flag_replicate_stats_inconsistent` | Replicates of one mix at one age vary with a median coefficient of variation of 1.6 %, below laboratory repeatability; a gradient-boosted model predicts held-out strengths from the other columns with R² = 0.994; the last digits of the four-decimal strengths are not uniform (χ² p = 5×10⁻⁵). Statistics consistent with generated data. |
| Ultra-low-carbon concrete, Mendeley gz6xh68z3x v2 | 930 of 1,370 | `flag_replicate_stats_inconsistent` | In 68 % of the mix × age blocks the five specimen strengths S1–S5 form an exact arithmetic progression (e.g. 33.86, 34.99, 36.12, 37.25, 38.38 MPa). |
| Zenodo 4620872 | 300 of 600 | `flag_augmented` | Rows 51–100 of each strength grade equal rows 1–50 multiplied by factors between 0.95 and 1.05. |

Evidence and the control sources (field cubes, an interlaboratory 3D-printing study, plant batches) are in
`validation/synthetic_forensics/`. To exclude these rows:

```python
rows = rows[~rows.flag_replicate_stats_inconsistent & ~rows.flag_augmented]      # or: concretebench.load_tests()
```

Also consider `flag_error` (104 rows marked as erroneous in an earlier library version, 70 of them BCC rows) and
`flag_depositor_excluded` (5 rows the depositor excluded from their own analysis). `flag_age_conflict` (rows rejected by
the de-duplication because they conflict with another age of the same test) is False on every row of this release.

## 2. The same test appears in several deposits

18,663 of the 87,918 rows (21.2 %) are further copies of a test that another row already reports. Counting rows, or
splitting rows at random into training and test sets, counts these tests more than once. Use `is_representative` (or
`is_representative_core` among core-tier rows) to keep one row per test, and `obs_cluster` to keep all copies of a
test on the same side of a split.

- Some deposits are mostly copies of others. Mendeley c8g7smdgzs ("Fly ash concrete") has 469 of its 471 rows
  identical to rows of the UCI dataset; Mendeley 85r7bh4zsz and 98583gp5hp contain the same 810 rows.
  `data/dataset_copy_lookup.csv` gives, per dataset, the number and share of rows that copy another dataset
  (`rows_copy_of_other_dataset`, `share_rows_copy`) and the datasets they copy.
- 419 duplicate rows differ from their representative by a constant factor (270 of them by 0.85, a usual
  cube-to-cylinder conversion). They are matched by `const_ratio` / `const_ratio_noage` and other link types; the
  representative keeps the unconverted value. Compute the factor as `fc_MPa / fc_MPa of the rank-1 row`.
- Known residual copies: 44 rows of Mendeley npwgdyy4np that equal 0.85 × a BCC value stay separate tests, because the
  BCC cluster they would join already holds another row of the same dataset (a cluster admits one row per dataset).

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
  `validation/precision_audit/census_not_correct.csv`. One known questionable case: 2 clusters join plant batches of
  Zenodo 23438204 with the self-compacting concrete compilation Zenodo 23397622 on integer mixes (400 kg cement /
  180 kg water, 7 d) without SCMs on either side. For a conservative count, treat clusters whose rows joined by
  `lineage_relaxed` or `age_imputed_relaxed` as separate tests.

## 4. Unsplit compilations

8,260 rows (6,147 tests) come from five multi-paper compilations that give no paper for each row
(`flag_unsplit_compilation`): Zenodo 19387776 (5,172 rows), Zenodo 15473351 (918), Mendeley 98583gp5hp (810), Mendeley
85r7bh4zsz (810), Zenodo 21051633 (550). Their rows count as one source each. Four of them trace back to Table S2 of
Marani et al. 2020 (Materials 13:4757): Mendeley 85r7bh4zsz and 98583gp5hp are the 810 rows of that table; Zenodo
15473351 contains its fc ≥ 100 MPa subset plus 287 rows of unknown origin; Zenodo 21051633 a subset of 155 rows plus 395
rows of unknown origin. `upstream_ref`, `upstream_row_id` and `upstream_block` align each row with the S2 table.

## 5. Only 30 % of the tests are traced to a paper

30.0 % of the independent tests have a paper-level source (`paper_id_cluster`). The others count at dataset level
(`paper_level_source = node:<dataset>`), so the 1,141 paper-level sources are a lower bound on the number of independent
sources, and grouping by `paper_level_source` keeps a whole unresolved compilation together. Paper ids are DOIs where
possible, otherwise a title (`T:`), an author–year label (`AY:`) or a deposit-specific source id (e.g. the anonymised
plants of Zenodo 23438204).

## 6. Missing fields

Share of independent tests with the field: age 81.1 % (14,780 rows have `flag_no_age`), specimen shape 28.9 %, country
15.2 %, curing regime 13.7 %. 17,772 rows give no component in kg/m³ (`flag_no_mix_kg`; strength-only rows such as
field cubes, or ratio-only sources). Specimen shape and size are reported, never converted: cube, cylinder and prism
strengths sit in the same `fc_MPa` column.

Missing values are NA, not 0. Many sources leave an unused SCM, superplasticiser or coarse aggregate blank; the optional
fill rules in `data/scripts/apply_clean_rules.py` (`load_tests(fill_unreported=True)`) fill these by source-level
conventions, and `flag_rule_*` shows each row they change.

Specific gaps and oddities:

- 5 independent tests are reported with a compressive strength of 0 MPa (4 in the BCC benchmark, Zenodo 22132837; 1 in
  Mendeley 7ns5bvy6ry, also flagged `flag_error`). The loader drops them (`positive_fc=True`).
- In Zenodo 19387776, 17 rows hold text in `specimen_size_mm` that is not a size (sand types such as 普通制砂 and
  干法制砂, and one literature reference); treat these as not reported.

- Mendeley npwgdyy4np: age is missing on all 1,456 rows, although the deposit describes 28-day strengths (lost when the
  table was mapped).
- Mendeley 7chtgrwkv3: water is missing on all 534 rows, and the SCM type and amount are unknown (`flag_scm_unknown`,
  1,349 rows over three deposits).
- Kassel DoE deposits (DaKS 56.2 and 491): only the varied ingredients are given; cement and water of the base recipe are
  not reported (`flag_base_recipe_unreported`, 390 rows).
- RILEM TC 306-CFR (Zenodo 22641358): the source gives total binder and w/b; `water` is NA and can be derived
  (`flag_water_derived_from_wb`, 796 rows; `data/scripts/water_from_wb.py`).
- Plant batches of Zenodo 23438204: `other_scm` is an unspecified addition (`flag_scm_type_unknown`, 181 rows).

## 7. Modelling cautions (flagged, values untouched)

- `flag_geo_water_is_extra` (328 rows, Mendeley 7ns5bvy6ry geopolymers): `water` is probably extra water only, or
  recorded as 0. More generally, geopolymer sources differ on what `water` holds: some give the total water including
  the water of the activator solution, others only the water added on top. Only the rows above are identified; for the
  other geopolymer rows read `water` together with `activator` (section 10).
- `flag_naoh_molarity_implausible` (84 rows): NaOH molarity above saturation; concentration or mass is mis-recorded.
- `flag_water_reducer_not_in_sp` (309 rows, Zenodo 8150177): a water reducer is reported but not included in `sp`.
- `flag_scm_percent_only` (386 rows, Mendeley n7fmt6kz2v): replacement given only in %.

## 8. Not in this release

- Four deposits are lineage-only (`map_only`, 1,291 rows): their values are withheld. One of them (Zenodo 21708174) was
  open when obtained and has since been restricted by its authors.
- One earlier source, Mendeley 5wkxzmzwnz v2, is absent: its original files were never obtained, so it is listed in
  `deposits.csv` as `removed_from_scope` with no rows.
- The four summary-statistics rows (AVE, STD, MIN, MAX) of the compressive-strength sheet of Mendeley b5s8ywwgwr are not
  tests and were removed (correction B1).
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
deposits; 207 of them from Mendeley vcnngh2nch, 70 from Mendeley czb7ww5pkz). These are mixes that no aggregate can
explain. They are not proof of an error: the values are released as the source reports them. The rules went through
three versions, each checked against the original files on a new sample (`validation/plausibility/`). In the third
round, 0 of 73 judgeable marked tests were real mixes (Clopper–Pearson 95 % 0–4.9 %), within the 5 % fixed beforehand
for a default filter; 7 packing tests could not be judged, and counting them as real mixes gives 7 of 80 (8.8 %,
3.6–17.2 %). To keep the marked tests:

```python
tests = cb.load_tests(drop_flags=[f for f in cb.DEFAULT_DROP_FLAGS
                                   if f not in ("flag_volume_impossible", "flag_aggregate_packing")])
```

- A row whose fine and coarse aggregate are both empty is an incomplete mix: rules (c) and (d) do not check it. Version 2
  of the rules read such `mortar` and `UHPC` rows as pastes; version 3 does not, which removed the mark from 324 rows:
  28 of Mendeley 2myr3k8n4g (aggregate in `notes`, correction A1), 30 of Mendeley 7wk5nd9jz8 (aggregate named, amount not
  given) and the 266 rows of the cement-paste file of Mendeley vcnngh2nch. The vcnn rows fill 0.17–0.45 m³ without
  aggregate; the second validation round judged four of them impossible. Whether the file gives a paste in other units
  or a mortar whose sand it leaves out cannot be told from the deposit (`raw_file` ending in `CNFs_cement_paste_excel.xlsx`).
- `flag_agg_density_atypical` cannot tell an unusual aggregate from an error: in the second round, 5 of 13 judgeable
  tests were real mixes (heavyweight aggregate, lightweight coarse aggregate, total water that includes the aggregate's
  absorbed water) and 8 were errors.
- `flag_aggregate_packing` marks mostly lean mortars of SustainableConcrete (39 tests, material source 0) and Mendeley
  2myr3k8n4g (5 tests) with 2,001–2,357 kg/m³ of sand: their volume closes, but one sand fraction would fill 0.76–0.89 of
  the volume. Above 0.80 this is beyond the packing of a sand; between 0.75 and 0.80 it depends on a grading the sources
  do not give. Rounds 2 and 3 checked 40 of the 46 tests: 19 beyond packing, 21 in the range that cannot be judged, none
  shown to be a real mix.
- Blind spots: about 30 % of the rows have an incomplete mix and can only be checked for overfilling; errors that hardly
  change the volume (a wrong w/b, a mistyped binder) are not caught; there is no aggregate type in the data.

## 10. Column meaning that differs by source

**Corrected in 1.0.0.** Ten confirmed problems, each with its evidence in `build/corrections_rules.csv` and the cell-level
changes in `build/corrections.csv`; every corrected row carries a sentence in `notes` ("Corrected in 1.0.0: …").

| Id | Deposit | Rows | Problem and correction |
|---|---|---|---|
| A1 | Mendeley 2myr3k8n4g | 28 | the source column "blast furnace slag" is an aggregate (the source's own W/B never includes it); removed from `slag`, `coarse_agg` / `fine_agg` left empty (size fraction not stated), value in `notes`, `wb` recomputed; the optional fill rule leaves `coarse_agg` empty on these rows (no `flag_rule_coarse_na0`) |
| A2 | Mendeley 7wk5nd9jz8 | 21 | `wb` had been computed without cement (not reported); `wb` empty, the source's water_to_binder in `wb_reported` |
| S1 | Mendeley czb7ww5pkz v2 | 60 | copper slag used as a sand replacement ("Type of Slag", slag + sand = 850 kg/m³) moved from `slag` to `fine_agg` |
| S2 | Mendeley czb7ww5pkz v2 | 2 | steel slag replacing all of the sand, moved from `slag` to `fine_agg` |
| S3 | Mendeley czb7ww5pkz v2 | 29 | glass used as a sand replacement (source column "Glass powder") moved from `other_scm` to `fine_agg` |
| S4 | Mendeley czb7ww5pkz v2 | 122 | aggregates entered in the source column "Filler" (manufactured sand, glass sand, recycled fine aggregate, glass cullet, steel slag aggregate) moved from `inert_filler` to `fine_agg` |
| W1 | Mendeley 7wk5nd9jz8 | 3 | a `fly_ash` value that the source's own note calls fine aggregate, moved to `fine_agg` |
| W2 | Mendeley 7wk5nd9jz8 | 10 | sand replacements recorded as `other_scm` (WTSP, MSWIBA, gold tailings sand) moved to `fine_agg` |
| W3 | Mendeley 7wk5nd9jz8 | 1 | clay lightweight aggregate recorded as `other_scm`: removed, value in `notes` (size fraction not stated); the optional fill rule leaves `coarse_agg` empty |
| B1 | Mendeley b5s8ywwgwr | 4 removed | summary-statistics rows (AVE, STD, MIN, MAX) |

The corrections change no cluster: rows that only differed by the amount moved stay separate tests. They were found by
three checks: the source's own w/b against `wb`, replacement series (X + sand constant within a series), and type labels
next to binder columns.

**Not decided, values unchanged.**

| Deposit | Rows | What is unclear | Why it is not corrected |
|---|---|---|---|
| Mendeley czb7ww5pkz v2 | 120 (50 source rows) | natural pozzolan, pumicite, cement kiln dust, recycled brick or fine powder and recycled fly ash entered in the column "Filler" are in `inert_filler` (not binder), though several series use them to replace cement | whether these powders count as binder is a convention; moving them would change `wb` |
| Mendeley czb7ww5pkz v2 | 34 (19 source rows) | steel slag powder replacing cement is in `slag` | the role (binder) is right; only the material differs from blast-furnace slag |
| Mendeley czb7ww5pkz v2 | 6 | Mix-IDs PSS…RMS / PSS…RSAND name a sand replacement by steel slag, but sand does not decrease | names and numbers disagree |
| Mendeley czb7ww5pkz v2 | 195 (85 source rows) | glass replacing cement and sand at once (C–WGF+S, UHPGC series), all in `other_scm` | the split between cement and sand replacement is not in the source |
| Mendeley czb7ww5pkz v2 | 65 (31 source rows) | iron or gold tailings in the column "Filler" | used as powder in some series and as sand in others |
| Mendeley 7wk5nd9jz8 | 12 | vitrified clay in `other_scm` that includes a 950 µm (sand-sized) fraction | the source counts it as binder and flags the coarse fraction itself |
| Mendeley 7wk5nd9jz8 | 0 | SBR latex recorded as `other_scm` | none of these source rows has a strength, so none is released |
| Mendeley dd62d5hyzr v2 | 626 | the deposit's columns are unnamed numbers; the mapping was inferred from version 3 of the deposit and duplicates some columns (fine aggregate = quartz filler, silica fume = `other_scm` on 5 rows marked `flag_volume_impossible`) | the inference cannot be checked against named columns |

**Units not stated by the source.** Mendeley 2myr3k8n4g (198 rows) and the 208 mortar rows of Zenodo 19387776 give
masses without units; they are released as kg/m³ like the rest of each deposit, and several are marked by the
plausibility flags. Mendeley vcnngh2nch states kg/m³ in all three files, but in its mortar file 207 of 233 rows fill
0.12–0.18 m³ (marked `flag_volume_impossible`), and its cement-paste file (266 rows, no aggregate columns) fills
0.17–0.45 m³; the paste rows count as incomplete and are not marked (section 9).

**Errors in the sources seen in the plausibility checks** (values as reported; the rows are marked
`flag_volume_impossible` and dropped by `load_tests()` unless stated otherwise; `validation/plausibility/round3_sample.csv`
has the evidence):

| Deposit | Rows | What the source shows |
|---|---|---|
| Mendeley 7wk5nd9jz8 | 15 (9 marked) | the same quartz sand listed both as quartz powder (`inert_filler`) and as fine aggregate (`fine_agg` = `inert_filler`), e.g. UHPC-00619 to UHPC-00623 and UHPC-01585 (`sub_source`) |
| Mendeley 7wk5nd9jz8 | 3 | UHPC-01410: 465 kg/m³ of water with 600 kg/m³ of cement |
| Mendeley czb7ww5pkz v2 | 10 | mixes whose cement, SCMs and water alone exceed 1 m³, with no aggregate |
| Mendeley czb7ww5pkz v2 | 60 | binder, water and superplasticiser leave 0.07–0.35 m³ for 556–1,994 kg of aggregate; the rows checked show amounts converted from ratios by the compiler (fractional masses such as 926.47) |
| Mendeley vcnngh2nch | 207 | mortar file in kg/m³ by its header, but the masses fill 0.12–0.18 m³ (see units below) |
| Mendeley 2myr3k8n4g | 2 | paste rows (both aggregates 0) without units, filling 0.34 m³ as kg/m³ |

**Ratios.** `wb` is computed with one definition for all sources (`docs/SCHEMA.md`); `wb_reported` is the source's own
ratio, whose definition varies: w/c instead of w/b (Zenodo 15473351, Zenodo 19387776), water / powder with fillers
(Zenodo 23397622), limestone or quartz powder left out of the binder (Mendeley 7wk5nd9jz8), "other filler" counted as
binder (Zenodo 8150177), effective water with total water in `water` (Mendeley wc898ff5pj, Mendeley 2pxdbh6vx7). The
comparison, one row per original table, is `validation/wb_consistency/`: on 13,758 rows of 22 tables, 82.7 % agree to
the rounding of the source's ratio; the source's own definition reproduces 95.7 % of the 4,577 rows of the 5 tables with
a different definition; in 7 tables (3,962 rows) 90 % agree and in the rest the source's own masses do not give its own
ratio.

**What the checks could not reach.** The check against the source's own w/b covers 13,758 of the 63,469 rows with a
computable w/b (17 of the 57 deposits that have them); most sources report no ratio. The series check needs a source that varies one
constituent at a time; it does not resolve large compilations without series structure, where constant sums also occur
by chance. Mapping errors in those sources are only found through type labels or notes.

## 11. Compatibility columns, identifiers and language

- `flag_parse_dup`, `flag_derived_aggregate` and `flag_age_label_unverified` are False on every row; they are kept for
  compatibility with earlier versions.
- The metadata tables are in English. Values copied from sources keep the source's language: author names, original
  file names, and some sub-source labels (e.g. Chinese publication titles in Mendeley b5s8ywwgwr). The column reference is
  in English ([docs/SCHEMA.md](docs/SCHEMA.md)) and Chinese ([docs/SCHEMA_zh.md](docs/SCHEMA_zh.md)).
- `record_id`, `dataset_origin` and the ids built from them (`source_node`, `node:…` in `paper_level_source`, dataset ids
  in `dataset_copy_lookup.csv`) are opaque identifiers; some contain names of earlier internal build layers (`V3`,
  `V4-…`), kept so that ids stay stable.
- `data/legacy_columns.parquet` holds working columns of an earlier internal library version, kept for traceability; they
  are superseded by the lineage and flag columns and are not maintained.
