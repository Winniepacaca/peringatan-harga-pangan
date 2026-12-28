"""Curah hujan bulanan per wilayah dan pencocokan nama wilayah pasar ke P-code."""
import difflib
import re
import unicodedata

import numpy as np
import pandas as pd

from lonjakan import BATAS_UJI
from siapkan import AKAR

LUAR = AKAR / "data" / "mentah_luar"
FITUR_HUJAN = ["hujan1", "hujan3", "hujan6", "hujan12", "musim_hujan"]


def ringkas(nama):
    nama = unicodedata.normalize("NFKD", nama if isinstance(nama, str) else "").encode("ascii", "ignore").decode().lower()
    return re.sub("[^a-z]", "", re.sub(r"\b(region|province|state|district|governorate|oblast|county|of|city|department)\b", "", nama))


def cari(nama, pilihan):
    """P-code untuk satu nama. Nama yang dipakai lebih dari satu wilayah dianggap tidak cocok."""
    n = ringkas(nama)
    if not n:
        return None
    if n not in pilihan:
        dekat = difflib.get_close_matches(n, list(pilihan), 1, .85)
        if not dekat:
            return None
        n = dekat[0]
    return pilihan[n][0] if len(pilihan[n]) == 1 else None


def cocokkan(pasar, kode):
    """pasar: negara, admin1, admin2. kode: negara, tingkat, pcode, nama, induk. Hasil: pasar + pcode."""
    peta = {}
    for negara, tingkat, pcode, nama, induk in kode.itertuples(index=False):
        for kunci in ((negara, tingkat, None), (negara, tingkat, induk)):
            peta.setdefault(kunci, {}).setdefault(ringkas(nama), []).append(pcode)
    hasil = []
    for negara, a1, a2 in pasar.itertuples(index=False):
        prov = cari(a1, peta.get((negara, 1, None), {}))
        kab = cari(a2, peta.get((negara, 2, prov), {})) if prov else None
        hasil.append(kab or cari(a2, peta.get((negara, 2, None), {})) or prov)
    return pasar.assign(pcode=hasil)


def baca_kode(berkode):
    k = pd.read_csv(LUAR / "legacy_global_pcodes_adm_1_2.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    k = k.rename(columns={"Location": "negara", "Admin Level": "tingkat", "P-Code": "pcode", "Name": "nama", "Parent P-Code": "induk"})
    k["tingkat"] = k.tingkat.astype(int)
    return k[k.pcode.isin(berkode)][["negara", "tingkat", "pcode", "nama", "induk"]]


def hujan_bulanan(con, pola, batas=BATAS_UJI):
    """Jumlah hujan dan rata-rata jangka panjangnya per wilayah dan bulan. Bulan yang tidak utuh dibuang."""
    return con.execute(f"""
        SELECT PCODE AS pcode, date_trunc('month', date::DATE)::TIMESTAMP AS bulan, sum(rfh::DOUBLE) AS turun, sum(rfh_avg::DOUBLE) AS biasa
        FROM read_csv('{pola}', header=true, all_varchar=true)
        WHERE date::DATE >= DATE '1998-01-01' AND date::DATE < DATE '{batas}'
        GROUP BY ALL HAVING count(DISTINCT date) = 3""").df()


def fitur_hujan(con, bulanan):
    """Fitur pada bulan u memakai hujan sampai akhir bulan u."""
    con.register("bulanan", bulanan)
    jumlah = ", ".join(f"sum(turun) OVER w{j} AS t{j}, sum(biasa) OVER w{j} AS b{j}, count(*) OVER w{j} AS n{j}" for j in (1, 3, 6, 12))
    jendela = ", ".join(f"w{j} AS (PARTITION BY pcode ORDER BY bulan RANGE BETWEEN INTERVAL {j - 1} MONTH PRECEDING AND CURRENT ROW)"
                        for j in (1, 3, 6, 12))
    h = con.execute(f"SELECT pcode, bulan, {jumlah} FROM bulanan WINDOW {jendela}").df()
    hasil = h[["pcode", "bulan"]].copy()
    for j in (1, 3, 6, 12):
        hasil[f"hujan{j}"] = np.log((h[f"t{j}"] + 10) / (h[f"b{j}"] + 10)).where(h[f"n{j}"] == j)
    hasil["musim_hujan"] = (h.b3 / (h.b12 + 10)).where(h.n12 == 12)
    return hasil


def tempel_hujan(con, df, harga, hujan, kode):
    info = con.execute(f"SELECT deret, any_value(negara) AS negara, any_value(admin1) AS admin1, any_value(admin2) AS admin2 "
                       f"FROM '{harga}' GROUP BY deret").df()
    pasar = info[["negara", "admin1", "admin2"]].drop_duplicates()
    pasar = pasar[pasar.negara.isin(kode.negara.unique())]
    info = info.merge(cocokkan(pasar, kode), on=["negara", "admin1", "admin2"], how="left")
    d = df.merge(info[["deret", "pcode"]], on="deret", how="left", validate="many_to_one")
    d["u"] = d.bulan - pd.DateOffset(months=1)
    d = d.merge(hujan.rename(columns={"bulan": "u"}), on=["pcode", "u"], how="left", validate="many_to_one")
    return d.drop(columns=["u", "pcode"])
