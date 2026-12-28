"""Patokan sederhana untuk menebak lonjakan. Tiap skor hanya memakai label yang sudah selesai pada bulan t.

Syarat lanjut ke ML, ditulis sebelum hasil dilihat: patokan terbaik punya ketepatan 10% teratas
minimal 1,5x tingkat dasar di 2023 DAN 2024, dan batas bawah selang 95%-nya (bootstrap per negara) > 1x.
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from lonjakan import AMBANG, OLAHAN

SKOR = {"riwayat_deret": "Seberapa sering deret itu melonjak dulu",
        "musim": "Negara, kategori, dan bulan yang sama di tahun lalu-lalu",
        "negara_terkini": "Lonjakan terbaru di negara itu",
        "momentum": "Harga sedang naik cepat",
        "harga_rendah": "Harga di bawah rata-rata 12 bulannya"}


def hitung_skor(con, sumber, mulai="2023-01-01", hanya_berlabel=True):
    """Label dari bulan asal u baru diketahui pada u+3, jadi semua jendela berhenti di t-3."""
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE y AS SELECT *, (lebih > ln(1 + {AMBANG}))::INT AS lonjak FROM '{sumber}';
    CREATE OR REPLACE TEMP TABLE dunia AS
      SELECT bulan, sum(sum(lonjak)) OVER w / nullif(sum(count(lonjak)) OVER w, 0) AS dasar FROM y GROUP BY bulan
      WINDOW w AS (ORDER BY bulan RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 3 MONTH PRECEDING);
    CREATE OR REPLACE TEMP TABLE neg AS
      SELECT negara, bulan, sum(sum(lonjak)) OVER w AS s, sum(count(lonjak)) OVER w AS n FROM y GROUP BY negara, bulan
      WINDOW w AS (PARTITION BY negara ORDER BY bulan
                   RANGE BETWEEN INTERVAL 5 MONTH PRECEDING AND INTERVAL 3 MONTH PRECEDING);
    CREATE OR REPLACE TEMP TABLE mus AS
      SELECT negara, kategori, bulan, sum(sum(lonjak)) OVER w AS s, sum(count(lonjak)) OVER w AS n
      FROM y GROUP BY negara, kategori, bulan
      WINDOW w AS (PARTITION BY negara, kategori, month(bulan) ORDER BY bulan
                   RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 12 MONTH PRECEDING);""")
    return con.execute(f"""
    WITH d AS (SELECT *, sum(lonjak) OVER w AS ds, count(lonjak) OVER w AS dn FROM y
               WINDOW w AS (PARTITION BY deret ORDER BY bulan
                            RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 3 MONTH PRECEDING))
    SELECT d.negara, d.deret, d.bulan, d.lonjak,
           (coalesce(ds, 0) + 10 * dasar) / (dn + 10) AS riwayat_deret,
           (coalesce(mus.s, 0) + 50 * dasar) / (coalesce(mus.n, 0) + 50) AS musim,
           (coalesce(neg.s, 0) + 50 * dasar) / (coalesce(neg.n, 0) + 50) AS negara_terkini,
           coalesce(lebih_lalu, 0) AS momentum, coalesce(di_bawah_rata, 0) AS harga_rendah
    FROM d JOIN dunia USING (bulan) JOIN neg USING (negara, bulan) JOIN mus USING (negara, kategori, bulan)
    WHERE d.bulan >= DATE '{mulai}' AND (lonjak IS NOT NULL OR NOT {hanya_berlabel}) ORDER BY d.deret, d.bulan""").df()


def ukur(y, skor, bobot=None):
    """(average precision, ketepatan 10% teratas). Skor seri dibagi rata, bukan diurut sembarang."""
    b = np.ones(len(y)) if bobot is None else bobot
    _, grup = np.unique(-np.asarray(skor), return_inverse=True)
    n, s = np.bincount(grup, b), np.bincount(grup, b * y)
    cn, cs = np.cumsum(n), np.cumsum(s)
    ap = np.sum(s * cs / np.maximum(cn, 1e-12)) / cs[-1]
    k = 0.1 * cn[-1]
    return ap, np.interp(k, np.r_[0, cn], np.r_[0, cs]) / k


def evaluasi(df, ulang=300):
    rng, hasil = np.random.default_rng(0), []
    for tahun, g in df.groupby(df.bulan.dt.year):
        y, kode = g.lonjak.to_numpy(float), pd.factorize(g.negara)[0]
        k = kode.max() + 1
        undian = [np.bincount(rng.integers(0, k, k), minlength=k)[kode].astype(float) for _ in range(ulang)]
        for nama in SKOR:
            ap, atas = ukur(y, g[nama])
            _, grup = np.unique(-g[nama].to_numpy(), return_inverse=True)
            kali = [ukur(y, grup * -1.0, b)[1] / np.average(y, weights=b) for b in undian]
            hasil.append({"tahun": tahun, "patokan": nama, "n": len(g), "tingkat_dasar": y.mean(), "ap": ap,
                          "tepat_10persen": atas, "kali_dasar": atas / y.mean(),
                          "bawah": np.quantile(kali, .025), "atas": np.quantile(kali, .975)})
    return pd.DataFrame(hasil)


def main():
    df = hitung_skor(duckdb.connect(), OLAHAN / "amatan.parquet")
    hasil = evaluasi(df)
    hasil.to_csv(Path(OLAHAN) / "hasil_patokan.csv", index=False)
    print(hasil.round(3).to_string(index=False))
    lolos = hasil.assign(ok=(hasil.kali_dasar >= 1.5) & (hasil.bawah > 1)).groupby("patokan").ok.all()
    print("Memenuhi syarat:", list(lolos[lolos].index) or "tidak ada")


if __name__ == "__main__":
    main()
