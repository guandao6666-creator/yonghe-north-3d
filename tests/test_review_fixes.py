"""TDD regression tests reproducing all 10 Critical & Important findings from final review."""
import math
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
import zone_main_complex
import zone_sports_west
import zone_north_living
import cameras_render
import build_campus


def _bbox(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (
        min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts),
        max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts),
    )


def test_01_dexin_arch_tangency(mats):
    """Critical #1: Arch ring segments must align tangentially to the semicircle (no sawtooth)."""
    col = ac.get_or_create_collection("T_Arch")
    arch = zone_main_complex._build_arch_window("TestArch", 0.0, 89.0, 19.5, 3.05, "SOUTH", mats, col)
    # Every vertex of the outer ring (radius 3.05, thickness 0.16) must stay within [2.90, 3.22] of center (0, 19.5)
    # A sawtooth radial segment sticks out to ~3.05 + 0.30 = 3.35+!
    max_r = 0.0
    for v in arch.data.vertices:
        r = math.hypot(v.co.x - 0.0, v.co.z - 19.5)
        if r > max_r:
            max_r = r
    assert max_r <= 3.16, f"Sawtooth arch ring sticks out radially: max_r={max_r:.3f} (expected <=3.16)"


def test_02_gate_forecourt_exposed():
    """Critical #2: North sidewalk must NOT bury gate forecourt apron/markings/bollards."""
    road = bpy.data.objects["Beihuan_Road"]
    # Check no concrete sidewalk face (mat_idx=1) sits inside gate forecourt X in [-24, 24], Y in [-10, -2.5] above Z=0.03
    for poly in road.data.polygons:
        if poly.material_index == 1:
            c = road.matrix_world @ poly.center
            if -24.0 < c.x < 24.0 and -9.8 < c.y < -2.6 and c.z > 0.03:
                raise AssertionError(f"Sidewalk buries gate forecourt at {c}")
    bollard = bpy.data.objects["Gate_Bollard_01"]
    sphere = bpy.data.objects["Gate_Sphere_01"]
    assert bollard.location.z >= 0.015, f"Bollard sunk below forecourt: z={bollard.location.z}"
    assert sphere.location.z >= 0.015, f"Stone sphere pedestal sunk: z={sphere.location.z}"


def test_03_roads_clear_of_track_and_no_coplanar_plaza():
    """Critical #3: Internal roads must not cut through 300m track; plaza paving must not overlap."""
    roads = bpy.data.objects["Campus_Internal_Roads"]
    tb = _bbox(bpy.data.objects["Track_Surface"])
    for poly in roads.data.polygons:
        c = roads.matrix_world @ poly.center
        if (tb[0] < c.x < tb[3]) and (tb[1] < c.y < tb[4]):
            raise AssertionError(f"Campus_Internal_Roads cuts through Track_Surface at {c}")

    # Check Plaza_FlagPaving has no two distinct top faces at exact Z=0.04 overlapping at y=61.6
    plaza = bpy.data.objects["Plaza_FlagPaving"]
    top_at_seam = [
        p for p in plaza.data.polygons
        if p.material_index == 0 and p.normal.z > 0.9 and abs((plaza.matrix_world @ p.center).x) < 10.0
    ]
    # Check Y intervals of top slabs do not overlap
    y_spans = []
    for p in top_at_seam:
        ys = [(plaza.matrix_world @ plaza.data.vertices[vi].co).y for vi in p.vertices]
        y_spans.append((min(ys), max(ys)))
    y_spans.sort()
    for i in range(len(y_spans) - 1):
        assert y_spans[i][1] <= y_spans[i + 1][0] + 1e-4, f"Overlapping plaza slabs in Y: {y_spans}"


def test_04_heart_pond_lawn_zero_water_intrusion():
    """Critical #4: Zero lawn vertices from Campus_Ground may protrude inside either heart pond."""
    ground = bpy.data.objects["Campus_Ground"]
    west_pts = zone_gate_plaza._heart_points(-44.5, 24.5, 17.5, 15.0, n=56, rot_deg=-8.0)
    east_pts = zone_gate_plaza._heart_points(51.0, 22.0, 20.0, 16.5, n=56, rot_deg=6.0)
    # Shrink check polygon slightly inward (-0.15m) to allow exact shared boundary vertices
    west_in = zone_gate_plaza._heart_points(-44.5, 24.5, 17.2, 14.7, n=56, rot_deg=-8.0)
    east_in = zone_gate_plaza._heart_points(51.0, 22.0, 19.7, 16.2, n=56, rot_deg=6.0)
    intruding = 0
    for poly in ground.data.polygons:
        if poly.material_index == 1 and poly.normal.z > 0.5:
            for vi in poly.vertices:
                v = ground.matrix_world @ ground.data.vertices[vi].co
                if zone_gate_plaza._point_in_poly(v.x, v.y, west_in) or zone_gate_plaza._point_in_poly(v.x, v.y, east_in):
                    intruding += 1
                    break
    assert intruding == 0, f"{intruding} lawn faces protrude inside heart pond water"


def test_05_skybridge_connects_row3():
    """Important #1: Central_Skybridge must connect across Row 3 (no 9m mid-air gap to W3/E3)."""
    assert "Row3_Central_Bridge" in bpy.data.objects, "Missing Row3_Central_Bridge connecting W3, Skybridge, and E3"
    rb = _bbox(bpy.data.objects["Row3_Central_Bridge"])
    w3 = _bbox(bpy.data.objects["Wing_W3_Zhili"])
    e3 = _bbox(bpy.data.objects["Wing_E3_Zhixing"])
    assert rb[0] <= w3[3] + 0.2 and rb[3] >= e3[0] - 0.2, f"Row3 bridge does not span W3..E3: rb={rb}, w3_x2={w3[3]}, e3_x1={e3[0]}"


def test_06_hexin_plaque_clear_of_windows():
    """Important #2: NE2_Hexin_Plaque must not collide with west-facade windows on NE2_Hexin."""
    pb = _bbox(bpy.data.objects["NE2_Hexin_Plaque"])
    hexin = bpy.data.objects["NE2_Hexin"]
    # Glass is mat_idx=3 on NE2_Hexin (check only west facade polygons near plaque X)
    for poly in hexin.data.polygons:
        if poly.material_index == 3 and poly.normal.x < -0.5:
            c = hexin.matrix_world @ poly.center
            if abs(c.x - pb[0]) < 1.0 and (pb[1] - 0.8 <= c.y <= pb[4] + 0.8) and (pb[2] - 0.8 <= c.z <= pb[5] + 0.8):
                raise AssertionError(f"NE2_Hexin west window glass intersects plaque at {c} (plaque Y=[{pb[1]:.2f},{pb[4]:.2f}] Z=[{pb[2]:.2f},{pb[5]:.2f}])")


def test_07_test_full_campus_does_not_overwrite_prod_blend():
    """Important #3: test_full_campus.py must write to a test blend path, not production yonghe_north.blend."""
    src = open(os.path.join(PROJECT_ROOT, "tests", "test_full_campus.py"), encoding="utf-8").read()
    assert 'os.path.join(PROJECT_ROOT, "yonghe_north.blend")' not in src, "test_full_campus.py overwrites production yonghe_north.blend"


def test_08_brick_shader_no_dead_noise_node(mats):
    """Important #4: Every ShaderNodeTexNoise in brick materials must have at least one outgoing link."""
    for mname in ("Mat_RedBrick_Tile", "Mat_RedBrick_Dark", "Mat_Granite_Beige"):
        nt = mats[mname].node_tree
        for n in nt.nodes:
            if n.type == "TEX_NOISE":
                linked = any(out.is_linked for out in n.outputs)
                assert linked, f"Unconnected dead ShaderNodeTexNoise in {mname}"


def test_09_create_3d_text_rejects_empty(mats):
    """Important #5: create_3d_text must raise RuntimeError if text produces empty geometry."""
    col = ac.get_or_create_collection("T_EmptyText")
    raised = False
    try:
        ac.create_3d_text("EmptySign", "   ", "plaque", 1.0, 0.05, (0, 0, 1), (90, 0, 0), mats["Mat_Gold_Sign"], col)
    except RuntimeError:
        raised = True
    assert raised, "create_3d_text did not raise RuntimeError on empty/whitespace text"


def test_10_camera_guards_and_cpu_fallback():
    """Important #6: Empty camera list must not crash render_all_cameras; invalid --only-cams raises ValueError."""
    res = cameras_render.render_all_cameras([], os.path.join(PROJECT_ROOT, "renders_test"), samples=8, res_x=64, res_y=64)
    assert res == []
    raised = False
    try:
        build_campus.build_full_campus(
            save_path=os.path.join(PROJECT_ROOT, "renders_test", "tmp_invalid_cam.blend"),
            render_dir=os.path.join(PROJECT_ROOT, "renders_test"),
            samples=8, res_x=64, res_y=64,
            only_cams=["NonExistent_Camera"],
        )
    except ValueError:
        raised = True
    assert raised, "build_full_campus did not reject unknown --only-cams name"


def run_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials.create_material_library()
    materials.setup_worlds()
    trees = ac.create_tree_prototypes(mats)
    props = ac.create_prop_prototypes(mats)
    zone_gate_plaza.build_zone_gate_plaza(mats, trees, props)
    zone_main_complex.build_zone_main_complex(mats, trees)
    zone_sports_west.build_zone_sports_west(mats, trees, props)
    zone_north_living.build_zone_north_living(mats, trees, props)

    tests = [
        ("01_dexin_arch_tangency", lambda: test_01_dexin_arch_tangency(mats)),
        ("02_gate_forecourt_exposed", test_02_gate_forecourt_exposed),
        ("03_roads_clear_of_track_and_no_coplanar_plaza", test_03_roads_clear_of_track_and_no_coplanar_plaza),
        ("04_heart_pond_lawn_zero_water_intrusion", test_04_heart_pond_lawn_zero_water_intrusion),
        ("05_skybridge_connects_row3", test_05_skybridge_connects_row3),
        ("06_hexin_plaque_clear_of_windows", test_06_hexin_plaque_clear_of_windows),
        ("07_test_full_campus_does_not_overwrite_prod_blend", test_07_test_full_campus_does_not_overwrite_prod_blend),
        ("08_brick_shader_no_dead_noise_node", lambda: test_08_brick_shader_no_dead_noise_node(mats)),
        ("09_create_3d_text_rejects_empty", lambda: test_09_create_3d_text_rejects_empty(mats)),
        ("10_camera_guards_and_cpu_fallback", test_10_camera_guards_and_cpu_fallback),
    ]
    failures = []
    for name, fn in tests:
        try:
            fn()
            print(f"  OK   {name}")
        except Exception as e:
            print(f"  FAIL {name}: {e}")
            failures.append(name)
    if failures:
        raise SystemExit(f"FAILED {len(failures)}/10 review regression tests: {failures}")
    print("PASS test_review_fixes (10/10 review regression checks passed)")


if __name__ == "__main__":
    run_all()
