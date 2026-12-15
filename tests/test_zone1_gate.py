import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import bpy
from mathutils import Vector
import config
import materials
import assets_common as ac
import zone_gate_plaza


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

    col = zone_gate_plaza.build_zone_gate_plaza(mats, trees, props)
    assert col.name == "Z1_Gate_And_Plaza"
    names = {o.name for o in col.objects}

    required = [
        "Campus_Ground", "Beihuan_Road",
        "Gate_SignWall", "Gate_Text_Title", "Gate_Text_Signature",
        "Gate_Scissor", "Gate_Guardhouse",
        "Entry_ReflectingPool", "Entry_HedgeIsland",
        "Pond_Heart_West", "Pond_Heart_East",
        "Plaza_FlagPaving", "Plaza_FlagPlinth", "Plaza_Text_Motto", "Flagpole_Center",
    ]
    for r in required:
        assert r in names, f"Missing Zone 1 object: {r}"

    # Verify heart ponds sit on opposite X sides and water sits below ground/plaza (no Z-fighting)
    pw = _bbox(bpy.data.objects["Pond_Heart_West"])
    pe = _bbox(bpy.data.objects["Pond_Heart_East"])
    plaza = _bbox(bpy.data.objects["Plaza_FlagPaving"])
    assert pw[3] < -10.0 and pe[0] > 10.0, f"Heart ponds not on opposite sides: W={pw}, E={pe}"
    assert pw[5] < plaza[2], f"Pond water not below plaza paving: pond_z={pw[5]}, plaza_z={plaza[2]}"

    # Verify Chinese texts exist and are above ground
    for tname in ("Gate_Text_Title", "Gate_Text_Signature", "Plaza_Text_Motto"):
        obj = bpy.data.objects[tname]
        assert len(obj.data.vertices) > 100
        tb = _bbox(obj)
        assert tb[2] > 0.15, f"Text {tname} buried below ground: z={tb[2]}"

    # Count instanced props and vegetation
    bollards = [o for o in col.objects if o.name.startswith("Gate_Bollard_")]
    spheres = [o for o in col.objects if o.name.startswith("Gate_Sphere_")]
    lamps = [o for o in col.objects if o.name.startswith("Lamp_")]
    lotus = [o for o in col.objects if o.name.startswith("Lotus_")]
    assert len(bollards) >= 15, f"Expected >=15 bollards, got {len(bollards)}"
    assert len(spheres) >= 12, f"Expected >=12 spheres, got {len(spheres)}"
    assert len(lamps) >= 8, f"Expected >=8 bronze lamps, got {len(lamps)}"
    assert len(lotus) >= 80, f"Expected >=80 lotus pads in west heart pond, got {len(lotus)}"

    print(f"PASS test_zone1_gate ({len(col.objects)} objects in Z1)")


if __name__ == "__main__":
    run_tests()
