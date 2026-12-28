# Laporan tahap 1

Keputusan: **lanjut ke model ML.** Syaratnya ditulis di `src/patokan.py` sebelum hasil patokan dilihat, dan tiga patokan memenuhinya.

## Data
4.723.336 baris, 109.570 deret, 99 negara, 5.104 pasar, Januari 1990 sampai Desember 2026. Setelah jadi Parquet: 23 MB.

| Pemeriksaan | Hasil |
|---|---|
| Baris ganda (deret dan bulan sama) | 0 |
| Harga kosong atau <= 0 | 0 |
| Harga USD kosong | 2.455 |
| Baris `aggregate` | 1.020.484 (22%), 32 negara |
| Baris `actual,aggregate` | 20.969 |
| Pasar-komoditas yang mata uangnya pernah berganti | 464 |
| Harga yang melompat >3x lalu kembali bulan berikutnya | 1.678, dibuang |
| Kelengkapan bulan deret `actual` (rentang >= 24 bulan) | rata-rata 78% |
| Harga eceran `actual` yang sama persis dengan bulan sebelumnya | 29% |

![Baris per tahun](gambar/1_baris_per_tahun.png)

**Indonesia hampir tidak ikut.** Dari 347.002 baris, 294.598 berstatus `aggregate`. Hanya 10 deret `actual` yang cukup panjang, dan berhenti Maret 2020. Baris `aggregate` tidak dicampur, sesuai rancangan.

## Definisi lonjakan
Harga naik lebih dari 20% dalam tiga bulan, di luar laju inflasi wajar negaranya. Laju wajar adalah median kenaikan 12 bulan terakhir semua deret di negara itu, dibagi empat, minimal nol.

Ambang dipilih dari data sebelum 2020: angka bulat yang paling dekat dengan 1 dari 10 pengamatan.

| Ambang | 15% | **20%** | 25% | 30% | 40% |
|---|---|---|---|---|---|
| Pengamatan yang melonjak | 14,4% | **10,7%** | 8,1% | 6,4% | 4,1% |

Hanya pangan, baris `actual`, eceran dan grosir, dengan minimal 24 bulan riwayat. Hasilnya 1.746.197 pengamatan dari 37.229 deret di 89 negara; 1.541.329 punya label.

![Per kategori](gambar/2_lonjakan_per_kategori.png)
![Per waktu](gambar/3_lonjakan_per_waktu.png)

## Patokan sederhana
Diukur pada 347.287 pengamatan, Januari 2023 sampai September 2024. Angka: ketepatan 10% peringatan teratas dibagi tingkat lonjakan dasar (11,8% dan 12,5%). Selang 95% dari bootstrap per negara.

| Patokan | 2023 | 2024 | 2024, data terlambat 1 bulan |
|---|---|---|---|
| **Harga di bawah rata-rata 12 bulannya** | **2,9x** (2,3-3,7) | **3,2x** (2,7-3,7) | **2,5x** (2,2-2,9) |
| Negara, kategori, bulan yang sama dulu | 2,2x (1,8-3,1) | 2,0x (1,6-2,3) | 1,8x (1,4-2,5) |
| Seberapa sering deret itu melonjak dulu | 2,1x (1,7-2,6) | 2,0x (1,6-2,5) | 2,1x (1,7-2,6) |
| Harga sedang naik cepat | 1,1x (0,9-1,3) | 1,2x (1,0-1,4) | 1,4x (1,2-1,7) |
| Lonjakan terbaru di negara itu | 1,1x (0,8-1,4) | 1,0x (0,7-1,4) | 1,0x (0,6-1,4) |

Pada 2024, 40% dari 10% peringatan teratas benar-benar diikuti lonjakan. Jadi 60% masih alarm palsu.

Kolom terakhir memakai baris yang skor bulan sebelumnya tersedia, jadi tingkat dasarnya sedikit berbeda. Uji ini penting karena harga yang salah catat terlalu rendah otomatis tampak melonjak. Sinyal melemah tetapi bertahan, jadi bukan hanya akibat salah catat pada bulan t.

![Patokan](gambar/4_patokan.png)
![Per negara](gambar/5_per_negara.png)

Patokan harga rendah lebih baik dari menebak acak di semua 39 negara yang punya minimal 50 lonjakan.

## Yang harus dibaca hati-hati
- "Lonjakan" di sini termasuk harga yang pulih dari titik rendah, misalnya setelah panen. Itu belum tentu krisis pangan.
- Sekitar 9% pengamatan 2023 sampai September 2024 tidak punya harga tiga bulan kemudian, jadi tidak dinilai. Pasar yang berhenti tercatat bisa jadi justru yang bermasalah.
- Aturan salah catat melihat satu bulan ke depan. Hanya 1.678 baris yang terkena, tetapi sistem yang berjalan langsung tidak bisa melakukannya.
- Pemeriksaan kualitas umum (jumlah baris, sebaran perubahan bulanan) mencakup 2025-2026. Label lonjakan dan patokan tidak pernah dihitung untuk harga 2025 ke atas.

## Yang harus dikalahkan model
"Harga di bawah rata-rata 12 bulannya", dengan ukuran yang sama dan data terlambat satu bulan.
