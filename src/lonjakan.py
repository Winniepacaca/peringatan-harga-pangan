"""Harga bersih -> pengamatan (deret, bulan t) dengan label lonjakan tiga bulan ke depan.

Lonjakan: kenaikan log harga t -> t+3, dikurangi laju inflasi wajar negara itu, melewati AMBANG.
Laju wajar = median kenaikan 12 bulan semua deret di negara itu sampai bulan t, dibagi 4 (minimal 0).
"""
from pathlib import Path

import duckdb

OLAHAN = Path(__file__).resolve().parents[1] / "data" / "olahan"
BATAS_UJI = "2025-01-01"   # harga mulai tanggal ini disimpan untuk uji akhir
AMBANG = 0.20              # dipilih dari data sebelum 2020, lihat docs/laporan_tahap1.md
MIN_RIWAYAT = 24           # bulan pengamatan yang harus sudah ada pada bulan t
KALI_ANEH = 3              # melompat >3x lalu kembali bulan berikutnya = kemungkinan salah catat


def bangun(con, sumber, batas=BATAS_UJI, saring="priceflag = 'actual'"):
    """Buat tabel `amatan`. Harga pada atau sesudah `batas` tidak dibaca sama sekali."""
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE dasar AS
      SELECT negara, market_id, kategori, komoditas, deret, bulan, ln(harga) AS lp
      FROM '{sumber}'
      WHERE {saring} AND kategori <> 'non-food' AND pricetype IN ('Retail', 'Wholesale')
        AND harga > 0 AND bulan < DATE '{batas}';
    CREATE OR REPLACE TEMP TABLE bersih AS
      SELECT * EXCLUDE (naik, turun), count(*) OVER (PARTITION BY deret ORDER BY bulan) AS riwayat
      FROM (SELECT d.*, d.lp - a.lp AS naik, d.lp - b.lp AS turun
            FROM dasar d LEFT JOIN dasar a ON a.deret = d.deret AND a.bulan = d.bulan - INTERVAL 1 MONTH
                         LEFT JOIN dasar b ON b.deret = d.deret AND b.bulan = d.bulan + INTERVAL 1 MONTH)
      WHERE NOT coalesce((naik > ln({KALI_ANEH}) AND turun > ln({KALI_ANEH}))
                      OR (naik < -ln({KALI_ANEH}) AND turun < -ln({KALI_ANEH})), false);
    CREATE OR REPLACE TEMP TABLE laju AS
      SELECT s.negara, s.bulan, greatest(median(s.lp - l.lp) / 4, 0) AS wajar
      FROM bersih s JOIN bersih l ON l.deret = s.deret AND l.bulan = s.bulan - INTERVAL 12 MONTH
      GROUP BY ALL HAVING count(*) >= 5;
    CREATE OR REPLACE TEMP TABLE amatan AS
      SELECT s.*, w.wajar, d.lp - s.lp - w.wajar AS lebih, s.lp - m.lp - w.wajar AS lebih_lalu,
             avg(s.lp) OVER (PARTITION BY s.deret ORDER BY s.bulan
                             RANGE BETWEEN INTERVAL 12 MONTH PRECEDING AND INTERVAL 1 MONTH PRECEDING)
               - s.lp AS di_bawah_rata
      FROM bersih s JOIN laju w USING (negara, bulan)
      LEFT JOIN bersih d ON d.deret = s.deret AND d.bulan = s.bulan + INTERVAL 3 MONTH
      LEFT JOIN bersih m ON m.deret = s.deret AND m.bulan = s.bulan - INTERVAL 3 MONTH;
    DELETE FROM amatan WHERE riwayat < {MIN_RIWAYAT};
    """)


def main():
    con = duckdb.connect()
    bangun(con, OLAHAN / "harga.parquet")
    con.execute(f"COPY (SELECT * FROM amatan ORDER BY deret, bulan) TO '{OLAHAN / 'amatan.parquet'}' (FORMAT parquet)")
    print(con.execute("SELECT count(*) amatan, count(lebih) berlabel, count(DISTINCT deret) deret, "
                      "count(DISTINCT negara) negara, max(bulan) akhir FROM amatan").df().to_string(index=False))
    print("dibuang sebagai salah catat:", con.execute(
        "SELECT (SELECT count(*) FROM dasar) - (SELECT count(*) FROM bersih)").fetchone()[0])


if __name__ == "__main__":
    main()
