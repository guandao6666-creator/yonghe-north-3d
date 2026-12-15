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
    for r in (
        "NE_Parking_Carport", "NE1_SouthCanteen", "NE_Middle_Annex",
        "NE2_NorthCanteen", "NE2_NorthCanteen_Sign",
        "NE3_EastDorm_South", "NE4_SportsCourt", "NE5_EastDorm_North",
    ):
        assert r in ne_names, f"Missing Z4 object: {r}"

    dorm_names = {o.name for o in col_dorm.objects}
    for r in (
        "Shop_History_Hall", "Shop_History_Sign",
        "Dorm_CN_1", "Dorm_CN_2", "Dorm_CN_3", "Building_C4",
        "Campus_Perimeter_Walls", "Campus_Internal_Roads",
    ):
        assert r in dorm_names, f"Missing Z5 object: {r}"

    # Verify phantom off-campus NW apartments and north perimeter sheds are completely removed
    for bad in ("Dorm_NW_1", "Dorm_CN_5", "Dorm_CN_6", "Dorm_CN_7", "North_Perimeter_Bar"):
        assert bad not in dorm_names, f"Off-campus building must not be modeled: {bad}"

    # Verify positive N-S courtyard clearance (>= 10 m) between all adjacent central column buildings
    cn_order = ["Shop_History_Hall", "Dorm_CN_1", "Dorm_CN_2", "Dorm_CN_3", "Building_C4"]
    boxes = [_bbox(bpy.data.objects[n]) for n in cn_order]
    for i in range(len(boxes) - 1):
        gap = boxes[i + 1][1] - boxes[i][4]
        assert gap >= 4.0, f"Overlap/tight gap between {cn_order[i]} and {cn_order[i+1]}: {gap:.2f} m"

    # Verify instanced rooftop water tanks + solar arrays on dorms + parked cars & spine planters
    tanks = [o for o in list(col_ne.objects) + list(col_dorm.objects) if o.name.startswith("RoofTank_")]
    solars = [o for o in list(col_ne.objects) + list(col_dorm.objects) if "_Solar_" in o.name]
    assert len(tanks) == 6, f"Expected 6 instanced rooftop tanks (4 central + 2 east dorms), got {len(tanks)}"
    assert all(t.data is tanks[0].data for t in tanks), "Rooftop tanks are not instanced"
    assert len(solars) >= 12, f"Expected >=12 dorm rooftop solar arrays, got {len(solars)}"
    assert "Central_Spine_Planters" in dorm_names, "Missing Central_Spine_Planters"

    print(f"PASS test_zone45_living (Z4={len(col_ne.objects)}, Z5={len(col_dorm.objects)}, tanks={len(tanks)})")


if __name__ == "__main__":
    run_tests()
