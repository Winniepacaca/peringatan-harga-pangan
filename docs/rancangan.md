# Rancangan: peringatan dini lonjakan harga pangan

## Pertanyaan
Dengan data sampai bulan t, bisakah kita memperkirakan pasar dan komoditas mana yang harganya melonjak dalam tiga bulan berikutnya?

## Data
Harga pangan global WFP dari HDX, lisensi CC BY-IGO, bulanan, 1990-2026. Versi file dan checksum dicatat di `docs/versi_data.json`.

## Aturan
- Satu deret = pasar + komoditas + satuan + jenis harga + mata uang. Satuan atau mata uang berbeda tidak pernah digabung.
- Baris `actual` dipakai sebagai pengamatan. Baris `aggregate` dihitung terpisah dan tidak dicampur diam-diam.
- Bulan kosong tidak diisi. Perubahan harga hanya dihitung kalau kedua bulannya ada.
- Data dibagi berdasarkan waktu. Ambang lonjakan dipilih hanya dari data sebelum 2020.
- Data 2025 ke atas disimpan untuk uji akhir dan tidak dipakai memilih apa pun.
- Semua model nanti dibandingkan dengan patokan sederhana, dan hasilnya dilaporkan apa adanya.

## Tahap 1
Data bersih, laporan kualitas, definisi lonjakan, patokan sederhana, dan keputusan lanjut atau tidak. Belum ada model ML.

## Batasan yang sudah diketahui
- Pasar yang dipantau berubah dari tahun ke tahun, dan negara krisis lebih banyak tercatat. Hasil tidak mewakili seluruh dunia.
- Data menunjukkan bulan harga, bukan tanggal terbitnya. Keterlambatan publikasi harus diperhitungkan sebelum model disebut siap pakai.

## Tahap 2 (ditulis sebelum model dilatih)
- Prediksi pada bulan t hanya memakai harga sampai bulan t-1, meniru keterlambatan publikasi.
- Setelan model dipilih dengan average precision di 2021-2022, dilatih dari label yang selesai sebelum 2021.
- Model terpilih dilatih ulang dari label yang selesai sebelum 2023, lalu dibandingkan dengan patokan di 2023 dan 2024 pada baris yang sama.
- Model dianggap berguna kalau ketepatan 10% teratasnya lebih tinggi dari patokan "harga rendah" di kedua tahun, dan batas bawah selang 95% selisihnya (bootstrap per negara, berpasangan) di atas nol.
- Negara tidak dijadikan fitur, supaya model bisa diuji di Indonesia. Uji Indonesia memakai baris `aggregate`, terpisah dari hasil utama, dan tidak dipakai memilih apa pun.
- Harga 2025 ke atas tetap tidak dibaca.

## Tahap 3: data luar (ditulis sebelum diuji)
- Kelompok data diuji satu per satu di atas model tahap 2: kurs (dari data WFP), harga dunia (Bank Dunia), lalu curah hujan (WFP/CHIRPS).
- Dilatih dari label yang selesai sebelum 2021, dinilai di 2021-2022. Setelan model tidak diubah.
- Kelompok dipakai hanya kalau average precision naik dan batas bawah selang 95% kenaikannya (bootstrap per negara, berpasangan) di atas nol.
- Hanya gabungan yang lolos dibandingkan dengan model tahap 2 di 2023-2024. Kalau tidak ada yang lolos, model tahap 2 tetap dipakai.
- Semua data luar juga berhenti di bulan t-1.
- Hujan: 40 negara dengan pengamatan terbanyak (36 punya data). Pasar dicocokkan ke kabupaten dulu, lalu provinsi. Fiturnya hujan 1, 3, 6, dan 12 bulan terakhir dibanding rata-rata jangka panjang, ditambah musim hujan yang biasa. Wilayah tanpa data dibiarkan kosong. Dinilai pada semua baris 2021-2022, sama seperti kelompok lain.

## Tahap 4: satu putaran perbaikan (ditulis sebelum diuji)
Tujuannya memperbaiki model sebelum uji akhir. Hanya satu putaran, dengan daftar percobaan tetap:

1. **Pasar sekitar.** Pada bulan t-1, untuk komoditas yang sama di pasar lain senegara dalam jarak 250 km: rata-rata kenaikan 1 dan 3 bulan, bagian pasar yang sedang melonjak, jumlah pasar, dan posisi harga terhadap rata-rata 12 bulannya dibanding deret ini. Ditambah bagian deret yang sedang melonjak di pasar yang sama (komoditas lain) dan di seluruh negara (komoditas sama).
2. **Setelan** (tujuh calon): belajar lebih pelan (0,03 x 600 pohon), lebih banyak pohon (0,06 x 600), pelan dengan 63 daun, separuh fitur per percabangan, bobot data terbaru dengan waktu paruh 5 dan 10 tahun, serta bobot akar per negara supaya negara besar tidak mendominasi.
3. **Gabungan** (tiga calon): rata-rata peluang boosting + logistik, boosting + extra trees, dan ketiganya.

Aturan:
- Dinilai di dua jendela: 2019-2020 (dilatih dari label yang selesai sebelum 2019) dan 2021-2022 (sebelum 2021).
- Satu langkah lolos kalau average precision naik di kedua jendela dan batas bawah selang 95% rata-rata kenaikannya (bootstrap per negara, berpasangan) di atas nol. Kalau beberapa calon lolos, diambil yang rata-rata AP-nya tertinggi.
- Langkah berikutnya dibangun di atas pemenang langkah sebelumnya.
- Pemenang akhir dibandingkan sekali dengan model tahap 2 di 2023 dan 2024. Ia menggantikan model tahap 2 hanya kalau AP-nya lebih tinggi dan ketepatan 10% teratasnya tidak lebih rendah di kedua tahun.
- 2023-2024 sudah pernah dipakai menilai model tahap 2, jadi angka di sana bukan uji yang benar-benar baru. Harga 2025 ke atas tetap tidak dibaca.

## Uji akhir (ditulis dan dikunci sebelum harga 2025 ke atas dibuka)
- Model: pemenang tahap 4 (`docs/pemenang_perbaikan.json`), tanpa perubahan. Dilatih sekali dari label yang selesai sebelum 2025.
- Data uji: semua prediksi untuk bulan Januari 2025 sampai bulan terakhir yang hasil tiga bulannya sudah ada. Definisi lonjakan, saringan, dan fitur sama seperti sebelumnya.
- Ukuran utama: ketepatan 10% peringatan teratas, dihitung per tahun (2025 dan 2026), dibanding patokan "harga rendah" pada baris yang sama.
- Berhasil kalau di kedua tahun ketepatannya lebih tinggi dari patokan dan batas bawah selang 95% selisihnya (bootstrap per negara, berpasangan) di atas nol. Selain itu dilaporkan sebagai tidak berhasil atau berhasil sebagian.
- Laporan tambahan, tidak menentukan keberhasilan: model tahap 2, average precision, hasil per negara dan kategori, kecocokan peluang, serta Indonesia (`aggregate`, terpisah).
- Dijalankan sekali. Setelah itu data 2025-2026 tidak boleh dipakai memilih atau memperbaiki model. Kalau ada kesalahan kode, perbaikannya dan kedua hasil dilaporkan.
- Kelemahan yang sudah diketahui: saringan salah catat melihat harga satu bulan sesudahnya, jadi sebagian kecil baris dibuang dengan informasi yang belum ada pada hari prediksi. Jumlah yang terdampak dilaporkan.
