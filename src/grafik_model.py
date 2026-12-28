"""Grafik tahap 2."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from grafik import ABU, BIRU, TINTA, simpan
from lonjakan import OLAHAN


def pasangan(ax, label, model, patokan):
    y = np.arange(len(label))
    for geser, v, warna, nama in ((-.2, model, BIRU, "model"), (.2, patokan, ABU, "patokan harga rendah")):
        ax.barh(y + geser, v, height=.36, color=warna, label=nama)
        for i, x in zip(y + geser, v):
            ax.text(x, i, f" {x:.0f}%", va="center")
    ax.set_yticks(y, label); ax.tick_params(axis="y", labelcolor=TINTA)
    ax.invert_yaxis(); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.legend(frameon=False, loc="lower right")


def main():
    h = pd.read_csv(OLAHAN / "hasil_model.csv").pivot(index="tahun", columns="skor", values="tepat_10persen") * 100
    fig, ax = plt.subplots(figsize=(10, 3.6), layout="constrained")
    pasangan(ax, h.index.astype(str), h.model, h.harga_rendah); ax.set_xlim(0, 52)
    simpan(fig, ax, "6_model_vs_patokan", "Model lebih tepat dari patokan di kedua tahun",
           "Persen dari 10% peringatan teratas yang benar-benar diikuti lonjakan")
    nama = {"vegetables and fruits": "Sayur dan buah", "pulses and nuts": "Kacang-kacangan",
            "cereals and tubers": "Serealia dan umbi", "meat, fish and eggs": "Daging, ikan, telur",
            "miscellaneous food": "Pangan lain", "oil and fats": "Minyak dan lemak", "milk and dairy": "Susu"}
    k = pd.read_csv(OLAHAN / "model_per_kategori.csv").sort_values("model", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    pasangan(ax, k.kategori.map(nama), k.model * 100, k.patokan * 100); ax.set_xlim(0, 66)
    simpan(fig, ax, "7_model_per_kategori", "Peringatan paling bisa diandalkan untuk sayur dan buah",
           "Persen dari 10% peringatan teratas tiap kategori yang diikuti lonjakan, 2023-2024")


if __name__ == "__main__":
    main()
