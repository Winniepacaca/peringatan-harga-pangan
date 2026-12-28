"""Apakah model masih membaik kalau barisnya ditambah? Dinilai di 2021-2022, bukan di 2023 ke atas."""
import duckdb
import numpy as np
import pandas as pd

from fitur import bangun_fitur
from lonjakan import OLAHAN
from model import latih, rapikan, tebak
from patokan import ukur


def main():
    df = rapikan(bangun_fitur(duckdb.connect(), OLAHAN / "amatan.parquet"))
    lepas = df.bulan + pd.DateOffset(months=3)
    uji = df[(df.bulan >= "2021-01-01") & (lepas < "2023-01-01")]
    latihan = df[lepas < "2021-01-01"]
    y, deret, hasil = uji.lonjak.to_numpy(float), latihan.deret.unique(), []
    for porsi in (0.05, 0.1, 0.25, 0.5, 1.0):
        for benih in range(3 if porsi < 1 else 1):
            ambil = np.random.default_rng(benih).choice(deret, int(len(deret) * porsi), replace=False)
            d = latihan[latihan.deret.isin(ambil)]
            ap, tepat = ukur(y, tebak(latih("boosting 31 daun", d, "2021-01-01"), uji))
            hasil.append({"porsi": porsi, "baris": len(d), "ap": ap, "tepat_10persen": tepat})
    r = pd.DataFrame(hasil)
    r.to_csv(OLAHAN / "kurva_belajar.csv", index=False)
    print(r.groupby("porsi").agg(["mean", "std"]).round(4).to_string())


if __name__ == "__main__":
    main()
