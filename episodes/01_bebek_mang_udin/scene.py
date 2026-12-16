"""
Episode 01 (v6 — Total Fix Blocking, Kamera, Terrain, Pencahayaan, & Integrasi HF/Sculta):
"40 Bebek Sawah Mang Udin" — 50,8 detik (1.524 frame @ 30fps, 18 Shot).
"""
import os
import sys
import json
import math
import argparse
import bpy
from mathutils import Vector

EPISODE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(EPISODE_DIR))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from blender_engine.config import (
    clear_scene,
    configure_render_engine,
    setup_compositor,
    render_frame_range_with_progress,
    render_preview_contact_sheet,
)
from blender_engine.materials_pbr import (
    make_paddy_water_pbr,
    make_foliage_pbr,
    make_bamboo_pbr,
    make_soil_strata_pbr,
    make_wet_surface_pbr,
    make_metal_pbr,
    make_emissive_practical,
    make_stylized_pbr,
    make_image_sign_material,
)
from blender_engine.lighting_presets import apply_lighting_preset
from blender_engine.world_helpers import add_stylized_clouds, add_horizon_landscape
from blender_engine.ink_outline import mark_no_outline
from blender_engine.character_card_blender import (
    create_character_card,
    animate_character_cards_and_motion,
    export_camera_yaw_manifest,
    update_character_card_textures_for_frame,
)
from blender_engine.camera_director import create_camera_rig, animate_shots
from blender_engine.vfx_and_subtitles import generate_ass_subtitles, group_words_for_captions
from blender_engine.asset_loader import (
    GLBAssetLibrary,
    load_pbr_or_fallback,
    load_hdri_environment,
    resolve_episode_paths,
    resolve_texture_slot_dir,
    resolve_image_file,
    resolve_hdri_file,
    resolve_model_file,
)

FPS = 30
START_FRAME = 1
END_FRAME = 1524

SHOTS = [
    {
        "id": "shot_01_hook_pematang",
        "start_frame": 1,
        "end_frame": 58,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 22,
            "lens_to": 26,
            "roll_deg": -6.0,
            "roll_deg_to": -2.5,
            "movement": "dolly_in",
            "from": (-0.6, -5.2, 1.55),
            "to": (-0.7, -4.3, 1.48),
            "look_at": (-1.35, -0.9, 1.15),
        },
    },
    {
        "id": "shot_02_coop_release",
        "start_frame": 59,
        "end_frame": 128,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 22,
            "roll_deg": 4.5,
            "roll_deg_to": 1.5,
            "movement": "truck_parallax",
            "from": (-2.0, -3.6, 1.15),
            "to": (0.4, -3.4, 1.10),
            "arc_offset": (0.0, -0.35, 0.05),
            "look_at": (-2.0, -0.2, 0.65),
        },
    },
    {
        "id": "shot_03_ducks_rush_water",
        "start_frame": 129,
        "end_frame": 192,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 22,
            "lens_to": 26,
            "roll_deg": -5.5,
            "roll_deg_to": -2.0,
            "movement": "dolly_in",
            "from": (2.6, -0.2, 0.72),
            "to": (1.8, 0.7, 0.65),
            "look_at": (-0.3, 2.8, 0.32),
        },
    },
    {
        "id": "shot_04_overhead_paddy",
        "start_frame": 193,
        "end_frame": 260,
        "mode": "ESTABLISHING_DIORAMA",
        "billboard_mode": "tilt_clamp",
        "billboard_max_pitch": 42.0,
        "camera": {
            "type": "PERSP",
            "lens": 24,
            "roll_deg": 0.0,
            "roll_deg_to": 4.0,
            "up_vec": (0.0, 1.0, 0.0),
            "movement": "crane_out",
            "from": (0.2, 3.0, 6.2),
            "to": (0.2, 3.0, 8.6),
            "look_at": (0.2, 3.0, 0.0),
        },
    },
    {
        "id": "shot_05_neighbors_panic",
        "start_frame": 261,
        "end_frame": 322,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 34,
            "lens_to": 40,
            "roll_deg": 7.0,
            "roll_deg_to": 4.0,
            "movement": "dolly_in",
            "from": (2.1, -4.4, 1.38),
            "to": (2.3, -3.6, 1.40),
            "look_at": (2.85, -1.35, 1.25),
        },
    },
    {
        "id": "shot_06_mang_udin_calm_zoom",
        "start_frame": 323,
        "end_frame": 380,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 28,
            "lens_to": 54,
            "roll_deg": 0.0,
            "roll_deg_to": -7.5,
            "movement": "crash_zoom",
            "zoom_duration": 0.24,
            "from": (-0.65, -3.7, 1.35),
            "to": (-0.80, -2.9, 1.38),
            "look_at": (-0.95, -1.15, 1.28),
        },
    },
    {
        "id": "shot_07_pesticide_rocket_gag",
        "start_frame": 381,
        "end_frame": 444,
        "mode": "VISUAL_METAPHOR_GAG",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 28,
            "lens_to": 34,
            "roll_deg": -8.0,
            "roll_deg_to": -4.0,
            "movement": "dolly_in",
            "from": (26.0, -4.6, 1.15),
            "to": (26.0, -3.9, 1.65),
            "look_at": (26.0, 0.0, 0.90),
            "look_at_to": (26.0, 0.0, 1.85),
            "shake": {"start_frame": 384, "end_frame": 416, "intensity": 0.05},
        },
    },
    {
        "id": "shot_08_rice_intact_macro",
        "start_frame": 445,
        "end_frame": 500,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "transition_in": {"type": "ghost_dissolve", "duration_frames": 8, "max_opacity": 0.55},
        "camera": {
            "type": "PERSP",
            "lens": 45,
            "roll_deg": -2.5,
            "roll_deg_to": 1.5,
            "movement": "dolly_in",
            "from": (0.85, 1.05, 0.52),
            "to": (0.65, 1.35, 0.48),
            "look_at": (0.0, 2.20, 0.34),
            "dof": {"focus_distance": 1.35, "fstop": 2.8},
        },
    },
    {
        "id": "shot_09_duck_aisle_parallax",
        "start_frame": 501,
        "end_frame": 610,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 24,
            "roll_deg": 3.5,
            "roll_deg_to": -3.5,
            "movement": "truck_parallax",
            "from": (-1.8, 0.5, 0.72),
            "to": (2.2, 0.8, 0.68),
            "arc_offset": (0.0, -0.25, 0.05),
            "look_at": (0.2, 3.4, 0.30),
        },
    },
    {
        "id": "shot_10_beak_passes_leaf",
        "start_frame": 611,
        "end_frame": 672,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 52,
            "roll_deg": 2.0,
            "movement": "dolly_in",
            "from": (0.72, 1.15, 0.50),
            "to": (0.58, 1.38, 0.48),
            "look_at": (-0.18, 2.20, 0.36),
            "dof": {"focus_distance": 1.25, "fstop": 2.8},
        },
    },
    {
        "id": "shot_11_sharp_leaf_mechanism",
        "start_frame": 673,
        "end_frame": 788,
        "mode": "MECHANISM_INTERNAL",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 68,
            "lens_to": 78,
            "roll_deg": 4.5,
            "roll_deg_to": 1.5,
            "movement": "dolly_in",
            "from": (0.65, 1.32, 0.54),
            "to": (0.52, 1.50, 0.50),
            "look_at": (-0.05, 2.20, 0.38),
            "dof": {"focus_distance": 1.05, "focus_distance_to": 0.90, "fstop": 3.2, "rack_start": 0.1, "rack_end": 0.8},
        },
    },
    {
        "id": "shot_12_snails_rack_focus",
        "start_frame": 789,
        "end_frame": 882,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 58,
            "roll_deg": -4.0,
            "movement": "dolly_in",
            "from": (0.78, 1.30, 0.34),
            "to": (0.62, 1.50, 0.30),
            "look_at": (0.0, 2.20, 0.15),
            "dof": {"focus_distance": 1.15, "focus_distance_to": 0.95, "fstop": 3.2, "rack_start": 0.15, "rack_end": 0.70},
        },
    },
    {
        "id": "shot_13_ducks_eat_pests",
        "start_frame": 883,
        "end_frame": 976,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 42,
            "lens_to": 50,
            "roll_deg": -6.0,
            "roll_deg_to": -2.5,
            "movement": "dolly_in",
            "from": (0.85, 1.05, 0.44),
            "to": (0.65, 1.32, 0.40),
            "look_at": (-0.15, 2.20, 0.22),
            "shake": {"start_frame": 896, "end_frame": 948, "intensity": 0.035},
        },
    },
    {
        "id": "shot_14_subsurface_feet_weeds",
        "start_frame": 977,
        "end_frame": 1094,
        "mode": "SUBSURFACE_CUTAWAY",
        "billboard_mode": "upright",
        "camera": {
            "type": "ORTHO",
            "ortho_scale": 3.2,
            "ortho_scale_to": 2.7,
            "roll_deg": 0.0,
            "movement": "dolly_in",
            "from": (-26.0, -4.5, -0.10),
            "to": (-26.0, -4.5, -0.18),
            "look_at": (-26.0, 0.0, -0.10),
            "look_at_to": (-26.0, 0.0, -0.18),
        },
    },
    {
        "id": "shot_15_subsurface_oxygen_roots",
        "start_frame": 1095,
        "end_frame": 1168,
        "mode": "SUBSURFACE_CUTAWAY",
        "billboard_mode": "upright",
        "camera": {
            "type": "ORTHO",
            "ortho_scale": 2.7,
            "ortho_scale_to": 2.1,
            "roll_deg": 0.0,
            "movement": "dolly_in",
            "from": (-26.0, -4.5, -0.22),
            "to": (-26.0, -4.5, -0.38),
            "look_at": (-26.0, 0.0, -0.22),
            "look_at_to": (-26.0, 0.0, -0.38),
        },
    },
    {
        "id": "shot_16_natural_fertilizer_growth",
        "start_frame": 1169,
        "end_frame": 1294,
        "mode": "MECHANISM_INTERNAL",
        "billboard_mode": "upright",
        "transition_in": {"type": "ghost_dissolve", "duration_frames": 8, "max_opacity": 0.52},
        "camera": {
            "type": "ORTHO",
            "ortho_scale": 2.6,
            "ortho_scale_to": 3.4,
            "roll_deg": 0.0,
            "movement": "crane_out",
            "from": (-26.0, -4.5, -0.05),
            "to": (-26.0, -4.5, 0.35),
            "look_at": (-26.0, 0.0, -0.05),
            "look_at_to": (-26.0, 0.0, 0.35),
        },
    },
    {
        "id": "shot_17_neighbor_pesticide_debt",
        "start_frame": 1295,
        "end_frame": 1392,
        "mode": "STANDARD_SCENE",
        "billboard_mode": "upright",
        "camera": {
            "type": "PERSP",
            "lens": 28,
            "lens_to": 35,
            "roll_deg": 7.5,
            "roll_deg_to": 4.5,
            "movement": "dolly_in",
            "from": (26.3, -4.2, 1.38),
            "to": (26.1, -3.3, 1.35),
            "look_at": (26.1, -0.2, 1.05),
        },
    },
    {
        "id": "shot_18_sunset_fat_ducks_finale",
        "start_frame": 1393,
        "end_frame": 1524,
        "mode": "ESTABLISHING_DIORAMA",
        "billboard_mode": "upright",
        "transition_in": {"type": "ghost_dissolve", "duration_frames": 8, "max_opacity": 0.50},
        "camera": {
            "type": "PERSP",
            "lens": 24,
            "lens_to": 28,
            "roll_deg": -3.0,
            "roll_deg_to": 0.0,
            "movement": "crane_out",
            "from": (-0.6, -4.6, 1.35),
            "to": (-1.2, -6.4, 2.25),
            "look_at": (-1.4, -0.3, 1.05),
        },
    },
]

VFX_EVENTS = [
    {"type": "badge", "start_frame": 62, "end_frame": 126, "label": "PASUKAN MANG UDIN", "value": "40 EKOR BEBEK", "accent": "#FACC15"},
    {"type": "badge", "start_frame": 195, "end_frame": 258, "label": "TANAMAN PADI", "value": "USIA 2 MINGGU", "accent": "#4ADE80"},
    {"type": "speed_lines", "start_frame": 261, "end_frame": 318, "count": 42, "color": [255, 255, 255, 160]},
    {"type": "speed_lines", "start_frame": 323, "end_frame": 352, "count": 38, "color": [255, 240, 180, 155]},
    {"type": "speed_lines", "start_frame": 382, "end_frame": 442, "count": 46, "color": [255, 120, 120, 175]},
    {"type": "badge", "start_frame": 384, "end_frame": 442, "label": "HARGA PESTISIDA", "value": "TERUS MEROKET ↑", "accent": "#F87171"},
    {"type": "badge", "start_frame": 1096, "end_frame": 1166, "label": "AERASI LUMPUR", "value": "OKSIGEN -> AKAR", "accent": "#38BDF8"},
    {"type": "badge", "start_frame": 1174, "end_frame": 1290, "label": "HASIL ALAMI", "value": "PUPUK GRATIS", "accent": "#A3E635"},
    {"type": "badge", "start_frame": 1410, "end_frame": 1515, "label": "PULANG SORE", "value": "40 BEBEK GEMUK", "accent": "#FBBF24"},
]


def _set_smooth(obj):
    if obj and obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def _add_mesh_primitive(kind, name, loc, scale, mat, rot=(0.0, 0.0, 0.0), smooth=True):
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1.0, location=loc)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.5, radius2=0.0, depth=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if smooth and kind != "cube":
        _set_smooth(obj)
    return obj


def _create_smooth_duck(idx, mat_body, mat_wing, mat_beak, mat_eye):
    root = bpy.data.objects.new(f"Duck_{idx:02d}", None)
    bpy.context.collection.objects.link(root)

    body = _add_mesh_primitive("sphere", f"DuckBody_{idx:02d}", (0.0, 0.0, 0.22), (0.28, 0.44, 0.23), mat_body)
    body.parent = root

    for sx in (-0.13, 0.13):
        wing = _add_mesh_primitive("sphere", f"DuckWing_{idx:02d}_{sx}", (sx, -0.02, 0.23), (0.08, 0.30, 0.15), mat_wing, (0.0, math.radians(-12 if sx > 0 else 12), 0.0))
        wing.parent = root

    tail = _add_mesh_primitive("cone", f"DuckTail_{idx:02d}", (0.0, -0.23, 0.27), (0.12, 0.10, 0.16), mat_body, (math.radians(-58), 0, 0))
    tail.parent = root

    neck = _add_mesh_primitive("cyl", f"DuckNeck_{idx:02d}", (0.0, 0.17, 0.36), (0.10, 0.10, 0.22), mat_body, (math.radians(16), 0, 0))
    neck.parent = root

    head = _add_mesh_primitive("sphere", f"DuckHead_{idx:02d}", (0.0, 0.21, 0.47), (0.16, 0.18, 0.15), mat_body)
    head.parent = root

    beak = _add_mesh_primitive("sphere", f"DuckBeak_{idx:02d}", (0.0, 0.32, 0.44), (0.11, 0.16, 0.045), mat_beak)
    beak.parent = root

    for sx in (-0.055, 0.055):
        eye = _add_mesh_primitive("sphere", f"DuckEye_{idx:02d}_{sx}", (sx, 0.26, 0.50), (0.032, 0.032, 0.032), mat_eye)
        eye.parent = root
        leg = _add_mesh_primitive("cyl", f"DuckLeg_{idx:02d}_{sx}", (sx, 0.0, 0.08), (0.025, 0.025, 0.14), mat_beak)
        leg.parent = root
        foot = _add_mesh_primitive("cone", f"DuckFoot_{idx:02d}_{sx}", (sx, 0.04, 0.015), (0.09, 0.03, 0.11), mat_beak, (math.radians(-90), 0, 0))
        foot.parent = root

    return root, body


def _create_rice_clump(name, loc, mat_leaf, blades=7, height=0.45):
    clump = bpy.data.objects.new(name, None)
    clump.location = loc
    bpy.context.collection.objects.link(clump)
    for b in range(blades):
        ang = (b / float(blades)) * math.tau + (loc[0] * 1.7 + loc[1] * 2.3)
        tilt = 0.24 + (b % 3) * 0.11
        blade = _add_mesh_primitive(
            "cone",
            f"{name}_b{b}",
            (math.cos(ang) * 0.035, math.sin(ang) * 0.035, height * 0.5),
            (0.028, 0.008, height),
            mat_leaf,
            (math.sin(ang) * tilt, -math.cos(ang) * tilt, ang),
        )
        blade.parent = clump
    return clump


def build_paddy_world(scene, lights):
    ep_paths = resolve_episode_paths(EPISODE_DIR)

    hdri_nodes = None
    hpath = resolve_hdri_file(ep_paths, ("morning.hdr", "sky.hdr", "morning.exr", "sky.exr"))
    if hpath:
        hdri_nodes = load_hdri_environment(scene, hpath, strength=0.55, rotation_deg=45.0)

    glb_lib = GLBAssetLibrary(ep_paths["custom_models"])
    for slot_key, th in [
        ("duck", 0.50),
        ("rice_clump", 0.48),
        ("snail", 0.08),
        ("pesticide_jug", 1.05),
        ("bamboo_coop", 1.65),
    ]:
        mpath = resolve_model_file(ep_paths, slot_key)
        if mpath:
            glb_lib.register(slot_key, mpath, target_height=th, ground_to_z=True, center_xy=True)

    mat_water = make_paddy_water_pbr("Mat_Paddy_Water", water_color=(0.04, 0.065, 0.038, 1.0), roughness=0.03, ripple_scale=18.0, ripple_strength=0.05)
    mat_mud = load_pbr_or_fallback(
        resolve_texture_slot_dir(ep_paths, "mud"),
        lambda: make_wet_surface_pbr("Mat_Bund_Mud", dry_color=(0.18, 0.14, 0.09, 1.0), wet_color=(0.07, 0.05, 0.03, 1.0)),
        name="Mat_Bund_Mud_Ext",
        uv_scale=(0.35, 0.35, 0.35),
        mapping_mode="BOX",
        coat_weight=0.22,
    )
    mat_grass = load_pbr_or_fallback(
        resolve_texture_slot_dir(ep_paths, "grass"),
        lambda: make_foliage_pbr("Mat_Bund_Grass", base_color=(0.11, 0.28, 0.06, 1.0), tip_color=(0.22, 0.42, 0.09, 1.0), roughness=0.68),
        name="Mat_Bund_Grass_Ext",
        uv_scale=(0.45, 0.45, 0.45),
        mapping_mode="BOX",
    )
    mat_hill = make_foliage_pbr("Mat_Distant_Hills", base_color=(0.09, 0.22, 0.08, 1.0), tip_color=(0.15, 0.30, 0.11, 1.0), roughness=0.85, bump_strength=0.12)
    mat_rice = load_pbr_or_fallback(
        resolve_texture_slot_dir(ep_paths, "rice_leaf"),
        lambda: make_foliage_pbr("Mat_Rice_Young", base_color=(0.16, 0.50, 0.09, 1.0), tip_color=(0.38, 0.72, 0.14, 1.0), roughness=0.34),
        name="Mat_Rice_Young_Ext",
        uv_scale=(2.0, 2.0, 2.0),
        mapping_mode="BOX",
    )
    mat_bamboo = load_pbr_or_fallback(
        resolve_texture_slot_dir(ep_paths, "bamboo"),
        lambda: make_bamboo_pbr("Mat_Bamboo"),
        name="Mat_Bamboo_Ext",
        uv_scale=(1.2, 1.2, 1.2),
        mapping_mode="BOX",
    )
    mat_strata = load_pbr_or_fallback(
        resolve_texture_slot_dir(ep_paths, "soil_strata"),
        lambda: make_soil_strata_pbr("Mat_Soil_Strata"),
        name="Mat_Soil_Strata_Ext",
        uv_scale=(0.55, 0.55, 0.55),
        mapping_mode="BOX",
    )

    p_duck_tex = resolve_image_file(ep_paths, "tex_duck_feather.png")
    p_snail_tex = resolve_image_file(ep_paths, "tex_keong_mas.png")
    p_leaf_tex = resolve_image_file(ep_paths, "tex_rice_blade.png")
    p_sign_kandang = resolve_image_file(ep_paths, "sign_kandang_mang_udin.png")
    p_label_obat = resolve_image_file(ep_paths, "label_obat_hama.png")
    p_sign_utang = resolve_image_file(ep_paths, "sign_bon_utang.png")
    p_sign_padi = resolve_image_file(ep_paths, "sign_padi_2_minggu.png")

    if p_leaf_tex and not resolve_texture_slot_dir(ep_paths, "rice_leaf"):
        mat_rice = make_image_sign_material("Mat_Rice_Blade_Tex", p_leaf_tex, roughness=0.34)

    mat_duck_w = make_image_sign_material("Mat_Duck_White_Tex", p_duck_tex, roughness=0.58) if p_duck_tex else make_stylized_pbr("Mat_Duck_White", (0.92, 0.89, 0.82, 1.0), roughness=0.55)
    mat_duck_b = make_stylized_pbr("Mat_Duck_Brown", (0.48, 0.32, 0.18, 1.0), roughness=0.58)
    mat_duck_wing = make_stylized_pbr("Mat_Duck_Wing", (0.82, 0.78, 0.68, 1.0), roughness=0.60)
    mat_beak = make_stylized_pbr("Mat_Duck_Beak", (0.94, 0.46, 0.05, 1.0), roughness=0.32, coat=0.25)
    mat_eye = make_stylized_pbr("Mat_Duck_Eye", (0.02, 0.02, 0.03, 1.0), roughness=0.08, coat=0.8)

    mat_snail = make_image_sign_material("Mat_Keong_Mas_Tex", p_snail_tex, roughness=0.22) if p_snail_tex else make_stylized_pbr("Mat_Keong_Mas", (0.92, 0.60, 0.06, 1.0), roughness=0.22, coat=0.55)
    mat_wereng = make_stylized_pbr("Mat_Wereng", (0.14, 0.08, 0.04, 1.0), roughness=0.35)
    mat_weed = make_foliage_pbr("Mat_Gulma_Liar", base_color=(0.10, 0.24, 0.05, 1.0), tip_color=(0.18, 0.32, 0.07, 1.0))
    mat_root = make_stylized_pbr("Mat_Rice_Root", (0.84, 0.76, 0.56, 1.0), roughness=0.72)

    mat_o2 = make_emissive_practical("Mat_O2_Bubble", (0.28, 0.88, 1.0, 1.0), strength=5.0)
    mat_fert = make_emissive_practical("Mat_Fertilizer_Glow", (0.52, 0.92, 0.22, 1.0), strength=4.2)
    mat_red_jug = make_stylized_pbr("Mat_Pesticide_Red", (0.76, 0.08, 0.10, 1.0), roughness=0.28, coat=0.35)
    mat_arrow_glow = make_emissive_practical("Mat_Price_Arrow", (1.0, 0.12, 0.08, 1.0), strength=6.5)
    mat_metal = make_metal_pbr("Mat_Cap_Metal", (0.72, 0.74, 0.76, 1.0))

    # STAGE A: DUNIA SAWAH PAINTERLY LUAS 120m x 120m + HORIZON BUKIT, POHON, & AWAN STYLIZED
    water_vast = _add_mesh_primitive("cube", "Paddy_Water_Vast", (0.0, 28.0, 0.02), (120.0, 110.0, 0.06), mat_water, smooth=False)
    mark_no_outline(water_vast)
    mud_vast = _add_mesh_primitive("cube", "Paddy_Mud_Vast", (0.0, 28.0, -0.45), (130.0, 125.0, 0.86), mat_mud, smooth=False)
    mark_no_outline(mud_vast)
    _add_mesh_primitive("cube", "Pematang_Main", (0.0, -1.45, 0.05), (120.0, 2.7, 0.36), mat_mud, smooth=False)
    _add_mesh_primitive("cube", "Pematang_Grass_Strip", (0.0, -1.45, 0.24), (120.0, 2.3, 0.04), mat_grass, smooth=False)
    _add_mesh_primitive("cube", "Pematang_Mid", (0.0, 10.5, 0.08), (120.0, 1.2, 0.36), mat_grass, smooth=False)
    _add_mesh_primitive("cube", "Pematang_Far", (0.0, 24.0, 0.12), (120.0, 1.6, 0.42), mat_grass, smooth=False)
    add_horizon_landscape(y_near=18.0, y_far=62.0)
    add_stylized_clouds(count=7, y_range=(36.0, 64.0), x_range=(-34.0, 34.0), z_range=(10.0, 20.0))

    # KANDANG BEBEK BAMBU di X = -4.5 .. -2.5 (bersih dari Mang Udin di X=-0.95)
    if glb_lib.has("bamboo_coop"):
        glb_lib.spawn("bamboo_coop", "Coop_GLB_Hero", location=(-3.5, -0.95, 0.25))
    else:
        for px, py in [(-4.4, -1.65), (-2.6, -1.65), (-4.4, -0.25), (-2.6, -0.25)]:
            _add_mesh_primitive("cyl", f"Coop_Post_{px}_{py}", (px, py, 0.88), (0.10, 0.10, 1.30), mat_bamboo)
        _add_mesh_primitive("cube", "Coop_Roof", (-3.5, -0.95, 1.62), (2.2, 1.85, 0.11), mat_bamboo, (0.0, math.radians(-8), 0.0), smooth=False)
        _add_mesh_primitive("cube", "Coop_Wall_Back", (-4.4, -0.95, 0.80), (0.09, 1.48, 1.05), mat_bamboo, smooth=False)

    if p_sign_kandang:
        mat_sk = make_image_sign_material("Mat_Sign_Kandang", p_sign_kandang, roughness=0.62)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-3.45, -1.86, 1.72), rotation=(math.radians(90), 0.0, 0.0))
        sp = bpy.context.active_object
        sp.name = "Sign_Kandang_Mang_Udin"
        sp.scale = (1.65, 0.82, 1.0)
        sp.data.materials.append(mat_sk)

    if p_sign_padi:
        mat_sp = make_image_sign_material("Mat_Sign_Padi", p_sign_padi, roughness=0.65)
        _add_mesh_primitive("cyl", "Sign_Padi_Post", (0.95, -0.35, 0.52), (0.05, 0.05, 0.72), mat_bamboo)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.95, -0.40, 0.90), rotation=(math.radians(90), 0.0, math.radians(-14)))
        sb = bpy.context.active_object
        sb.name = "Sign_Padi_2_Minggu"
        sb.scale = (0.95, 0.48, 1.0)
        sb.data.materials.append(mat_sp)

    gate_pivot = bpy.data.objects.new("Coop_Gate_Pivot", None)
    gate_pivot.location = (-2.6, -1.65, 0.75)
    bpy.context.collection.objects.link(gate_pivot)
    gate_panel = _add_mesh_primitive("cube", "Coop_Gate_Panel", (0.0, 0.70, 0.0), (0.07, 1.40, 0.96), mat_bamboo, smooth=False)
    gate_panel.parent = gate_pivot
    gate_pivot.rotation_euler = (0.0, 0.0, 0.0)
    gate_pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    gate_pivot.keyframe_insert(data_path="rotation_euler", frame=56)
    gate_pivot.rotation_euler = (0.0, 0.0, math.radians(-115))
    gate_pivot.keyframe_insert(data_path="rotation_euler", frame=78)
    gate_pivot.keyframe_insert(data_path="rotation_euler", frame=END_FRAME)

    for row in range(8):
        for col in range(8):
            rx = -3.6 + col * 0.90
            ry = 0.50 + row * 0.85
            if math.hypot(rx - 0.0, ry - 2.20) < 0.55:
                continue
            if glb_lib.has("rice_clump"):
                clump, _ = glb_lib.spawn("rice_clump", f"Rice_{row}_{col}", location=(rx, ry, 0.02), rotation_deg=(0, 0, (row * 47 + col * 29) % 360))
            else:
                clump = _create_rice_clump(f"Rice_{row}_{col}", (rx, ry, 0.02), mat_rice, blades=7, height=0.45)
            clump.scale = (1.0, 1.0, 1.0)
            clump.keyframe_insert(data_path="scale", frame=1)
            clump.keyframe_insert(data_path="scale", frame=1180)
            clump.scale = (1.18, 1.18, 1.55)
            clump.keyframe_insert(data_path="scale", frame=1395)

    if glb_lib.has("rice_clump"):
        glb_lib.spawn("rice_clump", "Rice_Hero_Center", location=(0.0, 2.20, 0.02))
    else:
        _create_rice_clump("Rice_Hero_Center", (0.0, 2.20, 0.02), mat_rice, blades=9, height=0.52)

    for si, (sx, sy, sz) in enumerate([(0.08, 2.10, 0.10), (-0.06, 2.12, 0.08), (0.04, 2.06, 0.06), (0.12, 2.16, 0.13)]):
        if glb_lib.has("snail"):
            sn, _ = glb_lib.spawn("snail", f"KeongMas_{si}", location=(sx, sy, sz), rotation_deg=(0, 0, si * 75))
            base_s = (1.0, 1.0, 1.0)
        else:
            sn = _add_mesh_primitive("sphere", f"KeongMas_{si}", (sx, sy, sz), (0.075, 0.065, 0.065), mat_snail)
            base_s = (0.075, 0.065, 0.065)
        sn.scale = base_s
        sn.keyframe_insert(data_path="scale", frame=890 + si * 10)
        sn.scale = (0.001, 0.001, 0.001)
        sn.keyframe_insert(data_path="scale", frame=896 + si * 10)

    for wi, (wx, wy, wz) in enumerate([(-0.02, 2.11, 0.16), (0.05, 2.13, 0.19), (0.01, 2.08, 0.12)]):
        wr = _add_mesh_primitive("sphere", f"Wereng_{wi}", (wx, wy, wz), (0.032, 0.048, 0.026), mat_wereng)
        wr.scale = (0.032, 0.048, 0.026)
        wr.keyframe_insert(data_path="scale", frame=915 + wi * 9)
        wr.scale = (0.001, 0.001, 0.001)
        wr.keyframe_insert(data_path="scale", frame=921 + wi * 9)

    use_duck_glb = glb_lib.has("duck")
    for d in range(40):
        if use_duck_glb:
            duck_root, duck_body = glb_lib.spawn("duck", f"Duck_{d:02d}")
            duck_base_scale = duck_body.scale.copy()
        else:
            mat_d = mat_duck_w if d % 3 != 0 else mat_duck_b
            duck_root, duck_body = _create_smooth_duck(d, mat_d, mat_duck_wing, mat_beak, mat_eye)
            duck_base_scale = Vector((0.28, 0.44, 0.23))

        coop_x = -4.1 + (d % 5) * 0.28
        coop_y = -1.45 + (d // 5) * 0.14
        lane_x = -3.15 + (d % 6) * 1.15
        lane_y = 2.85 + (d // 6) * 0.90
        if d == 0:
            lane_x, lane_y = -0.48, 2.18

        duck_root.location = (coop_x, coop_y, 0.25)
        duck_root.rotation_euler = (0.0, 0.0, math.radians(-85))
        duck_root.keyframe_insert(data_path="location", frame=1)
        duck_root.keyframe_insert(data_path="location", frame=58 + (d % 12))
        duck_root.keyframe_insert(data_path="rotation_euler", frame=58)

        duck_root.location = (lane_x, lane_y, 0.02)
        duck_root.rotation_euler = (0.0, 0.0, math.radians(-88 if d == 0 else (((d * 47) % 90) - 45)))
        duck_root.keyframe_insert(data_path="location", frame=135 + (d % 20) * 2)
        duck_root.keyframe_insert(data_path="rotation_euler", frame=145)

        for kf in range(460, 790, 45):
            if d == 0:
                duck_root.location = (-0.44 if kf < 720 else -0.58, 2.18, 0.02)
                duck_root.rotation_euler = (0.0, 0.0, math.radians(-88 if kf < 720 else -65))
            else:
                shift_y = math.sin((kf * 0.03) + d) * 0.65
                duck_root.location = (lane_x, max(2.85, lane_y + shift_y), 0.02)
                duck_root.rotation_euler = (0.0, 0.0, math.radians(math.sin(kf * 0.4 + d) * 14))
            duck_root.keyframe_insert(data_path="location", frame=kf)
            duck_root.keyframe_insert(data_path="rotation_euler", frame=kf)

        if d == 0:
            for pf in (892, 906, 922, 940, 960):
                lunge = (pf % 28 == 0)
                duck_root.location = (-0.28 if lunge else -0.46, 2.15, 0.02)
                duck_root.rotation_euler = (math.radians(22 if lunge else 0), 0.0, math.radians(-88))
                duck_root.keyframe_insert(data_path="location", frame=pf)
                duck_root.keyframe_insert(data_path="rotation_euler", frame=pf)

        duck_body.scale = duck_base_scale
        duck_body.keyframe_insert(data_path="scale", frame=1)
        duck_body.keyframe_insert(data_path="scale", frame=1380)
        duck_body.scale = (duck_base_scale.x * 1.48, duck_base_scale.y * 1.28, duck_base_scale.z * 1.42)
        duck_body.keyframe_insert(data_path="scale", frame=1400)

        duck_root.location = (lane_x * 0.45 - 1.2, max(0.3, lane_y * 0.35), 0.06)
        duck_root.rotation_euler = (0.0, 0.0, math.radians(125))
        duck_root.keyframe_insert(data_path="location", frame=1395)
        duck_root.keyframe_insert(data_path="rotation_euler", frame=1395)

        duck_root.location = (coop_x + 0.5, coop_y + 0.25, 0.25)
        duck_root.keyframe_insert(data_path="location", frame=1520)

    # STAGE B (X = +26.0): HARGA OBAT HAMA MEROKET & PETANI UTANG
    _add_mesh_primitive("cube", "StageB_Ground", (26.0, 0.0, -0.15), (18.0, 18.0, 0.30), mat_mud, smooth=False)

    rocket_group = bpy.data.objects.new("Pesticide_Rocket_Group", None)
    rocket_group.location = (26.0, 0.0, 0.0)
    bpy.context.collection.objects.link(rocket_group)

    if glb_lib.has("pesticide_jug"):
        jug, _ = glb_lib.spawn("pesticide_jug", "Pesticide_Jug_Hero", location=(0.0, 0.0, 0.05))
        jug.parent = rocket_group
    else:
        jug = _add_mesh_primitive("cube", "Pesticide_Jug_Hero", (0.0, 0.0, 0.56), (0.72, 0.48, 1.02), mat_red_jug, smooth=False)
        jug.parent = rocket_group
        cap = _add_mesh_primitive("cyl", "Pesticide_Cap_Hero", (0.0, 0.0, 1.12), (0.22, 0.22, 0.16), mat_metal)
        cap.parent = rocket_group

    if p_label_obat:
        mat_lbl = make_image_sign_material("Mat_Label_Obat_Hama", p_label_obat, roughness=0.42)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.25, 0.58), rotation=(math.radians(90), 0.0, 0.0))
        lp_obj = bpy.context.active_object
        lp_obj.name = "Label_Obat_Hama_Front"
        lp_obj.scale = (0.62, 0.68, 1.0)
        lp_obj.data.materials.append(mat_lbl)
        lp_obj.parent = rocket_group

    if p_sign_utang:
        mat_bu = make_image_sign_material("Mat_Sign_Bon_Utang", p_sign_utang, roughness=0.72)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(27.15, -0.25, 1.05), rotation=(math.radians(90), 0.0, math.radians(-16)))
        bu_obj = bpy.context.active_object
        bu_obj.name = "Sign_Bon_Utang"
        bu_obj.scale = (1.20, 0.90, 1.0)
        bu_obj.data.materials.append(mat_bu)

    arrow_shaft = _add_mesh_primitive("cube", "Price_Arrow_Shaft", (0.0, 0.42, 0.72), (0.24, 0.12, 1.45), mat_arrow_glow, smooth=False)
    arrow_shaft.parent = rocket_group
    arrow_head = _add_mesh_primitive("cone", "Price_Arrow_Head", (0.0, 0.42, 1.65), (0.66, 0.22, 0.56), mat_arrow_glow)
    arrow_head.parent = rocket_group

    rocket_group.location = (26.0, 0.0, 0.0)
    rocket_group.keyframe_insert(data_path="location", frame=380)
    rocket_group.location = (26.0, 0.0, 0.95)
    rocket_group.keyframe_insert(data_path="location", frame=442)
    rocket_group.location = (26.0, 0.0, 0.0)
    rocket_group.keyframe_insert(data_path="location", frame=1295)

    for jx, jy in [(24.8, 0.35), (25.2, -0.45), (26.9, 0.30), (27.3, -0.35)]:
        if glb_lib.has("pesticide_jug"):
            glb_lib.spawn("pesticide_jug", f"Empty_Jug_{jx}", location=(jx, jy, 0.0), rotation_deg=(0, 0, jx * 40), scale=0.55)
        else:
            _add_mesh_primitive("cube", f"Empty_Jug_{jx}", (jx, jy, 0.28), (0.36, 0.24, 0.52), mat_red_jug, (0, 0, jx), smooth=False)

    # STAGE C (X = -26.0): SUBSURFACE CUTAWAY
    _add_mesh_primitive("cube", "Cutaway_Soil_Block", (-26.0, 0.45, -0.65), (6.0, 1.2, 1.30), mat_strata, smooth=False)
    _add_mesh_primitive("cube", "Cutaway_Water_Slice", (-26.0, 0.45, 0.14), (6.0, 1.18, 0.28), mat_water, smooth=False)

    if glb_lib.has("rice_clump"):
        cut_rice, _ = glb_lib.spawn("rice_clump", "Cutaway_Rice_Hero", location=(-26.0, 0.0, 0.02), scale=1.35)
    else:
        cut_rice = _create_rice_clump("Cutaway_Rice_Hero", (-26.0, 0.0, 0.02), mat_rice, blades=9, height=0.62)
    cut_rice.scale = (1.0, 1.0, 1.0)
    cut_rice.keyframe_insert(data_path="scale", frame=977)
    cut_rice.keyframe_insert(data_path="scale", frame=1185)
    cut_rice.scale = (1.25, 1.25, 1.75)
    cut_rice.keyframe_insert(data_path="scale", frame=1290)

    for ri in range(10):
        ang = (ri - 4.5) * 0.20
        _add_mesh_primitive("cone", f"Rice_Root_{ri}", (-26.0 + math.sin(ang) * 0.24, -0.14, -0.26 - (ri % 3) * 0.08), (0.036, 0.036, 0.52), mat_root, (math.radians(180), ang, 0.0))

    for fi, fx in enumerate((-26.55, -25.45)):
        foot = _add_mesh_primitive("cone", f"Paddle_Foot_{fi}", (fx, -0.16, 0.05), (0.30, 0.08, 0.26), mat_beak, (math.radians(-70), 0, 0))
        for kf in range(977, 1096, 8):
            osc = math.sin(kf * 0.45 + fi * math.pi)
            foot.location = (fx + osc * 0.14, -0.16, 0.02 + abs(osc) * 0.12)
            foot.rotation_euler = (math.radians(-70), osc * 0.45, 0.0)
            foot.keyframe_insert(data_path="location", frame=kf)
            foot.keyframe_insert(data_path="rotation_euler", frame=kf)

    for gi, gx in enumerate((-26.75, -26.35, -25.65, -25.25)):
        weed = _create_rice_clump(f"Weed_{gi}", (gx, -0.16, -0.08), mat_weed, blades=5, height=0.28)
        weed.location = (gx, -0.16, -0.08)
        weed.keyframe_insert(data_path="location", frame=980 + gi * 12)
        weed.location = (gx + (0.25 if gi % 2 else -0.25), -0.16, 0.48)
        weed.rotation_euler = (0.0, math.radians(140), 0.0)
        weed.keyframe_insert(data_path="location", frame=1055 + gi * 8)
        weed.keyframe_insert(data_path="rotation_euler", frame=1055 + gi * 8)

    for bi in range(18):
        bx = -26.7 + (bi % 9) * 0.18
        bub = _add_mesh_primitive("sphere", f"O2_Bubble_{bi:02d}", (bx, -0.18, 0.22), (0.055, 0.055, 0.055), mat_o2)
        bub.keyframe_insert(data_path="location", frame=1095)
        bub.location = (-26.0 + ((bi % 5) - 2) * 0.16, -0.18, -0.15 - (bi % 4) * 0.14)
        bub.keyframe_insert(data_path="location", frame=1165)

    for fi in range(16):
        fx = -26.65 + (fi % 8) * 0.19
        drop = _add_mesh_primitive("sphere", f"Fertilizer_Part_{fi:02d}", (fx, -0.18, 0.55), (0.065, 0.065, 0.065), mat_fert)
        drop.keyframe_insert(data_path="location", frame=1169)
        drop.location = (-26.0 + ((fi % 5) - 2) * 0.20, -0.18, -0.18)
        drop.keyframe_insert(data_path="location", frame=1260)

    # TRANSISI CAHAYA PAGI -> GOLDEN SUNSET NYATA PADA SHOT 18
    sun = lights.get("sun")
    if sun is not None:
        sun.data.color = (1.0, 0.93, 0.80)
        sun.data.energy = 3.4
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(42))
        sun.data.keyframe_insert(data_path="color", frame=1)
        sun.data.keyframe_insert(data_path="color", frame=1385)
        sun.keyframe_insert(data_path="rotation_euler", frame=1385)

        sun.data.color = (1.0, 0.48, 0.16)
        sun.data.energy = 3.9
        sun.rotation_euler = (math.radians(82), 0.0, math.radians(135))
        sun.data.keyframe_insert(data_path="color", frame=1393)
        sun.keyframe_insert(data_path="rotation_euler", frame=1393)

    sky_mix = lights.get("sky_mix")
    if sky_mix is not None and hdri_nodes is None:
        fac = sky_mix.inputs["Factor"]
        fac.default_value = 0.0
        fac.keyframe_insert(data_path="default_value", frame=1)
        fac.keyframe_insert(data_path="default_value", frame=1385)
        fac.default_value = 1.0
        fac.keyframe_insert(data_path="default_value", frame=1393)

    if hdri_nodes is not None:
        tint_fac = hdri_nodes["tint"].inputs["Factor"]
        bg_str = hdri_nodes["bg"].inputs["Strength"]
        tint_fac.default_value = 0.0
        bg_str.default_value = 0.55
        tint_fac.keyframe_insert(data_path="default_value", frame=1)
        tint_fac.keyframe_insert(data_path="default_value", frame=1385)
        bg_str.keyframe_insert(data_path="default_value", frame=1385)
        tint_fac.default_value = 0.72
        bg_str.default_value = 0.42
        tint_fac.keyframe_insert(data_path="default_value", frame=1393)
        bg_str.keyframe_insert(data_path="default_value", frame=1393)


def build_scene(mode="manifest", engine="CYCLES", samples=28, start_frame=START_FRAME, end_frame=END_FRAME, frames_dir=None):
    clear_scene()
    scene = bpy.context.scene
    scene.frame_start = START_FRAME
    scene.frame_end = END_FRAME

    configure_render_engine(scene, engine=engine, width=1080, height=1920, fps=FPS, samples=samples, exposure=-0.20, enable_ink_outlines=True, ink_thickness=1.25)
    setup_compositor(scene, glare_threshold=1.35, glare_mix=-0.50, saturation=1.10, contrast=4.0)
    lights = apply_lighting_preset(scene, "paddy_morning")
    build_paddy_world(scene, lights)

    cam_rig = create_camera_rig("StoryCam")
    transitions = animate_shots(scene, cam_rig, SHOTS, fps=FPS)

    chars_dir = os.path.join(ROOT, "build", "chars")
    manifest_path = os.path.join(ROOT, "build", "yaw_manifest.json")

    mang_udin = create_character_card(
        "mang_udin",
        location=(-0.95, -1.15, 0.25),
        facing_rad=math.radians(15),
        scale_mult=1.02,
        chars_dir=chars_dir if mode in ("render", "preview") else None,
        total_frames=END_FRAME,
        ambient_lift=0.14,
    )
    neighbor_man = create_character_card(
        "neighbor_man",
        location=(2.45, -1.25, 0.25),
        facing_rad=math.radians(-42),
        scale_mult=1.0,
        chars_dir=chars_dir if mode in ("render", "preview") else None,
        total_frames=END_FRAME,
        ambient_lift=0.14,
    )
    neighbor_man["anchor"].location = (2.45, -1.25, 0.25)
    neighbor_man["anchor"].keyframe_insert(data_path="location", frame=1)
    neighbor_man["anchor"].keyframe_insert(data_path="location", frame=1290)
    neighbor_man["anchor"].location = (25.45, -0.40, 0.0)
    neighbor_man["anchor"].keyframe_insert(data_path="location", frame=1295)

    neighbor_woman = create_character_card(
        "neighbor_woman",
        location=(3.35, -1.55, 0.25),
        facing_rad=math.radians(-50),
        scale_mult=0.96,
        chars_dir=chars_dir if mode in ("render", "preview") else None,
        total_frames=END_FRAME,
        ambient_lift=0.14,
    )

    character_defs = [
        {
            "id": "mang_udin",
            "anchor": mang_udin["anchor"],
            "facing_rad": math.radians(15),
            "spec": {
                "id": "mang_udin",
                "who": "farmer",
                "wear": {"body": "#3d6b99", "hat": "straw", "towel": "#d9443a"},
                "startFace": "smile",
                "faces": [
                    {"word": 1, "face": "determined"},
                    {"word": 65, "face": "smile"},
                    {"word": 324, "face": "smug"},
                    {"word": 1393, "face": "proud"},
                ],
                "poses": [
                    {"at": 1, "value": "present"},
                    {"at": 62, "value": "point"},
                    {"at": 325, "value": "handsOnHips"},
                    {"at": 1400, "value": "celebrate"},
                    {"at": 1460, "value": "wave"},
                ],
                "energy": 1.05,
                "seed": 1.9,
            },
        },
        {
            "id": "neighbor_man",
            "anchor": neighbor_man["anchor"],
            "facing_rad": math.radians(-42),
            "spec": {
                "id": "neighbor_man",
                "who": "adult",
                "wear": {"body": "#8c5838", "hat": "cap", "hatColor": "#4a5a3a"},
                "startFace": "shocked",
                "faces": [
                    {"word": 1, "face": "shocked"},
                    {"word": 262, "face": "panic"},
                    {"word": 1295, "face": "crying"},
                ],
                "poses": [
                    {"at": 1, "value": "point"},
                    {"at": 264, "value": "armsUp"},
                    {"at": 1298, "value": "facepalm"},
                ],
                "talk": [[265, 340]],
                "energy": 1.2,
                "seed": 4.2,
            },
        },
        {
            "id": "neighbor_woman",
            "anchor": neighbor_woman["anchor"],
            "facing_rad": math.radians(-50),
            "spec": {
                "id": "neighbor_woman",
                "who": "ibuHijab",
                "startFace": "shocked",
                "faces": [
                    {"word": 1, "face": "shocked"},
                    {"word": 265, "face": "scared"},
                ],
                "poses": [
                    {"at": 1, "value": "shrug"},
                    {"at": 266, "value": "point"},
                ],
                "talk": [[275, 330]],
                "energy": 1.1,
                "seed": 7.4,
            },
        },
    ]

    if mode == "manifest":
        export_camera_yaw_manifest(scene, cam_rig, SHOTS, character_defs, START_FRAME, END_FRAME, manifest_path)
        words_path = os.path.join(EPISODE_DIR, "words.json")
        with open(words_path, "r", encoding="utf-8") as wf:
            captions = group_words_for_captions(json.load(wf), max_words=3, max_chars=20)
        ass_path = os.path.join(ROOT, "build", "subtitles.ass")
        generate_ass_subtitles(captions, ass_path)

        meta_path = os.path.join(ROOT, "build", "render_meta.json")
        with open(meta_path, "w", encoding="utf-8") as mf:
            json.dump(
                {
                    "fps": FPS,
                    "start_frame": START_FRAME,
                    "end_frame": END_FRAME,
                    "transitions": transitions,
                    "vfx_events": VFX_EVENTS,
                },
                mf,
                indent=2,
            )
        print(f"[bebek_mang_udin] Manifest OK ({END_FRAME} frames, {len(SHOTS)} shots, {len(captions)} captions)", flush=True)
    elif mode == "preview":
        cards = [mang_udin, neighbor_man, neighbor_woman]
        animate_character_cards_and_motion(scene, cam_rig, SHOTS, cards, chars_dir, START_FRAME, END_FRAME)
        out_dir = frames_dir or os.path.join(ROOT, "build", "preview")
        render_preview_contact_sheet(
            scene,
            SHOTS,
            out_dir,
            per_frame_callback=lambda f: update_character_card_textures_for_frame(cards, f),
            tile_w=360,
            tile_h=640,
            preview_samples=10,
        )
    elif mode == "render":
        cards = [mang_udin, neighbor_man, neighbor_woman]
        animate_character_cards_and_motion(scene, cam_rig, SHOTS, cards, chars_dir, START_FRAME, END_FRAME)
        out_dir = frames_dir or os.path.join(ROOT, "build", "frames")
        render_frame_range_with_progress(
            scene,
            start_frame,
            end_frame,
            out_dir,
            prefix="frame_",
            per_frame_callback=lambda f: update_character_card_textures_for_frame(cards, f),
        )


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["manifest", "preview", "render"], default="manifest")
    parser.add_argument("--engine", choices=["CYCLES", "EEVEE"], default="CYCLES")
    parser.add_argument("--samples", type=int, default=28)
    parser.add_argument("--start-frame", type=int, default=START_FRAME)
    parser.add_argument("--end-frame", type=int, default=END_FRAME)
    parser.add_argument("--frames-dir", default=None)
    opts = parser.parse_args(argv)
    build_scene(
        mode=opts.mode,
        engine=opts.engine,
        samples=opts.samples,
        start_frame=opts.start_frame,
        end_frame=opts.end_frame,
        frames_dir=opts.frames_dir,
    )
