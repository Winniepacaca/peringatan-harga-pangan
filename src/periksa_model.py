"""Rincian model di 2023-2024: per kategori, per negara, dan pengaruh fitur (acak satu fitur, lihat turunnya AP)."""
import duckdb
import joblib
import numpy as np
import pandas as pd

from fitur import FITUR, bangun_fitur
from lonjakan import OLAHAN
from model import PATOKAN, rapikan, tebak
from patokan import ukur


def per(uji, kolom):
    r = [{kolom: k, "n": len(g), "dasar": g.lonjak.mean(), "model": ukur(g.lonjak.to_numpy(float), g.model)[1],
          "patokan": ukur(g.lonjak.to_numpy(float), g[PATOKAN])[1]} for k, g in uji.groupby(kolom) if g.lonjak.sum() >= 50]
    r = pd.DataFrame(r)
    r.to_csv(OLAHAN / f"model_per_{kolom}.csv", index=False)
    return r


def main():
    uji = pd.read_csv(OLAHAN / "tebakan_validasi.csv.gz")
    print(per(uji, "kategori").round(3).to_string(index=False))
    n = per(uji, "negara")
    print(f"Model lebih baik dari patokan di {(n.model > n.patokan).sum()} dari {len(n)} negara")
    df = rapikan(bangun_fitur(duckdb.connect(), OLAHAN / "amatan.parquet"))
    d = df[df.bulan >= "2023-01-01"].sample(80_000, random_state=0)
    m, y, acak = joblib.load(OLAHAN / "model.joblib"), d.lonjak.to_numpy(float), np.random.default_rng(0)
    dasar, r = ukur(y, tebak(m, d))[0], []
    for k in FITUR:
        x = d.copy()
        x[k] = x[k].iloc[acak.permutation(len(x))].array
        r.append({"fitur": k, "turun_ap": dasar - ukur(y, tebak(m, x))[0]})
    r = pd.DataFrame(r).sort_values("turun_ap", ascending=False)
    r.to_csv(OLAHAN / "kepentingan_fitur.csv", index=False)
    print(r.head(8).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
