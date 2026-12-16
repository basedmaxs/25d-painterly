"""Konfigurasi Blender 9:16 (1080x1920 @30fps) v7 Painterly Engine — AgX High Contrast, Freestyle Ink, & Preview Mode."""
import os
import math
import bpy


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf_input(node, names, value):
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    return False


def configure_render_engine(
    scene,
    engine="CYCLES",
    width=1080,
    height=1920,
    fps=30,
    samples=28,
    use_gpu=False,
    exposure=-0.25,
    enable_ink_outlines=True,
    ink_thickness=1.2,
):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15

    scene.render.use_persistent_data = False
    scene.render.threads_mode = "AUTO"

    available = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}

    if engine.upper() == "CYCLES" and ("CYCLES" in available or not available):
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU" if use_gpu else "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.04
        scene.cycles.use_denoising = True
        if hasattr(scene.cycles, "denoiser"):
            try:
                scene.cycles.denoiser = "OPENIMAGEDENOISE"
            except Exception:
                pass
        if hasattr(scene.cycles, "denoising_input_passes"):
            try:
                scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            except Exception:
                pass
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.volume_bounces = 1
        scene.cycles.sample_clamp_indirect = 7.0
    else:
        eevee_id = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available else "BLENDER_EEVEE"
        scene.render.engine = eevee_id
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = samples
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = True
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True

    vs = scene.view_settings
    try:
        vs.view_transform = "Standard"
    except TypeError:
        pass

    agx_active = False
    try:
        vs.view_transform = "AgX"
        agx_active = (vs.view_transform == "AgX")
    except TypeError:
        try:
            vs.view_transform = "Filmic"
        except TypeError:
            vs.view_transform = "Standard"

    look_candidates = (
        ("AgX - Punchy", "AgX - High Contrast", "AgX - Medium High Contrast", "None")
        if agx_active
        else ("High Contrast", "Medium High Contrast", "None")
    )
    for look_name in look_candidates:
        try:
            vs.look = look_name
            if vs.look == look_name:
                break
        except TypeError:
            continue

    vs.exposure = float(exposure)
    vs.gamma = 1.0

    if enable_ink_outlines:
        from .ink_outline import setup_freestyle_ink_outlines
        setup_freestyle_ink_outlines(scene, thickness=ink_thickness)

    print(
        f"[COLOR] Blender {bpy.app.version_string} | "
        f"Engine: {scene.render.engine} | "
        f"View: {vs.view_transform} | Look: {vs.look} | Exp: {vs.exposure:.2f} | Ink: {enable_ink_outlines}",
        flush=True,
    )


def setup_compositor(scene, glare_threshold=1.35, glare_mix=-0.50, saturation=1.10, contrast=4.0):
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.location = (-420, 0)

    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (-140, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = glare_threshold
    glare.size = 7
    glare.mix = glare_mix

    bc = tree.nodes.new("CompositorNodeBrightContrast")
    bc.location = (110, 0)
    bc.inputs["Bright"].default_value = 0.0
    bc.inputs["Contrast"].default_value = float(contrast)

    hsv = tree.nodes.new("CompositorNodeHueSat")
    hsv.location = (330, 0)
    hsv.inputs["Saturation"].default_value = float(saturation)
    hsv.inputs["Value"].default_value = 1.0

    comp = tree.nodes.new("CompositorNodeComposite")
    comp.location = (560, 0)

    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], bc.inputs["Image"])
    tree.links.new(bc.outputs["Image"], hsv.inputs["Image"])
    tree.links.new(hsv.outputs["Image"], comp.inputs["Image"])
    return {"render_layers": rl, "glare": glare, "bright_contrast": bc, "hsv": hsv, "composite": comp}


def _sync_camera_from_markers(scene, frame):
    best_marker = None
    for m in scene.timeline_markers:
        if m.camera is not None and m.frame <= frame:
            if best_marker is None or m.frame >= best_marker.frame:
                best_marker = m
    if best_marker is not None and scene.camera != best_marker.camera:
        scene.camera = best_marker.camera


def render_frame_range_with_progress(
    scene,
    start_frame,
    end_frame,
    output_dir,
    prefix="frame_",
    per_frame_callback=None,
):
    os.makedirs(output_dir, exist_ok=True)
    total = max(1, end_frame - start_frame + 1)
    for idx, f in enumerate(range(start_frame, end_frame + 1), start=1):
        _sync_camera_from_markers(scene, f)
        scene.frame_set(f)
        if per_frame_callback is not None:
            per_frame_callback(f)
        out_file = os.path.join(output_dir, f"{prefix}{f:04d}.png")
        scene.render.filepath = out_file
        bpy.ops.render.render(write_still=True)
        pct = (idx / total) * 100.0
        cam_name = scene.camera.name if scene.camera else "None"
        print(
            f"[PROGRESS] Frame {f:04d} ({idx}/{total} - {pct:.1f}%) [{cam_name}] -> {os.path.basename(out_file)}",
            flush=True,
        )


def render_preview_contact_sheet(
    scene,
    shots,
    out_dir,
    per_frame_callback=None,
    tile_w=360,
    tile_h=640,
    preview_samples=12,
):
    os.makedirs(out_dir, exist_ok=True)
    scene.render.resolution_x = tile_w
    scene.render.resolution_y = tile_h
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = preview_samples

    rendered = []
    for idx, shot in enumerate(shots, start=1):
        mid_f = (int(shot["start_frame"]) + int(shot["end_frame"])) // 2
        _sync_camera_from_markers(scene, mid_f)
        scene.frame_set(mid_f)
        if per_frame_callback is not None:
            per_frame_callback(mid_f)
        tile_path = os.path.join(out_dir, f"shot_{idx:02d}_f{mid_f:04d}.png")
        scene.render.filepath = tile_path
        bpy.ops.render.render(write_still=True)
        rendered.append((idx, shot["id"], mid_f, tile_path))
        print(f"[PREVIEW] Shot {idx:02d}/{len(shots)} (f{mid_f:04d}) -> {shot['id']}", flush=True)

    sheet_path = os.path.join(out_dir, "preview_contact_sheet.png")
    try:
        from PIL import Image, ImageDraw
        cols = min(6, max(1, len(rendered)))
        rows = math.ceil(len(rendered) / float(cols))
        sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)
        for i, (idx, sid, mid_f, tpath) in enumerate(rendered):
            r, c = divmod(i, cols)
            img = Image.open(tpath).convert("RGB").resize((tile_w, tile_h))
            x0, y0 = c * tile_w, r * tile_h
            sheet.paste(img, (x0, y0))
            draw.rectangle([x0, y0, x0 + tile_w, y0 + 30], fill=(10, 10, 14))
            draw.text((x0 + 8, y0 + 8), f"#{idx:02d} f{mid_f} {sid[:26]}", fill=(255, 225, 90))
        sheet.save(sheet_path)
        print(f"[PREVIEW] Contact sheet tersimpan: {sheet_path}", flush=True)
    except Exception as exc:
        print(f"[PREVIEW][WARN] Gagal menggabungkan contact sheet ({exc}).", flush=True)
    return sheet_path
