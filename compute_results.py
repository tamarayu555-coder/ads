"""
Menghitung ulang seluruh hasil analisis notebook FP_ADS_3_diperbaiki.ipynb dan menyimpannya ke folder results/.

Jalankan sekali (± 2–4 menit):   python compute_results.py
Dashboard akan menjalankan skrip ini otomatis bila folder results/ belum ada.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd

from pipeline import (GEO_ORDER, MODE_ORDER, RANDOM_STATE, RESULTS_DIR, WILAYAH, build_master, classify,
                      dest_level, uji_chi2)

warnings.filterwarnings("ignore")
OUT: dict[str, pd.DataFrame] = {}
META: dict = {}


def save(name: str, df: pd.DataFrame):
    df = df.copy()
    df.columns = [str(c) if not isinstance(c, tuple) else "__".join(map(str, c)) for c in df.columns]
    if df.index.name is not None or not isinstance(df.index, pd.RangeIndex):
        df.index = df.index.map(str) if not isinstance(df.index, pd.MultiIndex) else df.index
    OUT[name] = df


def main():
    b = build_master()
    full, dedup = b["full"], b["dedup"]

    # -- Sensitivitas kandidat duplikasi (sel 52) --------------------------
    def rs(d, label):
        return (d.groupby("Destination").agg(n_record=("Rating", "size"), n_user=("UserId", "nunique"),
                                             rating_mean=("Rating", "mean"),
                                             pct_rating_high=("Rating", lambda s: (s >= 4).mean() * 100))
                .assign(Versi=label).reset_index())
    save("sensitivitas_dup", pd.concat([rs(full, "Seluruh transaksi"), rs(dedup, "Tanpa kandidat duplikasi")], ignore_index=True))

    # -- Matriks performa (sel 83, 89) -------------------------------------
    dest = dest_level(dedup)
    mp, mr = dest.n_review.median(), dest.rating_mean.median()
    dest["Performance_Group"] = [classify(n, r, mp, mr) for n, r in zip(dest.n_review, dest.rating_mean)]
    parts = []
    for kota, g in dest.groupby("Destination"):
        g = g.copy()
        pc, rc = g.n_review.median(), g.rating_mean.median()
        g["Regional_Group"] = [classify(n, r, pc, rc) for n, r in zip(g.n_review, g.rating_mean)]
        g["Regional_Median_Review"], g["Regional_Median_Rating"] = pc, rc
        parts.append(g)
    dest = pd.concat(parts).sort_values("AttractionId").reset_index(drop=True)
    save("dest", dest)
    META.update(median_pop=float(mp), median_rating=float(mr))

    # -- Uji cell 100: user_df -----------------------------------------------
    user_df = (dedup.groupby("UserId").agg(n_tx=("Rating", "size"), rating_mean=("Rating", "mean"),
                                           n_dest=("AttractionId", "nunique"), Continent=("Continent", "first"),
                                           Origin=("Origin", "first"), mode_utama=("VisitMode", lambda s: s.mode().iat[0]))
               .reset_index())
    tests, resid = [], {}
    h, r, t = uji_chi2(pd.crosstab(user_df["mode_utama"], user_df["Origin"]), "Mode perjalanan vs asal wisatawan")
    tests.append(h); resid["mode_origin"] = r
    h, r, t = uji_chi2(pd.crosstab(user_df["mode_utama"], user_df["Continent"]), "Mode perjalanan vs benua wisatawan")
    tests.append(h); resid["mode_continent"] = r
    META["n_user"] = int(len(user_df))
    META["user_multi_dest"] = {k: int(v) for k, v in dedup.groupby("Destination").apply(
        lambda d: (d.groupby("UserId").AttractionId.nunique() >= 2).sum()).items()}

    geo = dedup[dedup["GeoGroup"] != "Tidak diketahui"].copy()
    META["n_geo_unknown"] = int((dedup["GeoGroup"] == "Tidak diketahui").sum())
    save("geo_counts", geo["GeoGroup"].value_counts().reindex(GEO_ORDER).rename("n").to_frame())

    # -- A. GeoGroup × Destination ------------------------------------------
    ud = geo.drop_duplicates(["UserId", "Destination"])
    tab_A = pd.crosstab(ud["GeoGroup"], ud["Destination"]).reindex(index=GEO_ORDER, columns=WILAYAH)
    h, rA, _ = uji_chi2(tab_A, "A. Asal geografis × destinasi")
    tests.append(h); resid["A"] = rA
    pct_A = tab_A.div(tab_A.sum(axis=1), axis=0) * 100
    save("tab_A", tab_A); save("pct_A", pct_A)

    # -- B. GeoGroup × VisitMode -------------------------------------------
    udm = (geo.groupby(["UserId", "Destination"]).agg(GeoGroup=("GeoGroup", "first"),
                                                       VisitMode=("VisitMode", lambda s: s.mode().iat[0])).reset_index())
    tab_B = pd.crosstab(udm["GeoGroup"], udm["VisitMode"]).reindex(index=GEO_ORDER, columns=MODE_ORDER)
    h, rB, _ = uji_chi2(tab_B, "B. Asal geografis × jenis perjalanan (semua)")
    tests.append(h); resid["B"] = rB
    save("pct_B", tab_B.div(tab_B.sum(axis=1), axis=0) * 100)
    for kota in WILAYAH:
        s = udm[udm["Destination"] == kota]
        t = pd.crosstab(s["GeoGroup"], s["VisitMode"])
        t = t[t.sum(axis=1) >= 30]
        h, r, t = uji_chi2(t, f"B. Asal geografis × jenis perjalanan di {kota}")
        tests.append(h); resid[f"B_{kota}"] = r
        save(f"pct_B_{kota}", t.div(t.sum(axis=1), axis=0) * 100)
    save("udm_mode_share", udm.groupby("Destination")["VisitMode"].value_counts(normalize=True).mul(100).rename("pct").reset_index())

    # -- C. Attraction × GeoGroup ------------------------------------------
    ua = geo.drop_duplicates(["UserId", "AttractionId"]).copy()
    ua["Asal2"] = np.where(ua["GeoGroup"] == "Indonesia", "Indonesia", "Mancanegara")
    for kota in WILAYAH:
        s = ua[ua["Destination"] == kota]
        t = pd.crosstab(s["Attraction"], s["GeoGroup"]).reindex(columns=GEO_ORDER).fillna(0).astype(int)
        t = t.loc[:, t.sum() >= 30]
        h, r, t = uji_chi2(t, f"C. Objek × asal geografis di {kota}")
        tests.append(h); resid[f"C_{kota}"] = r
        save(f"pct_C_{kota}", t / t.sum() * 100)
        if kota != "Bali":
            t2 = pd.crosstab(s["Attraction"], s["Asal2"])
            h2, r2, t2 = uji_chi2(t2, f"C. Objek × Indonesia/mancanegara di {kota}")
            tests.append(h2); resid[f"C2_{kota}"] = r2
            save(f"pct_C2_{kota}", t2 / t2.sum() * 100)

    # -- D. Attraction × VisitMode -----------------------------------------
    ua_mode = (dedup.groupby(["UserId", "AttractionId"]).agg(Destination=("Destination", "first"),
                                                             Attraction=("Attraction", "first"),
                                                             VisitMode=("VisitMode", lambda s: s.mode().iat[0])).reset_index())
    aff_tbl = []
    for kota in WILAYAH:
        s = ua_mode[ua_mode["Destination"] == kota]
        t = pd.crosstab(s["Attraction"], s["VisitMode"]).reindex(columns=MODE_ORDER).fillna(0).astype(int)
        t = t.loc[:, t.sum() >= 30]
        h, r, t = uji_chi2(t, f"D. Objek × jenis perjalanan di {kota}")
        tests.append(h); resid[f"D_{kota}"] = r
        aff = (t / t.sum(axis=0)).div(t.sum(axis=1) / t.to_numpy().sum(), axis=0)
        long = aff.stack().rename("Affinity").to_frame().join(t.stack().rename("n")).reset_index()
        long["Destination"] = kota
        aff_tbl.append(long)
    aff_all = pd.concat(aff_tbl, ignore_index=True)
    save("aff_all", aff_all)

    tests_df = pd.DataFrame(tests)
    save("chi_tests", tests_df)
    for k, v in resid.items():
        save(f"resid_{k}", v)

    # -- E. Objek vs wisatawan terhadap rating -----------------------------
    import statsmodels.formula.api as smf
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold

    REF_GEO, REF_MODE = "C(GeoGroup, Treatment('Indonesia'))", "C(VisitMode, Treatment('Couples'))"
    FORMULAS = {"1. Wisatawan saja": f"HighRating ~ {REF_GEO} + {REF_MODE}",
                "2. Objek wisata saja": "HighRating ~ C(Attraction)",
                "3. Objek + wisatawan": f"HighRating ~ C(Attraction) + {REF_GEO} + {REF_MODE}"}

    def siapkan(data):
        d = data[data["GeoGroup"] != "Tidak diketahui"].copy()
        d["HighRating"] = (d["Rating"] >= 4).astype(int)
        return d.reset_index(drop=True)

    def bandingkan(d, label):
        null_llf = smf.logit("HighRating ~ 1", d).fit(disp=0).llf
        rows = []
        for nama, f in FORMULAS.items():
            fit_full = smf.logit(f, d).fit(disp=0, maxiter=200)
            aucs = []
            for tr, te in GroupKFold(n_splits=5).split(d, groups=d["UserId"]):
                fit = smf.logit(f, d.iloc[tr]).fit(disp=0, maxiter=200)
                aucs.append(roc_auc_score(d["HighRating"].iloc[te], fit.predict(d.iloc[te])))
            r2 = smf.ols(f.replace("HighRating", "Rating"), d).fit().rsquared
            rows.append({"Data": label, "Model": nama, "McFadden_R2": 1 - fit_full.llf / null_llf,
                         "CV_AUC": np.mean(aucs), "CV_AUC_sd": np.std(aucs), "R2_rating_1_5": r2})
        return pd.DataFrame(rows)

    def or_wisatawan(d, label):
        fit = smf.logit(FORMULAS["3. Objek + wisatawan"], d).fit(disp=0, maxiter=200, cov_type="cluster",
                                                                  cov_kwds={"groups": d["UserId"]})
        ci = np.exp(fit.conf_int())
        out = pd.DataFrame({"Odds_Ratio": np.exp(fit.params), "CI95_low": ci[0], "CI95_high": ci[1], "p_value": fit.pvalues})
        out = out[out.index.str.contains("GeoGroup|VisitMode")].copy()
        out.index = (out.index.str.replace(r"C\(GeoGroup, Treatment\('Indonesia'\)\)\[T\.", "Asal: ", regex=True)
                     .str.replace(r"C\(VisitMode, Treatment\('Couples'\)\)\[T\.", "Mode: ", regex=True).str.rstrip("]"))
        out["Data"] = label
        return out.reset_index(names="Variabel")

    print("E: model perbandingan…", flush=True)
    versi = {"Utama (master_dedup)": dedup, "Seluruh transaksi (master_full)": full,
             "Tanpa Yogyakarta": dedup[dedup["Destination"] != "Yogyakarta"]}
    pm_all, or_all = [], []
    for label, data in versi.items():
        d = siapkan(data)
        pm_all.append(bandingkan(d, label))
        or_all.append(or_wisatawan(d, label))
    save("model_compare", pd.concat(pm_all, ignore_index=True))
    save("or_wisatawan", pd.concat(or_all, ignore_index=True))

    # -- Association rules (sel 117–118) -----------------------------------
    from mlxtend.frequent_patterns import apriori, association_rules
    from mlxtend.preprocessing import TransactionEncoder
    MIN_COUNT, MIN_CONF, LEVELS = 10, 0.30, [0.01, 0.02, 0.03]

    def basket(data):
        bb = data.groupby("UserId")["Attraction"].apply(lambda x: sorted(set(x.dropna().astype(str))))
        return bb[bb.apply(len) >= 2]

    def rules(bs, ms):
        if len(bs) < 20:
            return pd.DataFrame()
        te = TransactionEncoder()
        mat = pd.DataFrame(te.fit(bs.tolist()).transform(bs.tolist()), columns=te.columns_)
        it = apriori(mat, min_support=ms, use_colnames=True, max_len=3)
        if it.empty:
            return pd.DataFrame()
        r = association_rules(it, metric="confidence", min_threshold=MIN_CONF)
        if r.empty:
            return r
        r["Antecedents"] = r["antecedents"].apply(lambda x: ", ".join(sorted(x)))
        r["Consequents"] = r["consequents"].apply(lambda x: ", ".join(sorted(x)))
        r["n_basket"] = len(bs)
        r["count"] = (r["support"] * len(bs)).round().astype(int)
        return r[["Antecedents", "Consequents", "support", "count", "confidence", "lift", "n_basket"]]

    print("Association rules…", flush=True)
    ringkas, semua = [], []
    for kota in WILAYAH:
        bs = basket(dedup[dedup["Destination"] == kota])
        lv = [rules(bs, ms).assign(Destination=kota, min_support=ms) for ms in LEVELS]
        lv = [x for x in lv if not x.empty and "lift" in x]
        r_all = pd.concat(lv) if lv else pd.DataFrame()
        n_valid = 0
        if not r_all.empty:
            n_valid = r_all[(r_all["count"] >= MIN_COUNT) & (r_all["lift"] > 1)].query("min_support == 0.02").shape[0]
            semua.append(r_all)
        ringkas.append({"Destination": kota, "n_basket": len(bs),
                        "rules_support_2pct": 0 if r_all.empty else r_all.query("min_support == 0.02").shape[0],
                        "rules_valid": n_valid})
    save("basket_summary", pd.DataFrame(ringkas))
    rules_df = pd.concat(semua, ignore_index=True)
    save("rules_all", rules_df)
    valid_all = rules_df[(rules_df["count"] >= MIN_COUNT) & (rules_df["lift"] > 1)]
    stabil = valid_all.groupby(["Destination", "Antecedents", "Consequents"])["min_support"].nunique().rename("n_ambang_muncul")
    rules_valid = (valid_all[valid_all["min_support"] == 0.02].merge(stabil.reset_index(), on=["Destination", "Antecedents", "Consequents"])
                   .sort_values(["Destination", "lift"], ascending=[True, False]))
    rules_valid["Stabil"] = rules_valid["n_ambang_muncul"] >= 2
    save("rules_valid", rules_valid.reset_index(drop=True))
    rm = rules_df[(rules_df["Destination"] == "Malang") & (rules_df["min_support"] == 0.02)]
    META["malang_rule_count_range"] = [int(rm["count"].min()), int(rm["count"].max())] if len(rm) else None

    bali = dedup[dedup["Destination"] == "Bali"]
    mode_bali = bali.groupby("UserId")["VisitMode"].agg(lambda s: s.mode().iat[0])
    seg, skipped = [], {}
    for md in sorted(mode_bali.unique()):
        bs = basket(bali[bali["UserId"].isin(mode_bali[mode_bali == md].index)])
        if len(bs) < 300:
            skipped[md] = int(len(bs))
            continue
        r = rules(bs, 0.02)
        r = r[(r["count"] >= MIN_COUNT) & (r["lift"] > 1)].sort_values("lift", ascending=False).head(3)
        seg.append(r.assign(Segmen=md))
    save("rules_seg_bali", pd.concat(seg, ignore_index=True))
    META["seg_skipped"] = skipped

    # -- Predictive modeling (sel 121–123) ---------------------------------
    print("Model prediktif (KNN tuning + 5-fold)…", flush=True)
    from sklearn.compose import ColumnTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score, confusion_matrix,
                                 f1_score, precision_score, recall_score, roc_curve)
    from sklearn.model_selection import StratifiedGroupKFold, cross_val_score
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder

    fitur = ["Destination", "VisitMode", "Origin", "AttractionType", "VisitQuarter"]
    X, y, groups = dedup[fitur], dedup["HighRating"].astype(int), dedup["UserId"]
    baseline = [X[c].mode().iat[0] for c in fitur]

    def prep():
        return ColumnTransformer([("cat", OneHotEncoder(drop=baseline, handle_unknown="ignore"), fitur)])

    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    skor_k = {k: cross_val_score(Pipeline([("prep", prep()), ("clf", KNeighborsClassifier(n_neighbors=k, weights="distance"))]),
                                 X, y, groups=groups, cv=sgkf, scoring="balanced_accuracy").mean() for k in [5, 15, 31, 51]}
    k_best = max(skor_k, key=skor_k.get)
    META["knn_k_scores"] = {str(k): float(v) for k, v in skor_k.items()}
    META["knn_k_best"] = int(k_best)
    models = {"Regresi Logistik": Pipeline([("prep", prep()), ("clf", LogisticRegression(max_iter=1500, class_weight="balanced",
                                                                                         random_state=RANDOM_STATE))]),
              f"KNN (k={k_best})": Pipeline([("prep", prep()), ("clf", KNeighborsClassifier(n_neighbors=k_best, weights="distance"))])}
    folds, oof_pred = [], {n: np.zeros(len(y), dtype=int) for n in models}
    oof_prob = {n: np.zeros(len(y)) for n in models}
    for fold, (tr, te) in enumerate(sgkf.split(X, y, groups), start=1):
        for nama, pipe in models.items():
            pipe.fit(X.iloc[tr], y.iloc[tr])
            pred, prob = pipe.predict(X.iloc[te]), pipe.predict_proba(X.iloc[te])[:, 1]
            oof_pred[nama][te], oof_prob[nama][te] = pred, prob
            yt = y.iloc[te]
            folds.append({"Model": nama, "Fold": fold, "Accuracy": accuracy_score(yt, pred),
                          "Balanced_Accuracy": balanced_accuracy_score(yt, pred),
                          "Precision": precision_score(yt, pred, zero_division=0), "Recall": recall_score(yt, pred, zero_division=0),
                          "Recall_Kelas_Rendah": recall_score(yt, pred, pos_label=0, zero_division=0),
                          "F1_Score": f1_score(yt, pred, zero_division=0), "ROC_AUC": roc_auc_score(yt, prob),
                          "PR_AUC": average_precision_score(yt, prob)})
    save("model_folds", pd.DataFrame(folds))
    cms = []
    for nama in models:
        cm = confusion_matrix(y, oof_pred[nama], labels=[0, 1])
        cms.append({"Model": nama, "TN": int(cm[0, 0]), "FP": int(cm[0, 1]), "FN": int(cm[1, 0]), "TP": int(cm[1, 1])})
        fpr, tpr, _ = roc_curve(y, oof_prob[nama])
        idx = np.linspace(0, len(fpr) - 1, min(400, len(fpr))).astype(int)
        save(f"roc_{'lr' if 'Logistik' in nama else 'knn'}", pd.DataFrame({"fpr": fpr[idx], "tpr": tpr[idx]}))
    save("confusion", pd.DataFrame(cms))
    lr = models["Regresi Logistik"].fit(X, y)
    names = [f.replace("cat__", "") for f in lr.named_steps["prep"].get_feature_names_out()]
    co = lr.named_steps["clf"].coef_[0]
    odds = pd.DataFrame({"Fitur": names, "Koefisien_Logit": co, "Odds_Ratio": np.exp(co)}).sort_values("Odds_Ratio", ascending=False)
    save("odds_lr", odds.reset_index(drop=True))
    META["baseline"] = dict(zip(fitur, baseline))
    META["pos_rate"] = float(y.mean())

    # -- Prioritas & hidden gem (sel 129–130) ------------------------------
    st_ = (dedup.groupby(["Destination", "Attraction", "AttractionType"])
           .agg(Jumlah_Ulasan=("Rating", "count"), Mean_Rating=("Rating", "mean"),
                Proporsi_HighRating=("HighRating", lambda x: round(x.mean() * 100, 1))).reset_index())
    prior = st_[(st_["Jumlah_Ulasan"] >= 20) & (st_["Mean_Rating"] < 3.95)].sort_values(
        ["Destination", "Mean_Rating", "Jumlah_Ulasan"], ascending=[True, True, False])
    gems = st_[st_["Jumlah_Ulasan"].between(5, 150) & (st_["Mean_Rating"] >= 4.5)].sort_values(
        ["Destination", "Mean_Rating", "Jumlah_Ulasan"], ascending=[True, False, False])
    save("prioritas", prior.reset_index(drop=True)); save("hidden_gems", gems.reset_index(drop=True))

    # -- Tabel strategi (sel 131) -------------------------------------------
    def fmt_obj(df, kota):
        d = df[df["Destination"] == kota]
        return "; ".join(f"{a} ({r:.2f}, n={n:,})" for a, r, n in zip(d["Attraction"], d["Mean_Rating"], d["Jumlah_Ulasan"]))

    def sel_menonjol(r, batas=3):
        s = r.stack()
        return s[s.abs() > batas].sort_values(ascending=False).round(1)

    pct_C_bali = OUT["pct_C_Bali"]
    baris = []
    for kota in WILAYAH:
        star = dest[(dest["Destination"] == kota) & (dest["Regional_Group"] == "Star Attraction")]
        baris.append([kota, "Pertahankan unggulan",
                      "; ".join(f"{a} ({r:.2f}, n={n:,})" for a, r, n in zip(star["Attraction"], star["rating_mean"], star["n_review"])),
                      "Jaga kualitas layanan dan kapasitas; jadikan objek jangkar promosi dan paket."])
        p = fmt_obj(prior, kota)
        baris.append([kota, "Prioritas perbaikan", p or "Tidak ada objek yang memenuhi kriteria",
                      "Audit fasilitas, kebersihan, dan manajemen keramaian; pantau proporsi rating 1–3 sebagai indikator." if p else "-"])
        hg = gems[(gems["Destination"] == kota) & ~gems["Attraction"].isin(star["Attraction"])].merge(
            dest[["Attraction", "ci95_low", "ci95_high"]], on="Attraction")
        if len(hg):
            bukti = "; ".join(f"{a} ({r:.2f}, n={n}, CI {lo:.2f}–{hi:.2f})" for a, r, n, lo, hi in
                              zip(hg["Attraction"], hg["Mean_Rating"], hg["Jumlah_Ulasan"], hg["ci95_low"], hg["ci95_high"]))
            w = hg["ci95_high"] - hg["ci95_low"]
            rek = "; ".join(f"{a}: promosi tersegmentasi, tetapi dorong lebih banyak ulasan karena CI masih lebar ({x:.2f} poin)"
                            if x > 0.3 else f"{a}: rating tinggi cukup stabil (CI {x:.2f} poin), tingkatkan eksposur dan promosi"
                            for a, x in zip(hg["Attraction"], w))
        else:
            bukti, rek = "Tidak ada objek (di luar unggulan) yang memenuhi kriteria", "-"
        baris.append([kota, "Potensi promosi (hidden gem)", bukti, rek])
        r = rA[kota].sort_values(ascending=False)
        r = r[r > 3].head(2)
        bukti = "; ".join(f"{g}: {pct_A.loc[g, kota]:.1f}% wisatawan kelompok ini ke {kota} (z={z:.1f})" for g, z in r.items())
        baris.append([kota, "Pasar asal yang lebih condong", bukti or "Tidak ada kelompok yang menonjol",
                      f"Fokuskan promosi ke pasar {' dan '.join(r.index)}." if len(r) else "-"])
        um = udm[udm["Destination"] == kota]["VisitMode"].value_counts(normalize=True).mul(100).head(2)
        baris.append([kota, "Jenis perjalanan utama", "; ".join(f"{k} {v:.1f}%" for k, v in um.items()),
                      f"Rancang produk dan komunikasi untuk segmen {um.index[0]} dan {um.index[1]}."])
        if kota == "Bali":
            s = sel_menonjol(resid["C_Bali"]).head(3)
            bukti = "; ".join(f"{g} → {a} ({pct_C_bali.loc[a, g]:.1f}%, z={z:.1f})" for (a, g), z in s.items())
            rek = "Sesuaikan materi promosi per pasar: objek yang paling diminati tiap kelompok asal ditonjolkan di pasar tersebut."
        else:
            p2 = OUT[f"pct_C2_{kota}"]
            sel = (p2["Indonesia"] - p2["Mancanegara"]).sort_values()
            a_dom, a_int = sel.index[-1], sel.index[0]
            bukti = (f"Indonesia lebih banyak ke {a_dom} ({p2.loc[a_dom, 'Indonesia']:.1f}% vs {p2.loc[a_dom, 'Mancanegara']:.1f}%); "
                     f"mancanegara lebih banyak ke {a_int} ({p2.loc[a_int, 'Mancanegara']:.1f}% vs {p2.loc[a_int, 'Indonesia']:.1f}%)")
            perlu = set(prior.loc[prior["Destination"] == kota, "Attraction"])
            rd = f"Perbaiki {a_dom} karena paling diminati pasar domestik" if a_dom in perlu else f"Promosikan {a_dom} ke pasar domestik"
            ri = (f"perbaiki dulu {a_int} karena lebih banyak dikunjungi mancanegara tetapi ratingnya rendah" if a_int in perlu
                  else f"promosikan {a_int} ke pasar mancanegara")
            rek = f"{rd}; {ri}."
        baris.append([kota, "Preferensi objek menurut asal", bukti, rek])
        af = aff_all[(aff_all["Destination"] == kota) & (aff_all["n"] >= 30) & (aff_all["Affinity"] >= 1.3)]
        af = af.sort_values("Affinity", ascending=False).head(2)
        baris.append([kota, "Objek yang condong ke segmen tertentu",
                      "; ".join(f"{a} untuk {m} (Affinity {x:.2f}, n={n})" for a, m, x, n in
                                zip(af["Attraction"], af["VisitMode"], af["Affinity"], af["n"])) or "Tidak ada afinitas ≥ 1,3 dengan n ≥ 30",
                      "; ".join(f"Paket {m.lower()} di {a}" for a, m in zip(af["Attraction"], af["VisitMode"])) or "-"])
        rv = rules_valid[(rules_valid["Destination"] == kota) & rules_valid["Stabil"]]
        if kota == "Yogyakarta":
            bukti, rek = ("Tidak dapat dianalisis: tidak ada UserId yang tercatat di lebih dari satu objek",
                          "Belum ada dasar empiris; perlu data perjalanan (trip ID) sebelum menyusun paket.")
        elif rv.empty:
            bukti, rek = f"Tidak ada aturan dengan ≥ {MIN_COUNT} wisatawan", "Belum ada dasar empiris untuk paket; perlu data lebih banyak."
        else:
            rv = rv.drop_duplicates("lift").head(2)
            bukti = "; ".join(f"{a} → {c} (lift {l:.2f}, {n} wisatawan)" for a, c, l, n in
                              zip(rv["Antecedents"], rv["Consequents"], rv["lift"], rv["count"]))
            rek = "Uji coba tiket terusan/paket untuk pasangan objek ini, lalu evaluasi penjualannya."
        baris.append([kota, "Bundling objek", bukti, rek])
    save("strategi", pd.DataFrame(baris, columns=["Wilayah", "Aspek", "Bukti dari analisis", "Rekomendasi"]))

    # -- Tulis ---------------------------------------------------------------
    RESULTS_DIR.mkdir(exist_ok=True)
    for name, df in OUT.items():
        df.to_parquet(RESULTS_DIR / f"{name}.parquet")
    (RESULTS_DIR / "meta.json").write_text(json.dumps(META, indent=2, default=float))
    print(f"Selesai: {len(OUT)} tabel disimpan di {RESULTS_DIR}")


if __name__ == "__main__":
    main()
