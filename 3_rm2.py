import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import META, R, chi, chi_tiles, master, resid_heatmap, stacked_share
from filters import chips, empty_guard, filtered
from pipeline import MODE_ORDER, WILAYAH, affinity_simple

C = T.C
m = filtered()
full = master()["dedup"]

T.page_header(
    "Rumusan masalah 2",
    "Bagaimana preferensi wisatawan berdasarkan jenis perjalanan?",
    "Komposisi jenis perjalanan (VisitMode) per wilayah, rating per segmen, Affinity Index objek, uji objek × jenis perjalanan, "
    "dan pola kunjungan bersama per segmen di Bali.",
    chips(),
)
D = {k: chi(f"D. Objek × jenis perjalanan di {k}") for k in WILAYAH}
T.answer("Jawaban RM 2", "Tiap wilayah punya segmen dominan berbeda; preferensi objek per segmen paling jelas di Bali", [
    "Bali didominasi <b>Couples (43%)</b>, sedangkan Malang (<b>Friends 40%</b>) dan Yogyakarta (<b>Friends 30%</b>) didominasi perjalanan bersama teman.",
    f"Preferensi objek menurut jenis perjalanan paling jelas di Bali (V = {D['Bali']['Cramers_V']:.3f}): <b>Waterbom Bali condong ke keluarga</b> "
    "(Affinity 2,10; n = 3.432) dan <b>Nusa Dua Beach ke perjalanan bisnis</b> (Affinity 3,89; n = 65).",
    f"Di Malang (V = {D['Malang']['Cramers_V']:.3f}) sampel per sel kecil sehingga dibaca eksploratif; di Yogyakarta hubungannya sangat lemah "
    f"(V = {D['Yogyakarta']['Cramers_V']:.3f}).",
    "Segmen Business memberi rating tertinggi di ketiga wilayah; Couples di Yogyakarta terendah (3,82).",
])
if empty_guard(m):
    st.stop()

# --- Deskriptif -----------------------------------------------------------
T.spacer(14)
T.section("Komposisi dan kepuasan per jenis perjalanan", "Mengikuti filter global.")
c1, c2 = st.columns(2, gap="medium")
with c1, T.card():
    vm = (pd.crosstab(m.Destination, m.VisitMode, normalize="index") * 100)
    vm = vm.reindex(index=[w for w in WILAYAH if w in vm.index], columns=[x for x in MODE_ORDER if x in vm.columns])
    stacked_share(vm, "Jenis perjalanan per destinasi (% catatan)", T.MODE_COLORS, 320)
with c2, T.card():
    mr = (pd.crosstab(m.VisitMode, m.Rating, normalize="index") * 100).reindex(columns=range(1, 6), fill_value=0)
    mr = mr.reindex([x for x in MODE_ORDER if x in mr.index])
    mr.columns = [f"★{c}" for c in mr.columns]
    stacked_share(mr, "Komposisi rating menurut jenis perjalanan", {f"★{k}": v for k, v in T.RATING_COLORS.items()}, 320, minlabel=7)
with T.card():
    rs = m.pivot_table(index="Destination", columns="VisitMode", values="Rating", aggfunc="mean")
    cnt = m.pivot_table(index="Destination", columns="VisitMode", values="Rating", aggfunc="size")
    rows, cols = [w for w in WILAYAH if w in rs.index], [x for x in MODE_ORDER if x in rs.columns]
    rs, cnt = rs.reindex(index=rows, columns=cols), cnt.reindex(index=rows, columns=cols)
    fig = go.Figure(go.Heatmap(z=rs.values, x=cols, y=rows, colorscale=T.SEQ, zmin=3.7, zmax=4.55, xgap=3, ygap=3,
                               text=rs.map(lambda v: "" if pd.isna(v) else f"{v:.2f}").values, texttemplate="%{text}",
                               customdata=cnt.values, colorbar=dict(title="Rating", thickness=10),
                               hovertemplate="<b>%{y}</b> · %{x}<br>Rating %{z:.2f} · n = %{customdata:,}<extra></extra>"))
    fig.update_layout(title="Rata-rata rating: destinasi × jenis perjalanan", yaxis=dict(autorange="reversed"),
                      xaxis=dict(side="top"), plot_bgcolor="white")
    T.show(fig, 280)
    st.caption("Segmen Business kecil (mis. Malang n = 30), sehingga nilainya kurang presisi.")

# --- Affinity index ---------------------------------------------------------
T.spacer(10)
T.section("Affinity Index: objek yang relatif disukai tiap segmen", "Data penuh. Affinity = porsi segmen di objek ÷ porsi segmen di wilayah; 1,0 = rata-rata wilayah.")
kota = st.segmented_control("Wilayah", WILAYAH, default="Bali", key="r2_kota") or "Bali"
c1, c2 = st.columns([1.7, 1], gap="medium")
with c1, T.card():
    aff, tab = affinity_simple(full, kota)
    aff = aff.loc[tab.sum(axis=1).sort_values().index]
    tab = tab.reindex(index=aff.index)
    zmax = max(2.0, float(np.nanmax(aff.values)))
    fig = go.Figure(go.Heatmap(z=aff.values, x=list(aff.columns), y=list(aff.index), zmid=1, zmin=0, zmax=zmax, xgap=3, ygap=3,
                               colorscale=[[0, C["warning"]], [1 / zmax, "#FFFFFF"], [1, C["primary"]]],
                               text=aff.map(lambda v: f"{v:.2f}").values, texttemplate="%{text}", customdata=tab.values,
                               colorbar=dict(title="Affinity", thickness=10),
                               hovertemplate="<b>%{y}</b> · %{x}<br>Affinity %{z:.2f} · n = %{customdata:,}<extra></extra>"))
    fig.update_layout(title=f"Affinity Index — {kota} (level catatan, sel 93 notebook)", xaxis=dict(side="top"), plot_bgcolor="white")
    T.show(fig, 470)
with c2:
    aa = R("aff_all")
    top = aa[(aa.Destination == kota) & (aa.n >= 30)].sort_values("Affinity", ascending=False).groupby("VisitMode").head(2)
    top = top.sort_values(["VisitMode", "Affinity"], ascending=[True, False])
    st.markdown("**Objek dengan afinitas tertinggi per segmen (n ≥ 30)**")
    st.dataframe(top[["VisitMode", "Attraction", "Affinity", "n"]], hide_index=True, width="stretch", height=390,
                 column_config={"Affinity": st.column_config.NumberColumn(format="%.2f"), "VisitMode": "Segmen", "Attraction": "Objek",
                                "n": st.column_config.NumberColumn("n", format="%d", width="small")})
    st.caption("Tabel memakai unit wisatawan × objek (bagian D notebook); hanya sel n ≥ 30 yang ditafsirkan.")

# --- Uji D -------------------------------------------------------------------
T.spacer(10)
T.section(f"Uji chi-square: objek × jenis perjalanan di {kota}", "Unit: pasangan wisatawan × objek dengan VisitMode dominan; segmen dengan < 30 pasangan dikeluarkan.")
c1, c2 = st.columns([1, 1.5], gap="medium")
with c1:
    chi_tiles(D[kota])
    T.spacer(10)
    txt = {"Bali": "Hubungan lemah tetapi polanya jelas: Waterbom sangat condong ke keluarga, Nusa Dua ke perjalanan bisnis, "
                   "Kuta Beach dan Tegalalang ke wisatawan solo.",
           "Malang": "Hubungan tampak lebih kuat, tetapi 24% sel berfrekuensi harapan < 5; p-value dari uji permutasi. "
                     "Sempu Island dan Mount Semeru condong ke rombongan teman — dibaca eksploratif.",
           "Yogyakarta": "Hubungan sangat lemah: komposisi segmen hampir sama di semua objek. Kalibiru dan Jomblang Cave sedikit "
                         "condong ke Friends; Malioboro ke wisatawan solo."}[kota]
    T.insight("Interpretasi", kota, txt, "soft")
with c2, T.card():
    resid_heatmap(R(f"resid_D_{kota}"), "Residual terstandar (biru = lebih sering dari harapan)", height=440, col_order=MODE_ORDER)

# --- Bundling per segmen ----------------------------------------------------
T.spacer(10)
T.section("Objek yang diulas bersama per segmen (Bali)", "Apriori pada basket wisatawan dengan VisitMode dominan; min. support 2%, count ≥ 10, lift > 1.")
sr = R("rules_seg_bali").copy()
sr["Aturan"] = sr.Antecedents + " → " + sr.Consequents
c1, c2 = st.columns([1.4, 1], gap="medium")
with c1, T.card():
    s = sr.iloc[::-1]
    fig = go.Figure(go.Bar(y=[f"{a}  ·  {g}" for a, g in zip(s.Aturan, s.Segmen)], x=s.lift, orientation="h",
                           marker_color=[T.MODE_COLORS[g] for g in s.Segmen], text=[f"lift {l:.2f} · {c} org" for l, c in zip(s.lift, s["count"])],
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>Lift %{x:.3f}<extra></extra>"))
    fig.add_vline(x=1, line=dict(color="#98A2B3", dash="dot"))
    fig.update_layout(title="Top-3 aturan per segmen", xaxis=dict(title="Lift", range=[0, s.lift.max() * 1.35]),
                      yaxis=dict(tickfont=dict(size=10)), margin=dict(r=20))
    T.show(fig, 520)
with c2:
    T.insight("Temuan", "Uluwatu ↔ Tanah Lot konsisten di semua segmen",
              "Pasangan pura pesisir ini muncul sebagai aturan teratas pada Couples (309 wisatawan), Family (157), Friends (118), "
              "dan Solo. Pada segmen Solo juga muncul Waterbom → Kuta Beach (lift 2,46; 14 wisatawan).", "navy")
    T.spacer(8)
    sk = META()["seg_skipped"]
    T.insight("Batasan", "Segmen kecil tidak dianalisis",
              f"Business hanya {sk.get('Business', 0)} basket (< 300). Basket menunjukkan objek yang pernah diulas wisatawan yang sama, "
              "bukan kunjungan dalam satu perjalanan.", "warn")
T.footer()
