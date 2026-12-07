import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import META, R, master
from pipeline import GEO_ORDER

C = T.C
b = master()
full, dd = b["full"], b["dedup"]

T.page_header(
    "Data & Metodologi",
    "Dari 9 tabel mentah ke dataset analisis",
    "Kualitas data, integrasi, keputusan deduplikasi, variabel turunan, dan aturan membaca uji statistik yang dipakai di semua halaman.",
    [("Data penuh", "teal")],
)

k = st.columns(4, gap="small")
with k[0]:
    T.kpi("Transaksi terintegrasi", f"{len(full):,}", "master_full: tanpa baris hilang/bertambah", "review")
with k[1]:
    T.kpi("Dataset utama", f"{len(dd):,}", f"master_dedup: {len(full) - len(dd):,} kandidat duplikasi dihapus", "thumb")
with k[2]:
    T.kpi("Periode sesuai deskripsi", f"{b['n_claim']}", f"Hanya {b['n_claim'] / len(full):.3%} transaksi di Okt 2022–Jan 2023", "calendar")
with k[3]:
    T.kpi("Asal tak diketahui", f"{META()['n_geo_unknown']}", "Catatan dikeluarkan dari analisis asal geografis", "globe")

T.spacer(14)
t1, t2, t3, t4 = st.tabs(["Kualitas & integrasi", "Kandidat duplikasi", "Variabel turunan", "Cara membaca uji"])
with t1:
    T.spacer(6)
    T.insight("Temuan kualitas data", "Periode data berbeda dengan deskripsi dataset",
              "Deskripsi menyebut Oktober 2022 – Januari 2023, tetapi kunjungan tercatat sejak Januari 2013 hingga Oktober 2022 "
              "(puncak 2016). Periode di deskripsi kemungkinan adalah waktu crawling.", "warn")
    T.spacer(10)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown("**Struktur 9 tabel mentah**")
        st.dataframe(b["raw_shapes"], hide_index=True, width="stretch")
        st.markdown("**Missing value & duplikasi pada tabel yang dipakai**")
        st.dataframe(b["quality"], hide_index=True, width="stretch")
    with c2:
        st.markdown("**Integritas relasi (foreign key)**")
        st.dataframe(b["fk"], hide_index=True, width="stretch")
        st.markdown("""**Langkah preprocessing**
1. Tabel User hanya memakai `UserId`, `CountryId`, `ContenentId`; Region & City tidak dipakai.
2. Rating di luar 1–5 dan bulan di luar 1–12: tidak ditemukan.
3. Country: `NIGERIA` → `Nigeria`; `Asia`, `Europe`, `-` → `Unclassified`.
4. Integrasi Transaction ⨝ User ⨝ Country ⨝ Continent ⨝ Item ⨝ Type ⨝ Mode menghasilkan 52.930 baris.
5. Cyprus dan Unclassified terpetakan ke dua benua berbeda pada data sumber.""")
with t2:
    T.spacer(6)
    st.markdown("Kombinasi `UserId, AttractionId, VisitYear, VisitMonth, VisitModeId, Rating` yang identik ditandai sebagai "
                "**kandidat duplikasi**. Dataset utama menghapus kelebihannya; seluruh transaksi dipakai untuk uji sensitivitas.")
    s = R("sensitivitas_dup")
    c1, c2 = st.columns([1.2, 1], gap="medium")
    with c1, T.card():
        fig = go.Figure()
        for v, col in zip(["Seluruh transaksi", "Tanpa kandidat duplikasi"], [C["sky"], C["primary_2"]]):
            x = s[s.Versi == v]
            fig.add_bar(x=x.Destination, y=x.n_record, name=v, marker_color=col, text=[f"{a:,}" for a in x.n_record],
                        textposition="outside", cliponaxis=False)
        fig.update_layout(barmode="group", title="Jumlah catatan per destinasi: sebelum vs sesudah", yaxis_title="Catatan")
        T.show(fig, 340)
    with c2:
        piv = s.pivot(index="Destination", columns="Versi", values=["n_record", "rating_mean", "pct_rating_high"])
        piv.columns = [f"{a} · {bb}" for a, bb in piv.columns]
        st.dataframe(piv.round(3), width="stretch")
        T.insight("Dampak", "Kesimpulan tidak berubah",
                  "Yogyakarta paling terdampak (6.931 → 5.331 catatan), tetapi rata-rata rating hanya bergeser 3,995 → 3,962. "
                  "Jumlah wisatawan unik di ketiga destinasi tidak berubah.", "soft")
with t3:
    T.spacer(6)
    gc = R("geo_counts")
    c1, c2 = st.columns([1, 1.1], gap="medium")
    with c1:
        st.markdown("""| Variabel | Definisi |
|---|---|
| **Destination** | Bali / Malang / Yogyakarta dari `AttractionCityId` |
| **Era** | Pra-pandemi (< Mar 2020) · Pandemi (Mar 2020–Des 2021) · Pemulihan (≥ Jan 2022) |
| **Origin** | Domestik (Indonesia) · Internasional · Tidak Diketahui |
| **GeoGroup** | Indonesia dipisah dari Asia; lainnya mengikuti benua; asal tak diketahui dikeluarkan |
| **Rating_Group** | Rendah (1–2) · Sedang (3) · Tinggi (4–5) |
| **HighRating** | 1 jika rating ≥ 4 (target model) |
| **VisitQuarter** | Q1–Q4 dari bulan kunjungan |""")
    with c2, T.card():
        g = gc.reindex(GEO_ORDER)
        fig = go.Figure(go.Bar(y=g.index, x=g.n, orientation="h", marker_color=[T.GEO_COLORS[x] for x in g.index],
                               text=[f"{v:,}" for v in g.n], textposition="outside", cliponaxis=False))
        fig.update_layout(title="Catatan per kelompok asal geografis (GeoGroup)", yaxis=dict(autorange="reversed"),
                          xaxis_title="Catatan", margin=dict(r=40))
        T.show(fig, 320)
with t4:
    T.spacer(6)
    st.markdown("""
- **Unit analisis mengikuti pertanyaan.** Wisatawan × destinasi (asal vs destinasi, asal vs jenis perjalanan), wisatawan × objek
  (asal vs objek, jenis perjalanan vs objek), dan transaksi dengan galat baku dikelompokkan per `UserId` (model rating).
- **Dengan n puluhan ribu, p-value hampir selalu < 0,05.** Karena itu yang ditafsirkan adalah **Cramér's V** (kekuatan) dan
  **residual terstandar** (sel mana yang berbeda; |z| > 3 dianggap menonjol).
- **Label Cramér's V:** < 0,1 sangat lemah · 0,1–0,2 lemah · 0,2–0,3 sedang · > 0,3 kuat (pedoman kasar).
- **Sel harapan kecil:** bila lebih dari 10% frekuensi harapan < 5 (sering di Malang), p-value juga dihitung dengan **uji permutasi** (2.000 permutasi).
- **Validasi model:** pembagian data berbasis `UserId` sehingga satu wisatawan tidak muncul di data latih dan uji sekaligus.
""")
    T.insight("Membaca residual", "Biru = lebih sering dari harapan, oranye = lebih jarang",
              "Residual terstandar = (observasi − harapan) / √harapan. Nilai +5 berarti sel tersebut jauh lebih sering muncul "
              "daripada bila kedua variabel saling bebas.", "soft")
T.footer()
