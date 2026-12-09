"""ConcreteBench: public concrete compressive-strength records, de-duplicated, with provenance and lineage.

    import concretebench as cb
    tests = cb.load_tests()  # one row per independent test, flagged rows dropped, grouping keys included

Where the data come from (see `data_dir`): the `data=` argument, else the environment variable CONCRETEBENCH_DATA,
else the data/ folder of a clone of the repository, else a per-user cache filled on first use from the release tag on
GitHub (only the files a call needs; each checked against the SHA-256 shipped with the package). Only pandas and
pyarrow are needed.

The plausibility marks of the release are computed by the submodule `concretebench.plausibility`.
"""

from . import _release
from ._data import DataChecksumError, DataDownloadError, cache_dir, data_dir
from ._loader import DEFAULT_DROP_FLAGS, GROUP_KEYS, MIX, cite, load_rows, load_table, load_tests

__version__ = _release.VERSION

__all__ = [
    "DEFAULT_DROP_FLAGS",
    "GROUP_KEYS",
    "MIX",
    "DataChecksumError",
    "DataDownloadError",
    "__version__",
    "cache_dir",
    "cite",
    "data_dir",
    "load_rows",
    "load_table",
    "load_tests",
]
