"""Fitur untuk prediksi pada bulan t. Semua harga yang dipakai berhenti di bulan t-1."""
import duckdb

from lonjakan import AMBANG, OLAHAN
from patokan import SKOR, hitung_skor

ANGKA = ["naik1", "naik3", "naik6", "naik12", "goyang", "tetap", "riwayat", "wajar", "kom_naik1", "kom_naik3",
         "beda_pasar", "neg_naik3", "dunia_naik3", "musim_deret", "musim_kom", "bulan_ke", *SKOR]
FITUR = [*ANGKA, "kategori"]


def bangun_fitur(con, sumber):
    """Satu baris per (deret, t) berlabel. Pasangan dengan patokan: baris t-1 harus ada."""
    skor = hitung_skor(con, sumber, "1990-01-01", hanya_berlabel=False).drop(columns=["lonjak", "negara"])   # skor per bulan u
    con.register("skor_df", skor)
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE semua AS SELECT * FROM '{sumber}';
    CREATE OR REPLACE TEMP TABLE gerak AS
      SELECT s.*, s.lp - a.lp AS naik1, s.lp - b.lp AS naik3, s.lp - c.lp AS naik6, s.lp - d.lp AS naik12
      FROM semua s
      LEFT JOIN semua a ON a.deret = s.deret AND a.bulan = s.bulan - INTERVAL 1 MONTH
      LEFT JOIN semua b ON b.deret = s.deret AND b.bulan = s.bulan - INTERVAL 3 MONTH
      LEFT JOIN semua c ON c.deret = s.deret AND c.bulan = s.bulan - INTERVAL 6 MONTH
      LEFT JOIN semua d ON d.deret = s.deret AND d.bulan = s.bulan - INTERVAL 12 MONTH;
    CREATE OR REPLACE TEMP TABLE kom AS
      SELECT negara, komoditas, bulan, median(naik1) kom_naik1, median(naik3) kom_naik3 FROM gerak GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE nas AS SELECT negara, bulan, median(naik3 - wajar) neg_naik3 FROM gerak GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE dun AS SELECT kategori, bulan, median(naik3 - wajar) dunia_naik3 FROM gerak GROUP BY ALL;
    CREATE OR REPLACE TEMP TABLE mk AS
      SELECT negara, komoditas, bulan, avg(avg(lebih)) OVER (PARTITION BY negara, komoditas, month(bulan) ORDER BY bulan
               RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 12 MONTH PRECEDING) musim_kom
      FROM semua GROUP BY negara, komoditas, bulan;
    CREATE OR REPLACE TEMP TABLE fu AS
      SELECT g.*, kom_naik1, kom_naik3, naik3 - kom_naik3 AS beda_pasar, neg_naik3, dunia_naik3,
             stddev_samp(naik1) OVER w AS goyang, avg((abs(naik1) < 1e-9)::INT) OVER w AS tetap
      FROM gerak g JOIN kom USING (negara, komoditas, bulan) JOIN nas USING (negara, bulan) JOIN dun USING (kategori, bulan)
      WINDOW w AS (PARTITION BY g.deret ORDER BY g.bulan RANGE BETWEEN INTERVAL 11 MONTH PRECEDING AND CURRENT ROW);""")
    skor_kolom = ", ".join(f"k.{s}" for s in SKOR)
    return con.execute(f"""
      WITH t AS (SELECT *, avg(lebih) OVER (PARTITION BY deret, month(bulan) ORDER BY bulan
                          RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 12 MONTH PRECEDING) AS musim_deret FROM semua)
      SELECT t.negara, t.deret, t.bulan, (t.lebih > ln(1 + {AMBANG}))::INT AS lonjak,
             u.naik1, u.naik3, u.naik6, u.naik12, u.goyang, u.tetap, u.riwayat, u.wajar, u.kom_naik1, u.kom_naik3,
             u.beda_pasar, u.neg_naik3, u.dunia_naik3, t.musim_deret, mk.musim_kom, month(t.bulan) AS bulan_ke,
             {skor_kolom}, t.kategori
      FROM t JOIN fu u ON u.deret = t.deret AND u.bulan = t.bulan - INTERVAL 1 MONTH
             JOIN skor_df k ON k.deret = u.deret AND k.bulan = u.bulan
             JOIN mk ON mk.negara = t.negara AND mk.komoditas = t.komoditas AND mk.bulan = t.bulan
      WHERE t.lebih IS NOT NULL ORDER BY t.deret, t.bulan""").df()


if __name__ == "__main__":
    df = bangun_fitur(duckdb.connect(), OLAHAN / "amatan.parquet")
    print(df.shape, df.bulan.min(), df.bulan.max()); print(df.groupby(df.bulan.dt.year).size().tail(5))
    print(df[FITUR].isna().mean().round(3).to_string())
