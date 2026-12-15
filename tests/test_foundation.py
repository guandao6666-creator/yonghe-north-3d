import os
import sys
import math

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
import config
import materials


def run_tests():
    # 1. Origin & deskewed coordinate conversion
    ox, oy = config.px_to_xy(442.0, 1024.0)
    assert abs(ox) < 1e-6 and abs(oy) < 1e-6, f"Origin mismatch: {(ox, oy)}"

    # Verify 2.9 deg CW deskew straightens the east wall (596, 1025) -> (550, 85)
    ex_s, ey_s = config.px_to_xy(596.0, 1025.0)
    ex_n, ey_n = config.px_to_xy(550.0, 85.0)
    assert abs(ex_n - ex_s) < 2.5, f"East wall not deskewed: south X={ex_s:.2f}, north X={ex_n:.2f}"
    assert ey_n > 450.0, f"North extent too small: {ey_n:.2f}"

    # Verify Dexin bbox conversion
    x1, y1, x2, y2 = config.bbox_px_to_m(404, 796, 474, 848)
    assert x1 < x2 and y1 < y2
    assert 33.0 < (x2 - x1) < 38.0, f"Dexin width unexpected: {x2 - x1:.2f}"
    assert 24.0 < (y2 - y1) < 29.0, f"Dexin depth unexpected: {y2 - y1:.2f}"

    # 2. Fonts exist on disk
    for k in ("calligraphy", "plaque", "slogan"):
        assert k in config.FONTS, f"Missing font key {k}"
        assert os.path.isfile(config.FONTS[k]), f"Font missing on disk: {config.FONTS[k]}"

    # 3. Elevation stacking (anti Z-fighting)
    e = config.ELEV
    assert e["pond_bed"] < e["water"] < e["road"] < e["ground"] < e["lawn"] < e["plaza"] < e["track"] < e["marking"], f"Elevation order invalid: {e}"

    # 4. Building names & zones present (drone-verified ground truth)
    for k in ("center", "w1", "e1", "w2", "e2", "w3", "e3", "north_canteen"):
        assert k in config.BUILDING_NAMES and len(config.BUILDING_NAMES[k]) >= 3
    assert config.BUILDING_NAMES["w2"] == "和馨楼" and config.BUILDING_NAMES["e2"] == "永馨楼"
    assert len(config.ZONES["north_center"]["dorms_cn"]) == 4
    assert "dorms_nw" not in config.ZONES, "Off-campus NW apartments must not be in campus config"

    # 5. PBR material library
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials.create_material_library()
    required_mats = [
        "Mat_RedBrick_Tile", "Mat_RedBrick_Dark", "Mat_Granite_Beige", "Mat_Granite_Dark",
        "Mat_Gold_Sign", "Mat_White_Sign", "Mat_Dome_Metal", "Mat_Glass_Teal",
        "Mat_Window_Frame", "Mat_Interior_Dark", "Mat_Plaster_White", "Mat_Stainless_Steel",
        "Mat_Bronze_Lamp", "Mat_Rusty_Pergola", "Mat_Track_Rubber", "Mat_Turf_Green",
        "Mat_Concrete_Light", "Mat_Concrete_Dark", "Mat_Asphalt", "Mat_Water_Pond",
        "Mat_Roof_Tile_Red", "Mat_Roof_Grey", "Mat_Flag_Red", "Mat_Flag_Blue",
        "Mat_Flag_Yellow", "Mat_Foliage_Cedar", "Mat_Foliage_Camphor", "Mat_Foliage_Willow",
        "Mat_Foliage_Blossom", "Mat_Bark", "Mat_Lotus_Leaf", "Mat_Solar_Blue",
        "Mat_Bulletin_Red", "Mat_Black_Iron", "Mat_Roof_Tar", "Mat_Terracotta_Rim",
        "Mat_Court_Terracotta", "Mat_Carport_Teal", "Mat_Cream_Facade", "Mat_LED_Screen",
    ]
    for mname in required_mats:
        assert mname in mats, f"Missing material: {mname}"
        m = mats[mname]
        assert m.node_tree is not None
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        assert bsdf is not None, f"Material {mname} missing Principled BSDF"

    # 6. Blender 5.3.1 Worlds
    w_aft, w_sun = materials.setup_worlds()
    assert bpy.context.scene.world == w_aft
    for w in (w_aft, w_sun):
        sky = next((n for n in w.node_tree.nodes if n.type == "TEX_SKY"), None)
        assert sky is not None, f"World {w.name} missing Sky Texture"
        assert sky.sky_type == "MULTIPLE_SCATTERING", f"Wrong sky_type: {sky.sky_type}"

    print(f"PASS test_foundation ({len(mats)} materials, 2 worlds verified)")


if __name__ == "__main__":
    run_tests()
