"""CSV mentah WFP -> data/olahan/harga.parquet (semua baris, tipe rapi, kunci deret)."""
import json
from pathlib import Path

import duckdb

AKAR = Path(__file__).resolve().parents[1]
MENTAH, OLAHAN = AKAR / "data" / "mentah", AKAR / "data" / "olahan"
KUNCI = ["market_id", "commodity_id", "unit", "pricetype", "currency"]
KOLOM = ["countryiso3", "date", "admin1", "admin2", "market", "market_id", "latitude", "longitude",
         "category", "commodity", "commodity_id", "unit", "priceflag", "pricetype", "currency",
         "price", "usdprice"]


def siapkan(con, pola, tujuan):
    """Baca semua sebagai teks dulu, supaya nilai yang gagal dikonversi menggagalkan proses."""
    tipe = "{" + ", ".join(f"'{k}': 'VARCHAR'" for k in KOLOM) + "}"
    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW teks AS
        SELECT * FROM read_csv('{pola}', header=true, columns={tipe}, filename=true,
                               delim=',', quote='"', escape='"')
        WHERE NOT starts_with(countryiso3, '#')""")
    con.execute(f"""
        COPY (SELECT countryiso3 AS negara, date_trunc('month', date::DATE)::DATE AS bulan,
                     date::DATE AS tanggal, admin1, admin2, market AS pasar, market_id::BIGINT AS market_id,
                     latitude::DOUBLE AS lintang, longitude::DOUBLE AS bujur, category AS kategori,
                     commodity AS komoditas, commodity_id::BIGINT AS commodity_id, unit, priceflag,
                     pricetype, currency, price::DOUBLE AS harga, usdprice::DOUBLE AS harga_usd,
                     hash({", ".join(KUNCI)}) AS deret
              FROM teks ORDER BY negara, deret, bulan)
        TO '{tujuan}' (FORMAT parquet, COMPRESSION zstd)""")
    masuk = con.execute("SELECT count(*) FROM teks").fetchone()[0]
    keluar = con.execute(f"SELECT count(*) FROM '{tujuan}'").fetchone()[0]
    assert masuk == keluar, (masuk, keluar)
    return keluar


def main():
    OLAHAN.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((MENTAH / "manifest.json").read_text())
    for f in manifest["file"]:
        assert (MENTAH / f["file"]).stat().st_size == f["byte"], f["file"]
    con = duckdb.connect()
    n = siapkan(con, MENTAH / "wfp_food_prices_global_*.csv", OLAHAN / "harga.parquet")
    print(f"{n:,} baris, {(OLAHAN / 'harga.parquet').stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
