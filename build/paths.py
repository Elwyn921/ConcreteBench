"""Input / output locations for the release build. All inputs are read-only.

The published release lives in data/ (RELEASE). Everything else listed here is a *build input that is not distributed
with this repository* (see build/README.md for what each one is and why it is not public). No input location is written
in the code. Each one is read from a local JSON config that is not distributed (keys below); a missing key falls back to
a file under build_inputs/ (ignored by git), so a missing input fails with a FileNotFoundError that names the file.

Environment:
  CONCRETE_RELEASE_DIR   published release tables (written by the build)        default: data/
  CONCRETE_WORK_DIR      build intermediates (written)                           default: work/
  CONCRETE_VALIDATION_DIR  validation tables written by the build (new_sources/, copy_ledger/)   default: validation/
  CONCRETE_BUILD_INPUTS  folder holding the build inputs                         default: build_inputs/
  CONCRETE_BUILD_CONFIG  JSON {key: path} for inputs kept elsewhere               default: <CONCRETE_BUILD_INPUTS>/paths.local.json

Config keys (default file name under CONCRETE_BUILD_INPUTS in brackets):
  earlier_raw [earlier_raw/records.parquet]   earlier_dedup [earlier_dedup]   release_decision [release_decision.csv]
  source_map [source_map.csv]          bcc_doi_license [bcc_doi_crossref_license.csv]   marani_map [marani_s2_row_map.csv]
  row_paper_map [row_paper_map.csv]    geo_decomposition [raw_row_decomposition.csv]
  downloads_1027 [raw_downloads_2026-10-27]   downloads_1029 [raw_downloads_2026-10-29]
  library [Library]                    library_raw [library_raw]   library_metadata [library_metadata]
  bcc_csv [blended_cement_concrete_database.csv]

The end of this file holds the names fixed by the inputs: column names and values of the earlier raw table that the
build has to match, kept verbatim in one place.
"""

import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # repository root


def _env(name, default):
    v = os.environ.get(name)
    return os.path.abspath(v) if v else default


RELEASE = _env("CONCRETE_RELEASE_DIR", os.path.join(ROOT, "data"))
WORK = _env("CONCRETE_WORK_DIR", os.path.join(ROOT, "work"))
VALIDATION = _env("CONCRETE_VALIDATION_DIR", os.path.join(ROOT, "validation"))
# the release tables with the build's internal identifiers (relabel.py writes RELEASE from them)
INTERNAL_RELEASE = os.path.join(WORK, "release_internal")
INPUTS = _env("CONCRETE_BUILD_INPUTS", os.path.join(ROOT, "build_inputs"))
CONFIG = _env("CONCRETE_BUILD_CONFIG", os.path.join(INPUTS, "paths.local.json"))
_CFG = json.load(open(CONFIG)) if os.path.exists(CONFIG) else {}


def _in(key, default_name):
    v = _CFG.get(key)
    return os.path.abspath(v) if v else os.path.join(INPUTS, default_name)


EARLIER_RAW = _in("earlier_raw", os.path.join("earlier_raw", "records.parquet"))
EARLIER_DEDUP = _in("earlier_dedup", "earlier_dedup")
RELEASE_DECISION = _in("release_decision", "release_decision.csv")
SOURCE_MAP = _in("source_map", "source_map.csv")
BCC_DOI_LICENSE = _in("bcc_doi_license", "bcc_doi_crossref_license.csv")
MARANI_MAP = _in("marani_map", "marani_s2_row_map.csv")
ROW_PAPER_MAP = _in("row_paper_map", "row_paper_map.csv")
GEO_DECOMP = _in("geo_decomposition", "raw_row_decomposition.csv")
DL1027 = _in("downloads_1027", "raw_downloads_2026-10-27")
DL1029 = _in("downloads_1029", "raw_downloads_2026-10-29")
BCC_CSV = _in("bcc_csv", "blended_cement_concrete_database.csv")
# the earlier library collection; its original files (one folder per deposit); its repository-metadata snapshots and
# retrieval manifest
LIBRARY = _in("library", "Library")
LIBRARY_RAW = _in("library_raw", "library_raw")
LIBRARY_METADATA = _in("library_metadata", "library_metadata")

# Build layers whose rows may enter the build (a whitelist). Rows of any other origin in the earlier raw table come from
# private plant records that are not distributed; stack_input.py drops them before any other step, and dedup.py refuses
# input that still contains them.
PUBLIC_BUILD_ORIGINS = {
    "V3",
    "V3_unparsed",
    "DL1027",
    "DL1029",
    "BCC",
    "BCC_benchmark",
    "V2_public",
    "V2_external",
    "V2_public_upstream",
    "V2_external_upstream",
}
# dataset_origin values of the release (relabel.py merges the build layers of the deposit files into "deposit"; the
# earlier transcription layer is renamed "paper" or removed).
RELEASE_ORIGINS = {"deposit", "BCC", "BCC_benchmark", "paper"}


def build_inputs_available():
    """True when the non-public inputs needed by the build (and by the build-dependent tests) are reachable."""
    return all(os.path.exists(p) for p in (EARLIER_RAW, EARLIER_DEDUP, RELEASE_DECISION, MARANI_MAP, SOURCE_MAP))


# ---------------------------------------------------------------- names fixed by the inputs
# The inputs keep the names the earlier build gave them. The build matches these literals here and nowhere else.
# Columns of the earlier raw table (and of the geopolymer decomposition, which points into it), renamed on reading to
# the names they carry in the release: the acquisition batch and the earlier library's table pointers.
INPUT_COLUMNS = {
    "v42_part": "build_part",
    "v3_table_file": "library_table_file",
    "v3_table_id": "library_table_id",
    "v3_row": "library_row",
}
# Acquisition batches of the earlier raw table -> release names; the one other value is the earlier library collection.
BUILD_PART_NAMES = {
    "drive_unparsed": "earlier_library_parsed_later",
    "downloads_1027": "download_2026-10-27",
    "downloads_1029": "download_2026-10-29",
}
EARLIER_LIBRARY = "earlier_library"
# Markers that open lineage_note in the earlier raw table (input text, released verbatim in lineage_note): all rows of
# ZENODO_10553470 (flag_replicate_stats_inconsistent) and 300 of the 600 rows of ZENODO_4620872 (flag_augmented). Rows
# carrying either come last when dedup.py picks the representative of an observation cluster.
LINEAGE_MARK_REPLICATE_STATS = "SUSPECTED SYNTHETIC"
LINEAGE_MARK_AUGMENTED = "SUSPECTED AUGMENTED"
# The script stored with the earlier de-duplication output (its md5 is recorded in work/stack_input.json).
EARLIER_DEDUP_SCRIPT = os.path.join(EARLIER_DEDUP, "build_v42_exp.py")


def rename_input(D):
    """A table of the earlier raw table's schema as read -> release names of its columns and acquisition batches."""
    D = D.rename(columns=INPUT_COLUMNS)
    if "build_part" in D:
        part = D["build_part"]
        other = set(part.dropna()) - set(BUILD_PART_NAMES)
        assert len(other) <= 1, other  # the earlier library collection
        D["build_part"] = part.map(BUILD_PART_NAMES).fillna(EARLIER_LIBRARY).where(part.notna(), None)
    return D
