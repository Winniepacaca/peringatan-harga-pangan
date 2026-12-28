# Peringatan dini lonjakan harga pangan

Bisakah lonjakan harga pangan diperkirakan tiga bulan sebelumnya? Proyek ini memakai 4,7 juta harga bulanan dari 99 negara (WFP).

**Status:** tahap 4 selesai. Di 2023-2024, 39% dari 10% peringatan teratas model diikuti lonjakan, dibanding 31-32% untuk patokan terbaik dan 11-13% untuk tebakan acak. Satu putaran perbaikan menaikkan hasil sedikit (sebelumnya 38-39%), sedangkan kurs, harga dunia, curah hujan, dan harga pasar sekitar tidak terbukti membantu. Uji akhir pada data 2025 ke atas belum dijalankan. Untuk Indonesia hasilnya belum bisa disimpulkan.

Lihat [laporan tahap 1](docs/laporan_tahap1.md), [laporan tahap 2](docs/laporan_tahap2.md), [laporan tahap 3](docs/laporan_tahap3.md), [laporan tahap 4](docs/laporan_tahap4.md), dan [rancangan](docs/rancangan.md).

![Model dan patokan](docs/gambar/6_model_vs_patokan.png)

Grafik ini memakai model tahap 2.

## Menjalankan
```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/unduh.py      # 623 MB, aman diulang
.venv/bin/python src/siapkan.py    # CSV ke Parquet
.venv/bin/python src/lonjakan.py   # label lonjakan
.venv/bin/python src/patokan.py    # patokan sederhana
.venv/bin/python src/periksa.py    # uji ketahanan
.venv/bin/python src/grafik.py
.venv/bin/python src/model.py      # latih dan bandingkan, sekitar 40 detik
.venv/bin/python src/periksa_model.py
.venv/bin/python src/grafik_model.py
.venv/bin/python src/perbaikan.py        # putaran perbaikan, sekitar 3 menit
.venv/bin/python src/perbaikan.py akhir  # model baru lawan model tahap 2
.venv/bin/pytest -q
```

## Sumber
[WFP Global Food Prices](https://data.humdata.org/dataset/global-wfp-food-prices) via HDX, lisensi CC BY-IGO. Data diolah; data mentah tidak disimpan di repo.
