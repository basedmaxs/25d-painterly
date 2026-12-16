"""
Auditor Warna, Eksposur, & Kontras Otomatis (`blender_engine/frame_auditor.py` — v7):
Memeriksa hasil render `--mode preview` terhadap target metrik 20 video referensi.
"""
import os
import glob
import argparse
import numpy as np
from PIL import Image


def audit_preview_dir(preview_dir):
    tiles = sorted(glob.glob(os.path.join(preview_dir, "shot_*.png")))
    if not tiles:
        print(f"[AUDIT] Tidak menemukan file shot_*.png di {preview_dir}", flush=True)
        return

    print("\n=== AUDIT WARNA & KONTRAS v7 (Target 20 Video Referensi) ===", flush=True)
    print("Shot File                | Luma  | Shdw<40 | Clip>240 | Sat%  | Status", flush=True)
    lumas, shdws, clips, sats = [], [], [], []
    warnings = 0

    for tp in tiles:
        arr = np.asarray(Image.open(tp).convert("RGB"), dtype=np.float32)
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        cmax = np.max(arr, axis=2)
        cmin = np.min(arr, axis=2)
        sat = np.where(cmax > 1.0, (cmax - cmin) / np.maximum(cmax, 1.0) * 100.0, 0.0)

        ml = float(np.mean(luma))
        sh = float(np.mean(luma < 40.0) * 100.0)
        cl = float(np.mean(luma > 240.0) * 100.0)
        ms = float(np.mean(sat))
        lumas.append(ml); shdws.append(sh); clips.append(cl); sats.append(ms)

        flags = []
        if ml > 165.0:
            flags.append("TERLALU_TERANG")
        if cl > 8.0:
            flags.append("LANGIT_TERBAKAR")
        if sh < 6.0:
            flags.append("KURANG_BAYANGAN")
        if ms < 24.0:
            flags.append("PUCAT")
        status = "OK" if not flags else ",".join(flags)
        if flags:
            warnings += 1
        print(f"{os.path.basename(tp):24s} | {ml:5.1f} | {sh:6.1f}% | {cl:7.1f}% | {ms:4.1f}% | {status}", flush=True)

    print(
        f"RINGKASAN ({len(tiles)} shot): Avg Luma={np.mean(lumas):.1f} | "
        f"Avg Shadow<40={np.mean(shdws):.1f}% | Avg Clip>240={np.mean(clips):.1f}% | "
        f"Avg Sat={np.mean(sats):.1f}% | Peringatan={warnings}",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="build/preview")
    args = parser.parse_args()
    audit_preview_dir(args.dir)
