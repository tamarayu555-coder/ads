import plotly.graph_objects as go
import streamlit as st

import theme as T
from data import META, R, master
from pipeline import WILAYAH, destination_summary

C = T.C
d = master()["dedup"]
ds = destination_summary(d).set_index("Destination")
strat = R("strategi")
mu = R("model_compare").query("Data == 'Utama (master_dedup)'").set_index("Model")

T.page_header(
    "Rumusan masalah 5",
    "Bagaimana strategi pengembangan pariwisata pada setiap wilayah?",
    "Rekomendasi disusun dari bukti analisis RM 1–4 (tabel strategi data-driven pada sel 131 notebook): unggulan, prioritas perbaikan, "
    "potensi promosi, pasar asal, segmen, preferensi objek, dan bundling.",
    [("Hasil notebook · data penuh", "teal")],
)
T.answer("Jawaban RM 5", "Fokus pada kualitas objek, sesuaikan promosi per pasar, dan uji paket hanya bila ada dasar empiris", [
    "<b>Bali:</b> pertahankan Waterbom, Sacred Monkey Forest, Uluwatu, dan Tanah Lot sebagai jangkar. Perbaiki pantai yang ramai tetapi "
    "ratingnya rendah (Kuta, Seminyak) dan Tegenungan. Uji coba paket Uluwatu–Tanah Lot (lift 1,72; 635 wisatawan; konsisten di semua segmen). "
    "Buat paket keluarga Waterbom untuk pasar Australia.",
    "<b>Malang:</b> fokus pada pasar domestik dan segmen Friends/Family, dengan Bromo dan Semeru sebagai unggulan. Perbaiki Malang City Square (3,58). "
    "Belum ada dasar empiris untuk paket bundling (tidak ada aturan dengan ≥ 10 wisatawan).",
    "<b>Yogyakarta:</b> prioritaskan perbaikan Yogyakarta Palace (3,50), yang lebih banyak dikunjungi mancanegara, serta Malioboro (3,81). "
    "Promosikan Jomblang Cave (4,50; CI cukup sempit) dan Ullen Sentalu; garap pasar Amerika dan domestik.",
    f"<b>Lintas wilayah:</b> rating lebih ditentukan objek (AUC {mu.loc['2. Objek wisata saja', 'CV_AUC']:.3f}) daripada profil wisatawan "
    f"(AUC {mu.loc['1. Wisatawan saja', 'CV_AUC']:.3f}), sehingga upaya menaikkan kepuasan sebaiknya difokuskan pada layanan dan fasilitas di objek.",
])

T.spacer(14)
T.section("Tabel strategi per wilayah", "Setiap baris menghubungkan bukti analisis dengan rekomendasi.")
tabs = st.tabs(WILAYAH)
for tab, kota in zip(tabs, WILAYAH):
    with tab:
        T.spacer(6)
        sub = d[d.Destination == kota]
        k = st.columns(4, gap="small")
        with k[0]:
            T.kpi("Ulasan", f"{int(ds.loc[kota, 'n_review']):,}", f"{ds.loc[kota, 'n_review'] / len(d):.1%} dari seluruh catatan", "review")
        with k[1]:
            T.kpi("Rata-rata rating", f"{ds.loc[kota, 'rating_mean']:.2f}", f"{ds.loc[kota, 'pct_rating_low']:.1f}% rating 1–2", "star")
        with k[2]:
            T.kpi("Rating 4–5", f"{ds.loc[kota, 'pct_high']:.1f}%", "Proporsi wisatawan puas", "thumb")
        with k[3]:
            T.kpi("Segmen & asal dominan", sub.VisitMode.mode()[0], f"Asal dominan: {sub.Origin.mode()[0]}", "users")
        T.spacer(12)
        rows = strat[strat.Wilayah == kota]
        html = '<div class="strat"><div class="h">Aspek</div><div class="h">Bukti dari analisis</div><div class="h">Rekomendasi</div>'
        for r in rows.itertuples():
            html += f'<div class="a">{T.esc(r.Aspek)}</div><div>{T.esc(r[3])}</div><div class="r">{T.esc(r.Rekomendasi)}</div>'
        st.markdown(html + "</div>", unsafe_allow_html=True)
st.download_button("Unduh tabel strategi (CSV)", strat.to_csv(index=False).encode("utf-8-sig"), "strategi_wilayah.csv", "text/csv")

# --- Bukti pendukung -----------------------------------------------------------
T.spacer(16)
T.section("Bukti pendukung", "Prioritas perbaikan (≥ 20 ulasan, rating < 3,95), potensi promosi (5–150 ulasan, rating ≥ 4,5), dan aturan bundling.")
c1, c2 = st.columns([1.35, 1], gap="medium")
with c1, T.card():
    pr = R("prioritas").sort_values("Mean_Rating", ascending=False)
    fig = go.Figure(go.Bar(y=[f"{a} · {k}" for a, k in zip(pr.Attraction, pr.Destination)], x=pr.Mean_Rating, orientation="h",
                           marker_color=[C["danger"] if v < 3.75 else C["warning"] for v in pr.Mean_Rating],
                           text=[f"{v:.2f} · {p:.0f}% puas · n={n:,}" for v, p, n in zip(pr.Mean_Rating, pr.Proporsi_HighRating, pr.Jumlah_Ulasan)],
                           textposition="outside", cliponaxis=False))
    fig.add_vline(x=d.Rating.mean(), line=dict(color=C["text_2"], dash="dot"))
    fig.update_layout(title="Prioritas perbaikan layanan & fasilitas", xaxis=dict(title="Rata-rata rating", range=[3, 4.7]), margin=dict(r=40))
    T.show(fig, 400)
    st.caption("Merah = rating < 3,75 (Kuta Beach, Yogyakarta Palace, Malang City Square). Garis titik = rata-rata seluruh ulasan (4,16).")
with c2:
    with T.card():
        st.markdown("**Potensi promosi (hidden gem)**")
        hg = R("hidden_gems").merge(R("dest")[["Attraction", "ci95_low", "ci95_high"]], on="Attraction")
        hg["CI 95%"] = [f"{a:.2f}–{b_:.2f}" for a, b_ in zip(hg.ci95_low, hg.ci95_high)]
        st.dataframe(hg[["Attraction", "Destination", "Jumlah_Ulasan", "Mean_Rating", "CI 95%"]], hide_index=True, width="stretch",
                     column_config={"Mean_Rating": st.column_config.NumberColumn("Rating", format="%.2f"),
                                    "Attraction": "Objek", "Destination": "Wilayah", "Jumlah_Ulasan": "n"})
        st.caption("Mount Semeru masuk Star Attraction di matriks Malang, sehingga tidak dihitung sebagai hidden gem di tabel strategi.")
    T.spacer(8)
    bs = R("basket_summary")
    st.markdown("**Basket kunjungan (wisatawan dengan ≥ 2 objek)**")
    st.dataframe(bs.rename(columns={"n_basket": "Basket", "rules_support_2pct": "Aturan (support 2%)", "rules_valid": "Aturan valid"}),
                 hide_index=True, width="stretch")
    rng = META()["malang_rule_count_range"]
    st.caption(f"Malang: aturan lolos support/confidence tetapi hanya didukung {rng[0]}–{rng[1]} wisatawan (< 10). Yogyakarta: tidak ada wisatawan dengan ≥ 2 objek.")
with T.card():
    rv = R("rules_valid").copy()
    rv["Aturan"] = rv.Antecedents + " → " + rv.Consequents
    rv = rv.drop_duplicates("Aturan").sort_values("lift")
    fig = go.Figure(go.Bar(y=rv.Aturan, x=rv.lift, orientation="h", marker_color=[C["primary"] if s else "#B8BEC8" for s in rv.Stabil],
                           text=[f"lift {l:.2f} · {c:,} wisatawan · conf {f:.0%}" for l, c, f in zip(rv.lift, rv["count"], rv.confidence)],
                           textposition="outside", cliponaxis=False))
    fig.add_vline(x=1, line=dict(color="#98A2B3", dash="dot"))
    fig.update_layout(title="Bali: Uluwatu dan Tanah Lot paling kuat diulas oleh wisatawan yang sama",
                      xaxis=dict(title="Lift (1 = tidak ada keterkaitan)", range=[0, rv.lift.max() * 1.85]), yaxis=dict(tickfont=dict(size=10.5)))
    T.show(fig, 430)
    st.caption("10 aturan valid pada min. support 2% (count ≥ 10, lift > 1); semuanya stabil (muncul pada ≥ 2 ambang support). "
               "Tanpa identitas perjalanan, aturan ini tidak membuktikan kunjungan dalam satu perjalanan.")

# --- Kesimpulan ---------------------------------------------------------------
T.spacer(16)
T.section("Keterbatasan & saran")
c1, c2 = st.columns(2, gap="medium")
with c1:
    T.insight("Keterbatasan", "Baca rekomendasi dengan konteks berikut",
              "1. Data adalah ulasan tercatat (TripAdvisor), bukan seluruh pengunjung; ± 99% dari periode pra-pandemi.<br>"
              "2. Kandidat duplikasi dihapus; uji sensitivitas menunjukkan kesimpulan tidak berubah bila seluruh transaksi dipakai.<br>"
              "3. UserId Yogyakarta tidak tercatat di lebih dari satu objek, sehingga analisis tingkat wisatawan dan bundling di Yogyakarta terbatas.<br>"
              "4. Sampel Malang kecil; sebagian uji memakai uji permutasi dan dibaca eksploratif.<br>"
              "5. Tidak ada identitas perjalanan, sehingga association rules bukan bukti kunjungan dalam satu perjalanan.<br>"
              "6. AttractionType hampir identik dengan objek, sehingga efek “jenis wisata” tidak dapat dipisahkan dari efek objek.", "warn")
with c2:
    T.insight("Saran penelitian lanjutan", "Data yang dibutuhkan berikutnya",
              "Menambahkan teks ulasan (analisis sentimen dan topik keluhan), data harga dan fasilitas, serta identitas perjalanan "
              "agar faktor penentu rating dan pola kunjungan dalam satu perjalanan dapat dianalisis.", "navy")
    T.spacer(8)
    with st.expander("Catatan konsistensi notebook (sel 128)"):
        st.markdown("Sel 128 masih memuat teks strategi lama (`strategi_map`) yang tidak sejalan dengan hasil terbaru:\n"
                    "- Malang: “jalur pantai selatan memiliki asosiasi kunjungan kuat” — sel 117 menunjukkan **tidak ada** aturan Malang "
                    "yang didukung ≥ 10 wisatawan.\n"
                    "- Bali: “Kuta Beach–Waterbom Bali (Family)” — aturan segmen Family di sel 118 hanya Uluwatu–Tanah Lot; "
                    "Waterbom → Kuta muncul di segmen Solo.\n\n"
                    "Dashboard ini memakai tabel strategi data-driven (sel 131) dan Kesimpulan (sel 132). Pertimbangkan menghapus atau "
                    "memperbarui sel 128 di notebook.")
T.footer()
