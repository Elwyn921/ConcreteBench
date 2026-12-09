"""Replicate statistics of five specimen-level sources: the two deposits marked flag_replicate_stats_inconsistent and
three sources used for comparison.

Per source:
(a) last-digit distribution of fc at the source's modal reporting precision (chi-square against uniform, largest digit
    share);
(b) median within-group coefficient of variation of fc over groups of at least three rows with the same mix and age,
    and the held-out R^2 of log fc from the source's own other columns (13 components, age, sub_source code; gradient-
    boosted trees, 5-fold random CV).

Reads only the published release (all five sources are in the CC BY package); writes replicate_statistics.csv next to
this script. Needs scipy and scikit-learn.

Usage (from the repository root): python3 -I validation/replicate_statistics/replicate_statistics.py
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import chisquare
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_predict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "build"))
import clean_rules  # the mix columns
import paths as build_paths  # where the release tables are (data/, or CONCRETE_RELEASE_DIR)

HERE = os.path.dirname(os.path.abspath(__file__))
MIX = clean_rules.MIX
#: label -> (dataset_origin, source_id, kind): the two flagged deposits ("flagged") and three specimen-level sources
#: used for comparison ("reference").
SOURCES = {
    "ConcreteXAI (ZENODO_10553470)": ("deposit", "ZENODO_10553470", "flagged"),
    "ULCC (MENDELEY_gz6xh68z3x_v2)": ("deposit", "MENDELEY_gz6xh68z3x_v2", "flagged"),
    "Field cubes (MENDELEY_9jds3s6bp6_v1)": ("deposit", "MENDELEY_9jds3s6bp6_v1", "reference"),
    "RILEM 3DP interlaboratory (ZENODO_12200570)": ("deposit", "ZENODO_12200570", "reference"),
    "Plant batches (ZENODO_23438204)": ("deposit", "ZENODO_23438204", "reference"),
}


def decimals(value):
    """Number of decimals of a value as reported (trailing zeros dropped)."""
    s = f"{value:.6f}".rstrip("0").rstrip(".")
    return len(s.split(".")[1]) if "." in s else 0


def check(name, kind, x):
    """Both statistics on the rows `x` of one source."""
    fc = x.fc_MPa.values
    # (a) last digit at the modal reporting precision
    n_decimals = np.array([decimals(v) for v in fc])
    k = int(pd.Series(n_decimals).mode().iloc[0])
    selected = fc[n_decimals == k]  # values reported at the modal precision only
    digits = np.round(selected * 10**k).astype(np.int64) % 10
    counts = np.bincount(digits, minlength=10)
    counts = counts[1:] if k > 0 else counts  # trailing zeros were stripped: last digit is 1-9 when k > 0
    chi = chisquare(counts)
    # (b) group CV over identical mix + age (+ sub_source for strength-only sources); map(str) writes NA as "nan" with
    # any pandas version (astype(str) keeps NA as missing from pandas 3 on, which would drop those rows from the groups)
    key = x[MIX].round(2).map(str).agg("|".join, axis=1) + "#" + x.age_d.map(str)
    if x[MIX].notna().sum().sum() == 0:
        key = key + "#" + x.sub_source.map(str)
    g = x.groupby(key).fc_MPa
    cv = (g.std() / g.mean())[g.size() >= 3]
    # held-out R^2 of log fc from the source's own columns
    features = x[[c for c in MIX + ["age_d"] if x[c].nunique() > 1]].fillna(-1.0).copy()
    features["sub"] = pd.factorize(x.sub_source.map(str))[0]
    y = np.log(x.fc_MPa.values)
    model = HistGradientBoostingRegressor(max_iter=300, random_state=0)
    predicted = cross_val_predict(model, features.values, y, cv=KFold(5, shuffle=True, random_state=0))
    r2 = 1 - np.sum((y - predicted) ** 2) / np.sum((y - y.mean()) ** 2)
    return dict(
        source=name,
        kind=kind,
        rows=len(x),
        modal_decimals=k,
        rows_at_modal_precision=int(len(selected)),
        last_digit_counts=";".join(map(str, counts)),
        chi2_p=float(chi.pvalue),
        max_digit_share=round(counts.max() / counts.sum(), 3),
        groups_ge3=int(len(cv)),
        median_group_cv=round(float(cv.median()), 4) if len(cv) else np.nan,
        heldout_r2=round(float(r2), 3),
        features=",".join(features.columns),
    )


def main():
    records = pd.read_parquet(os.path.join(build_paths.RELEASE, "records_core.parquet"))  # row order as in the build
    results = []
    for name, (origin, source_id, kind) in SOURCES.items():
        x = records[records.dataset_origin.eq(origin) & records.source_id.eq(source_id)].copy()
        results.append(check(name, kind, x))
    table = pd.DataFrame(results)
    table.to_csv(os.path.join(HERE, "replicate_statistics.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 40)
    print(table.drop(columns=["features"]).to_string())


if __name__ == "__main__":
    main()
