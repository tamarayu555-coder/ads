import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import META, R
from filters import chips, empty_guard, filtered

C = T.C
m = filtered()
mc = R("model_compare")
mu = mc[mc.Data == "Utama (master_dedup)"].set_index("Model")
orw = R("or_wisatawan")
folds = R("model_folds")
fm = folds.groupby("Model").mean(numeric_only=True)
KNN = "KNN (k=%d)" % META()["knn_k_best"]

T.page_header(
    "Rumusan masalah 4",
    "Karakteristik apa yang berasosiasi dengan kemungkinan wisatawan memberi rating tinggi?",
    "Target: HighRating (rating 4–5 vs 1–3). Bagian E membandingkan profil wisatawan dengan identitas objek; model prediktif "
    "membandingkan Regresi Logistik dan KNN dengan validasi silang 5-fold berbasis UserId.",
    [("Hasil notebook · data penuh", "teal"), (f"Proporsi rating tinggi: <b>{META()['pos_rate']:.1%}</b>", "")],
)
T.answer("Jawaban RM 4", "Rating jauh lebih ditentukan oleh objek yang dikunjungi daripada profil wisatawan", [
    f"Karakteristik wisatawan (asal + jenis perjalanan) saja hampir tidak bisa memprediksi rating: <b>AUC {mu.loc['1. Wisatawan saja', 'CV_AUC']:.3f}</b>, "
    f"R² {mu.loc['1. Wisatawan saja', 'R2_rating_1_5']:.1%}. Identitas objek jauh lebih menentukan: <b>AUC {mu.loc['2. Objek wisata saja', 'CV_AUC']:.3f}</b>, "
    f"R² {mu.loc['2. Objek wisata saja', 'R2_rating_1_5']:.1%}.",
    "Pada objek yang sama, odds rating tinggi wisatawan <b>mancanegara 0,57–0,69 kali</b> wisatawan Indonesia, dan perjalanan "
    "<b>bisnis 1,79 kali</b> perjalanan pasangan. Asosiasinya signifikan tetapi kecil, dan stabil pada seluruh transaksi maupun tanpa Yogyakarta.",
    "Sekitar <b>90% variasi rating tidak dijelaskan</b> variabel yang tersedia; kemungkinan ditentukan faktor di luar dataset (layanan, kebersihan, harga, keramaian, ekspektasi).",
    f"Sebagai model prediksi, Regresi Logistik lebih baik daripada KNN (balanced accuracy {fm.loc['Regresi Logistik', 'Balanced_Accuracy']:.3f} vs "
    f"{fm.loc[KNN, 'Balanced_Accuracy']:.3f}; AUC {fm.loc['Regresi Logistik', 'ROC_AUC']:.3f} vs "
    f"{fm.loc[KNN, 'ROC_AUC']:.3f}), tetapi kemampuan prediksinya tetap terbatas.",
])

# --- E ------------------------------------------------------------------------
T.spacer(14)
T.section("E · Objek atau wisatawan?", "Tiga regresi logistik; AUC dari 5-fold GroupKFold berbasis UserId. Baseline OR: asal Indonesia, mode Couples.")
c1, c2 = st.columns([1, 1.25], gap="medium")
with c1, T.card():
    x = mu.reset_index()
    fig = go.Figure(go.Bar(y=x.Model, x=x.CV_AUC, orientation="h", marker_color=[C["warning"], C["primary_2"], C["primary"]],
                           error_x=dict(type="data", array=x.CV_AUC_sd, color=C["text_2"]), text=[f"{v:.3f}" for v in x.CV_AUC],
                           textposition="outside", cliponaxis=False,
                           customdata=x[["McFadden_R2", "R2_rating_1_5"]],
                           hovertemplate="<b>%{y}</b><br>AUC %{x:.3f}<br>McFadden R² %{customdata[0]:.3f}<br>R² rating 1–5 %{customdata[1]:.3f}<extra></extra>"))
    fig.add_vline(x=0.5, line=dict(color="#98A2B3", dash="dash"))
    fig.add_annotation(x=0.5, y=1.02, yref="paper", text="tebakan acak", showarrow=False, font=dict(size=10, color=C["text_2"]), xanchor="left")
    fig.update_layout(title="Objek wisata jauh lebih menentukan rating", xaxis=dict(title="AUC validasi silang", range=[0.45, 0.75]),
                      yaxis=dict(autorange="reversed"))
    T.show(fig, 330)
    st.dataframe(x[["Model", "McFadden_R2", "CV_AUC", "CV_AUC_sd", "R2_rating_1_5"]], hide_index=True, width="stretch",
                 column_config={"McFadden_R2": st.column_config.NumberColumn("McFadden R²", format="%.3f"),
                                "CV_AUC": st.column_config.NumberColumn("AUC", format="%.3f"),
                                "CV_AUC_sd": st.column_config.NumberColumn("SD", format="%.3f"),
                                "R2_rating_1_5": st.column_config.NumberColumn("R² rating", format="%.3f")})
with c2, T.card():
    o = orw[orw.Data == "Utama (master_dedup)"].iloc[::-1]
    sig = (o.CI95_low > 1) | (o.CI95_high < 1)
    col = [C["primary_2"] if (s and v > 1) else (C["warning"] if s else "#B8BEC8") for s, v in zip(sig, o.Odds_Ratio)]
    fig = go.Figure(go.Scatter(x=o.Odds_Ratio, y=o.Variabel, mode="markers", marker=dict(size=12, color=col),
                               error_x=dict(type="data", symmetric=False, array=o.CI95_high - o.Odds_Ratio,
                                            arrayminus=o.Odds_Ratio - o.CI95_low, color="#98A2B3", thickness=2, width=5),
                               customdata=o[["CI95_low", "CI95_high", "p_value"]],
                               hovertemplate="<b>%{y}</b><br>OR %{x:.3f} (CI %{customdata[0]:.2f}–%{customdata[1]:.2f})<br>p = %{customdata[2]:.3g}<extra></extra>"))
    fig.add_vline(x=1, line=dict(color=C["text_2"], dash="dash"))
    fig.update_layout(title="Odds rating tinggi pada objek yang sama (vs Indonesia / Couples)",
                      xaxis=dict(type="log", title="Odds ratio (skala log, CI 95% cluster per UserId)", tickvals=[0.5, 0.75, 1, 1.5, 2, 2.5],
                                 ticktext=["0,5", "0,75", "1", "1,5", "2", "2,5"]))
    T.show(fig, 440)
    st.caption("Oranye = OR < 1 signifikan, biru = OR > 1 signifikan, abu-abu = CI melewati 1 (Family, Solo).")

# --- F --------------------------------------------------------------------------
T.spacer(10)
T.section("F · Uji sensitivitas", "Bagian E diulang pada seluruh transaksi (termasuk kandidat duplikasi) dan tanpa Yogyakarta (pola UserId janggal).")
c1, c2 = st.columns(2, gap="medium")
with c1:
    SHORT = {"Utama (master_dedup)": "Utama", "Seluruh transaksi (master_full)": "Seluruh transaksi", "Tanpa Yogyakarta": "Tanpa Yogya"}
    pv = mc.pivot(index="Model", columns="Data", values="CV_AUC").rename(columns=SHORT)[list(SHORT.values())]
    st.markdown("**AUC validasi silang per versi data**")
    st.dataframe(pv.round(3), width="stretch")
with c2:
    po = orw.pivot(index="Variabel", columns="Data", values="Odds_Ratio").rename(columns=SHORT)[list(SHORT.values())]
    st.markdown("**Odds ratio wisatawan per versi data**")
    st.dataframe(po.round(2), width="stretch")
T.insight("Kesimpulan sensitivitas", "Temuan tidak bergantung pada keputusan deduplikasi atau data Yogyakarta",
          "AUC model wisatawan tetap ≈ 0,54 dan model objek ≈ 0,67 di ketiga versi; OR asal mancanegara tetap 0,56–0,69. "
          "Hanya OR Business yang bergeser (1,54–1,84) karena segmennya kecil.", "soft")

# --- Model prediktif ------------------------------------------------------------
T.spacer(14)
T.section("Model prediktif: Regresi Logistik vs KNN", "Prediktor: Destination, VisitMode, Origin, AttractionType, VisitQuarter (one-hot, baseline = kategori terbanyak).")
kb = META()["knn_k_best"]
knn = f"KNN (k={kb})"
c1, c2 = st.columns([1.3, 1], gap="medium")
with c1, T.card():
    mets = ["Balanced_Accuracy", "ROC_AUC", "Recall_Kelas_Rendah", "PR_AUC", "Accuracy", "F1_Score"]
    sd = folds.groupby("Model")[mets].std()
    fig = go.Figure()
    for nm, colr in [("Regresi Logistik", C["primary_2"]), (knn, C["sand_dark"])]:
        fig.add_bar(x=[x.replace("_", " ") for x in mets], y=fm.loc[nm, mets], name=nm, marker_color=colr,
                    error_y=dict(type="data", array=sd.loc[nm, mets], color=C["text_2"]),
                    text=[f"{v:.3f}" for v in fm.loc[nm, mets]], textposition="outside", cliponaxis=False)
    fig.update_layout(barmode="group", title="Rata-rata 5-fold (± SD) — metrik kiri lebih adil untuk data tidak seimbang",
                      yaxis=dict(range=[0, 1.1], title="Skor"))
    T.show(fig, 380)
with c2:
    T.insight("Pemilihan model", "Regresi Logistik dipilih",
              f"Dengan 79% data ber-rating tinggi, accuracy dan F1 menyesatkan: KNN tampak unggul ({fm.loc[knn, 'Accuracy']:.3f}) karena hampir "
              f"selalu menebak “tinggi” — recall kelas rendahnya hanya {fm.loc[knn, 'Recall_Kelas_Rendah']:.3f}. Regresi Logistik unggul pada "
              f"balanced accuracy ({fm.loc['Regresi Logistik', 'Balanced_Accuracy']:.3f}), ROC-AUC ({fm.loc['Regresi Logistik', 'ROC_AUC']:.3f}) "
              "dan dapat ditafsirkan lewat odds ratio.", "navy")
    T.spacer(8)
    ks = META()["knn_k_scores"]
    st.markdown("**Tuning K untuk KNN** (balanced accuracy CV)")
    st.dataframe(pd.DataFrame({"K": [int(k) for k in ks], "Balanced accuracy": list(ks.values())}), hide_index=True, width="stretch",
                 column_config={"Balanced accuracy": st.column_config.NumberColumn(format="%.4f")})
c1, c2 = st.columns([1, 1], gap="medium")
with c1, T.card():
    fig = go.Figure()
    for key, nm, colr in [("roc_lr", "Regresi Logistik", C["primary_2"]), ("roc_knn", knn, C["sand_dark"])]:
        r = R(key)
        fig.add_scatter(x=r.fpr, y=r.tpr, mode="lines", name=f"{nm} (AUC {fm.loc[nm, 'ROC_AUC']:.3f})", line=dict(color=colr, width=2.5))
    fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color="#B8BEC8", dash="dot"), showlegend=False, hoverinfo="skip")
    fig.update_layout(title="Kurva ROC out-of-fold", xaxis_title="False positive rate", yaxis_title="True positive rate")
    T.show(fig, 380)
with c2, T.card():
    cm = R("confusion").set_index("Model")
    sel = st.radio("Confusion matrix (out-of-fold, 49.208 catatan)", ["Regresi Logistik", knn], horizontal=True, key="r4_cm")
    z = np.array([[cm.loc[sel, "TN"], cm.loc[sel, "FP"]], [cm.loc[sel, "FN"], cm.loc[sel, "TP"]]])
    fig = go.Figure(go.Heatmap(z=z, x=["Prediksi 1–3", "Prediksi 4–5"], y=["Aktual 1–3", "Aktual 4–5"], colorscale=T.SEQ, showscale=False,
                               text=[[f"{v:,}<br>{v / z[i].sum():.0%}" for v in row] for i, row in enumerate(z)], texttemplate="%{text}",
                               textfont=dict(size=14), xgap=4, ygap=4))
    fig.update_layout(title=sel, yaxis=dict(autorange="reversed"), plot_bgcolor="white")
    T.show(fig, 320)

with T.card():
    od = R("odds_lr")
    od["Variabel"] = od.Fitur.str.split("_", n=1).str[0]
    vs = st.multiselect("Tampilkan variabel", sorted(od.Variabel.unique()), default=sorted(od.Variabel.unique()), key="r4_vars")
    o = od[od.Variabel.isin(vs)].sort_values("Odds_Ratio")
    colr = [C["primary_2"] if v > 1.05 else (C["warning"] if v < 0.95 else "#B8BEC8") for v in o.Odds_Ratio]
    fig = go.Figure(go.Bar(y=o.Fitur.str.replace("_", " · ", n=1), x=np.log(o.Odds_Ratio), orientation="h", marker_color=colr,
                           text=[f"{v:.2f}×" for v in o.Odds_Ratio], textposition="outside", cliponaxis=False,
                           customdata=o[["Odds_Ratio", "Koefisien_Logit"]],
                           hovertemplate="<b>%{y}</b><br>OR %{customdata[0]:.3f} · logit %{customdata[1]:.3f}<extra></extra>"))
    t = [0.25, 0.5, 1, 2, 4]
    fig.update_layout(title="Odds ratio Regresi Logistik (fit seluruh data) vs baseline Bali · Couples · Internasional · Nature & Wildlife · Q3",
                      xaxis=dict(tickvals=np.log(t), ticktext=[f"{x}×" for x in t], range=[np.log(0.25), np.log(6.5)], title="Odds ratio (log)"),
                      yaxis=dict(tickfont=dict(size=10)), margin=dict(r=40))
    T.show(fig, max(360, 22 * len(o) + 110))
    st.caption("Jenis objek mendominasi (Caverns & Caves 4,27×, Water Parks 3,63×; Beaches 0,39×, Waterfalls 0,39×). Karena jenis objek hampir "
               "identik dengan objek dan destinasi, efeknya tidak dapat dipisahkan dengan bersih.")

# --- Deskriptif interaktif --------------------------------------------------------
T.spacer(10)
T.section("Eksplorasi: proporsi rating tinggi per kategori", "Deskriptif, mengikuti filter global (bukan hasil model).")
if not empty_guard(m):
    with T.card():
        opts = {"Asal geografis": "GeoGroup", "Jenis perjalanan": "VisitMode", "Destinasi": "Destination", "Jenis objek": "AttractionType",
                "Objek wisata": "Attraction", "Kuartal": "VisitQuarter", "Era": "Era"}
        lbl = st.selectbox("Kelompokkan menurut", list(opts), key="r4_grp")
        g = m.groupby(opts[lbl], observed=True)["HighRating"].agg(["mean", "size"])
        g = g[g["size"] >= 1].sort_values("mean")
        se = np.sqrt(g["mean"] * (1 - g["mean"]) / g["size"])
        fig = go.Figure(go.Scatter(x=g["mean"] * 100, y=g.index.astype(str), mode="markers", marker=dict(size=11, color=C["primary_2"]),
                                   error_x=dict(type="data", array=196 * se, color="#98A2B3", thickness=1.5),
                                   customdata=g["size"], hovertemplate="<b>%{y}</b><br>%{x:.1f}% rating 4–5 · n = %{customdata:,}<extra></extra>"))
        fig.add_vline(x=m.HighRating.mean() * 100, line=dict(color=C["text_2"], dash="dot"))
        fig.update_layout(title=f"% rating tinggi menurut {lbl.lower()} (± CI 95%)", xaxis_title="% rating 4–5")
        T.show(fig, max(320, 24 * len(g) + 110))
T.footer()
