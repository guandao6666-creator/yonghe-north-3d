import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
import build_campus
import cameras_render


def run_tests():
    render_dir = os.path.join(PROJECT_ROOT, "renders_test")
    save_path = os.path.join(render_dir, "yonghe_north_test.blend")

    out_blend = build_campus.build_full_campus(
        save_path=save_path,
        render_dir=render_dir,
        samples=16,
        res_x=800,
        res_y=450,
    )
    assert os.path.isfile(out_blend), f"Missing saved blend: {out_blend}"
    size_mb = os.path.getsize(out_blend) / (1024 * 1024)
    assert size_mb >= 1.5, f"Blend file unexpectedly tiny: {size_mb:.2f} MB"

    # Verify all collections exist
    col_names = set(bpy.data.collections.keys())
    for req in (
        "Z1_Gate_And_Plaza", "Z2_Main_Complex", "Z3_Sports_And_West",
        "Z4_NE_Halls", "Z5_North_Dorms_And_Roads", "Cameras",
    ):
        assert req in col_names, f"Missing collection: {req}"

    # Verify Cycles GPU OptiX/CUDA activated
    assert bpy.context.scene.render.engine == "CYCLES"
    assert bpy.context.scene.cycles.device == "GPU"

    # Verify all 8 cameras rendered non-empty PNGs
    cam_names = [
        "Cam_01_Aerial_South", "Cam_02_Main_Gate", "Cam_03_Dexin_Plaza",
        "Cam_04_Teaching_Wings", "Cam_05_Sports_Track", "Cam_06_Top_Orthographic",
        "Cam_07_Dexin_North", "Cam_08_NE_Canteens_Dorms",
    ]
    for cname in cam_names:
        assert cname in bpy.data.objects, f"Missing camera: {cname}"
        png = os.path.join(render_dir, f"{cname}.png")
        assert os.path.isfile(png), f"Missing render output: {png}"
        assert os.path.getsize(png) > 30_000, f"Render looks blank/too small ({os.path.getsize(png)} B): {png}"

    print(f"PASS test_full_campus (blend={size_mb:.2f} MB, 8 renders verified)")


if __name__ == "__main__":
    run_tests()
