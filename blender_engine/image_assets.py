"""
Generator Aset Gambar 2D Universal (`blender_engine/image_assets.py` — v5):
Membaca daftar `images` dari `<episode>/assets.json` dan membangkitkan PNG tajam di `<episode>/.cache/images/`.
10 Template: wood_sign, warning_label, document_stamp, field_sign, phone_notification,
             wall_poster, scoreboard, tex_snail_shell, tex_feather, tex_rice_blade.
"""
import os
import json
import math
import argparse
from PIL import Image, ImageDraw, ImageFont


def _load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _centered(draw, xy, text, font, fill, stroke_width=0, stroke_fill="#111111"):
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((xy[0] - tw / 2 - bbox[0], xy[1] - th / 2 - bbox[1]), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def _tpl_wood_sign(spec, out_path):
    w, h = 1024, 512
    img = Image.new("RGBA", (w, h), (138, 92, 46, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, h, 8):
        sh = int(12 * math.sin(y * 0.08))
        d.line([(0, y), (w, y)], fill=(138 + sh, 92 + sh, 46 + sh // 2, 255), width=5)
    for py in (170, 340):
        d.line([(0, py), (w, py)], fill=(68, 42, 18, 255), width=8)
    d.rectangle([16, 16, w - 16, h - 16], outline=(58, 34, 14, 255), width=18)
    for nx, ny in [(54, 54), (w - 54, 54), (54, h - 54), (w - 54, h - 54)]:
        d.ellipse([nx - 14, ny - 14, nx + 14, ny + 14], fill=(60, 64, 70, 255), outline=(25, 25, 28, 255), width=4)

    _centered(d, (w / 2, 115), spec.get("title", "PAPAN KAYU"), _load_font(68), "#FFF6DC", 6, "#2B180A")
    _centered(d, (w / 2, 255), spec.get("subtitle", ""), _load_font(82), "#FFD15C", 7, "#2B180A")
    badge = spec.get("badge")
    if badge:
        bcol = spec.get("badge_color", "#2E7D32")
        d.rounded_rectangle([w / 2 - 230, 355, w / 2 + 230, 445], radius=24, fill=bcol, outline="#1B431E", width=7)
        _centered(d, (w / 2, 400), badge, _load_font(46), "#FFFFFF", 3, "#102912")
    img.save(out_path)


def _tpl_warning_label(spec, out_path):
    w, h = 1024, 1024
    img = Image.new("RGBA", (w, h), (235, 226, 205, 255))
    d = ImageDraw.Draw(img)
    for band_y in (0, h - 110):
        d.rectangle([0, band_y, w, band_y + 110], fill="#FACC15")
        for x in range(-120, w + 120, 96):
            d.polygon([(x, band_y), (x + 48, band_y), (x + 8, band_y + 110), (x - 40, band_y + 110)], fill="#18181B")
    d.rectangle([36, 130, w - 36, 310], fill=spec.get("header_color", "#B91C1C"), outline="#18181B", width=10)
    _centered(d, (w / 2, 220), spec.get("title", "PERINGATAN"), _load_font(74), "#FFFFFF", 5, "#3F0A0A")

    cx, cy = w // 2, 520
    tri = [(cx, cy - 165), (cx + 185, cy + 135), (cx - 185, cy + 135)]
    d.polygon(tri, fill="#FACC15", outline="#18181B")
    d.line(tri + [tri[0]], fill="#18181B", width=16)
    _centered(d, (cx, cy + 20), spec.get("symbol", "!"), _load_font(210), "#18181B")

    d.rounded_rectangle([85, 700, w - 85, 865], radius=24, fill="#18181B", outline="#DC2626", width=10)
    _centered(d, (w / 2, 755), spec.get("footer_top", "BAHAYA"), _load_font(60), "#FEF08A")
    _centered(d, (w / 2, 825), spec.get("footer_bottom", ""), _load_font(46), "#F87171")
    img.save(out_path)


def _tpl_document_stamp(spec, out_path):
    w, h = 1024, 768
    img = Image.new("RGBA", (w, h), (245, 239, 220, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, w - 18, h - 18], outline="#27272A", width=14)
    for y in range(210, h - 60, 72):
        d.line([(65, y), (w - 65, y)], fill="#CBD5E1", width=4)
    d.rectangle([18, 18, w - 18, 165], fill=spec.get("header_color", "#1E293B"))
    _centered(d, (w / 2, 92), spec.get("title", "DOKUMEN RESMI"), _load_font(62), "#F8FAFC")

    f_row = _load_font(44)
    lines = spec.get("lines", [])[:5]
    for idx, line in enumerate(lines):
        col = "#991B1B" if idx == len(lines) - 1 else "#1F2937"
        d.text((85, 222 + idx * 72), str(line), font=f_row, fill=col)

    stamp_text = spec.get("stamp")
    if stamp_text:
        stamp = Image.new("RGBA", (560, 180), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        scol = (200, 24, 24, 235)
        sd.rounded_rectangle([10, 10, 550, 170], radius=20, outline=scol, width=14)
        _centered(sd, (280, 90), stamp_text, _load_font(56), scol)
        stamp = stamp.rotate(11, expand=True)
        img.alpha_composite(stamp, (220, 455))
    img.save(out_path)


def _tpl_field_sign(spec, out_path):
    w, h = 1024, 512
    accent = spec.get("accent_color", "#4D7C0F")
    img = Image.new("RGBA", (w, h), (240, 232, 206, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, w - 16, h - 16], outline=accent, width=20)
    d.rectangle([16, 16, w - 16, 175], fill=accent)
    _centered(d, (w / 2, 96), spec.get("title", "INFORMASI"), _load_font(64), "#FFFFFF")
    _centered(d, (w / 2, 290), spec.get("value", ""), _load_font(84), "#1A2E05")
    _centered(d, (w / 2, 415), spec.get("subtitle", ""), _load_font(42), "#B45309")
    img.save(out_path)


def _tpl_phone_notification(spec, out_path):
    w, h = 640, 1180
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    d = ImageDraw.Draw(img)
    _centered(d, (w / 2, 160), spec.get("clock", "09:41"), _load_font(120), "#F8FAFC")
    _centered(d, (w / 2, 255), spec.get("date", "Senin, 16 Desember"), _load_font(34), "#94A3B8")

    accent = spec.get("accent_color", "#38BDF8")
    d.rounded_rectangle([42, 350, w - 42, 610], radius=32, fill=(30, 41, 59, 245), outline=accent, width=6)
    d.text((80, 385), spec.get("app", "NOTIFIKASI"), font=_load_font(32), fill=accent)
    d.text((80, 445), spec.get("title", "Pesan Masuk"), font=_load_font(48), fill="#FFFFFF")
    d.text((80, 520), spec.get("body", ""), font=_load_font(34, bold=False), fill="#CBD5E1")
    img.save(out_path)


def _tpl_wall_poster(spec, out_path):
    w, h = 768, 1024
    bg = spec.get("bg_color", "#F8FAFC")
    accent = spec.get("accent_color", "#DC2626")
    img = Image.new("RGBA", (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, w - 20, h - 20], outline="#111827", width=16)
    d.rectangle([20, 20, w - 20, 220], fill=accent)
    _centered(d, (w / 2, 120), spec.get("header", "PERHATIAN"), _load_font(74), "#FFFFFF")
    _centered(d, (w / 2, 460), spec.get("title", "ATURAN UTAMA"), _load_font(72), "#111827")
    _centered(d, (w / 2, 660), spec.get("subtitle", ""), _load_font(44), "#374151")
    img.save(out_path)


def _tpl_scoreboard(spec, out_path):
    w, h = 1024, 512
    img = Image.new("RGBA", (w, h), (18, 22, 30, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, w - 16, h - 16], outline="#E2E8F0", width=12)
    _centered(d, (w / 2, 110), spec.get("title", "COUNTER"), _load_font(54), "#CBD5E1")
    digits = str(spec.get("value", "0047"))
    n = max(1, len(digits))
    box_w = min(170, int(820 / n) - 18)
    start_x = (w - (n * (box_w + 18) - 18)) / 2
    for i, ch in enumerate(digits):
        x0 = start_x + i * (box_w + 18)
        d.rounded_rectangle([x0, 190, x0 + box_w, 435], radius=16, fill="#090D16", outline="#475569", width=6)
        d.line([(x0, 312), (x0 + box_w, 312)], fill="#334155", width=5)
        _centered(d, (x0 + box_w / 2, 312), ch, _load_font(148), spec.get("digit_color", "#FACC15"))
    img.save(out_path)


def _tpl_tex_snail_shell(spec, out_path):
    s = 512
    img = Image.new("RGBA", (s, s), (225, 152, 24, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, s, 24):
        col = (196, 118, 16, 255) if (y // 24) % 2 == 0 else (244, 184, 54, 255)
        d.rectangle([0, y, s, y + 14], fill=col)
    pts = [(s // 2 + math.cos(i * 0.14) * i * 1.15, s // 2 + math.sin(i * 0.14) * i * 1.15) for i in range(180)]
    d.line(pts, fill=(115, 62, 10, 255), width=12)
    img.save(out_path)


def _tpl_tex_feather(spec, out_path):
    s = 512
    img = Image.new("RGBA", (s, s), (244, 238, 224, 255))
    d = ImageDraw.Draw(img)
    for row in range(-1, s // 32 + 2):
        ox = (row % 2) * 24
        for col in range(-1, s // 48 + 2):
            x, y = col * 48 + ox, row * 32
            d.arc([x, y, x + 48, y + 52], start=15, end=165, fill=(214, 202, 182, 255), width=4)
    img.save(out_path)


def _tpl_tex_rice_blade(spec, out_path):
    s = 512
    img = Image.new("RGBA", (s, s), (62, 156, 36, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, s, 14):
        sh = 24 if (x // 14) % 2 == 0 else -18
        d.line([(x, 0), (x, s)], fill=(max(0, 62 + sh), min(255, 156 + sh), max(0, 36 + sh // 2), 255), width=6)
    d.rectangle([s // 2 - 12, 0, s // 2 + 12, s], fill=(138, 212, 72, 255))
    for y in range(0, s, 20):
        d.polygon([(0, y), (26, y + 10), (0, y + 18)], fill=(218, 245, 175, 255))
        d.polygon([(s, y), (s - 26, y + 10), (s, y + 18)], fill=(218, 245, 175, 255))
    img.save(out_path)


TEMPLATES = {
    "wood_sign": _tpl_wood_sign,
    "warning_label": _tpl_warning_label,
    "document_stamp": _tpl_document_stamp,
    "field_sign": _tpl_field_sign,
    "phone_notification": _tpl_phone_notification,
    "wall_poster": _tpl_wall_poster,
    "scoreboard": _tpl_scoreboard,
    "tex_snail_shell": _tpl_tex_snail_shell,
    "tex_feather": _tpl_tex_feather,
    "tex_rice_blade": _tpl_tex_rice_blade,
}


def generate_images_for_episode(episode_dir, force=False):
    ep = os.path.abspath(episode_dir)
    cfg_path = os.path.join(ep, "assets.json")
    if not os.path.exists(cfg_path):
        return {}

    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    out_dir = os.path.join(ep, ".cache", "images")
    custom_dir = os.path.join(ep, "custom_images")
    os.makedirs(out_dir, exist_ok=True)

    results = {}
    for item in cfg.get("images", []):
        fname = item["filename"]
        tpl = item["template"]
        custom_path = os.path.join(custom_dir, fname)
        out_path = os.path.join(out_dir, fname)

        if os.path.exists(custom_path):
            print(f"[IMG_ASSET] Memakai gambar custom user: {custom_path}", flush=True)
            results[fname] = custom_path
            continue

        fn = TEMPLATES.get(tpl)
        if fn is None:
            print(f"[IMG_ASSET][WARN] Template '{tpl}' tidak dikenal untuk {fname}.", flush=True)
            continue
        if force or not os.path.exists(out_path):
            fn(item, out_path)
            print(f"[IMG_ASSET] Generated {fname} (template={tpl})", flush=True)
        results[fname] = out_path
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Universal 2D Image Asset Generator (v5)")
    parser.add_argument("--episode", required=True, help="Path folder episode (berisi assets.json)")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    generate_images_for_episode(args.episode, force=args.force)


def _tpl_newspaper_front(spec, out_path):
    w, h = 768, 1024
    img = Image.new("RGBA", (w, h), (236, 224, 196, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, w - 18, h - 18], outline="#1C1917", width=10)
    d.line([(36, 150), (w - 36, 150)], fill="#1C1917", width=8)
    d.line([(36, 166), (w - 36, 166)], fill="#1C1917", width=3)
    _centered(d, (w / 2, 86), spec.get("masthead", "THE DAILY CHRONICLE"), _load_font(56), "#1C1917")
    _centered(d, (w / 2, 260), spec.get("headline", "BREAKING NEWS!"), _load_font(72), "#991B1B")
    _centered(d, (w / 2, 345), spec.get("subhead", ""), _load_font(38), "#1C1917")
    d.rectangle([48, 405, w - 48, 700], fill="#B69F7D", outline="#1C1917", width=6)
    for col_x in (54, 400):
        for y in range(735, 965, 28):
            d.rectangle([col_x, y, col_x + 310, y + 12], fill="#44403C")
    img.save(out_path)


def _tpl_control_screen(spec, out_path):
    w, h = 1024, 512
    is_alert = bool(spec.get("alert", False))
    bg = (42, 8, 10, 255) if is_alert else (8, 28, 22, 255)
    fg = "#FF3B30" if is_alert else "#34D399"
    img = Image.new("RGBA", (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, w - 16, h - 16], outline=fg, width=12)
    for y in range(28, h - 28, 16):
        d.line([(28, y), (w - 28, y)], fill=(255, 255, 255, 16), width=2)
    _centered(d, (w / 2, 130), spec.get("header", "STATUS SISTEM"), _load_font(48), "#CBD5E1")
    _centered(d, (w / 2, 290), spec.get("value", "ALL CLEAR"), _load_font(120), fg)
    _centered(d, (w / 2, 425), spec.get("subtitle", ""), _load_font(36), "#F8FAFC")
    img.save(out_path)


TEMPLATES["newspaper_front"] = _tpl_newspaper_front
TEMPLATES["control_screen"] = _tpl_control_screen
