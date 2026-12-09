#!/bin/sh
# One-command rebuild of the release from the earlier raw table + the 2026-10-29 deposits. ~1 min. Inputs are read-only.
# Needs the non-public build inputs (build/README.md); locations come from the CONCRETE_* variables in build/paths.py.
#   sh build/run_all.sh            (from the repository root; PY=<python3 with pandas, pyarrow, scipy, scikit-learn, openpyxl>)
# Writes: $CONCRETE_WORK_DIR (default work/), $CONCRETE_RELEASE_DIR (default data/),
#         $CONCRETE_VALIDATION_DIR/new_sources and /copy_ledger (default validation/).
set -e
cd "$(dirname "$0")/.."
PY="${PY:-python3}"
W="${CONCRETE_WORK_DIR:-$PWD/work}"; mkdir -p "$W"
export CONCRETE_WORK_DIR="$W"
$PY -I build/parse_new_sources.py                                      # 2026-10-29 deposits -> raw-table schema
$PY -I build/stack_input.py                                            # public rows of the raw table + new rows + corrections
DEDUP_MODE=earlier DEDUP_OUT="$W/dedup_earlier_rules_all_layers" DEDUP_INPUT="$W/raw_public_all_layers.parquet" $PY -I build/dedup.py > "$W/dedup_earlier_rules_all_layers.log"
DEDUP_MODE=earlier DEDUP_OUT="$W/dedup_earlier_rules_public" DEDUP_INPUT="$W/raw_public.parquet"   $PY -I build/dedup.py > "$W/dedup_earlier_rules_public.log"
DEDUP_MODE=release DEDUP_OUT="$W/dedup_release_rules_no_new"  DEDUP_INPUT="$W/raw_public.parquet"   $PY -I build/dedup.py > "$W/dedup_release_rules_no_new.log"
DEDUP_MODE=release DEDUP_OUT="$W/dedup_release"        DEDUP_INPUT="$W/raw_release_input.parquet" $PY -I build/dedup.py > "$W/dedup_release.log"
$PY -I build/assemble.py "$W/dedup_release"                            # -> work/release_internal/ (internal identifiers)
$PY -I build/catalog.py
$PY -I build/counts.py
$PY -I validation/new_sources/kcheck.py > /dev/null
$PY -I validation/copy_ledger/ledger.py > /dev/null                    # -> work/copy_ledger/
$PY -I build/relabel.py                                                # public identifiers -> release, validation/copy_ledger
