"""
Perpustakaan Material Stylized Painterly PBR v7 (Terkalibrasi 20 Video Referensi):
- Warna kaya & jenuh (saturasi 38-60%) dengan variasi sapuan kuas prosedural & Ambient Occlusion dalam.
- Koordinat 3D `Object` -> ZERO pola garis zebra pada bukit/pematang!
"""
import os
import bpy
from .config import set_bsdf_input


def _new_material(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_ao_multiply(nt, color_socket, distance=0.65, strength=0.45):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = distance
    ao.location = (-80, 280)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = strength
    mix.location = (160, 180)
    nt.links.new(color_socket, mix.inputs[6])
    nt.links.new(ao.outputs["Color"], mix.inputs[7])
    return mix.outputs[2]


def _make_painterly_base(
    name,
    color_a,
    color_b,
    noise_scale=6.0,
    noise_detail=5.0,
    roughness=0.62,
    bump_strength=0.18,
    ao_strength=0.42,
    coat=0.0,
    metallic=0.0,
):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = noise_detail
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, 160)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = color_a
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = color_b
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    ao_col = _add_ao_multiply(nt, ramp.outputs["Color"], distance=0.70, strength=ao_strength)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.35 if coat == 0 else 0.6)

    if bump_strength > 0.001:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (150, -180)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_stylized_pbr(name, color, roughness=0.55, metallic=0.0, coat=0.0):
    c_dark = (max(0.0, color[0] * 0.78), max(0.0, color[1] * 0.78), max(0.0, color[2] * 0.80), 1.0)
    return _make_painterly_base(
        name, color_a=c_dark, color_b=color, noise_scale=9.0, noise_detail=4.0,
        roughness=roughness, bump_strength=0.08, ao_strength=0.38, coat=coat, metallic=metallic,
    )


def make_brick_pbr(
    name="Brick_Painterly",
    color1=(0.96, 0.34, 0.62, 1.0),
    color2=(0.86, 0.24, 0.52, 1.0),
    mortar=(0.24, 0.09, 0.16, 1.0),
    scale=4.5,
    mortar_size=0.028,
    roughness=0.74,
    bump_strength=0.35,
):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = color1
    brick.inputs["Color2"].default_value = color2
    brick.inputs["Mortar"].default_value = mortar
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Brick Width"].default_value = 0.52
    brick.inputs["Row Height"].default_value = 0.24
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    ao_col = _add_ao_multiply(nt, brick.outputs["Color"], distance=0.75, strength=0.45)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_concrete_glossy(name="Concrete_Glossy", base_color=(0.36, 0.42, 0.48, 1.0), roughness=0.22):
    return _make_painterly_base(
        name,
        color_a=(base_color[0] * 0.72, base_color[1] * 0.74, base_color[2] * 0.78, 1.0),
        color_b=base_color, noise_scale=3.2, roughness=roughness, bump_strength=0.10, ao_strength=0.50, coat=0.35,
    )


def make_wet_asphalt_neon(name="Wet_Asphalt_Neon"):
    return _make_painterly_base(
        name, color_a=(0.035, 0.042, 0.085, 1.0), color_b=(0.075, 0.088, 0.145, 1.0),
        noise_scale=4.0, roughness=0.11, bump_strength=0.14, ao_strength=0.55, coat=0.85,
    )


def make_painterly_wood(name="Wood_Painterly", dark=(0.24, 0.12, 0.05, 1.0), light=(0.56, 0.30, 0.12, 1.0), roughness=0.58):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 14.0, 2.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Distortion"].default_value = 0.8
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = light
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    ao_col = _add_ao_multiply(nt, ramp.outputs["Color"], distance=0.55, strength=0.42)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_painterly_rock(name="Rock_Painterly", dark=(0.14, 0.12, 0.15, 1.0), light=(0.36, 0.31, 0.34, 1.0)):
    return _make_painterly_base(
        name, color_a=dark, color_b=light, noise_scale=3.8, noise_detail=8.0, roughness=0.82, bump_strength=0.40, ao_strength=0.55,
    )


def make_paddy_water_pbr(
    name="Paddy_Water_Mirror",
    water_color=(0.025, 0.095, 0.105, 1.0),
    roughness=0.025,
    ripple_scale=12.0,
    ripple_strength=0.045,
):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = ripple_scale
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Distortion"].default_value = 0.4
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = water_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.08
    set_bsdf_input(bsdf, ["IOR"], 1.333)
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.92)
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.015)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = ripple_strength
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_stylized_ocean_water(name="Ocean_Painterly", deep_col=(0.04, 0.28, 0.52, 1.0), foam_col=(0.45, 0.82, 0.94, 1.0)):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 3.5
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.72
    ramp.color_ramp.elements[0].color = deep_col
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = foam_col
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.08
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], 0.85)
    return mat


def make_wet_surface_pbr(name="Wet_Mud_Painterly", dry_color=(0.24, 0.13, 0.065, 1.0), wet_color=(0.11, 0.055, 0.025, 1.0)):
    return _make_painterly_base(
        name, color_a=wet_color, color_b=dry_color, noise_scale=3.8, noise_detail=6.0,
        roughness=0.28, bump_strength=0.24, ao_strength=0.48, coat=0.65,
    )


def make_foliage_pbr(
    name="Foliage_Painterly",
    base_color=(0.09, 0.36, 0.05, 1.0),
    tip_color=(0.24, 0.62, 0.10, 1.0),
    roughness=0.52,
    bump_strength=0.14,
):
    return _make_painterly_base(
        name, color_a=base_color, color_b=tip_color, noise_scale=2.4, noise_detail=5.0,
        roughness=roughness, bump_strength=bump_strength, ao_strength=0.45,
    )


def make_bamboo_pbr(name="Bamboo_Painterly"):
    return make_painterly_wood(name, dark=(0.34, 0.22, 0.07, 1.0), light=(0.66, 0.48, 0.18, 1.0), roughness=0.46)


def make_soil_strata_pbr(name="Soil_Strata_Painterly"):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    jitter = nt.nodes.new("ShaderNodeMath")
    jitter.operation = "MULTIPLY_ADD"
    jitter.inputs[1].default_value = 0.07
    nt.links.new(noise.outputs["Fac"], jitter.inputs[0])
    nt.links.new(sep.outputs["Z"], jitter.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].position = 0.00; el[0].color = (0.14, 0.11, 0.24, 1.0)
    el[1].position = 0.24; el[1].color = (0.28, 0.22, 0.38, 1.0)
    e2 = el.new(0.48); e2.color = (0.58, 0.25, 0.11, 1.0)
    e3 = el.new(0.72); e3.color = (0.78, 0.50, 0.20, 1.0)
    e4 = el.new(0.88); e4.color = (0.22, 0.12, 0.06, 1.0)

    nt.links.new(jitter.outputs["Value"], ramp.inputs["Fac"])
    ao_col = _add_ao_multiply(nt, ramp.outputs["Color"], distance=0.5, strength=0.35)
    nt.links.new(ao_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.84

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_painterly_cloud(name="Cloud_Painterly", top_col=(0.96, 0.97, 1.0, 1.0), shadow_col=(0.62, 0.74, 0.90, 1.0)):
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20; ramp.color_ramp.elements[0].color = shadow_col
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = top_col
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.02)
    return mat


def make_metal_pbr(name="Metal_Painterly", base_color=(0.72, 0.56, 0.22, 1.0), roughness=0.28):
    return _make_painterly_base(
        name, color_a=(base_color[0] * 0.72, base_color[1] * 0.70, base_color[2] * 0.68, 1.0),
        color_b=base_color, noise_scale=12.0, roughness=roughness, bump_strength=0.06, ao_strength=0.40, metallic=0.88,
    )


def make_emissive_practical(name="Emissive_Practical", color=(1.0, 0.72, 0.25, 1.0), strength=5.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Color"].default_value = color
    emis.inputs["Strength"].default_value = strength
    nt.links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_image_sign_material(name, image_path, roughness=0.48, emission_strength=0.0):
    mat, nt, bsdf, _ = _new_material(name)
    tex = nt.nodes.new("ShaderNodeTexImage")
    if image_path and os.path.exists(image_path):
        img = bpy.data.images.load(image_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.25)
    if emission_strength > 0.0:
        set_bsdf_input(bsdf, ["Emission Strength"], emission_strength)
        if "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat
