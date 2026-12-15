import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
from mathutils import Vector
import materials
import assets_common as ac
import zone_main_complex


def _bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (
        min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts),
        max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts),
    )


def run_tests():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials.create_material_library()
    trees = ac.create_tree_prototypes(mats)

    col = zone_main_complex.build_zone_main_complex(mats, trees)
    assert col.name == "Z2_Main_Complex"
    names = {o.name for o in col.objects}

    required = [
        "Dexin_Main", "Dexin_Dome", "Dexin_ArchWindow", "Dexin_North_ArchWindow",
        "Dexin_Slogan_Top", "Dexin_Slogan_Bottom", "Dexin_Plaque",
        "Dexin_North_Plaque_Hexin", "Dexin_North_Plaque_Yongxin",
        "Dexin_GlassLink_West", "Dexin_GlassLink_East",
        "Wing_W1_Huixin", "Wing_E1_Zhixin", "Wing_E1_Inner_Plaque_Zhixin",
        "Return_Corridor_W1_W2", "Return_Corridor_E1_E2",
        "Huixin_Pergola", "Zhixin_Pergola",
        "Wing_W2_Hexin", "Wing_E2_Yongxin",
        "Wing_W3_Zhili", "Wing_E3_Zhixing",
        "Zhixing_Telecom_Tower",
    ]
    for r in required:
        assert r in names, f"Missing Zone 2 object: {r}"

    # Verify Row 3 (Zhili & Zhixing) are detached freestanding wings with clear Central N-S Avenue gap
    for forbidden in ("Central_Skybridge", "Row3_Central_Bridge", "Outer_Link_W2_W3", "Outer_Link_E2_E3"):
        assert forbidden not in names, f"Row 3 must be freestanding (no {forbidden})"

    # Verify Dome dimensions & height
    db = _bbox(bpy.data.objects["Dexin_Dome"])
    dome_diam_x = db[3] - db[0]
    dome_diam_y = db[4] - db[1]
    assert 7.8 <= dome_diam_x <= 9.5 and 7.8 <= dome_diam_y <= 9.5, f"Dome diameter off: {(dome_diam_x, dome_diam_y)}"
    assert 32.0 <= db[5] <= 37.5, f"Dome apex height off: {db[5]:.2f}"

    # Verify courtyard clearance between Row 1, Row 2, and Row 3 (no overlapping wing footprints)
    w1 = _bbox(bpy.data.objects["Wing_W1_Huixin"])
    w2 = _bbox(bpy.data.objects["Wing_W2_Hexin"])
    w3 = _bbox(bpy.data.objects["Wing_W3_Zhili"])
    e3 = _bbox(bpy.data.objects["Wing_E3_Zhixing"])
    assert (w2[1] - w1[4]) >= 20.0, f"Row1-Row2 courtyard clearance too small: {w2[1] - w1[4]:.2f}"
    assert (w3[1] - w2[4]) >= 20.0, f"Row2-Row3 courtyard clearance too small: {w3[1] - w2[4]:.2f}"
    assert (e3[0] - w3[3]) >= 28.0, f"Central avenue gap between detached Zhili & Zhixing too narrow: {e3[0] - w3[3]:.2f}"

    # Verify Dexin sits cleanly between W1/E1 X-bounds without body collision
    dx = _bbox(bpy.data.objects["Dexin_Main"])
    e1 = _bbox(bpy.data.objects["Wing_E1_Zhixin"])
    assert w1[3] <= dx[0] + 0.5 and dx[3] <= e1[0] + 0.5, f"Dexin/Wing X collision: W1={w1[3]}, DX={(dx[0], dx[3])}, E1={e1[0]}"

    # Verify vertical plaques exist for all key wings + Dexin North towers + inner Zhixin
    plaques = [o for o in col.objects if "Plaque" in o.name]
    assert len(plaques) >= 10, f"Expected >=10 plaques, got {len(plaques)}: {[o.name for o in plaques]}"

    print(f"PASS test_zone2_complex ({len(col.objects)} objects in Z2)")


if __name__ == "__main__":
    run_tests()
