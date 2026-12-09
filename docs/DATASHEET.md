---
license: cc-by-nc-4.0
language:
  - en
size_categories:
  - 10K<n<100K
task_categories:
  - tabular-regression
tags:
  - concrete
  - compressive-strength
  - mix-design
  - materials-science
  - civil-engineering
  - data-provenance
  - deduplication
---

# Datasheet: ConcreteBench (release 1.0.1)

The YAML block above is the metadata a Hugging Face dataset card expects. Numbers below are printed by
`python3 scripts/release_numbers.py`; column definitions are in [SCHEMA.md](SCHEMA.md).

## Motivation

- **Purpose.** Public concrete compressive-strength data are spread over many deposits, and the same test often appears
  in more than one of them, sometimes with renamed columns or a rescaled strength. Stacking deposits therefore counts
  some tests several times. This compilation keeps every reported value, traces each to its deposit and original file,
  and links the copies of each test, so that users can count, weight or split by independent test and by source.
- **Creator.** Yuyue Zhang, Department of Statistics, Purdue University; no dedicated funding.

## Composition

- **Instances.** One row is one reported compressive strength: one mix × one age × one value (one specimen or batch for
  specimen- or batch-level sources). 87,918 rows from 81 public deposits; 69,255 independent tests (observation
  clusters); 18,663 rows (21.2 %) are copies of another row.
- **Fields.** 13 mix components in kg/m³, age, compressive strength in MPa, specimen and curing information, material
  family, provenance (deposit, file, sheet, row), lineage (observation cluster, representative, link type, source
  cluster, paper-level source), 28 boolean flags (four of them plausibility hints, with the implied aggregate density)
  and the licence tier of the source deposit. 97 columns in all ([SCHEMA.md](SCHEMA.md)).
- **Material families** (independent tests with values): normal 39,361; UHPC 8,045; geopolymer 6,473; recycled 6,015;
  mortar 3,479; fibre 1,943; other 1,597; HPC 1,020; foam 34.
- **Sources.** Mendeley Data 34 deposits, Zenodo 22, data tables of journal articles 13, figshare 6, GitHub 2, UCI 2,
  University of Kassel DaKS 2. Kinds: single-laboratory programmes and plant or field records, literature compilations
  assembled by hand, literature data extracted at scale (the BCC database and its benchmark), redistributed copies.
- **Missing data.** NA means "not reported" and is distinct from 0. Share of independent tests with age 81.1 %, specimen
  shape 28.9 %, country 15.2 %, curing regime 13.7 %.
- **Withheld data.** 1,291 rows from 4 deposits are lineage-only: identifiers and lineage are released, values are not
  (restricted after download, no-derivatives licence, software licence, unresolved licence).
- **Quality flags.** Each row carries boolean flags (for example replicate statistics unlike laboratory replicates,
  scaled repeats of other rows, compilations without row-level papers), and plausibility marks test whether the reported
  masses can fill 1 m³. What each flag marks and how to filter on it: [KNOWN_ISSUES.md](KNOWN_ISSUES.md).
- **Personal or sensitive data.** None beyond the published author names used for attribution. Rows from private,
  non-public sources are not part of the release; the plant and field records included come from public deposits as
  published.

## Collection process

- **Deposits.** 72 deposits registered before 2026-10-29 (one of them has no rows in this release because its original
  files were never obtained), and 18 candidate deposits downloaded on 2026-10-29 after screening, of which 10 were
  ingested and 8 registered without rows (reasons in `data/deposits.csv`, `ingest_reason`).
- **Acquisition record.** For each deposit: URL / DOI, acquisition date, MD5 of every original file, licence as stated,
  and a reference to the repository-metadata snapshot taken at download (`data/deposits.csv`).
- **Inclusion rule.** Mix proportions convertible to kg/m³ (or a strength-only record with provenance), an age, and a
  measured compressive strength.

## Preprocessing, cleaning, labelling

- **Values are as reported**: column mapping and unit conversion, each conversion noted in `notes`, plus ten confirmed
  corrections of column-mapping errors of the parse (276 rows changed, 4 summary-statistics rows removed; evidence in
  `build/corrections_rules.csv`, each corrected row noted in `notes`). No cleaning or imputation of the released values.
- **Plausibility marks.** An absolute-volume check reports the aggregate density each complete mix implies and marks
  mixes that no aggregate can explain. The rules went through three versions, each validated on a new sample checked
  against the original files ([validation/plausibility/](../validation/plausibility/)); in the last round 0 of 73 judgeable
  marked tests were real mixes. The loader drops the tests marked `flag_volume_impossible` or `flag_aggregate_packing`
  by default (445 tests); the values stay in the release, and the two density and w/b marks are hints.
- **w/b consistency.** The released `wb` was compared with the ratio each source reports on 13,758 rows of 22 tables
  ([validation/wb_consistency/](../validation/wb_consistency/)): 82.7 % agree to the source's rounding; the rest come from
  other ratio definitions, effective against total water, or rows where the source's own masses do not give its ratio.
- **De-duplication.** Rows reporting the same physical test are grouped into observation clusters by exact or rounded
  equality, by equality within corroborated source pairs, and by constant-factor rescaling; each cluster has a
  representative. Recall on 16 documented copy relations: median 0.996; precision audit of 242 sampled clusters: 0 wrong,
  7 uncertain; the same rules on all 10,902 multi-row clusters: 0 wrong, 171 uncertain (1.6 %). The audit uses the same
  kind of evidence as the rules ([validation/README.md](../validation/README.md)).
- **Optional fill rules** (`data/scripts/apply_clean_rules.py`, or `concretebench.load_tests(fill_unreported=True)`): fill
  NA with 0 where a source's convention says the component is absent, derive sp and water for one deposit each. The
  `flag_rule_*` columns mark the rows each rule changes.
- **Paper attribution.** Each cluster is linked to a paper where the source allows it (DOI, reference list, author–year
  label); 30.0 % of the independent tests are traced to a paper.

## Uses

- **Intended.** Non-commercial research and teaching: data-driven study of concrete strength, checking how public
  datasets overlap, building training and test sets that keep copies of a test, or tests from one source, together.
- **Use with care.** Split by independent test and group by source (`obs_cluster`, `paper_level_source`, `source_node`,
  `source_cluster`). Specimen shape and size are not converted, so cube and cylinder strengths share one column. Drop or
  study the flagged rows deliberately.
- **Not suitable for.** Commercial use under this repository's licence (use the original deposits under their own
  licences); design decisions on real structures; any use that treats the rows as independent observations.

## Distribution

- **Where.** <https://github.com/Elwyn921/ConcreteBench>; files in `data/` with checksums in `SHA256SUMS`, tagged per
  release (`v1.0.1`).
- **Licence.** CC BY-NC 4.0 for the whole repository ([LICENSE.md](../LICENSE.md), legal code in
  [LICENSES/CC-BY-NC-4.0.txt](../LICENSES/CC-BY-NC-4.0.txt)). The underlying records keep the
  licences of their source deposits, recorded per row in `license_class`; users credit the original deposits
  (`attribution_text` in `data/deposits.csv`). One deposit's MIT notice is in `LICENSES/`.
- **Format.** Parquet and CSV; a small Python loader (`concretebench`, pandas and pyarrow only), installed with
  `pip install git+https://github.com/Elwyn921/ConcreteBench`, which downloads and caches the data files of its release
  on first use ([USAGE.md](USAGE.md)).

## Maintenance

- **Maintainer.** Yuyue Zhang, Department of Statistics, Purdue University (zhan6013@purdue.edu). Data questions are
  best raised as GitHub issues on this repository, so that the answers stay public.
- **Errors and removals.** Report data errors, suggest new sources, and request licence corrections or removals through
  the issue forms ([CONTRIBUTING.md](../CONTRIBUTING.md)). Accepted corrections go into a new release; changes are recorded
  in [CHANGELOG.md](../CHANGELOG.md).
- **Versions.** Releases are numbered MAJOR.MINOR.PATCH. `record_id` identifies a row; observation cluster ids
  (`obs_cluster`) are specific to a release.
