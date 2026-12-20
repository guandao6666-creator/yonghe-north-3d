"""Cinematic 16:9 aerial drone flythrough setup & EEVEE Next RTX 5060 video renderer
for 固始县永和高级中学（北永和 / 本部）in Blender 5.3.1.

Usage:
  1) Setup & preview 4 keyframes (~6s total on RTX 5060):
     E:\\blender.exe --background --python-exit-code 1 --python render_drone_video.py -- --preview-keyframes
  2) Render full 12s 1920x1080 30fps H.264 MP4 (~5-6 min on RTX 5060):
     E:\\blender.exe --background --python-exit-code 1 --python render_drone_video.py -- --render-video
"""
import argparse
import math
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy


RIG_COLLECTION_NAME = "Cinematic_Drone_Rig"
WORLD_NAME = "World_Cinema_Golden"
COMP_TREE_NAME = "Cinema_Drone_Compositor"

# Smooth 7-point DJI Mavic 3 Pro style aerial orbit & reveal over North Yonghe
# Tuned for unobstructed framing: clears roadside trees, right-wing pergola, and crops empty periphery.
FLIGHT_POINTS = [
    (-2.0, -44.0, 14.0),    # 0  Establishing approach facing Main South Gate
    (18.0, 14.0, 26.0),     # 1  Climb over East Heart Pond & Reflecting Pool
    (70.0, 56.0, 62.0),     # 2  Hero flank pass over Dexin Dome
    (66.0, 170.0, 76.0),    # 3  East-side glide along teaching wings
    (20.0, 290.0, 62.0),    # 4  North swing over canteens & dormitories
    (-45.0, 262.0, 46.0),   # 5  Descend toward 300m track (NE corner)
    (-70.0, 108.0, 38.0),   # 6  Low sweep along south end of track & courts
    (-92.0, 40.0, 82.0),    # 7  Pull-back climb over West Heart Pond
    (-16.0, -114.0, 108.0), # 8  Grand golden-hour full-campus panorama
]

TARGET_POINTS = [
    (0.0, 18.0, 8.5),       # 0  Main South Gate & Entry Pool
    (0.0, 94.0, 15.0),      # 1  Dexin Tower facade & Flag Plaza
    (-4.0, 104.0, 14.0),    # 2  Dexin Dome & teaching wings
    (-10.0, 150.0, 8.0),    # 3  Central axis & teaching wings
    (-40.0, 215.0, 5.0),    # 4  Track from north (red track + green infield)
    (-95.0, 205.0, 3.0),    # 5  300m Track & playground centre
    (-95.0, 175.0, 3.0),    # 6  Track south end, bleachers & courts
    (-30.0, 120.0, 8.0),    # 7  Central campus axis
    (-22.0, 112.0, 8.0),    # 8  Full campus panorama centre
]

def _remove_collection_deep(name: str) -> None:
    col = bpy.data.collections.get(name)
    if col is None:
        return
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
            elif isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)
    bpy.data.collections.remove(col)


def _create_nurbs_curve(
    name: str,
    points: list[tuple[float, float, float]],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 36

    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, (x, y, z) in enumerate(points):
        spline.points[i].co = (x, y, z, 1.0)
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(points))

    curve_obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(curve_obj)
    return curve_obj


def _keyframe_follow_path(
    constraint: bpy.types.FollowPathConstraint,
    frame_start: int,
    frame_end: int,
) -> None:
    """Animate offset_factor 0 -> 1 with gentle cinematic Bezier ease-in/out."""
    constraint.use_fixed_location = True
    constraint.offset_factor = 0.0
    constraint.keyframe_insert(data_path="offset_factor", frame=frame_start)
    constraint.offset_factor = 1.0
    constraint.keyframe_insert(data_path="offset_factor", frame=frame_end)


def setup_golden_cinema_world(scene: bpy.types.Scene) -> bpy.types.World:
    """Create a rich golden-hour aerial sky (11.5 deg sun elevation) + distance mist settings."""
    if WORLD_NAME in bpy.data.worlds:
        bpy.data.worlds.remove(bpy.data.worlds[WORLD_NAME])
    world = bpy.data.worlds.new(WORLD_NAME)
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (420, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (180, 0)
    bg.inputs["Strength"].default_value = 0.130

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-160, 0)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.85)
    sky.sun_intensity = 1.10
    sky.sun_elevation = math.radians(11.5)
    sky.sun_rotation = math.radians(228.0)
    sky.altitude = 90.0
    sky.air_density = 1.35
    sky.aerosol_density = 2.25
    sky.ozone_density = 1.40

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Configure Mist pass for golden-hour atmospheric perspective
    world.mist_settings.start = 175.0
    world.mist_settings.depth = 520.0
    world.mist_settings.falloff = "QUADRATIC"

    scene.world = world
    for vl in scene.view_layers:
        vl.use_pass_mist = True
    return world


def setup_cinema_compositor(scene: bpy.types.Scene) -> None:
    """Configure Blender 5.3.1 CompositorNodeTree with Fog Glow + warm horizon haze."""
    if COMP_TREE_NAME in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[COMP_TREE_NAME])

    ng = bpy.data.node_groups.new(COMP_TREE_NAME, "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-560, 0)

    # Subtle golden-hour Fog Glow on sunlit glass & dome highlights
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (-240, 120)
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Fog Glow"
    if "Quality" in glare.inputs:
        try:
            glare.inputs["Quality"].default_value = "High"
        except Exception:
            pass
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.30
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.16
    if "Size" in glare.inputs:
        try:
            glare.inputs["Size"].default_value = 0.70
        except Exception:
            glare.inputs["Size"].default_value = 7

    # Soften distant horizon seam with subtle warm golden-hour atmospheric mist
    mist_scale = ng.nodes.new("ShaderNodeMath")
    mist_scale.operation = "MULTIPLY"
    mist_scale.location = (-240, -180)
    mist_scale.inputs[1].default_value = 0.42

    mix_haze = ng.nodes.new("ShaderNodeMix")
    mix_haze.data_type = "RGBA"
    mix_haze.blend_type = "MIX"
    mix_haze.location = (60, 40)
    mix_haze.inputs["B"].default_value = (0.95, 0.78, 0.58, 1.0)

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (340, 40)

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], mix_haze.inputs["A"])
    if "Mist" in rl.outputs:
        ng.links.new(rl.outputs["Mist"], mist_scale.inputs[0])
        ng.links.new(mist_scale.outputs["Value"], mix_haze.inputs["Factor"])
    else:
        mix_haze.inputs["Factor"].default_value = 0.0
    ng.links.new(mix_haze.outputs["Result"], out.inputs["Image"])

    scene.compositing_node_group = ng
    scene.render.use_compositing = True


def setup_drone_rig(
    scene: bpy.types.Scene,
    frame_start: int = 1,
    frame_end: int = 360,
    fps: int = 30,
) -> bpy.types.Object:
    """Create the smooth NURBS drone camera rig and set it as the active camera."""
    _remove_collection_deep(RIG_COLLECTION_NAME)
    col = bpy.data.collections.new(RIG_COLLECTION_NAME)
    scene.collection.children.link(col)

    flight_curve = _create_nurbs_curve("Drone_Flight_Path", FLIGHT_POINTS, col)
    target_curve = _create_nurbs_curve("Drone_Target_Path", TARGET_POINTS, col)

    target_empty = bpy.data.objects.new("Drone_Look_Target", None)
    target_empty.empty_display_type = "PLAIN_AXES"
    target_empty.empty_display_size = 4.0
    col.objects.link(target_empty)

    c_target = target_empty.constraints.new(type="FOLLOW_PATH")
    c_target.target = target_curve
    _keyframe_follow_path(c_target, frame_start, frame_end)

    cam_data = bpy.data.cameras.new("Cam_Drone_Cinema")
    cam_data.type = "PERSP"
    cam_data.lens = 28.0          # Crisp cinema drone wide-angle
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.25
    cam_data.clip_end = 2500.0
    cam_data.passepartout_alpha = 0.85

    cam_obj = bpy.data.objects.new("Cam_Drone_Cinema", cam_data)
    col.objects.link(cam_obj)

    c_cam_path = cam_obj.constraints.new(type="FOLLOW_PATH")
    c_cam_path.target = flight_curve
    _keyframe_follow_path(c_cam_path, frame_start, frame_end)

    c_track = cam_obj.constraints.new(type="TRACK_TO")
    c_track.target = target_empty
    c_track.track_axis = "TRACK_NEGATIVE_Z"
    c_track.up_axis = "UP_Y"

    scene.camera = cam_obj
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.frame_current = frame_start
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    return cam_obj


def configure_cinema_render(
    scene: bpy.types.Scene,
    samples: int = 48,
    res_x: int = 1920,
    res_y: int = 1080,
    fps: int = 30,
) -> str:
    """Configure Blender 5.3.1 EEVEE Next with Raytracing for fast cinema-grade 1080p MP4."""
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.eevee.taa_samples = 16
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False  # Keep aerial drone footage razor-sharp

    # AgX filmic color management
    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = -0.05

    # Default output configured for direct 16:9 H.264 MP4
    scene.render.fps = fps
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = 15
    return "BLENDER_EEVEE_RTX"


def main() -> None:
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(description="Setup & render 16:9 cinematic drone video")
    parser.add_argument("--blend", default=os.path.join(PROJECT_ROOT, "yonghe_north.blend"))
    parser.add_argument("--out-mp4", default=os.path.join(PROJECT_ROOT, "renders", "yonghe_north_drone_16x9.mp4"))
    parser.add_argument("--preview-dir", default=os.path.join(PROJECT_ROOT, "renders_drone_preview"))
    parser.add_argument("--frames", type=int, default=720, help="Total frames (720 = 24s @ 30fps)")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--res", default="1920x1080")
    parser.add_argument("--setup-only", action="store_true")
    parser.add_argument("--preview-keyframes", action="store_true")
    parser.add_argument("--render-video", action="store_true")
    args = parser.parse_args(argv)

    rw, rh = (int(x) for x in args.res.lower().split("x"))

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene

    setup_golden_cinema_world(scene)
    setup_drone_rig(scene, frame_start=1, frame_end=args.frames, fps=args.fps)
    setup_cinema_compositor(scene)
    backend = configure_cinema_render(scene, samples=args.samples, res_x=rw, res_y=rh, fps=args.fps)

    os.makedirs(os.path.dirname(os.path.abspath(args.out_mp4)), exist_ok=True)
    scene.render.filepath = args.out_mp4

    bpy.ops.wm.save_as_mainfile(filepath=args.blend, compress=True)
    print(f"SAVED CINEMA BLEND [{backend}]: {args.blend}", flush=True)

    if args.preview_keyframes:
        os.makedirs(args.preview_dir, exist_ok=True)
        key_frames = [1, int(args.frames * 0.30), int(args.frames * 0.65), args.frames]
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        times: list[float] = []
        for f in key_frames:
            scene.frame_set(f)
            out_png = os.path.join(args.preview_dir, f"v2_frame_{f:04d}.png")
            scene.render.filepath = out_png
            t0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            dt = time.perf_counter() - t0
            times.append(dt)
            print(f"PREVIEW FRAME {f:04d} [{backend}]: {dt:.2f}s -> {out_png}", flush=True)
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.filepath = args.out_mp4
        avg = sum(times[1:]) / max(1, len(times[1:]))
        est_min = (avg * args.frames) / 60.0
        print(f"BENCHMARK: steady-state ~{avg:.2f}s/frame -> {args.frames} frames ≈ {est_min:.1f} min", flush=True)

    if args.render_video:
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.filepath = args.out_mp4
        t0 = time.perf_counter()
        bpy.ops.render.render(animation=True)
        dt = time.perf_counter() - t0
        size_mb = os.path.getsize(args.out_mp4) / (1024 * 1024) if os.path.exists(args.out_mp4) else 0.0
        print(f"RENDERED VIDEO [{backend}]: {args.out_mp4} ({size_mb:.2f} MB) in {dt/60.0:.2f} min", flush=True)


if __name__ == "__main__":
    main()
