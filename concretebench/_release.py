"""The release whose data files the loader fetches on first use, with the SHA-256 of every file (the entries of SHA256SUMS).

Kept in step with SHA256SUMS by tests/test_concretebench.py.
"""
VERSION = "1.0.0"
REPOSITORY = "Elwyn921/ConcreteBench"
SHA256 = {
    "bcc_paper_licenses.csv": "4328938f35a497661d21bf8da54b6b9c2578da55b05ec21dc0e16317297c61ee",
    "dataset_copy_lookup.csv": "1f07e50f8eae248a0184dbb6681a3c109125e8b76cbfd9418853154e35701e9d",
    "deposits.csv": "67e0826dce9fb3c7cbf79fb1afe0bea227e319703f2480645a84d272ff1fd217",
    "legacy_columns.parquet": "351b9fa566b0e30bb707b2afe6485986de5aecd8c6e6ea4c13802cd977552448",
    "members.csv": "8edc44d1a83b75173798db100ae4ca5a599bd4c21f0a4021d2ab72bdab85dc32",
    "papers.csv": "6a63b97d21931c3e512dfe118530b4806d995172df414352fff21ef1dec84e74",
    "records_core.csv": "b1086aeadc443c4117274aa6d9bf32ed05b4d5f35ba453669bd719134f984d55",
    "records_core.parquet": "768245da7f05f5e7bcb66603b4ceeecac0bd6f80376a49c41a2cd7c7b2483933",
    "records_ext.csv": "b07849b726940787cbe8bbb3b8a02d138baac418760bd25dd540bdc774090924",
    "records_ext.parquet": "f2188e1598b9fb20d506f22d126fbc7042a295bb56ac36db44f870c22d349fe1",
    "scripts/apply_clean_rules.py": "2483f8533e2acac3252e161c263f375b84535839c16bca452e45234908220aae",
    "scripts/clean_rules.py": "4ad98bd23661061f4d2271106fdc86bef1d14c77ea4bbac1a49ff3f9141cdaad",
    "scripts/water_from_wb.py": "f21936145326f18d3c82de833d14da219d419cf309418213bcb36862aff76c9d",
    "sources.csv": "ff196c23ab86a31cb6f309647a27c9bcc8e6daa2e21308643ba7e950553b5e83",
}
