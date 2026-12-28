# Peringatan dini lonjakan harga pangan

Bisakah lonjakan harga pangan diperkirakan tiga bulan sebelumnya? Proyek ini memakai 4,7 juta harga bulanan dari 99 negara (WFP).

**Status:** uji akhir selesai, berhasil. Di data 2025-2026 yang belum pernah dibuka, 36-38% dari 10% peringatan teratas model diikuti lonjakan, dibanding 28-31% untuk patokan terbaik dan sekitar 10% untuk tebakan acak. Model mengungguli patokan di 29 dari 40 negara, tetapi belum terbukti untuk Indonesia.

Modelnya gabungan gradient boosting dan extra trees dengan 22 fitur dari data harga. Kurs, harga dunia, curah hujan, dan harga pasar sekitar sudah dicoba dan tidak terbukti membantu.

Mulai dari [notebook cerita proyek](notebooks/cerita_proyek.ipynb). Rinciannya ada di [laporan uji akhir](docs/laporan_uji_akhir.md), [laporan tahap 1](docs/laporan_tahap1.md), [laporan tahap 2](docs/laporan_tahap2.md), [laporan tahap 3](docs/laporan_tahap3.md), [laporan tahap 4](docs/laporan_tahap4.md), dan [rancangan](docs/rancangan.md).

![Uji akhir](docs/gambar/8_uji_akhir.png)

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

Uji akhir (`src/uji_akhir.py buka`) sudah dijalankan sekali. Jangan memakai hasilnya untuk memilih model.

## Sumber
[WFP Global Food Prices](https://data.humdata.org/dataset/global-wfp-food-prices) via HDX, lisensi CC BY-IGO. Data diolah; data mentah tidak disimpan di repo.
