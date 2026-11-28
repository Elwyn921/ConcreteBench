"""Two forensic checks for suspected generated / non-physical replicate data (evidence for flag_replicate_stats_inconsistent).
(a) last-digit distribution of fc at each source's reporting precision (chi-square vs uniform, max deviation);
(b) held-out R^2 of fc from the source's own other columns (13 components, age, sub_source code; GBDT, 5-fold random CV),
    plus the median within-group CV (same mix and age). R^2 -> 1 with replicate CV far below lab replicates is the
    generative-model fingerprint; physical replicates of one mix typically differ by a few per cent.
Reads only the published release (all five sources are in the CC BY package).
Usage (from the repository root): python3 -I validation/synthetic_forensics/forensics.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "build"))
import numpy as np, pandas as pd
from scipy.stats import chisquare
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import cross_val_predict, KFold
import paths as P, clean_rules

MIX = clean_rules.MIX
D = pd.read_parquet(os.path.join(P.RELEASE, "records_core.parquet"))     # raw values; row order as in the build input
SRC = {"ConcreteXAI (ZENODO_10553470)": ("V3_unparsed", "ZENODO_10553470", "suspect"),
       "ULCC (MENDELEY_gz6xh68z3x_v2)": ("DL1029", "MENDELEY_gz6xh68z3x_v2", "suspect"),
       "Field cubes (MENDELEY_9jds3s6bp6_v1)": ("V3", "MENDELEY_9jds3s6bp6_v1", "real"),
       "RILEM 3DP interlaboratory (ZENODO_12200570)": ("DL1027", "ZENODO_12200570", "real"),
       "Plant batches (ZENODO_23438204)": ("DL1029", "ZENODO_23438204", "real")}


def ndec(v):
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return len(s.split(".")[1]) if "." in s else 0


out = []
for name, (o, s, kind) in SRC.items():
    x = D[D.dataset_origin.eq(o) & D.source_id.eq(s)].copy()
    fc = x.fc_MPa.values
    nd = np.array([ndec(v) for v in fc]); k = int(pd.Series(nd).mode().iloc[0])
    sel = fc[nd == k]                                       # values reported at the modal precision only
    dig = (np.round(sel * 10 ** k).astype(np.int64) % 10)
    cnt = np.bincount(dig, minlength=10)
    cnt = cnt[1:] if k > 0 else cnt                         # trailing zeros were stripped: last digit is 1-9 when k > 0
    chi = chisquare(cnt)
    # group CV over identical mix + age (+ sub_source for strength-only sources)
    key = x[MIX].round(2).astype(str).agg("|".join, axis=1) + "#" + x.age_d.astype(str)
    if x[MIX].notna().sum().sum() == 0: key = key + "#" + x.sub_source.astype(str)
    g = x.groupby(key).fc_MPa
    cv = (g.std() / g.mean())[g.size() >= 3]
    feats = [c for c in MIX + ["age_d"] if x[c].nunique() > 1]
    F = x[feats].fillna(-1.0).copy(); F["sub"] = pd.factorize(x.sub_source.astype(str))[0]
    y = np.log(x.fc_MPa.values)
    p = cross_val_predict(HistGradientBoostingRegressor(max_iter=300, random_state=0), F.values, y, cv=KFold(5, shuffle=True, random_state=0))
    r2 = 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)
    out.append(dict(source=name, kind=kind, rows=len(x), modal_decimals=k, rows_at_modal_precision=int(len(sel)), last_digit_counts=";".join(map(str, cnt)),
                    chi2_p=float(chi.pvalue), max_digit_share=round(cnt.max() / cnt.sum(), 3), groups_ge3=int(len(cv)),
                    median_group_cv=round(float(cv.median()), 4) if len(cv) else np.nan, heldout_r2=round(float(r2), 3),
                    features=",".join(F.columns)))
T = pd.DataFrame(out); T.to_csv(os.path.join(HERE, "forensics.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40); print(T.drop(columns=["features"]).to_string())
