import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import R, chi, chi_tiles, resid_heatmap, stacked_share
from filters import chips, filtered
from pipeline import GEO_ORDER, MODE_ORDER, WILAYAH

C = T.C
m = filtered()
T.page_header(
    "Rumusan masalah 3",
    "Bagaimana keterkaitan karakteristik wisatawan dengan objek yang dikunjungi?",
    "Asal geografis (Indonesia dipisahkan dari Asia) diuji terhadap pilihan destinasi, jenis perjalanan, dan objek di tiap wilayah. "
    "Semua uji memakai data penuh.",
    [("Hasil notebook · data penuh", "teal"), ("28 catatan berasal tak diketahui dikeluarkan", "")],
)
A, B = chi("A."), chi("B. Asal geografis × jenis perjalanan (semua)")
CB = chi("C. Objek × asal geografis di Bali")
T.answer("Jawaban RM 3", "Asal wisatawan berkaitan dengan destinasi (sedang), jenis perjalanan (lemah), dan objek di Bali (lemah)", [
    f"Asal geografis × destinasi: kekuatan <b>sedang</b> (V = {A['Cramers_V']:.3f}). <b>12,3%</b> wisatawan Indonesia tercatat di Malang "
    "(kelompok lain < 2%), <b>98,9%</b> wisatawan Australia & Oceania di Bali, sementara Amerika (18,3%) dan Eropa (11,7%) relatif lebih banyak ke Yogyakarta.",
    f"Asal × jenis perjalanan: <b>lemah</b> (V = {B['Cramers_V']:.3f}). Australia condong Family (39,8%), Eropa condong Couples (54,0%), "
    "Indonesia lebih banyak Friends (27,5%) dan Business (5,5%).",
    f"Di Bali objek yang dipilih berbeda menurut asal (V = {CB['Cramers_V']:.3f}): <b>Australia ke Waterbom (25,5%)</b>, Asia non-Indonesia ke "
    "Uluwatu & Tanah Lot, Amerika & Eropa ke Sacred Monkey Forest.",
    "Di Malang dan Yogyakarta perbedaan lebih stabil dibaca sebagai Indonesia vs mancanegara: wisatawan Indonesia lebih banyak ke Goa Cina "
    "dan Ullen Sentalu, mancanegara lebih banyak ke Bromo dan Yogyakarta Palace.",
])

T.spacer(14)
tA, tB, tC, tX = st.tabs(["A · Asal × destinasi", "B · Asal × jenis perjalanan", "C · Asal × objek", "Mode utama × asal (level wisatawan)"])

with tA:
    T.spacer(6)
    c1, c2 = st.columns([1, 1.3], gap="medium")
    with c1:
        st.markdown("**Unit:** satu wisatawan dihitung sekali pada tiap destinasi yang dikunjunginya.")
        chi_tiles(A)
        T.spacer(10)
        T.insight("Interpretasi", "Pasar asal tiap destinasi sangat berbeda",
                  "Wisatawan Indonesia terkonsentrasi di Malang (z = +40,7) dan Yogyakarta (+15,7); Australia & Oceania hampir seluruhnya "
                  "ke Bali dan sangat jarang ke Yogyakarta (−28,6); Amerika menonjol di Yogyakarta (+19,6). Proporsi ini adalah porsi "
                  "wisatawan tercatat, bukan pangsa pasar sebenarnya.", "soft")
    with c2, T.card():
        resid_heatmap(R("resid_A"), "Proporsi kelompok asal ke tiap destinasi & residual", R("pct_A"), 420, GEO_ORDER, WILAYAH)
    with T.card():
        st.markdown("**Komposisi asal wisatawan unik per destinasi** (mengikuti filter global)")
        du = m.drop_duplicates(["Destination", "UserId"])
        vo = pd.crosstab(du.Destination, du.GeoGroup, normalize="index") * 100
        vo = vo.reindex(index=[w for w in WILAYAH if w in vo.index], columns=[g for g in GEO_ORDER + ["Tidak diketahui"] if g in vo.columns])
        if not vo.empty:
            stacked_share(vo, "Asal geografis wisatawan unik", T.GEO_COLORS, 300)

with tB:
    T.spacer(6)
    c1, c2 = st.columns([1, 1.3], gap="medium")
    with c1:
        st.markdown("**Unit:** wisatawan × destinasi, dengan VisitMode dominan pada pasangan tersebut.")
        chi_tiles(B)
        T.spacer(10)
        bt = R("chi_tests")
        bt = bt[bt.Uji.str.startswith("B. Asal geografis × jenis perjalanan di")]
        st.markdown("**Uji per wilayah** (kelompok asal < 30 wisatawan dikeluarkan)")
        st.dataframe(bt[["Uji", "n", "Chi2", "df", "p_value", "p_permutasi", "Cramers_V"]].assign(
            Uji=lambda x: x.Uji.str.replace("B. Asal geografis × jenis perjalanan di ", "")), hide_index=True, width="stretch",
            column_config={"p_value": st.column_config.NumberColumn(format="%.2e"), "p_permutasi": st.column_config.NumberColumn(format="%.4f")})
        st.caption("Paling terlihat di Malang (V = 0,246, p permutasi) dan paling lemah di Yogyakarta (V = 0,070).")
    with c2, T.card():
        pb = R("pct_B").reindex(index=GEO_ORDER, columns=MODE_ORDER)
        stacked_share(pb, "Komposisi jenis perjalanan menurut asal", T.MODE_COLORS, 360)
    with T.card():
        wil = st.segmented_control("Residual per wilayah", ["Semua"] + WILAYAH, default="Semua", key="r3_b") or "Semua"
        key = "resid_B" if wil == "Semua" else f"resid_B_{wil}"
        pk = "pct_B" if wil == "Semua" else f"pct_B_{wil}"
        resid_heatmap(R(key), f"Asal × jenis perjalanan — {wil}", R(pk), 380, GEO_ORDER, MODE_ORDER)

with tC:
    T.spacer(6)
    kota = st.segmented_control("Wilayah", WILAYAH, default="Bali", key="r3_c") or "Bali"
    st.markdown("**Unit:** pasangan wisatawan × objek (kunjungan berulang ke objek yang sama dihitung sekali). "
                "Kelompok asal dengan < 30 pasangan dikeluarkan.")
    c1, c2 = st.columns([1, 1.5], gap="medium")
    h6 = chi(f"C. Objek × asal geografis di {kota}")
    with c1:
        st.markdown("**Enam kelompok asal**")
        chi_tiles(h6)
        if kota != "Bali":
            T.spacer(12)
            st.markdown("**Dua kelompok: Indonesia vs mancanegara** (lebih stabil)")
            chi_tiles(chi(f"C. Objek × Indonesia/mancanegara di {kota}"))
    with c2, T.card():
        if kota == "Bali":
            resid_heatmap(R("resid_C_Bali"), "Bali: % pilihan objek dalam tiap kelompok asal & residual", R("pct_C_Bali"), 520,
                          col_order=GEO_ORDER)
        else:
            p2 = R(f"pct_C2_{kota}")
            p2 = p2.loc[(p2.Indonesia - p2.Mancanegara).sort_values().index]
            fig = go.Figure()
            for i, a_ in enumerate(p2.index):
                fig.add_scatter(x=[p2.loc[a_, "Indonesia"], p2.loc[a_, "Mancanegara"]], y=[a_, a_], mode="lines",
                                line=dict(color="#D0D5DD", width=3), showlegend=False, hoverinfo="skip")
            fig.add_scatter(x=p2.Indonesia, y=p2.index, mode="markers", name="Indonesia", marker=dict(size=13, color=C["accent"]),
                            hovertemplate="<b>%{y}</b><br>Indonesia %{x:.1f}%<extra></extra>")
            fig.add_scatter(x=p2.Mancanegara, y=p2.index, mode="markers", name="Mancanegara", marker=dict(size=13, color=C["primary_2"]),
                            hovertemplate="<b>%{y}</b><br>Mancanegara %{x:.1f}%<extra></extra>")
            fig.update_layout(title=f"{kota}: % pilihan objek, Indonesia vs mancanegara", xaxis_title="% pasangan wisatawan × objek")
            T.show(fig, 460)
    if kota != "Bali":
        with st.expander("Residual enam kelompok asal (eksploratif)"):
            resid_heatmap(R(f"resid_C_{kota}"), f"{kota}: residual objek × asal", R(f"pct_C_{kota}"), 460, col_order=GEO_ORDER)
    txt = {"Bali": "Australia & Oceania jauh lebih sering ke Waterbom Bali (25,5%; z = +37,0), Amerika ke Sacred Monkey Forest (41,3%; z = +19,2), "
                   "dan Asia non-Indonesia ke Uluwatu Temple (13,4%; z = +18,7). Materi promosi dapat disesuaikan per pasar.",
           "Malang": "Wisatawan Indonesia lebih banyak ke Goa Cina Beach (9,1% vs 2,3%) dan Sempu Island; mancanegara lebih banyak ke "
                     "Bromo Tengger Semeru (50,9% vs 42,7%) dan Jodipan Colorful Village.",
           "Yogyakarta": "Wisatawan Indonesia lebih banyak ke Ullen Sentalu Museum (22,8% vs 12,6%); mancanegara lebih banyak ke "
                         "Yogyakarta Palace (15,1% vs 10,0%) dan Sewu Temple — padahal Yogyakarta Palace ber-rating terendah."}[kota]
    T.insight("Interpretasi", kota, txt, "soft")

with tX:
    T.spacer(6)
    st.markdown("**Unit:** wisatawan unik (33.530). Asal = asal tercatat; mode utama = VisitMode paling sering pada wisatawan tersebut (sel 100 notebook).")
    c1, c2 = st.columns(2, gap="medium")
    with c1, T.card():
        st.markdown("**Mode perjalanan utama × asal (Domestik / Internasional / Tidak Diketahui)**")
        chi_tiles(chi("Mode perjalanan vs asal"))
        T.spacer(6)
        resid_heatmap(R("resid_mode_origin"), "Residual", height=330, row_order=MODE_ORDER)
    with c2, T.card():
        st.markdown("**Mode perjalanan utama × benua**")
        chi_tiles(chi("Mode perjalanan vs benua"))
        T.spacer(6)
        resid_heatmap(R("resid_mode_continent"), "Residual", height=330, row_order=MODE_ORDER)
    st.caption("Keduanya lemah (V ≈ 0,11). Kategori Tidak Diketahui membuat 20% sel berfrekuensi harapan < 5, sehingga p-value uji pertama "
               "memakai uji permutasi.")
T.footer()
