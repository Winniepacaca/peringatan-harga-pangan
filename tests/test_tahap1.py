import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lonjakan import BATAS_UJI, bangun
from patokan import SKOR, hitung_skor, ukur
from siapkan import KOLOM, siapkan


def harga_buatan(acak=0, bulan=60):
    rng = np.random.default_rng(acak)
    waktu = pd.date_range("2020-01-01", periods=bulan, freq="MS")
    return pd.concat([pd.DataFrame({
        "negara": "AAA", "market_id": i, "kategori": "cereals and tubers", "komoditas": "x", "deret": i,
        "bulan": waktu, "priceflag": "actual", "pricetype": "Retail",
        "harga": np.exp(np.cumsum(rng.normal(0, .12, bulan)))}) for i in range(8)])


def amatan(tmp_path, df, batas=BATAS_UJI):
    con = duckdb.connect()
    con.register("df", df)
    con.execute(f"COPY df TO '{tmp_path / 'h.parquet'}' (FORMAT parquet)")
    bangun(con, tmp_path / "h.parquet", batas)
    con.execute(f"COPY amatan TO '{tmp_path / 'a.parquet'}' (FORMAT parquet)")
    return con, con.execute("SELECT * FROM amatan ORDER BY deret, bulan").df()


def test_kutip_ganda_terbaca(tmp_path):
    (tmp_path / "x.csv").write_text(",".join(KOLOM) + '\nBGD,2024-02-15,a,b,c,1,2,3,"meat, fish and eggs",'
                                    '"Fish (dry, belt 10-12)""",9,KG,actual,Retail,BDT,550,5.02\n')
    con = duckdb.connect()
    assert siapkan(con, tmp_path / "x.csv", tmp_path / "x.parquet") == 1
    assert con.execute(f"SELECT komoditas, harga FROM '{tmp_path / 'x.parquet'}'").fetchone() == ('Fish (dry, belt 10-12)"', 550.0)


def test_harga_uji_tidak_dibaca(tmp_path):
    _, a = amatan(tmp_path, harga_buatan(bulan=80))
    assert a.bulan.max() < pd.Timestamp(BATAS_UJI)
    assert a[a.bulan >= "2024-10-01"].lebih.isna().all()


def test_label_dan_bulan_kosong(tmp_path):
    df = harga_buatan()
    kosong = pd.Timestamp("2023-06-01")
    df = df[~((df.deret == 0) & (df.bulan == kosong))]
    _, a = amatan(tmp_path, df)
    a = a.set_index(["deret", "bulan"])
    assert np.isnan(a.loc[(0, pd.Timestamp("2023-03-01")), "lebih"])
    h = df.set_index(["deret", "bulan"]).harga
    t = pd.Timestamp("2023-03-01")
    r = a.loc[(1, t)]
    assert r.lebih == pytest.approx(np.log(h[(1, pd.Timestamp("2023-06-01"))] / h[(1, t)]) - r.wajar)
    assert r.wajar >= 0


def test_inflasi_merata_bukan_lonjakan(tmp_path):
    df = harga_buatan()
    df["harga"] = np.exp(0.10 * ((df.bulan.dt.year - 2020) * 12 + df.bulan.dt.month))
    _, a = amatan(tmp_path, df)
    assert a.lebih.dropna().abs().max() < 1e-9


def test_salah_catat_dibuang(tmp_path):
    df = harga_buatan().reset_index(drop=True)
    t = pd.Timestamp("2023-05-01")
    df.loc[(df.deret == 2) & (df.bulan == t), "harga"] *= 1000
    _, a = amatan(tmp_path, df)
    assert a[(a.deret == 2) & (a.bulan == t)].empty


def test_skor_tidak_melihat_masa_depan(tmp_path):
    """Acak semua harga setelah bulan t. Skor sampai t harus tetap sama."""
    t = pd.Timestamp("2023-09-01")
    asli = harga_buatan().reset_index(drop=True)
    ubah = asli.copy()
    # Kenaikan <3x supaya aturan salah catat (yang memang melihat t+1) tidak ikut berubah.
    ubah.loc[ubah.bulan > t, "harga"] *= np.random.default_rng(9).uniform(.8, 1.25, (ubah.bulan > t).sum())
    hasil = []
    for i, df in enumerate((asli, ubah)):
        d = tmp_path / str(i); d.mkdir()
        con, _ = amatan(d, df)
        s = hitung_skor(con, d / "a.parquet")
        hasil.append(s[s.bulan <= t].reset_index(drop=True)[["deret", "bulan", *SKOR]])
    assert len(hasil[0]) > 0
    pd.testing.assert_frame_equal(*hasil)


def test_ukur():
    y = np.array([1] * 10 + [0] * 90, float)
    assert ukur(y, y) == pytest.approx((1, 1))
    assert ukur(y, np.zeros(100)) == pytest.approx((.1, .1))
