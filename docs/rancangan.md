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
