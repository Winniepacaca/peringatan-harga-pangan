"""Latih dan bandingkan model lonjakan. Aturannya ada di docs/rancangan.md, Tahap 2."""
import json

import duckdb
import joblib
from joblib import Parallel, delayed
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from fitur import ANGKA, FITUR, bangun_fitur
from lonjakan import OLAHAN, bangun
from patokan import ukur

PATOKAN = "harga_rendah"
PEMBANDING = ["harga_rendah", "musim", "riwayat_deret"]


def boosting(daun, minimal):
    return HistGradientBoostingClassifier(learning_rate=0.06, max_iter=300, max_leaf_nodes=daun, min_samples_leaf=minimal,
                                          l2_regularization=5, early_stopping=False,
                                          categorical_features=["kategori"], random_state=0)


CALON = {
    "logistik": lambda: make_pipeline(
        make_column_transformer((make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), ANGKA),
                                (OneHotEncoder(handle_unknown="ignore"), ["kategori"])),
        LogisticRegression(max_iter=500, alpha=10)),
    "boosting 15 daun": lambda: boosting(15, 200),
    "boosting 31 daun": lambda: boosting(31, 200),
    "boosting 63 daun": lambda: boosting(63, 500),
}


def rapikan(df):
    df[ANGKA] = df[ANGKA].astype("float32")
    df["kategori"] = pd.Categorical(df.kategori)
    return df


def latih(nama, df, sebelum):
    """Hanya label yang selesai (t+3) sebelum tanggal `sebelum`."""
    d = df[df.bulan + pd.DateOffset(months=3) < sebelum]
    return CALON[nama]().fit(d[FITUR], d.lonjak)


def tebak(model, d):
    return model.predict_proba(d[FITUR])[:, 1]


def ulangi(y, grup, undian):
    return np.array([ukur(y, -1.0 * grup, b)[1] for b in undian])


def bandingkan(df, ulang=500):
    """Kinerja tiap skor dan selisih berpasangan model dikurangi patokan, bootstrap per negara."""
    rng, hasil = np.random.default_rng(0), []
    for tahun, g in df.groupby(df.bulan.dt.year):
        y, kode = g.lonjak.to_numpy(float), pd.factorize(g.negara)[0]
        k = kode.max() + 1
        grup = {n: np.unique(-g[n].to_numpy(), return_inverse=True)[1] for n in ["model", *PEMBANDING]}
        undian = [np.bincount(rng.integers(0, k, k), minlength=k)[kode].astype(float) for _ in range(ulang if k > 1 else 0)]
        acak = dict(zip(grup, Parallel(4)(delayed(ulangi)(y, grup[n], undian) for n in grup)))
        for n in grup:
            ap, tepat = ukur(y, g[n])
            selisih = acak["model"] - acak[n]
            hasil.append({"tahun": tahun, "skor": n, "n": len(g), "dasar": y.mean(), "ap": ap, "tepat_10persen": tepat,
                          "kali_dasar": tepat / y.mean(), "tertangkap": 0.1 * tepat / y.mean(),
                          "selisih_bawah": np.quantile(selisih, .025) if undian else np.nan,
                          "selisih_atas": np.quantile(selisih, .975) if undian else np.nan})
    return pd.DataFrame(hasil)


def main():
    con = duckdb.connect()
    df = rapikan(bangun_fitur(con, OLAHAN / "amatan.parquet"))
    pilih = df[(df.bulan >= "2021-01-01") & (df.bulan + pd.DateOffset(months=3) < "2023-01-01")]
    seleksi = [{"model": f"patokan {PATOKAN}", **dict(zip(("ap", "tepat_10persen"), ukur(pilih.lonjak.to_numpy(float), pilih[PATOKAN])))}]
    for nama in CALON:
        m = latih(nama, df, "2021-01-01")
        seleksi.append({"model": nama, **dict(zip(("ap", "tepat_10persen"), ukur(pilih.lonjak.to_numpy(float), tebak(m, pilih))))})
    seleksi = pd.DataFrame(seleksi)
    seleksi.to_csv(OLAHAN / "seleksi_model.csv", index=False)
    print("Pemilihan 2021-2022, tingkat dasar", round(pilih.lonjak.mean(), 3)); print(seleksi.round(4).to_string(index=False))

    terpilih = seleksi[1:].sort_values("ap").model.iloc[-1]
    model = latih(terpilih, df, "2023-01-01")
    joblib.dump(model, OLAHAN / "model.joblib")
    uji = df[df.bulan >= "2023-01-01"].copy()
    uji["model"] = tebak(model, uji)
    uji.drop(columns=FITUR).join(uji[PEMBANDING + ["kategori"]]).to_csv(OLAHAN / "tebakan_validasi.csv.gz", index=False)
    hasil = bandingkan(uji)
    hasil.to_csv(OLAHAN / "hasil_model.csv", index=False)
    print("\nTerpilih:", terpilih); print(hasil.round(3).to_string(index=False))
    p = hasil[hasil.skor == PATOKAN]
    m = hasil[hasil.skor == "model"]
    lolos = bool((p.selisih_bawah > 0).all() and (m.tepat_10persen.to_numpy() > p.tepat_10persen.to_numpy()).all())
    print("Lolos syarat:", lolos)
    (OLAHAN / "model.json").write_text(json.dumps({"model": terpilih, "lolos": lolos}))

    kel = pd.qcut(uji.model, 10, duplicates="drop")
    print("\nKalibrasi:"); print(uji.groupby(kel, observed=True).agg(tebakan=("model", "mean"), nyata=("lonjak", "mean")).round(3).to_string(index=False))

    bangun(con, OLAHAN / "harga.parquet", saring="negara = 'IDN' AND priceflag = 'aggregate'")
    con.execute(f"COPY amatan TO '{OLAHAN / 'amatan_idn.parquet'}' (FORMAT parquet)")
    idn = rapikan(bangun_fitur(con, OLAHAN / "amatan_idn.parquet"))
    idn = idn[idn.bulan >= "2023-01-01"].copy()
    idn["kategori"] = pd.Categorical(idn.kategori, categories=df.kategori.cat.categories)
    idn["model"] = tebak(model, idn)
    h = bandingkan(idn)
    h.to_csv(OLAHAN / "hasil_indonesia.csv", index=False)
    print("\nIndonesia (aggregate):", idn.deret.nunique(), "deret"); print(h.drop(columns=["selisih_bawah", "selisih_atas"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
