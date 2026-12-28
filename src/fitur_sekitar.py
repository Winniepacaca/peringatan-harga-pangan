"""Fitur dari pasar sekitar pada bulan t-1: komoditas sama di pasar lain, dan komoditas lain di pasar sama."""
import duckdb

from fitur import bangun_fitur
from lonjakan import AMBANG, OLAHAN

SEKITAR = ["dekat_naik1", "dekat_naik3", "dekat_lonjak", "dekat_n", "dekat_selisih", "pasar_lonjak", "kom_lonjak"]
JARAK_KM = 250


def bangun_sekitar(con, sumber, lokasi):
    """`lokasi`: tabel market_id, lintang, bujur. Rata-rata tetangga tidak menyertakan pasar itu sendiri."""
    dasar = bangun_fitur(con, sumber)
    con.register("lokasi_df", lokasi)
    con.register("dasar_df", dasar[["deret", "bulan"]])
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE g1 AS
      SELECT negara, market_id, kategori, komoditas, deret, bulan, naik1 - wajar / 3 AS n1, naik3 - wajar AS n3,
             (naik3 - wajar > ln(1 + {AMBANG}))::INT AS lonjak, di_bawah_rata AS bawah FROM gerak;
    CREATE OR REPLACE TEMP TABLE pk AS
      SELECT negara, komoditas, market_id, bulan, avg(n1) n1, avg(n3) n3, avg(lonjak) lonjak, avg(bawah) bawah
      FROM g1 GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE tetangga AS
      WITH m AS (SELECT DISTINCT negara, market_id, lintang, bujur FROM pk JOIN lokasi_df USING (market_id)
                 WHERE lintang IS NOT NULL AND bujur IS NOT NULL)
      SELECT a.market_id, b.market_id AS lain FROM m a JOIN m b ON a.negara = b.negara AND a.market_id <> b.market_id
      WHERE 2 * 6371 * asin(least(1, sqrt(pow(sin(radians(b.lintang - a.lintang) / 2), 2)
            + cos(radians(a.lintang)) * cos(radians(b.lintang)) * pow(sin(radians(b.bujur - a.bujur) / 2), 2)))) <= {JARAK_KM};
    CREATE OR REPLACE TEMP TABLE dekat AS
      SELECT t.market_id, p.negara, p.komoditas, p.bulan, avg(n1) dekat_naik1, avg(n3) dekat_naik3,
             avg(lonjak) dekat_lonjak, count(*) dekat_n, avg(bawah) dekat_bawah
      FROM tetangga t JOIN pk p ON p.market_id = t.lain GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE ps AS
      SELECT market_id, bulan, sum(lonjak) s, count(lonjak) n FROM g1 GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE pks AS
      SELECT market_id, komoditas, bulan, sum(lonjak) s, count(lonjak) n FROM g1 GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE ks AS SELECT negara, komoditas, bulan, avg(lonjak) kom_lonjak FROM g1 GROUP BY ALL;""")
    tambahan = con.execute("""
      SELECT d.deret, d.bulan, dekat_naik1, dekat_naik3, dekat_lonjak, coalesce(dekat_n, 0) dekat_n,
             g.bawah - dekat_bawah AS dekat_selisih, (ps.s - coalesce(pks.s, 0)) / nullif(ps.n - pks.n, 0) AS pasar_lonjak, kom_lonjak
      FROM dasar_df d JOIN g1 g ON g.deret = d.deret AND g.bulan = d.bulan - INTERVAL 1 MONTH
      LEFT JOIN dekat k ON k.market_id = g.market_id AND k.negara = g.negara AND k.komoditas = g.komoditas AND k.bulan = g.bulan
      JOIN ps ON ps.market_id = g.market_id AND ps.bulan = g.bulan
      JOIN pks ON pks.market_id = g.market_id AND pks.komoditas = g.komoditas AND pks.bulan = g.bulan
      JOIN ks ON ks.negara = g.negara AND ks.komoditas = g.komoditas AND ks.bulan = g.bulan""").df()
    hasil = dasar.merge(tambahan, on=["deret", "bulan"], how="left", validate="1:1")
    hasil[SEKITAR] = hasil[SEKITAR].astype("float32")
    return hasil


def muat():
    con = duckdb.connect()
    lokasi = con.execute(f"SELECT market_id, any_value(lintang) lintang, any_value(bujur) bujur FROM '{OLAHAN / 'harga.parquet'}' "
                         "WHERE bulan < DATE '2025-01-01' GROUP BY market_id").df()
    return bangun_sekitar(con, OLAHAN / "amatan.parquet", lokasi)


if __name__ == "__main__":
    df = muat()
    print(df.shape); print(df[SEKITAR].describe().round(3).to_string()); print(df[SEKITAR].isna().mean().round(3).to_string())
