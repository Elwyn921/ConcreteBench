# build/: how data/ was produced

This folder is the code that produced every table in `data/`. It is a **provenance record**: it documents exactly how
each published value, flag and lineage column was derived, but it cannot be run from this repository alone, because its
inputs are not distributed (table below). With those inputs, `sh build/run_all.sh` reproduces every table in `data/`
byte for byte (checked 2026-11-28), and `tests/test_release.py` then runs its build tests as well.

Two inputs come from an earlier internal build: its raw table and its de-duplication output (config keys `v42_raw` and
`v42_exp`, named after that build). The raw table's column `v42_part` (acquisition batch) keeps its name for the same
reason; everything else in this folder uses neutral names.

## Steps (`run_all.sh`, about one minute)

| Step | Script | Reads | Writes |
|---|---|---|---|
| 0 | `parse_new_sources.py` | original files of the 10 deposits obtained 2026-10-29 | `work/new_sources_raw.parquet` (column mapping and unit conversion only) |
| 1 | `stack_input.py` | the earlier raw table, the source → deposit map, `corrections.csv` | `work/raw_release_input.parquet`: rows of non-public origins dropped first, then the earlier project transcription layer and parse duplicates removed, then the new deposits added, then the confirmed corrections applied (each value only if the input still holds the recorded old value; 4 summary rows removed) |
| 2 | `dedup.py` (`DEDUP_MODE=earlier` / `release`) | `work/*.parquet`, `clean_rules.py`, `water_from_wb.py`, `new_sources_config.py`, `corrections.csv` | observation clusters, representatives, link types, source clusters (+ diagnostics); the amounts a correction moved are part of the comparison of corrected rows |
| 3 | `assemble.py` | step 1 + step 2, licence decisions, Marani S2 alignment, compilation-reference map, geopolymer decomposition, `corrections.csv`, `note_text_en.csv`, `concretebench/plausibility.py` | `records_core/ext`, `members.csv`, `papers.csv`, `legacy_columns.parquet`; correction sentences in `notes`, internal wording of the build's free text replaced, plausibility marks |
| 4 | `catalog.py` | licence decisions, original deposit files (MD5), repository metadata snapshots, `metadata_text_en.csv` | `deposits.csv`, `sources.csv`, `bcc_paper_licenses.csv` |
| 5 | `counts.py` | outputs of steps 1–2 | `work/counts_ladder.csv` (counts at four build states; only the last one is the release) |
| 6 | `validation/new_sources/kcheck.py`, `validation/copy_ledger/ledger.py` | build intermediates | the tables in those folders, `data/dataset_copy_lookup.csv` |

`dedup.py` with `DEDUP_MODE=earlier` applies the rules of the earlier build (used only for the counts at earlier build
states in `work/counts_ladder.csv`); `release` adds the constant-factor rules and the settings for the 2026-10-29
deposits and produces the release. `clean_rules.py` and `water_from_wb.py` are identical to the copies in `data/scripts/`.

`corrections.csv` (one row per changed cell: correction id, deposit, record, locator in the source, column, old and new
value; `notes_append` rows hold the sentence added to `notes`, `row` rows remove a row) and `corrections_rules.csv` (one
row per correction: rule and evidence) are the only place where released values differ from the parse. `note_text_en.csv`
holds the neutral English version of every cell of the build's own free text (`notes`, `lineage_note`, `specimen_note`)
that contained internal wording, keyed by column and SHA-1 of the original cell (the original text is not stored);
`assemble.py` substitutes them and stops if any released cell still holds internal wording.

`metadata_text_en.csv` holds the English text of the free-text cells that the (non-public) licence registry keeps as
working notes in Chinese (`tier_reason`, `upstream_caveat`, parts of `attribution_text`, `creators`, `pub_year`), keyed by
column and SHA-1 of the original text; `catalog.py` substitutes them and stops if a registry text has no English
version.

## Rows of non-public origin

The earlier raw table also holds private plant records that are not distributed. The build never names them: `paths.py`
defines a whitelist of public build layers (`PUBLIC_BUILD_ORIGINS`), `stack_input.py` keeps only rows of those layers
before any other step, and `dedup.py` refuses input that contains anything else. The tests check the release against a
second whitelist (`RELEASE_ORIGINS`) and against the enumerated values of every lineage column. Rules of the earlier
de-duplication script that only applied to the private rows were removed; on the public rows this changes no output (the rebuild is
byte-identical to `data/`).

## Inputs that are not distributed

No input location is written in the code. `paths.py` reads each one from a local JSON file that is not distributed
(`CONCRETE_BUILD_CONFIG`, default `build_inputs/paths.local.json`, ignored by git); a key that is missing falls back to a
file of the default name under `build_inputs/`.

| Input | Config key | Used by | Why it is not in this repository |
|---|---|---|---|
| earlier raw table (`records.parquet`) | `v42_raw` | steps 0 (schema), 1; tests | Also holds the private plant records (dropped in step 1 before anything else), an earlier transcription layer of this project, and the values of the lineage-only deposits. |
| earlier de-duplication output | `v42_exp` | step 5 (earliest build state), tests | Built on the full earlier raw table, including the private rows. |
| licence registry: `release_decision.csv`, `source_map.csv`, `bcc_doi_crossref_license.csv` | `release_decision`, `source_map`, `bcc_doi_license` | steps 1, 3, 4 | Working tables; their content is published in `deposits.csv`, `sources.csv` and `bcc_paper_licenses.csv`. |
| Marani 2020 Table S2 alignment (`marani_s2_row_map.csv`) | `marani_map` | step 3, tests | Working table; its content is published in `upstream_row_id` / `upstream_block`. |
| compilation-reference map (`row_paper_map.csv`) | `row_paper_map` | step 3 | Working table (also covers rows of the removed transcription layer); its content is published in `paper_id` / `paper_link`. |
| geopolymer water / NaOH decomposition of Mendeley 7ns5bvy6ry (`raw_row_decomposition.csv`) | `geo_decomposition` | step 3 | Working table; its content is published as `flag_geo_water_is_extra` and `flag_naoh_molarity_implausible`. |
| original deposit files obtained 2026-10-27 and 2026-10-29 | `downloads_1027`, `downloads_1029` | steps 0, 4 | Third-party files. Redistribution terms differ by deposit, and the originals of the lineage-only deposits contain exactly the values that are withheld. Anyone can obtain them from the URLs in `deposits.csv` and check them against `files_md5`. |
| earlier library collection (original files, repository metadata snapshots, retrieval manifest) and the BCC csv | `library`, `library_raw`, `library_metadata`, `bcc_csv` | step 4 | Third-party files and metadata snapshots, as above. |

## Running it with the inputs

```sh
# paths.local.json: {"v42_raw": "/path/to/records.parquet", "v42_exp": "/path/to/dedup_output", ...}  (keys in build/paths.py)
export CONCRETE_BUILD_CONFIG=/path/to/paths.local.json
export CONCRETE_WORK_DIR=/path/to/scratch/work            # default: work/
export CONCRETE_RELEASE_DIR=/path/to/scratch/release      # default: data/ (overwritten!)
PY=python3 sh build/run_all.sh
python3 -m pytest -q tests                                # all tests, incl. the slow rebuild
```

Like the rest of the repository, this code is released under CC BY-NC 4.0 (LICENSE.md).
