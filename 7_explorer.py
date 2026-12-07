import math

import plotly.graph_objects as go
import streamlit as st

import theme as T
from filters import chips, empty_guard, filtered

C = T.C
m = filtered()

T.page_header(
    "Data Explorer",
    "Telusuri data transaksi bersih secara langsung",
    "Gabungkan filter global di sidebar dengan filter detail di bawah, cari kata kunci, urutkan, lalu unduh hasilnya sebagai CSV.",
    chips(),
)
if empty_guard(m):
    st.stop()

COLS = {"TransactionId": "ID Transaksi", "UserId": "ID Wisatawan", "Date": "Bulan Kunjungan", "VisitYear": "Tahun",
        "VisitMonth": "Bulan", "Destination": "Destinasi", "Attraction": "Objek Wisata", "AttractionType": "Jenis Objek",
        "VisitMode": "Jenis Perjalanan", "Country": "Negara", "Continent": "Benua", "GeoGroup": "Asal Geografis", "Origin": "Asal", "Era": "Era",
        "Rating": "Rating", "Rating_Group": "Kelompok Rating"}

with T.card():
    st.markdown("**Filter detail**")
    c1, c2, c3 = st.columns(3)
    types = c1.multiselect("Jenis objek", sorted(m.AttractionType.unique()), key="dx_type", placeholder="Semua jenis")
    pool = m[m.AttractionType.isin(types)] if types else m
    attr = c2.multiselect("Objek wisata", sorted(pool.Attraction.unique()), key="dx_attr", placeholder="Semua objek")
    conts = c3.multiselect("Benua", sorted(m.Continent.unique()), key="dx_cont", placeholder="Semua benua")
    c4, c5, c6 = st.columns(3)
    rmin, rmax = c4.slider("Rentang rating", 1, 5, (1, 5), key="dx_rating")
    months = c5.slider("Rentang bulan kunjungan", 1, 12, (1, 12), key="dx_month")
    q = c6.text_input("Cari (objek, negara, alamat…)", key="dx_q", placeholder="mis. Temple, Australia, Ubud")

d = m
if types:
    d = d[d.AttractionType.isin(types)]
if attr:
    d = d[d.Attraction.isin(attr)]
if conts:
    d = d[d.Continent.isin(conts)]
d = d[d.Rating.between(rmin, rmax) & d.VisitMonth.between(*months)]
if q.strip():
    ql = q.strip().lower()
    hay = (d.Attraction + " " + d.Country + " " + d.AttractionAddress + " " + d.AttractionType + " " + d.VisitMode).str.lower()
    d = d[hay.str.contains(ql, regex=False)]

T.spacer(12)
k = st.columns(5, gap="small")
with k[0]:
    T.kpi("Baris terpilih", f"{len(d):,}", f"{len(d) / len(m):.1%} dari subset filter global" if len(m) else "", "review")
if d.empty:
    st.info("Tidak ada baris yang cocok. Longgarkan filter detail atau kata kunci pencarian.")
    T.footer()
    st.stop()
with k[1]:
    T.kpi("Wisatawan unik", f"{d.UserId.nunique():,}", "Dalam baris terpilih", "users")
with k[2]:
    T.kpi("Rata-rata rating", f"{d.Rating.mean():.2f}", f"SD {d.Rating.std():.2f}" if len(d) > 1 else "", "star")
with k[3]:
    T.kpi("Rating 4–5", f"{(d.Rating >= 4).mean() * 100:.1f}%", "Proporsi puas", "thumb")
with k[4]:
    T.kpi("Objek wisata", f"{d.Attraction.nunique()}", f"{d.loc[d.Country != 'Unclassified', 'Country'].nunique()} negara asal", "pin")

T.spacer(12)
with T.card():
    a, bb, cc, dd = st.columns([1.3, 1, 0.8, 1.6])
    sort_lbl = a.selectbox("Urutkan menurut", list(COLS.values()), index=list(COLS.values()).index("Bulan Kunjungan"), key="dx_sort")
    asc = bb.radio("Arah", ["Menurun", "Menaik"], horizontal=True, key="dx_asc") == "Menaik"
    size = cc.selectbox("Baris/halaman", [25, 50, 100, 250], index=1, key="dx_size")
    show_cols = dd.multiselect("Kolom", list(COLS.values()),
                               default=["Bulan Kunjungan", "Destinasi", "Objek Wisata", "Jenis Objek", "Jenis Perjalanan",
                                        "Negara", "Asal Geografis", "Rating"], key="dx_cols")
    out = d[list(COLS)].rename(columns=COLS).sort_values(sort_lbl, ascending=asc, kind="stable")
    out["Era"] = out["Era"].astype(str)
    pages = max(1, math.ceil(len(out) / size))
    p1, p2 = st.columns([1, 4])
    page = p1.number_input(f"Halaman (1–{pages:,})", 1, pages, 1, key="dx_page")
    start = (page - 1) * size
    p2.markdown(f'<div style="padding-top:34px;color:{C["text_2"]};font-size:0.85rem">Menampilkan baris '
                f'<b>{start + 1:,}–{min(start + size, len(out)):,}</b> dari <b>{len(out):,}</b></div>', unsafe_allow_html=True)
    view = out.iloc[start:start + size][show_cols or list(COLS.values())]
    st.dataframe(view, hide_index=True, width="stretch", height=min(38 * len(view) + 40, 560), column_config={
        "Bulan Kunjungan": st.column_config.DateColumn(format="MMM YYYY"),
        "Rating": st.column_config.NumberColumn(format="%d ★"),
        "ID Transaksi": st.column_config.NumberColumn(format="%d"), "ID Wisatawan": st.column_config.NumberColumn(format="%d"),
        "Tahun": st.column_config.NumberColumn(format="%d")})
    e1, e2, _ = st.columns([1, 1, 2])
    exp = out.copy()
    exp["Bulan Kunjungan"] = exp["Bulan Kunjungan"].dt.strftime("%Y-%m")
    e1.download_button(f"Unduh {len(out):,} baris (CSV)", exp.to_csv(index=False).encode("utf-8-sig"),
                       "tourism_data_terfilter.csv", "text/csv", width="stretch")

T.spacer(12)
T.section("Ringkasan statistik subset", "Diperbarui otomatis sesuai filter.")
c1, c2 = st.columns(2, gap="medium")
with c1, T.card():
    grp = st.selectbox("Kelompokkan menurut", ["Destinasi", "Objek Wisata", "Jenis Objek", "Jenis Perjalanan", "Asal Geografis", "Asal", "Tahun"], key="dx_grp")
    g = (out.groupby(grp).agg(Ulasan=("Rating", "size"), Wisatawan=("ID Wisatawan", "nunique"),
                              Rata_rating=("Rating", "mean"), Pct_puas=("Rating", lambda s: (s >= 4).mean() * 100))
         .sort_values("Ulasan", ascending=False).reset_index())
    st.dataframe(g, hide_index=True, width="stretch", height=min(36 * len(g) + 40, 420), column_config={
        "Rata_rating": st.column_config.ProgressColumn("Rata-rata rating", format="%.2f", min_value=1, max_value=5),
        "Pct_puas": st.column_config.NumberColumn("% rating 4–5", format="%.1f%%")})
    e2.download_button("Unduh ringkasan (CSV)", g.to_csv(index=False).encode("utf-8-sig"), f"ringkasan_per_{grp.lower().replace(' ', '_')}.csv",
                       "text/csv", width="stretch")
with c2, T.card():
    st.markdown("**Statistik deskriptif rating**")
    desc = d.Rating.describe().rename({"count": "n", "mean": "rata-rata", "std": "simpangan baku", "min": "minimum",
                                       "25%": "Q1", "50%": "median", "75%": "Q3", "max": "maksimum"})
    st.dataframe(desc.to_frame("Rating").T.round(3), width="stretch")
    dist = d.Rating.value_counts().reindex(range(1, 6), fill_value=0)
    fig = go.Figure(go.Bar(x=[f"★{i}" for i in dist.index], y=dist.values, marker_color=[T.RATING_COLORS[i] for i in dist.index],
                           text=[f"{v / dist.sum():.0%}" for v in dist.values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:,} ulasan<extra></extra>"))
    fig.update_layout(title="Distribusi rating subset", yaxis_title="Ulasan", margin=dict(t=46))
    T.show(fig, 280)

T.footer()
