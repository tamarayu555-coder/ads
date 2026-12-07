"""Filter global yang dibagikan ke halaman deskriptif."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from data import master
from pipeline import GEO_ORDER, MODE_ORDER, WILAYAH

GEOS = GEO_ORDER + ["Tidak diketahui"]
YEAR_MIN, YEAR_MAX = 2013, 2022
DEFAULTS = {"f_dest": WILAYAH, "f_mode": MODE_ORDER, "f_geo": GEOS, "f_year": (YEAR_MIN, YEAR_MAX)}
LABELS = {"f_dest": "Destinasi", "f_mode": "Perjalanan", "f_geo": "Asal"}


def init_state():
    for k, v in DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = list(v) if isinstance(v, list) else v


def reset_filters():
    for k, v in DEFAULTS.items():
        st.session_state[k] = list(v) if isinstance(v, list) else v


def render_sidebar_filters():
    init_state()
    st.markdown('<div class="sb-label">Filter global</div>', unsafe_allow_html=True)
    st.multiselect("Destinasi", WILAYAH, key="f_dest", placeholder="Pilih destinasi")
    st.multiselect("Jenis perjalanan", MODE_ORDER, key="f_mode", placeholder="Pilih jenis perjalanan")
    st.multiselect("Asal geografis", GEOS, key="f_geo", placeholder="Pilih asal")
    st.slider("Tahun kunjungan", YEAR_MIN, YEAR_MAX, key="f_year")
    st.button("Reset filter", on_click=reset_filters, width="stretch")
    st.caption("Filter berlaku pada grafik deskriptif. Hasil uji & model selalu memakai data penuh seperti di notebook.")


def is_filtered() -> bool:
    init_state()
    return any((sorted(st.session_state[k]) != sorted(v)) if isinstance(v, list) else tuple(st.session_state[k]) != v
               for k, v in DEFAULTS.items())


def filtered() -> pd.DataFrame:
    init_state()
    m = master()["dedup"]
    s = st.session_state
    y0, y1 = s.f_year
    return m.loc[m.Destination.isin(s.f_dest) & m.VisitMode.isin(s.f_mode) & m.GeoGroup.isin(s.f_geo)
                 & m.VisitYear.between(y0, y1)]


def chips() -> list[tuple[str, str]]:
    init_state()
    if not is_filtered():
        return [("Filter: <b>seluruh data</b>", "")]
    s, out = st.session_state, []
    for k in ["f_dest", "f_mode", "f_geo"]:
        if sorted(s[k]) != sorted(DEFAULTS[k]):
            out.append((f"{LABELS[k]}: <b>{', '.join(s[k]) or '—'}</b>", "teal"))
    if tuple(s.f_year) != DEFAULTS["f_year"]:
        out.append((f"Tahun: <b>{s.f_year[0]}–{s.f_year[1]}</b>", "teal"))
    return out


def empty_guard(df: pd.DataFrame) -> bool:
    if df.empty:
        st.warning("Tidak ada data yang cocok dengan kombinasi filter saat ini. Ubah atau reset filter di sidebar.")
        return True
    return False
