"""Fitur dari luar deret harga: kurs, harga dunia, dan hujan. Semua berhenti di bulan t-1."""
import duckdb
import numpy as np
import openpyxl
import pandas as pd

from fitur import bangun_fitur
from hujan import LUAR, baca_kode, fitur_hujan, hujan_bulanan, tempel_hujan
from lonjakan import BATAS_UJI, OLAHAN
from siapkan import AKAR

BANK_DUNIA = AKAR / "data" / "mentah_luar" / "CMO-Historical-Data-Monthly.xlsx"
KELOMPOK = {"kurs": ["kurs1", "kurs3", "kurs12"],
            "harga dunia": ["padanan3", "padanan12", "pangan_dunia3", "pangan_dunia12", "minyak3", "minyak12", "pupuk12"]}
# Kata dalam nama komoditas WFP -> kolom Bank Dunia. Yang pertama cocok dipakai.
PADANAN = [("oil (palm", "Palm oil"), ("oil (soy", "Soybean oil"), ("oil (sunflower", "Sunflower oil"),
           ("oil (groundnut", "Groundnut oil **"), ("oil", "Palm oil"), ("rice", "Rice, Thai 5% "), ("maize", "Maize"),
           ("wheat", "Wheat, US HRW"), ("bread", "Wheat, US HRW"), ("pasta", "Wheat, US HRW"), ("sorghum", "Sorghum"),
           ("millet", "Sorghum"), ("sugar", "Sugar, world"), ("groundnut", "Groundnuts"), ("beef", "Beef **"),
           ("chicken", "Chicken **"), ("tea", "Tea, avg 3 auctions"), ("coffee", "Coffee, Robusta"),
           ("soy", "Soybeans"), ("banana", "Banana, US"), ("orange", "Orange"), ("barley", "Barley")]


def padanan(komoditas):
    nama = komoditas.lower()
    return next((kolom for kata, kolom in PADANAN if kata in nama), None)


def hitung_kurs(con, sumber, batas=BATAS_UJI):
    k = con.execute(f"""SELECT negara, currency, bulan, ln(median(harga / harga_usd)) AS lk FROM '{sumber}'
                        WHERE harga_usd > 0 AND bulan < DATE '{batas}' GROUP BY ALL""").df()
    return ubah(k, ["negara", "currency"], "lk", {f"kurs{j}": j for j in (1, 3, 12)})


def ubah(df, kunci, kolom, selisih):
    hasil = df
    for nama, j in selisih.items():
        lama = df[[*kunci, "bulan", kolom]].rename(columns={kolom: "lama"})
        lama["bulan"] = lama.bulan + pd.DateOffset(months=j)
        hasil = hasil.merge(lama, on=[*kunci, "bulan"], how="left")
        hasil[nama] = hasil[kolom] - hasil.pop("lama")
    return hasil


def baca_dunia(batas=BATAS_UJI):
    baris = list(openpyxl.load_workbook(BANK_DUNIA, read_only=True)["Monthly Prices"].iter_rows(values_only=True))
    d = pd.DataFrame(baris[6:], columns=["bulan", *baris[4][1:]]).loc[:, lambda x: x.columns.notna()]
    d = d[d.bulan.astype(str).str.fullmatch(r"\d{4}M\d\d")]
    d["bulan"] = pd.to_datetime(d.bulan, format="%YM%m")
    return np.log(d.set_index("bulan").apply(pd.to_numeric, errors="coerce").replace(0, np.nan))[lambda x: x.index < batas]


def fitur_dunia(lp):
    """(tabel per bulan, tabel per bulan dan kolom padanan)"""
    def rata(kolom, j):
        return lp[kolom].diff(j).mean(axis=1)
    pangan = ["Palm oil", "Soybean oil", "Maize", "Rice, Thai 5% ", "Wheat, US HRW", "Sugar, world", "Soybeans"]
    umum = pd.DataFrame({"pangan_dunia3": rata(pangan, 3), "pangan_dunia12": rata(pangan, 12),
                         "minyak3": rata(["Crude oil, average"], 3), "minyak12": rata(["Crude oil, average"], 12),
                         "pupuk12": rata(["Urea ", "DAP"], 12)}).reset_index()
    sendiri = pd.concat([lp.diff(j).stack().rename(f"padanan{j}") for j in (3, 12)], axis=1).rename_axis(["bulan", "kolom"])
    return umum, sendiri.reset_index()


def gabung(con, df, harga, kurs, umum, sendiri):
    """Tempelkan data bulan u = t-1 ke baris prediksi bulan t."""
    info = con.execute(f"SELECT DISTINCT deret, currency, komoditas FROM '{harga}'").df()
    info["kolom"] = info.komoditas.map({k: padanan(k) for k in info.komoditas.unique()})
    d = df.merge(info, on="deret", how="left", validate="many_to_one")
    d["u"] = d.bulan - pd.DateOffset(months=1)
    for tabel, kunci in ((kurs.drop(columns="lk"), ["negara", "currency"]), (umum, []), (sendiri, ["kolom"])):
        d = d.merge(tabel.rename(columns={"bulan": "u"}), on=[*kunci, "u"], how="left", validate="many_to_one")
    return d.drop(columns=["u", "kolom", "currency"])


def bangun_lengkap(con=None):
    con = con or duckdb.connect()
    df = bangun_fitur(con, OLAHAN / "amatan.parquet")
    d = gabung(con, df, OLAHAN / "harga.parquet", hitung_kurs(con, OLAHAN / "harga.parquet"), *fitur_dunia(baca_dunia()))
    bulanan = hujan_bulanan(con, LUAR / "hujan" / "*.csv")
    d = tempel_hujan(con, d, OLAHAN / "harga.parquet", fitur_hujan(con, bulanan), baca_kode(set(bulanan.pcode)))
    assert len(d) == len(df)
    return d
