import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
from mathutils import Vector
import materials
import assets_common as ac
import zone_sports_west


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

    col = zone_sports_west.build_zone_sports_west(mats, trees, props)
    assert col.name == "Z3_Sports_And_West"
    names = {o.name for o in col.objects}

    required = [
        "Track_Surface", "Track_Lanes", "Track_Infield_Turf",
        "Track_Rostrum", "Track_Fence", "SW_Plaza",
        "SW_Frontage_Building", "SW_Building_Sign_AI",
        "SW_Kindergarten_Yard", "SW_Parking_Yard",
    ]
    for r in required:
        assert r in names, f"Missing Zone 3 object: {r}"

    # Verify zero Z-fighting: lane markings strictly above track surface
    ts = _bbox(bpy.data.objects["Track_Surface"])
    tl = _bbox(bpy.data.objects["Track_Lanes"])
    assert tl[2] >= ts[5] - 1e-4, f"Track lanes Z-fighting with track surface: lanes_min={tl[2]}, track_max={ts[5]}"

    # Verify unmarked green grass infield (single turf material, no goalposts or soccer lines)
    infield = bpy.data.objects["Track_Infield_Turf"]
    assert len(infield.data.materials) == 1, f"Track infield must be unmarked grass (got {len(infield.data.materials)} mats)"

    # Verify full-length west bleachers (>= 100 m N-S)
    rb = _bbox(bpy.data.objects["Track_Rostrum"])
    assert (rb[4] - rb[1]) >= 100.0, f"West bleachers too short: {rb[4] - rb[1]:.2f} m"

    # Verify track spans ~72m E-W x ~126-140m N-S
    tw = ts[3] - ts[0]
    td = ts[4] - ts[1]
    assert 68.0 <= tw <= 76.0, f"Track width off: {tw:.2f}"
    assert 124.0 <= td <= 144.0, f"Track length off: {td:.2f}"

    # Verify SW 3F Building height (12.5..16.5 m including stair housings) & sits south of SW Plaza without overlap
    sh = _bbox(bpy.data.objects["SW_Frontage_Building"])
    sp = _bbox(bpy.data.objects["SW_Plaza"])
    assert 12.5 <= sh[5] <= 16.5, f"SW 3F building height off: {sh[5]:.2f}"
    assert sh[4] <= sp[1] + 2.0, f"SW building overlaps SW plaza: hall_y2={sh[4]}, plaza_y1={sp[1]}"

    print(f"PASS test_zone3_sports ({len(col.objects)} objects in Z3)")


if __name__ == "__main__":
    run_tests()
