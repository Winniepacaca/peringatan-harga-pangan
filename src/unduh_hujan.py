"""Unduh curah hujan per wilayah (WFP/CHIRPS via HDX) untuk 40 negara dengan pengamatan terbanyak. Aman diulang."""
import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import duckdb

from lonjakan import OLAHAN
from siapkan import AKAR

API = "https://data.humdata.org/api/3/action/package_search?q=rainfall+subnational+organization:wfp&rows=300"
HUJAN = AKAR / "data" / "mentah_luar" / "hujan"
JUMLAH_NEGARA = 40


def unduh(sumber):
    tujuan = HUJAN / sumber["name"]
    sementara = tujuan.with_suffix(".part")
    if not (tujuan.exists() and tujuan.stat().st_size == sumber["size"]):
        for coba in range(40):
            subprocess.run(["curl", "-sSfL", "-C", "-", "--connect-timeout", "20", "--speed-limit", "1000",
                            "--speed-time", "30", "-o", str(sementara), sumber["url"]])
            ukuran = sementara.stat().st_size if sementara.exists() else 0
            if ukuran == sumber["size"]:
                sementara.replace(tujuan)
                break
            if ukuran > sumber["size"]:
                sementara.unlink()
            time.sleep(min(5 * (coba + 1), 60))   # internet putus: tunggu, jangan habiskan percobaan
        else:
            print("GAGAL", tujuan.name, flush=True)
            return None
    print("ok", tujuan.name, flush=True)
    return {"file": tujuan.name, "byte": sumber["size"], "url": sumber["url"], "diperbarui": sumber.get("last_modified")}


def main():
    HUJAN.mkdir(parents=True, exist_ok=True)
    negara = [r[0].lower() for r in duckdb.sql(
        f"SELECT negara FROM '{OLAHAN / 'amatan.parquet'}' WHERE lebih IS NOT NULL GROUP BY 1 "
        f"ORDER BY count(*) DESC LIMIT {JUMLAH_NEGARA}").fetchall()]
    with urllib.request.urlopen(API, timeout=60) as r:
        paket = json.load(r)["result"]["results"]
    sumber = {p["name"][:3]: x for p in paket if p["name"].endswith("-rainfall-subnational")
              for x in p["resources"] if x["name"].endswith("full.csv")}
    daftar = sorted((sumber[n] for n in negara if n in sumber), key=lambda x: x["size"])
    print(len(daftar), "file,", round(sum(x["size"] for x in daftar) / 1e6), "MB; tanpa data:",
          [n for n in negara if n not in sumber], flush=True)
    with ThreadPoolExecutor(4) as kolam:
        hasil = list(kolam.map(unduh, daftar))
    if None in hasil:
        sys.exit("Ada file yang belum lengkap. Jalankan ulang.")
    (AKAR / "docs" / "versi_data_hujan.json").write_text(json.dumps(
        {"lisensi": "CC BY", "diunduh": datetime.now(timezone.utc).isoformat(timespec="seconds"), "file": hasil}, indent=2))
    print("SELESAI", len(hasil), "file")


if __name__ == "__main__":
    main()
