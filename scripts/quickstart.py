"""The quickstart of README.md, line for line. Run from the repository root: python3 scripts/quickstart.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # not needed after `pip install`

import concretebench as cb

tests = cb.load_tests()                            # one row per independent test; flagged rows dropped
X, y = tests[cb.MIX + ["age_d"]], tests["fc_MPa"]  # mix in kg/m3 (NA = not reported), age in days; strength in MPa
groups = tests["paper_level_source"]               # keep each source on one side of a train/test split
print(f"{len(tests):,} tests, {groups.nunique():,} source groups, {len(cb.cite(tests))} deposits to credit")
