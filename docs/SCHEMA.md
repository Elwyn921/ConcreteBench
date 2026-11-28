# Column reference

Reference for every column of the files in `data/` (release 1.0.0). This English version is authoritative; a Chinese
version is in [SCHEMA_zh.md](SCHEMA_zh.md). Every column of `records_*` is listed here (a test checks it).

**One row = one reported strength value**: one mix × one age × one reported compressive strength. For specimen- or
batch-level sources, one row is one specimen or one batch.

**Values are as reported.** The changes are column mapping and unit conversion (psi → MPa, kg per 15 L batch → kg/m³, …;
each conversion is noted in `notes`), and ten confirmed corrections of mapping errors of the parse, listed with their
evidence in `build/corrections.csv` and `build/corrections_rules.csv` (276 rows with changed values, 4 summary-statistics
rows removed; every corrected row says so in `notes`). Nothing is cleaned or imputed. The optional fill rules are in
`data/scripts/` and are marked row by row by the `flag_rule_*` columns.

**Missing values.** NA = not reported in the source (or withheld, for `map_only` rows). 0 = the source wrote 0. NA is not 0;
the `flag_rule_*` columns show where the optional fill rules would treat NA as 0.

**Scope.** The rows are the public deposits as published, plus 12 article-level sources that have no data deposit and whose
values were transcribed from the article tables (`dataset_origin = paper`). Two kinds of rows made by earlier internal
versions of the library are not included: their transcriptions of public deposits and 28-day median tables (they are not
public records, and the originals they copy are included), and parse duplicates (group means copied onto specimen rows,
files parsed twice). The flags `flag_derived_aggregate`, `flag_age_label_unverified` and `flag_parse_dup` are therefore
False on every row; they are kept for compatibility.

**Identifiers.** The values of `record_id`, `dataset_origin` and the ids built from them (`source_node`,
`paper_level_source` of the form `node:…`, the dataset ids in `dataset_copy_lookup.csv`) are opaque identifiers. Some
contain the names of earlier internal build layers (e.g. `V4-V3-017126`, `V3::UCI_165`); they are kept unchanged so that
ids stay stable, and carry no meaning beyond the definitions below.

## Files

| File | Content |
|---|---|
| `records_core.parquet` / `.csv` | Core tier: rows whose source deposits are CC BY 4.0 or MIT. `license_class` ∈ {`core_ccby`, `map_only`}. `map_only` rows keep identity and lineage columns; all value columns are empty (`values_withheld = True`). |
| `records_ext.parquet` / `.csv` | Extension tier: source deposits under CC BY-NC (`license_class = ext_ccbync`): the BCC database (Zenodo 18080351), its benchmark (Zenodo 22132837) and Mendeley Data 3p2w6ggbd3. |
| `members.csv` | Lineage only, both tiers in one table: every row → observation cluster → representative row → link type → source cluster → paper-level source. |
| `sources.csv` | One row per source node: deposit, licence, row counts, source cluster, rank, known upstream, attribution. |
| `deposits.csv` | One row per deposit (81 with rows, 8 screened but not ingested, 1 removed): URL, licence as stated and tier, acquisition date, MD5 of the original files, licence snapshot reference, attribution. |
| `papers.csv` | One row per row-level paper id: row and cluster counts, source nodes, how the paper was resolved. |
| `bcc_paper_licenses.csv` | Crossref licence of each of the 260 source articles of the BCC rows (extension tier). |
| `dataset_copy_lookup.csv` | One row per dataset: rows, representative rows, rows that copy another dataset, rows copied by others, main upstream datasets, link types, flag counts, copy-family id. No row-level values. |
| `legacy_columns.parquet` | Working columns of an earlier internal library version (tier, lineage role, completeness, earlier flags; strings `'0.0'`/`'1.0'` as they were), joined on `record_id`. NA for rows added later and for `map_only` rows. Kept for traceability only: everything in it is superseded by the lineage and flag columns of `records_*`, and it is not maintained. |
| `scripts/` | `apply_clean_rules.py` (+ `clean_rules.py`, `water_from_wb.py`): apply the optional fill rules to the released values (command line, or its `apply()` function, which `concretebench` uses for `fill_unreported=True`). |

## records: provenance

| Column | Meaning |
|---|---|
| `record_id` | Row id (opaque). `V4-*` rows came in with the earlier library, `V42-*` with the 2026-10-27 additions, `V43-*` with the 2026-10-29 deposits. |
| `deposit_id` | Deposit (repository record) the row was taken from; joins `deposits.csv`. |
| `dataset_origin` | Build layer the row was parsed through (opaque code): `BCC`, `BCC_benchmark`, `paper` (12 article tables without a data deposit), `V3` / `V3_unparsed` (earlier library: tables parsed then / tables parsed later), `DL1027`, `DL1029` (deposits obtained 2026-10-27 / 2026-10-29). |
| `source_id` | Source id within the layer: DOI for BCC; article DOI for `dataset_origin = paper`; otherwise the deposit name. |
| `legacy_source_id` | Only for the 12 `paper` sources: their name in an earlier internal library version (opaque; the same name is part of their `record_id`). |
| `sub_source` | Sub-source inside a compilation, as given by the source (reference label, paper, mix code, …). For the 12 `paper` sources: the mix label of the article table. |
| `raw_file`, `raw_sheet`, `raw_row` | Original file as `<deposit or source>/<path inside the deposit>` (the last component is the original file name; `<archive>::<path>` for files inside a zip), sheet, and 0-based data row in that file. Empty for the 12 `paper` sources (values transcribed from the article) and for `map_only` rows. For BCC, `raw_row` is the row of the BCC csv (checked for all 8,979 rows). For `V3` rows the position is in `library_table_file` / `library_row`. |
| `raw_row_key` | For rows without a row number: the source's own row id (for the `paper` sources, the mix label). |
| `library_table_file`, `library_table_id`, `library_row` | `V3` rows: file, table id and row of the table the earlier library extracted from the deposit file. |
| `row_source_id`, `row_source_kind` | Row-level source given by the deposit, and its kind (`doi`, `ref`, `station`, `lab`, `none`). |
| `build_part` | Acquisition batch: `earlier_library` (earlier library collection), `earlier_library_parsed_later` (its files parsed on 2026-10-27), `download_2026-10-27`, `download_2026-10-29`. |

## records: values (components kg/m³, strength MPa, age days)

| Column | Meaning |
|---|---|
| `cement`, `slag`, `fly_ash`, `silica_fume`, `limestone`, `calcined_clay`, `other_scm`, `water`, `sp`, `coarse_agg`, `fine_agg`, `inert_filler`, `activator` | Mix components in kg/m³. `activator` = NaOH + Na₂SiO₃ solution; `inert_filler` = quartz powder and other fillers not counted as binder; `sp` = superplasticiser. |
| `wb` | water / (cement + slag + fly_ash + silica_fume + limestone + calcined_clay + other_scm), computed from the released kg/m³ columns. This is the database's own definition: `water` as released, limestone powder and every `other_scm` counted as binder, `inert_filler` not. Sources define their ratios differently (see below), so `wb` can differ from the ratio a source reports. Filled on rows of the earlier library and of the 2026-10-27 additions that report water and a binder, except geopolymers; empty for geopolymers, for the 2026-10-29 deposits (compute it with the same formula if needed) and for 21 rows of Mendeley 7wk5nd9jz8 where cement is not reported (binder incomplete). |
| `wb_reported` | The water ratio as the source reports it (string, as reported). Its definition follows the source: some report w/c, some water / powder (fillers included), some exclude limestone or quartz powder from the binder, some use effective (free) water while `water` is total water. Filled for sources that give a ratio column and for the rows corrected in 1.0.0 where the source gives one. |
| `scm_reported_zero` | Earlier-library column: all SCM columns are 0 and the source states it (NA = unknown). |
| `age_d`, `fc_MPa`, `fc_unit_src` | Age (days), compressive strength (MPa), unit in the source (psi values converted). |
| `specimen_shape`, `specimen_size_mm`, `aspect_ratio`, `specimen_note` | Specimen as reported. No shape or size conversion is applied. |
| `curing_T`, `curing_RH`, `curing_regime` | Curing temperature, relative humidity, regime (free text as reported). |
| `material_family`, `material_subfamily` | `normal`, `HPC`, `UHPC`, `geopolymer`, `recycled`, `fiber`, `mortar`, `foam`, `other`; subfamily e.g. `SCC`, `3DP`, `pavement`. |
| `country`, `design_grade`, `cement_type`, `cement_brand`, `cement_fc3d`, `cement_fc28d`, `slump_mm`, `cast_date`, `batch_id` | Context, where the source gives it. |
| `notes`, `lineage_note` | Build notes: unit conversions, original values of fields that were not mapped, notes on known copies, and for corrected rows a sentence starting "Corrected in 1.0.0" with what was moved. |

**Water and ratios across sources.** `water` is the water column of the source. In most sources it is the total mixing
water; in recycled-aggregate compilations it can include the water absorbed by the aggregate while the reported w/b uses
effective water (Mendeley wc898ff5pj); in plant records it can be effective (SSD) water (Zenodo 23438204, noted in
`notes`). For geopolymers, some sources give the total water including the water of the activator solution, others only
the extra water added; `flag_geo_water_is_extra` marks the rows of Mendeley 7ns5bvy6ry where `water` is probably extra
water only (or 0), and the plausibility marks below read every geopolymer row leniently (up to 0.7 × `activator` may be
counted twice). `wb` was compared with the ratio reported by the source on 13,758 rows of 22 tables in 17 deposits
(`validation/wb_consistency/`): 82.7 % agree to the rounding of the source's ratio. The rest come from a different
definition in the source (w/c, water / powder, a different binder: 5 tables, 4,577 rows; the source's own definition
reproduces 95.7 % of them), from effective against total water (2 tables, 1,092 rows), and from rows where the source's
own masses do not give its own ratio (7 tables, 3,962 rows, of which 90 % agree).

## records: plausibility marks

Computed from the released values by `concretebench/plausibility.py` (the same code in the build, the loader package and the
tests). `load_tests` drops the tests marked `flag_volume_impossible` or `flag_aggregate_packing` by default: these are
mixes that no aggregate can explain, not proven errors. `flag_agg_density_atypical` and `flag_wb_atypical` are hints and
are kept. The three versions of the rules and their validation against the original files: `validation/plausibility/`.

Absolute volume: the constituents of 1 m³ plus air fill 1 m³. For the non-aggregate columns, V = Σ m / (1000 · SG) with
NA counted 0, using the specific gravities below; V_typ uses the typical SG, V_lo the high end (most compact), V_hi the
low end (bulkiest). Geopolymer rows subtract min(`water`, 0.7 · `activator`) / 1000 from V_typ and V_lo.

| Column | low | typical | high |
|---|---|---|---|
| `cement` | 2.85 | 3.15 | 3.20 |
| `slag` | 2.80 | 2.90 | 3.00 |
| `fly_ash` | 1.90 | 2.30 | 2.80 |
| `silica_fume` | 2.10 | 2.20 | 2.40 |
| `limestone` | 2.60 | 2.70 | 2.80 |
| `calcined_clay` | 2.30 | 2.50 | 2.70 |
| `other_scm` | 1.90 | 2.50 | 3.40 |
| `inert_filler` | 2.20 | 2.65 | 3.20 |
| `water` | 1.00 | 1.00 | 1.00 |
| `sp` | 1.00 | 1.10 | 1.40 |
| `activator` | 1.20 | 1.45 | 1.60 |

A mix is *complete* when water (geopolymer: water or activator), a binder (geopolymer: or activator) and the aggregates
its type needs are reported: a paste has fine and coarse aggregate both reported as 0; a mortar has fine aggregate > 0
and coarse 0 (or NA in `mortar` / `UHPC`); a concrete has coarse aggregate > 0 and fine aggregate reported. A row whose
fine and coarse aggregate are both NA is incomplete, whatever its family. *Light* rows are `material_family = foam` or `material_subfamily = EPS_lightweight_block`.

| Column | Meaning |
|---|---|
| `agg_density_implied` | Specific gravity (= density in g/cm³) that the aggregate (`fine_agg` + `coarse_agg`) must have for the mix to fill 1 m³ with 2 % air at the typical SGs: A / (1000 · (0.98 − V_typ)), 3 decimals. Only on complete, non-light mixes with aggregate (and 0.98 − V_typ ≥ 0.05); NA elsewhere. Median 2.694 over 60,455 rows; 91.4 % of them lie in 2.1–3.0. |
| `flag_volume_impossible` | No aggregate of any density explains the reported masses: (a) the non-aggregate constituents alone exceed 1.02 m³ at the highest SGs; (b) with no air and the most compact non-aggregate constituents the aggregate would still need an SG above 5.5 (any row with aggregate, complete or not); (c) complete mix: with 10 % air and the bulkiest non-aggregate constituents the aggregate would need an SG below 0.5; (d) complete paste: less than 0.88 m³ even at the lowest SGs. Dropped by `load_tests` by default. |
| `flag_agg_density_atypical` | `agg_density_implied` outside 2.1–3.0 on a row that is not volume-impossible. Consistent with a lightweight or a heavyweight aggregate, or with an entry error; the database has no aggregate type, so the two cannot be told apart. |
| `flag_aggregate_packing` | `fine_agg` or `coarse_agg` above 2,000 kg/m³ (more of one fraction than a normal aggregate can pack into 1 m³), except when `agg_density_implied` is in (3.0, 5.5] (a heavy aggregate). Dropped by `load_tests` by default. |
| `flag_wb_atypical` | Cement reported, not geopolymer, and `wb` outside 0.10–1.5. Depends on what counts as binder (above). |

Blind spots: the 30.0 % of rows with an incomplete mix can only be checked by (a) and (b); errors that hardly change the
volume (a wrong w/b, a mistyped binder) are not caught; with no aggregate type in the data, a light or heavy aggregate and
an entry error look the same. Strength has no plausibility mark: `fc_MPa ≤ 0` is handled by the loader (`positive_fc`).

## records: lineage

| Column | Meaning |
|---|---|
| `source_node` | Source node = `dataset_origin::source_id`; the BCC benchmark is split by DOI. |
| `obs_cluster` | Observation cluster: all rows that report the same physical test (one test transcribed into several datasets) share one id. Ids are specific to this release. |
| `representative_rank` | Priority inside the cluster; 1 = the row the de-duplication rules chose (primary source > literature extraction > compilation > redistribution). |
| `is_representative` | The first row of the cluster among rows that carry values (`map_only` rows are never representatives). Clusters made only of `map_only` rows have no representative. |
| `is_representative_core` | Representative among core-tier rows only (first `core_ccby` row of the cluster); none if the cluster has no core row. |
| `n_members` | Cluster size (both files). |
| `link_type` | Evidence that joined the row to its cluster: `rep` (rank-1 row), `within_source` (re-issue inside one source), `gp2_sp_ignored` (one source's sheet copies differing only in admixture text), `pointer_dd62_v3_v2` (two versions of one deposit), `strict_exact`, `strict_round` (all components and fc equal, or equal after rounding), `lineage_relaxed` (cement and water equal, fc within 0.1 MPa, inside a corroborated source pair; columns may have been dropped or re-labelled by the copier), `const_ratio` (same mix and age, fc differs by a factor that is constant across ≥ 3 mixes of the source pair, e.g. a ×0.85 cube-to-cylinder conversion), `const_ratio_noage` (as `const_ratio` when one side has no age), `age_imputed_strict` / `age_imputed_relaxed` (one side has no age, otherwise strict / relaxed match). For corrected rows, the amount moved out of a binder or filler column is part of the comparison, so two corrected rows only merge if they moved the same amount. |
| `source_cluster` | Source-level lineage cluster (source nodes that share ≥ 3 observations and ≥ 10 % of the smaller node, or ≥ 100 observations, or ≥ 50 % of a node; single-link union-find). |
| `paper_id`, `paper_link` | The row's own paper-level source and how it was resolved: `compilation_ref_tierA` / `compilation_ref_tierB` (from a compilation's reference list or author–year labels; tier A direct, tier B indirect), `bcc_doi`, `bcc_benchmark_doi`, `paper_level_deposit` (article table), `row_doi`, `anonymised_plant_source` (Zenodo 23438204: anonymised plant `S###`), `compilation_ref_list` (numbered reference list of the compilation). Formats: a DOI; `T:<title>`; `AY:<author|year>`; `<deposit>|<reference>`. |
| `paper_id_cluster` | The cluster's paper: the representative's own paper, else the most frequent paper among members (ties lexicographic). |
| `paper_level_source` | Unit for counting independent sources: `paper:<paper_id_cluster>`, or `node:<source_node of the representative>` when no paper is known. |
| `upstream_ref`, `upstream_row_id`, `upstream_block` | Alignment with Table S2 of Marani et al. 2020 (Materials 13:4757): S2 index of the row (`a;b` for exact duplicates inside S2) and contiguous block number. Filled for Mendeley 85r7bh4zsz and 98583gp5hp, Zenodo 15473351 and 21051633. |
| `license_class` | Licence tier of the row's source deposit: `core_ccby` (CC BY 4.0 or MIT), `ext_ccbync` (CC BY-NC) or `map_only` (values withheld). It is not the licence of this repository, which is CC BY-NC 4.0 throughout (LICENSE.md). |
| `values_withheld` | `map_only` row: value columns are empty. |

## records: flags

All flags are strict booleans, row level, computed on the released values; no value is changed.

| Column | Meaning |
|---|---|
| `flag_no_age` | No age. |
| `flag_no_mix_kg` | No component in kg/m³ (strength-only rows, ratio-only sources). |
| `flag_scm_unknown` | SCMs were used but their amount or type is unknown (Mendeley 7chtgrwkv3, n6g74dcgvm, 545xsxk8h7). |
| `flag_parse_dup` | Parse duplicate of an earlier library version. 0 rows in this release (removed); kept for compatibility. |
| `flag_error` | Known error row from the earlier library version. |
| `flag_age_conflict` | Rejected during de-duplication because it conflicts with another age in its cluster. |
| `flag_derived_aggregate` | Median aggregate row of an earlier library version. 0 rows in this release; kept for compatibility. |
| `flag_augmented` | Zenodo 4620872: rows 51–100 of each grade = rows 1–50 × 0.95–1.05. |
| `flag_replicate_stats_inconsistent` | Replicate statistics unlike laboratory replicates: ConcreteXAI (Zenodo 10553470, median within-group CV 1.6 %); blocks of Mendeley gz6xh68z3x where the five specimen values S1–S5 form an exact arithmetic progression. |
| `flag_unsplit_compilation` | Multi-paper compilation without row-level papers: Mendeley 85r7bh4zsz, 98583gp5hp, Zenodo 15473351, 21051633 (Marani lineage) and Zenodo 19387776. |
| `flag_age_label_unverified` | Age 28 taken from a dataset label rather than the source. 0 rows in this release; kept for compatibility. |
| `flag_geo_water_is_extra` | Mendeley 7ns5bvy6ry geopolymer rows whose `water` is probably extra water only, or recorded as 0 (modelling caution; values untouched). |
| `flag_naoh_molarity_implausible` | NaOH molarity above saturation (> 19.1 M at 20 °C): concentration or mass mis-recorded. |
| `flag_water_reducer_not_in_sp` | Zenodo 8150177: a water reducer > 0 exists but is not included in `sp`. |
| `flag_scm_percent_only` | Mendeley n7fmt6kz2v: replacement given only as %; SCM columns cannot be read as 0. |
| `flag_rule_scm_na0` | Fill rule 2 would set this row's SCM NA to 0. |
| `flag_rule_mk_to_cc` | Fill rule 2a: Zenodo 8150177 `other_scm` (metakaolin) moved to `calcined_clay`. |
| `flag_rule_coarse_na0` | Fill rule 3: `coarse_agg` NA → 0 for mortar / UHPC / SIFCON rows. |
| `flag_rule_sp_na0` | Fill rule 3: `sp` NA → 0 (source-level decision). |
| `flag_rule_sp_from_admixture_text` | Fill rule 1: admixture text of Mendeley gp2nvxn6zg converted to `sp` kg/m³. |
| `flag_base_recipe_unreported` | Kassel DoE deposits (DaKS 56.2, 491): only sand / filler / SP / graphite per batch are given; the base recipe (cement, water) is not reported. |
| `flag_scm_type_unknown` | Zenodo 23438204 plant batches: `other_scm` is an unspecified addition (filler, fly ash or silica fume). |
| `flag_water_derived_from_wb` | Zenodo 22641358 (RILEM TC 306-CFR): the source gives total binder (in `notes`, `binder_total_kg_m3=`) and w/b; `water` is NA in the release and `scripts/water_from_wb.py` derives it as w/b × binder. |
| `flag_depositor_excluded` | Zenodo 23432580: rows the depositor excluded from their own analysis. |

The plausibility flags (`flag_volume_impossible`, `flag_agg_density_atypical`, `flag_aggregate_packing`,
`flag_wb_atypical`) are described in their own section above.

The build's reference subset of independent tests (used for the counts in `build/counts.py`) is the set of representative
rows on which `flag_replicate_stats_inconsistent` (ConcreteXAI rows only), `flag_augmented`, `flag_derived_aggregate`,
`flag_parse_dup`, `flag_error`, `flag_age_conflict`, `flag_no_age`, `flag_no_mix_kg` and `flag_scm_unknown` are all False.

## members.csv

`record_id`, `license_class`, `deposit_id`, `source_node`, `obs_cluster`, `representative_record_id` (the cluster's
`is_representative` row), `representative_rank`, `is_representative`, `is_representative_core`, `link_type`,
`source_cluster`, `paper_id`, `paper_id_cluster`, `paper_level_source`: as above.

## sources.csv

`source_node`, `dataset_origin`, `source_id`, `deposit_id`, `license_class`, `rows_raw`, `rows_representative`,
`source_cluster` (mode), `material_family` (mode), `rows_with_paper_id`, `n_papers`, `flag_unsplit_compilation`,
`legacy_source_id`, `origin_type` (study / compilation, as recorded by the earlier library), `source_rank` (1 primary,
2 literature extraction, 3 compilation, 4 redistribution, 5 derived), `rank_reason`, `upstream` (known upstream, e.g.
Marani 2020, Torres 2023, Safhi, UCI), `attribution_text`, `license_as_stated`.

## deposits.csv

`deposit_id`, `candidate_id`, `repository`, `url`, `doi_or_url`, `title`, `creators`, `pub_year`, `license_as_stated`,
`license_class`, `release_tier` (`core_ccby`, `ext_ccbync`, `map_only`, `registered_only`), `tier_reason`,
`ingest_status` (`ingested`, `not_ingested`, `removed_from_scope`), `ingest_reason`, `attribution_text`,
`upstream_caveat`, `checked_date`, `local_copy` (where the original files were obtained: the earlier library collection,
a download on 2026-10-27 or 2026-10-29, the BCC csv, or no data file for an article table), `n_files`, `bytes`,
`files_md5` (`file:md5;…`, zip archives as downloaded, images excluded), `licence_snapshot` (which repository-metadata
snapshot or licence-registry entry documents the licence; the snapshots are not distributed), `acquired_date`,
`rows_raw`, `rows_representative`, `source_nodes`.
`candidate_id` is the number of a deposit in the screening list of 2026-10-29 (empty for deposits registered earlier).
`ingest_status` codes: `ingested` = rows in this release, `not_ingested` = screened and registered without rows (reason in
`ingest_reason`), `removed_from_scope` = present only as an internal transcription, original never obtained, no rows in
this release. `tier_reason` explains the licence tier and `upstream_caveat` what the deposit's licence does and does not
cover (written for the 72 deposits registered before 2026-10-29). Free text in English; author names and original file
names are kept as published.
