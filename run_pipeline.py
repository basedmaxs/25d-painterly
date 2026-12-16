"""Orkestrator Lokal 1-Perintah (v7 Painterly Engine)."""
import os
import argparse
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))


def run_cmd(cmd, cwd=ROOT, allow_fail=False):
    env = os.environ.copy()
    env.pop("OCIO", None)
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd, cwd=cwd, env=env)
    if res.returncode != 0 and not allow_fail:
        raise subprocess.CalledProcessError(res.returncode, cmd)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--episode", default="episodes/01_bebek_mang_udin")
    parser.add_argument("--engine", choices=["CYCLES", "EEVEE"], default="CYCLES")
    parser.add_argument("--samples", type=int, default=28)
    parser.add_argument("--pbr-res", choices=["1k", "2k"], default="1k")
    parser.add_argument("--fetch-hf", action="store_true")
    parser.add_argument("--fetch-polyhaven", action="store_true")
    parser.add_argument("--sculta-cmd", default="")
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--out", default="build/final_video.mp4")
    args = parser.parse_args()

    ep_dir = os.path.abspath(args.episode)
    scene_py = os.path.join(ep_dir, "scene.py")

    if args.fetch_hf:
        run_cmd(["python3", "blender_engine/download_hf_assets.py", "--episode", ep_dir], allow_fail=True)
    if args.sculta_cmd:
        run_cmd(["python3", "blender_engine/sculta_bridge.py", "--episode", ep_dir, "--cmd", args.sculta_cmd], allow_fail=True)
    if args.fetch_polyhaven:
        run_cmd(["python3", "blender_engine/download_polyhaven.py", "--episode", ep_dir, "--res", args.pbr_res], allow_fail=True)

    run_cmd(["python3", "blender_engine/image_assets.py", "--episode", ep_dir])
    run_cmd([args.blender, "-b", "--python", scene_py, "--", "--mode", "manifest", "--engine", args.engine])
    run_cmd(["node", "render_cast2d.mjs", "--manifest", os.path.join(ROOT, "build", "yaw_manifest.json"), "--out", os.path.join(ROOT, "build", "chars")], cwd=os.path.join(ROOT, "cast2d_bridge"))

    if args.preview_only:
        run_cmd([args.blender, "-b", "--python", scene_py, "--", "--mode", "preview", "--engine", args.engine])
        run_cmd(["python3", "blender_engine/frame_auditor.py", "--dir", "build/preview"], allow_fail=True)
        return

    run_cmd([args.blender, "-b", "--python", scene_py, "--", "--mode", "render", "--engine", args.engine, "--samples", str(args.samples)])
    run_cmd([
        "python3", "blender_engine/stitch_video.py",
        "--episode", ep_dir, "--frames-dir", "build/frames", "--meta", "build/render_meta.json",
        "--ass", "build/subtitles.ass", "--fonts-dir", "build/fonts", "--out", args.out,
    ])


if __name__ == "__main__":
    main()
