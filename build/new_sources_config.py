"""Source-level settings for the 2026-10-29 deposits. Imported by dedup.py (release mode) and assemble.py.

The decision on each candidate deposit is its ingest_reason below (released in data/deposits.csv). Licences were read from
the record page and from an API snapshot of the record taken at download time (non-distributed build inputs).
"""

import numpy as np, pandas as pd

O = "DL1029::"
# node -> (rank, reason); ranks as in the earlier build (1 primary, 2 literature extraction, 3 compilation, 4 redistribution, 5 derived)
RANK = {
    O + "ZENODO_23438204": (1, "primary: ready-mixed plant trial batches (Sardone et al., anonymised plant campaigns)"),
    O + "MENDELEY_gz6xh68z3x_v2": (1, "primary: single-lab ULCC programme, specimen values S1-S5"),
    O + "DAKS_56.2": (1, "primary: single-lab UHPC fixed-recipe DoE (Kassel / G.tec)"),
    O + "DAKS_491": (1, "primary: single-lab normal concrete fixed-recipe DoE (Kassel / G.tec)"),
    O + "MENDELEY_pz38ys9pdx_v1": (
        3,
        "compilation: US DOT reports, unit-harmonised by depositors, no row-level source",
    ),
    O + "ZENODO_23432580": (3, "compilation: BF-RAC, 20 studies, row-level DOI"),
    O + "MENDELEY_3ph7nk4jzz_v1": (3, "compilation: own tests + 41 papers (UCI rows stripped before ingest)"),
    O + "ZENODO_18239422": (3, "unknown origin (no description, no source column)"),
    O + "MENDELEY_c8g7smdgzs_v1": (3, "unknown origin (fly ash concrete table, no source column)"),
    O + "ZENODO_22641358": (
        3,
        "compilation: RILEM TC 306-CFR fire spalling library (fc of the tested concretes, row-level reference)",
    ),
}
# batch/specimen-level: within-source merges need identical batch_id (different batch/specimen id = different observation)
SPECIMEN_LEVEL = {
    O + "ZENODO_23438204": "plant trial batches (batch_id)",
    O + "MENDELEY_gz6xh68z3x_v2": "specimens S1-S5 per mix and age (batch_id = mix|S#)",
    O + "DAKS_56.2": "one experiment per row (batch_id = exp#)",
    O + "DAKS_491": "one experiment per row (batch_id = exp#)",
}
IDENT_BATCH = set(SPECIMEN_LEVEL)

DEPOSIT_OF = {
    O + d: d
    for d in [
        "ZENODO_23438204",
        "MENDELEY_pz38ys9pdx_v1",
        "MENDELEY_gz6xh68z3x_v2",
        "ZENODO_23432580",
        "MENDELEY_3ph7nk4jzz_v1",
        "DAKS_56.2",
        "DAKS_491",
        "ZENODO_18239422",
        "MENDELEY_c8g7smdgzs_v1",
        "ZENODO_22641358",
    ]
}
PAPER_OF_DEPOSIT = {}  # single-study deposits stay node-level sources (one lab = one source)


def _dep(cid, dep, repo, url, doi, title, creators, year, lic, tier, ingest, reason):
    return dict(
        deposit_id=dep,
        candidate_id=cid,
        repository=repo,
        url=url,
        title=title,
        license_as_stated=lic,
        release_tier=tier,
        ingest_status=ingest,
        ingest_reason=reason,
        creators=creators,
        pub_year=year,
        doi_or_url=doi,
        attribution_text=f"{creators} ({year}). {title}. {repo}. {doi}. Licence: {lic}",
        checked_date="2026-10-29",
        acquired_date="2026-10-29",
    )


# every text field below is released verbatim in data/deposits.csv
NEW_DEPOSITS = [
    _dep(
        "SH001",
        "ZENODO_23438204",
        "Zenodo",
        "https://zenodo.org/records/23438204",
        "https://doi.org/10.5281/zenodo.23438204",
        "Reliability-Based Determination of the Water-Cement Ratio for Concrete Mix Design - Data and Code (v2)",
        "Sardone L.; Devillanova G.; Marano G.C.",
        2026,
        "data CC BY 4.0 (LICENSE file, data/ directory); code MIT; record field mit-license",
        "core_ccby",
        "ingested",
        "584 plant trial batches; cement, additions, effective water kg/m3; 7 d and 28 d cube means",
    ),
    _dep(
        "SH039",
        "MENDELEY_pz38ys9pdx_v1",
        "Mendeley Data",
        "https://data.mendeley.com/datasets/pz38ys9pdx/1",
        "https://doi.org/10.17632/pz38ys9pdx.1",
        "Pavement Concrete Datasets for Compressive Strength and Chloride Ion Penetrability Prediction",
        "Yami Y.A.; Urbino I.J.; Tayijiang D.; Cho Y.-H.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "1,430 rows kg/m3 + age + fc",
    ),
    _dep(
        "SH040",
        "MENDELEY_gz6xh68z3x_v2",
        "Mendeley Data",
        "https://data.mendeley.com/datasets/gz6xh68z3x/2",
        "https://doi.org/10.17632/gz6xh68z3x.2",
        "Experimental Dataset of Ultra Low-Carbon Concrete for Performance Prediction and ML Applications",
        "Khan S.; Al-Deen S.; Lee C.K.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "65 mixes, kg/m3, specimen values S1-S5 at 3-365 d; 68% of mix-age blocks are exact arithmetic progressions (flagged)",
    ),
    _dep(
        "SH002",
        "ZENODO_23432580",
        "Zenodo",
        "https://zenodo.org/records/23432580",
        "https://doi.org/10.5281/zenodo.23432580",
        "BF-RAC database: basalt fiber-reinforced recycled aggregate concrete - 334 mixes from 20 studies",
        "Kayumov A.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "283 rows with fc; kg/m3; row-level DOI",
    ),
    _dep(
        "SH041",
        "MENDELEY_3ph7nk4jzz_v1",
        "Mendeley Data",
        "https://data.mendeley.com/datasets/3ph7nk4jzz/1",
        "https://doi.org/10.17632/3ph7nk4jzz.1",
        "Multi-source Modified Concrete Mechanical and Durability Dataset",
        "Tan T.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "1,752 rows with fc, of which 1,133 Yeh 1998/2007 (UCI) rows stripped before ingest; 619 ingested",
    ),
    _dep(
        "SH125",
        "DAKS_56.2",
        "University of Kassel DaKS",
        "https://doi.org/10.48662/daks-56.2",
        "https://doi.org/10.48662/daks-56.2",
        "Mechanical Properties of Ultra-High Performance Concrete (UHPC)",
        "Rezazadeh F.; Duerrbaum A.; Kroll A.; Abrishambaf A.; Zimmermann G.",
        2025,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "150 DoE experiments x 1, 28 d; only sand / filler / SP / graphite per 15 L given, base recipe (cement, water) not reported (flagged)",
    ),
    _dep(
        "SH126",
        "DAKS_491",
        "University of Kassel DaKS",
        "https://doi.org/10.48662/daks-491",
        "https://doi.org/10.48662/daks-491",
        "Mechanical Properties of Normal Concrete",
        "Rezazadeh F.; Duerrbaum A.; Abrishambaf A.; Zimmermann G.; Kroll A.",
        2025,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "32 DoE experiments x 1, 7, 28 d; base recipe not reported (flagged)",
    ),
    _dep(
        "SH008",
        "ZENODO_18239422",
        "Zenodo",
        "https://zenodo.org/records/18239422",
        "https://doi.org/10.5281/zenodo.18239422",
        "Concrete mix optimisation and Carbon reduction",
        "Suwondo R.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "dictionary check: 390 rows, 6 components kg/m3 (column names), age, fc; origin not described",
    ),
    _dep(
        "SH042",
        "MENDELEY_c8g7smdgzs_v1",
        "Mendeley Data",
        "https://data.mendeley.com/datasets/c8g7smdgzs/1",
        "https://doi.org/10.17632/c8g7smdgzs.1",
        "Fly ash concrete",
        "Pham V.N.",
        2023,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "dictionary check: 471 rows, kg/m3 in headers, age, fc",
    ),
    # registered only (no rows)
    _dep(
        "SH064",
        "FIGSHARE_32670660",
        "Figshare",
        "https://figshare.com/articles/dataset/32670660",
        "https://doi.org/10.6084/m9.figshare.32670660",
        "LC3 dataset",
        "Thakar V.; Vashi J.",
        2026,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "meta-analysis figure tables (digitised means, binder %, w/b); no kg/m3 mix rows",
    ),
    _dep(
        "SH131",
        "GATECH_1853_77036",
        "Georgia Tech SMARTech",
        "https://hdl.handle.net/1853/77036",
        "https://hdl.handle.net/1853/77036",
        "Limestone Calcined Clay Cement Machine Learning Database for Mortar Compressive Strength",
        "Benkeser D.",
        2025,
        "In Copyright, all rights reserved (dc.rights)",
        "registered_only",
        "not_ingested",
        "licence not open (InC); composition only as % of binder and ratios (ASTM C109 mortar), no kg/m3",
    ),
    _dep(
        "SH006",
        "ZENODO_8070144",
        "Zenodo",
        "https://zenodo.org/records/8070144",
        "https://doi.org/10.5281/zenodo.8070144",
        "3D Printing Concrete Mix Design Open Dataset (v0.3)",
        "Gao J.; Wang Z.; Wang C.",
        2023,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "mixes given only as ratios to binder; 28 d fc in 163/267 rows, some as ranges; no kg/m3",
    ),
    _dep(
        "SH035",
        "ZENODO_17092152",
        "Zenodo",
        "https://zenodo.org/records/17092152",
        "https://doi.org/10.5281/zenodo.17092152",
        "CARBCOMN - Dataset of Early Research Outcomes - Mix Design of 3D-printable Mixes Based on Industrial Waste",
        "Lorika D.A. et al.",
        2025,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "batch masses in grams without fresh density (no kg/m3); strength sheets mostly flexural on 40 mm prisms",
    ),
    _dep(
        "SH024",
        "ZENODO_22641358",
        "Zenodo",
        "https://zenodo.org/records/22641358",
        "https://doi.org/10.5281/zenodo.22641358",
        "RILEM TC 306-CFR: Concrete Fire Spalling Database (v1.0.3)",
        "Mroz K.; Bischof P.; von Greve-Dierfeld S.; Maluk C.",
        2026,
        "CC BY 4.0",
        "core_ccby",
        "ingested",
        "ingested; raw keeps total binder (notes) and w/b, water derived by the cleaning step (flag_water_derived_from_wb); "
        "cement = binder only where additional binders are explicitly '-'; residual (after-fire) strengths not ingested",
    ),
    _dep(
        "SH011",
        "ZENODO_22746748",
        "Zenodo",
        "https://zenodo.org/records/22746748",
        "https://doi.org/10.5281/zenodo.22746748",
        "Data and Code Artifacts for 'A Leakage-Controlled CatBoost-NSGA-II Framework for Concrete Mix Design'",
        "Suriya M.S.; Kumar S.",
        2026,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "1,867 rows but 29 distinct mixes; total_binder != cement + SCM; the exclusion log lists a buildability filter "
        "(SCM replacement > 0.80); the data-availability link is a placeholder; not ingested",
    ),
    _dep(
        "SH022",
        "ZENODO_17143765",
        "Zenodo",
        "https://zenodo.org/records/17143765",
        "https://doi.org/10.5281/zenodo.17143765",
        "Experimental Dataset on Estuarine Sand and Fly Ash Concrete Reinforced with Polypropylene Fibers",
        "Le T.A.",
        2025,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "summary tables per grade and PP dosage (means, SD); no mix proportions",
    ),
    _dep(
        "SH045",
        "MENDELEY_j48jjg37sd_v1",
        "Mendeley Data",
        "https://data.mendeley.com/datasets/j48jjg37sd/1",
        "https://doi.org/10.17632/j48jjg37sd.1",
        "ML for compressive strength of waste glass powder additive mortars",
        "Donmez I.; Gucluer K.",
        2026,
        "CC BY 4.0",
        "registered_only",
        "not_ingested",
        "deposit holds only the article PDF; no data table",
    ),
    _dep(
        "SH128",
        "REDU_zkg7b2",
        "Unicamp REDU",
        "https://doi.org/10.25824/redu/ZKG7B2",
        "https://doi.org/10.25824/redu/ZKG7B2",
        "Compressive, splitting tensile and slump of UHPC (CZ1-CZ9) and UHPFRC (CS, CP) mixtures",
        "unknown",
        2026,
        "CC BY-NC 4.0",
        "registered_only",
        "not_ingested",
        "strength by mix code and age only; no mix proportions in the file",
    ),
]


def row_paper(D):
    """(paper_id, link) for 2026-10-29 rows that carry a row-level source other than a DOI."""
    p = pd.Series(None, index=D.index, dtype=object)
    l = pd.Series(None, index=D.index, dtype=object)
    m = D.source_id.eq("ZENODO_23438204") & D.sub_source.notna()
    p[m] = "ZENODO_23438204|" + D.sub_source[m]
    l[m] = "anonymised_plant_source"
    m = D.source_id.eq("MENDELEY_3ph7nk4jzz_v1") & D.row_source_id.notna()
    p[m] = "MENDELEY_3ph7nk4jzz_v1|" + D.row_source_id[m].str.split("|").str[0]
    l[m] = "compilation_ref_list"
    m = D.source_id.eq("ZENODO_22641358") & D.row_source_kind.eq("ref") & D.row_source_id.notna()
    p[m] = "ZENODO_22641358|" + D.row_source_id[m]
    l[m] = "compilation_ref_list"
    return p, l


def extra_flags(D):
    import water_from_wb

    n = D.notes.fillna("")
    return {
        "flag_base_recipe_unreported": D.source_id.isin(["DAKS_56.2", "DAKS_491"]) & D.dataset_origin.eq("DL1029"),
        "flag_scm_type_unknown": D.source_id.eq("ZENODO_23438204") & D.other_scm.fillna(0).gt(0),
        "flag_depositor_excluded": D.source_id.eq("ZENODO_23432580") & n.str.contains("excluded_by_depositor=True"),
        "flag_replicate_stats_inconsistent": D.source_id.eq("MENDELEY_gz6xh68z3x_v2")
        & n.str.contains("arithmetic progression in this block: True"),
        "flag_water_derived_from_wb": water_from_wb.derivable(D),
    }
