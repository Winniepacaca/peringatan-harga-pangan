"""Unduh data harga pangan WFP dari HDX. Aman dijalankan ulang: file lengkap dilewati."""
import hashlib
import json
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

API = "https://data.humdata.org/api/3/action/package_show?id=global-wfp-food-prices"
MENTAH = Path(__file__).resolve().parents[1] / "data" / "mentah"


def unduh(sumber):
    tujuan = MENTAH / sumber["url"].rsplit("/", 1)[1]
    sementara = tujuan.with_suffix(".part")
    if not (tujuan.exists() and tujuan.stat().st_size == sumber["size"]):
        for _ in range(15):
            subprocess.run(["curl", "-sSfL", "-C", "-", "--connect-timeout", "20", "--speed-limit", "1000",
                            "--speed-time", "30", "-o", str(sementara), sumber["url"]])
            ukuran = sementara.stat().st_size if sementara.exists() else 0
            if ukuran == sumber["size"]:
                sementara.replace(tujuan)
                break
            if ukuran > sumber["size"]:
                sementara.unlink()
        else:
            print("GAGAL", tujuan.name, flush=True)
            return None
    print("ok", tujuan.name, flush=True)
    return {"file": tujuan.name, "byte": tujuan.stat().st_size, "url": sumber["url"],
            "diperbarui": sumber.get("last_modified"),
            "sha256": hashlib.sha256(tujuan.read_bytes()).hexdigest()}


def main():
    MENTAH.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(API, timeout=60) as r:
        paket = json.load(r)["result"]
    with ThreadPoolExecutor(4) as kolam:
        hasil = list(kolam.map(unduh, paket["resources"]))
    if None in hasil:
        sys.exit("Ada file yang belum lengkap. Jalankan ulang.")
    catatan = {"dataset": paket["title"], "lisensi": paket["license_title"],
               "diunduh": datetime.now(timezone.utc).isoformat(timespec="seconds"), "file": hasil}
    (MENTAH / "manifest.json").write_text(json.dumps(catatan, indent=2))
    print("SELESAI", len(hasil), "file")


if __name__ == "__main__":
    main()
