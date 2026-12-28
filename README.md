# Peringatan dini lonjakan harga pangan

Bisakah lonjakan harga pangan dikenali tiga bulan sebelum terjadi? Proyek ini mencobanya dengan **4,7 juta harga bulanan dari 5.104 pasar di 99 negara**, lalu menguji hasilnya pada data yang sengaja disimpan sampai akhir.

**Jawabannya: sebagian.** Dari 10% peringatan teratas model, 36-38% benar-benar diikuti lonjakan. Patokan sederhana terbaik mencapai 28-31%, dan tebakan acak sekitar 10%.

![Hasil uji akhir: model 36% dan 38%, patokan 28% dan 31%](docs/gambar/8_uji_akhir.png)

Ingin melihat angka dan kodenya bersamaan? Buka [notebook cerita proyek](notebooks/cerita_proyek.ipynb).

**Isi:** [Masalah](#masalah) · [Data](#data) · [Cara menguji](#cara-menguji) · [Patokan](#patokan-sederhana) · [Model](#model) · [Percobaan yang gagal](#percobaan-yang-gagal) · [Uji akhir](#uji-akhir-2025-2026) · [Kelemahan](#kelemahan) · [Pelajaran](#pelajaran) · [Menjalankan](#menjalankan)

## Masalah

Lembaga pangan dan pemerintah tidak bisa mengawasi puluhan ribu harga sekaligus. Model ini mengurutkan pasar dan komoditas dari yang paling mungkin melonjak, supaya yang teratas bisa diperiksa lebih dulu.

**Lonjakan** di sini berarti harga naik lebih dari 20% dalam tiga bulan, di luar laju inflasi wajar negaranya. Tanpa koreksi itu, negara dengan inflasi tinggi akan selalu tampak melonjak. Batas 20% dipilih dari data sebelum 2020, dan sekitar 1 dari 10 pengamatan melewatinya.

![Persen pengamatan yang melonjak dari waktu ke waktu](docs/gambar/3_lonjakan_per_waktu.png)

## Data

Sumbernya harga pangan WFP (Program Pangan Dunia PBB), Januari 1990 sampai Desember 2026.

| | Jumlah |
|---|---|
| Baris harga | 4.723.336 |
| Deret (satu komoditas di satu pasar) | 109.570 |
| Pengamatan yang layak dipakai sebelum 2025 | 1.746.197, dari 89 negara |

Keputusan pembersihan yang paling berpengaruh:
- Satuan, mata uang, dan jenis harga yang berbeda tidak pernah digabung.
- Harga hasil pengamatan langsung (`actual`) dan harga rata-rata (`aggregate`) dipisah. Akibatnya Indonesia, yang hampir seluruhnya `aggregate`, hampir tidak ikut melatih model.
- Bulan kosong tidak diisi dengan tebakan.
- Harga yang melompat lebih dari 3 kali lipat lalu kembali bulan berikutnya dianggap salah catat (1.678 baris).

## Cara menguji

Kesalahan paling umum pada proyek seperti ini adalah model yang tanpa sengaja melihat masa depan. Karena itu:

| Data | Dipakai untuk |
|---|---|
| 2019-2022 | Memilih model dan fitur, selalu dilatih dari masa sebelumnya |
| 2023-2024 | Memeriksa model terpilih |
| 2025-2026 | Uji akhir, dibuka satu kali |

- **Dibagi menurut waktu, tidak diacak.**
- **Prediksi bulan ini hanya memakai harga sampai bulan lalu**, karena data terbit terlambat. Tes otomatis mengacak harga masa depan dan memastikan fitur tidak berubah.
- **Syarat lolos ditulis sebelum hasilnya dilihat**, di [rancangan](docs/rancangan.md). Urutannya bisa diperiksa di riwayat commit.
- **Ketidakpastian dihitung per negara** (bootstrap), karena ribuan harga di satu negara sering bergerak bersama dan bukan ribuan bukti terpisah.

## Patokan sederhana

Sebelum memakai machine learning, lima aturan sederhana dicoba dulu. Yang terkuat ternyata harga yang sedang **di bawah** rata-rata 12 bulannya: 2,5 kali lebih baik dari tebakan acak di 2024. Harga yang sedang naik cepat justru petunjuk yang lemah, hanya 1,4 kali.

Artinya banyak "lonjakan" adalah harga yang pulih dari titik rendah, misalnya setelah panen. Aturan ini menjadi patokan yang harus dikalahkan model.

## Model

Model akhirnya merata-ratakan peluang dari dua model berbasis pohon keputusan:
- **Gradient boosting** (600 pohon): tiap pohon memperbaiki kesalahan pohon sebelumnya.
- **Extra trees** (300 pohon): pohon-pohon terpisah yang lebih acak, sehingga hasilnya lebih stabil.

Ada 22 fitur, hampir semuanya dari riwayat harga. Pada model boosting awal, yang paling berpengaruh adalah posisi harga terhadap rata-rata 12 bulannya, pola musim komoditas di negara itu, dan seberapa besar goyangan harganya.

| Pemilihan di 2021-2022 | Ketepatan 10% teratas |
|---|---|
| Patokan harga rendah | 31,9% |
| Regresi logistik | 36,8% |
| Gradient boosting | 38,2% |
| **Boosting + extra trees** | **38,6%** |

## Percobaan yang gagal

Dari 14 percobaan untuk memperbaiki model, 11 ditolak. Titik adalah perubahan skor (*average precision*), dan garisnya selang 95%. Percobaan lolos kalau seluruh garisnya di kanan nol.

![14 percobaan perbaikan, hanya tiga yang lolos](docs/gambar/9_percobaan.png)

- **Kurs, curah hujan, dan harga pasar sekitar** tidak terbukti membantu. **Harga pangan dunia** malah memperburuk.
- **Data latih yang lebih banyak** hampir tidak menolong. Dari 399 ribu ke 794 ribu baris, ketepatannya hanya naik dari 37,9% ke 38,2%.
- "Ditolak" berarti belum terbukti berguna, bukan terbukti tidak berguna. Data hujan, misalnya, hanya tersedia untuk sekitar 64% pengamatan.

## Uji akhir 2025-2026

Model dan syarat keberhasilannya dikunci dalam commit `10c8429` sebelum data ini dibuka. Syaratnya terpenuhi di kedua tahun.

| | 2025 | 2026 (sampai Agustus) |
|---|---|---|
| Prediksi yang dinilai | 183.763 | 105.705 |
| Tebakan acak | 9,9% | 10,4% |
| Patokan harga rendah | 28,2% | 31,2% |
| **Model** | **36,4%** | **38,0%** |
| Selisih model dan patokan (selang 95%) | +4,0 sampai +11,8 poin | +3,5 sampai +10,5 poin |

Hasil per jenis pangan, 2025-2026:

| Jenis pangan | Tebakan acak | Patokan | Model |
|---|---|---|---|
| Sayur dan buah | 17,9% | 48,8% | **53,7%** |
| Serealia dan umbi | 8,2% | 21,1% | **27,7%** |
| Minyak dan lemak | 6,8% | 21,6% | **26,6%** |
| Kacang-kacangan | 9,9% | 21,4% | **25,8%** |
| Daging, ikan, telur | 6,0% | 18,1% | **20,7%** |
| Susu | 5,5% | 19,2% | 19,2% |
| Pangan lain | 6,7% | 15,8% | **17,8%** |

### Contoh yang benar dan yang meleset

Keduanya dipilih dengan aturan yang sama: peringatan dengan peluang tertinggi di 2025 yang benar, dan yang meleset. Bagian abu-abu adalah tiga bulan yang ditebak.

![Contoh peringatan benar di Armenia dan meleset di Kirgizstan](docs/gambar/10_contoh_peringatan.png)

Keduanya tomat yang harganya mengikuti musim. Di Armenia harga naik lagi seperti tahun sebelumnya. Di Kirgizstan kenaikannya belum terjadi dalam tiga bulan itu.

## Kelemahan

- **Sekitar 6 dari 10 peringatan teratas meleset**, dan sekitar 63% lonjakan tidak masuk 10% teratas.
- **Belum terbukti untuk Indonesia.** Pada 2023, model awal kalah dari patokan (28% lawan 48%). Di 2025-2026 hanya 3.057 prediksi yang bisa dinilai, dan ketepatannya 2,3%, di bawah tebakan acak 3,0%.
- **Tidak unggul di semua negara.** Model lebih baik di 29 dari 40 negara.
- **Peluangnya agak terlalu tinggi.** Kelompok yang ditebak 41% ternyata melonjak 37%.
- **Lonjakan tidak sama dengan krisis.** Sebagian hanya kenaikan musiman.
- **Belum siap dipakai langsung.** Saringan salah catat melihat harga satu bulan sesudahnya. Barisnya sangat sedikit, tetapi ini harus diubah dulu.
- Pasar yang dipantau WFP lebih banyak di negara rawan, jadi hasilnya tidak mewakili seluruh dunia.

## Pelajaran

1. **Patokan sederhana bisa sangat kuat.** Tanpa patokan, angka 38% terlihat jauh lebih hebat dari kenyataannya.
2. **Data lebih banyak tidak otomatis membuat model lebih baik.**
3. **Menulis aturan sebelum melihat hasil itu penting.** Tanpa itu, kenaikan kecil dari hujan mudah diterima padahal bisa jadi kebetulan.

## Laporan lengkap

| Dokumen | Isi |
|---|---|
| [Rancangan](docs/rancangan.md) | Aturan tiap tahap, ditulis sebelum hasilnya dilihat |
| [Tahap 1](docs/laporan_tahap1.md) | Kualitas data, definisi lonjakan, patokan |
| [Tahap 2](docs/laporan_tahap2.md) | Model pertama dan uji Indonesia |
| [Tahap 3](docs/laporan_tahap3.md) | Kurs, harga dunia, curah hujan |
| [Tahap 4](docs/laporan_tahap4.md) | Pasar sekitar, setelan, gabungan model |
| [Uji akhir](docs/laporan_uji_akhir.md) | Hasil 2025-2026 |

## Menjalankan

Python 3.12, DuckDB, pandas, scikit-learn, dan matplotlib.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/unduh.py            # 623 MB, aman diulang
.venv/bin/python src/siapkan.py          # CSV ke Parquet
.venv/bin/python src/lonjakan.py         # label lonjakan
.venv/bin/python src/patokan.py          # patokan sederhana
.venv/bin/python src/periksa.py          # uji ketahanan
.venv/bin/python src/model.py            # model tahap 2, sekitar 40 detik
.venv/bin/python src/perbaikan.py        # putaran perbaikan, sekitar 3 menit
.venv/bin/python src/perbaikan.py akhir  # model baru lawan model tahap 2
.venv/bin/pytest -q                      # 15 tes
```

Percobaan tahap 3 (`src/uji_data_luar.py`) memerlukan data tambahan yang sumbernya tercantum di [laporan tahap 3](docs/laporan_tahap3.md). Uji akhir (`src/uji_akhir.py buka`) sudah dijalankan satu kali, dan hasilnya tidak boleh dipakai untuk memilih model.

## Sumber

[WFP Global Food Prices](https://data.humdata.org/dataset/global-wfp-food-prices) via HDX, lisensi CC BY-IGO. Semua grafik diolah dari data ini. Data mentah tidak disimpan di repo.
