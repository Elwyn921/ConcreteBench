"""Addition to the fill rules, applied after clean_rules.clean (by the build and by apply_clean_rules.py).

water_from_wb: rows whose notes carry 'binder_total_kg_m3=<x>' and a reported w/b (wb_reported) get
water = w/b x binder (Zenodo 22641358, RILEM TC 306-CFR: composition given as total binder + w/(c+b)); tag 'water_from_wb'.
Raw values in the release keep water = NA; flag_water_derived_from_wb marks these rows.
"""
import numpy as np, pandas as pd


def binder_total(D):
    return pd.to_numeric(D.notes.fillna("").str.extract(r"binder_total_kg_m3=([0-9.]+)", expand=False), errors="coerce")


def derivable(D):
    b = binder_total(D); w = pd.to_numeric(D.wb_reported, errors="coerce")
    return D.water.isna() & b.gt(0) & w.gt(0)


def derive(D2):
    m = derivable(D2)
    D2 = D2.copy()
    D2.loc[m, "water"] = (pd.to_numeric(D2.wb_reported, errors="coerce") * binder_total(D2))[m]
    cf = D2.clean_flags.fillna("")
    D2.loc[m, "clean_flags"] = (cf[m] + ";water_from_wb").str.strip(";")
    return D2
