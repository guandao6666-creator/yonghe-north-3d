"""Cycles OptiX GPU setup and 8 architectural verification cameras for North Yonghe High School."""
import os
import bpy
from mathutils import Vector
import assets_common as ac


def configure_cycles_optix(
    scene: bpy.types.Scene,
    samples: int = 96,
    res_x: int = 1920,
    res_y: int = 1080,
) -> str:
    """Configure Blender 5.3.1 Cycles with OptiX GPU (RTX 5060) and OpenImageDenoise."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.preview_samples = 16
    scene.cycles.use_preview_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.preview_denoiser = "OPTIX"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Prefer AgX view transform if present in color management
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            continue
    scene.view_settings.exposure = -0.10

    backend_used = "CPU"
    scene.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs is not None:
        cp = prefs.preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = backend
                cp.get_devices()
                gpu_devs = [d for d in cp.devices if d.type == backend]
                if gpu_devs:
                    for d in cp.devices:
                        d.use = (d.type == backend)
                    scene.cycles.device = "GPU"
                    backend_used = backend
                    break
            except Exception:
                continue
    return backend_used


def _create_targeted_camera(
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    col: bpy.types.Collection,
    lens: float = 28.0,
    ortho: bool = False,
    ortho_scale: float = 540.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.clip_start = 0.2
    cam_data.clip_end = 2500.0
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = location
    direction = Vector(target) - Vector(location)
    if ortho and abs(direction.x) < 1e-4 and abs(direction.y) < 1e-4:
        cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    else:
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    return cam_obj


def setup_cameras() -> list[bpy.types.Object]:
    """Create 8 dedicated architectural verification cameras matching drone video & reference angles."""
    col = ac.get_or_create_collection("Cameras")
    cams = [
        _create_targeted_camera(
            "Cam_01_Aerial_South",
            location=(12.0, -124.0, 82.0),
            target=(-18.0, 128.0, 8.0),
            col=col,
            lens=31.0,
        ),
        _create_targeted_camera(
            "Cam_02_Main_Gate",
            location=(-2.5, -39.0, 4.2),
            target=(-2.5, 22.0, 8.8),
            col=col,
            lens=31.0,
        ),
        _create_targeted_camera(
            "Cam_03_Dexin_Plaza",
            location=(22.5, 31.0, 20.0),
            target=(-1.0, 86.0, 11.8),
            col=col,
            lens=25.0,
        ),
        _create_targeted_camera(
            "Cam_04_Teaching_Wings",
            location=(45.5, 125.0, 7.2),
            target=(62.5, 152.0, 13.5),
            col=col,
            lens=26.0,
        ),
        _create_targeted_camera(
            "Cam_05_Sports_Track",
            location=(-86.0, 54.0, 46.0),
            target=(-130.0, 185.0, 4.0),
            col=col,
            lens=26.0,
        ),
        _create_targeted_camera(
            "Cam_06_Top_Orthographic",
            location=(-48.0, 220.0, 620.0),
            target=(-48.0, 220.0, 0.0),
            col=col,
            ortho=True,
            ortho_scale=500.0,
        ),
        _create_targeted_camera(
            "Cam_07_Dexin_North",
            location=(0.0, 196.0, 25.5),
            target=(0.0, 115.0, 14.5),
            col=col,
            lens=26.0,
        ),
        _create_targeted_camera(
            "Cam_08_NE_Canteens_Dorms",
            location=(-48.0, 165.0, 68.0),
            target=(12.0, 305.0, 6.0),
            col=col,
            lens=26.0,
        ),
    ]
    bpy.context.scene.camera = cams[0]
    return cams


def render_all_cameras(
    cameras: list[bpy.types.Object],
    output_dir: str,
    samples: int = 96,
    res_x: int = 1600,
    res_y: int = 900,
) -> list[str]:
    """Render all cameras with Cycles OptiX into output_dir and return saved PNG paths."""
    if not cameras:
        return []
    os.makedirs(output_dir, exist_ok=True)
    scene = bpy.context.scene
    backend = configure_cycles_optix(scene, samples=samples, res_x=res_x, res_y=res_y)
    saved: list[str] = []
    for cam in cameras:
        scene.camera = cam
        if cam.data.type == "ORTHO":
            scene.render.resolution_x = min(res_x, res_y)
            scene.render.resolution_y = int(min(res_x, res_y) * 1.45)
        else:
            scene.render.resolution_x = res_x
            scene.render.resolution_y = res_y
        out_png = os.path.join(output_dir, f"{cam.name}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        saved.append(out_png)
        print(f"RENDERED [{backend}]: {out_png}", flush=True)
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.camera = cameras[0]
    return saved
