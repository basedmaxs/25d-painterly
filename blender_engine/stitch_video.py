"""
Video Stitcher v5 (Universal Multi-Episode: Ghost Dissolve + 2D Comic VFX + Auto BGM/SFX + Montserrat Subtitles)
"""
import os
import sys
import json
import shutil
import argparse
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from blender_engine.vfx_and_subtitles import composite_vfx_onto_frame


def verify_all_frames(frames_dir, start_frame, end_frame):
    missing = [
        f for f in range(start_frame, end_frame + 1)
        if not os.path.exists(os.path.join(frames_dir, f"frame_{f:04d}.png"))
    ]
    if missing:
        raise FileNotFoundError(
            f"[stitch] Ditemukan {len(missing)} frame hilang dari {start_frame}..{end_frame}! Contoh: {missing[:10]}"
        )
    print(f"[stitch] Verifikasi OK: seluruh {end_frame - start_frame + 1} frame lengkap.", flush=True)


def process_transitions_and_vfx(frames_dir, out_dir, start_frame, end_frame, transitions, vfx_events):
    if not transitions and not vfx_events:
        return frames_dir

    try:
        from PIL import Image
    except ImportError:
        print("[stitch] Pillow tidak tersedia; melewati ghost_dissolve & VFX 2D.", flush=True)
        return frames_dir

    os.makedirs(out_dir, exist_ok=True)
    blend_map = {}
    for tr in transitions:
        at_f = int(tr["at_frame"])
        dur = max(2, int(tr.get("duration_frames", 10)))
        max_op = float(tr.get("max_opacity", 0.72))
        for i in range(dur):
            dst_f = at_f + i
            src_f = max(start_frame, min(at_f - 1, at_f - dur + i))
            if dst_f <= end_frame and src_f >= start_frame:
                t = i / float(dur)
                blend_map[dst_f] = (src_f, max_op * ((1.0 - t) ** 1.4))

    vfx_active_frames = set()
    for ev in vfx_events:
        for f in range(int(ev["start_frame"]), int(ev["end_frame"]) + 1):
            vfx_active_frames.add(f)

    modified = 0
    for f in range(start_frame, end_frame + 1):
        src_path = os.path.join(frames_dir, f"frame_{f:04d}.png")
        dst_path = os.path.join(out_dir, f"frame_{f:04d}.png")

        if f in blend_map or f in vfx_active_frames:
            img = Image.open(src_path).convert("RGBA")
            if f in blend_map:
                ghost_f, alpha = blend_map[f]
                ghost_path = os.path.join(frames_dir, f"frame_{ghost_f:04d}.png")
                if os.path.exists(ghost_path):
                    img = Image.blend(img, Image.open(ghost_path).convert("RGBA"), alpha)
            if f in vfx_active_frames:
                img = composite_vfx_onto_frame(img, f, vfx_events)
            img.save(dst_path)
            modified += 1
        else:
            if os.path.exists(dst_path):
                os.remove(dst_path)
            try:
                os.link(src_path, dst_path)
            except OSError:
                shutil.copy2(src_path, dst_path)

    print(
        f"[stitch] Diproses {len(transitions)} transisi + {len(vfx_events)} VFX events ({modified} frame dikomposit).",
        flush=True,
    )
    return out_dir


def stitch_to_mp4(
    episode_dir,
    frames_dir,
    meta_path,
    out_mp4,
    ass_path=None,
    fonts_dir=None,
    audio_override=None,
    enable_sound_design=True,
):
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    fps = int(meta.get("fps", 30))
    start_frame = int(meta.get("start_frame", 1))
    end_frame = int(meta.get("end_frame", 240))
    transitions = meta.get("transitions", [])
    vfx_events = meta.get("vfx_events", [])

    verify_all_frames(frames_dir, start_frame, end_frame)

    work_dir = os.path.join(os.path.dirname(os.path.abspath(frames_dir)), "frames_stitched")
    effective_frames_dir = process_transitions_and_vfx(
        frames_dir, work_dir, start_frame, end_frame, transitions, vfx_events
    )

    ep_voice = os.path.join(os.path.abspath(episode_dir), "voice.wav")
    base_voice = audio_override if (audio_override and os.path.exists(audio_override)) else (ep_voice if os.path.exists(ep_voice) else None)

    final_audio = base_voice
    if enable_sound_design:
        try:
            from blender_engine.sound_designer import generate_soundtrack_for_episode
            total_sec = (end_frame - start_frame + 1) / float(fps)
            mixed_wav = os.path.join(os.path.dirname(os.path.abspath(meta_path)), "mixed_soundtrack.wav")
            final_audio = generate_soundtrack_for_episode(
                episode_dir=episode_dir,
                out_wav_path=mixed_wav,
                total_sec=total_sec,
                voice_override=base_voice,
            )
        except Exception as exc:
            print(f"[stitch][WARN] Sound designer gagal ({exc}); fallback ke voice.wav asli.", flush=True)
            final_audio = base_voice

    pattern = os.path.join(effective_frames_dir, "frame_%04d.png")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-start_number", str(start_frame),
        "-i", pattern,
    ]

    has_audio = bool(final_audio and os.path.exists(final_audio))
    if has_audio:
        cmd += ["-i", os.path.abspath(final_audio)]

    if ass_path and os.path.exists(ass_path):
        ass_esc = os.path.abspath(ass_path).replace("\\", "/").replace(":", "\\:")
        if fonts_dir and os.path.isdir(fonts_dir):
            fdir_esc = os.path.abspath(fonts_dir).replace("\\", "/").replace(":", "\\:")
            vf = f"ass='{ass_esc}':fontsdir='{fdir_esc}'"
        else:
            vf = f"ass='{ass_esc}'"
        cmd += ["-vf", vf]

    cmd += [
        "-c:v", "libx264",
        "-preset", "medium",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-movflags", "+faststart",
    ]
    if has_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]

    out_abs = os.path.abspath(out_mp4)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    cmd.append(out_abs)

    print(f">>> Menjalankan FFmpeg: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)
    print(f"[stitch] Video final selesai: {out_abs}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--frames-dir", default="build/frames")
    parser.add_argument("--meta", default="build/render_meta.json")
    parser.add_argument("--ass", default="build/subtitles.ass")
    parser.add_argument("--fonts-dir", default="build/fonts")
    parser.add_argument("--audio", default="")
    parser.add_argument("--no-sound-design", action="store_true")
    parser.add_argument("--out", default="build/final_video.mp4")
    args = parser.parse_args()
    stitch_to_mp4(
        episode_dir=args.episode,
        frames_dir=args.frames_dir,
        meta_path=args.meta,
        out_mp4=args.out,
        ass_path=args.ass,
        fonts_dir=args.fonts_dir,
        audio_override=args.audio or None,
        enable_sound_design=not args.no_sound_design,
    )
