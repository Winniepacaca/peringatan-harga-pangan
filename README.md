# Peringatan dini lonjakan harga pangan

Bisakah lonjakan harga pangan diperkirakan tiga bulan sebelumnya? Proyek ini memakai 4,7 juta harga bulanan dari 99 negara (WFP).

**Status:** tahap 1 selesai: data bersih, definisi lonjakan, dan patokan sederhana. Belum ada model ML. Lihat [laporan tahap 1](docs/laporan_tahap1.md) dan [rancangan](docs/rancangan.md).

![Patokan sederhana](docs/gambar/4_patokan.png)

## Menjalankan
```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/unduh.py      # 623 MB, aman diulang
.venv/bin/python src/siapkan.py    # CSV ke Parquet
.venv/bin/python src/lonjakan.py   # label lonjakan
.venv/bin/python src/patokan.py    # patokan sederhana
.venv/bin/python src/periksa.py    # uji ketahanan
.venv/bin/python src/grafik.py
.venv/bin/pytest -q
```

## Sumber
[WFP Global Food Prices](https://data.humdata.org/dataset/global-wfp-food-prices) via HDX, lisensi CC BY-IGO. Data diolah; data mentah tidak disimpan di repo.
