"""Zone 4 & 5: NE Square Courtyard Halls (Canteen & Hexin Building with Arched Window),
NE Twin Bars & Sports Court, 12 North Dormitory Bars with White South Balconies &
Solar Water-Heater Arrays, North Perimeter Bar, Internal Roads & Campus Perimeter Walls."""
import math
import random
import bpy
import bmesh
import config
import assets_common as ac
from zone_main_complex import _build_arch_window


def _build_dorm_bar(
    name: str,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    floors: int,
    floor_h: float,
    flat_roof_only: bool,
    mats: dict,
    props: dict,
    col: bpy.types.Collection,
    solar_start_idx: int,
) -> tuple[bpy.types.Object, int]:
    """Build a 6F North Yonghe dark red-brick dormitory bar with south white open balconies,
    north corridor windows, red-brown pitched roof ridge, and instanced solar heaters."""
    mat_list = [
        mats["Mat_RedBrick_Dark"],      # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Plaster_White"],      # 2
        mats["Mat_Stainless_Steel"],    # 3
        mats["Mat_Window_Frame_Dark"],  # 4
        mats["Mat_Glass_Teal"],         # 5
        mats["Mat_Interior_Dark"],      # 6
        mats["Mat_Roof_Tile_Red"],      # 7
        mats["Mat_Roof_Grey"],          # 8
    ]
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    total_h = floors * floor_h
    balc_d = 1.55

    # Base plinth
    ac._add_bm_box(bm, (cx, cy, 0.30), (w + 0.14, d + 0.14, 0.60), 1)
    # Main dark red-brick core (recessed behind south balconies)
    core_d = d - balc_d
    core_cy = y_min + balc_d + core_d * 0.5
    ac._add_bm_box(bm, (cx, core_cy, 0.60 + (total_h - 0.60) * 0.5), (w, core_d, total_h - 0.60), 0)
    # White plaster south balcony back-wall liner (distinctive bright south facade in aerial-gate.jpg)
    ac._add_bm_box(bm, (cx, y_min + balc_d - 0.04, 0.60 + (total_h - 0.60) * 0.5), (w - 0.8, 0.08, total_h - 0.65), 2)
    # End gable walls full depth
    for ex in (x_min + 0.28, x_max - 0.28):
        ac._add_bm_box(bm, (ex, cy, 0.60 + (total_h - 0.60) * 0.5), (0.56, d, total_h - 0.60), 0)

    # Rhythmic balcony bays (approx 16 bays along ~70m bar)
    n_bays = max(10, int(round(w / 4.4)))
    bay_w = (w - 0.6) / n_bays
    for fl in range(floors):
        zf = fl * floor_h
        # Continuous balcony slab
        ac._add_bm_box(bm, (cx, y_min + balc_d * 0.5, zf + 0.11), (w - 0.3, balc_d, 0.22), 2)
        # Front balcony parapet & stainless rail (floors >= 1)
        if fl >= 1:
            ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.45), (w - 0.4, 0.18, 0.58), 2)
            ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.96), (w - 0.4, 0.06, 0.06), 3)
            ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 1.14), (w - 0.4, 0.06, 0.06), 3)
        for b in range(n_bays):
            bx0 = x_min + 0.3 + b * bay_w
            bmx = bx0 + bay_w * 0.5
            # White room-divider wing walls between balconies
            if b > 0:
                ac._add_bm_box(bm, (bx0, y_min + balc_d * 0.5, zf + floor_h * 0.5), (0.22, balc_d, floor_h), 2)
            # Sliding glass balcony door/window on south inner wall
            ac._add_framed_window(bm, (bmx, y_min + balc_d - 0.06, zf + 1.55), min(bay_w * 0.62, 2.3), 2.05, "SOUTH", 4, 5, 6, cols=2, rows=2)
            # North facade corridor windows (every bay)
            ac._add_framed_window(bm, (bmx, y_max + 0.03, zf + 1.75), min(bay_w * 0.54, 2.0), 1.55, "NORTH", 4, 5, 6, cols=2, rows=2)

    # Roof treatment: flat grey service deck + optional north red-brown pitched roof ridge
    ac._add_bm_box(bm, (cx, cy, total_h + 0.12), (w - 0.4, d - 0.4, 0.24), 8)
    for py_p in (y_min + 0.20, y_max - 0.20):
        ac._add_bm_box(bm, (cx, py_p, total_h + 0.55), (w, 0.38, 1.10), 0)
    for px_p in (x_min + 0.20, x_max - 0.20):
        ac._add_bm_box(bm, (px_p, cy, total_h + 0.55), (0.38, d, 1.10), 0)

    if not flat_roof_only:
        # Pitched red-brown tile roof ridge covering the north 45% of roof (clearly visible on satellite)
        ridge_d = d * 0.46
        ridge_cy = y_max - ridge_d * 0.5 - 0.3
        ridge_h = 2.35
        v0 = bm.verts.new((x_min + 0.2, ridge_cy - ridge_d * 0.5, total_h + 0.25))
        v1 = bm.verts.new((x_max - 0.2, ridge_cy - ridge_d * 0.5, total_h + 0.25))
        v2 = bm.verts.new((x_max - 0.2, ridge_cy + ridge_d * 0.5, total_h + 0.25))
        v3 = bm.verts.new((x_min + 0.2, ridge_cy + ridge_d * 0.5, total_h + 0.25))
        vr0 = bm.verts.new((x_min + 0.2, ridge_cy, total_h + 0.25 + ridge_h))
        vr1 = bm.verts.new((x_max - 0.2, ridge_cy, total_h + 0.25 + ridge_h))
        for verts_f in ((v0, v1, vr1, vr0), (v2, v3, vr0, vr1), (v3, v0, vr0), (v1, v2, vr1)):
            f = bm.faces.new(verts_f)
            f.material_index = 7

    obj = ac.finalize_bmesh(name, bm, mat_list, col)

    # Populate south flat roof deck with instanced solar water heaters
    idx = solar_start_idx
    if not flat_roof_only:
        n_solars = 12
        for k in range(n_solars):
            sx = x_min + 4.5 + (w - 9.0) * (k / max(1, n_solars - 1))
            sy = y_min + d * 0.28
            idx += 1
            ac.place_instance(props["solar_heater"], f"Solar_{idx:03d}", (sx, sy, total_h + 0.24), col)
    return obj, idx


def _build_courtyard_hall(
    name: str,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    floors: int,
    floor_h: float,
    mats: dict,
    col: bpy.types.Collection,
    with_hexin_arch: bool = False,
) -> bpy.types.Object:
    """Build a square hollow-courtyard (回-shaped) red-brick hall (NE1 Canteen / NE2 Hexin)."""
    mat_list = [
        mats["Mat_RedBrick_Tile"],      # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Window_Frame"],       # 2
        mats["Mat_Glass_Teal"],         # 3
        mats["Mat_Interior_Dark"],      # 4
        mats["Mat_Roof_Grey"],          # 5
        mats["Mat_Concrete_Light"],     # 6
        mats["Mat_Plaster_White"],      # 7
    ]
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    total_h = floors * floor_h
    ring_w = 13.0  # perimeter wing thickness around central open lightwell

    # Base plinth
    ac._add_bm_box(bm, (cx, cy, 0.35), (w + 0.2, d + 0.2, 0.70), 1)
    # 4 perimeter wings forming hollow square (回-shape)
    ac._add_bm_box(bm, (cx, y_min + ring_w * 0.5, 0.70 + (total_h - 0.70) * 0.5), (w, ring_w, total_h - 0.70), 0)
    ac._add_bm_box(bm, (cx, y_max - ring_w * 0.5, 0.70 + (total_h - 0.70) * 0.5), (w, ring_w, total_h - 0.70), 0)
    ac._add_bm_box(bm, (x_min + ring_w * 0.5, cy, 0.70 + (total_h - 0.70) * 0.5), (ring_w, d - 2 * ring_w, total_h - 0.70), 0)
    ac._add_bm_box(bm, (x_max - ring_w * 0.5, cy, 0.70 + (total_h - 0.70) * 0.5), (ring_w, d - 2 * ring_w, total_h - 0.70), 0)
    # Central courtyard paving
    ac._add_bm_box(bm, (cx, cy, 0.15), (w - 2 * ring_w, d - 2 * ring_w, 0.30), 6)

    # Grand stepped west boulevard entry portico
    ac._add_bm_box(bm, (x_min - 1.4, cy, 0.22), (2.8, 14.0, 0.44), 6)
    ac._add_bm_box(bm, (x_min - 1.2, cy, floor_h + 0.15), (2.6, 13.5, 0.50), 6)
    for dy in (-5.5, -2.0, 2.0, 5.5):
        ac._add_bm_box(bm, (x_min - 2.1, cy + dy, floor_h * 0.5), (0.65, 0.65, floor_h), 0)

    # Fenestration on all 4 exterior facades
    n_x = 8
    n_y = 8
    for fl in range(floors):
        zm = (fl + 0.54) * floor_h
        for i in range(n_x):
            wx = x_min + 3.0 + (w - 6.0) * (i + 0.5) / n_x
            ac._add_framed_window(bm, (wx, y_min - 0.03, zm), 3.6, 2.1, "SOUTH", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (wx, y_max + 0.03, zm), 3.6, 2.1, "NORTH", 2, 3, 4, cols=3, rows=2)
        for j in range(n_y):
            wy = y_min + 3.0 + (d - 6.0) * (j + 0.5) / n_y
            # Leave clear brick zones on Hexin west facade for 5F arched window AND 2F-4F vertical plaque
            skip_arch = with_hexin_arch and fl == floors - 1 and abs(wy - cy) < 5.5
            skip_plaque = with_hexin_arch and (1 <= fl <= 3) and abs(wy - (cy - 8.0)) < 3.2
            if not (skip_arch or skip_plaque):
                ac._add_framed_window(bm, (x_min - 0.03, wy, zm), 3.6, 2.1, "WEST", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (x_max + 0.03, wy, zm), 3.6, 2.1, "EAST", 2, 3, 4, cols=3, rows=2)

    # Roof deck & red-brick parapet
    ac._add_bm_box(bm, (cx, y_min + ring_w * 0.5, total_h + 0.12), (w - 0.5, ring_w - 0.5, 0.24), 5)
    ac._add_bm_box(bm, (cx, y_max - ring_w * 0.5, total_h + 0.12), (w - 0.5, ring_w - 0.5, 0.24), 5)
    ac._add_bm_box(bm, (x_min + ring_w * 0.5, cy, total_h + 0.12), (ring_w - 0.5, d - 2 * ring_w + 0.5, 0.24), 5)
    ac._add_bm_box(bm, (x_max - ring_w * 0.5, cy, total_h + 0.12), (ring_w - 0.5, d - 2 * ring_w + 0.5, 0.24), 5)
    for py_p in (y_min + 0.22, y_max - 0.22):
        ac._add_bm_box(bm, (cx, py_p, total_h + 0.60), (w, 0.44, 1.20), 0)
        ac._add_bm_box(bm, (cx, py_p, total_h + 1.25), (w + 0.12, 0.52, 0.12), 6)
    for px_p in (x_min + 0.22, x_max - 0.22):
        ac._add_bm_box(bm, (px_p, cy, total_h + 0.60), (0.44, d, 1.20), 0)
        ac._add_bm_box(bm, (px_p, cy, total_h + 1.25), (0.52, d + 0.12, 0.12), 6)

    obj = ac.finalize_bmesh(name, bm, mat_list, col)

    # Hexin Building signature arched central window & vertical gold plaque on WEST boulevard facade (corridor.jpg)
    if with_hexin_arch:
        _build_arch_window(
            "NE2_Hexin_ArchWindow",
            cx=cy,
            y_face=x_min - 0.06,
            z_base=(floors - 1) * floor_h + 0.2,
            radius=3.1,
            facing="WEST",
            mats=mats,
            col=col,
        )
        ac.create_3d_text(
            "NE2_Hexin_Plaque",
            config.BUILDING_NAMES["ne2"],
            "plaque",
            size=2.0,
            extrude=0.09,
            location=(x_min - 0.16, cy - 8.0, total_h * 0.62),
            rotation_deg=(90.0, 0.0, -90.0),
            mat=mats["Mat_Gold_Sign"],
            col=col,
            vertical=True,
        )
    return obj


def build_zone_north_living(mats: dict, trees: dict, props: dict) -> tuple[bpy.types.Collection, bpy.types.Collection]:
    """Build Zone 4 (NE Canteen, Hexin Building, NE Twin Bars & Sports Court) and
    Zone 5 (12 North Dormitory Bars, North Perimeter Bar, Internal Roads & Campus Walls)."""
    col_ne = ac.get_or_create_collection("Z4_NE_Halls")
    col_dorm = ac.get_or_create_collection("Z5_North_Dorms_And_Roads")
    ne = config.ZONES["ne_halls"]

    # 1. NE-1 South Square Hall: Canteen (3F = 13.5 m)
    x1, y1, x2, y2 = config.bbox_px_to_m(*ne["ne1_canteen_px"])
    _build_courtyard_hall("NE1_Canteen", x1, y1, x2, y2, floors=3, floor_h=4.5, mats=mats, col=col_ne, with_hexin_arch=False)

    # 2. NE-2 North Square Hall: Hexin Building (5F = 19.5 m, arched window + vertical gold 和馨楼)
    x1, y1, x2, y2 = config.bbox_px_to_m(*ne["ne2_hexin_px"])
    _build_courtyard_hall("NE2_Hexin", x1, y1, x2, y2, floors=5, floor_h=3.9, mats=mats, col=col_ne, with_hexin_arch=True)

    # 3. NE-3 & NE-5 Twin Red-Ridge Bars flanking NE-4 Green Sports Court
    solar_idx = 0
    for bname, key in (("NE3_SouthBar", "ne3_south_bar_px"), ("NE5_NorthBar", "ne5_north_bar_px")):
        bx1, by1, bx2, by2 = config.bbox_px_to_m(*ne[key])
        # Keep clear of Central-North dorms east edge (x >= 2.0)
        bx1 = max(bx1, 2.5)
        _, solar_idx = _build_dorm_bar(bname, bx1, by1, bx2, by2, floors=5, floor_h=3.5, flat_roof_only=False, mats=mats, props=props, col=col_ne, solar_start_idx=solar_idx)

    cx1, cy1, cx2, cy2 = config.bbox_px_to_m(*ne["ne4_green_court_px"])
    cx1 = max(cx1, 2.5)
    bm_ct = bmesh.new()
    cw, cd = cx2 - cx1, cy2 - cy1
    ccx, ccy = 0.5 * (cx1 + cx2), 0.5 * (cy1 + cy2)
    z_t = config.ELEV["track"]
    z_m = config.ELEV["marking"]
    ac._add_bm_box(bm_ct, (ccx, ccy, z_t - 0.03), (cw, cd, 0.06), 0)
    ac._add_bm_box(bm_ct, (ccx, ccy + cd * 0.44, z_m), (cw * 0.90, 0.14, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx, ccy - cd * 0.44, z_m), (cw * 0.90, 0.14, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx - cw * 0.45, ccy, z_m), (0.14, cd * 0.88, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx + cw * 0.45, ccy, z_m), (0.14, cd * 0.88, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx, ccy, z_m), (0.14, cd * 0.88, 0.01), 1)
    ac.finalize_bmesh("NE4_SportsCourt", bm_ct, [mats["Mat_Turf_Green"], mats["Mat_White_Sign"]], col_ne)

    # 4. Central-North 7 Student Dormitory Bars (Dorm_CN_1..7)
    for i, px_box in enumerate(config.ZONES["dorms_cn"], 1):
        dx1, dy1, dx2, dy2 = config.bbox_px_to_m(*px_box)
        # Keep neatly west of central boulevard (x <= -12.0)
        dx2 = min(dx2, -12.0)
        _, solar_idx = _build_dorm_bar(
            f"Dorm_CN_{i}", dx1, dy1, dx2, dy2,
            floors=6, floor_h=3.4, flat_roof_only=(i == 1),
            mats=mats, props=props, col=col_dorm, solar_start_idx=solar_idx,
        )

    # 5. Far-NW 5 Student Dormitory Bars (Dorm_NW_1..5, north of running track)
    for i, px_box in enumerate(config.ZONES["dorms_nw"], 1):
        dx1, dy1, dx2, dy2 = config.bbox_px_to_m(*px_box)
        dx2 = min(dx2, -96.0)
        _, solar_idx = _build_dorm_bar(
            f"Dorm_NW_{i}", dx1, dy1, dx2, dy2,
            floors=6, floor_h=3.4, flat_roof_only=False,
            mats=mats, props=props, col=col_dorm, solar_start_idx=solar_idx,
        )

    # 6. Far-North Long Perimeter Bar (3 clean segments across campus north edge)
    nx1, ny1, nx2, ny2 = config.bbox_px_to_m(*config.ZONES["north_perimeter_bar_px"])
    bm_nb = bmesh.new()
    seg_w = (nx2 - nx1 - 12.0) / 3.0
    for s in range(3):
        sx0 = nx1 + s * (seg_w + 6.0)
        sx1 = sx0 + seg_w
        scx, scy = 0.5 * (sx0 + sx1), 0.5 * (ny1 + ny2)
        sd = ny2 - ny1
        sh = 14.5
        ac._add_bm_box(bm_nb, (scx, scy, sh * 0.5), (seg_w, sd, sh), 0)
        ac._add_bm_box(bm_nb, (scx, scy, sh + 0.45), (seg_w + 0.2, sd + 0.2, 0.90), 3)
        for fl in range(4):
            zm = (fl + 0.52) * 3.5
            for k in range(10):
                wx = sx0 + 3.0 + (seg_w - 6.0) * (k + 0.5) / 10.0
                ac._add_framed_window(bm_nb, (wx, ny1 - 0.03, zm), 2.8, 1.8, "SOUTH", 1, 2, 4, cols=2, rows=2)
    ac.finalize_bmesh(
        "North_Perimeter_Bar",
        bm_nb,
        [mats["Mat_RedBrick_Dark"], mats["Mat_Window_Frame_Dark"], mats["Mat_Glass_Teal"], mats["Mat_Roof_Tile_Red"], mats["Mat_Interior_Dark"]],
        col_dorm,
    )

    # 7. Campus Internal Spine Roads & Paved Walkways (non-overlapping, strictly clear of 300m track)
    bm_rd = bmesh.new()
    z_p = config.ELEV["plaza"]
    # Central N-S spine boulevard between dorms & NE halls (x: -11.5..+2.0, y: 162..452)
    ac._add_bm_box(bm_rd, (-4.75, 307.0, z_p - 0.03), (13.5, 290.0, 0.06), 0)
    # West N-S dorm service road strictly north of running track (x: -95.25..-82.75, y: 292..452)
    ac._add_bm_box(bm_rd, (-89.0, 372.0, z_p - 0.03), (12.5, 160.0, 0.06), 0)
    # E-W cross avenue strictly east of track fence (x: -82.0..+75.0, y: 204.2..210.5), split cleanly around N-S spine
    ac._add_bm_box(bm_rd, (-46.75, 207.35, z_p - 0.03), (70.5, 6.3, 0.06), 0)
    ac._add_bm_box(bm_rd, (38.5, 207.35, z_p - 0.03), (73.0, 6.3, 0.06), 0)
    # NE south paved plaza abutting central spine & cross avenue with zero overlap (x: 2.0..75.0, y: 162..204.2)
    ac._add_bm_box(bm_rd, (38.5, 183.1, z_p - 0.03), (73.0, 42.2, 0.06), 0)
    ac.finalize_bmesh("Campus_Internal_Roads", bm_rd, [mats["Mat_Concrete_Light"]], col_dorm)

    # 8. Campus Perimeter Boundary Walls (West, North, East, and South flanking wings)
    per = config.ZONES["perimeter"]
    wx0, wx1, wy0, wy1 = per["x_min"], per["x_max"], per["y_min"], per["y_max"]
    wh = per["wall_h"]
    bm_w = bmesh.new()
    # West wall
    ac._add_bm_box(bm_w, (wx0, 0.5 * (wy0 + wy1), 0.55), (0.42, wy1 - wy0, 1.10), 0)
    ac._add_bm_box(bm_w, (wx0, 0.5 * (wy0 + wy1), wh - 0.15), (0.12, wy1 - wy0, 0.12), 1)
    # East divider wall (separating North Yonghe from Ciji High School)
    ac._add_bm_box(bm_w, (wx1, 0.5 * (wy0 + wy1), 0.55), (0.42, wy1 - wy0, 1.10), 0)
    ac._add_bm_box(bm_w, (wx1, 0.5 * (wy0 + wy1), wh - 0.15), (0.12, wy1 - wy0, 0.12), 1)
    # North boundary wall
    ac._add_bm_box(bm_w, (0.5 * (wx0 + wx1), wy1, wh * 0.5), (wx1 - wx0, 0.45, wh), 0)
    # South boundary walls flanking Main Gate (x: -178..-23.5 and +23.5..+78.5)
    for sx0, sx1 in ((wx0, -23.5), (23.5, wx1)):
        ac._add_bm_box(bm_w, (0.5 * (sx0 + sx1), wy0, 0.55), (sx1 - sx0, 0.42, 1.10), 0)
        ac._add_bm_box(bm_w, (0.5 * (sx0 + sx1), wy0, wh - 0.15), (sx1 - sx0, 0.12, 0.12), 1)
    # Periodic brick piers along east & west walls
    for py in range(int(wy0), int(wy1) + 1, 14):
        ac._add_bm_box(bm_w, (wx0, float(py), wh * 0.52), (0.65, 0.65, wh + 0.15), 0)
        ac._add_bm_box(bm_w, (wx1, float(py), wh * 0.52), (0.65, 0.65, wh + 0.15), 0)
    ac.finalize_bmesh("Campus_Perimeter_Walls", bm_w, [mats["Mat_RedBrick_Tile"], mats["Mat_Black_Iron"]], col_dorm)

    # 9. Boulevard & East Boundary Camphor Trees
    rng = random.Random(505)
    t_idx = 0
    for ty in range(215, 445, 16):
        for tx in (0.5, wx1 - 3.5):
            t_idx += 1
            sc = rng.uniform(0.95, 1.22)
            ac.place_instance(trees["camphor"], f"Tree_Living_{t_idx:02d}", (tx, float(ty), 0.02), col_dorm, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    return col_ne, col_dorm
