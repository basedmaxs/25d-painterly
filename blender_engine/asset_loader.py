"""
External Asset & PBR Texture Loader untuk Blender 4.2+ (Cycles / EEVEE):
1. Import model 3D eksternal (.glb / .gltf) dengan:
   - Auto-scaling ke tinggi meter nyata (`target_height`), misal bebek = 0.50m, padi = 0.45m.
   - Auto-grounding (titik terbawah bounding box duduk tepat di Z = 0.0) & center XY.
   - Instancing hemat RAM via `GLBAssetLibrary` (40 bebek & 49 rumpun padi berbagi 1 mesh datablock!).
2. Loader Tekstur PBR Eksternal (`load_pbr_texture_set`):
   - Deteksi otomatis peta tekstur dari Poly Haven, ambientCG, CC0 Textures, maupun ARM/ORM packed:
     Albedo/Diffuse/Color (sRGB), Roughness, Metallic, Normal (OpenGL & DirectX auto-flip Y),
     Ambient Occlusion (AO), dan Bump/Displacement (Non-Color).
   - Mendukung `mapping_mode="BOX"` (otomatis rapi di kubus/lantai/pematang tanpa UV manual)
     dan `mapping_mode="UV"` (untuk model .glb yang sudah punya UV).
3. Fallback mulus (`load_pbr_or_fallback`): jika folder tekstur/file .glb belum diisi, otomatis memakai
   geometri/material prosedural agar render GitHub Actions tidak pernah gagal.
"""
import os
import math
import bpy
from mathutils import Vector
from .config import set_bsdf_input

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".exr")


# =============================================================================
# BAGIAN 1: DETEKSI & PEMBUATAN MATERIAL TEKSTUR PBR EKSTERNAL
# =============================================================================
def discover_pbr_maps(folder_path):
    """
    Memindai folder tekstur PBR dan memetakan file ke channel standar:
    albedo, roughness, metallic, normal, normal_is_dx, ao, bump, arm_packed.
    """
    found = {
        "albedo": None,
        "roughness": None,
        "metallic": None,
        "normal": None,
        "normal_is_dx": False,
        "ao": None,
        "bump": None,
        "arm_packed": None,
    }
    if not folder_path or not os.path.isdir(folder_path):
        return found

    candidates = []
    for fname in sorted(os.listdir(folder_path)):
        low = fname.lower()
        if low.endswith(IMAGE_EXTS) and not low.startswith("."):
            candidates.append((low, os.path.join(folder_path, fname)))

    if not candidates:
        return found

    for low, full in candidates:
        stem = os.path.splitext(low)[0]
        # Packed ARM / ORM (Poly Haven: R=AO, G=Roughness, B=Metallic)
        if any(k in stem for k in ("_arm", "-arm", "_orm", "-orm", "arm_", "orm_")):
            found["arm_packed"] = found["arm_packed"] or full
            continue

        # BaseColor / Albedo / Diffuse
        if any(k in stem for k in ("basecolor", "base_color", "albedo", "diffuse", "_diff", "-diff", "_color", "-color", "_col", "-col")):
            found["albedo"] = found["albedo"] or full
            continue

        # Normal Map (prioritaskan OpenGL; jika DirectX tandai untuk invert channel G)
        if any(k in stem for k in ("nor_gl", "normalgl", "normal_gl")):
            found["normal"] = full
            found["normal_is_dx"] = False
            continue
        if any(k in stem for k in ("nor_dx", "normaldx", "normal_dx")):
            if found["normal"] is None:
                found["normal"] = full
                found["normal_is_dx"] = True
            continue
        if any(k in stem for k in ("normal", "_nor", "-nor", "_nrm", "-nrm")):
            if found["normal"] is None:
                found["normal"] = full
                found["normal_is_dx"] = False
            continue

        # Roughness
        if any(k in stem for k in ("roughness", "_rough", "-rough", "_rgh", "-rgh")):
            found["roughness"] = found["roughness"] or full
            continue

        # Metallic
        if any(k in stem for k in ("metallic", "metalness", "_metal", "-metal", "_met", "-met")):
            found["metallic"] = found["metallic"] or full
            continue

        # Ambient Occlusion
        if any(k in stem for k in ("ambientocclusion", "ambient_occlusion", "_ao", "-ao", "_occ", "-occ")):
            found["ao"] = found["ao"] or full
            continue

        # Bump / Height / Displacement
        if any(k in stem for k in ("displacement", "_disp", "-disp", "height", "_bump", "-bump")):
            found["bump"] = found["bump"] or full
            continue

    return found


def _load_image_node(nt, filepath, colorspace="Non-Color", loc=(-500, 0), mapping_mode="BOX", vec_socket=None):
    img = bpy.data.images.load(filepath, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = loc
    if mapping_mode.upper() == "BOX":
        tex.projection = "BOX"
        tex.projection_blend = 0.25
    if vec_socket is not None:
        nt.links.new(vec_socket, tex.inputs["Vector"])
    return tex


def load_pbr_texture_set(
    folder_path,
    name="External_PBR",
    uv_scale=(1.0, 1.0, 1.0),
    mapping_mode="BOX",
    normal_strength=1.0,
    bump_strength=0.25,
    ao_strength=0.45,
    roughness_default=0.6,
    metallic_default=0.0,
    coat_weight=0.0,
):
    """
    Membuat material Principled BSDF lengkap dari folder tekstur PBR eksternal.
    Mengembalikan None jika folder kosong atau tidak memiliki minimal peta albedo/normal/roughness.
    """
    maps = discover_pbr_maps(folder_path)
    if not any([maps["albedo"], maps["normal"], maps["roughness"], maps["arm_packed"], maps["bump"]]):
        return None

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Coordinate & Mapping (Object+BOX untuk kubus/terrain, UV untuk model .glb)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1080, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-860, 0)
    if isinstance(uv_scale, (int, float)):
        scale_vec = (float(uv_scale), float(uv_scale), float(uv_scale))
    elif len(uv_scale) == 2:
        scale_vec = (float(uv_scale[0]), float(uv_scale[1]), 1.0)
    else:
        scale_vec = (float(uv_scale[0]), float(uv_scale[1]), float(uv_scale[2]))
    mapping.inputs["Scale"].default_value = scale_vec

    coord_out = tc.outputs["UV"] if mapping_mode.upper() == "UV" else tc.outputs["Object"]
    nt.links.new(coord_out, mapping.inputs["Vector"])
    vec = mapping.outputs["Vector"]

    # 1. Albedo + AO
    ao_socket = None
    if maps["ao"]:
        ao_tex = _load_image_node(nt, maps["ao"], "Non-Color", (-520, 420), mapping_mode, vec)
        ao_socket = ao_tex.outputs["Color"]

    arm_sep = None
    if maps["arm_packed"]:
        arm_tex = _load_image_node(nt, maps["arm_packed"], "Non-Color", (-520, 60), mapping_mode, vec)
        arm_sep = nt.nodes.new("ShaderNodeSeparateColor")
        arm_sep.location = (-220, 60)
        nt.links.new(arm_tex.outputs["Color"], arm_sep.inputs["Color"])
        if ao_socket is None:
            ao_socket = arm_sep.outputs["Red"]

    if maps["albedo"]:
        alb_tex = _load_image_node(nt, maps["albedo"], "sRGB", (-520, 240), mapping_mode, vec)
        if ao_socket is not None and ao_strength > 0.0:
            mix_ao = nt.nodes.new("ShaderNodeMix")
            mix_ao.data_type = "RGBA"
            mix_ao.blend_type = "MULTIPLY"
            mix_ao.inputs["Factor"].default_value = ao_strength
            mix_ao.location = (80, 260)
            nt.links.new(alb_tex.outputs["Color"], mix_ao.inputs[6])
            nt.links.new(ao_socket, mix_ao.inputs[7])
            nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(alb_tex.outputs["Color"], bsdf.inputs["Base Color"])

    # 2. Roughness
    if maps["roughness"]:
        r_tex = _load_image_node(nt, maps["roughness"], "Non-Color", (-520, -140), mapping_mode, vec)
        nt.links.new(r_tex.outputs["Color"], bsdf.inputs["Roughness"])
    elif arm_sep is not None:
        nt.links.new(arm_sep.outputs["Green"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness_default

    # 3. Metallic
    if maps["metallic"]:
        m_tex = _load_image_node(nt, maps["metallic"], "Non-Color", (-520, -340), mapping_mode, vec)
        nt.links.new(m_tex.outputs["Color"], bsdf.inputs["Metallic"])
    elif arm_sep is not None:
        nt.links.new(arm_sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_default

    # 4. Normal Map (auto-invert Green channel untuk DirectX) + Bump
    normal_socket = None
    if maps["normal"]:
        n_tex = _load_image_node(nt, maps["normal"], "Non-Color", (-520, -540), mapping_mode, vec)
        n_color_out = n_tex.outputs["Color"]

        if maps["normal_is_dx"]:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-240, -540)
            inv_g = nt.nodes.new("ShaderNodeMath")
            inv_g.operation = "SUBTRACT"
            inv_g.inputs[0].default_value = 1.0
            inv_g.location = (-60, -560)
            comb = nt.nodes.new("ShaderNodeCombineColor")
            comb.location = (100, -540)
            nt.links.new(n_color_out, sep.inputs["Color"])
            nt.links.new(sep.outputs["Red"], comb.inputs["Red"])
            nt.links.new(sep.outputs["Green"], inv_g.inputs[1])
            nt.links.new(inv_g.outputs["Value"], comb.inputs["Green"])
            nt.links.new(sep.outputs["Blue"], comb.inputs["Blue"])
            n_color_out = comb.outputs["Color"]

        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (160, -420)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_color_out, nmap.inputs["Color"])
        normal_socket = nmap.outputs["Normal"]

    if maps["bump"] and bump_strength > 0.0:
        b_tex = _load_image_node(nt, maps["bump"], "Non-Color", (-520, -760), mapping_mode, vec)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (240, -640)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.025
        nt.links.new(b_tex.outputs["Color"], bump.inputs["Height"])
        if normal_socket is not None:
            nt.links.new(normal_socket, bump.inputs["Normal"])
        normal_socket = bump.outputs["Normal"]

    if normal_socket is not None:
        nt.links.new(normal_socket, bsdf.inputs["Normal"])

    if coat_weight > 0.0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat_weight)

    loaded_keys = [k for k, v in maps.items() if v and k != "normal_is_dx"]
    print(f"[ASSET][PBR] Loaded '{name}' dari {folder_path} ({', '.join(loaded_keys)})", flush=True)
    return mat


def load_pbr_or_fallback(folder_path, fallback_fn, name="Material_PBR", **pbr_kwargs):
    """
    Memuat folder tekstur PBR eksternal jika ada; jika belum tersedia, jalankan material prosedural fallback.
    """
    mat = load_pbr_texture_set(folder_path, name=name, **pbr_kwargs)
    if mat is not None:
        return mat
    return fallback_fn()


# =============================================================================
# BAGIAN 2: LOADER HDRI EKSTERNAL (.hdr / .exr)
# =============================================================================
def load_hdri_environment(scene, hdri_path, strength=1.0, rotation_deg=0.0):
    """
    Memuat peta lingkungan HDRI (.hdr / .exr dari Poly Haven) ke World untuk refleksi fotorealistis.
    Mengembalikan dict {"bg": bg_node, "tint": tint_node} agar scene dapat menganimasikan warna/terang
    langit (misal transisi pagi -> golden sunset) atau None jika file tidak ditemukan.
    """
    if not hdri_path or not os.path.exists(hdri_path):
        return None

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (560, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (300, 0)
    bg.inputs["Strength"].default_value = strength

    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs["Factor"].default_value = 0.0  # 0 = warna HDRI asli, >0 = tint sore keemasan
    tint.inputs[7].default_value = (1.0, 0.52, 0.22, 1.0)
    tint.location = (60, 0)

    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-220, 0)
    env.image = bpy.data.images.load(hdri_path, check_existing=True)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-460, 0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rotation_deg))

    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    print(f"[ASSET][HDRI] Loaded environment: {hdri_path} (strength={strength}, rot={rotation_deg}deg)", flush=True)
    return {"bg": bg, "tint": tint}


# =============================================================================
# BAGIAN 3: IMPORT MODEL 3D EKSTERNAL (.glb / .gltf) + LINKED INSTANCING
# =============================================================================
def _compute_world_bounds(objects):
    """Menghitung (min_vec, max_vec) world bounding box dari sekumpulan mesh."""
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    for obj in objects:
        if obj.type != "MESH" or not obj.bound_box:
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            wc = mw @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if not xs:
        return Vector((0, 0, 0)), Vector((0, 0, 1))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def load_glb_asset(
    filepath,
    name="GLB_Asset",
    target_height=None,
    scale=1.0,
    ground_to_z=True,
    center_xy=True,
    rotation_deg=(0.0, 0.0, 0.0),
    location=(0.0, 0.0, 0.0),
    override_material=None,
    collection=None,
):
    """
    Mengimpor satu model .glb/.gltf ke Blender, menormalkan ukuran ke `target_height` (meter),
    meratakan titik bawahnya ke Z = 0.0 (`ground_to_z=True`), dan membungkusnya dalam 1 Empty root.
    """
    if not filepath or not os.path.exists(filepath):
        return None

    target_col = collection or bpy.context.scene.collection
    before = set(bpy.data.objects)

    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=filepath)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=filepath)
        else:
            bpy.ops.import_scene.obj(filepath=filepath)
    elif ext == ".ply":
        if hasattr(bpy.ops.wm, "ply_import"):
            bpy.ops.wm.ply_import(filepath=filepath)
        else:
            bpy.ops.import_mesh.ply(filepath=filepath)
    elif ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=filepath)
        else:
            bpy.ops.import_mesh.stl(filepath=filepath)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=filepath)
    else:
        raise ValueError(f"Format 3D tidak didukung: {ext} ({filepath})")

    imported = [obj for obj in bpy.data.objects if obj not in before]
    for obj in imported:
        if obj.type == "MESH" and obj.data is not None:
            for poly in obj.data.polygons:
                poly.use_smooth = True
            if ext == ".ply" and not obj.data.materials:
                col_attr = None
                if hasattr(obj.data, "color_attributes") and len(obj.data.color_attributes) > 0:
                    col_attr = obj.data.color_attributes[0].name
                if col_attr:
                    vmat = bpy.data.materials.new(name=f"Mat_PLY_{obj.name}")
                    vmat.use_nodes = True
                    nt = vmat.node_tree
                    bsdf = nt.nodes.get("Principled BSDF")
                    if bsdf:
                        attr_n = nt.nodes.new("ShaderNodeAttribute")
                        attr_n.attribute_name = col_attr
                        nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
                        bsdf.inputs["Roughness"].default_value = 0.48
                    obj.data.materials.append(vmat)
    if not imported:
        return None

    # Pastikan semua objek baru ada di target_col
    for obj in imported:
        if obj.name not in target_col.objects:
            target_col.objects.link(obj)
        for col in list(obj.users_collection):
            if col != target_col:
                col.objects.unlink(obj)

    # Buat holder normalisasi (berisi mesh asli yang sudah di-ground & di-scale)
    inner = bpy.data.objects.new(f"{name}_Inner", None)
    target_col.objects.link(inner)

    top_level = [obj for obj in imported if obj.parent is None]
    for obj in top_level:
        obj.parent = inner

    # Normalisasi orientasi awal jika diperlukan
    if any(abs(a) > 1e-4 for a in rotation_deg):
        inner.rotation_euler = tuple(math.radians(a) for a in rotation_deg)

    # Hitung bounding box & normalisasi tinggi + posisi dasar
    bmin, bmax = _compute_world_bounds(imported)
    size = bmax - bmin
    cur_h = max(size.z, 1e-4)

    scale_factor = float(scale)
    if target_height is not None and target_height > 0:
        scale_factor *= float(target_height) / cur_h
    inner.scale = (scale_factor, scale_factor, scale_factor)

    # Hitung ulang bounds setelah scaling untuk grounding & centering presisi
    bmin2, bmax2 = _compute_world_bounds(imported)
    shift_x = -(bmin2.x + bmax2.x) * 0.5 if center_xy else 0.0
    shift_y = -(bmin2.y + bmax2.y) * 0.5 if center_xy else 0.0
    shift_z = -bmin2.z if ground_to_z else 0.0
    inner.location = (shift_x, shift_y, shift_z)

    # Bungkus ke root luar agar animasi location/rotation/scale scene bebas dari offset grounding!
    root = bpy.data.objects.new(name, None)
    target_col.objects.link(root)
    inner.parent = root
    root.location = location

    if override_material is not None:
        for obj in imported:
            if obj.type == "MESH":
                obj.data.materials.clear()
                obj.data.materials.append(override_material)

    print(
        f"[ASSET][GLB] Loaded '{name}' dari {os.path.basename(filepath)} "
        f"(meshes={sum(1 for o in imported if o.type == 'MESH')}, scale={scale_factor:.3f})",
        flush=True,
    )
    return root


class GLBAssetLibrary:
    """
    Pustaka Instancing .glb Hemat RAM & Cepat untuk Banyak Objek (misal 40 bebek / 49 rumpun padi):
    Setiap file .glb hanya diimpor SATU KALI ke koleksi tersembunyi `_AssetPrototypes`,
    lalu `spawn()` menggandakan hierarki dengan `mesh.data` bersama (linked duplicate).
    """

    def __init__(self, models_dir):
        self.models_dir = models_dir
        self.prototypes = {}
        self._proto_col = bpy.data.collections.new("_AssetPrototypes")
        bpy.context.scene.collection.children.link(self._proto_col)
        self._proto_col.hide_viewport = True
        self._proto_col.hide_render = True

    def _resolve_path(self, filename_or_stem):
        if os.path.isabs(filename_or_stem) and os.path.exists(filename_or_stem):
            return filename_or_stem
        candidates = [
            os.path.join(self.models_dir, filename_or_stem),
            os.path.join(self.models_dir, f"{filename_or_stem}.glb"),
            os.path.join(self.models_dir, f"{filename_or_stem}.gltf"),
            os.path.join(self.models_dir, f"{filename_or_stem}.obj"),
            os.path.join(self.models_dir, f"{filename_or_stem}.ply"),
            os.path.join(self.models_dir, f"{filename_or_stem}.fbx"),
        ]
        for p in candidates:
            if os.path.exists(p):
                return p
        return None

    def register(
        self,
        key,
        filename,
        target_height=None,
        scale=1.0,
        ground_to_z=True,
        center_xy=True,
        rotation_deg=(0.0, 0.0, 0.0),
        override_material=None,
    ):
        """Mendaftarkan satu model .glb ke cache prototipe. Mengembalikan True jika file ada & berhasil dimuat."""
        fpath = self._resolve_path(filename)
        if not fpath:
            print(f"[ASSET][GLB] '{key}' tidak ditemukan di {self.models_dir} -> pakai fallback prosedural.", flush=True)
            return False

        proto_root = load_glb_asset(
            fpath,
            name=f"Proto_{key}",
            target_height=target_height,
            scale=scale,
            ground_to_z=ground_to_z,
            center_xy=center_xy,
            rotation_deg=rotation_deg,
            override_material=override_material,
            collection=self._proto_col,
        )
        if proto_root is None:
            return False

        # Kumpulkan semua objek dalam hierarki prototipe
        members = []
        def _walk(obj):
            members.append(obj)
            for ch in obj.children:
                _walk(ch)
        _walk(proto_root)

        self.prototypes[key] = {"root": proto_root, "members": members}
        return True

    def has(self, key):
        return key in self.prototypes

    def spawn(self, key, name, location=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        """
        Membuat instance baru (linked mesh data) dari prototipe `key` ke scene aktif.
        Mengembalikan `(instance_root, inner_body_obj)` atau `(None, None)` jika key belum terdaftar.
        """
        if key not in self.prototypes:
            return None, None

        proto = self.prototypes[key]
        scene_col = bpy.context.scene.collection
        remap = {}

        for old in proto["members"]:
            dup = old.copy()  # Linked duplicate: mesh.data & material tetap dibagi bersama!
            dup.name = f"{name}_{old.name}" if old != proto["root"] else name
            scene_col.objects.link(dup)
            remap[old] = dup

        for old, dup in remap.items():
            if old.parent in remap:
                dup.parent = remap[old.parent]
                dup.matrix_parent_inverse = old.matrix_parent_inverse.copy()

        inst_root = remap[proto["root"]]
        inst_root.location = location
        inst_root.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
        if isinstance(scale, (int, float)):
            inst_root.scale = (float(scale), float(scale), float(scale))
        else:
            inst_root.scale = scale

        # inner holder (child pertama dari inst_root) berguna jika animasi ingin mengubah proporsi (misal bebek gemuk)
        inner_holder = inst_root.children[0] if inst_root.children else inst_root
        return inst_root, inner_holder


def resolve_episode_paths(episode_dir):
    """Mengembalikan dictionary path standar untuk struktur Universal Multi-Episode v5."""
    ep = os.path.abspath(episode_dir)
    cache = os.path.join(ep, ".cache")
    return {
        "episode": ep,
        "cache": cache,
        "assets_json": os.path.join(ep, "assets.json"),
        "words_json": os.path.join(ep, "words.json"),
        "voice_wav": os.path.join(ep, "voice.wav"),
        "custom_models": os.path.join(ep, "custom_models"),
        "cache_models": os.path.join(cache, "models"),
        "custom_textures": os.path.join(ep, "custom_textures"),
        "cache_textures": os.path.join(cache, "textures"),
        "custom_images": os.path.join(ep, "custom_images"),
        "cache_images": os.path.join(cache, "images"),
        "custom_hdri": os.path.join(ep, "custom_hdri"),
        "cache_hdri": os.path.join(cache, "hdri"),
        "custom_bgm": os.path.join(ep, "custom_bgm"),
    }


def resolve_texture_slot_dir(ep_paths, slot_name):
    """Prioritas: custom_textures/<slot> -> .cache/textures/<slot>."""
    for base in (ep_paths["custom_textures"], ep_paths["cache_textures"]):
        cand = os.path.join(base, slot_name)
        if os.path.isdir(cand):
            maps = discover_pbr_maps(cand)
            if any([maps["albedo"], maps["normal"], maps["roughness"], maps["arm_packed"], maps["bump"]]):
                return cand
    return None


def resolve_image_file(ep_paths, filename):
    """Prioritas: custom_images/<filename> -> .cache/images/<filename>."""
    for base in (ep_paths["custom_images"], ep_paths["cache_images"]):
        cand = os.path.join(base, filename)
        if os.path.exists(cand):
            return cand
    return None


def resolve_hdri_file(ep_paths, preferred_names=("sky.hdr", "morning.hdr", "sky.exr", "morning.exr")):
    """Prioritas: custom_hdri/ -> .cache/hdri/."""
    for base in (ep_paths["custom_hdri"], ep_paths["cache_hdri"]):
        if not os.path.isdir(base):
            continue
        for name in preferred_names:
            cand = os.path.join(base, name)
            if os.path.exists(cand):
                return cand
        for fn in sorted(os.listdir(base)):
            if fn.lower().endswith((".hdr", ".exr")) and not fn.startswith("."):
                return os.path.join(base, fn)
    return None


def resolve_model_file(ep_paths, slot_name):
    """Mencari model 3D (.glb / .gltf) untuk `slot_name`: custom_models/ -> .cache/models/<slot>/."""
    for base in (ep_paths["custom_models"], ep_paths["cache_models"]):
        if not os.path.isdir(base):
            continue
        for ext in (".glb", ".gltf", ".obj", ".ply", ".fbx", ".stl"):
            direct = os.path.join(base, f"{slot_name}{ext}")
            if os.path.exists(direct):
                return direct
        subdir = os.path.join(base, slot_name)
        if os.path.isdir(subdir):
            for fn in sorted(os.listdir(subdir)):
                if fn.lower().endswith((".glb", ".gltf", ".obj", ".ply", ".fbx", ".stl")) and not fn.startswith("."):
                    return os.path.join(subdir, fn)
    return None

load_3d_asset = load_glb_asset
