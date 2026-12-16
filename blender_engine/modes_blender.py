"""Implementasi 9 Visual Modes Resmi secara native di Blender."""
import math
import bpy
from mathutils import Vector


def animate_exploded_cutaway(obj, offset_vec, start_frame, peak_frame, hold_end_frame):
    """
    [MODE: EXPLODED_CUTAWAY]
    Membelah & menggeser lapisan luar (misal kulit pohon WWI atau dinding sel) untuk mengungkap struktur inti.
    """
    base = obj.location.copy()
    target = base + Vector(offset_vec)

    obj.location = base
    obj.keyframe_insert(data_path="location", frame=max(1, start_frame - 1))
    obj.keyframe_insert(data_path="location", frame=start_frame)

    obj.location = target
    obj.keyframe_insert(data_path="location", frame=peak_frame)
    obj.keyframe_insert(data_path="location", frame=hold_end_frame)

    # Kembalikan setelah shot cutaway berakhir
    obj.location = base
    obj.keyframe_insert(data_path="location", frame=hold_end_frame + 1)


def setup_subsurface_cutaway(target_objects, cutter_location=(0, -3.0, -1.0), cutter_scale=(5.0, 3.0, 3.0), active_range=(1, 1)):
    """
    [MODE: SUBSURFACE_CUTAWAY]
    Memasang Boolean DIFFERENCE untuk membelah tanah/dinding/terowongan (bukan anatomi manusia).
    """
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=cutter_location)
    cutter = bpy.context.active_object
    cutter.name = "Subsurface_Cutaway_Cutter"
    cutter.scale = cutter_scale
    cutter.hide_render = True
    cutter.display_type = "WIRE"

    f_start, f_end = active_range
    for obj in target_objects:
        mod = obj.modifiers.new(name="SubsurfaceCut", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        if hasattr(mod, "solver"):
            mod.solver = "FAST"
        mod.object = cutter
        mod.show_render = False
        mod.show_viewport = False
        mod.keyframe_insert(data_path="show_render", frame=max(1, f_start - 1))
        mod.show_render = True
        mod.show_viewport = True
        mod.keyframe_insert(data_path="show_render", frame=f_start)
        mod.keyframe_insert(data_path="show_render", frame=f_end)
        mod.show_render = False
        mod.show_viewport = False
        mod.keyframe_insert(data_path="show_render", frame=f_end + 1)
    return cutter


def animate_timelapse_sun(sun_obj, start_frame, end_frame, start_deg=(65, 0, -40), end_deg=(20, 0, 120)):
    """[MODE: TIMELAPSE_MONTAGE] Memutar arah sinar matahari cepat sepanjang durasi shot."""
    sun_obj.rotation_euler = tuple(math.radians(a) for a in start_deg)
    sun_obj.keyframe_insert(data_path="rotation_euler", frame=start_frame)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in end_deg)
    sun_obj.keyframe_insert(data_path="rotation_euler", frame=end_frame)
