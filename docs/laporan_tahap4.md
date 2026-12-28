# Laporan tahap 4: satu putaran perbaikan

Hasil: **model baru menggantikan model tahap 2, tetapi kenaikannya kecil.** Aturan dan daftar percobaan ditulis di `docs/rancangan.md` sebelum diuji.

Model baru adalah rata-rata peluang dari dua model dengan 22 fitur tahap 2: boosting yang belajar lebih pelan (0,03 x 600 pohon) dan extra trees (300 pohon).

## Pemilihan (2019-2020 dan 2021-2022)
AP = average precision. Perubahan dihitung terhadap pemenang langkah sebelumnya, rata-rata dua jendela, selang 95% dari bootstrap per negara.

| Langkah | Calon | AP 2019-20 | AP 2021-22 | Perubahan AP (selang 95%) | Lolos |
|---|---|---|---|---|---|
| | Model tahap 2 | 0,3408 | 0,3377 | | |
| 1 | + pasar sekitar | 0,3391 | 0,3354 | -0,0055 sampai +0,0012 | tidak |
| 2 | **pelan (0,03 x 600)** | 0,3433 | 0,3389 | +0,0003 sampai +0,0033 | ya, dipilih |
| 2 | banyak (0,06 x 600) | 0,3410 | 0,3375 | -0,0026 sampai +0,0018 | tidak |
| 2 | pelan, 63 daun | 0,3438 | 0,3379 | -0,0006 sampai +0,0035 | tidak |
| 2 | separuh fitur | 0,3437 | 0,3384 | +0,0001 sampai +0,0035 | ya |
| 2 | waktu paruh 5 tahun | 0,3427 | 0,3364 | -0,0040 sampai +0,0041 | tidak |
| 2 | waktu paruh 10 tahun | 0,3411 | 0,3365 | -0,0037 sampai +0,0021 | tidak |
| 2 | bobot akar per negara | 0,3434 | 0,3341 | -0,0037 sampai +0,0027 | tidak |
| 3 | boosting + logistik | 0,3456 | 0,3326 | -0,0082 sampai +0,0037 | tidak |
| 3 | **boosting + extra trees** | 0,3472 | 0,3410 | +0,0002 sampai +0,0058 | ya, dipilih |
| 3 | ketiganya | 0,3478 | 0,3359 | -0,0046 sampai +0,0061 | tidak |

## Perbandingan di 2023 dan 2024 (sekali)
| Tahun | Tepat 10% teratas: patokan | Model tahap 2 | Model baru | Selisih baru - lama (selang 95%) | AP lama | AP baru | Selisih AP (selang 95%) |
|---|---|---|---|---|---|---|---|
| 2023 | 30,7% | 38,3% | 39,3% | -0,2 sampai +2,4 poin | 0,3443 | 0,3600 | +0,008 sampai +0,024 |
| 2024 (sampai September) | 31,9% | 38,6% | 38,9% | -0,1 sampai +0,9 poin | 0,3470 | 0,3482 | -0,002 sampai +0,006 |

Syarat penggantian terpenuhi: AP lebih tinggi dan ketepatan tidak lebih rendah di kedua tahun. Namun kenaikan ketepatan belum terpisah jelas dari kebetulan di kedua tahun, dan kenaikan AP hanya jelas di 2023.

## Batasan
- Sebelas calon dicoba dan dua pemenang langkah lolos dengan batas bawah tipis di atas nol. Sebagian kenaikan saat pemilihan bisa berasal dari kebetulan.
- 2023-2024 sudah pernah dipakai menilai model tahap 2, jadi bukan data yang benar-benar baru.
- Fitur pasar sekitar diuji hanya dengan jarak 250 km dan komoditas yang sama. Median harga komoditas senegara sudah ada di model, dan mungkin sudah memuat sebagian besar informasinya (dugaan, belum diuji).
- Model baru belum diuji di Indonesia. Kesimpulan tahap 2 untuk Indonesia masih berlaku hanya untuk model lama.
- Harga 2025 ke atas tetap belum dibaca.
