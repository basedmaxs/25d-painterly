"""
Sistem Garis Tinta 3D (`blender_engine/ink_outline.py` — v7 Painterly Engine):
- Karakter 2D (`cast2d`) memiliki garis tepi komik paling tebal -> dikecualikan agar tidak dobel.
- Seluruh prop 3D, arsitektur, furnitur, kendaraan, & lapisan cutaway diberi garis tepi tinta tipis
  (`0.9–1.5 px`, warna tinta gelap hangat `#161114`) via Blender Freestyle (100% aman di Cycles CPU headless!).
"""
import math
import bpy


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def move_object_to_collection(obj, collection_name):
    col = ensure_collection(collection_name)
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)
    return col


def setup_freestyle_ink_outlines(
    scene,
    thickness=1.25,
    color=(0.06, 0.045, 0.055),
    crease_angle_deg=132.0,
    alpha=0.88,
):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = float(thickness)

    cast_col = ensure_collection("Cast2D_Cards")

    for vl in scene.view_layers:
        vl.use_freestyle = True
        fs = vl.freestyle_settings
        fs.crease_angle = math.radians(crease_angle_deg)

        while len(fs.linesets) > 0:
            fs.linesets.remove(fs.linesets[0])

        ls = fs.linesets.new("PainterlyInkLines")
        ls.select_silhouette = True
        ls.select_crease = True
        ls.select_border = True
        ls.select_external_contour = True
        ls.select_edge_mark = True
        ls.select_material_boundary = False
        ls.visibility = "VISIBLE"

        ls.select_by_collection = True
        ls.collection = cast_col
        ls.collection_negation = "EXCLUSIVE"

        style = ls.linestyle
        style.color = tuple(color[:3])
        style.alpha = float(alpha)
        style.thickness = float(thickness)
        style.thickness_position = "CENTER"
        style.caps = "ROUND"

    print(
        f"[INK] Freestyle 3D Ink Outlines aktif (thickness={thickness:.2f}px, crease={crease_angle_deg:.0f}°, Cast2D excluded).",
        flush=True,
    )


def mark_no_outline(obj):
    """Menandai objek 3D tertentu (awan jauh, air luas, kotak kabut, shadow disc) agar bebas dari garis Freestyle."""
    if obj is None:
        return
    move_object_to_collection(obj, "Cast2D_Cards")


def add_inverted_hull_outline(obj, thickness=0.012, color=(0.04, 0.03, 0.04, 1.0)):
    if obj is None or obj.type != "MESH" or len(obj.data.materials) == 0:
        return None
    mat_name = "Mat_Ink_InvertedHull"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emis = nt.nodes.new("ShaderNodeEmission")
        emis.inputs["Color"].default_value = color
        emis.inputs["Strength"].default_value = 1.0
        nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    mat_idx = len(obj.data.materials) - 1
    mod = obj.modifiers.new(name="InkHull", type="SOLIDIFY")
    mod.thickness = -abs(thickness)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = mat_idx
    return mod
