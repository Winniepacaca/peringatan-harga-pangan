"""Lima grafik temuan tahap 1. Membaca hasil di data/olahan."""
import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lonjakan import AMBANG, OLAHAN
from patokan import SKOR
from siapkan import AKAR

GAMBAR = AKAR / "docs" / "gambar"
BIRU, ORANYE, ABU, TINTA, REDUP, GARIS = "#257de0", "#f47230", "#b5b5b5", "#191919", "#666666", "#e6e6e6"
SUMBER = "Sumber: WFP Global Food Prices via HDX, CC BY-IGO (diolah)"
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 11, "text.color": TINTA, "axes.labelcolor": REDUP, "xtick.color": REDUP, "ytick.color": REDUP,
    "axes.edgecolor": GARIS, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.axisbelow": True, "grid.color": GARIS, "xtick.major.size": 0, "ytick.major.size": 0,
    "figure.facecolor": "white", "savefig.dpi": 160})


def simpan(fig, ax, nama, utama, sub):
    ax.set_title(utama, loc="left", fontsize=14, fontweight="bold", pad=30)
    ax.text(0, 1.035, sub, transform=ax.transAxes, color=REDUP, fontsize=10.5)
    fig.supxlabel(SUMBER, x=0.01, ha="left", color=REDUP, fontsize=9)
    fig.savefig(GAMBAR / f"{nama}.png")
    plt.close(fig)


def batang(label, nilai, tulisan, nama, utama, sub, acuan=None):
    fig, ax = plt.subplots(figsize=(10, 1.6 + 0.42 * len(label)), layout="constrained")
    ax.barh(label, nilai, color=BIRU, height=0.62)
    for i, (v, t) in enumerate(zip(nilai, tulisan)):
        ax.text(v, i, f" {t}", va="center")
    if acuan:
        ax.axvline(acuan, color=TINTA, linewidth=1)
    ax.invert_yaxis(); ax.set_xticks([]); ax.tick_params(axis="y", labelcolor=TINTA)
    ax.set_xlim(0, max(nilai) * 1.15); ax.spines["bottom"].set_visible(False)
    simpan(fig, ax, nama, utama, sub)


def main():
    GAMBAR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW h AS SELECT * FROM '{OLAHAN / 'harga.parquet'}'")
    con.execute(f"CREATE VIEW a AS SELECT *, (lebih > ln(1 + {AMBANG}))::INT AS lonjak "
                f"FROM '{OLAHAN / 'amatan.parquet'}' WHERE lebih IS NOT NULL")
    desimal = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")

    t = con.execute("SELECT year(bulan) t, count(*) FILTER (priceflag <> 'aggregate') / 1e3 a, "
                    "count(*) FILTER (priceflag = 'aggregate') / 1e3 g FROM h WHERE year(bulan) >= 2005 GROUP BY 1 ORDER BY 1").df()
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    ax.bar(t.t, t.a, color=BIRU, width=0.7, label="actual (termasuk campuran)")
    ax.bar(t.t, t.g, bottom=t.a, color=ORANYE, width=0.7, edgecolor="white", linewidth=1, label="aggregate")
    ax.grid(axis="y"); ax.set_ylabel("ribu baris"); ax.legend(frameon=False, loc="upper left")
    simpan(fig, ax, "1_baris_per_tahun", "Jumlah data melonjak dua kali lipat pada 2020",
           "Baris harga per tahun. 2026 belum genap setahun.")

    k = con.execute("SELECT kategori, 100 * avg(lonjak) p FROM a GROUP BY 1 ORDER BY 2 DESC").df()
    nama = {"vegetables and fruits": "Sayur dan buah", "pulses and nuts": "Kacang-kacangan",
            "cereals and tubers": "Serealia dan umbi", "meat, fish and eggs": "Daging, ikan, telur",
            "miscellaneous food": "Pangan lain", "oil and fats": "Minyak dan lemak", "milk and dairy": "Susu"}
    batang(k.kategori.map(nama), k.p, [desimal(v) + "%" for v in k.p], "2_lonjakan_per_kategori",
           "Sayur dan buah paling sering melonjak",
           "Persen pengamatan yang naik lebih dari 20% di luar inflasi dalam 3 bulan, sampai 2024")

    w = con.execute("SELECT bulan, 100 * avg(lonjak) p FROM a WHERE bulan >= '2007-01-01' GROUP BY 1 ORDER BY 1").df()
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    ax.plot(w.bulan, w.p, color=BIRU, linewidth=1.8)
    ax.grid(axis="y"); ax.set_ylim(0); ax.set_ylabel("% pengamatan")
    simpan(fig, ax, "3_lonjakan_per_waktu", "Lonjakan datang bergelombang",
           "Persen pengamatan yang melonjak dalam 3 bulan setelah bulan itu")

    tepat = pd.read_csv(OLAHAN / "hasil_patokan.csv").query("tahun == 2024").set_index("patokan").sort_values("kali_dasar")
    telat = pd.read_csv(OLAHAN / "hasil_patokan_terlambat.csv").query("tahun == 2024").set_index("patokan").loc[tepat.index]
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    for geser, d, warna, lab in ((0.13, tepat, BIRU, "data tepat waktu"), (-0.13, telat, ORANYE, "data terlambat 1 bulan")):
        y = np.arange(len(d)) + geser
        ax.hlines(y, d.bawah, d.atas, color=warna, linewidth=2)
        ax.plot(d.kali_dasar, y, "o", color=warna, markersize=8, label=lab)
    ax.axvline(1, color=TINTA, linewidth=1)
    ax.set_yticks(range(len(tepat)), [SKOR[i] for i in tepat.index]); ax.tick_params(axis="y", labelcolor=TINTA)
    ax.set_xlim(0); ax.grid(axis="x"); ax.legend(frameon=False, loc="lower right")
    ax.set_xlabel("kali lebih tepat daripada menebak acak (garis hitam = 1x)")
    simpan(fig, ax, "4_patokan", "Harga yang sedang rendah adalah tanda terkuat",
           "Ketepatan 10% peringatan teratas pada 2024, dengan selang 95%")

    n = pd.read_csv(OLAHAN / "patokan_per_negara.csv").head(15).sort_values("kali", ascending=False)
    batang(n.negara, n.kali, [desimal(v) + "x" for v in n.kali], "5_per_negara",
           "Patokan harga rendah bekerja di semua 15 negara terbesar",
           "Kali lebih tepat daripada menebak acak di negara itu, 2023-2024. Garis hitam = 1x.", acuan=1)


if __name__ == "__main__":
    main()
