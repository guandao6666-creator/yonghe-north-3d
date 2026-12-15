import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
import materials
import assets_common as ac


def _world_bbox(objs):
    from mathutils import Vector
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != "MESH" or not o.data.vertices:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def run_tests():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials.create_material_library()
    col = ac.get_or_create_collection("TestAssets")

    # 1. Horizontal Chinese calligraphy sign
    sign = ac.create_3d_text(
        "TestSign", "固始永和高级中学", "calligraphy",
        size=0.95, extrude=0.06,
        location=(0.0, 0.0, 2.0), rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"], col=col, vertical=False,
    )
    assert sign.type == "MESH" and len(sign.data.vertices) > 500, f"Text mesh too small: {len(sign.data.vertices)}"
    sx1, sy1, sz1, sx2, sy2, sz2 = _world_bbox([sign])
    assert (sx2 - sx1) > 3.5 and (sz2 - sz1) > 0.5 and (sy2 - sy1) > 0.04, f"Bad horizontal world dims: {(sx2-sx1, sy2-sy1, sz2-sz1)}"

    # 2. Vertical Chinese plaque
    plaque = ac.create_3d_text(
        "TestPlaque", "德馨楼", "plaque",
        size=1.8, extrude=0.08,
        location=(10.0, 0.0, 14.0), rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"], col=col, vertical=True,
    )
    assert plaque.type == "MESH" and len(plaque.data.vertices) > 200
    px1, py1, pz1, px2, py2, pz2 = _world_bbox([plaque])
    assert (pz2 - pz1) > (px2 - px1) * 1.5, f"Vertical plaque not taller than wide: {(px2-px1, pz2-pz1)}"

    # 3. Solid red-brick stair tower with cornice molding & stone-coped parapet (zhili.jpg / aerial-gate.jpg)
    tower_objs = ac.build_stair_tower(
        "TestTower", center_x=25.0, center_y=0.0, width=7.5, depth=15.0,
        floors=6, floor_h=3.8, mats=mats, col=col,
        front_facing="SOUTH", plaque_text="知行楼", plaque_side="RIGHT",
    )
    tx1, ty1, tz1, tx2, ty2, tz2 = _world_bbox(tower_objs)
    assert (tx2 - tx1) >= 7.5 + 0.15, f"Tower cornice X trim missing: {tx2 - tx1:.2f}"
    assert (ty2 - ty1) >= 15.0 + 0.15, f"Tower cornice Y trim missing: {ty2 - ty1:.2f}"
    assert tz2 >= 5.5 * 3.8, f"Tower height too short: {tz2:.2f}"

    # 4. Open-corridor 5F red-brick wing
    wing_objs = ac.build_open_corridor_wing(
        "TestWing", x_min=-30.0, y_min=20.0, x_max=20.0, y_max=36.0,
        floors=5, floor_h=3.8, mats=mats, col=col, corridor_side="SOUTH", num_bays=8,
    )
    wx1, wy1, wz1, wx2, wy2, wz2 = _world_bbox(wing_objs)
    assert abs(wx1 - (-30.0)) < 0.8 and abs(wx2 - 20.0) < 0.8, f"Wing X bounds off: {(wx1, wx2)}"
    assert abs(wy1 - 20.0) < 0.8 and abs(wy2 - 36.0) < 0.8, f"Wing Y bounds off: {(wy1, wy2)}"
    assert wz2 >= 5 * 3.8, f"Wing height too short: {wz2:.2f}"

    # 5. Instanced tree & prop prototypes
    trees = ac.create_tree_prototypes(mats)
    for k in ("cedar", "camphor", "willow", "blossom", "palm", "shrub_round", "shrub_burgundy"):
        assert k in trees and trees[k].type == "MESH" and len(trees[k].data.vertices) > 20
    props = ac.create_prop_prototypes(mats)
    for k in ("bronze_lamp", "solar_heater", "lotus_pad", "bollard", "stone_sphere", "car_silver", "ebike", "floodlight_pole"):
        assert k in props and props[k].type == "MESH" and len(props[k].data.vertices) > 12

    i1 = ac.place_instance(trees["camphor"], "Camphor_1", (0, 50, 0), col)
    i2 = ac.place_instance(trees["camphor"], "Camphor_2", (8, 50, 0), col, scale=(1.1, 1.1, 1.1), rot_z=1.2)
    assert i1.data is i2.data, "Tree instances do not share mesh data"

    print("PASS test_assets_common")


if __name__ == "__main__":
    run_tests()
