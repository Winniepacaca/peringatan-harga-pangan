"""Grafik uji akhir."""
import matplotlib.pyplot as plt
import pandas as pd

from grafik import simpan
from grafik_model import pasangan
from lonjakan import OLAHAN

if __name__ == "__main__":
    h = pd.read_csv(OLAHAN / "hasil_buka.csv")
    fig, ax = plt.subplots(figsize=(10, 3.6), layout="constrained")
    pasangan(ax, ["2025", "2026\n(sampai Agustus)"], h.tepat_model * 100, h.tepat_harga_rendah * 100)
    ax.set_xlim(0, 52)
    simpan(fig, ax, "8_uji_akhir", "Di uji akhir, model tetap lebih tepat dari patokan",
           "Persen dari 10% peringatan teratas yang benar-benar diikuti lonjakan. Tebakan acak sekitar 10%")
