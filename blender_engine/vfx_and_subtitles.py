"""
Subtitle & 2D Comic VFX Overlay v7 (1:1 dengan 20 Video Referensi):
- Subtitle: Montserrat ExtraBold putih pekat (#FFFFFF), font_size=72, outline hitam solid 7.5px,
  Sentence case asli dengan tanda baca, 1–3 kata per ketukan, MarginV=550 (~28.6% dari bawah layar).
- 2D Comic VFX Overlay: `speed_lines`, `rage_bolts`, `sparkle_star`, `binocular_mask`, `badge`.
"""
import os
import math


def _format_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def group_words_for_captions(words, max_words=3, max_chars=18):
    chunks = []
    buf = []
    for w in words:
        text = str(w.get("word", w.get("text", ""))).strip()
        if not text:
            continue
        start = float(w["start"])
        end = float(w["end"])
        projected = " ".join([b["text"] for b in buf] + [text])
        should_break = (len(buf) >= max_words or len(projected) > max_chars or (buf and (start - buf[-1]["end"] > 0.35)))
        if should_break and buf:
            chunks.append({"text": " ".join(b["text"] for b in buf), "start": buf[0]["start"], "end": buf[-1]["end"]})
            buf = []
        buf.append({"text": text, "start": start, "end": end})
        if text[-1] in ".!?":
            chunks.append({"text": " ".join(b["text"] for b in buf), "start": buf[0]["start"], "end": buf[-1]["end"]})
            buf = []
    if buf:
        chunks.append({"text": " ".join(b["text"] for b in buf), "start": buf[0]["start"], "end": buf[-1]["end"]})
    return chunks


def generate_ass_subtitles(captions, out_ass_path, font_name="Montserrat", font_size=72, outline_px=7.5, shadow_px=2.5, margin_v=550):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: RefCap,{font_name},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{outline_px},{shadow_px},2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for cap in captions:
        txt = str(cap["text"]).replace("{", "").replace("}", "").replace("\n", " ")
        lines.append(f"Dialogue: 0,{_format_ass_time(cap['start'])},{_format_ass_time(cap['end'])},RefCap,,0,0,0,,{txt}\n")

    os.makedirs(os.path.dirname(os.path.abspath(out_ass_path)), exist_ok=True)
    with open(out_ass_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return out_ass_path


def _load_overlay_font(size):
    from PIL import ImageFont
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def composite_vfx_onto_frame(img_rgba, frame, vfx_events):
    active = [ev for ev in vfx_events if ev["start_frame"] <= frame <= ev["end_frame"]]
    if not active:
        return img_rgba

    from PIL import Image, ImageDraw
    w, h = img_rgba.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = w // 2, int(h * 0.44)

    for ev in active:
        kind = ev.get("type")
        if kind == "speed_lines":
            count = int(ev.get("count", 42))
            col = tuple(ev.get("color", [255, 255, 255, 165]))
            for i in range(count):
                a = (i / count) * math.tau + (frame % 6) * 0.09
                r0 = 380 + (i * 53) % 140
                draw.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * 1240, cy + math.sin(a) * 1240)], fill=col, width=4 + (i % 5))

        elif kind == "rage_bolts":
            for b in range(int(ev.get("count", 6))):
                ang = (b / 6.0) * math.tau + (frame % 4) * 0.2
                pts = []
                for step in range(5):
                    r = 140 + step * 110
                    j = 28 if step % 2 == 0 else -28
                    pts.append((cx + math.cos(ang) * r + math.sin(ang) * j, cy + math.sin(ang) * r - math.cos(ang) * j))
                draw.line(pts, fill=(10, 10, 12, 230), width=14)
                draw.line(pts, fill=(240, 42, 42, 240), width=7)

        elif kind == "sparkle_star":
            sx, sy = int(ev.get("x", 0.5) * w), int(ev.get("y", 0.45) * h)
            rad = int(ev.get("radius", 62) * (0.75 + 0.35 * math.sin(frame * 0.6)))
            poly = [
                (sx, sy - rad), (sx + rad // 4, sy - rad // 4),
                (sx + rad, sy), (sx + rad // 4, sy + rad // 4),
                (sx, sy + rad), (sx - rad // 4, sy + rad // 4),
                (sx - rad, sy), (sx - rad // 4, sy - rad // 4),
            ]
            draw.polygon(poly, fill=(255, 252, 210, 240), outline=(25, 20, 15, 220))

        elif kind == "binocular_mask":
            mask = Image.new("RGBA", (w, h), (6, 8, 14, 245))
            md = ImageDraw.Draw(mask)
            r = int(w * 0.36)
            md.ellipse([w * 0.32 - r, h * 0.48 - r, w * 0.32 + r, h * 0.48 + r], fill=(0, 0, 0, 0))
            md.ellipse([w * 0.68 - r, h * 0.48 - r, w * 0.68 + r, h * 0.48 + r], fill=(0, 0, 0, 0))
            overlay = Image.alpha_composite(overlay, mask)
            draw = ImageDraw.Draw(overlay)

        elif kind == "badge":
            label, value, accent = str(ev.get("label", "")), str(ev.get("value", "")), ev.get("accent", "#FACC15")
            bx0, by0, bx1, by1 = int(w * 0.16), 135, int(w * 0.84), 268
            draw.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=(15, 23, 42, 220), outline=accent, width=7)
            f_lbl, f_val = _load_overlay_font(30), _load_overlay_font(50)
            lb, vb = draw.textbbox((0, 0), label, font=f_lbl), draw.textbbox((0, 0), value, font=f_val)
            draw.text((w / 2 - (lb[2] - lb[0]) / 2, by0 + 18), label, font=f_lbl, fill="#CBD5E1")
            draw.text((w / 2 - (vb[2] - vb[0]) / 2, by0 + 58), value, font=f_val, fill=accent)

    return Image.alpha_composite(img_rgba, overlay)
