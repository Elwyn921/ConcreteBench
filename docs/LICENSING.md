# Licensing

## This repository

Everything in this repository (the compilation in `data/`, the tables in `validation/`, the code and the documentation)
is released under **CC BY-NC 4.0**: use, share and adapt it for non-commercial purposes such as research and teaching,
with attribution; commercial use is not permitted. The licence text is
[LICENSES/CC-BY-NC-4.0.txt](../LICENSES/CC-BY-NC-4.0.txt); the statement of what it covers is
[LICENSE.md](../LICENSE.md).

The licence covers the compilation work (selection, arrangement, harmonisation, provenance, lineage, flags) and the code
and documentation. The underlying records remain the work of their original authors under their original licences.

## Licence tier of each row

**`license_class` records the licence of each row's source deposit, not the licence of this repository.**

| Tier | `license_class` | Rows | Deposits | File | Licence of the source deposits |
|---|---|---|---|---|---|
| Core | `core_ccby` | 74,092 | 74 | `data/records_core.*` | CC BY 4.0 (73 deposits), MIT (1 deposit) |
| Extension | `ext_ccbync` | 12,535 | 3 | `data/records_ext.*` | CC BY-NC 4.0 (the BCC database, Zenodo 18080351, and its benchmark, Zenodo 22132837); CC BY-NC 3.0 Unported (Mendeley 3p2w6ggbd3) |
| Lineage only | `map_only` | 1,291 | 4 | rows in `data/records_core.*` | no values distributed; identifiers, provenance pointers and lineage only |

`cb.load_tests(tiers="core")` returns only tests that have a core-tier row, with the representative chosen among those
rows. The lineage-only deposits are kept as identifiers so that their overlap with other data stays visible: one was
restricted by its authors after it was obtained, one carries a no-derivatives licence, one is distributed under a
software licence, and for one no licence could be resolved (`tier_reason` in `data/deposits.csv`).

## Commercial use

This repository cannot be used commercially. Its non-commercial terms do not restrict anyone's rights in the original
deposits: most core-tier deposits are CC BY 4.0, and their values can be obtained from the deposits themselves (URLs and
file checksums in `data/deposits.csv`) and used under those licences. Rows from Mendeley Data 3p2w6ggbd3 remain subject
to CC BY-NC 3.0 Unported.

## Notices that travel with the data

- facebookresearch/SustainableConcrete (670 rows, `deposit_id = GITHUB_facebookresearch_SustainableConcrete_31843c460e2e`)
  is MIT-licensed; its copyright and permission notice is in
  [LICENSES/MIT-SustainableConcrete.txt](../LICENSES/MIT-SustainableConcrete.txt) and must accompany copies of those
  rows.
- Credit the original deposits of the rows you use: `cb.cite(df)` returns the `attribution_text` and `license_as_stated`
  of each (also in `data/deposits.csv` and `data/sources.csv`).

## Source articles

The licence of a deposit is not the licence of the articles its values were taken from. For the BCC rows,
`data/bcc_paper_licenses.csv` lists the licence Crossref reports for each of the 260 source articles: CC BY 30 articles
(884 rows), CC BY-NC 1 (156), CC BY-NC-ND 11 (286), a publisher text-and-data-mining licence only 209 (7,408), no
licence metadata 9 (245). Each BCC row carries the DOI of its article (`source_id`, `paper_id`). Users who redistribute
values should check the terms that apply to the articles concerned.
