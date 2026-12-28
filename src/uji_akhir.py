"""Uji akhir, aturannya di docs/rancangan.md. `coba` memakai 2023-2024 yang sudah terbuka; `buka` membuka 2025 ke atas."""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from fitur import FITUR, bangun_fitur
from lonjakan import OLAHAN, bangun
from model import rapikan
from patokan import ukur
from perbaikan import bagi, boosting, lain, selang

PEMENANG = json.loads((Path(__file__).resolve().parents[1] / "docs" / "pemenang_perbaikan.json").read_text())


def siapkan(con, berkas, batas, saring):
    bangun(con, OLAHAN / "harga.parquet", batas=batas, saring=saring)
    con.execute(f"COPY amatan TO '{OLAHAN / berkas}' (FORMAT parquet)")
    dibuang = con.execute("SELECT count(*) FROM dasar d ANTI JOIN bersih b USING (deret, bulan) WHERE year(bulan) >= 2025").fetchone()[0]
    return rapikan(bangun_fitur(con, OLAHAN / berkas)), dibuang


def ringkas(uji):
    baris = []
    for tahun, g in uji.groupby(uji.bulan.dt.year):
        y = g.lonjak.to_numpy(float)
        h = {"tahun": tahun, "sampai": g.bulan.max().strftime("%Y-%m"), "n": len(g), "deret": g.deret.nunique(),
             "negara": g.negara.nunique(), "dasar": y.mean()}
        for s in ("model", "tahap2", "harga_rendah"):
            h[f"ap_{s}"], h[f"tepat_{s}"] = ukur(y, g[s])
        if g.negara.nunique() > 1:
            for s in ("harga_rendah", "tahap2"):
                q = selang([g], [g[s].to_numpy()], [g.model.to_numpy()], ulang=1000)
                h[f"selisih_{s}_bawah"], h[f"selisih_{s}_atas"] = q[0, 1], q[1, 1]
        baris.append(h)
    return pd.DataFrame(baris)


def per(uji, kolom):
    def satu(g):
        y = g.lonjak.to_numpy(float)
        return pd.Series({"n": len(g), "dasar": y.mean(), "model": ukur(y, g.model)[1], "patokan": ukur(y, g.harga_rendah)[1]})
    besar = uji.groupby(kolom, observed=True).filter(lambda g: len(g) >= 500 and g.lonjak.sum() >= 20)
    return besar.groupby(kolom, observed=True)[["lonjak", "model", "harga_rendah"]].apply(satu).sort_values("n", ascending=False)


def main(cara):
    awal, batas = {"coba": ("2023-01-01", "2025-01-01"), "buka": ("2025-01-01", "2100-01-01")}[cara]
    con = duckdb.connect()
    df, dibuang = siapkan(con, f"amatan_{cara}.parquet", batas, "priceflag = 'actual'")
    latihan, uji = bagi(df, awal, batas)
    idn, _ = siapkan(con, f"amatan_idn_{cara}.parquet", batas, "negara = 'IDN' AND priceflag = 'aggregate'")
    idn = idn[idn.bulan >= awal].copy()
    idn["kategori"] = pd.Categorical(idn.kategori, categories=df.kategori.cat.categories)
    gab = pd.concat([uji.assign(set="utama"), idn.assign(set="idn")], ignore_index=True)
    gab["kategori"] = pd.Categorical(gab.kategori, categories=df.kategori.cat.categories)
    print("latih", len(latihan), "sampai", latihan.bulan.max().date(), "| uji", len(uji), "| idn", len(idn), "| dibuang 2025+", dibuang)
    gab["tahap2"] = boosting(latihan, gab, FITUR, {}, awal)
    gab["model"] = np.mean([boosting(latihan, gab, PEMENANG["kolom"], PEMENANG["setelan"], awal),
                            *[lain(j, latihan, gab, PEMENANG["kolom"]) for j in PEMENANG["gabung"]]], axis=0)
    gab[["set", "negara", "deret", "bulan", "kategori", "lonjak", "model", "tahap2", "harga_rendah"]].to_csv(
        OLAHAN / f"tebakan_{cara}.csv.gz", index=False)
    u = gab[gab.set == "utama"]
    h = ringkas(u)
    h.to_csv(OLAHAN / f"hasil_{cara}.csv", index=False)
    print(h.round(4).T.to_string())
    print("BERHASIL:", bool((h.tepat_model > h.tepat_harga_rendah).all() and (h.selisih_harga_rendah_bawah > 0).all()))
    for k in ("negara", "kategori"):
        p = per(u, k)
        p.to_csv(OLAHAN / f"hasil_{cara}_{k}.csv")
        print(f"\nPer {k}: model lebih baik di {(p.model > p.patokan).sum()} dari {len(p)}"); print(p.round(3).to_string())
    print("\nKecocokan peluang"); print(u.groupby(pd.qcut(u.model, 10, duplicates="drop"), observed=True)
                                      .agg(tebakan=("model", "mean"), nyata=("lonjak", "mean")).round(3).to_string(index=False))
    print("\nPer bulan"); print(u.groupby("bulan").agg(n=("lonjak", "size"), negara=("negara", "nunique"), dasar=("lonjak", "mean")).round(3).to_string())
    i = gab[gab.set == "idn"]
    if len(i):
        print("\nIndonesia"); print(ringkas(i).round(4).T.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
