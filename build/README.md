# build/: how data/ was produced

This folder is the code that produced every table in `data/`. It is a **provenance record**: it documents exactly how
each published value, flag and lineage column was derived, but it cannot be run from this repository alone, because its
inputs are not distributed ([below](#inputs-that-are-not-distributed)). With those inputs, `sh build/run_all.sh`
reproduces every table in `data/` byte for byte (release 1.0.1, built 2026-12-09, in the environment
[below](#running-it-with-the-inputs)), and `tests/test_release.py` then runs its build tests as well.

Two inputs come from an earlier build: its raw table and its de-duplication output. Some of their column names and
values are those of that build. `paths.py` keeps these literals in one place, and the build renames them as soon as the
raw table is read (the acquisition batch becomes `build_part`), so the rest of the code uses the names of the release.

## Identifiers: internal in the build, public in the release

Steps 0–6 keep the identifiers of their inputs: the record ids of the earlier build and its build-layer codes in
`dataset_origin` / `source_node`. They take part in the ordering and tie-breaks of the de-duplication and of the copy
ledger, so changing them inside the build could change which row represents a cluster or how clusters are numbered.
Those steps therefore write their tables with the internal identifiers to `work/release_internal/` and
`work/copy_ledger/`, and step 7 (`relabel.py`) writes the release from them, changing identifiers only:

- `record_id`: `R` + 6 digits (`R000001` … `R087918`), numbered in the row order of the assembled table
  (`work/release_all_rows.parquet`, before the split into `records_core` / `records_ext`); also
  `members.representative_record_id`. The correspondence is kept in `work/record_id_map.csv` for the build tests; it is
  not released.
- `dataset_origin`: the build layers of rows parsed from deposit files become `deposit`; `BCC`, `BCC_benchmark` and
  `paper` are unchanged. `source_node` becomes `deposit::<source_id>` for those rows, and every id built from it
  follows (`paper_level_source` `node:…`, `papers.nodes`, the dataset and family ids of `dataset_copy_lookup.csv` and
  `validation/copy_ledger/`). The source ids under these layers are distinct, so the source nodes stay one to one.
- Columns that only pointed into the earlier build are not released: `library_table_file`, `library_table_id`,
  `library_row`, `legacy_source_id` (records, `sources.csv`) and `candidate_id` (`deposits.csv`).

`obs_cluster`, `source_cluster`, the row order and every other value pass through unchanged. The fill rules
(`clean_rules.py`, the same file as `data/scripts/clean_rules.py`) name sources by their public `source_node`; the build
calls them through `relabel.clean_internal`, which hands them the public `dataset_origin`.

## Steps (`run_all.sh`, about one minute)

| Step | Script | Writes |
|---|---|---|
| 0 | `parse_new_sources.py` | `work/new_sources_raw.parquet` |
| 1 | `stack_input.py` | `work/raw_release_input.parquet` |
| 2 | `dedup.py` (`DEDUP_MODE=earlier` / `release`) | observation clusters, representatives, link types, source clusters (+ diagnostics) |
| 3 | `assemble.py` | `records_core/ext`, `members.csv`, `papers.csv` (internal identifiers, `work/release_internal/`) |
| 4 | `catalog.py` | `deposits.csv`, `sources.csv`, `bcc_paper_licenses.csv` (`work/release_internal/`) |
| 5 | `counts.py` | `work/counts_ladder.csv` |
| 6 | `validation/new_sources/kcheck.py`, `validation/copy_ledger/ledger.py` | `validation/new_sources/`; `work/copy_ledger/`, `dataset_copy_lookup.csv` (`work/release_internal/`) |
| 7 | `relabel.py` | `data/` and `validation/copy_ledger/` with the public identifiers |

What each step reads and does:

0. **`parse_new_sources.py`** reads the original files of the 10 deposits obtained 2026-10-29. Column mapping and unit
   conversion only.
1. **`stack_input.py`** reads the earlier raw table, the source → deposit map and `corrections.csv`. In this order: rows
   of non-public origins are dropped first; then the earlier project transcription layer and parse duplicates are
   removed; then the new deposits are added; then the confirmed corrections are applied (each value only if the input
   still holds the recorded old value; 4 summary rows removed).
2. **`dedup.py`** reads `work/*.parquet`, `clean_rules.py`, `water_from_wb.py`, `new_sources_config.py` and
   `corrections.csv`. The amounts a correction moved are part of the comparison of corrected rows.
3. **`assemble.py`** reads the outputs of steps 1 and 2, the licence decisions, the Marani S2 alignment, the
   compilation-reference map, the geopolymer decomposition, `corrections.csv`, `note_text_en.csv` and
   `concretebench/plausibility.py`. Besides the tables it writes the correction sentences in `notes`, replaces the
   internal wording of the build's free text, and computes the plausibility marks.
4. **`catalog.py`** reads the licence decisions, the original deposit files (MD5), the repository metadata snapshots and
   `metadata_text_en.csv`.
5. **`counts.py`** reads the outputs of steps 1–2 and writes counts at four build states; only the last one is the
   release.
6. **`kcheck.py`** and **`ledger.py`** read the build intermediates.
7. **`relabel.py`** reads the outputs of steps 3, 4 and 6 and writes them with the public identifiers
   ([above](#identifiers-internal-in-the-build-public-in-the-release)).

`validation/precision_audit/audit.py` is run after `run_all.sh` (it reads the de-duplication output and writes its
tables with the public identifiers).

`dedup.py` with `DEDUP_MODE=earlier` applies the rules of the earlier build (used only for the counts at earlier build
states in `work/counts_ladder.csv`); `release` adds the constant-factor rules and the settings for the 2026-10-29
deposits and produces the release. `clean_rules.py` and `water_from_wb.py` are identical to the copies in `data/scripts/`.

## Correction and text tables

`corrections.csv` and `corrections_rules.csv` are the only place where released values differ from the parse:

- **`corrections.csv`**: one row per changed cell: correction id, deposit, record, locator in the source, column, old
  and new value. `notes_append` rows hold the sentence added to `notes`; `row` rows remove a row. The corrections are
  applied in step 1, so `record_id` here is the build's internal record id (the record ids of release 1.0.0); in the
  release, the corrected rows are the ones whose `notes` end with the sentence of their correction.
- **`corrections_rules.csv`**: one row per correction: rule and evidence.

Two tables hold English text that replaces free text of the build and of the licence registry:

- **`note_text_en.csv`**: the neutral English version of every cell of the build's own free text (`notes`,
  `lineage_note`, `specimen_note`) that contained internal wording or a qualitative judgement of third-party values,
  keyed by column and SHA-1 of the original cell (the original text is not stored). The observed facts are kept.
  `assemble.py` substitutes them and stops if any released cell still holds such wording.
- **`metadata_text_en.csv`**: the English text of the free-text cells that the (non-public) licence registry keeps as
  working notes in Chinese (`tier_reason`, `upstream_caveat`, parts of `attribution_text`, `creators`, `pub_year`),
  keyed by column and SHA-1 of the original text, written as descriptions of the deposit (no working-note wording).
  `catalog.py` substitutes them and stops if a registry text has no English version or if working-note wording is left.

## Rows of non-public origin

The earlier raw table also holds private plant records that are not distributed. The build never names them:

- `paths.py` defines a whitelist of public build layers (`PUBLIC_BUILD_ORIGINS`);
- `stack_input.py` keeps only rows of those layers before any other step;
- `dedup.py` refuses input that contains anything else;
- the tests check the release against a second whitelist (`RELEASE_ORIGINS`, the public `dataset_origin` values) and
  against the enumerated values of every lineage column.

Rules of the earlier de-duplication script that only applied to the private rows were removed; on the public rows this
changes no output (the rebuild is byte-identical to `data/`).

## Inputs that are not distributed

No input location is written in the code. `paths.py` reads each one from a local JSON file that is not distributed
(`CONCRETE_BUILD_CONFIG`, default `build_inputs/paths.local.json`, ignored by git); a key that is missing falls back to a
file of the default name under `build_inputs/`.

| Input | Config key | Used by |
|---|---|---|
| earlier raw table (`records.parquet`) | `earlier_raw` | steps 0 (schema), 1; tests |
| earlier de-duplication output | `earlier_dedup` | steps 1 (md5 of its scripts), 5 (earliest build state); tests |
| licence registry: `release_decision.csv`, `source_map.csv`, `bcc_doi_crossref_license.csv` | `release_decision`, `source_map`, `bcc_doi_license` | steps 1, 3, 4 |
| Marani 2020 Table S2 alignment (`marani_s2_row_map.csv`) | `marani_map` | step 3, tests |
| compilation-reference map (`row_paper_map.csv`) | `row_paper_map` | step 3 |
| geopolymer water / NaOH decomposition of Mendeley 7ns5bvy6ry (`raw_row_decomposition.csv`) | `geo_decomposition` | step 3 |
| original deposit files obtained 2026-10-27 and 2026-10-29 | `downloads_1027`, `downloads_1029` | steps 0, 4 |
| earlier library collection (original files, repository metadata snapshots, retrieval manifest) and the BCC csv | `library`, `library_raw`, `library_metadata`, `bcc_csv` | step 4 |

Why each is not in this repository:

- **Earlier raw table**: it also holds the private plant records (dropped in step 1 before anything else), an earlier
  transcription layer of this project, and the values of the lineage-only deposits.
- **Earlier de-duplication output**: built on the full earlier raw table, including the private rows.
- **Licence registry**: working tables; their content is published in `deposits.csv`, `sources.csv` and
  `bcc_paper_licenses.csv`.
- **Marani 2020 Table S2 alignment**: working table; its content is published in `upstream_row_id` / `upstream_block`.
- **Compilation-reference map**: working table (it also covers rows of the removed transcription layer); its content is
  published in `paper_id` / `paper_link`.
- **Geopolymer decomposition**: working table; its content is published as `flag_geo_water_is_extra` and
  `flag_naoh_molarity_implausible`.
- **Original deposit files**: third-party files. Redistribution terms differ by deposit, and the originals of the
  lineage-only deposits contain exactly the values that are withheld. Anyone can obtain them from the URLs in
  `deposits.csv` and check them against `files_md5`.
- **Earlier library collection and the BCC csv**: third-party files and metadata snapshots, as above.

## Running it with the inputs

```sh
# paths.local.json: {"earlier_raw": "/path/to/records.parquet", "earlier_dedup": "/path/to/dedup_output", ...}  (keys in build/paths.py)
export CONCRETE_BUILD_CONFIG=/path/to/paths.local.json
export CONCRETE_WORK_DIR=/path/to/scratch/work            # default: work/
export CONCRETE_RELEASE_DIR=/path/to/scratch/release      # default: data/ (overwritten!)
export CONCRETE_VALIDATION_DIR=/path/to/scratch/validation   # default: validation/ (new_sources/, copy_ledger/)
PY=python3 sh build/run_all.sh
AUDIT_OUT=/path/to/scratch/precision_audit python3 -I validation/precision_audit/audit.py
python3 -m pytest -q tests                                # all tests, incl. the slow rebuild
```

The byte-identical rebuild was checked with Python 3.12, pandas 2.3.3, numpy 2.4.6, pyarrow 20.0.0, scipy 1.18.0,
scikit-learn 1.9.0 and openpyxl 3.1.5 (for the xlsx deposits). Other versions can change the bytes even where the
values agree: the parquet files record the pandas and pyarrow versions that wrote them. The build does not run under
pandas 3 (`dedup.py` stops when it joins the context columns). The slow rebuild test runs `run_all.sh` with the Python
that runs pytest and writes everything under a temporary folder; it is skipped, with the reason shown, when that Python
does not have pandas 2.3.3 and pyarrow 20.0.0. The other build tests read `work/` (`CONCRETE_WORK_DIR`) and run in any
environment.

Like the rest of the repository, this code is released under CC BY-NC 4.0 ([LICENSE.md](../LICENSE.md)).
