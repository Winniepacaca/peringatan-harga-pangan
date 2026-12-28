"""Tambah satu kelompok data luar, bandingkan dengan model tahap 2 di 2021-2022."""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from fitur import FITUR
from fitur_luar import KELOMPOK, bangun_lengkap
from hujan import FITUR_HUJAN
from lonjakan import OLAHAN
from model import boosting, rapikan
from patokan import ukur


def bangun_tebakan(df, kolom, awal, akhir):
    lepas = df.bulan + pd.DateOffset(months=3)
    latihan, uji = df[lepas < awal], df[(df.bulan >= awal) & (lepas < akhir)]
    return boosting(31, 200).fit(latihan[kolom], latihan.lonjak).predict_proba(uji[kolom])[:, 1]


def selang(y, kode, lama, baru, ulang=200):
    """Selisih (AP, ketepatan) baru - lama, bootstrap per negara."""
    k, rng = kode.max() + 1, np.random.default_rng(0)
    def satu(b):
        return np.subtract(ukur(y, baru, b), ukur(y, lama, b))
    d = np.array(Parallel(6, prefer="threads")(delayed(satu)(np.bincount(rng.integers(0, k, k), minlength=k)[kode].astype(float))
                                               for _ in range(ulang)))
    return np.quantile(d, [.025, .975], axis=0)


def main():
    kelompok = {**KELOMPOK, "hujan": FITUR_HUJAN}
    df = rapikan(bangun_lengkap())
    print(df[[k for g in kelompok.values() for k in g]].isna().mean().round(3).to_string())
    awal, akhir = "2021-01-01", "2023-01-01"
    uji = df[(df.bulan >= awal) & (df.bulan + pd.DateOffset(months=3) < akhir)]
    y, kode = uji.lonjak.to_numpy(float), pd.factorize(uji.negara)[0]
    dasar = bangun_tebakan(df, FITUR, awal, akhir)
    ap, tepat = ukur(y, dasar)
    hasil = [{"data": "tahap 2", "ap": ap, "tepat_10persen": tepat}]
    for nama, kolom in kelompok.items():
        baru = bangun_tebakan(df, FITUR + kolom, awal, akhir)
        ap, tepat = ukur(y, baru)
        s = selang(y, kode, dasar, baru)
        hasil.append({"data": f"+ {nama}", "ap": ap, "tepat_10persen": tepat, "ap_bawah": s[0, 0], "ap_atas": s[1, 0],
                      "tepat_bawah": s[0, 1], "tepat_atas": s[1, 1], "lolos": s[0, 0] > 0})
    h = pd.DataFrame(hasil)
    h.to_csv(OLAHAN / "hasil_data_luar.csv", index=False)
    print(h.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
