"""Master entry script to build 固始县永和高级中学（北永和 / 本部）in Blender 5.3.1,
save yonghe_north.blend, and render 6 Cycles OptiX verification views."""
import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
import materials
import assets_common as ac
import zone_gate_plaza
import zone_main_complex
import zone_sports_west
import zone_north_living
import cameras_render


def build_full_campus(
    save_path: str,
    render_dir: str | None = None,
    samples: int = 96,
    res_x: int = 1920,
    res_y: int = 1080,
    only_cams: list[str] | None = None,
) -> str:
    """Reset scene, build all 5 campus zones + 6 cameras, save .blend, and optionally render."""
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = materials.create_material_library()
    materials.setup_worlds()
    trees = ac.create_tree_prototypes(mats)
    props = ac.create_prop_prototypes(mats)

    zone_gate_plaza.build_zone_gate_plaza(mats, trees, props)
    zone_main_complex.build_zone_main_complex(mats, trees)
    zone_sports_west.build_zone_sports_west(mats, trees, props)
    zone_north_living.build_zone_north_living(mats, trees, props)

    cameras = cameras_render.setup_cameras()
    cameras_render.configure_cycles_optix(bpy.context.scene, samples=samples, res_x=res_x, res_y=res_y)

    # Save clean packed .blend
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=save_path, compress=True)
    print(f"SAVED BLEND: {save_path} ({os.path.getsize(save_path) / (1024*1024):.2f} MB)", flush=True)

    if render_dir is not None:
        if only_cams:
            known = {c.name for c in cameras}
            unknown = [n for n in only_cams if n not in known]
            if unknown:
                raise ValueError(f"Unknown camera name(s) in only_cams: {unknown}. Known: {sorted(known)}")
            target_cams = [c for c in cameras if c.name in only_cams]
        else:
            target_cams = cameras
        cameras_render.render_all_cameras(target_cams, render_dir, samples=samples, res_x=res_x, res_y=res_y)

    return save_path


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Build North Yonghe High School in Blender 5.3.1")
    parser.add_argument("--out", default=os.path.join(PROJECT_ROOT, "yonghe_north.blend"))
    parser.add_argument("--renders", default=os.path.join(PROJECT_ROOT, "renders"))
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--res", default="1920x1080")
    parser.add_argument("--only-cams", default="")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    rw, rh = (int(x) for x in args.res.lower().split("x"))
    cam_filter = [s.strip() for s in args.only_cams.split(",") if s.strip()] or None
    build_full_campus(
        save_path=args.out,
        render_dir=None if args.skip_render else args.renders,
        samples=args.samples,
        res_x=rw,
        res_y=rh,
        only_cams=cam_filter,
    )
