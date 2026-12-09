"""Stage 4: deposits.csv (acquisition date, file md5, licence snapshot, attribution) and sources.csv (one row per source_node),
with the build's internal identifiers, in work/release_internal/ (relabel.py writes the release from them).

Local copies of every deposit are fingerprinted so that a later withdrawal (cf. ZENODO_21708174) can be documented.
Usage: python3 -I build/catalog.py
"""

import os, sys, glob, hashlib, json, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import paths as P
import new_sources_config as NSC

# wording of the compiler's working notes that the released text does not use (metadata_text_en.csv rewrites it)
PROCESS_TEXT = (
    r"(?i)\bsuspected\b|\bregistry\b|registration|to be (?:checked|confirmed)|post-generation|decision 20\d\d"
    r"|by the compiler"
)
SKIP_EXT = {".jpg", ".png", ".jpeg"}


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files_in(d):
    out = []
    for root, _, fs in os.walk(d):
        if "/unzipped" in root:
            continue  # zips are fingerprinted as archives
        for f in sorted(fs):
            if f.startswith(".") or f in ("DOWNLOAD_RECORD.txt", "_metadata_snapshot.json", "README_DOWNLOAD_NOTES.md"):
                continue
            if os.path.splitext(f)[1].lower() in SKIP_EXT:
                continue
            out.append(os.path.join(root, f))
    return out


def rel_snapshot(p):
    """Which repository-metadata snapshot documents the licence (written to deposits.csv). The snapshots themselves are build
    inputs and are not distributed."""
    for root, label in [
        (P.DL1029, "repository metadata snapshot taken at download (2026-10-29)"),
        (P.DL1027, "repository metadata snapshot taken at download (2026-10-27)"),
        (os.path.join(P.LIBRARY, "01_data"), "repository metadata snapshot of the earlier library collection"),
    ]:
        if p.startswith(root + os.sep):
            return label
    return "repository metadata snapshot"


def to_english(OUT):
    """Free-text cells that the licence registry holds as working notes in Chinese (tier_reason, upstream_caveat, parts of
    attribution_text / creators / pub_year) are replaced by their English versions from build/metadata_text_en.csv, keyed by
    column and SHA-1 of the original text. A registry text without an entry stops the build."""
    T = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "metadata_text_en.csv"))
    OUT = OUT.copy()
    for col, g in T.groupby("column"):
        m = dict(zip(g.source_sha1, g.text_en))
        OUT[col] = OUT[col].map(
            lambda v: m.get(hashlib.sha1(v.encode("utf-8")).hexdigest(), v) if isinstance(v, str) else v
        )
    for col in ["tier_reason", "upstream_caveat", "pub_year"]:
        left = OUT[col].dropna().astype(str)
        left = left[left.str.contains(r"[\u4e00-\u9fff]")]
        assert left.empty, f"{col}: {len(left)} cells without an English version in metadata_text_en.csv"
    for col in ["tier_reason", "upstream_caveat", "ingest_reason", "local_copy", "licence_snapshot"]:
        left = OUT[col].dropna().astype(str)
        left = left[left.str.contains(PROCESS_TEXT)]
        assert left.empty, f"{col}: {len(left)} cells with working-note wording, e.g. {left.iloc[0][:120]!r}"
    return OUT


def locate(dep, source_ids=()):
    """-> (kind, local paths, licence snapshot path, acquired date)"""
    c = glob.glob(os.path.join(P.DL1029, f"SH*_{dep}"))
    if c:
        return "download_2026-10-29", files_in(c[0]), os.path.join(c[0], "_metadata_snapshot.json"), "2026-10-29"
    c = [
        d
        for d in glob.glob(os.path.join(P.DL1027, "*"))
        if os.path.isdir(d)
        and (os.path.basename(d).startswith(dep.replace("_v1", "")) or os.path.basename(d) in source_ids)
    ]
    if c:
        return "download_2026-10-27", sum((files_in(x) for x in c), []), None, "2026-10-27"
    d = os.path.join(P.LIBRARY_RAW, dep)
    if os.path.isdir(d):
        snap = os.path.join(P.LIBRARY_METADATA, "api_snapshots", dep + ".json")
        return "earlier library collection", files_in(d), snap if os.path.exists(snap) else None, None
    if dep == "ZENODO_18080351":
        return "BCC csv as downloaded", [P.BCC_CSV], None, None
    if dep.startswith("DOI_"):  # article tables: values transcribed by the compiler, no data file
        return "values transcribed from the article (no data file)", [], None, None
    if dep == "MENDELEY_5wkxzmzwnz_v2":
        return "deposit files not obtained (only an earlier transcription, removed)", [], None, None
    return "not found locally", [], None, None


def main():
    RD = pd.read_csv(P.RELEASE_DECISION)
    RD["ingest_status"] = "ingested"
    RD["candidate_id"] = None
    RD["acquired_date"] = None
    DEP = pd.concat([RD, pd.DataFrame(NSC.NEW_DEPOSITS)], ignore_index=True)
    # acquisition dates of the earlier library's deposits from its retrieval manifest
    fm = pd.read_csv(os.path.join(P.LIBRARY_METADATA, "file_manifest.csv"))
    library_date = fm.groupby("source_id").retrieved_at_utc.min().str[:10]
    rows = []
    SRC = (
        pd.read_parquet(os.path.join(P.WORK, "release_all_rows.parquet"), columns=["deposit_id", "source_id"])
        .groupby("deposit_id")
        .source_id.agg(set)
    )
    for _, r in DEP.iterrows():
        kind, fs, snap, date = locate(r.deposit_id, SRC.get(r.deposit_id, set()))
        if date is None and r.deposit_id in library_date:
            date = library_date[r.deposit_id]
        if date is None and fs:
            date = (
                datetime.datetime.fromtimestamp(min(os.path.getmtime(f) for f in fs), datetime.timezone.utc).strftime(
                    "%Y-%m-%d"
                )
                + " (file mtime)"
            )
        rows.append(
            dict(
                deposit_id=r.deposit_id,
                local_copy=kind,
                n_files=len(fs),
                bytes=int(sum(os.path.getsize(f) for f in fs)),
                files_md5=";".join(f"{os.path.basename(f)}:{md5(f)}" for f in fs),
                licence_snapshot=rel_snapshot(snap)
                if snap
                else f"licence checked {r.get('checked_date')} (source in tier_reason)",
                acquired_date=r.acquired_date if isinstance(r.acquired_date, str) else date,
            )
        )
    FP = pd.DataFrame(rows)
    keep = [
        "deposit_id",
        "candidate_id",
        "repository",
        "url",
        "doi_or_url",
        "title",
        "creators",
        "pub_year",
        "license_as_stated",
        "license_class",
        "release_tier",
        "tier_reason",
        "ingest_status",
        "ingest_reason",
        "attribution_text",
        "upstream_caveat",
        "checked_date",
    ]
    OUT = DEP[[c for c in keep if c in DEP]].merge(FP, on="deposit_id")
    R = pd.read_parquet(
        os.path.join(P.WORK, "release_all_rows.parquet"),
        columns=["deposit_id", "source_node", "obs_cluster", "is_representative", "source_cluster", "license_class"],
    )
    st = R.groupby("deposit_id").agg(
        rows_raw=("source_node", "size"),
        rows_representative=("is_representative", "sum"),
        source_nodes=("source_node", "nunique"),
    )
    OUT = OUT.merge(st, left_on="deposit_id", right_index=True, how="left").fillna(
        {"rows_raw": 0, "rows_representative": 0, "source_nodes": 0}
    )
    gone = OUT.ingest_status.eq("ingested") & OUT.candidate_id.isna() & OUT.rows_raw.eq(0)
    OUT.loc[gone, "ingest_status"] = "removed_from_scope"
    OUT.loc[gone, "ingest_reason"] = (
        "only present as a transcription in an earlier library version (removed in this release); "
        "the original deposit files were never obtained"
    )
    OUT = to_english(OUT)
    os.makedirs(P.INTERNAL_RELEASE, exist_ok=True)
    OUT.to_csv(os.path.join(P.INTERNAL_RELEASE, "deposits.csv"), index=False)

    # ---------------------------------------------------------------- sources.csv (source_node level)
    SR = pd.read_csv(os.path.join(P.WORK, "dedup_release", "source_rank.csv"))
    D = pd.read_parquet(
        os.path.join(P.WORK, "raw_release_input.parquet"), columns=["dataset_origin", "source_id", "source_level_src"]
    )
    R2 = pd.read_parquet(os.path.join(P.WORK, "release_all_rows.parquet"))
    g = R2.groupby("source_node")
    S = pd.DataFrame(
        {
            "dataset_origin": g.dataset_origin.first(),
            "source_id": g.source_id.first(),
            "deposit_id": g.deposit_id.first(),
            "license_class": g.license_class.first(),
            "rows_raw": g.size(),
            "rows_representative": g.is_representative.sum(),
            "source_cluster": g.source_cluster.agg(lambda s: s.mode().iloc[0]),
            "material_family": g.material_family.agg(lambda s: s.mode().iloc[0] if s.notna().any() else None),
            "rows_with_paper_id": g.paper_id.agg(lambda s: int(s.notna().sum())),
            "n_papers": g.paper_id.nunique(),
            "flag_unsplit_compilation": g.flag_unsplit_compilation.any(),
        }
    )
    leg = g.legacy_source_id.first()
    S["legacy_source_id"] = leg
    key = pd.Series(np.where(leg.notna(), leg, S.index), index=S.index)  # internal key for rank / level lookups
    lvl = D.assign(node=D.dataset_origin + "::" + D.source_id).groupby("node").source_level_src.first()
    S["origin_type"] = key.map(lambda n: lvl.get("::".join(n.split("::")[:2])))
    rk = SR.assign(src=SR.dataset_origin + "::" + SR.source_id).set_index("src")
    S["source_rank"] = key.map(lambda n: rk["rank"].get("::".join(n.split("::")[:2])))
    S["rank_reason"] = key.map(lambda n: rk["rank_reason"].get("::".join(n.split("::")[:2])))
    up = {
        "V3_unparsed::MENDELEY_85r7bh4zsz_v1": "Marani et al. 2020, Materials 13:4757, Table S2 (810 real rows; 810/810 rows)",
        "V3::MENDELEY_98583gp5hp_v1": "Marani et al. 2020, Materials 13:4757, Table S2 (810/810 rows)",
        "V3::ZENODO_15473351": "Marani et al. 2020 Table S2 fc>=100 subset (631 rows -> 593 S2 rows) + 287 rows of unknown origin",
        "V3::ZENODO_21051633": "Marani et al. 2020 Table S2 fc>=120, no slag/FA/LS/NS subset (155 rows) + 395 rows of unknown origin",
        "DL1027::ZENODO_15313953": "ZENODO_7805018 (Torres 2023 AAC)",
        "DL1027::ZENODO_23397622_core": "ZENODO_10569517 (Safhi SCC) isDerivedFrom",
        "DL1027::ZENODO_23397622_ext": "ZENODO_10569517 (Safhi SCC) isDerivedFrom",
        "V3::FIGSHARE_7028369": "UCI Yeh 1998",
        "DL1027::PLOSONE_Tran2021_GGBFS": "BCC 10.1016/j.cemconcomp.2007.01.001",
        "DL1029::MENDELEY_3ph7nk4jzz_v1": "contains UCI Yeh 1998 + Yeh 2007 (1,133 rows stripped before ingest)",
    }
    S["upstream"] = S.index.map(
        lambda n: (
            up.get(n)
            or (
                "BCC (same DOI)"
                if n.startswith("BCC_benchmark::")
                else (
                    "earlier transcription rows (median aggregate)"
                    if n.split("::")[0] in ("V2_public", "V2_external")
                    else None
                )
            )
        )
    )
    S["attribution_text"] = S.deposit_id.map(OUT.set_index("deposit_id").attribution_text)
    S["license_as_stated"] = S.deposit_id.map(OUT.set_index("deposit_id").license_as_stated)
    S.index.name = "source_node"
    S.reset_index().to_csv(os.path.join(P.INTERNAL_RELEASE, "sources.csv"), index=False)
    # DOI -> Crossref licence of the 260 BCC source articles (ext package), copied as published
    pd.read_csv(P.BCC_DOI_LICENSE).to_csv(os.path.join(P.INTERNAL_RELEASE, "bcc_paper_licenses.csv"), index=False)
    print("deposits", len(OUT), "with local files", int((OUT.n_files > 0).sum()), "| sources", len(S))
    print(OUT.groupby(["release_tier", "ingest_status"]).size())
    print(OUT[OUT.n_files == 0][["deposit_id", "local_copy"]].to_string())


if __name__ == "__main__":
    main()
