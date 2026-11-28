# Licence

Copyright (c) 2026 Yuyue Zhang

The contents of this repository (ConcreteBench) — the compilation in `data/`, the tables in `validation/`, the code
(`build/`, `concretebench/`, `scripts/`, `tests/`, `data/scripts/`, `validation/**/*.py`) and the documentation — are
licensed under the **Creative Commons Attribution-NonCommercial 4.0 International licence (CC BY-NC 4.0)**. The full
legal code is in [LICENSES/CC-BY-NC-4.0.txt](LICENSES/CC-BY-NC-4.0.txt) (also at
<https://creativecommons.org/licenses/by-nc/4.0/legalcode>).

In short: you may copy, redistribute and adapt the material for non-commercial purposes, such as research and teaching,
provided you give appropriate credit, link to the licence and indicate changes. Commercial use is not permitted. The
legal code is the licence; this summary is not.

## What the licence covers

The licence covers our work: the compilation (selection and arrangement of the records), the harmonisation (column
mapping and unit conversion), the annotation (provenance columns, flags, lineage: observation clusters, representatives,
link types, source clusters, paper-level sources), and the code and documentation of this repository.

The underlying records are the work of their original authors and keep their original licences. The column
`license_class` in the data records the licence tier of the **source deposit** of each row, not the licence of this
repository:

| `license_class` | Rows | Deposits | Licence of the source deposits |
|---|---|---|---|
| `core_ccby` | 74,092 | 74 | CC BY 4.0 (73 deposits); MIT (1 deposit, facebookresearch/SustainableConcrete, 670 rows) |
| `ext_ccbync` | 12,535 | 3 | CC BY-NC 4.0 (the BCC database, Zenodo 18080351, and its benchmark, Zenodo 22132837); CC BY-NC 3.0 Unported (Mendeley Data 3p2w6ggbd3) |
| `map_only` | 1,291 | 4 | No values from these deposits are distributed; the rows hold identifiers, pointers to the original files and lineage only. |

- The non-commercial terms of this repository do not restrict anyone's rights in the original deposits. Most core-tier
  deposits are CC BY 4.0: users who need commercial use should obtain the values from the original deposits (URLs and
  file checksums in `data/deposits.csv`) and use them under the original licences.
- Rows from Mendeley Data 3p2w6ggbd3 remain subject to CC BY-NC 3.0 Unported.
- The MIT licence of facebookresearch/SustainableConcrete requires its copyright notice and permission notice to be
  included with copies of its data. The notice is reproduced in
  [LICENSES/MIT-SustainableConcrete.txt](LICENSES/MIT-SustainableConcrete.txt) and must be kept with any copy of those
  rows (`deposit_id = GITHUB_facebookresearch_SustainableConcrete_31843c460e2e`).

## Attribution

If you use the data, cite ConcreteBench (`CITATION.cff`) **and** credit the original deposits of the rows you use:
`data/deposits.csv` and `data/sources.csv` give an `attribution_text` and the `license_as_stated` for each one.

## Source articles

The licence of a deposit is not the licence of the articles its values were taken from. For the BCC rows,
`data/bcc_paper_licenses.csv` lists the licence Crossref reports for each of the 260 source articles; most carry a
publisher text-and-data-mining licence only. Each BCC row carries the DOI of its article (`source_id`, `paper_id`).
Users who redistribute values should check the terms that apply to the articles concerned.
