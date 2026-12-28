# Laporan uji akhir 2025-2026

Hasil: **berhasil.** Di data yang belum pernah dibuka, model lebih tepat dari patokan di kedua tahun, dan selisihnya jelas di atas nol. Model dan aturan dikunci di commit `10c8429` sebelum harga 2025 ke atas dibuka. Uji dijalankan sekali.

![Uji akhir](gambar/8_uji_akhir.png)

| | 2025 | 2026 (sampai Agustus) |
|---|---|---|
| Prediksi yang dinilai | 183.763 | 105.705 |
| Tebakan acak (tingkat dasar) | 9,9% | 10,4% |
| Patokan "harga rendah" | 28,2% | 31,2% |
| **Model** | **36,4%** | **38,0%** |
| Selisih model - patokan (selang 95%) | +4,0 sampai +11,9 poin | +3,5 sampai +10,5 poin |
| Lonjakan yang tertangkap | 36,9% | 36,5% |
| Model tahap 2 | 35,9% | 37,6% |
| Average precision: model / patokan | 0,334 / 0,225 | 0,350 / 0,234 |

Baris persen menunjukkan ketepatan 10% peringatan teratas. Selang dari bootstrap per negara, berpasangan.

## Yang perlu diketahui
- **Sekitar 6 dari 10 peringatan teratas tetap meleset**, dan sekitar 63% lonjakan tidak masuk 10% teratas. Model membantu menentukan mana yang dipantau dulu, bukan memastikan.
- **Turun sedikit dari validasi** (39,3% dan 38,9% di 2023-2024).
- **Tidak unggul di semua negara.** Dari 40 negara dengan data cukup, model lebih baik di 29. Yang kalah antara lain Afrika Tengah, Palestina, Pakistan, dan Guinea.
- **Per kategori**, model lebih baik di 6 dari 7. Sayur dan buah paling tepat (54%), sedangkan susu sama dengan patokan (19%).
- **Peluangnya terlalu tinggi.** Urutannya benar, tetapi kelompok yang ditebak 41% ternyata melonjak 37%, dan yang ditebak 13% ternyata 10%.
- **Keunggulan atas model tahap 2 belum pasti.** Selang selisihnya masih menyentuh nol di kedua tahun.
- **Indonesia belum terbukti.** Baris `aggregate` tidak punya data yang bisa dinilai di 2025-2026. Pada 3.057 baris `actual` Indonesia, ketepatannya 2,3%, di bawah tingkat dasar 3,0%.
- Data Juli dan Agustus 2026 belum lengkap (33 dan 20 negara), jadi angka 2026 bisa berubah.
- Saringan salah catat melihat harga satu bulan sesudahnya. Di 2025-2026 saringan ini membuang 146 harga, sangat sedikit dibanding 289.468 prediksi yang dinilai. Untuk pemakaian langsung, saringan ini perlu diubah.

## Setelah ini
Data 2025-2026 tidak boleh lagi dipakai memilih atau memperbaiki model. Perbaikan berikutnya perlu diuji dengan data yang terbit sesudahnya.

Sumber: WFP Global Food Prices via HDX, CC BY-IGO (diolah).
