"""
Preset Pencahayaan & Langit Stylized v7 (Terkalibrasi Langsung dari 20 Video Referensi):
Menggunakan Shader Langit Gradasi 3-Warna Art-Directed + 1 Key Light tegas + kontras Warm-vs-Cool.
"""
import math
import bpy


def _clear_lights_and_world(scene):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT" or obj.name.startswith("Volumetric_Box"):
            bpy.data.objects.remove(obj, do_unlink=True)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.clear()


def _build_gradient_sky(nt, zenith_col, mid_col, horizon_col, ground_col, strength=0.85, sunset_mix_colors=None):
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp_a.color_ramp.elements
    el[0].position = 0.0; el[0].color = ground_col
    el[1].position = 0.02; el[1].color = horizon_col
    e_mid = el.new(0.24); e_mid.color = mid_col
    e_zen = el.new(0.68); e_zen.color = zenith_col
    nt.links.new(sep.outputs["Z"], ramp_a.inputs["Fac"])

    if sunset_mix_colors is not None:
        ramp_b = nt.nodes.new("ShaderNodeValToRGB")
        elb = ramp_b.color_ramp.elements
        elb[0].position = 0.0; elb[0].color = sunset_mix_colors["ground"]
        elb[1].position = 0.02; elb[1].color = sunset_mix_colors["horizon"]
        eb_m = elb.new(0.22); eb_m.color = sunset_mix_colors["mid"]
        eb_z = elb.new(0.62); eb_z.color = sunset_mix_colors["zenith"]
        nt.links.new(sep.outputs["Z"], ramp_b.inputs["Fac"])

        sky_mix = nt.nodes.new("ShaderNodeMix")
        sky_mix.data_type = "RGBA"
        sky_mix.inputs["Factor"].default_value = 0.0
        nt.links.new(ramp_a.outputs["Color"], sky_mix.inputs[6])
        nt.links.new(ramp_b.outputs["Color"], sky_mix.inputs[7])
        nt.links.new(sky_mix.outputs[2], bg.inputs["Color"])
        return {"bg": bg, "ramp_a": ramp_a, "ramp_b": ramp_b, "sky_mix": sky_mix}

    nt.links.new(ramp_a.outputs["Color"], bg.inputs["Color"])
    return {"bg": bg, "ramp_a": ramp_a, "sky_mix": None}


def add_volumetric_box(name="Volumetric_Box", location=(0, 0, 2.0), scale=(4.5, 4.5, 2.6), density=0.018, anisotropy=0.65, color=(1.0, 0.95, 0.88, 1.0)):
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=location)
    box = bpy.context.active_object
    box.name = name
    box.scale = scale
    box.display_type = "WIRE"

    mat = bpy.data.materials.new(name=f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = color
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box.data.materials.append(mat)

    from .ink_outline import mark_no_outline
    mark_no_outline(box)
    return box


def _add_light(name, light_type, location, rotation_deg, energy, color=(1, 1, 1), size=1.0, size_y=None, spot_deg=45, angle_deg=1.1):
    ldata = bpy.data.lights.new(name=name, type=light_type)
    ldata.energy = energy
    ldata.color = color
    if light_type == "AREA":
        ldata.shape = "RECTANGLE" if size_y is not None else "SQUARE"
        ldata.size = size
        if size_y is not None:
            ldata.size_y = size_y
    elif light_type == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif light_type == "SPOT":
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = 0.28
        ldata.shadow_soft_size = size
    elif light_type == "POINT":
        ldata.shadow_soft_size = size

    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = location
    lobj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    return lobj


def apply_lighting_preset(scene, preset="daylight_vivid"):
    _clear_lights_and_world(scene)
    nt = scene.world.node_tree
    lights = {}

    sunset_palette = {
        "zenith":  (0.18, 0.07, 0.30, 1.0),
        "mid":     (0.68, 0.18, 0.34, 1.0),
        "horizon": (1.00, 0.44, 0.14, 1.0),
        "ground":  (0.14, 0.08, 0.12, 1.0),
    }

    if preset in ("paddy_morning", "daylight_vivid"):
        sky = _build_gradient_sky(
            nt,
            zenith_col=(0.055, 0.22, 0.72, 1.0),
            mid_col=(0.18, 0.48, 0.88, 1.0),
            horizon_col=(0.76, 0.86, 0.96, 1.0) if preset == "daylight_vivid" else (0.94, 0.80, 0.58, 1.0),
            ground_col=(0.06, 0.10, 0.08, 1.0),
            strength=0.72,
            sunset_mix_colors=sunset_palette,
        )
        lights.update(sky)
        lights["sun"] = _add_light("Key_Sun", "SUN", (10, -8, 12), (56, 0, 40), energy=3.8, color=(1.0, 0.93, 0.80), angle_deg=1.0)

    elif preset == "golden_sunset":
        sky = _build_gradient_sky(nt, sunset_palette["zenith"], sunset_palette["mid"], sunset_palette["horizon"], sunset_palette["ground"], strength=0.68)
        lights.update(sky)
        lights["sun"] = _add_light("Sunset_Sun", "SUN", (-12, 10, 5), (81, 0, 138), energy=4.4, color=(1.0, 0.46, 0.15), angle_deg=1.6)

    elif preset == "night_moonlight_lantern":
        sky = _build_gradient_sky(nt, (0.015, 0.04, 0.16, 1.0), (0.035, 0.09, 0.28, 1.0), (0.06, 0.14, 0.34, 1.0), (0.01, 0.02, 0.06, 1.0), strength=0.55)
        lights.update(sky)
        lights["moon"] = _add_light("Moon_Key", "SUN", (8, -6, 12), (52, 0, 35), energy=1.15, color=(0.45, 0.66, 1.0), angle_deg=2.2)
        lights["lantern"] = _add_light("Lantern_Warm", "POINT", (0.0, 0.0, 0.75), (0, 0, 0), energy=130.0, color=(1.0, 0.58, 0.16), size=0.18)

    elif preset == "interior_warm_pool":
        sky = _build_gradient_sky(nt, (0.012, 0.015, 0.024, 1.0), (0.015, 0.018, 0.028, 1.0), (0.018, 0.020, 0.030, 1.0), (0.008, 0.010, 0.014, 1.0), strength=0.35)
        lights.update(sky)
        lights["overhead_pool"] = _add_light("Warm_Pool_Spot", "SPOT", (0.0, 0.0, 3.0), (0, 0, 0), energy=360.0, color=(1.0, 0.80, 0.45), size=0.25, spot_deg=56)

    elif preset in ("pink_cell", "pink_cell_contrast"):
        sky = _build_gradient_sky(nt, (0.06, 0.18, 0.42, 1.0), (0.14, 0.32, 0.58, 1.0), (0.35, 0.52, 0.72, 1.0), (0.04, 0.06, 0.08, 1.0), strength=0.40)
        lights.update(sky)
        lights["sun"] = _add_light("Key_Sun", "SUN", (6, -4, 8), (58, 0, 36), energy=4.2, color=(1.0, 0.96, 0.90))
        lights["cell_ceiling"] = _add_light("Cell_Neon", "AREA", (0.0, 1.8, 3.15), (0, 0, 0), energy=140, color=(1.0, 0.78, 0.88), size=1.4, size_y=0.35)
        lights["pink_bounce"] = _add_light("Pink_GI_Bounce", "AREA", (0.0, 2.9, 1.4), (90, 0, 0), energy=95, color=(1.0, 0.30, 0.62), size=2.4, size_y=2.0)
        lights["hall_cool"] = _add_light("Hallway_Cool", "AREA", (0.0, -2.8, 3.3), (0, 0, 0), energy=160, color=(0.68, 0.86, 1.0), size=3.2, size_y=1.2)
        lights["vol_box"] = add_volumetric_box("Volumetric_Box_Cell", location=(0.0, 1.8, 1.7), scale=(2.3, 2.0, 1.7), density=0.022, anisotropy=0.68)

    elif preset in ("pachinko_alley", "neon_alley_night"):
        sky = _build_gradient_sky(nt, (0.02, 0.04, 0.14, 1.0), (0.035, 0.065, 0.20, 1.0), (0.05, 0.08, 0.24, 1.0), (0.015, 0.02, 0.06, 1.0), strength=0.60)
        lights.update(sky)
        lights["window_warm"] = _add_light("Ticket_Window_Warm", "AREA", (0.0, 4.2, 1.45), (90, 0, 0), energy=240, color=(1.0, 0.66, 0.24), size=1.3, size_y=0.9)
        lights["neon_blue"] = _add_light("Alley_Neon_Blue", "AREA", (-1.8, -1.5, 2.8), (65, 0, -45), energy=95, color=(0.25, 0.62, 1.0), size=1.2, size_y=1.8)
        lights["neon_pink"] = _add_light("Alley_Neon_Pink", "POINT", (1.6, 0.5, 2.3), (0, 0, 0), energy=65, color=(1.0, 0.22, 0.58), size=0.4)

    elif preset == "storm_ocean":
        sky = _build_gradient_sky(nt, (0.02, 0.05, 0.20, 1.0), (0.05, 0.12, 0.36, 1.0), (0.10, 0.22, 0.48, 1.0), (0.02, 0.04, 0.14, 1.0), strength=0.65)
        lights.update(sky)
        lights["sun"] = _add_light("Storm_Key", "SUN", (6, -6, 10), (48, 0, 32), energy=1.6, color=(0.65, 0.80, 1.0), angle_deg=8.0)
        lights["deck_lantern"] = _add_light("Deck_Lantern", "POINT", (0.0, 0.0, 1.8), (0, 0, 0), energy=160.0, color=(1.0, 0.68, 0.22), size=0.25)

    elif preset == "underwater_caustics":
        sky = _build_gradient_sky(nt, (0.08, 0.38, 0.52, 1.0), (0.04, 0.22, 0.34, 1.0), (0.02, 0.12, 0.22, 1.0), (0.01, 0.06, 0.12, 1.0), strength=0.75)
        lights.update(sky)
        caustic_spot = _add_light("Caustics_Sun", "SPOT", (0.0, -1.0, 8.0), (14, 0, 0), energy=1200.0, color=(0.62, 0.94, 1.0), size=0.1, spot_deg=65)
        caustic_spot.data.use_nodes = True
        lnt = caustic_spot.data.node_tree
        em = lnt.nodes.get("Emission")
        if em:
            tc = lnt.nodes.new("ShaderNodeTexCoord")
            vor = lnt.nodes.new("ShaderNodeTexVoronoi")
            vor.feature = "DISTANCE_TO_EDGE"
            vor.inputs["Scale"].default_value = 9.0
            ramp = lnt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
            ramp.color_ramp.elements[1].position = 0.16; ramp.color_ramp.elements[1].color = (0.18, 0.45, 0.58, 1.0)
            lnt.links.new(tc.outputs["Normal"], vor.inputs["Vector"])
            lnt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
            lnt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        lights["caustics"] = caustic_spot

    else:
        sky = _build_gradient_sky(nt, (0.06, 0.24, 0.72, 1.0), (0.20, 0.50, 0.88, 1.0), (0.76, 0.86, 0.95, 1.0), (0.06, 0.08, 0.10, 1.0), strength=0.72)
        lights.update(sky)
        lights["sun"] = _add_light("Day_Sun", "SUN", (8, -8, 12), (50, 0, 38), energy=3.6, color=(1.0, 0.95, 0.88))

    return lights
