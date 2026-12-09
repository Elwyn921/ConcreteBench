"""Fill rules applied to the raw rows before de-duplication (they fill "not reported" with 0 where a source's convention allows).

    from clean_rules import clean
    D2, diag = clean(D)        # D = raw records (DataFrame, untouched); D2 = copy with rules applied + new columns

Pure function: no file I/O, deterministic. Sources are named by their release source_node ("deposit::<source_id>").
Rules (rationale in the comments next to each source list below):
  1  gp2 (Sudan mix-design reports): admixture text in notes 'additive=' -> sp kg/m3
  2  SCM NA -> 0 except the 3 class-C sources; 8150177 metakaolin other_scm -> calcined_clay
  3  coarse_agg NA -> 0 for mortar / UHPC / SIFCON rows; sp NA -> 0 by source-level rule (exceptions listed below)
Only rows that carry at least one kg/m3 component in raw ("mix rows") are filled; strength-only rows stay all-NA.
New columns: scm_known, sp_known, core_complete, clean_flags (';'-separated tags of what the rules did to the row).
"""
import re
import numpy as np
import pandas as pd

MIX = ["cement", "slag", "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm", "water", "sp",
       "coarse_agg", "fine_agg", "inert_filler", "activator"]
SCM = ["slag", "fly_ash", "silica_fume", "limestone", "calcined_clay", "other_scm"]
CORE = ["cement", "water", "fine_agg", "coarse_agg", "sp"]

GP2 = "deposit::MENDELEY_gp2nvxn6zg_v1"
# class C: SCM present but amount/type unknown -> keep NA, scm_known False, exclude tag scm_unknown
SCM_C = {"deposit::MENDELEY_7chtgrwkv3_v2", "deposit::MENDELEY_n6g74dcgvm_v1", "deposit::MENDELEY_545xsxk8h7_v1"}
MK_TO_CC = "deposit::ZENODO_8150177"         # other_scm is metakaolin (notes 'other_scm=metakaolin', 1482/1482 rows)
# coarse NA -> 0: families without coarse aggregate + sources that explicitly have none (class D for coarse)
COARSE0_FAMILIES = {"mortar", "UHPC"}
COARSE0_SOURCES = {"deposit::ZENODO_11211974"}    # SIFCON (slurry-infiltrated fibre concrete), family 'fiber'
# sp: sources whose sp column is entirely NA but were judged "no SP used" (OPC / old mixes / geopolymer)
SP0_ALLNA = {"deposit::FIGSHARE_21431478", "deposit::MENDELEY_hpnrd55h4c_v2", "deposit::GITHUB_Moutamanro_ConcreteML_53c38ad28183",
             "deposit::MENDELEY_2myr3k8n4g_v1", "deposit::MENDELEY_ksvb32cvw6_v1"}
# sp NA kept NA although the source reports SP elsewhere: SCC with SP given as % without basis (Unal), and UHPC rows
SP_KEEP_NA = {"deposit::ZENODO_23397622_ext", "deposit::ZENODO_23397622_core", "deposit::MENDELEY_545xsxk8h7_v1"}
SP_KEEP_NA_FAMILIES = {"UHPC"}

# ---------------------------------------------------------------- rule 1: gp2 admixture text
# product density (kg/L). Naphthalene-type listed by the project lead -> 1.20 (Sikament R-2004 PDS: 1.200 at 20 C);
# polycarboxylate -> 1.08 (no product in gp2 could be identified as PCE); unknown -> 1.15 + tag sp_density_assumed.
PRODUCTS = [  # (regex on lower-cased text, standard name, density, density_class)
    (r"(sikament.{0,4}r?\s*-?\s*2004|\br\s*-?\s*2004)", "Sikament R2004", 1.20, "naphthalene(listed)"),
    (r"sp\s*-?\s*901", "SP901", 1.20, "naphthalene(listed)"),
    (r"sp\s*-?\s*801\b", "SP801", 1.20, "naphthalene(listed)"),
    (r"(sp\s*-?\s*43[02]|\b43[02]\b)", "Conplast SP432", 1.20, "naphthalene(listed)"),
    (r"(conplast|complast|consplat|complsat|coplast|caplast|\brp\s*364|\brb\s*264|\b264\b|sp\s*-?\s*3[37]7)", "Conplast*", 1.20,
     "naphthalene(listed: Conplast class)"),
    (r"r\s*-?\s*2002", "Sikament R2002", 1.15, "unknown"),
    (r"163\s*m?", "Sikament 163M", 1.15, "unknown"),
    (r"8600", "Euro Plast / Flocrete EP 8600", 1.15, "unknown"),
    (r"ld\s*80", "Rheobuild LD80", 1.15, "unknown"),
    (r"(rh?e+o?\s*-?\s*b(ui|u)?a?i?ld|reho\s*build|rehobuild|rheobuaile|kemia\s*crete\s*850|basf\s*-\s*850|build\s*850)",
     "Rheobuild 850", 1.15, "unknown"),
    (r"\blc?d\s*10", "LD10", 1.15, "unknown"),
    (r"[ji]y\s*-?\s*4", "JY-4 pump-aiding", 1.15, "unknown"),
    (r"(sp\s*gold|sd2\s*-\s*gold)", "SP Gold", 1.15, "unknown"),
    (r"sd\s*-?\s*2", "Chryso SD-2", 1.15, "unknown"),
    (r"(cico\s*fluid|\bg\s*150)", "Cicofluid G150", 1.15, "unknown"),
    (r"x\s*-?\s*mix\s*hpn", "X-Mix HPN", 1.15, "unknown"),
    (r"x\s*-?\s*mix\s*rps", "X-Mix RPS", 1.15, "unknown"),
    (r"x\s*-?\s*mix", "X-Mix", 1.15, "unknown"),
    (r"kem\s*flow", "Kemflow 2008R", 1.15, "unknown"),
    (r"prok(e|me)n?m?\s*2008", "Prokem 2008", 1.15, "unknown"),
    (r"r\s*2008", "R2008", 1.15, "unknown"),
    (r"traplast", "Traplast SR/RX", 1.15, "unknown"),
    (r"plastment|plastiment|rx\s*-\s*(sr|xr|rs)|\brx\b", "Plastiment RX", 1.15, "unknown"),
    (r"sikament\s*sr", "Sikament SR.XR", 1.15, "unknown"),
    (r"cf\s*555", "CF555", 1.15, "unknown"),
    (r"tsen\s*934", "TSEN934", 1.15, "unknown"),
    (r"fdn\s*-?\s*5", "SP FDN-5", 1.15, "unknown"),
    (r"8800", "BASF 8800E", 1.15, "unknown"),
    (r"petaflow", "Petaflow F101", 1.15, "unknown"),
    (r"(sptjm|sbtjm)", "SBTJM R-11", 1.15, "unknown"),
    (r"plastacrete", "Plastacrete", 1.15, "unknown"),
    (r"(pentron|panatarhit|subote|sp\s*102|sp\s*701|sp\s*40\b|sp\s*-?\s*g\s*ms|sp\s*8001|\bcci\b)", None, 1.15, "unknown"),
]
NUM = r"(\d+\.\d+|\.\d+|\d+)"
# A 'lit' dose >= 2.0 is read as litres per m3, not per 100 kg cement: doses cluster at 0.3-1.65 L/100 kg, then jump to
# 2.3-4.875, which equal 0.6-1.3 x cement/100 (e.g. 4.875 = 1.3 x 375/100, 3.5 at cement 350, 3.75 at cement 375) and
# match texts that say 'lit/m3' explicitly. Set to None to apply the header unit literally.
LIT_PER_M3_MIN = 2.0


def _product(part):
    t = part.lower()
    for rx, name, dens, cls in PRODUCTS:
        m = re.search(rx, t)
        if m:
            nm = name if name else re.sub(r"\s+", " ", m.group(0).strip()).upper()
            if name == "Conplast*":
                code = re.search(r"(sp\s*-?\s*3[37]7|rp\s*364|rb\s*264|wp\s*400|\b264\b|s\s*-\s*r|super\s*-\s*r|sp\s*-\s*r)", t)
                nm = "Conplast " + (re.sub(r"\s+", "", code.group(0)).upper() if code else "?")
                if "wp" in nm.lower(): return nm, dens, cls  # waterproofer, kept in the admixture total
            return nm, dens, cls
    stripped = re.sub(r"(type|dos(age)?|lit|\*|[\d.%:\-]|\s)+", " ", t).strip()
    return (("unnamed: " + stripped) if stripped else "unnamed"), 1.15, "unknown"


def _unit_after(s):
    s = s.strip().lower()
    if re.match(r"^m\s*l\s*/\s*m3", s): return "ml/m3"
    if re.match(r"^l\w*\s*/\s*m3", s): return "lit/m3"
    if re.match(r"^l(it|\b|\s|$)", s) or re.match(r"^l\s*lit", s): return "lit"
    if re.match(r"^%", s) or re.match(r"^of\s+cement", s): return "%"
    if re.match(r"^kg", s): return "kg"
    return None


def _parse_part(part):
    """-> (dose, unit or None) for one admixture of the free text; dose None = unparsable."""
    t = part.strip()
    m = re.search(r"dos(?:age)?\b[\s.*:]*" + NUM, t, flags=re.I)
    if m:
        g = m.group(1)
        # 'dos .8': the separator class swallowed the decimal point -> put it back
        if "." not in g and t[m.start(1) - 1] == "." and not t[m.start(1) - 2].isdigit(): g = "." + g
        # unit right after the number (allow 'lit', 'lit/m3', '%', 'kg', '1.25l lit')
        return float(g), _unit_after(t[m.end():])
    # number immediately followed by a unit
    m = re.search(r"(?<![A-Za-z0-9.])" + NUM + r"\s*(m\s*l\s*/\s*m3|l\w*\s*/\s*m3|lit|l\b|%|kg|of\s+cement)", t, flags=re.I)
    if m:
        return float(m.group(1)), _unit_after(t[m.start(2):])
    # trailing number after a separator: 'Plastacrete - 1.875'
    m = re.search(r"[-*:]\s*" + NUM + r"\s*$", t)
    if m:
        return float(m.group(1)), None
    return None, None


def parse_additive(text):
    """Free text of 'Additive Type & Dosage (/100 kg of cement)' -> list of components dicts."""
    parts = re.split(r"\s*&\s*|\s+and\s+", text.strip(), flags=re.I)
    # '.4%plastment rx-sr .75%of sikament 163m': two '%' doses without separator -> split before the 2nd dose
    pp = []
    for p in parts:
        if len(re.findall(NUM + r"\s*%", p)) >= 2: pp.extend(re.split(r"\s+(?=(?:\d+\.\d+|\.\d+|\d+)\s*%)", p))
        else: pp.append(p)
    parts = pp
    comps = []
    for p in parts:
        if not p.strip(): continue
        dose, unit = _parse_part(p)
        name, dens, cls = _product(p)
        comps.append(dict(part=p.strip(), product=name, dose=dose, unit=unit, density=dens, dclass=cls))
    # an admixture without unit inherits the unit stated elsewhere in the same text ('X dos .8 & Y dos .5 lit')
    units = [c["unit"] for c in comps if c["unit"]]
    for c in comps:
        c["unit_src"] = "stated" if c["unit"] else None
        if c["unit"] is None and c["dose"] is not None and units:
            c["unit"], c["unit_src"] = units[-1], "shared_in_text"
    return comps


def gp2_sp(texts, cement):
    """texts: Series of raw additive text (NaN = no admixture); cement kg/m3. Returns (sp Series, tags Series, table)."""
    parsed = {t: parse_additive(t) for t in texts.dropna().unique()}
    # product -> units stated somewhere (for unit-less doses)
    stated = {}
    for comps in parsed.values():
        for c in comps:
            if c["unit_src"] == "stated": stated.setdefault(c["product"], set()).add(c["unit"])
    sp = pd.Series(np.nan, index=texts.index); tags = pd.Series("", index=texts.index)
    rows = []
    for t, comps in parsed.items():
        tg = {"gp2_sp_converted"}
        for c in comps:
            if c["dose"] is None: tg.add("sp_unparsed"); continue
            if c["unit"] is None:
                if "lit" in stated.get(c["product"], set()) and not c["product"].startswith("unnamed"):
                    c["unit"], c["unit_src"] = "lit", "inferred_same_product"; tg.add("sp_unit_inferred")
                else:
                    c["unit"], c["unit_src"] = "lit", "assumed"; tg.add("sp_unit_assumed")
            if c["unit"] == "lit" and LIT_PER_M3_MIN is not None and c["dose"] >= LIT_PER_M3_MIN:
                # 'Dos 3.75 lit' at cement 375 = 1.0 L/100 kg; the same sheets also write '3.75 lit/m3' explicitly
                c["unit"], c["unit_src"] = "lit/m3", c["unit_src"] + "+read_per_m3(dose>=%g)" % LIT_PER_M3_MIN
                tg.add("sp_lit_read_as_per_m3")
            if c["unit"] in ("lit/m3", "ml/m3"): tg.add("sp_per_m3")
            if c["dclass"] == "unknown" and c["unit"] in ("lit", "lit/m3", "ml/m3"): tg.add("sp_density_assumed")
        idx = texts.index[texts.eq(t)]
        if "sp_unparsed" in tg:
            val = pd.Series(np.nan, index=idx); tg.discard("gp2_sp_converted")
        else:
            val = pd.Series(0.0, index=idx)
            for c in comps:
                cem = cement[idx]
                if c["unit"] == "lit": v = c["dose"] * cem / 100 * c["density"]
                elif c["unit"] == "lit/m3": v = c["dose"] * c["density"] + 0 * cem
                elif c["unit"] == "ml/m3": v = c["dose"] / 1000 * c["density"] + 0 * cem
                elif c["unit"] in ("%", "kg"): v = c["dose"] / 100 * cem      # % of cement / kg per 100 kg cement
                val = val + v
        sp[idx] = val.round(3); tags[idx] = ";".join(sorted(tg))
        rows.append(dict(additive_text=t, n_rows=len(idx), tags=";".join(sorted(tg)),
                         parsed=" + ".join(f"{c['product']}|dose={c['dose']}|unit={c['unit']}({c['unit_src']})|rho={c['density']}({c['dclass']})"
                                           for c in comps),
                         sp_kg_median=float(np.nanmedian(sp[idx])) if sp[idx].notna().any() else np.nan,
                         sp_over_cement_pct_median=float(np.nanmedian(sp[idx] / cement[idx] * 100)) if sp[idx].notna().any() else np.nan))
    none = texts.isna()
    sp[none] = 0.0; tags[none] = "gp2_sp_none_reported"
    rows.append(dict(additive_text="<empty>", n_rows=int(none.sum()), tags="gp2_sp_none_reported", parsed="no admixture -> sp=0",
                     sp_kg_median=0.0, sp_over_cement_pct_median=0.0))
    return sp, tags, pd.DataFrame(rows).sort_values("n_rows", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------- main
def clean(D):
    """D: raw records. Returns (D2, diag) where diag is a dict of DataFrames."""
    D2 = D.copy()
    node = pd.Series(np.where(D.dataset_origin.eq("BCC_benchmark"),
                              D.dataset_origin + "::" + D.source_id + "::" + D.row_source_id.astype(str),
                              D.dataset_origin + "::" + D.source_id), index=D.index)
    src = D.dataset_origin + "::" + D.source_id
    mixrow = D[MIX].notna().any(axis=1)
    tags = {i: [] for i in D.index}
    def tag(mask, t):
        for i in D.index[mask]: tags[i].append(t)
    diag = {}

    # ---- rule 1: gp2 admixture text -> sp kg/m3
    g = src.eq(GP2)
    txt = D.notes[g].str.extract(r"additive=(.*?); coarse_type=", expand=False)
    txt = txt.where(~txt.fillna("nan").str.strip().str.lower().isin(["nan", "", "none"]))
    sp_g, tg_g, tab = gp2_sp(txt, D.cement[g])
    D2.loc[g, "sp"] = sp_g
    conv = g & tg_g.reindex(D.index).fillna("").str.contains("gp2_sp_converted")
    D2.loc[conv, "flag_unit_converted"] = "1.0"
    for i, t in tg_g.items():
        if t: tags[i].extend(t.split(";"))
    diag["gp2_sp_conversion"] = tab

    # ---- rule 2: SCM
    # 2a mapping false-NA: 8150177 other_scm is metakaolin -> calcined_clay
    mk = src.eq(MK_TO_CC) & D.notes.fillna("").str.contains("other_scm=metakaolin") & D.calcined_clay.isna()
    D2.loc[mk, "calcined_clay"] = D.other_scm[mk]; D2.loc[mk, "other_scm"] = 0.0
    tag(mk, "mk_other_to_cc")
    # 2b NA -> 0 except class C
    cC = src.isin(SCM_C)
    fill_scm = mixrow & ~cC
    filled_cols = []
    for c in SCM:
        m = fill_scm & D2[c].isna()
        D2.loc[m, c] = 0.0
        filled_cols.append(m.rename(c))
    F = pd.concat(filled_cols, axis=1)
    anyf = F.any(axis=1)
    for i in D.index[anyf]: tags[i].append("scm_na0:" + ",".join(c for c in SCM if F.at[i, c]))
    tag(cC & mixrow, "scm_unknown_C")

    # ---- rule 3: coarse aggregate
    c0 = mixrow & D.coarse_agg.isna() & (D.material_family.isin(COARSE0_FAMILIES) | src.isin(COARSE0_SOURCES))
    D2.loc[c0, "coarse_agg"] = 0.0; D2.loc[c0, "flag_mortar"] = "1.0"
    tag(c0, "coarse_na0")
    # ---- rule 3: sp (gp2 handled by rule 1)
    sp_nonna_node = D.sp.notna().groupby(node).any()
    has_sp_col = node.map(sp_nonna_node).fillna(False).astype(bool)
    keep = src.isin(SP_KEEP_NA) | D.material_family.isin(SP_KEEP_NA_FAMILIES) | src.eq(GP2)
    s0 = mixrow & D.sp.isna() & ~keep & (has_sp_col | src.isin(SP0_ALLNA))
    D2.loc[s0, "sp"] = 0.0
    tag(s0 & has_sp_col, "sp_na0_source_reports_sp"); tag(s0 & ~has_sp_col, "sp_na0_no_sp_source")

    # ---- new columns
    D2["scm_known"] = D2[SCM].notna().all(axis=1) & ~cC
    D2["sp_known"] = D2.sp.notna()
    D2["core_complete"] = D2[CORE].notna().all(axis=1)
    D2["clean_flags"] = pd.Series({i: ";".join(v) if v else None for i, v in tags.items()})

    # ---- diagnostics: per-source summary of what changed
    ch = pd.DataFrame({"node": node, "family": D.material_family, "mixrow": mixrow,
                       "scm_filled": anyf, "mk_moved": mk, "coarse_filled": c0, "sp_filled": s0,
                       "gp2_sp_set": g & D2.sp.notna(), "sp_na_after": mixrow & D2.sp.isna(),
                       "coarse_na_after": mixrow & D2.coarse_agg.isna(), "scm_unknown": cC & mixrow})
    S = ch.groupby("node").agg(rows=("mixrow", "size"), mix_rows=("mixrow", "sum"), scm_filled=("scm_filled", "sum"),
                               mk_moved=("mk_moved", "sum"), coarse_filled=("coarse_filled", "sum"), sp_filled=("sp_filled", "sum"),
                               gp2_sp_set=("gp2_sp_set", "sum"), sp_na_after=("sp_na_after", "sum"),
                               coarse_na_after=("coarse_na_after", "sum"), scm_unknown=("scm_unknown", "sum"),
                               family=("family", lambda s: s.mode().iloc[0]))
    S = S[(S.drop(columns=["rows", "mix_rows", "family"]) > 0).any(axis=1)].sort_values("rows", ascending=False)
    diag["clean_rules_by_source"] = S.reset_index()
    return D2, diag
