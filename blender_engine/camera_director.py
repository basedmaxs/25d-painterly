"""
CameraDirector v7 (Bebas & Organik Anti-Template):
Mendukung `waypoints` & `look_at_waypoints` (Catmull-Rom spline), `orbit`, `track_object`,
Dutch Angle, Overhead 90°, Rack Focus DoF, Dual-Camera PERSP+ORTHO, Whip Pan, & Shake.
"""
import math
import bpy
from mathutils import Vector, Matrix


def _make_camera_obj(name, cam_type="PERSP"):
    cam_data = bpy.data.cameras.new(name=name)
    cam_data.type = cam_type
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    bpy.context.collection.objects.link(cam_obj)
    return cam_obj


def create_camera_rig(name="StoryCam"):
    persp_cam = _make_camera_obj(f"{name}_Persp", "PERSP")
    ortho_cam = _make_camera_obj(f"{name}_Ortho", "ORTHO")
    bpy.context.scene.camera = persp_cam
    return {"persp": persp_cam, "ortho": ortho_cam}


def _ease_out_expo(t):
    return 1.0 if t >= 1.0 else 1.0 - math.pow(2.0, -10.0 * t)


def _ease_in_out_cubic(t):
    return 4.0 * t * t * t if t < 0.5 else 1.0 - math.pow(-2.0 * t + 2.0, 3.0) / 2.0


def _catmull_rom_chain(points, t):
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n == 0:
        return Vector((0.0, 0.0, 0.0))
    if n == 1:
        return pts[0].copy()
    if n == 2:
        return pts[0].lerp(pts[1], max(0.0, min(1.0, t)))

    t_clamped = max(0.0, min(1.0, float(t)))
    seg_f = t_clamped * (n - 1)
    idx = min(n - 2, int(seg_f))
    u = seg_f - idx
    p0, p1, p2, p3 = pts[max(0, idx - 1)], pts[idx], pts[idx + 1], pts[min(n - 1, idx + 2)]
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * u + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3)


def compute_camera_quaternion(pos, target, roll_deg=0.0, up_vec=None):
    forward = target - pos
    forward = Vector((0.0, 1.0, 0.0)) if forward.length < 1e-6 else forward.normalized()
    ref_up = Vector(up_vec).normalized() if up_vec is not None else Vector((0.0, 0.0, 1.0))
    if abs(forward.dot(ref_up)) > 0.995:
        ref_up = Vector((0.0, 1.0, 0.0))
        if abs(forward.dot(ref_up)) > 0.995:
            ref_up = Vector((1.0, 0.0, 0.0))
    z_axis = -forward
    x_axis = forward.cross(ref_up).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot_mat = Matrix((x_axis, y_axis, z_axis)).transposed()
    if abs(roll_deg) > 1e-5:
        rot_mat = rot_mat @ Matrix.Rotation(math.radians(roll_deg), 3, "Z")
    return rot_mat.to_quaternion()


def get_camera_for_shot(cam_rig, shot):
    return cam_rig["ortho"] if str(shot.get("camera", {}).get("type", "PERSP")).upper() == "ORTHO" else cam_rig["persp"]


def get_active_camera_at_frame(cam_rig, shots, frame):
    for shot in shots:
        if shot["start_frame"] <= frame <= shot["end_frame"]:
            return get_camera_for_shot(cam_rig, shot), shot
    return cam_rig["persp"], shots[-1]


def animate_shots(scene, cam_rig, shots, fps=30):
    scene.timeline_markers.clear()
    transitions = []

    for shot in shots:
        s0, s1 = int(shot["start_frame"]), int(shot["end_frame"])
        dur = max(1, s1 - s0)
        cfg = shot["camera"]

        cam_type = str(cfg.get("type", "PERSP")).upper()
        cam_obj = get_camera_for_shot(cam_rig, shot)
        cam_data = cam_obj.data

        marker = scene.timeline_markers.new(f"CAM_{shot['id']}", frame=s0)
        marker.camera = cam_obj

        tr_in = shot.get("transition_in")
        if tr_in and tr_in.get("type") == "ghost_dissolve":
            transitions.append({
                "type": "ghost_dissolve",
                "at_frame": s0,
                "duration_frames": int(tr_in.get("duration_frames", 10)),
                "max_opacity": float(tr_in.get("max_opacity", 0.65)),
            })

        movement = cfg.get("movement", "dolly_in")
        waypoints = cfg.get("waypoints")
        look_waypoints = cfg.get("look_at_waypoints")
        p_from = Vector(cfg.get("from", (0.0, -3.5, 1.4)))
        p_to = Vector(cfg.get("to", p_from))
        look_from = Vector(cfg.get("look_at", (0.0, 0.0, 1.2)))
        look_to = Vector(cfg.get("look_at_to", look_from))
        arc_offset = Vector(cfg.get("arc_offset", (0.0, 0.0, 0.0)))
        up_vec = cfg.get("up_vec")
        track_obj_name = cfg.get("track_object")
        track_offset = Vector(cfg.get("track_offset", (0.0, 0.0, 1.1)))
        orbit_cfg = cfg.get("orbit")

        lens0, lens1 = float(cfg.get("lens", 28.0)), float(cfg.get("lens_to", cfg.get("lens", 28.0)))
        ortho0, ortho1 = float(cfg.get("ortho_scale", 5.0)), float(cfg.get("ortho_scale_to", cfg.get("ortho_scale", 5.0)))
        roll0, roll1 = float(cfg.get("roll_deg", 0.0)), float(cfg.get("roll_deg_to", cfg.get("roll_deg", 0.0)))
        zoom_dur = float(cfg.get("zoom_duration", 0.25))
        shake = cfg.get("shake")
        dof = cfg.get("dof")

        for f in range(s0, s1 + 1):
            local_t = (f - s0) / float(dur)
            if movement in ("crash_zoom", "whip_pan"):
                prog = _ease_out_expo(min(1.0, local_t / max(0.05, zoom_dur)))
            elif movement in ("dolly_in", "crane_out", "truck_parallax", "spline", "orbit"):
                prog = _ease_in_out_cubic(local_t)
            else:
                prog = local_t

            if waypoints and len(waypoints) >= 2:
                pos = _catmull_rom_chain(waypoints, prog)
            elif orbit_cfg:
                center = Vector(orbit_cfg.get("center", look_from))
                rad = float(orbit_cfg.get("radius", 3.2)) + (float(orbit_cfg.get("radius_to", orbit_cfg.get("radius", 3.2))) - float(orbit_cfg.get("radius", 3.2))) * prog
                az = math.radians(float(orbit_cfg.get("azimuth_from", -30.0)) + (float(orbit_cfg.get("azimuth_to", 30.0)) - float(orbit_cfg.get("azimuth_from", -30.0))) * prog)
                hz = float(orbit_cfg.get("height", 1.4)) + (float(orbit_cfg.get("height_to", orbit_cfg.get("height", 1.4))) - float(orbit_cfg.get("height", 1.4))) * prog
                pos = Vector((center.x + math.sin(az) * rad, center.y - math.cos(az) * rad, hz))
            else:
                pos = p_from.lerp(p_to, prog)
                if arc_offset.length > 1e-5:
                    pos = pos + arc_offset * math.sin(math.pi * prog)

            if track_obj_name and bpy.data.objects.get(track_obj_name) is not None:
                scene.frame_set(f)
                tgt = bpy.data.objects[track_obj_name].matrix_world.translation + track_offset
            elif look_waypoints and len(look_waypoints) >= 2:
                tgt = _catmull_rom_chain(look_waypoints, prog)
            else:
                tgt = look_from.lerp(look_to, prog)

            roll = roll0 + (roll1 - roll0) * prog
            if movement == "handheld_sway":
                t_sec = f / float(fps)
                pos.x += math.sin(t_sec * 1.6) * 0.045
                pos.z += math.cos(t_sec * 2.2) * 0.032
                roll += math.sin(t_sec * 1.9) * 0.65

            if shake and shake["start_frame"] <= f <= shake["end_frame"]:
                sdur = max(1, shake["end_frame"] - shake["start_frame"])
                amp = float(shake.get("intensity", 0.08)) * (1.0 - (f - shake["start_frame"]) / sdur)
                pos.x += math.sin(f * 3.9) * amp
                pos.z += math.cos(f * 4.7) * amp
                roll += math.sin(f * 5.3) * amp * 22.0

            cam_obj.location = pos
            cam_obj.rotation_quaternion = compute_camera_quaternion(pos, tgt, roll_deg=roll, up_vec=up_vec)
            cam_obj.keyframe_insert(data_path="location", frame=f)
            cam_obj.keyframe_insert(data_path="rotation_quaternion", frame=f)

            if cam_type == "ORTHO":
                cam_data.ortho_scale = ortho0 + (ortho1 - ortho0) * prog
                cam_data.keyframe_insert(data_path="ortho_scale", frame=f)
            else:
                cam_data.lens = lens0 + (lens1 - lens0) * prog
                cam_data.keyframe_insert(data_path="lens", frame=f)

            if dof:
                rack_s, rack_e = float(dof.get("rack_start", 0.0)), float(dof.get("rack_end", 1.0))
                rack_t = _ease_in_out_cubic(max(0.0, min(1.0, (local_t - rack_s) / max(1e-4, rack_e - rack_s))))
                dist0 = float(dof.get("focus_distance", (tgt - pos).length))
                dist1 = float(dof.get("focus_distance_to", dist0))
                fstop0 = float(dof.get("fstop", 2.2))
                fstop1 = float(dof.get("fstop_to", fstop0))
                cam_data.dof.use_dof = True
                cam_data.dof.focus_distance = dist0 + (dist1 - dist0) * rack_t
                cam_data.dof.aperture_fstop = fstop0 + (fstop1 - fstop0) * rack_t
                cam_data.dof.keyframe_insert(data_path="use_dof", frame=f)
                cam_data.dof.keyframe_insert(data_path="focus_distance", frame=f)
                cam_data.dof.keyframe_insert(data_path="aperture_fstop", frame=f)
            else:
                cam_data.dof.use_dof = False
                cam_data.dof.keyframe_insert(data_path="use_dof", frame=f)

    if shots:
        scene.camera = get_camera_for_shot(cam_rig, shots[0])
    return transitions
