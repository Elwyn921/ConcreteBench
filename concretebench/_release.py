"""The release whose data files the loader fetches on first use, with the SHA-256 of every file (the entries of
SHA256SUMS).

Kept in step with SHA256SUMS by tests/test_concretebench.py.
"""

VERSION = "1.0.1"
REPOSITORY = "Elwyn921/ConcreteBench"
SHA256 = {
    "bcc_paper_licenses.csv": "4328938f35a497661d21bf8da54b6b9c2578da55b05ec21dc0e16317297c61ee",
    "dataset_copy_lookup.csv": "7309b786b65cca6eb9bb3a5509f4de4adcfc8895738ddc9028db0e9a7c053ace",
    "deposits.csv": "d78ada63b073bba55d7d40bd8173d1c3243b7f9e1b01d2fa4000a9f3082cb9b7",
    "members.csv": "869e85e1a6ad6329fe5cf7167193acfebf22568fc074b22818ab3bf615c3fb2a",
    "papers.csv": "2db884d86f69e763e5e6ada2a8818915b3ec0434602f6c0dd7347191260f420f",
    "records_core.csv": "ff31b82803f99cda62da4ca04acb32df2f71e62a619e56779c378aeed1f6f14e",
    "records_core.parquet": "facba0739382c46f617d72707c3f4129aa271ddd02edb9ca93a866aabf477e42",
    "records_ext.csv": "561b1cfa1662e718b5759abf035d513f262131f014c0f1ee0375dd0d189400d8",
    "records_ext.parquet": "9cdb75255af434a0909fb543ef60480e8ab669b07e0e2da790f2cee849906cdb",
    "scripts/apply_clean_rules.py": "2483f8533e2acac3252e161c263f375b84535839c16bca452e45234908220aae",
    "scripts/clean_rules.py": "314336b8c6db22bbe304aceffd00d68c42cf6d157c88c8f76d24fab00dfe2c19",
    "scripts/water_from_wb.py": "f21936145326f18d3c82de833d14da219d419cf309418213bcb36862aff76c9d",
    "sources.csv": "18f2d6f9d97ceda511cb032839162240282f6c82dc32ffc16ff821fb2c812627",
}
