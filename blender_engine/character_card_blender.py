"""
Integrasi Karakter cast2d ke Dunia 3D Stylized Painterly Blender (v7):
- Memasukkan kartu & bayangan kontak ke koleksi `Cast2D_Cards` (bebas kotak Freestyle!).
- Bayangan kontak oval gelap di bawah telapak kaki (seperti 20 video referensi).
- Shader Hybrid Lit-Toon (`ambient_lift=0.14` + `Translucent BSDF 22%`) agar karakter menyerap warna lampu & malam.
"""
import os
import json
import math
import bpy
from mathutils import Vector, Euler
from .config import set_bsdf_input
from .camera_director import get_active_camera_at_frame
from .ink_outline import move_object_to_collection

CARD_W = 760.0
CARD_H = 1100.0
CARD_PAD = 50.0
CARD_SOLE = 975.0
ADULT_HEIGHT_M = 1.75
UNIT_M = ADULT_HEIGHT_M / 777.0


def build_lit_character_material(name, first_frame_path, ambient_lift=0.14):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"

    nt = mat.node_tree
    nt.nodes.clear()

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.extension = "CLIP"
    if first_frame_path and os.path.exists(first_frame_path):
        img = bpy.data.images.load(first_frame_path, check_existing=False)
        img.source = "FILE"
        img.colorspace_settings.name = "sRGB"
        tex.image = img

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.03)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(tex.outputs["Color"], transl.inputs["Color"])

    two_sided_mix = nt.nodes.new("ShaderNodeMixShader")
    two_sided_mix.inputs["Fac"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], two_sided_mix.inputs[1])
    nt.links.new(transl.outputs["BSDF"], two_sided_mix.inputs[2])

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], emis.inputs["Color"])

    lit_mix = nt.nodes.new("ShaderNodeMixShader")
    lit_mix.inputs["Fac"].default_value = ambient_lift
    nt.links.new(two_sided_mix.outputs["Shader"], lit_mix.inputs[1])
    nt.links.new(emis.outputs["Emission"], lit_mix.inputs[2])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha_cut = nt.nodes.new("ShaderNodeMath")
    alpha_cut.operation = "GREATER_THAN"
    alpha_cut.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], alpha_cut.inputs[0])

    final_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_cut.outputs["Value"], final_mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], final_mix.inputs[1])
    nt.links.new(lit_mix.outputs["Shader"], final_mix.inputs[2])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(final_mix.outputs["Shader"], out.inputs["Surface"])
    return mat, lit_mix, tex


def _build_contact_shadow_material(name="Mat_Char_ContactShadow", opacity=0.58):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = opacity
    nt.links.new(grad.outputs["Fac"], mul.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    dark = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dark.inputs["Color"].default_value = (0.015, 0.015, 0.025, 1.0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(dark.outputs["BSDF"], mix.inputs[2])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_character_card(
    char_id,
    location=(0.0, 0.0, 0.0),
    facing_rad=0.0,
    scale_mult=1.0,
    chars_dir=None,
    total_frames=240,
    ambient_lift=0.14,
    contact_shadow=True,
):
    anchor = bpy.data.objects.new(f"CharAnchor_{char_id}", None)
    anchor.empty_display_type = "PLAIN_AXES"
    anchor.empty_display_size = 0.35
    anchor.location = location
    anchor["char_id"] = char_id
    anchor["facing_rad"] = facing_rad
    bpy.context.collection.objects.link(anchor)

    w_m = CARD_W * UNIT_M * scale_mult
    h_m = CARD_H * UNIT_M * scale_mult
    sole_center_z = (CARD_SOLE - (CARD_H * 0.5 - CARD_PAD)) * UNIT_M * scale_mult

    mesh = bpy.data.meshes.new(f"CharCardMesh_{char_id}")
    hw = w_m * 0.5
    hh = h_m * 0.5
    verts = [(-hw, 0.0, sole_center_z - hh), (hw, 0.0, sole_center_z - hh), (hw, 0.0, sole_center_z + hh), (-hw, 0.0, sole_center_z + hh)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()

    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(mesh.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        uv_layer.data[loop.index].uv = uv

    card = bpy.data.objects.new(f"CharCard_{char_id}", mesh)
    card.rotation_mode = "QUATERNION"
    bpy.context.collection.objects.link(card)
    card.parent = anchor
    move_object_to_collection(card, "Cast2D_Cards")

    char_frames_dir = os.path.join(chars_dir, char_id) if chars_dir else None
    first_frame = os.path.join(char_frames_dir, "frame_0001.png") if char_frames_dir else None
    mat, lit_mix, tex_node = build_lit_character_material(f"Mat_Char_{char_id}", first_frame, ambient_lift=ambient_lift)
    card.data.materials.append(mat)

    shadow_disc = None
    if contact_shadow:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.008))
        shadow_disc = bpy.context.active_object
        shadow_disc.name = f"CharShadow_{char_id}"
        shadow_disc.scale = (0.68 * scale_mult, 0.42 * scale_mult, 1.0)
        shadow_disc.data.materials.append(_build_contact_shadow_material())
        shadow_disc.parent = anchor
        if hasattr(shadow_disc, "visible_shadow"):
            shadow_disc.visible_shadow = False
        move_object_to_collection(shadow_disc, "Cast2D_Cards")

    return {
        "id": char_id,
        "anchor": anchor,
        "card": card,
        "shadow_disc": shadow_disc,
        "material": mat,
        "lit_mix": lit_mix,
        "tex_node": tex_node,
        "char_frames_dir": char_frames_dir,
    }


def update_character_card_textures_for_frame(character_cards, frame):
    for cinfo in character_cards:
        cdir = cinfo.get("char_frames_dir")
        tex = cinfo.get("tex_node")
        if not cdir or tex is None:
            continue
        frame_path = os.path.join(cdir, f"frame_{frame:04d}.png")
        if not os.path.exists(frame_path):
            continue
        img = tex.image
        if img is None:
            img = bpy.data.images.load(frame_path, check_existing=False)
            img.source = "FILE"
            img.colorspace_settings.name = "sRGB"
            tex.image = img
        else:
            img.filepath = frame_path
            img.reload()


def animate_character_walk(anchor, walk, base_z=0.0):
    if not walk:
        return
    ws, we = int(walk["start"]), int(walk["end"])
    if we <= ws:
        return
    fx, fy = float(walk["from"][0]), float(walk["from"][1])
    tx, ty = float(walk["to"][0]), float(walk["to"][1])
    z = float(walk.get("z", base_z))
    for f in range(ws, we + 1):
        t = (f - ws) / float(we - ws)
        anchor.location = (fx + (tx - fx) * t, fy + (ty - fy) * t, z)
        anchor.keyframe_insert(data_path="location", frame=f)


def _compute_card_quaternion(cam_loc, char_loc, billboard_mode="tilt_clamp", max_pitch_deg=42.0, lay_yaw_deg=0.0):
    if billboard_mode == "lay_flat":
        return Euler((math.radians(-90.0), 0.0, math.radians(lay_yaw_deg)), "XYZ").to_quaternion()

    to_cam = cam_loc - char_loc
    horiz = math.hypot(to_cam.x, to_cam.y)
    yaw = math.atan2(to_cam.x, -to_cam.y) if horiz > 1e-3 else 0.0
    pitch = 0.0
    if billboard_mode == "tilt_clamp":
        dz = cam_loc.z - (char_loc.z + 1.0)
        elev = math.atan2(max(0.0, dz), max(1e-3, horiz))
        pitch = -min(math.radians(max_pitch_deg), elev * 0.65)
    return Euler((pitch, 0.0, yaw), "ZXY").to_quaternion()


def animate_character_cards_and_motion(scene, cam_rig, shots, character_cards, chars_dir, start_frame, end_frame):
    motions = {}
    for cinfo in character_cards:
        mpath = os.path.join(chars_dir, cinfo["id"], "motion.json")
        motions[cinfo["id"]] = json.load(open(mpath, "r", encoding="utf-8")) if os.path.exists(mpath) else {}

    for frame in range(start_frame, end_frame + 1):
        scene.frame_set(frame)
        cam_obj, shot = get_active_camera_at_frame(cam_rig, shots, frame)
        cam_loc = cam_obj.matrix_world.translation
        bb_mode = shot.get("billboard_mode", "tilt_clamp")
        max_pitch = float(shot.get("billboard_max_pitch", 42.0))
        per_char_modes = shot.get("character_billboard_modes", {})

        for cinfo in character_cards:
            cid = cinfo["id"]
            card = cinfo["card"]
            sdisc = cinfo.get("shadow_disc")
            char_loc = cinfo["anchor"].matrix_world.translation
            mode_here = per_char_modes.get(cid, bb_mode)

            card.rotation_quaternion = _compute_card_quaternion(cam_loc, char_loc, billboard_mode=mode_here, max_pitch_deg=max_pitch)
            card.keyframe_insert(data_path="rotation_quaternion", frame=frame)

            m = motions.get(cid, {}).get(str(frame), {})
            lift = float(m.get("lift", 0.0)) * 0.65
            dx = float(m.get("dx", 0.0)) * 0.65
            sq = float(m.get("squash", 0.0))
            if mode_here == "lay_flat":
                card.location = (0.0, 0.0, 0.04)
                card.scale = (1.0, 1.0, 1.0)
                if sdisc is not None:
                    sdisc.hide_render = True
                    sdisc.keyframe_insert(data_path="hide_render", frame=frame)
            else:
                card.location = (dx, 0.0, max(0.0, lift))
                card.scale = (1.0 + sq * 0.45, 1.0, max(0.5, 1.0 - sq))
                if sdisc is not None:
                    sdisc.hide_render = False
                    sdisc.keyframe_insert(data_path="hide_render", frame=frame)
            card.keyframe_insert(data_path="location", frame=frame)
            card.keyframe_insert(data_path="scale", frame=frame)


def export_camera_yaw_manifest(scene, cam_rig, shots, character_defs, start_frame, end_frame, manifest_path):
    os.makedirs(os.path.dirname(os.path.abspath(manifest_path)), exist_ok=True)
    char_frame_lists = {c["id"]: [] for c in character_defs}

    for c in character_defs:
        if c.get("walk"):
            animate_character_walk(c["anchor"], c["walk"], base_z=c["anchor"].location.z)

    for frame in range(start_frame, end_frame + 1):
        scene.frame_set(frame)
        cam_obj, _ = get_active_camera_at_frame(cam_rig, shots, frame)
        cam_loc = cam_obj.matrix_world.translation

        for c in character_defs:
            anchor = c["anchor"]
            char_loc = anchor.matrix_world.translation
            dx = cam_loc.x - char_loc.x
            dy = cam_loc.y - char_loc.y
            horiz = math.hypot(dx, dy)
            camera_yaw = math.atan2(dx, -dy) if horiz > 1e-3 else 0.0

            facing = float(c.get("facing_rad", 0.0))
            walking = False
            walk_phase = 0.0
            walk = c.get("walk")
            if walk:
                ws, we = int(walk["start"]), int(walk["end"])
                if ws <= frame <= we and we > ws:
                    t = (frame - ws) / float(we - ws)
                    fx, fy = walk["from"]
                    tx, ty = walk["to"]
                    dist = math.hypot(tx - fx, ty - fy) * t
                    stride = 0.62 if c["spec"].get("wear", {}).get("size") == "kid" else 0.9
                    walk_phase = (dist / stride) * math.pi
                    walking = ws < frame < we
                    facing = math.atan2(tx - fx, -(ty - fy))

            diff = facing - camera_yaw
            relative_yaw = math.atan2(math.sin(diff), math.cos(diff))

            char_frame_lists[c["id"]].append({
                "frame": frame,
                "relativeYaw": round(relative_yaw, 5),
                "walking": walking,
                "walkPhase": round(walk_phase, 4),
            })

    manifest = {
        "fps": scene.render.fps,
        "start_frame": start_frame,
        "end_frame": end_frame,
        "characters": [{"id": c["id"], "spec": c["spec"], "frames": char_frame_lists[c["id"]]} for c in character_defs],
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest_path
