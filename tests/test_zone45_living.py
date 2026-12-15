import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
from mathutils import Vector
import materials
import assets_common as ac
import zone_north_living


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
    props = ac.create_prop_prototypes(mats)

    col_ne, col_dorm = zone_north_living.build_zone_north_living(mats, trees, props)
    assert col_ne.name == "Z4_NE_Halls"
    assert col_dorm.name == "Z5_North_Dorms_And_Roads"

    ne_names = {o.name for o in col_ne.objects}
    for r in ("NE1_Canteen", "NE2_Hexin", "NE2_Hexin_Plaque", "NE2_Hexin_ArchWindow", "NE4_SportsCourt", "NE3_SouthBar", "NE5_NorthBar"):
        assert r in ne_names, f"Missing Z4 object: {r}"

    dorm_names = {o.name for o in col_dorm.objects}
    for i in range(1, 8):
        assert f"Dorm_CN_{i}" in dorm_names, f"Missing Dorm_CN_{i}"
    for i in range(1, 6):
        assert f"Dorm_NW_{i}" in dorm_names, f"Missing Dorm_NW_{i}"
    assert "North_Perimeter_Bar" in dorm_names
    assert "Campus_Perimeter_Walls" in dorm_names
    assert "Campus_Internal_Roads" in dorm_names

    # Verify positive N-S courtyard clearance (>= 10 m) between all adjacent dorm bars
    for prefix, count in (("Dorm_CN_", 7), ("Dorm_NW_", 5)):
        boxes = [_bbox(bpy.data.objects[f"{prefix}{i}"]) for i in range(1, count + 1)]
        for i in range(count - 1):
            gap = boxes[i + 1][1] - boxes[i][4]
            assert gap >= 10.0, f"Overlap/tight gap between {prefix}{i+1} and {prefix}{i+2}: {gap:.2f} m"

    # Verify >= 100 instanced solar water heaters sharing mesh data
    solars = [o for o in col_dorm.objects if o.name.startswith("Solar_")]
    assert len(solars) >= 100, f"Expected >=100 solar heaters, got {len(solars)}"
    assert all(s.data is solars[0].data for s in solars), "Solar heaters are not instanced"

    print(f"PASS test_zone45_living (Z4={len(col_ne.objects)}, Z5={len(col_dorm.objects)}, solars={len(solars)})")


if __name__ == "__main__":
    run_tests()
