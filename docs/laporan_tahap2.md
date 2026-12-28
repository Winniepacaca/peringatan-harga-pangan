# Laporan tahap 2

Hasil: **model mengalahkan patokan di 2023 dan 2024.** Aturannya ditulis di `docs/rancangan.md` sebelum model dilatih. Harga 2025 ke atas belum dibaca.

## Cara
- 22 fitur dari harga: perubahan 1-12 bulan, jarak dari rata-rata, goyangan harga, pola musim, riwayat lonjakan, dan gerak pasar lain di negara yang sama. Ditambah kategori pangan.
- Prediksi bulan t hanya melihat harga sampai t-1. Dites dengan mengacak dan menghapus harga masa depan.
- Tanpa fitur negara dan tanpa data luar (cuaca, kurs, konflik).

## Pemilihan model, 2021-2022

| Model | Average precision | Ketepatan 10% teratas |
|---|---|---|
| Patokan harga rendah | 0,232 | 31,9% |
| Logistik | 0,310 | 36,8% |
| Boosting 15 daun | 0,335 | 38,2% |
| **Boosting 31 daun** | **0,338** | 38,2% |
| Boosting 63 daun | 0,337 | 38,2% |

Beda antar ukuran boosting sangat kecil. Yang membantu adalah fitur dan bentuk nonlinearnya, bukan penyetelan.

## Dibandingkan patokan, 2023-2024
324.319 pengamatan. Selang 95% dari bootstrap per negara, berpasangan.

| | 2023 | 2024 (sampai September) |
|---|---|---|
| Tingkat lonjakan dasar | 11,3% | 12,6% |
| **Model** | **38,3%** (3,4x) | **38,6%** (3,1x) |
| Patokan harga rendah | 30,7% (2,7x) | 31,9% (2,5x) |
| Selisih | +7,6 poin (3,7 sampai 11,8) | +6,7 poin (4,6 sampai 9,4) |
| Lonjakan yang tertangkap 10% peringatan | 34% | 31% |

![Model dan patokan](gambar/6_model_vs_patokan.png)

Peluang yang disebut model cukup sesuai kenyataan: kelompok tertinggi rata-rata ditebak 41% dan terjadi 38%.

Model lebih baik di 31 dari 39 negara dan di semua kategori. Keunggulannya tipis untuk daging, susu, dan kacang-kacangan.

![Per kategori](gambar/7_model_per_kategori.png)

Fitur paling berpengaruh: harga di bawah rata-rata 12 bulan, pola musim komoditas di negara itu, dan seberapa goyang harganya.

## Indonesia: belum bisa disimpulkan
Diuji terpisah pada 5.430 deret `aggregate`, tanpa ikut melatih model.

| | 2023 | 2024 |
|---|---|---|
| Pengamatan | 54.643 | 2.369 |
| Model | 28,0% (2,6x) | 18,5% (3,1x) |
| Patokan harga rendah | **48,1%** (4,5x) | 5,1% (0,8x) |

Pada 2023 model **kalah** jauh. Dua hal membuat angka ini rapuh:
- Data rutin baru mulai 2020, jadi pola musimnya pendek, dan mulai Februari 2024 sebagian besar deret hilang.
- Lonjakan 2023 terutama cabai, bawang merah, dan bawang putih, yang naik hampir serentak secara nasional. Ribuan baris itu lebih mirip beberapa kejadian daripada ribuan bukti.

Tidak ada setelan yang diubah setelah melihat hasil ini.

## Batasan
- Sekitar 6 dari 10 peringatan teratas tetap alarm palsu.
- Tahun 2023-2024 sudah pernah dilihat saat patokan dihitung di tahap 1. Uji yang benar-benar bersih adalah 2025 ke atas.
- Lonjakan termasuk pulihnya harga dari titik rendah, belum tentu krisis.
- Pengamatan yang harganya tidak tercatat tiga bulan kemudian tidak dinilai.
- Aturan pembuangan salah catat melihat satu bulan ke depan (1.678 baris).
