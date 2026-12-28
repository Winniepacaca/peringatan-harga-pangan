"""Putaran perbaikan (docs/rancangan.md, Tahap 4). Jalankan `perbaikan.py` lalu, sekali saja, `perbaikan.py akhir`."""
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier

from fitur import FITUR
from fitur_sekitar import SEKITAR, muat
from lonjakan import OLAHAN
from model import CALON, rapikan
from patokan import ukur

JENDELA = [("2019-01-01", "2021-01-01"), ("2021-01-01", "2023-01-01")]
ASAL = {"learning_rate": .06, "max_iter": 300, "max_leaf_nodes": 31, "min_samples_leaf": 200}
SETELAN = {
    "pelan (0,03 x 600)": {"learning_rate": .03, "max_iter": 600},
    "banyak (0,06 x 600)": {"max_iter": 600},
    "pelan, 63 daun": {"learning_rate": .03, "max_iter": 600, "max_leaf_nodes": 63},
    "separuh fitur": {"max_features": .5},
    "waktu paruh 5 tahun": {"bobot": 5},
    "waktu paruh 10 tahun": {"bobot": 10},
    "bobot akar per negara": {"bobot": "negara"},
}
GABUNGAN = {"boosting + logistik": ["logistik"], "boosting + extra trees": ["pohon"],
            "boosting + logistik + extra trees": ["logistik", "pohon"]}


def bagi(df, awal, akhir):
    lepas = df.bulan + pd.DateOffset(months=3)
    return df[lepas < awal], df[(df.bulan >= awal) & (lepas < akhir)]


def bobot_baris(latihan, cara, awal):
    if cara is None:
        return None
    if cara == "negara":
        w = 1 / np.sqrt(latihan.groupby("negara").deret.transform("size"))
    else:
        w = .5 ** ((pd.Timestamp(awal) - latihan.bulan).dt.days / 365.25 / cara)
    return (w / w.mean()).to_numpy()


def boosting(latihan, uji, kolom, setelan, awal):
    s = {**ASAL, **setelan}
    w = bobot_baris(latihan, s.pop("bobot", None), awal)
    m = HistGradientBoostingClassifier(**s, l2_regularization=5, early_stopping=False,
                                       categorical_features=["kategori"], random_state=0)
    return m.fit(latihan[kolom], latihan.lonjak, sample_weight=w).predict_proba(uji[kolom])[:, 1]


def lain(jenis, latihan, uji, kolom):
    if jenis == "logistik":   # memakai fitur tahap 2
        return CALON["logistik"]().fit(latihan[FITUR], latihan.lonjak).predict_proba(uji[FITUR])[:, 1]
    angka = [k for k in kolom if k != "kategori"]
    x, z = (pd.concat([d[angka], pd.get_dummies(d.kategori, dtype="float32")], axis=1) for d in (latihan, uji))
    m = ExtraTreesClassifier(300, min_samples_leaf=20, max_features=.5, max_samples=.3, bootstrap=True, n_jobs=-1, random_state=0)
    return m.fit(x, latihan.lonjak).predict_proba(z)[:, 1]


def selang(potong, lama, baru, ulang=400):
    """Selang 95% rata-rata (atas semua jendela) selisih [AP, ketepatan], dengan undian negara yang sama di semua jendela."""
    negara = sorted(set().union(*[set(g.negara) for g in potong]))
    urut = {n: i for i, n in enumerate(negara)}
    kode = [g.negara.map(urut).to_numpy() for g in potong]
    y = [g.lonjak.to_numpy(float) for g in potong]
    rng = np.random.default_rng(0)

    def satu(b):
        return np.mean([np.subtract(ukur(y[i], baru[i], b[kode[i]]), ukur(y[i], lama[i], b[kode[i]])) for i in range(len(y))], axis=0)
    undian = [np.bincount(rng.integers(0, len(negara), len(negara)), minlength=len(negara)).astype(float) for _ in range(ulang)]
    d = np.array(Parallel(8, prefer="threads")(delayed(satu)(b) for b in undian))
    return np.quantile(d, [.025, .975], axis=0)


def nilai(langkah, nama, uji, lama, baru):
    a, b = ([ukur(g.lonjak.to_numpy(float), p) for g, p in zip(uji, t)] for t in (lama, baru))
    s = selang(uji, lama, baru)
    h = {"langkah": langkah, "calon": nama, "ap_2019_20": b[0][0], "ap_2021_22": b[1][0],
         "tepat_2019_20": b[0][1], "tepat_2021_22": b[1][1], "ap_rata": (b[0][0] + b[1][0]) / 2,
         "naik_ap": np.mean([b[i][0] - a[i][0] for i in (0, 1)]), "naik_bawah": s[0, 0], "naik_atas": s[1, 0],
         "lolos": bool(all(b[i][0] > a[i][0] for i in (0, 1)) and s[0, 0] > 0)}
    print(langkah, nama, {k: round(v, 4) for k, v in h.items() if isinstance(v, float)}, "LOLOS" if h["lolos"] else "", flush=True)
    return h


def main():
    df = rapikan(muat())
    potong = [bagi(df, *j) for j in JENDELA]
    uji = [u for _, u in potong]

    def semua(kolom, setelan):
        return [boosting(l, u, kolom, setelan, j[0]) for (l, u), j in zip(potong, JENDELA)]

    kolom, setelan, gabung, hasil = FITUR, {}, [], []
    kini = semua(kolom, setelan)
    hasil.append(nilai(0, "model tahap 2", uji, kini, kini))

    def pilih(langkah, tebakan):
        baris = [nilai(langkah, n, uji, kini, t) for n, t in tebakan.items()]
        hasil.extend(baris)
        lolos = [b for b in baris if b["lolos"]]
        return max(lolos, key=lambda b: b["ap_rata"])["calon"] if lolos else None

    t = {"+ pasar sekitar": semua(FITUR + SEKITAR, {})}
    if n := pilih(1, t):
        kolom, kini = FITUR + SEKITAR, t[n]
    t = {n: semua(kolom, s) for n, s in SETELAN.items()}
    if n := pilih(2, t):
        setelan, kini = SETELAN[n], t[n]
    satuan = {j: [lain(j, l, u, kolom) for l, u in potong] for j in ("logistik", "pohon")}
    t = {n: [np.mean([kini[i], *[satuan[j][i] for j in js]], axis=0) for i in (0, 1)] for n, js in GABUNGAN.items()}
    if n := pilih(3, t):
        gabung = GABUNGAN[n]
    pd.DataFrame(hasil).to_csv(OLAHAN / "hasil_perbaikan.csv", index=False)
    pemenang = {"kolom": kolom, "setelan": setelan, "gabung": gabung}
    (OLAHAN / "perbaikan.json").write_text(json.dumps(pemenang))
    print("Pemenang:", {**pemenang, "kolom": len(kolom)}, "| berubah:", bool(len(kolom) > len(FITUR) or setelan or gabung))


def akhir():
    """Pemenang lawan model tahap 2 di 2023 dan 2024, dilatih dari label yang selesai sebelum 2023."""
    p = json.loads((OLAHAN / "perbaikan.json").read_text())
    df = rapikan(muat())
    latihan, uji = bagi(df, "2023-01-01", "2025-01-01")
    uji = uji.copy()
    uji["lama"] = boosting(latihan, uji, FITUR, {}, "2023-01-01")
    uji["baru"] = np.mean([boosting(latihan, uji, p["kolom"], p["setelan"], "2023-01-01"),
                           *[lain(j, latihan, uji, p["kolom"]) for j in p["gabung"]]], axis=0)
    baris = []
    for tahun, g in uji.groupby(uji.bulan.dt.year):
        y = g.lonjak.to_numpy(float)
        s = selang([g], [g.lama.to_numpy()], [g.baru.to_numpy()])
        a, b, c = ukur(y, g.lama), ukur(y, g.baru), ukur(y, g.harga_rendah)
        baris.append({"tahun": tahun, "n": len(g), "dasar": y.mean(), "ap_lama": a[0], "ap_baru": b[0], "tepat_patokan": c[1],
                      "tepat_lama": a[1], "tepat_baru": b[1], "ap_bawah": s[0, 0], "ap_atas": s[1, 0],
                      "tepat_bawah": s[0, 1], "tepat_atas": s[1, 1]})
    h = pd.DataFrame(baris)
    h.to_csv(OLAHAN / "hasil_perbaikan_akhir.csv", index=False)
    print(h.round(4).to_string(index=False))
    print("Menggantikan model tahap 2:", bool((h.ap_baru > h.ap_lama).all() and (h.tepat_baru >= h.tepat_lama).all()))


if __name__ == "__main__":
    akhir() if sys.argv[1:] == ["akhir"] else main()
