"""Step 7: the build's internal identifiers -> the public identifiers of the release. Identifiers only; values are copied.

Steps 0-6 work with the identifiers of their inputs: the record ids of the earlier build and its build-layer codes in
dataset_origin / source_node. These take part in the ordering and tie-breaks of the de-duplication and of the copy ledger,
so they stay unchanged inside the build. assemble.py, catalog.py and ledger.py write their tables with these identifiers
to work/release_internal/ and work/copy_ledger/; this step writes the release (CONCRETE_RELEASE_DIR) and
validation/copy_ledger/ from them:

  record_id         R + 6 digits, numbered in the row order of the assembled table (work/release_all_rows.parquet, i.e.
                    before the split into records_core / records_ext); also members.representative_record_id.
                    work/record_id_map.csv keeps the correspondence for the build-dependent tests; it is not released.
  dataset_origin    the build layers of the deposit files (DEPOSIT_LAYERS) -> "deposit"; BCC, BCC_benchmark, paper unchanged
  source_node       "<layer>::<source_id>" -> "deposit::<source_id>" for those layers, and the same replacement in every id
                    built from it: paper_level_source "node:...", papers.nodes, sources.source_node, the dataset and
                    family ids of dataset_copy_lookup.csv and of validation/copy_ledger/
  dropped columns   records: library_table_file, library_table_id, library_row, legacy_source_id;
                    sources.csv: legacy_source_id; deposits.csv: candidate_id

obs_cluster, source_cluster, the row order and every other value are copied unchanged (CSV tables are read and written as
text, the record tables from their parquet files). The fill rules (clean_rules.py) match the public source keys;
clean_internal() runs them on rows that still carry the internal layer codes.
Usage: python3 -I build/relabel.py
"""

import os, re, sys, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import paths as P

# build layers whose rows come from deposit files (earlier library, its tables parsed later, the two download batches)
DEPOSIT_LAYERS = ("V3", "V3_unparsed", "DL1027", "DL1029")
DEPOSIT = "deposit"
_NODE = re.compile(r"(?<![\w.-])(?:V3_unparsed|V3|DL1027|DL1029)::")
DROP = {
    "records": ["library_table_file", "library_table_id", "library_row", "legacy_source_id"],
    "sources": ["legacy_source_id"],
    "deposits": ["candidate_id"],
}
RECORD_MAP = os.path.join(P.WORK, "record_id_map.csv")
INTERNAL_LEDGER = os.path.join(P.WORK, "copy_ledger")
# id columns of the copy-ledger tables (all other columns hold no node or dataset id)
LEDGER_IDS = {
    "families_single_link.csv": ["source_node", "family"],
    "families_hub_non_transitive.csv": ["source_node", "family"],
    "genealogy_edges_dataset.csv": ["copy_dataset", "upstream_dataset"],
    "sankey_dataset_bucket_rep.csv": ["dataset", "rep_dataset"],
    "top10_pairs_by_bucket.csv": ["dataset", "rep_dataset"],
}


def origin(s):
    """dataset_origin: internal build layer -> public value."""
    return s.where(~s.isin(DEPOSIT_LAYERS), DEPOSIT)


def node(x):
    """A source node, or any text holding source nodes ("node:<node>", "<node>;<node>", "<node> (n); ..."): public form."""
    return _NODE.sub(DEPOSIT + "::", x) if isinstance(x, str) else x


def nodes(s):
    return s.map(node)


def clean_internal(D):
    """clean_rules.clean on rows that carry internal layer codes: the rules are written for the public source keys."""
    import clean_rules

    C, diag = clean_rules.clean(D.assign(dataset_origin=origin(D.dataset_origin)))
    C["dataset_origin"] = D.dataset_origin.values
    return C, diag


def record_map():
    """internal record id -> public record id (written by main())."""
    M = pd.read_csv(RECORD_MAP, dtype=str)
    return dict(zip(M.record_id_internal, M.record_id))


def _csv(name):
    return pd.read_csv(os.path.join(P.INTERNAL_RELEASE, name), dtype=str, keep_default_na=False)


def _write_csv(T, folder, name):
    T.to_csv(os.path.join(folder, name), index=False)


def main():
    os.makedirs(P.RELEASE, exist_ok=True)
    # ------------------------------------------------------------ record ids: row order of the assembled table
    order = pd.read_parquet(os.path.join(P.WORK, "release_all_rows.parquet"), columns=["record_id", "source_node"])
    assert order.record_id.is_unique
    rid = dict(zip(order.record_id, [f"R{i:06d}" for i in range(1, len(order) + 1)]))
    pd.DataFrame({"record_id_internal": list(rid), "record_id": list(rid.values())}).to_csv(RECORD_MAP, index=False)
    internal_nodes = set(order.source_node)
    assert len({node(n) for n in internal_nodes}) == len(internal_nodes), "two source nodes get the same public id"

    # ------------------------------------------------------------ record tables
    n_rows = 0
    for k in ["core", "ext"]:
        T = pd.read_parquet(os.path.join(P.INTERNAL_RELEASE, f"records_{k}.parquet")).drop(columns=DROP["records"])
        T["record_id"] = T.record_id.map(rid)
        T["dataset_origin"] = origin(T.dataset_origin)
        T["source_node"] = nodes(T.source_node)
        T["paper_level_source"] = nodes(T.paper_level_source)
        assert T.record_id.notna().all()
        n_rows += len(T)
        T.to_parquet(os.path.join(P.RELEASE, f"records_{k}.parquet"), index=False)
        T.to_csv(os.path.join(P.RELEASE, f"records_{k}.csv"), index=False)
    assert n_rows == len(rid)

    # ------------------------------------------------------------ companion tables (read and written as text)
    M = _csv("members.csv")
    M["record_id"] = M.record_id.map(rid)
    M["representative_record_id"] = M.representative_record_id.map(lambda v: rid[v] if v else v)
    M["source_node"] = nodes(M.source_node)
    M["paper_level_source"] = nodes(M.paper_level_source)
    _write_csv(M, P.RELEASE, "members.csv")
    PA = _csv("papers.csv")
    PA["nodes"] = nodes(PA.nodes)
    _write_csv(PA, P.RELEASE, "papers.csv")
    S = _csv("sources.csv").drop(columns=DROP["sources"])
    S["source_node"] = nodes(S.source_node)
    S["dataset_origin"] = origin(S.dataset_origin)
    _write_csv(S, P.RELEASE, "sources.csv")
    _write_csv(_csv("deposits.csv").drop(columns=DROP["deposits"]), P.RELEASE, "deposits.csv")
    shutil.copyfile(
        os.path.join(P.INTERNAL_RELEASE, "bcc_paper_licenses.csv"), os.path.join(P.RELEASE, "bcc_paper_licenses.csv")
    )
    L = _csv("dataset_copy_lookup.csv")
    for c in [
        "dataset",
        "main_representative_datasets_of_its_copies",
        "family_single_link",
        "family_hub_non_transitive",
    ]:
        L[c] = nodes(L[c])  # dataset ids and family ids are source nodes
    _write_csv(L, P.RELEASE, "dataset_copy_lookup.csv")

    # ------------------------------------------------------------ validation/copy_ledger
    out = os.path.join(P.VALIDATION, "copy_ledger")
    os.makedirs(out, exist_ok=True)
    for name in sorted(os.listdir(INTERNAL_LEDGER)):
        src = os.path.join(INTERNAL_LEDGER, name)
        if name.endswith(".csv"):
            T = pd.read_csv(src, dtype=str, keep_default_na=False)
            for c in LEDGER_IDS.get(name, []):
                T[c] = nodes(T[c])
            _write_csv(T, out, name)
        else:
            shutil.copyfile(src, os.path.join(out, name))
    print("records", n_rows, "| source nodes", len(internal_nodes), "| written to", P.RELEASE, "and", out)


if __name__ == "__main__":
    main()
