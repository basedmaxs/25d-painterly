"""
Universal Procedural Sound Designer & Auto-Ducking Mixer (v5 — JSON-Driven per Episode):
Membaca `<episode>/assets.json["audio"]` untuk membangkitkan master soundtrack 44.1kHz Stereo.
"""
import os
import json
import math
import wave
import argparse
import numpy as np

SR = 44100


def _read_wav_mono_float(path, target_sr=SR):
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if sr != target_sr and len(data) > 1:
        new_len = int(round(len(data) * (target_sr / float(sr))))
        x_old = np.linspace(0.0, 1.0, len(data), endpoint=False)
        x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
        data = np.interp(x_new, x_old, data).astype(np.float32)
    return data


def _write_wav_stereo(path, stereo_lr, sr=SR):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    peak = float(np.max(np.abs(stereo_lr))) if stereo_lr.size else 1.0
    if peak > 0.94:
        stereo_lr = np.tanh(stereo_lr / peak * 1.15) * 0.93
    clipped = np.clip(stereo_lr, -1.0, 1.0)
    interleaved = np.empty((clipped.shape[1] * 2,), dtype=np.int16)
    interleaved[0::2] = (clipped[0] * 32767.0).astype(np.int16)
    interleaved[1::2] = (clipped[1] * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())


def _lowpass_fft(x, cutoff_hz, sr=SR):
    n = len(x)
    if n < 8:
        return x
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    spec = np.fft.rfft(x)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(20.0, cutoff_hz)) ** 2)
    return np.fft.irfft(spec * H, n=n).astype(np.float32)


def _bandpass_fft(x, low_hz, high_hz, sr=SR):
    n = len(x)
    if n < 8:
        return x
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    spec = np.fft.rfft(x)
    hp = 1.0 / np.sqrt(1.0 + (max(10.0, low_hz) / np.maximum(freqs, 1.0)) ** 4)
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(low_hz + 20.0, high_hz)) ** 4)
    return np.fft.irfft(spec * hp * lp, n=n).astype(np.float32)


def _add_mono_to_stereo(buf, seg, start_sec, gain=1.0, pan=0.0):
    s_idx = int(round(start_sec * SR))
    if s_idx >= buf.shape[1] or s_idx + len(seg) <= 0:
        return
    src_s = max(0, -s_idx)
    dst_s = max(0, s_idx)
    length = min(len(seg) - src_s, buf.shape[1] - dst_s)
    if length <= 0:
        return
    l_gain = gain * math.cos((pan + 1.0) * math.pi * 0.25)
    r_gain = gain * math.sin((pan + 1.0) * math.pi * 0.25)
    chunk = seg[src_s:src_s + length]
    buf[0, dst_s:dst_s + length] += chunk * l_gain
    buf[1, dst_s:dst_s + length] += chunk * r_gain


def _synth_pluck(freq, dur=0.55, brightness=2400.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        1.00 * np.sin(2 * math.pi * freq * t) * np.exp(-t * 3.6)
        + 0.48 * np.sin(2 * math.pi * freq * 2.0 * t) * np.exp(-t * 6.5)
        + 0.22 * np.sin(2 * math.pi * freq * 3.0 * t) * np.exp(-t * 10.0)
        + 0.10 * np.sin(2 * math.pi * freq * 4.0 * t) * np.exp(-t * 14.0)
    )
    return _lowpass_fft((sig * np.minimum(1.0, t / 0.008)).astype(np.float32), brightness)


def _synth_flute(freq, dur=0.85):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    vib = 1.0 + 0.007 * np.sin(2 * math.pi * 5.2 * t) * np.minimum(1.0, t / 0.25)
    phase = 2 * math.pi * freq * np.cumsum(vib) / SR
    rng = np.random.default_rng(int(freq * 10))
    breath = _bandpass_fft(rng.standard_normal(n).astype(np.float32), freq * 0.9, freq * 2.4) * 0.07
    sig = 0.85 * np.sin(phase) + 0.18 * np.sin(2 * phase) + breath
    env = np.minimum(1.0, t / 0.09) * np.minimum(1.0, (dur - t) / 0.16)
    return (sig * np.clip(env, 0.0, 1.0)).astype(np.float32)


def _synth_warm_bass(freq, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = 0.85 * np.sin(2 * math.pi * freq * t) + 0.22 * np.sin(2 * math.pi * freq * 2 * t)
    env = np.minimum(1.0, t / 0.04) * np.exp(-t * 1.4) * np.minimum(1.0, (dur - t) / 0.12)
    return (sig * np.clip(env, 0.0, 1.0)).astype(np.float32)


def _make_sfx(kind, seed=1, pitch=1.0, dur=None):
    rng = np.random.default_rng(seed)

    if kind == "duck_quack":
        d = dur or 0.22
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f0 = (265.0 * pitch) * (1.08 - 0.34 * (t / d) ** 1.3)
        ph = 2 * math.pi * np.cumsum(f0) / SR
        buzz = sum((1.0 / k) * np.sin(k * ph) for k in range(1, 9))
        sig = _bandpass_fft(buzz.astype(np.float32), 620 * pitch, 1080 * pitch) + _bandpass_fft(buzz.astype(np.float32), 1450 * pitch, 2250 * pitch) * 0.65
        env = np.minimum(1.0, t / 0.015) * np.exp(-((t - 0.05) / 0.09) ** 2) * np.minimum(1.0, (d - t) / 0.025)
        return (sig * np.clip(env, 0.0, 1.0)).astype(np.float32)

    if kind == "water_splash":
        d = dur or 0.42
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        sp = _bandpass_fft(rng.standard_normal(n).astype(np.float32), 450, 3200) * np.exp(-t * 6.5) * np.minimum(1.0, t / 0.012)
        plop = np.sin(2 * math.pi * (140 + 180 * np.exp(-t * 18)) * t) * np.exp(-t * 14.0) * 0.45
        return (sp * 0.75 + plop).astype(np.float32)

    if kind == "wood_creak":
        d = dur or 0.65
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (190 + 95 * np.sin(2 * math.pi * 4.5 * t) + 55 * (t / d)) * pitch
        ph = 2 * math.pi * np.cumsum(f) / SR
        raw = np.sign(np.sin(ph)) * 0.35 + np.sin(2.03 * ph) * 0.3
        return (_bandpass_fft(raw.astype(np.float32), 260, 1300) * (np.sin(math.pi * t / d) ** 0.7) * 0.6).astype(np.float32)

    if kind in ("whoosh_in", "whoosh_out"):
        d = dur or 0.30
        rise = (kind == "whoosh_in")
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        ns = rng.standard_normal(n).astype(np.float32)
        lo = _bandpass_fft(ns, 180, 950)
        hi = _bandpass_fft(ns, 950, 3800)
        ramp = (t / d) if rise else (1.0 - t / d)
        return ((lo * (1.0 - ramp) + hi * ramp) * np.sin(math.pi * t / d) * 0.85).astype(np.float32)

    if kind == "rocket_rise":
        d = dur or 1.25
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (220.0 * pitch) * (2.0 ** (2.3 * (t / d)))
        ph = 2 * math.pi * np.cumsum(f) / SR
        rush = _bandpass_fft(rng.standard_normal(n).astype(np.float32), 600, 3400) * (t / d) * 0.35
        env = np.minimum(1.0, t / 0.08) * np.minimum(1.0, (d - t) / 0.12)
        return ((np.sin(ph) * 0.45 + 0.15 * np.sin(2 * ph) + rush) * np.clip(env, 0.0, 1.0)).astype(np.float32)

    if kind == "bubble_pop":
        d = dur or 0.14
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (340.0 * pitch) * (1.0 + 1.85 * (t / d) ** 1.6)
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) * np.minimum(1.0, t / 0.01) * np.exp(-t * 20.0)).astype(np.float32)

    if kind == "chomp_pop":
        d = dur or 0.11
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (580.0 * pitch) * np.exp(-t * 22.0) + 140.0
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) * np.minimum(1.0, t / 0.005) * np.exp(-t * 28.0) * 0.9).astype(np.float32)

    if kind == "sparkle_chime":
        d = dur or 0.95
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        sig = np.zeros(n, dtype=np.float32)
        for i, r in enumerate([1.0, 1.25, 1.5, 2.0]):
            dt = np.maximum(0.0, t - i * 0.065)
            sig += (t >= i * 0.065).astype(np.float32) * np.sin(2 * math.pi * (660.0 * pitch) * r * dt) * np.exp(-dt * 4.5) * 0.35
        return sig

    if kind == "bird_chirp":
        d = dur or 0.16
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (3000.0 * pitch) + 900.0 * np.sin(math.pi * t / d)
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) * (np.sin(math.pi * t / d) ** 1.4) * 0.25).astype(np.float32)

    if kind == "heavy_thud":
        d = dur or 0.42
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = (115.0 * pitch) * np.exp(-t * 9.0) + 42.0
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) * np.minimum(1.0, t / 0.006) * np.exp(-t * 8.5) * 0.95).astype(np.float32)

    if kind == "alarm_beep":
        d = dur or 0.35
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        sig = np.sin(2 * math.pi * 1120.0 * pitch * t) + 0.3 * np.sin(2 * math.pi * 2240.0 * pitch * t)
        env = np.minimum(1.0, t / 0.01) * np.minimum(1.0, (d - t) / 0.02)
        return (sig * np.clip(env, 0.0, 1.0) * 0.55).astype(np.float32)

    if kind == "coin_ding":
        d = dur or 0.45
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = np.where(t < 0.075, 987.77 * pitch, 1318.51 * pitch)
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) * np.exp(-t * 7.5) * 0.65).astype(np.float32)

    if kind in ("clock_tick", "typing_click"):
        d = dur or 0.05
        n = int(d * SR)
        t = np.arange(n, dtype=np.float32) / SR
        fc = 1800.0 if kind == "clock_tick" else 2800.0
        ns = _bandpass_fft(rng.standard_normal(n).astype(np.float32), fc * 0.6, fc * 1.6)
        return (ns * np.exp(-t * 95.0) * 0.9).astype(np.float32)

    return np.zeros(int(0.1 * SR), dtype=np.float32)


def _mood_at_time(t_sec, bgm_segments):
    for seg in bgm_segments:
        if float(seg["start"]) <= t_sec < float(seg["end"]):
            return str(seg.get("mood", "ceria"))
    return "ceria"


def build_adaptive_bgm(total_sec, bgm_segments, bpm=120):
    n_total = int(math.ceil(total_sec * SR))
    bgm = np.zeros((2, n_total), dtype=np.float32)

    SCALES = {
        "ceria":   ([293.66, 329.63, 369.99, 440.00, 493.88, 587.33, 659.25], [146.83, 110.00, 123.47, 98.00]),
        "lincah":  ([293.66, 329.63, 369.99, 440.00, 493.88, 587.33, 659.25], [146.83, 123.47, 98.00, 110.00]),
        "sunset":  ([293.66, 329.63, 369.99, 440.00, 493.88, 587.33, 659.25], [146.83, 98.00, 110.00, 146.83]),
        "tenang":  ([261.63, 293.66, 329.63, 392.00, 440.00, 523.25],         [130.81, 98.00, 110.00, 87.31]),
        "tegang":  ([293.66, 329.63, 349.23, 440.00, 466.16, 587.33],         [146.83, 130.81, 116.54, 110.00]),
        "misteri": ([220.00, 246.94, 261.63, 329.63, 349.23, 440.00],         [110.00, 98.00, 87.31, 82.41]),
        "epik":    ([293.66, 349.23, 392.00, 440.00, 523.25, 587.33],         [146.83, 116.54, 130.81, 146.83]),
    }

    beat = 60.0 / max(60.0, float(bpm))
    num_beats = int(total_sec / beat)

    for b in range(num_beats):
        t0 = b * beat
        mood = _mood_at_time(t0, bgm_segments)
        scale, bass_prog = SCALES.get(mood, SCALES["ceria"])

        if b % 4 == 0:
            bf = bass_prog[(b // 4) % len(bass_prog)]
            _add_mono_to_stereo(bgm, _synth_warm_bass(bf, dur=beat * 3.6), t0, gain=0.21 if mood in ("tegang", "epik") else 0.16, pan=0.0)

        idx = (b * 2 + (b // 4)) % len(scale)
        bright = 1600.0 if mood in ("tenang", "misteri") else 2700.0
        pdur = 0.36 if mood == "tegang" else 0.62
        pan = -0.35 if b % 2 == 0 else 0.35
        _add_mono_to_stereo(bgm, _synth_pluck(scale[idx], dur=pdur, brightness=bright), t0, gain=0.13 if mood in ("tegang", "epik") else 0.11, pan=pan)

        if mood in ("lincah", "epik") and b % 2 == 1:
            f2 = scale[(idx + 2) % len(scale)]
            _add_mono_to_stereo(bgm, _synth_pluck(f2, dur=0.34, brightness=2600.0), t0 + beat * 0.5, gain=0.09, pan=-pan)

        if mood in ("ceria", "tenang", "sunset", "misteri") and (b % 4 == 0 or (mood == "sunset" and b % 2 == 0)):
            flute_f = scale[(b // 2 + 2) % len(scale)] * (2.0 if mood in ("ceria", "sunset") else 1.0)
            if flute_f <= 1180.0:
                _add_mono_to_stereo(bgm, _synth_flute(flute_f, dur=1.3 if mood == "sunset" else 0.9), t0 + 0.08, gain=0.12 if mood == "sunset" else 0.085, pan=0.22)

    fi = min(n_total, int(0.8 * SR))
    fo = min(n_total, int(2.2 * SR))
    bgm[:, :fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    bgm[:, -fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    return bgm


def build_sfx_track(total_sec, sfx_events, ambient="none"):
    n_total = int(math.ceil(total_sec * SR))
    sfx = np.zeros((2, n_total), dtype=np.float32)

    rng = np.random.default_rng(1234)
    if ambient == "paddy_morning":
        bed = _bandpass_fft(rng.standard_normal(n_total).astype(np.float32), 380, 1800) * 0.012
        sfx[0] += bed
        sfx[1] += np.roll(bed, 400)
    elif ambient in ("city_night", "office_hum", "wind_low"):
        hi = 650 if ambient == "office_hum" else 1100
        bed = _bandpass_fft(rng.standard_normal(n_total).astype(np.float32), 120, hi) * 0.014
        sfx[0] += bed
        sfx[1] += np.roll(bed, 600)

    for idx, ev in enumerate(sfx_events):
        seg = _make_sfx(ev["type"], seed=100 + idx * 7, pitch=float(ev.get("pitch", 1.0)), dur=ev.get("dur"))
        _add_mono_to_stereo(sfx, seg, float(ev["time"]), gain=float(ev.get("gain", 0.28)), pan=float(ev.get("pan", 0.0)))
    return sfx


def _compute_ducking_gain(voice_mono, duck_gain=0.34, attack_ms=40.0, release_ms=330.0):
    env = np.abs(voice_mono)
    hop = SR // 100
    n_blocks = max(1, len(env) // hop)
    rms_blocks = np.array([float(np.sqrt(np.mean(env[i * hop:(i + 1) * hop] ** 2))) for i in range(n_blocks)], dtype=np.float32)
    speaking = (rms_blocks > 0.018).astype(np.float32)
    atk = math.exp(-10.0 / max(5.0, attack_ms))
    rel = math.exp(-10.0 / max(15.0, release_ms))
    smooth = np.zeros_like(speaking)
    val = 0.0
    for i, s in enumerate(speaking):
        val = s + (val - s) * (atk if s > val else rel)
        smooth[i] = val
    gain_blocks = 1.0 - smooth * (1.0 - duck_gain)
    return np.interp(
        np.linspace(0.0, 1.0, len(voice_mono), endpoint=False),
        np.linspace(0.0, 1.0, len(gain_blocks), endpoint=False),
        gain_blocks,
    ).astype(np.float32)


def _find_custom_wav(folder):
    if not folder or not os.path.isdir(folder):
        return None
    for fn in sorted(os.listdir(folder)):
        if fn.lower().endswith(".wav") and not fn.startswith("."):
            return os.path.join(folder, fn)
    return None


def generate_soundtrack_for_episode(episode_dir, out_wav_path, total_sec=None, voice_override=None):
    ep = os.path.abspath(episode_dir)
    cfg_path = os.path.join(ep, "assets.json")
    audio_cfg = {}
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            audio_cfg = json.load(f).get("audio", {})

    voice_path = voice_override if (voice_override and os.path.exists(voice_override)) else os.path.join(ep, "voice.wav")
    voice = _read_wav_mono_float(voice_path, target_sr=SR) if os.path.exists(voice_path) else None

    if total_sec is None:
        total_sec = (len(voice) / float(SR) + 0.2) if voice is not None else 10.0
    elif voice is not None:
        total_sec = max(float(total_sec), len(voice) / float(SR))

    n_total = int(math.ceil(total_sec * SR))
    voice_pad = np.zeros(n_total, dtype=np.float32)
    if voice is not None:
        v_len = min(n_total, len(voice))
        v_peak = float(np.max(np.abs(voice[:v_len]))) or 1.0
        voice_pad[:v_len] = (voice[:v_len] / v_peak) * 0.88 * float(audio_cfg.get("voice_volume", 1.0))

    custom_bgm = _find_custom_wav(os.path.join(ep, "custom_bgm"))
    if custom_bgm:
        print(f"[AUDIO] Menggunakan BGM custom episode: {custom_bgm}", flush=True)
        raw_bgm = _read_wav_mono_float(custom_bgm, target_sr=SR)
        tiled = np.tile(raw_bgm, int(math.ceil(n_total / max(1, len(raw_bgm)))))[:n_total]
        bgm = np.vstack([tiled, tiled]) * 0.5
    else:
        bgm_segs = audio_cfg.get("bgm_segments", [{"start": 0.0, "end": total_sec, "mood": "ceria"}])
        bpm = float(audio_cfg.get("bpm", 120))
        print(f"[AUDIO] Mensintesis BGM adaptif ({len(bgm_segs)} segmen mood, {bpm:.0f} BPM)...", flush=True)
        bgm = build_adaptive_bgm(total_sec, bgm_segs, bpm=bpm)

    sfx_events = audio_cfg.get("sfx_events", [])
    ambient = audio_cfg.get("ambient", "none")
    print(f"[AUDIO] Mensintesis {len(sfx_events)} SFX cerita (ambient={ambient})...", flush=True)
    sfx = build_sfx_track(total_sec, sfx_events, ambient=ambient)

    duck_bgm = _compute_ducking_gain(voice_pad, duck_gain=0.34, attack_ms=40.0, release_ms=340.0)
    duck_sfx = _compute_ducking_gain(voice_pad, duck_gain=0.62, attack_ms=30.0, release_ms=180.0)

    bgm_vol = float(audio_cfg.get("bgm_volume", 0.52))
    sfx_vol = float(audio_cfg.get("sfx_volume", 0.68))

    mix = np.zeros((2, n_total), dtype=np.float32)
    mix[0] = voice_pad + bgm[0] * bgm_vol * duck_bgm + sfx[0] * sfx_vol * duck_sfx
    mix[1] = voice_pad + bgm[1] * bgm_vol * duck_bgm + sfx[1] * sfx_vol * duck_sfx

    _write_wav_stereo(out_wav_path, mix, sr=SR)
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-9)
    print(f"[AUDIO] Master soundtrack selesai: {out_wav_path} ({total_sec:.2f}s, RMS={rms_db:.1f} dBFS)", flush=True)
    return out_wav_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Universal Episode Sound Designer (v5)")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--meta", default="build/render_meta.json")
    parser.add_argument("--voice", default="")
    parser.add_argument("--out", default="build/mixed_soundtrack.wav")
    args = parser.parse_args()

    total_sec = None
    if args.meta and os.path.exists(args.meta):
        with open(args.meta, "r", encoding="utf-8") as mf:
            m = json.load(mf)
            fps = float(m.get("fps", 30))
            total_sec = max(1.0, (int(m.get("end_frame", 240)) - int(m.get("start_frame", 1)) + 1) / fps)

    generate_soundtrack_for_episode(args.episode, args.out, total_sec=total_sec, voice_override=args.voice or None)
