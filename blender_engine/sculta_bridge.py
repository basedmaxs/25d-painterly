"""
Sculta 3D Generator Bridge (`blender_engine/sculta_bridge.py` — v6):
Menghubungkan generator model 3D Sculta dengan pipeline Blender episode:
1. Prioritas #1: File hasil Sculta yang ditaruh di `<episode>/custom_models/<slot>.glb` (atau .obj/.ply).
2. Jika `SCULTA_CMD` / `--cmd` disetel, otomatis mengeksekusi Sculta untuk setiap slot yang memiliki
   blok `"sculta"` di `assets.json` dan menyimpannya ke `<episode>/.cache/models/<slot>/`.
"""
import os
import json
import shlex
import argparse
import subprocess

MODEL_EXTS = (".glb", ".gltf", ".obj", ".ply", ".fbx")


def _has_model(folder):
    if os.path.isdir(folder):
        for fn in os.listdir(folder):
            if fn.lower().endswith(MODEL_EXTS) and not fn.startswith("."):
                return True
    return False


def run_sculta_for_episode(episode_dir, sculta_cmd_template=None, force=False):
    ep = os.path.abspath(episode_dir)
    cfg_path = os.path.join(ep, "assets.json")
    if not os.path.exists(cfg_path):
        return

    cmd_tpl = sculta_cmd_template or os.environ.get("SCULTA_CMD", "").strip()
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    models_cfg = cfg.get("models", {})
    sculta_slots = [(slot, spec["sculta"]) for slot, spec in models_cfg.items() if isinstance(spec.get("sculta"), dict)]
    if not sculta_slots:
        return

    if not cmd_tpl:
        print(
            f"[SCULTA] Ditemukan {len(sculta_slots)} slot siap Sculta ({[s[0] for s in sculta_slots]}), "
            "namun SCULTA_CMD belum disetel -> gunakan custom_models/, Hugging Face, atau mesh smooth prosedural.",
            flush=True,
        )
        return

    custom_dir = os.path.join(ep, "custom_models")
    cache_models = os.path.join(ep, ".cache", "models")

    for slot, sc_spec in sculta_slots:
        if any(os.path.exists(os.path.join(custom_dir, f"{slot}{ext}")) for ext in MODEL_EXTS):
            print(f"[SCULTA] Slot '{slot}' sudah memakai custom_models/ user, skip.", flush=True)
            continue
        target_dir = os.path.join(cache_models, slot)
        if not force and _has_model(target_dir):
            print(f"[SCULTA] Slot '{slot}' sudah ada di cache, skip.", flush=True)
            continue

        os.makedirs(target_dir, exist_ok=True)
        out_name = sc_spec.get("output", f"{slot}.glb")
        out_path = os.path.join(target_dir, out_name)
        prompt = sc_spec.get("prompt", slot)

        rendered_cmd = cmd_tpl.format(
            prompt=shlex.quote(prompt),
            out=shlex.quote(out_path),
            slot=shlex.quote(slot),
        )
        print(f"[SCULTA] Generating '{slot}' -> {out_path}", flush=True)
        try:
            subprocess.run(rendered_cmd, shell=True, check=True)
            if os.path.exists(out_path):
                print(f"[SCULTA][OK] Model '{slot}' berhasil dibuat ({os.path.getsize(out_path)/1024:.1f} KB).", flush=True)
            else:
                print(f"[SCULTA][WARN] Perintah selesai namun {out_path} tidak ditemukan.", flush=True)
        except Exception as exc:
            print(f"[SCULTA][WARN] Gagal menjalankan Sculta untuk '{slot}': {exc}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sculta 3D Generator Bridge (v6)")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--cmd", default="")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    run_sculta_for_episode(args.episode, sculta_cmd_template=args.cmd or None, force=args.force)
