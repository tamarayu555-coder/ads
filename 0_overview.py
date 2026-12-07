import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import META, R, chi, master
from filters import chips, empty_guard, filtered, is_filtered
from pipeline import WILAYAH, destination_summary

C = T.C
b = master()
full = b["dedup"]
m = filtered()

T.page_header(
    "Ringkasan Eksekutif",
    "Preferensi, rating, dan segmentasi wisatawan di Bali, Malang, dan Yogyakarta",
    "Dashboard ini menjawab lima rumusan masalah final project menggunakan ulasan TripAdvisor pada 30 objek wisata. "
    "Angka uji dan model mengikuti notebook <i>FP_ADS_3_diperbaiki</i>; grafik deskriptif menyesuaikan filter di sidebar.",
    [("Periode kunjungan: <b>Jan 2013 – Okt 2022</b>", "sand"), ("Dataset utama: <b>master_dedup</b>", ""), *chips()],
)
if empty_guard(m):
    st.stop()

n, nu = len(m), m.UserId.nunique()
rm, ph = m.Rating.mean(), (m.Rating >= 4).mean() * 100
pdom = (m.GeoGroup == "Indonesia").mean() * 100


def delta(v, base, fmt):
    if not is_filtered():
        return None
    d = v - base
    if abs(d) < 1e-9:
        return ("sama dengan seluruh data", "flat")
    return (f"{'▲' if d > 0 else '▼'} {fmt.format(abs(d))} vs seluruh data", "up" if d > 0 else "down")


k = st.columns(6, gap="small")
with k[0]:
    T.kpi("Catatan ulasan", f"{n:,}", f"{n / len(full):.0%} dari data utama" if is_filtered()
          else f"{len(b['full']) - len(full):,} kandidat duplikasi dihapus", "review")
with k[1]:
    T.kpi("Wisatawan unik", f"{nu:,}", f"{n / nu:.2f} ulasan per wisatawan", "users")
with k[2]:
    T.kpi("Rata-rata rating", f"{rm:.2f}<small> / 5</small>", "Median 4 pada skala 1–5", "star", delta(rm, full.Rating.mean(), "{:.2f}"))
with k[3]:
    T.kpi("Rating tinggi (4–5)", f"{ph:.1f}<small>%</small>", "Target model HighRating", "thumb",
          delta(ph, (full.Rating >= 4).mean() * 100, "{:.1f} poin"))
with k[4]:
    T.kpi("Wisatawan Indonesia", f"{pdom:.1f}<small>%</small>", "Proporsi catatan dari wisatawan domestik", "home")
with k[5]:
    T.kpi("Objek wisata", f"{m.Attraction.nunique()}", f"{m.Destination.nunique()} destinasi · 10 objek per destinasi", "pin")

T.spacer(18)
ds = destination_summary(m)
c1, c2 = st.columns([1.05, 1], gap="medium")
with c1, T.card():
    fig = go.Figure()
    fig.add_bar(x=ds.Destination, y=ds.n_review, name="Ulasan", marker_color=[T.DEST_COLORS[d] for d in ds.Destination],
                text=[f"{v:,}<br>{v / ds.n_review.sum():.1%}" for v in ds.n_review], textposition="outside", cliponaxis=False,
                customdata=ds[["n_user", "pct_high"]],
                hovertemplate="<b>%{x}</b><br>Ulasan: %{y:,}<br>Wisatawan: %{customdata[0]:,}<br>% rating 4–5: %{customdata[1]:.1f}%<extra></extra>")
    fig.add_scatter(x=ds.Destination, y=ds.rating_mean, name="Rata-rata rating", yaxis="y2", mode="markers+text",
                    marker=dict(size=16, color="white", line=dict(width=3, color=C["accent"])),
                    text=[f"★ {v:.2f}" for v in ds.rating_mean], textposition="top center",
                    textfont=dict(color=C["accent"], size=13), hovertemplate="<b>%{x}</b><br>Rating: %{y:.2f}<extra></extra>")
    fig.update_layout(title="Bali menguasai volume ulasan; Malang paling dipuaskan",
                      yaxis=dict(title="Jumlah ulasan", range=[0, ds.n_review.max() * 1.25]),
                      yaxis2=dict(overlaying="y", side="right", range=[1, 5.4], tickvals=[1, 2, 3, 4, 5], showgrid=False,
                                  title="Rata-rata rating", tickfont=dict(color=C["accent"])), bargap=0.45)
    T.show(fig, 380)
with c2, T.card():
    ts = m.groupby("Date").agg(n=("Rating", "size"), r=("Rating", "mean")).reset_index()
    fig = go.Figure(go.Scatter(x=ts.Date, y=ts.n, mode="lines", fill="tozeroy", line=dict(color=C["primary_2"], width=2),
                               fillcolor="rgba(124,196,228,0.28)", customdata=ts.r,
                               hovertemplate="%{x|%b %Y}<br>Ulasan: %{y:,}<br>Rating: %{customdata:.2f}<extra></extra>"))
    fig.add_vline(x=pd.Timestamp("2020-03-01").timestamp() * 1000, line=dict(color=C["warning"], dash="dash"))
    fig.add_annotation(x=pd.Timestamp("2020-03-01"), y=1, yref="paper", text="Pandemi", showarrow=False,
                       xanchor="left", xshift=6, font=dict(color="#A86F12", size=11))
    fig.update_layout(title="Catatan ulasan per bulan", yaxis_title="Ulasan", showlegend=False)
    T.show(fig, 380)

# --- Jawaban 5 rumusan masalah ---------------------------------------------
T.spacer(8)
T.section("Jawaban atas 5 rumusan masalah", "Ringkasan dari bagian Kesimpulan notebook. Klik untuk melihat bukti lengkap di tiap halaman.")
mc = R("model_compare").query("Data == 'Utama (master_dedup)'").set_index("Model")
A, D = chi("A."), chi("D. Objek × jenis perjalanan di Bali")
fds = destination_summary(full).set_index("Destination")
RMS = [
    ("RM 1", "Karakteristik & performa objek di tiga wilayah",
     f"Malang rating tertinggi ({fds.loc['Malang', 'rating_mean']:.2f}), Yogyakarta terendah ({fds.loc['Yogyakarta', 'rating_mean']:.2f}). "
     "Populer tidak selalu dinilai tinggi: Kuta Beach (3,41) dan Yogyakarta Palace (3,50) ramai tetapi ber-rating rendah.",
     "views/2_rm1.py"),
    ("RM 2", "Preferensi berdasarkan jenis perjalanan",
     f"Bali didominasi Couples; Malang & Yogyakarta didominasi Friends. Di Bali, Waterbom condong ke keluarga (Affinity 2,10) "
     f"dan Nusa Dua ke bisnis (3,89); V = {D['Cramers_V']:.3f}.", "views/3_rm2.py"),
    ("RM 3", "Keterkaitan karakteristik wisatawan dengan objek",
     f"Asal geografis berkaitan dengan pilihan destinasi (V = {A['Cramers_V']:.3f}, sedang): 98,9% wisatawan Australia & Oceania "
     "ke Bali, 12,3% wisatawan Indonesia ke Malang.", "views/4_rm3.py"),
    ("RM 4", "Karakteristik yang berasosiasi dengan rating tinggi",
     f"Objek jauh lebih menentukan (AUC {mc.loc['2. Objek wisata saja', 'CV_AUC']:.3f}) daripada profil wisatawan "
     f"(AUC {mc.loc['1. Wisatawan saja', 'CV_AUC']:.3f}). Pada objek yang sama, wisatawan mancanegara OR 0,57–0,69 vs Indonesia.",
     "views/5_rm4.py"),
    ("RM 5", "Strategi pengembangan tiap wilayah",
     "Bali: jaga unggulan & perbaiki pantai ramai, uji paket Uluwatu–Tanah Lot. Malang: pasar domestik, Bromo & Semeru. "
     "Yogyakarta: perbaiki Yogyakarta Palace & Malioboro, promosikan Jomblang Cave.", "views/6_rm5.py"),
]
cols = st.columns(5, gap="small")
for col, (n_, q, a, page) in zip(cols, RMS):
    with col:
        st.markdown(f'<div class="rm-card"><div class="rm-n">{n_}</div><div class="rm-q">{q}</div><div class="rm-a">{a}</div></div>',
                    unsafe_allow_html=True)
        st.page_link(page, label="Lihat bukti →")

T.spacer(10)
T.insight("Catatan membaca", "Semua hubungan bersifat asosiasi, bukan sebab-akibat",
          f"Data adalah ulasan tercatat, bukan seluruh pengunjung; 99,2% catatan berasal dari era pra-pandemi. "
          f"Hanya {META()['user_multi_dest']['Malang']} wisatawan Malang dan tidak satu pun wisatawan Yogyakarta yang mengulas lebih dari satu objek, "
          "sehingga analisis keranjang kunjungan terbatas pada Bali.", "warn")
T.footer()
