# Notes by deposit

Facts about single deposits of release 1.0.1 that a user may need: which flag or correction concerns their rows, how
many rows, and what was seen in the released values or in the original files. Values are released as each source
reports them, apart from the corrections of 1.0.0 listed here. What each flag marks and how to filter on it is in
[KNOWN_ISSUES.md](KNOWN_ISSUES.md); column definitions are in [SCHEMA.md](SCHEMA.md). Deposits are named by their
`deposit_id`, so `rows[rows.deposit_id.eq("<deposit_id>")]` selects their rows.

## `DAKS_56.2` and `DAKS_491` (University of Kassel, design-of-experiments deposits)

- `flag_base_recipe_unreported` (390 rows): only the varied ingredients are given (sand, filler, superplasticiser and
  graphite per batch); cement and water of the base recipe are not reported.

## `GITHUB_facebookresearch_SustainableConcrete_31843c460e2e` (SustainableConcrete)

- `flag_aggregate_packing`: 39 tests, lean mortars (material source 0); see
  [lean mortars marked for packing](#lean-mortars-marked-flag_aggregate_packing).

## `MENDELEY_2myr3k8n4g_v1`

- Correction A1 (28 rows): the source column "blast furnace slag" is an aggregate (the source's own W/B never includes
  it). Removed from `slag`; `coarse_agg` / `fine_agg` left empty (size fraction not stated); value in `notes`; `wb`
  recomputed. The optional fill rule leaves `coarse_agg` empty on these rows (no `flag_rule_coarse_na0`).
- Version 3 of the plausibility rules no longer marks these 28 rows with `flag_volume_impossible` (aggregate in `notes`).
- Units: the deposit gives masses without units (198 rows); they are released as kg/m³, and several are marked by the
  plausibility flags.
- Seen in the plausibility checks: 2 paste rows (both aggregates 0) without units fill 0.34 m³ when read as kg/m³
  (marked `flag_volume_impossible`).
- `flag_aggregate_packing`: 5 tests; see [lean mortars marked for packing](#lean-mortars-marked-flag_aggregate_packing).

## `MENDELEY_2pxdbh6vx7_v1` and `MENDELEY_wc898ff5pj_v2`

- `wb_reported` uses effective water, while `water` holds total water.

## `MENDELEY_5wkxzmzwnz_v2`

- Not in this release: its original files were never obtained. It is listed in `deposits.csv` as `removed_from_scope`
  with no rows.

## `MENDELEY_7chtgrwkv3_v2`

- `water` is empty on all 534 rows.
- `flag_scm_unknown`: the SCM type and amount are not given. The flag marks 1,349 rows over three deposits: this one,
  `MENDELEY_n6g74dcgvm_v1` and `MENDELEY_545xsxk8h7_v1`.

## `MENDELEY_7ns5bvy6ry_v1` (geopolymers)

- `flag_geo_water_is_extra` (328 rows): `water` is probably the extra water only, or recorded as 0.
- 1 independent test is reported with a compressive strength of 0 MPa; it also carries `flag_error`.

## `MENDELEY_7wk5nd9jz8_v1` (UHPC mix-design database)

Corrected in 1.0.0:

- A2 (21 rows): `wb` had been computed without cement (not reported); `wb` is empty, the source's water_to_binder is in
  `wb_reported`.
- W1 (3 rows): a `fly_ash` value that the source's own note calls fine aggregate, moved to `fine_agg`.
- W2 (10 rows): sand replacements recorded as `other_scm` (WTSP, MSWIBA, gold tailings sand) moved to `fine_agg`.
- W3 (1 row): clay lightweight aggregate recorded as `other_scm`: removed, value in `notes` (size fraction not stated);
  the optional fill rule leaves `coarse_agg` empty.

Not decided, values unchanged:

- 12 rows: vitrified clay in `other_scm` that includes a 950 µm (sand-sized) fraction. The source counts it as binder and
  flags the coarse fraction itself.
- 0 rows: SBR latex recorded as `other_scm`; none of these source rows has a strength, so none is released.

Other notes:

- Version 3 of the plausibility rules no longer marks 30 rows with `flag_volume_impossible` (aggregate named, amount not
  given).
- Seen in the plausibility checks: in 15 rows (9 of them marked `flag_volume_impossible`) the same quartz sand is listed
  both as quartz powder (`inert_filler`) and as fine aggregate (`fine_agg` = `inert_filler`), e.g. UHPC-00619 to
  UHPC-00623 and UHPC-01585 (`sub_source`); 3 rows of UHPC-01410 have 465 kg/m³ of water with 600 kg/m³ of cement.
- `wb_reported` leaves limestone or quartz powder out of the binder.

## `MENDELEY_85r7bh4zsz_v1` and `MENDELEY_98583gp5hp_v1`

- The two deposits contain the same 810 rows: the 810 rows of Table S2 of Marani et al. 2020; see
  [compilations that trace back to one table](#compilations-that-trace-back-to-table-s2-of-marani-et-al-2020).
- `flag_unsplit_compilation`: 810 rows each.

## `MENDELEY_b5s8ywwgwr_v1`

- Correction B1: the four summary-statistics rows (AVE, STD, MIN, MAX) of the compressive-strength sheet are not tests
  and were removed.
- Some `sub_source` labels are Chinese publication titles, as in the source.

## `MENDELEY_c8g7smdgzs_v1` ("Fly ash concrete")

- 469 of its 471 rows are identical to rows of the UCI dataset (`UCI_165`).

## `MENDELEY_czb7ww5pkz_v2` (global UHPC mix-design dataset)

Corrected in 1.0.0:

- S1 (60 rows): copper slag used as a sand replacement ("Type of Slag", slag + sand = 850 kg/m³) moved from `slag` to
  `fine_agg`.
- S2 (2 rows): steel slag replacing all of the sand, moved from `slag` to `fine_agg`.
- S3 (29 rows): glass used as a sand replacement (source column "Glass powder") moved from `other_scm` to `fine_agg`.
- S4 (122 rows): aggregates entered in the source column "Filler" (manufactured sand, glass sand, recycled fine
  aggregate, glass cullet, steel slag aggregate) moved from `inert_filler` to `fine_agg`.

Not decided, values unchanged:

| Rows | What is unclear | Why it is not corrected |
|---|---|---|
| 120 (50 source rows) | natural pozzolan, pumicite, cement kiln dust, recycled brick or fine powder and recycled fly ash entered in the column "Filler" are in `inert_filler` (not binder), though several series use them to replace cement | whether these powders count as binder is a convention; moving them would change `wb` |
| 34 (19 source rows) | steel slag powder replacing cement is in `slag` | the role (binder) is right; only the material differs from blast-furnace slag |
| 6 | Mix-IDs PSS…RMS / PSS…RSAND name a sand replacement by steel slag, but sand does not decrease | names and numbers disagree |
| 195 (85 source rows) | glass replacing cement and sand at once (C–WGF+S, UHPGC series), all in `other_scm` | the split between cement and sand replacement is not in the source |
| 65 (31 source rows) | iron or gold tailings in the column "Filler" | used as powder in some series and as sand in others |

Other notes:

- 70 of the 445 tests that `load_tests()` drops for `flag_volume_impossible` or `flag_aggregate_packing` are from this
  deposit.
- Seen in the plausibility checks: 10 rows are mixes whose cement, SCMs and water alone exceed 1 m³, with no aggregate;
  in 60 rows, binder, water and superplasticiser leave 0.07–0.35 m³ for 556–1,994 kg of aggregate, and the rows checked
  carry amounts converted from ratios by the compiler (fractional masses such as 926.47).

## `MENDELEY_dd62d5hyzr_v2`

- Not decided, values unchanged (626 rows): the deposit's columns are unnamed numbers. The mapping was inferred from
  version 3 of the deposit and duplicates some columns (fine aggregate = quartz filler, silica fume = `other_scm` on 5
  rows marked `flag_volume_impossible`); the inference cannot be checked against named columns.

## `MENDELEY_gz6xh68z3x_v2` (ultra-low-carbon concrete)

- `flag_replicate_stats_inconsistent` on 930 of its 1,370 rows: in 68 % of the mix × age blocks, the five specimen
  strengths S1–S5 form an exact arithmetic progression (e.g. 33.86, 34.99, 36.12, 37.25, 38.38 MPa). See also
  [replicate statistics](#replicate-statistics).

## `MENDELEY_n7fmt6kz2v_v1`

- `flag_scm_percent_only` (386 rows): the replacement is given only in %, so the SCM columns cannot be read as 0.

## `MENDELEY_npwgdyy4np_v2`

- `age_d` is empty on all 1,456 rows, although the deposit describes 28-day strengths (the age was lost when the table
  was mapped).
- 44 rows that equal 0.85 × a value of the BCC database stay separate tests: the BCC cluster they would join already
  holds another row of the same dataset, and a cluster admits one row per dataset.

## `MENDELEY_vcnngh2nch_v1` (cellulose-nanofibre cement composites)

- 207 of the 445 tests that `load_tests()` drops for `flag_volume_impossible` or `flag_aggregate_packing` are from this
  deposit.
- The deposit states kg/m³ in all three files. In its mortar file, 207 of 233 rows fill 0.12–0.18 m³ (marked
  `flag_volume_impossible`).
- Its cement-paste file (266 rows, no aggregate columns; `raw_file` ending in `CNFs_cement_paste_excel.xlsx`) fills
  0.17–0.45 m³ without aggregate. Version 3 of the plausibility rules counts these rows as incomplete and does not mark
  them; the second validation round had judged four of them impossible. Whether the file gives a paste in other units
  or a mortar whose sand it leaves out cannot be told from the deposit.

## `ZENODO_10553470` (ConcreteXAI)

- `flag_replicate_stats_inconsistent` on all 4,420 rows. Replicates of one mix at one age vary with a median
  coefficient of variation of 1.6 %; the last digits of the four-decimal strengths are not uniform (χ² p = 5×10⁻⁵).
  See also [replicate statistics](#replicate-statistics).
- The build's reference subset of independent tests ([SCHEMA.md](SCHEMA.md#records-flags)) leaves out these 4,420 rows,
  not the 930 flagged rows of `MENDELEY_gz6xh68z3x_v2`.

## `ZENODO_15473351`

- `flag_unsplit_compilation` (918 rows). It contains the fc ≥ 100 MPa subset of Table S2 of Marani et al. 2020 plus 287
  rows of unknown origin.
- `wb_reported` is w/c, not w/b.

## `ZENODO_18080351` (BCC database)

- 70 of the 104 rows marked `flag_error` (rows marked as erroneous in an earlier version of this collection) are from this
  deposit.

## `ZENODO_19387776`

- `flag_unsplit_compilation` (5,172 rows).
- 17 rows hold text in `specimen_size_mm` that is not a size (sand types such as 普通制砂 and 干法制砂, and one
  literature reference); treat these as not reported.
- Its 208 mortar rows give masses without units; they are released as kg/m³ like the rest of the deposit, and several
  are marked by the plausibility flags.
- `wb_reported` is w/c, not w/b.

## `ZENODO_21051633`

- `flag_unsplit_compilation` (550 rows). It contains a subset of 155 rows of Table S2 of Marani et al. 2020 plus 395 rows
  of unknown origin.

## `ZENODO_21708174`

- Lineage-only (`map_only`): open when obtained, since restricted by its authors.

## `ZENODO_22132837` (BCC benchmark)

- 4 independent tests are reported with a compressive strength of 0 MPa; `load_tests()` drops them (`positive_fc=True`).

## `ZENODO_22641358` (RILEM TC 306-CFR)

- `flag_water_derived_from_wb` (796 rows): the source gives total binder and w/b; `water` is NA and can be derived
  (`data/scripts/water_from_wb.py`).

## `ZENODO_23397622` (self-compacting concrete compilation)

- `wb_reported` is water / powder, fillers included.
- 2 clusters join it with `ZENODO_23438204`; see [two questionable clusters](#two-questionable-clusters).

## `ZENODO_23438204` (plant batches)

- `flag_scm_type_unknown` (181 rows): `other_scm` is an unspecified addition.
- Its plants are anonymised; their source ids are used as paper-level ids.
- 2 clusters join it with `ZENODO_23397622`; see [two questionable clusters](#two-questionable-clusters).
- One of the comparison sources in [replicate statistics](#replicate-statistics).

## `ZENODO_4620872`

- `flag_augmented` on 300 of its 600 rows: rows 51–100 of each strength grade equal rows 1–50 multiplied by factors
  between 0.95 and 1.05.

## `ZENODO_8150177`

- `flag_water_reducer_not_in_sp` (309 rows): a water reducer is reported but not included in `sp`.
- `wb_reported` counts "other filler" as binder.

## Notes that concern several deposits

### Replicate statistics

`validation/replicate_statistics/` holds, for `ZENODO_10553470`, `MENDELEY_gz6xh68z3x_v2` and three specimen-level
comparison sources (field cubes, `MENDELEY_9jds3s6bp6_v1`; an interlaboratory 3D-printing study, `ZENODO_12200570`;
plant batches, `ZENODO_23438204`), the last-digit distribution of the strengths and the median within-group coefficient
of variation (same mix and age). The median within-group coefficient of variation is 1.6 % in `ZENODO_10553470` and
3.6 % in `MENDELEY_gz6xh68z3x_v2`, against 5.9 %, 18.4 % and 29.8 % in the plant batches, the interlaboratory study and
the field cubes.

### Compilations that trace back to Table S2 of Marani et al. 2020

Four of the five unsplit compilations trace back to Table S2 of Marani et al. 2020 (Materials 13:4757):
`MENDELEY_85r7bh4zsz_v1` and `MENDELEY_98583gp5hp_v1` are the 810 rows of that table; `ZENODO_15473351` contains its
fc ≥ 100 MPa subset plus 287 rows of unknown origin; `ZENODO_21051633` a subset of 155 rows plus 395 rows of unknown
origin. `upstream_ref`, `upstream_row_id` and `upstream_block` align each row with the S2 table.

### Lean mortars marked `flag_aggregate_packing`

`flag_aggregate_packing` marks mostly lean mortars of SustainableConcrete (39 tests, material source 0) and
`MENDELEY_2myr3k8n4g_v1` (5 tests) with 2,001–2,357 kg/m³ of sand: their volume closes, but one sand fraction would fill
0.76–0.89 of the volume.

### Two questionable clusters

One known questionable case of the matching: 2 clusters join plant batches of `ZENODO_23438204` with the self-compacting concrete compilation `ZENODO_23397622` on
integer mixes (400 kg cement / 180 kg water, 7 d) without SCMs on either side.
