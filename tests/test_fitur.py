import duckdb
import numpy as np
import pandas as pd
import pytest

from test_tahap1 import amatan, harga_buatan
from fitur import FITUR, bangun_fitur


@pytest.mark.parametrize("geser", [0, 1])
def test_fitur_hanya_melihat_sampai_bulan_lalu(tmp_path, geser):
    """Harga bulan t ke atas diacak dan sebagian dihapus: fitur untuk prediksi bulan t tidak boleh berubah."""
    t = pd.Timestamp("2023-09-01") + pd.DateOffset(months=geser)
    asli = harga_buatan(bulan=72).reset_index(drop=True)
    ubah = asli.copy()
    acak = np.random.default_rng(4)
    ubah.loc[ubah.bulan >= t, "harga"] *= acak.uniform(.8, 1.25, (ubah.bulan >= t).sum())
    ubah = ubah[~((ubah.bulan == t + pd.DateOffset(months=2)) & (ubah.deret < 4))]
    hasil = []
    for i, df in enumerate((asli, ubah)):
        d = tmp_path / str(i); d.mkdir()
        con, _ = amatan(d, df)
        f = bangun_fitur(con, d / "a.parquet")
        hasil.append(f[f.bulan == t].reset_index(drop=True)[["deret", *FITUR]])
    assert len(hasil[0]) == 8
    pd.testing.assert_frame_equal(*hasil)
