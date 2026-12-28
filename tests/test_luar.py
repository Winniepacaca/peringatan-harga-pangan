import duckdb
import numpy as np
import pandas as pd

from test_tahap1 import harga_buatan  # memasang src ke sys.path
from fitur_luar import fitur_dunia, gabung, hitung_kurs, padanan


def test_padanan():
    assert padanan("Rice (imported)") == "Rice, Thai 5% "
    assert padanan("Oil (palm)") == "Palm oil"
    assert padanan("Tomatoes") is None


def test_data_luar_berhenti_bulan_lalu(tmp_path):
    """Kurs dan harga dunia bulan t ke atas diubah: fitur prediksi bulan t tetap sama."""
    t, con = pd.Timestamp("2023-06-01"), duckdb.connect()
    waktu = pd.date_range("2020-01-01", periods=48, freq="MS")
    kolom = ["Palm oil", "Soybean oil", "Maize", "Rice, Thai 5% ", "Wheat, US HRW", "Sugar, world", "Soybeans",
             "Crude oil, average", "Urea ", "DAP"]
    acak = np.random.default_rng(0)
    lp = pd.DataFrame(acak.normal(size=(48, 10)).cumsum(0), index=pd.Index(waktu, name="bulan"), columns=kolom)
    h = harga_buatan(bulan=48).assign(currency="AAA", komoditas="Maize")
    h["harga_usd"] = h.harga / np.exp(h.bulan.dt.month / 10)
    df = pd.DataFrame({"negara": "AAA", "deret": range(8), "bulan": t})
    hasil = []
    for ubah in (False, True):
        a, b = h.copy(), lp.copy()
        if ubah:
            a.loc[a.bulan >= t, "harga_usd"] *= 3
            b[b.index >= t] += 5
        con.register("a", a); con.execute(f"COPY a TO '{tmp_path / 'h.parquet'}' (FORMAT parquet)")
        hasil.append(gabung(con, df, tmp_path / "h.parquet", hitung_kurs(con, tmp_path / "h.parquet"), *fitur_dunia(b)))
    assert len(hasil[0]) == 8 and hasil[0].notna().all().all()
    pd.testing.assert_frame_equal(*hasil)
