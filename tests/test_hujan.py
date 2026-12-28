import duckdb
import numpy as np
import pandas as pd

import test_tahap1  # memasang src ke sys.path
from hujan import FITUR_HUJAN, cocokkan, fitur_hujan, tempel_hujan

KODE = pd.DataFrame([("AAA", 1, "A1", "Utara", "AAA"), ("AAA", 1, "A2", "Selatan", "AAA"),
                     ("AAA", 2, "A11", "Kota Baru", "A1"), ("AAA", 2, "A21", "Kota Baru", "A2"),
                     ("AAA", 2, "A12", "Bukit", "A1")], columns=["negara", "tingkat", "pcode", "nama", "induk"])


def test_cocokkan_wilayah():
    p = pd.DataFrame([("AAA", "Utara Region", "Kota Baru"), ("AAA", "Selatan", "Kota-Baru"), ("AAA", "Selatan", "Entah"),
                      ("AAA", None, "Kota Baru"), ("AAA", "Zzz", "Bukit")], columns=["negara", "admin1", "admin2"])
    assert [x if isinstance(x, str) else None for x in cocokkan(p, KODE).pcode] == ["A11", "A21", "A2", None, "A12"]


def test_hujan_berhenti_bulan_lalu(tmp_path):
    con, t = duckdb.connect(), pd.Timestamp("2021-06-01")
    waktu = pd.date_range("2019-01-01", periods=36, freq="MS")
    asli = pd.DataFrame({"pcode": "A1", "bulan": waktu, "turun": np.arange(36.) * 7, "biasa": 100.})
    ubah = asli.copy()
    ubah.loc[ubah.bulan >= t, "turun"] = 9999
    con.execute(f"COPY (SELECT 1 AS deret, 'AAA' AS negara, 'Utara' AS admin1, NULL::VARCHAR AS admin2) TO '{tmp_path / 'h.parquet'}' (FORMAT parquet)")
    df = pd.DataFrame({"negara": "AAA", "deret": [1], "bulan": [t]})
    a, b = (tempel_hujan(con, df, tmp_path / "h.parquet", fitur_hujan(con, x), KODE) for x in (asli, ubah))
    assert a[FITUR_HUJAN].notna().all().all()
    pd.testing.assert_frame_equal(a, b)
    assert np.isclose(a.hujan1[0], np.log((28 * 7 + 10) / 110))
