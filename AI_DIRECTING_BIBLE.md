# AI Directing Bible (v7 Painterly Engine — Sintesis 20/20 Video Referensi)

Kitab penyutradaraan resmi untuk membuat setiap episode baru dari kanvas kosong (**ANTI-TEMPLATE**).

## 1. DNA Visual Inti (Wajib di Setiap Episode)
1. **3D Stylized Painterly + Garis Tinta Tipis:** Aktifkan `enable_ink_outlines=True` (`ink_thickness=1.1–1.4 px`). Karakter `cast2d` otomatis masuk koleksi `Cast2D_Cards` agar tidak mendapat bingkai ganda.
2. **Bayangan Kontak di Kaki Karakter:** Biarkan `contact_shadow=True` pada `create_character_card()` agar tokoh selalu menapak kuat.
3. **Karakter 2D Menyerap Cahaya Dunia 3D:** Gunakan `ambient_lift=0.12–0.16` agar wajah & baju ikut membiru di malam hari, berpendar emas di dekat lampu/api, dan terpotong berkas sinar bulan/jeruji.
4. **Horizon & Set Dressing Penuh:** Gunakan `add_horizon_landscape()` + `add_stylized_clouds()` untuk outdoor, atau ruangan berdinding penuh + detail *environmental storytelling* untuk indoor.

## 2. Target Angka Warna, Eksposur, & Kontras (`frame_auditor.py`)
* **Rata-rata Luminansi:** `90 – 135` (siang ~125–140, interior/senja ~85–115, malam ~45–75).
* **Deep Shadow (`luma < 40`):** `15% – 35%` (jangan pasang fill light datar yang menghapus bayangan!).
* **Highlight Clip (`luma > 240`):** `< 3%`.
* **Saturasi Rata-rata:** `38% – 60%` dengan kontras suhu **Warm Key vs Cool Shadow**.

## 3. 9 Preset Pencahayaan (`lighting_presets.py`)
`daylight_vivid`, `paddy_morning` (dengan keyframe transisi ke `golden_sunset`), `golden_sunset`, `night_moonlight_lantern`, `interior_warm_pool`, `pink_cell_contrast`, `neon_alley_night`, `storm_ocean`, `underwater_caustics`.

## 4. Kamera Bebas Anti-Template (`camera_director.py` v7)
Gunakan `waypoints` & `look_at_waypoints` (spline Catmull-Rom), `orbit`, `track_object`, `dolly_in`, `crane_out`, `truck_parallax`, `crash_zoom`, `whip_pan`, `handheld_sway`, *Dutch Angle*, *Rack Focus*, *Overhead 90°*, dan kamera `ORTHO` cutaway.

## 5. Prop 2D, VFX, Audio, & Subtitle
* **12 Template Gambar 2D:** `wood_sign`, `warning_label`, `document_stamp`, `field_sign`, `phone_notification`, `wall_poster`, `scoreboard`, `newspaper_front`, `control_screen`, `tex_snail_shell`, `tex_feather`, `tex_rice_blade`.
* **VFX 2D:** `speed_lines`, `rage_bolts`, `sparkle_star`, `binocular_mask`, `badge`.
* **Subtitle:** Montserrat ExtraBold putih `#FFFFFF`, `72px`, outline hitam `7.5px`, **Sentence case**, 1–3 kata, `MarginV=550`.
