"""
Tourism Analytics Dashboard — Bali, Malang, Yogyakarta (versi 2, mengikuti FP_ADS_3_diperbaiki.ipynb)
Final Project Analisis Data Statistik B

Jalankan:  streamlit run app.py
"""
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Tourism Analytics · Bali, Malang, Yogyakarta", page_icon="🌴",
                   layout="wide", initial_sidebar_state="expanded")

import theme as T  # noqa: E402
from data import ensure_results, master  # noqa: E402
from filters import render_sidebar_filters  # noqa: E402

T.inject_css()
ensure_results()

ROOT = Path(__file__).parent
PAGES = {
    "Ringkasan": [
        st.Page("views/0_overview.py", title="Ringkasan Eksekutif", icon=":material/space_dashboard:", default=True),
        st.Page("views/1_data.py", title="Data & Metodologi", icon=":material/dataset:"),
    ],
    "Rumusan masalah": [
        st.Page("views/2_rm1.py", title="1 · Performa objek wisata", icon=":material/place:"),
        st.Page("views/3_rm2.py", title="2 · Preferensi jenis perjalanan", icon=":material/group:"),
        st.Page("views/4_rm3.py", title="3 · Wisatawan × objek", icon=":material/travel_explore:"),
        st.Page("views/5_rm4.py", title="4 · Faktor rating tinggi", icon=":material/star_rate:"),
        st.Page("views/6_rm5.py", title="5 · Strategi per wilayah", icon=":material/flag:"),
    ],
    "Alat": [
        st.Page("views/7_explorer.py", title="Data Explorer", icon=":material/table_view:"),
    ],
}
st.logo(str(ROOT / "assets" / "logo.svg"), size="large", icon_image=str(ROOT / "assets" / "icon.svg"))
pg = st.navigation(PAGES, position="sidebar")

with st.sidebar:
    render_sidebar_filters()
    b = master()
    d = b["dedup"]
    st.markdown('<div class="sb-label">Tentang dataset</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sb-info"><b>{len(b["full"]):,}</b> transaksi → <b>{len(d):,}</b> tanpa kandidat duplikasi<br>'
        f'<b>30</b> objek · <b>{d.UserId.nunique():,}</b> wisatawan · '
        f'<b>{d.loc[d.Country != "Unclassified", "Country"].nunique()}</b> negara<br>'
        'Periode kunjungan Jan 2013 – Okt 2022<br>'
        '<span style="color:#8FA3BA">Sumber: ulasan TripAdvisor (Dataset 2)</span></div>',
        unsafe_allow_html=True)

pg.run()
