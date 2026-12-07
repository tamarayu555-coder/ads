"""
Pipeline data dan analisis yang mereplikasi notebook FP_ADS_3_diperbaiki.ipynb.

Modul ini tidak bergantung pada Streamlit, sehingga dipakai oleh:
  - compute_results.py  (menghitung semua hasil analisis berat sekali, disimpan ke results/)
  - dashboard Streamlit (memuat data master untuk grafik interaktif + hasil yang tersimpan)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

BASE = Path(__file__).parent
DATA_DIR = BASE / "data"
RESULTS_DIR = BASE / "results"

TABLES = ["Transaction", "User", "Item", "Mode", "Type", "Continent", "Region", "Country", "City"]
WILAYAH = ["Bali", "Malang", "Yogyakarta"]
MODE_ORDER = ["Couples", "Family", "Friends", "Solo", "Business"]
GEO_ORDER = ["Indonesia", "Asia (non-Indonesia)", "Australia & Oceania", "Europe", "America", "Africa"]
ERA_ORDER = ["Pra-pandemi", "Pandemi", "Pemulihan"]
GROUP_ORDER = ["Star Attraction", "Potential / Hidden Gem", "Needs Improvement", "Lower Priority"]
KOLOM_CEK = ["UserId", "AttractionId", "VisitYear", "VisitMonth", "VisitModeId", "Rating"]
RANDOM_STATE = 42


# ---------------------------------------------------------------------------
# Load, integrasi, deduplikasi, feature engineering
# ---------------------------------------------------------------------------
def load_raw() -> dict[str, pd.DataFrame]:
    return {t: pd.read_excel(DATA_DIR / f"{t}.xlsx") for t in TABLES}


def tambah_geo(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    if "Origin" not in data.columns:
        data["Origin"] = np.select(
            [data["Country"] == "Indonesia", data["Country"].isin(["Unclassified", "Asia", "Europe", "-"])],
            ["Domestik", "Tidak Diketahui"], default="Internasional")
    data["GeoGroup"] = np.select(
        [data["Country"].eq("Indonesia"), data["Origin"].eq("Tidak Diketahui"), data["Continent"].eq("Asia")],
        ["Indonesia", "Tidak diketahui", "Asia (non-Indonesia)"], default=data["Continent"].astype(str))
    return data


def feature_engineering(df: pd.DataFrame) -> pd.DataFrame:
    m = df.copy()
    m["Date"] = pd.to_datetime({"year": m["VisitYear"], "month": m["VisitMonth"], "day": 1})
    m["Era"] = np.select([m["Date"] < "2020-03-01", m["Date"] < "2022-01-01"], ["Pra-pandemi", "Pandemi"], default="Pemulihan")
    m["Era"] = pd.Categorical(m["Era"], categories=ERA_ORDER, ordered=True)
    m["Origin"] = np.select([m["Country"] == "Indonesia", m["Country"].isin(["Unclassified", "Asia", "Europe", "-"])],
                            ["Domestik", "Tidak Diketahui"], default="Internasional")
    m["Destination"] = m["AttractionCityId"].map({1: "Bali", 2: "Malang", 3: "Yogyakarta"})
    m["Rating_Group"] = pd.cut(m["Rating"], bins=[0, 2, 3, 5], labels=["Rendah (1-2)", "Sedang (3)", "Tinggi (4-5)"]).astype(str)
    m["HighRating"] = (m["Rating"] >= 4).astype(int)
    m["VisitQuarter"] = "Q" + (((m["VisitMonth"] - 1) // 3) + 1).astype(str)
    for c in ["Country", "Continent", "Attraction", "AttractionAddress", "AttractionType", "VisitMode"]:
        m[c] = m[c].astype(str)
    return tambah_geo(m)


def build_master(raw: dict | None = None) -> dict:
    raw = raw or load_raw()
    trans = raw["Transaction"].copy()
    user = raw["User"][["UserId", "CountryId", "ContenentId"]].copy()
    item, mode, atype = raw["Item"].copy(), raw["Mode"].copy(), raw["Type"].copy()
    continent, country = raw["Continent"].copy(), raw["Country"][["CountryId", "Country"]].copy()

    used = {"Transaction": trans, "User": user, "Item": item, "Mode": mode, "Type": atype,
            "Continent": continent, "Country": country}
    quality = pd.DataFrame({"Tabel": list(used), "Baris": [x.shape[0] for x in used.values()],
                            "Kolom": [x.shape[1] for x in used.values()],
                            "Missing value": [int(x.isna().sum().sum()) for x in used.values()],
                            "Duplikasi": [int(x.duplicated().sum()) for x in used.values()]})
    raw_shapes = pd.DataFrame({"Tabel": TABLES, "Baris": [raw[t].shape[0] for t in TABLES],
                               "Kolom": [raw[t].shape[1] for t in TABLES]})

    country["Country_clean"] = country["Country"].astype(str).str.strip().replace(
        {"NIGERIA": "Nigeria", "Asia": "Unclassified", "Europe": "Unclassified", "-": "Unclassified"})
    fk = [("Transaction.UserId → User", trans.UserId, user.UserId),
          ("Transaction.AttractionId → Item", trans.AttractionId, item.AttractionId),
          ("Transaction.VisitMode → Mode", trans.VisitMode, mode.VisitModeId),
          ("Item.AttractionTypeId → Type", item.AttractionTypeId, atype.AttractionTypeId),
          ("User.ContenentId → Continent", user.ContenentId, continent.ContenentId),
          ("User.CountryId → Country", user.CountryId, country.CountryId)]
    fk_df = pd.DataFrame([(n, len(c), int((~c.isin(p)).sum())) for n, c, p in fk], columns=["Relasi", "Nilai dicek", "Orphan"])

    user_data = (user.merge(country[["CountryId", "Country_clean"]], on="CountryId", how="left")
                 .merge(continent, on="ContenentId", how="left"))
    item_data = item.merge(atype, on="AttractionTypeId", how="left")
    df_merge = (trans.rename(columns={"VisitMode": "VisitModeId"})
                .merge(user_data, on="UserId", how="left").merge(item_data, on="AttractionId", how="left")
                .merge(mode, on="VisitModeId", how="left")
                .rename(columns={"Country_clean": "Country", "Contenent": "Continent", "ContenentId": "ContinentId"}))

    ym = pd.to_datetime(dict(year=df_merge.VisitYear, month=df_merge.VisitMonth, day=1))
    n_claim = int(((ym >= "2022-10-01") & (ym <= "2023-01-01")).sum())

    dup = df_merge.duplicated(subset=KOLOM_CEK, keep="first")
    master_full = feature_engineering(df_merge)
    master_full["is_excess_dup"] = dup.values
    master_dedup = master_full.loc[~dup.values].reset_index(drop=True)
    return {"full": master_full, "dedup": master_dedup, "quality": quality, "raw_shapes": raw_shapes,
            "fk": fk_df, "n_claim": n_claim}


# ---------------------------------------------------------------------------
# Agregasi
# ---------------------------------------------------------------------------
def dest_level(m: pd.DataFrame) -> pd.DataFrame:
    if m.empty:
        return pd.DataFrame()
    d = (m.groupby(["AttractionId", "Attraction", "AttractionType", "Destination"])
         .agg(n_review=("Rating", "size"), rating_mean=("Rating", "mean"), rating_sd=("Rating", "std"),
              pct_rating5=("Rating", lambda s: (s == 5).mean() * 100),
              pct_rating_low=("Rating", lambda s: (s <= 2).mean() * 100),
              pct_high=("Rating", lambda s: (s >= 4).mean() * 100),
              pct_domestik=("Origin", lambda s: (s == "Domestik").mean() * 100),
              n_user=("UserId", "nunique")).reset_index())
    d["se"] = d.rating_sd / np.sqrt(d.n_review)
    d["ci95_low"], d["ci95_high"] = d.rating_mean - 1.96 * d.se, d.rating_mean + 1.96 * d.se
    return d


def destination_summary(m: pd.DataFrame) -> pd.DataFrame:
    if m.empty:
        return pd.DataFrame()
    return (m.groupby("Destination")
            .agg(n_attraction=("AttractionId", "nunique"), n_review=("Rating", "size"), n_user=("UserId", "nunique"),
                 rating_mean=("Rating", "mean"), rating_median=("Rating", "median"), rating_sd=("Rating", "std"),
                 pct_rating5=("Rating", lambda s: (s == 5).mean() * 100),
                 pct_rating_low=("Rating", lambda s: (s <= 2).mean() * 100),
                 pct_high=("Rating", lambda s: (s >= 4).mean() * 100))
            .reindex([w for w in WILAYAH if w in set(m.Destination)]).reset_index())


def classify(n, r, pop_cut, rating_cut):
    hp, hr = n >= pop_cut, r >= rating_cut
    if hp and hr:
        return "Star Attraction"
    if hr:
        return "Potential / Hidden Gem"
    if hp:
        return "Needs Improvement"
    return "Lower Priority"


def affinity_simple(m: pd.DataFrame, kota: str):
    """Sel 93 notebook: Affinity Index level transaksi."""
    d = m[m.Destination == kota]
    tab = pd.crosstab(d["Attraction"], d["VisitMode"])
    aff = tab.div(tab.sum(axis=1), axis=0).div(d["VisitMode"].value_counts(normalize=True), axis=1)
    cols = [c for c in MODE_ORDER if c in aff.columns]
    return aff[cols], tab[cols]


# ---------------------------------------------------------------------------
# Uji chi-square (sel 99 notebook)
# ---------------------------------------------------------------------------
def uji_chi2(tab: pd.DataFrame, nama: str, n_perm: int = 2000, seed: int = 42):
    tab = tab.loc[tab.sum(axis=1) > 0, tab.sum(axis=0) > 0]
    chi2, p, dof, exp = chi2_contingency(tab)
    n = tab.to_numpy().sum()
    r, c = tab.shape
    v = np.sqrt(chi2 / (n * min(r - 1, c - 1)))
    pct_small = (exp < 5).mean() * 100
    p_perm = np.nan
    if pct_small > 10:
        rng = np.random.default_rng(seed)
        rows = np.repeat(np.arange(r), tab.sum(axis=1).to_numpy())
        cols = np.concatenate([np.repeat(np.arange(c), tab.iloc[i].to_numpy()) for i in range(r)])
        lebih = 0
        for _ in range(n_perm):
            perm = np.zeros((r, c))
            np.add.at(perm, (rows, rng.permutation(cols)), 1)
            if chi2_contingency(perm)[0] >= chi2:
                lebih += 1
        p_perm = (lebih + 1) / (n_perm + 1)
    resid = (tab - exp) / np.sqrt(exp)
    ringkas = {"Uji": nama, "n": int(n), "Chi2": round(float(chi2), 1), "df": int(dof), "p_value": float(p),
               "p_permutasi": p_perm, "Cramers_V": round(float(v), 3), "Min_Expected": round(float(exp.min()), 2),
               "Pct_Expected_<5": round(float(pct_small), 1)}
    return ringkas, resid, tab


def kekuatan(v: float) -> str:
    return "sangat lemah" if v < 0.1 else "lemah" if v < 0.2 else "sedang" if v < 0.3 else "kuat"
