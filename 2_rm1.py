import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import theme as T
from data import META, R, stacked_share
from filters import chips, empty_guard, filtered
from pipeline import GROUP_ORDER, WILAYAH, dest_level, destination_summary

C = T.C
m = filtered()

T.page_header(
    "Rumusan masalah 1",
    "Bagaimana karakteristik dan performa objek wisata pada ketiga wilayah?",
    "Profil tiap destinasi, sebaran rating, objek terpopuler, ketidakpastian rating (CI 95%), dan Destination Performance Matrix.",
    chips(),
)
dest = R("dest")
T.answer("Jawaban RM 1", "Bali unggul volume, Malang unggul kepuasan, Yogyakarta paling lemah — dan populer ≠ dinilai tinggi", [
    "Cakupan data timpang: Bali <b>87,5%</b> catatan (43.050), Yogyakarta 10,8% (5.331), Malang 1,7% (827); masing-masing 10 objek.",
    "Rating tertinggi di <b>Malang (4,37; 56% rating 5)</b>, terendah di <b>Yogyakarta (3,96; 8,9% rating 1–2)</b>, Bali di tengah (4,18).",
    "Kuta Beach (3,41; n = 2.641), Seminyak (3,81), Yogyakarta Palace (3,50), dan Malioboro (3,81) <b>banyak diulas tetapi ratingnya di bawah median</b>; "
    "Waterbom Bali (4,65) dan Sacred Monkey Forest (4,27) unggul di kedua dimensi.",
    "CI 95% objek Malang lebar (hingga 0,76 poin) karena ulasannya sedikit, sehingga label <i>hidden gem</i> di Malang dibaca hati-hati.",
])
if empty_guard(m):
    st.stop()

T.spacer(14)
T.section("Profil destinasi", "Mengikuti filter global.")
ds = destination_summary(m)
c1, c2 = st.columns([1.15, 1], gap="medium")
with c1:
    show = ds.rename(columns={"Destination": "Destinasi", "n_attraction": "Objek", "n_review": "Ulasan", "n_user": "Wisatawan",
                              "rating_mean": "Rata-rata", "rating_median": "Median", "rating_sd": "SD", "pct_rating5": "% rating 5",
                              "pct_rating_low": "% rating 1–2", "pct_high": "% rating 4–5"})
    st.dataframe(show, hide_index=True, width="stretch", column_config={
        "Rata-rata": st.column_config.ProgressColumn(format="%.2f", min_value=1, max_value=5),
        "Median": st.column_config.NumberColumn(format="%.0f"), "SD": st.column_config.NumberColumn(format="%.2f"),
        **{k: st.column_config.NumberColumn(format="%.1f%%") for k in ["% rating 5", "% rating 1–2", "% rating 4–5"]}})
    with T.card():
        g = m.groupby("Destination").Rating.agg(["mean", "std", "size"]).reindex([w for w in WILAYAH if w in set(m.Destination)])
        g["se"] = g["std"] / np.sqrt(g["size"])
        fig = go.Figure()
        for d_ in g.index:
            fig.add_scatter(x=[g.loc[d_, "mean"]], y=[d_], mode="markers", showlegend=False, marker=dict(size=15, color=T.DEST_COLORS[d_]),
                            error_x=dict(type="data", array=[1.96 * g.loc[d_, "se"]], color=T.DEST_COLORS[d_], thickness=2.5, width=8),
                            hovertemplate=f"<b>{d_}</b><br>Rata-rata %{{x:.3f}} ± {1.96 * g.loc[d_, 'se']:.3f}<extra></extra>")
        fig.update_layout(title="Rata-rata rating dengan CI 95% (CI tidak tumpang tindih)", xaxis=dict(title="Rating", range=[3.8, 4.55]),
                          yaxis=dict(autorange="reversed"))
        T.show(fig, 250)
with c2, T.card():
    rd = (pd.crosstab(m.Destination, m.Rating, normalize="index") * 100).reindex(columns=range(1, 6), fill_value=0)
    rd = rd.reindex([w for w in WILAYAH if w in rd.index])
    rd.columns = [f"★{c}" for c in rd.columns]
    stacked_share(rd, "Komposisi rating per destinasi", {f"★{k}": v for k, v in T.RATING_COLORS.items()}, 420, "Proporsi ulasan (%)", 6)

# --- Objek -----------------------------------------------------------------
T.spacer(10)
T.section("Performa objek wisata", "Grafik kiri mengikuti filter; grafik kanan (CI 95%) memakai data penuh seperti notebook.")
dl = dest_level(m)
c1, c2 = st.columns([1.1, 1], gap="medium")
with c1, T.card():
    opts = {"Jumlah ulasan": "n_review", "Rata-rata rating": "rating_mean", "% rating rendah (1–2)": "pct_rating_low",
            "% rating 5": "pct_rating5", "% wisatawan domestik": "pct_domestik"}
    a, bb, cc = st.columns([1.4, 1, 1])
    lbl = a.selectbox("Urutkan menurut", list(opts), key="r1_metric")
    top_n = bb.slider("Jumlah objek", 5, 30, 10, key="r1_n")
    order = cc.radio("Urutan", ["Tertinggi", "Terendah"], horizontal=True, key="r1_ord")
    col = opts[lbl]
    d = dl.sort_values(col, ascending=(order == "Terendah")).head(top_n).iloc[::-1]
    fmt = "{:,.0f}" if col == "n_review" else ("{:.2f}" if col == "rating_mean" else "{:.1f}%")
    fig = go.Figure(go.Bar(y=d.Attraction, x=d[col], orientation="h", marker_color=[T.DEST_COLORS[x] for x in d.Destination],
                           text=[fmt.format(v) for v in d[col]], textposition="outside", cliponaxis=False,
                           customdata=d[["Destination", "AttractionType", "n_review", "rating_mean"]],
                           hovertemplate="<b>%{y}</b><br>%{customdata[0]} · %{customdata[1]}<br>Ulasan %{customdata[2]:,} · rating %{customdata[3]:.2f}<extra></extra>"))
    fig.update_layout(title=f"{top_n} objek dengan {lbl.lower()} {order.lower()}", xaxis=dict(title=lbl, range=[0, d[col].max() * 1.2]),
                      margin=dict(r=30))
    T.show(fig, max(380, 26 * top_n + 110))
    st.caption("Warna: Bali navy · Malang teal · Yogyakarta sand.")
with c2, T.card():
    p = dest.sort_values(["Destination", "rating_mean"])
    fig = go.Figure()
    for d_ in WILAYAH:
        s = p[p.Destination == d_]
        fig.add_scatter(x=s.rating_mean, y=[f"{a} (n={n})" for a, n in zip(s.Attraction, s.n_review)], mode="markers", name=d_,
                        marker=dict(color=T.DEST_COLORS[d_], size=8),
                        error_x=dict(type="data", symmetric=False, array=s.ci95_high - s.rating_mean,
                                     arrayminus=s.rating_mean - s.ci95_low, color=T.DEST_COLORS[d_], thickness=1.4, width=3),
                        customdata=s[["ci95_low", "ci95_high"]],
                        hovertemplate="<b>%{y}</b><br>%{x:.2f} (CI %{customdata[0]:.2f}–%{customdata[1]:.2f})<extra></extra>")
    fig.add_vline(x=META()["median_rating"], line=dict(color=C["text_2"], dash="dot"))
    fig.update_layout(title="Objek Malang punya interval rating lebar karena ulasannya sedikit",
                      xaxis=dict(title="Rata-rata rating & CI 95%", range=[2.9, 5.1]), yaxis=dict(tickfont=dict(size=10)))
    T.show(fig, 640)
    w = dest.ci95_high - dest.ci95_low
    st.caption(f"Lebar CI {w.min():.2f}–{w.max():.2f} poin; paling lebar {dest.loc[w.idxmax(), 'Attraction']} (n = {dest.loc[w.idxmax(), 'n_review']}). "
               "Garis titik = median rating 30 objek (4,117).")

with T.card():
    a, _ = st.columns([1, 2])
    hm = a.radio("Nilai heatmap", ["Jumlah ulasan", "Rata-rata rating"], horizontal=True, key="r1_hm")
    ts = m.groupby(["AttractionType", "Destination"]).agg(n=("Rating", "size"), r=("Rating", "mean")).reset_index()
    v = "n" if hm == "Jumlah ulasan" else "r"
    pv = ts.pivot(index="AttractionType", columns="Destination", values=v)
    pv = pv.reindex(columns=[w for w in WILAYAH if w in pv.columns])
    pv = pv.loc[(pv.sum(axis=1) if v == "n" else pv.mean(axis=1)).sort_values().index]
    fig = go.Figure(go.Heatmap(z=np.log10(pv.values) if v == "n" else pv.values, x=list(pv.columns), y=list(pv.index),
                               text=pv.map(lambda x: "" if pd.isna(x) else (f"{x:,.0f}" if v == "n" else f"{x:.2f}")).values,
                               texttemplate="%{text}", colorscale=T.SEQ, showscale=False, xgap=3, ygap=3,
                               zmin=None if v == "n" else 3.4, zmax=None if v == "n" else 4.8, customdata=pv.values,
                               hovertemplate="<b>%{y}</b> · %{x}<br>%{customdata:,.2f}<extra></extra>"))
    fig.update_layout(title=f"{hm} menurut jenis objek dan destinasi", xaxis=dict(side="top"), plot_bgcolor="white")
    T.show(fig, 560)
    st.caption("Sel kosong = jenis objek tidak ada di destinasi itu. 9 dari 17 jenis hanya memiliki satu objek, sehingga efek "
               "“jenis wisata” praktis sama dengan efek objek.")

# --- Matriks performa ------------------------------------------------------
T.spacer(10)
T.section("Destination Performance Matrix", "Popularitas (jumlah ulasan) × kepuasan (rata-rata rating); ambang = median. Data penuh.")
a, bb = st.columns([2, 1])
mode_q = a.radio("Ambang kuadran", ["Median seluruh 30 objek", "Median per wilayah (relatif di dalam wilayah)"], horizontal=True, key="r1_q")
logx = bb.toggle("Sumbu X logaritmik", value=True, key="r1_log")
grp = "Performance_Group" if mode_q.startswith("Median seluruh") else "Regional_Group"
c1, c2 = st.columns([2.1, 1], gap="medium")
with c1, T.card():
    if grp == "Performance_Group":
        fig = go.Figure()
        for g in GROUP_ORDER:
            s = dest[dest[grp] == g]
            fig.add_scatter(x=s.n_review, y=s.rating_mean, mode="markers+text", name=g, text=s.Attraction, textposition="top center",
                            textfont=dict(size=8.5, color=C["text_2"]),
                            marker=dict(size=np.sqrt(s.n_user) / 2.2 + 9, color=T.GROUP_COLORS[g], opacity=0.85, line=dict(color="white", width=1)),
                            customdata=s[["Destination", "n_user"]],
                            hovertemplate="<b>%{text}</b> · %{customdata[0]}<br>Ulasan %{x:,} · rating %{y:.2f}<extra></extra>")
        fig.add_vline(x=META()["median_pop"], line=dict(color="#98A2B3", dash="dash"))
        fig.add_hline(y=META()["median_rating"], line=dict(color="#98A2B3", dash="dash"))
        fig.update_layout(title="Matriks performa — seluruh wilayah", xaxis=dict(title="Jumlah ulasan", type="log" if logx else "linear"),
                          yaxis=dict(title="Rata-rata rating", range=[3.3, 4.85]))
        T.show(fig, 560)
        st.caption("Median global: 354,5 ulasan dan rating 4,117. Ukuran titik ∝ wisatawan unik.")
    else:
        fig = make_subplots(rows=1, cols=3, subplot_titles=WILAYAH, shared_yaxes=True, horizontal_spacing=0.04)
        for i, d_ in enumerate(WILAYAH, 1):
            s0 = dest[dest.Destination == d_]
            for g in GROUP_ORDER:
                s = s0[s0[grp] == g]
                fig.add_scatter(x=s.n_review, y=s.rating_mean, mode="markers+text", name=g, legendgroup=g, showlegend=i == 1,
                                text=s.Attraction, textposition="top center", textfont=dict(size=8, color=C["text_2"]),
                                marker=dict(size=11, color=T.GROUP_COLORS[g], line=dict(color="white", width=1)),
                                hovertemplate="<b>%{text}</b><br>Ulasan %{x:,} · rating %{y:.2f}<extra></extra>", row=1, col=i)
            fig.add_vline(x=s0.Regional_Median_Review.iloc[0], line=dict(color="#98A2B3", dash="dash"), row=1, col=i)
            fig.add_hline(y=s0.Regional_Median_Rating.iloc[0], line=dict(color="#98A2B3", dash="dash"), row=1, col=i)
            fig.update_xaxes(type="log" if logx else "linear", title="Ulasan", row=1, col=i)
        fig.update_yaxes(title="Rata-rata rating", range=[3.3, 4.85], row=1, col=1)
        fig.update_layout(title="Matriks performa relatif di masing-masing wilayah")
        T.show(fig, 560)
        med = dest.groupby("Destination")[["Regional_Median_Review", "Regional_Median_Rating"]].first()
        st.caption("Median per wilayah: " + "; ".join(f"{k} {r.Regional_Median_Review:,.0f} ulasan / {r.Regional_Median_Rating:.3f}"
                                                    for k, r in med.iterrows())
                   + ". Kuadran relatif terhadap objek lain di wilayah yang sama, bukan perbandingan antarwilayah.")
with c2:
    ct = pd.crosstab(dest.Destination, dest[grp]).reindex(index=WILAYAH, columns=GROUP_ORDER, fill_value=0)
    with T.card():
        fig = go.Figure()
        for g in GROUP_ORDER:
            fig.add_bar(y=ct.index, x=ct[g], name=g, orientation="h", marker_color=T.GROUP_COLORS[g], text=[x or "" for x in ct[g]],
                        textposition="inside", insidetextfont=dict(color="white"))
        fig.update_layout(barmode="stack", title="Jumlah objek per kelompok", showlegend=False, yaxis=dict(autorange="reversed"),
                          xaxis=dict(dtick=2, title="Objek"), bargap=0.35)
        T.show(fig, 250)
    T.spacer(8)
    T.insight("Cara membaca", "Empat kuadran", "<b>Star</b>: populer & tinggi — pertahankan.<br><b>Hidden Gem</b>: tinggi tetapi belum populer — "
              "promosikan.<br><b>Needs Improvement</b>: populer tetapi rendah — perbaiki.<br><b>Lower Priority</b>: keduanya rendah.", "soft")
with st.expander("Tabel 30 objek wisata"):
    tb = dest[["Attraction", "Destination", "AttractionType", "n_review", "n_user", "rating_mean", "ci95_low", "ci95_high",
               "pct_rating_low", "Performance_Group", "Regional_Group"]].sort_values(["Destination", "n_review"], ascending=[True, False])
    st.dataframe(tb, hide_index=True, width="stretch", column_config={
        "rating_mean": st.column_config.NumberColumn("Rating", format="%.2f"),
        "ci95_low": st.column_config.NumberColumn("CI bawah", format="%.2f"), "ci95_high": st.column_config.NumberColumn("CI atas", format="%.2f"),
        "pct_rating_low": st.column_config.NumberColumn("% rating 1–2", format="%.1f%%"),
        "Performance_Group": "Kelompok (global)", "Regional_Group": "Kelompok (per wilayah)"})
    st.download_button("Unduh tabel performa objek (CSV)", tb.to_csv(index=False).encode("utf-8-sig"), "performa_objek.csv", "text/csv")

# --- Waktu -----------------------------------------------------------------
T.spacer(10)
T.section("Dimensi waktu", "Mengikuti filter global.")
c1, c2 = st.columns([1.4, 1], gap="medium")
with c1, T.card():
    norm = st.toggle("Normalisasi per destinasi (puncak = 100)", value=True, key="r1_norm")
    yr = pd.crosstab(m.VisitYear, m.Destination).reindex(columns=[w for w in WILAYAH if w in set(m.Destination)])
    if norm:
        yr = yr.div(yr.max()) * 100
    fig = go.Figure()
    for d_ in yr.columns:
        fig.add_scatter(x=yr.index, y=yr[d_], name=d_, mode="lines+markers", line=dict(color=T.DEST_COLORS[d_], width=2.5))
    fig.add_vrect(x0=2019.85, x1=2021.5, fillcolor=C["cream"], line_width=0, layer="below")
    fig.update_layout(title="Riwayat catatan tahunan per destinasi", xaxis=dict(dtick=1), yaxis_title="Indeks" if norm else "Ulasan")
    T.show(fig, 340)
with c2:
    es = (m.groupby("Era", observed=False).agg(Ulasan=("Rating", "size"), Wisatawan=("UserId", "nunique"), Rating=("Rating", "mean"),
                                                 Puas=("Rating", lambda s: (s >= 4).mean() * 100 if len(s) else np.nan)).reset_index())
    es["% catatan"] = es.Ulasan / es.Ulasan.sum() * 100
    st.markdown("**Ringkasan per era**")
    st.dataframe(es, hide_index=True, width="stretch", column_config={
        "Rating": st.column_config.NumberColumn(format="%.2f"), "Puas": st.column_config.NumberColumn("% rating 4–5", format="%.1f%%"),
        "% catatan": st.column_config.NumberColumn(format="%.2f%%")})
    st.caption("Ketimpangan ukuran era (99,2% pra-pandemi) membatasi perbandingan langsung antar-era.")
    bl = (pd.crosstab(m.Destination, m.VisitMonth, normalize="index") * 100).reindex(columns=range(1, 13), fill_value=0)
    bl = bl.reindex([w for w in WILAYAH if w in bl.index])
    fig = go.Figure(go.Heatmap(z=bl.values, x=["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], y=list(bl.index),
                               colorscale=T.SEQ, showscale=False, xgap=2, ygap=2, text=bl.map(lambda v: f"{v:.0f}").values,
                               texttemplate="%{text}", hovertemplate="<b>%{y}</b> bulan ke-%{x}: %{z:.1f}%<extra></extra>"))
    fig.update_layout(title="Proporsi bulan kunjungan (%)", plot_bgcolor="white", margin=dict(t=60))
    T.show(fig, 220)
T.footer()
