import numpy as np
import pandas as pd
import pytest

from test_tahap1 import amatan, harga_buatan
from fitur import FITUR
from fitur_sekitar import SEKITAR, bangun_sekitar

# pasar 0-3 berdekatan (sekitar 11 km antarpasar), pasar 4-7 lebih dari 1.000 km dari sana
LOKASI = pd.DataFrame({"market_id": range(8), "lintang": [0, .1, .2, .3, 20, 20.1, 20.2, 20.3], "bujur": 0.0})


def dua_komoditas():
    a = harga_buatan(bulan=72)
    b = harga_buatan(acak=1, bulan=72).assign(komoditas="z")
    b["deret"] += 10
    return pd.concat([a, b]).reset_index(drop=True)


def test_sekitar_hanya_melihat_sampai_bulan_lalu(tmp_path):
    t = pd.Timestamp("2023-09-01")
    asli = dua_komoditas()
    ubah = asli.copy()
    ubah.loc[ubah.bulan >= t, "harga"] *= np.random.default_rng(4).uniform(.8, 1.25, (ubah.bulan >= t).sum())
    ubah = ubah[~((ubah.bulan == t + pd.DateOffset(months=2)) & (ubah.deret < 4))]
    hasil = []
    for i, df in enumerate((asli, ubah)):
        d = tmp_path / str(i); d.mkdir()
        con, _ = amatan(d, df)
        f = bangun_sekitar(con, d / "a.parquet", LOKASI)
        hasil.append(f[f.bulan == t].reset_index(drop=True)[["deret", *FITUR, *SEKITAR]])
    assert len(hasil[0]) == 16 and hasil[0][SEKITAR].notna().all().all()
    pd.testing.assert_frame_equal(*hasil)


def test_hitungan_tetangga(tmp_path):
    con, a = amatan(tmp_path, dua_komoditas())
    f = bangun_sekitar(con, tmp_path / "a.parquet", LOKASI)
    t, u = pd.Timestamp("2023-09-01"), pd.Timestamp("2023-08-01")
    r = f[(f.deret == 0) & (f.bulan == t)].iloc[0]
    s = a[a.bulan == u].set_index("deret")
    assert r.dekat_n == 3
    lalu = a[a.bulan == pd.Timestamp("2023-05-01")].set_index("deret")
    n3 = s.lp - lalu.lp - s.wajar
    assert r.dekat_naik3 == pytest.approx(n3[[1, 2, 3]].mean(), abs=1e-5)
    assert r.dekat_lonjak == pytest.approx((n3[[1, 2, 3]] > np.log(1.2)).mean(), abs=1e-5)
    assert r.pasar_lonjak == float(n3[10] > np.log(1.2))
    assert r.dekat_selisih == pytest.approx(s.di_bawah_rata[0] - s.di_bawah_rata[[1, 2, 3]].mean(), abs=1e-5)
