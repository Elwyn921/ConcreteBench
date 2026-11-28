"""Input / output locations for the release build. All inputs are read-only.

The published release lives in data/ (RELEASE). Everything else listed here is a *build input that is not distributed
with this repository* (see build/README.md for what each one is and why it is not public). No input location is written
in the code. Each one is read from a local JSON config that is not distributed (keys below); a missing key falls back to
a file under build_inputs/ (ignored by git), so a missing input fails with a FileNotFoundError that names the file.

Environment:
  CONCRETE_RELEASE_DIR   published release tables (written by the build)        default: data/
  CONCRETE_WORK_DIR      build intermediates (written)                           default: work/
  CONCRETE_BUILD_INPUTS  folder holding the build inputs                         default: build_inputs/
  CONCRETE_BUILD_CONFIG  JSON {key: path} for inputs kept elsewhere               default: <CONCRETE_BUILD_INPUTS>/paths.local.json

Config keys (default file name under CONCRETE_BUILD_INPUTS in brackets):
  v42_raw [earlier_raw/records.parquet]   v42_exp [earlier_dedup]   release_decision [release_decision.csv]
  source_map [source_map.csv]          bcc_doi_license [bcc_doi_crossref_license.csv]   marani_map [marani_s2_row_map.csv]
  row_paper_map [row_paper_map.csv]    geo_decomposition [raw_row_decomposition.csv]
  downloads_1027 [raw_downloads_2026-10-27]   downloads_1029 [raw_downloads_2026-10-29]
  library [Library]                    library_raw [library_raw]   library_metadata [library_metadata]
  bcc_csv [blended_cement_concrete_database.csv]
The keys v42_raw / v42_exp name the earlier internal build (4.2) whose raw table and de-duplication output are inputs here.
"""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                   # repository root


def _env(name, default):
    v = os.environ.get(name)
    return os.path.abspath(v) if v else default


RELEASE = _env("CONCRETE_RELEASE_DIR", os.path.join(ROOT, "data"))
WORK = _env("CONCRETE_WORK_DIR", os.path.join(ROOT, "work"))
INPUTS = _env("CONCRETE_BUILD_INPUTS", os.path.join(ROOT, "build_inputs"))
CONFIG = _env("CONCRETE_BUILD_CONFIG", os.path.join(INPUTS, "paths.local.json"))
_CFG = json.load(open(CONFIG)) if os.path.exists(CONFIG) else {}


def _in(key, default_name):
    v = _CFG.get(key)
    return os.path.abspath(v) if v else os.path.join(INPUTS, default_name)


V42_RAW = _in("v42_raw", os.path.join("earlier_raw", "records.parquet"))
V42_EXP = _in("v42_exp", "earlier_dedup")
RELEASE_DECISION = _in("release_decision", "release_decision.csv")
SOURCE_MAP = _in("source_map", "source_map.csv")
BCC_DOI_LICENSE = _in("bcc_doi_license", "bcc_doi_crossref_license.csv")
MARANI_MAP = _in("marani_map", "marani_s2_row_map.csv")
ROW_PAPER_MAP = _in("row_paper_map", "row_paper_map.csv")
GEO_DECOMP = _in("geo_decomposition", "raw_row_decomposition.csv")
DL1027 = _in("downloads_1027", "raw_downloads_2026-10-27")
DL1029 = _in("downloads_1029", "raw_downloads_2026-10-29")
DRIVE_LIB = _in("library", "Library")
DRIVE_BCC = _in("bcc_csv", "blended_cement_concrete_database.csv")
LIBRARY_RAW = _in("library_raw", "library_raw")              # original files of the earlier library collection, one folder per deposit
V3_META = _in("library_metadata", "library_metadata")         # its repository-metadata snapshots and retrieval manifest

# Build layers whose rows may enter the build (a whitelist). Rows of any other origin in the earlier raw table come from
# private plant records that are not distributed; stack_input.py drops them before any other step, and dedup.py refuses
# input that still contains them.
PUBLIC_BUILD_ORIGINS = {"V3", "V3_unparsed", "DL1027", "DL1029", "BCC", "BCC_benchmark",
                        "V2_public", "V2_external", "V2_public_upstream", "V2_external_upstream"}
# Build layers that may appear in the release (the earlier transcription layer is renamed "paper" or removed).
RELEASE_ORIGINS = {"V3", "V3_unparsed", "DL1027", "DL1029", "BCC", "BCC_benchmark", "paper"}


def build_inputs_available():
    """True when the non-public inputs needed by the build (and by the build-dependent tests) are reachable."""
    return all(os.path.exists(p) for p in (V42_RAW, V42_EXP, RELEASE_DECISION, MARANI_MAP, SOURCE_MAP))
