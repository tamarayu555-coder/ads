# Tourism Analytics Dashboard v2: Bali, Malang, Yogyakarta

Dashboard Streamlit untuk Final Project Analisis Data Statistik B. Dashboard ini mengikuti notebook `FP_ADS_3_diperbaiki.ipynb`
dan menjawab kelima rumusan masalah, masing-masing di halamannya sendiri.

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Folder `results/` sudah berisi seluruh hasil analisis, sehingga dashboard langsung terbuka. Untuk menghitung ulang dari data mentah
(misalnya setelah notebook berubah), hapus folder `results/` atau jalankan:

```bash
python compute_results.py      # ± 3–5 menit
```

## Struktur

```
app.py               navigasi, logo, filter global
pipeline.py          integrasi, deduplikasi, feature engineering, GeoGroup, uji chi-square (tanpa Streamlit)
compute_results.py   replikasi analisis notebook → results/*.parquet
data.py              loader ber-cache + komponen grafik bersama
theme.py             palet warna, CSS, template Plotly, komponen UI
filters.py           filter global (destinasi, jenis perjalanan, asal geografis, tahun)
views/
  0_overview.py      Ringkasan eksekutif + jawaban 5 rumusan masalah
  1_data.py          Kualitas data, kandidat duplikasi, variabel turunan, cara membaca uji
  2_rm1.py           RM1 Karakteristik & performa objek (CI 95%, matriks global & per wilayah)
  3_rm2.py           RM2 Preferensi jenis perjalanan (Affinity Index, uji D, bundling per segmen)
  4_rm3.py           RM3 Asal wisatawan × destinasi / jenis perjalanan / objek (uji A, B, C)
  5_rm4.py           RM4 Faktor rating tinggi (bagian E & F, Regresi Logistik vs KNN)
  6_rm5.py           RM5 Strategi per wilayah (tabel strategi, prioritas, hidden gem, bundling)
  7_explorer.py      Tabel interaktif + unduh CSV
```

## Kesesuaian dengan notebook

Seluruh angka dihitung ulang dengan kode notebook dan sudah dicocokkan dengan output notebook. Yang dicocokkan meliputi
uji chi-square A–D (χ², V, p permutasi), perbandingan model E, sensitivitas F, association rules, metrik validasi silang
Regresi Logistik vs KNN (k = 5), odds ratio, matriks performa, dan tabel strategi.
