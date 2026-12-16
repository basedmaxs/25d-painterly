"""
Helper Set-Dressing & Atmosfer Stylized (`blender_engine/world_helpers.py` — v7):
Awan gembung ilustrasi, pohon kanopi stylized, perbukitan horizon tertutup penuh, & berkas cahaya geometris.
"""
import math
import bpy
from .materials_pbr import make_painterly_cloud, make_painterly_wood, make_foliage_pbr
from .ink_outline import mark_no_outline


def _smooth(obj):
    if obj and obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def add_stylized_clouds(count=7, y_range=(36.0, 68.0), x_range=(-38.0, 38.0), z_range=(10.0, 22.0), mat_cloud=None):
    if mat_cloud is None:
        mat_cloud = make_painterly_cloud("Mat_Cloud_Painterly")
    clouds = []
    for i in range(count):
        t = i / max(1.0, count - 1.0)
        cx = x_range[0] + (x_range[1] - x_range[0]) * t + math.sin(i * 2.1) * 3.5
        cy = y_range[0] + ((i * 19) % 100) / 100.0 * (y_range[1] - y_range[0])
        cz = z_range[0] + ((i * 37) % 100) / 100.0 * (z_range[1] - z_range[0])
        root = bpy.data.objects.new(f"Cloud_{i:02d}", None)
        root.location = (cx, cy, cz)
        bpy.context.collection.objects.link(root)

        for pi, (loc, sc) in enumerate([
            ((0.0, 0.0, 0.0), (5.5, 2.8, 2.4)),
            ((-3.2, 0.3, -0.4), (3.8, 2.4, 1.9)),
            ((3.3, -0.2, -0.3), (4.1, 2.5, 2.0)),
            ((1.1, 0.2, 1.1), (3.2, 2.2, 1.8)),
        ]):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.5, location=loc)
            p = bpy.context.active_object
            p.name = f"Cloud_{i:02d}_Puff_{pi}"
            p.scale = sc
            p.data.materials.append(mat_cloud)
            _smooth(p)
            p.parent = root
            mark_no_outline(p)
        clouds.append(root)
    return clouds


def add_stylized_tree(name, location, scale=1.0, mat_trunk=None, mat_leaf=None):
    if mat_trunk is None:
        mat_trunk = make_painterly_wood("Mat_Tree_Trunk")
    if mat_leaf is None:
        mat_leaf = make_foliage_pbr("Mat_Tree_Canopy", base_color=(0.07, 0.28, 0.05, 1.0), tip_color=(0.18, 0.50, 0.09, 1.0))

    root = bpy.data.objects.new(name, None)
    root.location = location
    root.scale = (scale, scale, scale)
    bpy.context.collection.objects.link(root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.16, depth=2.1, location=(0.0, 0.0, 1.05))
    trunk = bpy.context.active_object
    trunk.name = f"{name}_Trunk"
    trunk.data.materials.append(mat_trunk)
    _smooth(trunk)
    trunk.parent = root

    for ci, (loc, sc) in enumerate([
        ((0.0, 0.0, 2.55), (1.7, 1.6, 1.45)),
        ((-0.75, 0.2, 2.10), (1.25, 1.2, 1.10)),
        ((0.78, -0.15, 2.15), (1.30, 1.25, 1.15)),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.5, location=loc)
        can = bpy.context.active_object
        can.name = f"{name}_Canopy_{ci}"
        can.scale = sc
        can.data.materials.append(mat_leaf)
        _smooth(can)
        can.parent = root
    return root


def add_horizon_landscape(y_near=18.0, y_far=62.0):
    mat_hill_mid = make_foliage_pbr("Mat_Hill_Mid", base_color=(0.08, 0.28, 0.07, 1.0), tip_color=(0.18, 0.44, 0.11, 1.0), roughness=0.82)
    mat_hill_far = make_foliage_pbr("Mat_Hill_Far", base_color=(0.10, 0.24, 0.20, 1.0), tip_color=(0.18, 0.35, 0.30, 1.0), roughness=0.88)
    mat_trunk = make_painterly_wood("Mat_Horizon_Trunk")
    mat_canopy = make_foliage_pbr("Mat_Horizon_Leaf", base_color=(0.06, 0.25, 0.05, 1.0), tip_color=(0.16, 0.46, 0.08, 1.0))

    hills = [
        (-26.0, y_near + 14.0, 44.0, 20.0, 9.0, mat_hill_mid),
        (14.0,  y_near + 18.0, 48.0, 22.0, 10.5, mat_hill_mid),
        (-36.0, y_far,         66.0, 30.0, 17.0, mat_hill_far),
        (2.0,   y_far + 6.0,   72.0, 32.0, 19.0, mat_hill_far),
        (40.0,  y_far + 2.0,   68.0, 30.0, 16.5, mat_hill_far),
    ]
    for idx, (hx, hy, sx, sy, sz, mat) in enumerate(hills):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.5, location=(hx, hy, -2.5))
        h = bpy.context.active_object
        h.name = f"Horizon_Hill_{idx:02d}"
        h.scale = (sx, sy, sz)
        h.data.materials.append(mat)
        _smooth(h)
        mark_no_outline(h)

    for ti, (tx, ty, sc) in enumerate([(-13.5, 14.0, 1.35), (-8.5, 16.5, 1.5), (-3.8, 18.5, 1.25), (3.5, 17.5, 1.45), (9.0, 15.5, 1.6), (14.5, 14.5, 1.35)]):
        add_stylized_tree(f"Horizon_Tree_{ti:02d}", (tx, ty, 0.10), scale=sc, mat_trunk=mat_trunk, mat_leaf=mat_canopy)


def add_light_shaft_beam(name, location, rotation_deg, scale=(1.2, 1.2, 4.5), color=(1.0, 0.92, 0.72, 1.0), opacity=0.14):
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.7, radius2=0.35, depth=1.0, location=location)
    beam = bpy.context.active_object
    beam.name = name
    beam.scale = scale
    beam.rotation_euler = tuple(math.radians(a) for a in rotation_deg)

    mat = bpy.data.materials.new(name=f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = color
    emis.inputs["Strength"].default_value = 1.6
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = opacity
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    beam.data.materials.append(mat)
    if hasattr(beam, "visible_shadow"):
        beam.visible_shadow = False
    mark_no_outline(beam)
    return beam
