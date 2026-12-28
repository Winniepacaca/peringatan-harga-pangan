"""Uji ketahanan patokan dan ringkasan kualitas untuk laporan."""
import duckdb
import pandas as pd

from lonjakan import AMBANG, OLAHAN
from patokan import evaluasi, hitung_skor, SKOR, ukur


def terlambat(df, bulan=1):
    """Ganti skor bulan t dengan skor t-bulan. Hanya baris yang skor lamanya ada."""
    lama = df[["deret", "bulan", *SKOR]].copy()
    lama["bulan"] += pd.DateOffset(months=bulan)
    return df.drop(columns=list(SKOR)).merge(lama, on=["deret", "bulan"])


def main():
    con = duckdb.connect()
    df = hitung_skor(con, OLAHAN / "amatan.parquet")
    telat = terlambat(df)
    sama = df.merge(telat[["deret", "bulan"]], on=["deret", "bulan"])
    for nama, d in (("tepat waktu, baris sama", sama), ("terlambat 1 bulan", telat)):
        h = evaluasi(d)
        print(nama); print(h.round(3).to_string(index=False))
        if d is telat:
            h.to_csv(OLAHAN / "hasil_patokan_terlambat.csv", index=False)
    r = [{"negara": n, "n": len(g), "dasar": g.lonjak.mean(), "kali": ukur(g.lonjak.to_numpy(float), g.harga_rendah)[1] / g.lonjak.mean()}
         for n, g in df.groupby("negara") if g.lonjak.sum() >= 50]
    r = pd.DataFrame(r).sort_values("n", ascending=False)
    r.to_csv(OLAHAN / "patokan_per_negara.csv", index=False)
    print(len(r), "negara; di atas 1x:", (r.kali > 1).sum(), "median", r.kali.median()); print(r.head(12).round(2).to_string(index=False))
    q = lambda s: print(con.execute(s).df().to_string(index=False), "\n")
    q("select count(*) n,count(distinct deret) deret,max(bulan) akhir from y where negara='IDN'")
    q("select sum(n) n, sum(n) filter (bulan>='2023-01-01' and bulan<'2024-10-01') val, sum(k) filter (bulan>='2023-01-01' and bulan<'2024-10-01') tanpa_label from (select bulan,count(*) n,count(*)-count(lonjak) k from y group by 1)")
    q(f"select kategori,count(*) n,avg(lonjak) p from y where bulan<'2024-10-01' group by 1 order by p desc")
    q("select month(bulan) b,avg(lonjak) p from y group by 1 order by 1")
    q(f"select priceflag, avg(rentang) rentang_bulan, avg(isi) kelengkapan from (select deret,priceflag,datediff('month',min(bulan),max(bulan))+1 rentang,count(*)/(datediff('month',min(bulan),max(bulan))+1) isi from '{OLAHAN/'harga.parquet'}' group by 1,2) where rentang>=24 group by 1")
    q(f"select commodity_id, any_value(komoditas) k, unit, count(*) n from '{OLAHAN/'harga.parquet'}' where negara='IDN' and priceflag='actual' group by 1,3 order by n desc limit 5")


if __name__ == "__main__":
    main()
