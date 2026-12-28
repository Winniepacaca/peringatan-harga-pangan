# Laporan tahap 3: data tambahan

Hasil: **tidak ada data tambahan yang terbukti memperbaiki model. Model tahap 2 tetap dipakai.** Aturannya ditulis di `docs/rancangan.md` sebelum tiap data diuji.

## Lebih banyak baris hampir tidak membantu
Model tahap 2 dilatih dengan sebagian deret, dinilai di 2021-2022.

| Baris latih | 40 ribu | 80 ribu | 199 ribu | 399 ribu | 794 ribu |
|---|---|---|---|---|---|
| Ketepatan 10% teratas | 36,6% | 36,9% | 37,7% | 37,9% | 38,2% |

## Informasi baru
Tiap kelompok ditambahkan sendiri-sendiri. Selang 95% dari bootstrap per negara, berpasangan.

| Data | Average precision | Perubahan (selang 95%) | Ketepatan 10% teratas | Lolos |
|---|---|---|---|---|
| Model tahap 2 | 0,3377 | | 38,2% | |
| + kurs | 0,3368 | -0,007 sampai +0,006 | 38,5% | tidak |
| + harga dunia | 0,3206 | -0,026 sampai -0,007 | 36,7% | tidak |
| + hujan | 0,3405 | -0,004 sampai +0,008 | 38,4% | tidak |

Karena tidak ada yang lolos, perbandingan di 2023-2024 tidak dijalankan. Harga 2025 ke atas tetap belum dibaca.

## Dugaan penyebab (belum diuji)
- Harga dunia sama untuk semua pasar pada bulan yang sama, jadi model mudah menghafal kejadian lama.
- Dampak kurs dan panen mungkin sudah tampak di harga lokal dan pola musimnya.

## Batasan uji hujan
- Hanya sekitar 64% pengamatan yang punya data hujan. India, Yordania, Tajikistan, dan Palestina tidak tersedia, Burundi memakai kode wilayah yang tidak bisa dicocokkan, dan Uganda hanya cocok 28%.
- "Tidak lolos" berarti belum terbukti membantu, bukan terbukti tidak berguna. Kenaikan kecil masih mungkin.
- Hujan dihitung di wilayah pasar, padahal pangannya bisa ditanam di tempat lain.
- Rata-rata hujan jangka panjang dari sumber mencakup tahun-tahun yang lebih baru dari awal data latih.

## Sumber
- [Curah hujan per wilayah](https://data.humdata.org/organization/wfp), WFP dari CHIRPS via HDX, CC BY. Versi file: `docs/versi_data_hujan.json`.
- [Commodity Markets (Pink Sheet)](https://www.worldbank.org/en/research/commodity-markets), Bank Dunia, edisi 2 Desember 2026.
- [Global P-codes](https://data.humdata.org/dataset/global-pcodes), HDX, CC BY-IGO, versi legacy.
