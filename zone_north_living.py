"""Zone 4 & 5 (Drone-Verified Ground Truth):
- Z4_NE_Halls: Teacher Parking Lot + Curved Teal Carport, NE1 South Canteen (2F + veranda + solar + ducts),
  Middle 2F Annex + East Side Gate, NE2 North Canteen (日上餐饮, 2F + 1F concrete roof + HVAC bank),
  NE3 & NE5 East 6F Flat-Roof Dormitories flanking NE4 Fenced Mini Turf Football Pitch.
- Z5_North_Dorms_And_Roads: Terraced Campus Shop / History Hall (1F terrace + V-stairs + 2F shop),
  3 Red-Brick Central Dorms (5F/4F/4F) + 1 Cream 4F Building (C4) with flat tar/concrete roofs & tanks,
  Continuous Central N-S Avenue running into Dexin North Portal, and Exact Stepped Campus Perimeter Walls."""
import math
import random
import bpy
import bmesh
import config
import assets_common as ac


def _build_flat_dorm_bar(
    name: str,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    floors: int,
    floor_h: float,
    style: str,
    roof_type: str,
    blue_shed: bool,
    mats: dict,
    props: dict,
    col: bpy.types.Collection,
    tank_idx: int,
) -> tuple[bpy.types.Object, int]:
    """Build a flat-roofed Yonghe dormitory/institutional building with central projecting staircore,
    south white balconies (or uniform cream window bands), dark tar / concrete flat roof,
    rooftop stainless water tank, and optional small sky-blue rooftop shed (drone #05-#08/#17)."""
    facade_mat = mats["Mat_Cream_Facade"] if style == "cream" else mats["Mat_RedBrick_Dark"]
    roof_mat = mats["Mat_Roof_Grey"] if roof_type == "concrete" else mats["Mat_Roof_Tar"]
    mat_list = [
        facade_mat,                     # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Plaster_White"],      # 2
        mats["Mat_Stainless_Steel"],    # 3
        mats["Mat_Window_Frame_Dark"],  # 4
        mats["Mat_Glass_Teal"],         # 5
        mats["Mat_Interior_Dark"],      # 6
        roof_mat,                       # 7
        mats["Mat_Roof_Blue"],          # 8
        mats["Mat_Concrete_Light"],     # 9
        mats["Mat_AC_White"],           # 10
    ]
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    total_h = floors * floor_h
    balc_d = 1.50 if style == "brick" else 0.0

    # Base plinth
    ac._add_bm_box(bm, (cx, cy, 0.30), (w + 0.14, d + 0.14, 0.60), 1)

    # Main volume
    core_d = d - balc_d
    core_cy = y_min + balc_d + core_d * 0.5
    ac._add_bm_box(bm, (cx, core_cy, 0.60 + (total_h - 0.60) * 0.5), (w, core_d, total_h - 0.60), 0)

    if style == "brick":
        # White plaster south balcony back-wall liner + end gable walls + projecting central staircore
        ac._add_bm_box(bm, (cx, y_min + balc_d - 0.04, 0.60 + (total_h - 0.60) * 0.5), (w - 0.8, 0.08, total_h - 0.65), 2)
        for ex in (x_min + 0.28, x_max - 0.28):
            ac._add_bm_box(bm, (ex, cy, 0.60 + (total_h - 0.60) * 0.5), (0.56, d, total_h - 0.60), 0)
        # Central projecting staircore breaking south balcony bands + north shaft + rooftop penthouse (drone #06/#07/#17)
        ac._add_bm_box(bm, (cx, y_min + 0.65, total_h * 0.5 + 0.45), (4.6, 1.6, total_h + 0.9), 0)
        for fl_st in range(floors):
            ac._add_framed_window(bm, (cx, y_min - 0.16, (fl_st + 0.52) * floor_h), 2.1, 1.85, "SOUTH", 4, 5, 6, cols=2, rows=2)
        ac._add_bm_box(bm, (cx, y_max + 0.85, total_h * 0.5 + 0.5), (6.4, 2.2, total_h + 1.0), 0)
        ac._add_bm_box(bm, (cx, cy, total_h + 1.45), (6.4, 4.8, 2.7), 0)
        ac._add_bm_box(bm, (cx, cy, total_h + 2.86), (6.6, 5.0, 0.14), 7)

    n_bays = max(10, int(round(w / 4.4)))
    bay_w = (w - 0.6) / n_bays
    for fl in range(floors):
        zf = fl * floor_h
        if style == "brick":
            ac._add_bm_box(bm, (cx, y_min + balc_d * 0.5, zf + 0.11), (w - 0.3, balc_d, 0.22), 2)
            if fl >= 1:
                ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.45), (w - 0.4, 0.18, 0.58), 2)
                ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.96), (w - 0.4, 0.06, 0.06), 3)
                ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 1.14), (w - 0.4, 0.06, 0.06), 3)
            for b in range(n_bays):
                bx0 = x_min + 0.3 + b * bay_w
                bmx = bx0 + bay_w * 0.5
                if abs(bmx - cx) < 2.6:
                    continue  # leave clean central red-brick staircore break on south facade
                if b > 0:
                    ac._add_bm_box(bm, (bx0, y_min + balc_d * 0.5, zf + floor_h * 0.5), (0.22, balc_d, floor_h), 2)
                ac._add_framed_window(bm, (bmx, y_min + balc_d - 0.06, zf + 1.55), min(bay_w * 0.62, 2.3), 2.05, "SOUTH", 4, 5, 6, cols=2, rows=2)
                if abs(bmx - cx) > 3.5:
                    ac._add_framed_window(bm, (bmx, y_max + 0.03, zf + 1.75), min(bay_w * 0.54, 2.0), 1.55, "NORTH", 4, 5, 6, cols=2, rows=2)
                    if fl >= 1 and b % 2 == 0:
                        ac._add_bm_box(bm, (bmx, y_max + 0.24, zf + 0.42), (0.82, 0.34, 0.54), 10)
        else:
            # Uniform horizontal window bands for Building C4 cream institutional block (drone #07)
            for b in range(n_bays):
                bmx = x_min + 0.3 + (b + 0.5) * bay_w
                ac._add_framed_window(bm, (bmx, y_min - 0.03, zf + 1.70), min(bay_w * 0.72, 2.8), 1.75, "SOUTH", 4, 5, 6, cols=3, rows=2)
                ac._add_framed_window(bm, (bmx, y_max + 0.03, zf + 1.70), min(bay_w * 0.72, 2.8), 1.75, "NORTH", 4, 5, 6, cols=3, rows=2)

    # Flat waterproof tar / concrete roof deck + parapet wall + rooftop vents & piping
    ac._add_bm_box(bm, (cx, cy, total_h + 0.12), (w - 0.4, d - 0.4, 0.24), 7)
    for py_p in (y_min + 0.20, y_max - 0.20):
        ac._add_bm_box(bm, (cx, py_p, total_h + 0.55), (w, 0.38, 1.10), 0)
        ac._add_bm_box(bm, (cx, py_p, total_h + 1.14), (w + 0.08, 0.46, 0.10), 9)
    for px_p in (x_min + 0.20, x_max - 0.20):
        ac._add_bm_box(bm, (px_p, cy, total_h + 0.55), (0.38, d, 1.10), 0)
        ac._add_bm_box(bm, (px_p, cy, total_h + 1.14), (0.46, d + 0.08, 0.10), 9)
    # Realistic rooftop plumbing vent stacks, exhaust fan curbs & galvanized water supply pipe
    for vi in range(4):
        vx = x_min + 6.5 + (w - 13.0) * (vi / 3.0)
        if abs(vx - cx) > 4.5:
            ac._add_bm_box(bm, (vx, y_max - 2.2, total_h + 0.45), (0.85, 0.85, 0.48), 9)
            ac._add_bm_box(bm, (vx, y_max - 2.2, total_h + 0.76), (1.05, 1.05, 0.14), 3)
            ac._add_bm_cyl(bm, (vx + 1.4, y_min + 2.0, total_h + 0.52), 0.10, 0.10, 0.65, segments=8, mat_idx=3)
    # Horizontal stainless water pipe running from rooftop tank toward central staircore
    ac._add_bm_cyl(bm, (cx - 3.8, cy, total_h + 0.48), 0.07, 0.07, 7.2, segments=8, mat_idx=3, rot_euler=(0, math.pi * 0.5, 0))

    # Optional small sky-blue corrugated rooftop shed (seen on Dorm C3 NE & Building C4 SE, drone #07)
    if blue_shed:
        shed_x = x_max - 8.5
        shed_y = (y_max - 4.2) if style == "brick" else (y_min + 4.2)
        ac._add_bm_box(bm, (shed_x, shed_y, total_h + 1.35), (8.2, 4.6, 2.3), 2)
        ac._add_bm_box(bm, (shed_x, shed_y, total_h + 2.60), (8.8, 5.2, 0.28), 8)

    obj = ac.finalize_bmesh(name, bm, mat_list, col)

    # Instanced rooftop stainless water tank unit + solar water heater arrays (contact_sheet_3 #20-#23)
    tank_idx += 1
    ac.place_instance(props["water_tank"], f"RoofTank_{tank_idx:02d}", (cx - 7.5, cy, total_h + 0.24), col)
    for si, sx_off in enumerate((-16.0, -11.5, 8.5, 13.5), 1):
        sx = cx + sx_off
        if x_min + 3.0 < sx < x_max - 11.0:
            ac.place_instance(props["solar_heater"], f"{name}_Solar_{si:02d}", (sx, y_min + 3.6, total_h + 0.24), col)
    return obj, tank_idx


def _build_terraced_shop_hall(mats: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """Build the Terraced Campus Shop / History Hall (drone #05/#12/#16/#30):
    South half = 1F red-brick base + huge raised pale-grey 2F concrete terrace + symmetric
    V-shaped double exterior staircase on south wall; North half = 2F red-brick shop strip
    with black tar roof & dark-green '照相 复印 礼品 理发 校史荣誉室' fascia signboard."""
    nc = config.ZONES["north_center"]
    tx1, ty1, tx2, ty2 = config.bbox_px_to_m(*nc["shop_hall_terrace_px"])
    nx1, ny1, nx2, ny2 = config.bbox_px_to_m(*nc["shop_hall_north_px"])
    # Keep neatly aligned & clear of central boulevard (x <= -12.0)
    x1 = min(tx1, nx1)
    x2 = min(max(tx2, nx2), -12.0)
    w = x2 - x1
    cx = 0.5 * (x1 + x2)

    bm = bmesh.new()
    h1 = 4.0
    h2 = 7.8

    # 1. South Half: 1F red-brick base + huge pale-grey 2F concrete rooftop terrace + parapet
    td = ty2 - ty1
    tcy = 0.5 * (ty1 + ty2)
    ac._add_bm_box(bm, (cx, tcy, h1 * 0.5), (w, td, h1), 0)
    ac._add_bm_box(bm, (cx, tcy, h1 + 0.12), (w + 0.2, td + 0.2, 0.24), 1)  # pale-grey 2F terrace slab
    # Terrace low concrete safety parapet on S, W, E edges (leaving center opening for V-stairs)
    ac._add_bm_box(bm, (x1 + 0.22, tcy, h1 + 0.65), (0.42, td, 1.05), 1)
    ac._add_bm_box(bm, (x2 - 0.22, tcy, h1 + 0.65), (0.42, td, 1.05), 1)
    for sx0, sx1 in ((x1, cx - 3.0), (cx + 3.0, x2)):
        ac._add_bm_box(bm, (0.5 * (sx0 + sx1), ty1 + 0.22, h1 + 0.65), (sx1 - sx0, 0.42, 1.05), 1)

    # Symmetric V-shaped / double exterior staircase on South facade (drone #05):
    # Red-brick structural under-stair walls, recessed dark central doorway, concrete steps & white-capped brick balustrades
    ac._add_bm_box(bm, (cx, ty1 - 1.55, h1 * 0.5), (5.8, 3.1, h1), 0)  # red-brick central upper landing pier
    ac._add_bm_box(bm, (cx, ty1 - 1.55, h1 + 0.12), (6.0, 3.25, 0.24), 1)  # landing concrete slab
    ac._add_bm_box(bm, (cx, ty1 - 3.12, 1.35), (2.4, 0.18, 2.7), 4)  # recessed dark central entrance under landing
    for sign in (-1.0, 1.0):
        # 14 crisp concrete steps over red-brick under-stair triangular base
        for st in range(14):
            u = (st + 0.5) / 14.0
            sx = cx + sign * (2.9 + u * 8.4)
            sh = h1 * (1.0 - u * 0.94)
            # Red-brick under-stair support + pale concrete step tread
            ac._add_bm_box(bm, (sx, ty1 - 1.55, max(0.15, (sh - 0.18) * 0.5)), (0.62, 2.7, max(0.30, sh - 0.18)), 0)
            ac._add_bm_box(bm, (sx, ty1 - 1.55, sh - 0.08), (0.64, 2.78, 0.16), 1)
            # Stepped red-brick outer balustrade + white concrete coping rail (no protruding wedge!)
            ac._add_bm_box(bm, (sx, ty1 - 2.95, sh + 0.45), (0.64, 0.22, 0.92), 0)
            ac._add_bm_box(bm, (sx, ty1 - 2.95, sh + 0.95), (0.68, 0.28, 0.10), 1)

    # 1F South shopfront windows under terrace
    for b in range(10):
        bx = x1 + 3.0 + (w - 6.0) * (b + 0.5) / 10.0
        if abs(bx - cx) > 10.5:
            ac._add_framed_window(bm, (bx, ty1 - 0.03, 2.0), 3.4, 2.2, "SOUTH", 2, 3, 4, cols=3, rows=2)

    # 2. North Half: 2-story red-brick shop/History Hall block + black tar roof + dark-green signboard (drone #05/#16)
    ny1 = ty2 - 0.2  # seamless abutment with south terrace
    nd = ny2 - ny1
    ncy = 0.5 * (ny1 + ny2)
    ac._add_bm_box(bm, (cx, ncy, h2 * 0.5), (w, nd, h2), 0)
    ac._add_bm_box(bm, (cx, ncy, h2 + 0.12), (w - 0.4, nd - 0.4, 0.24), 5)  # black tar flat roof
    for py_p in (ny1 + 0.20, ny2 - 0.20):
        ac._add_bm_box(bm, (cx, py_p, h2 + 0.50), (w, 0.38, 0.95), 0)
        ac._add_bm_box(bm, (cx, py_p, h2 + 1.02), (w + 0.10, 0.48, 0.10), 1)
    for px_p in (x1 + 0.20, x2 - 0.20):
        ac._add_bm_box(bm, (px_p, ncy, h2 + 0.50), (0.38, nd, 0.95), 0)
        ac._add_bm_box(bm, (px_p, ncy, h2 + 1.02), (0.48, nd + 0.10, 0.10), 1)
    for vx in (cx - 14.0, cx, cx + 14.0):
        ac._add_bm_box(bm, (vx, ncy, h2 + 0.42), (0.90, 0.90, 0.45), 1)

    # Continuous dark-green signboard fascia across 2F south facade overlooking terrace (drone #05)
    ac._add_bm_box(bm, (cx, ny1 - 0.14, h1 + 3.25), (w - 2.4, 0.16, 1.15), 6)
    for b in range(12):
        bx = x1 + 2.5 + (w - 5.0) * (b + 0.5) / 12.0
        ac._add_framed_window(bm, (bx, ny1 - 0.03, h1 + 1.65), 3.2, 1.9, "SOUTH", 2, 3, 4, cols=3, rows=2)
        ac._add_framed_window(bm, (bx, ny2 + 0.03, 2.0), 3.2, 1.9, "NORTH", 2, 3, 4, cols=3, rows=2)
        ac._add_framed_window(bm, (bx, ny2 + 0.03, h1 + 1.85), 3.2, 1.9, "NORTH", 2, 3, 4, cols=3, rows=2)

    obj = ac.finalize_bmesh(
        "Shop_History_Hall",
        bm,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Concrete_Light"],
            mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Roof_Tar"],
            mats["Mat_Sign_Green"],
        ],
        col,
    )

    # Raised white text on dark-green fascia signboard
    ac.create_3d_text(
        "Shop_History_Sign",
        config.SIGNAGE_TEXT["shop_fascia"],
        "slogan",
        size=0.78,
        extrude=0.04,
        location=(cx, ny1 - 0.24, h1 + 3.25),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_White_Sign"],
        col=col,
    )
    return obj


def _build_south_canteen(mats: dict, props: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """Build NE1 South Canteen Hall (2F, solid flat tar hall roof with raised E/W roof strips,
    long covered light-grey west veranda, south roof solar panels & tall north exhaust ducts, drone #05/#11/#12)."""
    ne = config.ZONES["ne_halls"]
    x1, y1, x2, y2 = config.bbox_px_to_m(*ne["ne1_south_canteen_px"])
    w, d = x2 - x1, y2 - y1
    cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    h = 9.0  # 2 stories x 4.5m

    bm = bmesh.new()
    # Base plinth + solid 2F red-brick rectangular hall volume
    ac._add_bm_box(bm, (cx, cy, 0.35), (w + 0.2, d + 0.2, 0.70), 1)
    ac._add_bm_box(bm, (cx, cy, 0.70 + (h - 0.70) * 0.5), (w, d, h - 0.70), 0)
    # Solid dark-tarred flat hall roof flanked by slightly raised E/W perimeter roof strips + stone coping & vents
    ac._add_bm_box(bm, (cx, cy, h + 0.12), (w - 0.5, d - 0.5, 0.24), 5)
    for sx_strip in (x1 + 3.2, x2 - 3.2):
        ac._add_bm_box(bm, (sx_strip, cy, h + 0.65), (6.0, d - 0.6, 0.85), 5)
    for py_p in (y1 + 0.22, y2 - 0.22):
        ac._add_bm_box(bm, (cx, py_p, h + 0.65), (w, 0.44, 1.15), 0)
        ac._add_bm_box(bm, (cx, py_p, h + 1.26), (w + 0.10, 0.54, 0.12), 6)
    for px_p in (x1 + 0.22, x2 - 0.22):
        ac._add_bm_box(bm, (px_p, cy, h + 0.65), (0.44, d, 1.15), 0)
        ac._add_bm_box(bm, (px_p, cy, h + 1.26), (0.54, d + 0.10, 0.12), 6)
    # Rooftop ventilation curbs, exhaust fans & maintenance hatch on South Canteen roof
    for dx in (-11.0, 0.0, 11.0):
        for dy in (-9.0, 7.0):
            ac._add_bm_box(bm, (cx + dx, cy + dy, h + 0.52), (1.3, 1.3, 0.62), 6)
            ac._add_bm_box(bm, (cx + dx, cy + dy, h + 0.92), (1.6, 1.6, 0.18), 7)
    ac._add_bm_box(bm, (cx + 12.0, cy - 16.0, h + 0.48), (2.2, 1.8, 0.55), 6)
    ac._add_bm_box(bm, (cx + 12.0, cy - 16.0, h + 0.82), (2.4, 2.0, 0.14), 7)

    # Long covered light-grey ground-level veranda along West avenue facade (drone #05/#11)
    ver_w = 4.4
    ac._add_bm_box(bm, (x1 - ver_w * 0.5, cy, 0.16), (ver_w, d - 2.0, 0.32), 6)
    ac._add_bm_box(bm, (x1 - ver_w * 0.5, cy, 4.15), (ver_w + 0.4, d - 1.5, 0.36), 6)
    for i in range(9):
        vy = y1 + 2.5 + (d - 5.0) * (i / 8.0)
        ac._add_bm_box(bm, (x1 - ver_w + 0.35, vy, 2.15), (0.35, 0.35, 3.85), 6)

    # Tall silver kitchen exhaust ducts on North facade (drone #11/#18)
    for dx in (-14.0, -7.0, 0.0, 7.0, 14.0):
        ac._add_bm_box(bm, (cx + dx, y2 + 0.85, h * 0.5 + 0.8), (1.1, 1.1, h + 1.4), 7)
        ac._add_bm_box(bm, (cx + dx, y2 + 0.85, h + 1.65), (1.45, 1.45, 0.45), 7)

    # Fenestration on all 4 facades
    for fl in range(2):
        zm = (fl + 0.54) * 4.5
        for i in range(8):
            wx = x1 + 3.0 + (w - 6.0) * (i + 0.5) / 8.0
            ac._add_framed_window(bm, (wx, y1 - 0.03, zm), 3.8, 2.3, "SOUTH", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (wx, y2 + 0.03, zm), 3.6, 2.2, "NORTH", 2, 3, 4, cols=3, rows=2)
            wy = y1 + 3.0 + (d - 6.0) * (i + 0.5) / 8.0
            ac._add_framed_window(bm, (x1 - 0.03, wy, zm), 3.8, 2.3, "WEST", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (x2 + 0.03, wy, zm), 3.8, 2.3, "EAST", 2, 3, 4, cols=3, rows=2)

    obj = ac.finalize_bmesh(
        "NE1_SouthCanteen",
        bm,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Roof_Tar"],
            mats["Mat_Concrete_Light"], mats["Mat_Stainless_Steel"],
        ],
        col,
    )

    # Note: South Canteen has a clean weathered flat roof with exhaust fans (removed protruding blue roof prisms)
    return obj


def _build_north_canteen_rishang(mats: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """Build NE2 North Canteen ('日上餐饮') matching exact aerial close-up:
    - Full-footprint 2F central dining hall (h=7.2 m) with weathered flat concrete roof,
      OPEN on North & South ends (bounded only by low red-brick parapets, NOT 4-sided enclosed!).
    - Two parallel 3F raised red-brick wings on East & West flanks (h=10.8 m) with black tar roofs,
      inner 3F windows + white AC units overlooking the central roof, and west entrance balcony portico.
    - Industrial kitchen exhaust & oil-fume precipitator units mounted ON TOP of the south end of
      the central hall roof between the two raised wings."""
    ne = config.ZONES["ne_halls"]
    x1, y1, x2, y2 = config.bbox_px_to_m(*ne["ne2_north_canteen_px"])
    w, d = x2 - x1, y2 - y1
    cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    fh = 3.6
    h_hall = 2.0 * fh   # 7.2 m (central 2F dining hall roof)
    h_wing = 3.0 * fh   # 10.8 m (East & West 3F raised parallel wings)
    wing_w = 11.2
    in_x0 = x1 + wing_w
    in_x1 = x2 - wing_w
    in_w = in_x1 - in_x0

    bm = bmesh.new()
    # Base plinth
    ac._add_bm_box(bm, (cx, cy, 0.35), (w + 0.2, d + 0.2, 0.70), 1)

    # 1. Central 2F Dining Hall (full N-S length y1..y2, open at North & South ends above h_hall!)
    ac._add_bm_box(bm, (cx, cy, 0.70 + (h_hall - 0.70) * 0.5), (in_w + 0.4, d, h_hall - 0.70), 0)
    # Weathered flat concrete central roof slab
    ac._add_bm_box(bm, (cx, cy, h_hall + 0.10), (in_w + 0.2, d - 0.4, 0.20), 6)
    # Low 1.0 m red-brick parapet walls + stone coping ONLY along the open North & South edges
    for py_end in (y1 + 0.22, y2 - 0.22):
        ac._add_bm_box(bm, (cx, py_end, h_hall + 0.52), (in_w + 0.4, 0.42, 0.96), 0)
        ac._add_bm_box(bm, (cx, py_end, h_hall + 1.04), (in_w + 0.5, 0.52, 0.12), 11)

    # 2. East & West Parallel 3F Raised Wings (rising 1 story above central hall roof)
    for wx_c in (x1 + wing_w * 0.5, x2 - wing_w * 0.5):
        ac._add_bm_box(bm, (wx_c, cy, 0.70 + (h_wing - 0.70) * 0.5), (wing_w, d, h_wing - 0.70), 0)
        # Black waterproof tar flat roof + parapet + stone coping cap
        ac._add_bm_box(bm, (wx_c, cy, h_wing + 0.12), (wing_w - 0.45, d - 0.45, 0.24), 5)
        for py_p in (y1 + 0.20, y2 - 0.20):
            ac._add_bm_box(bm, (wx_c, py_p, h_wing + 0.52), (wing_w, 0.40, 0.96), 0)
            ac._add_bm_box(bm, (wx_c, py_p, h_wing + 1.04), (wing_w + 0.10, 0.50, 0.12), 11)
        for px_p in (wx_c - wing_w * 0.5 + 0.20, wx_c + wing_w * 0.5 - 0.20):
            ac._add_bm_box(bm, (px_p, cy, h_wing + 0.52), (0.40, d, 0.96), 0)
            ac._add_bm_box(bm, (px_p, cy, h_wing + 1.04), (0.50, d + 0.10, 0.12), 11)

    # Inner 3F walls of East & West wings overlooking central roof: windows + white AC outdoor units
    for j in range(9):
        wy = y1 + 3.2 + (d - 6.4) * (j + 0.5) / 9.0
        ac._add_framed_window(bm, (in_x0 + 0.03, wy, h_hall + fh * 0.52), 3.2, 1.85, "EAST", 2, 3, 4, cols=3, rows=2)
        ac._add_framed_window(bm, (in_x1 - 0.03, wy, h_hall + fh * 0.52), 3.2, 1.85, "WEST", 2, 3, 4, cols=3, rows=2)
        if j % 2 == 0:
            ac._add_bm_box(bm, (in_x0 + 0.32, wy + 1.8, h_hall + 0.55), (0.38, 0.85, 0.62), 9)
            ac._add_bm_box(bm, (in_x1 - 0.32, wy + 1.8, h_hall + 0.55), (0.38, 0.85, 0.62), 9)

    # 3. Covered West Entrance Portico with flat dark-roofed balcony (matching aerial close-up!)
    ac._add_bm_box(bm, (x1 - 2.0, cy - 4.0, 0.20), (4.0, 12.0, 0.40), 11)
    ac._add_bm_box(bm, (x1 - 2.0, cy - 4.0, fh + 0.25), (4.0, 12.0, 0.45), 0)
    ac._add_bm_box(bm, (x1 - 2.0, cy - 4.0, fh + 0.52), (3.5, 11.4, 0.10), 5)  # dark balcony roof basin
    ac._add_bm_box(bm, (x1 - 3.85, cy - 4.0, fh + 0.95), (0.30, 12.0, 0.95), 0)  # portico parapet
    for dy in (-5.2, -1.8, 1.8, 5.2):
        ac._add_bm_box(bm, (x1 - 3.5, cy - 4.0 + dy, fh * 0.5), (0.48, 0.48, fh), 0)

    # Dark signboard backing on SW corner for "日上餐饮"
    ac._add_bm_box(bm, (x1 - 0.14, y1 + 5.8, h_wing - 1.35), (0.18, 9.2, 2.2), 1)

    # 4. Industrial Kitchen Exhaust & Oil-Fume Precipitator Banks ON TOP OF SOUTH END OF CENTRAL HALL ROOF
    z_rf = h_hall + 0.20
    # Horizontal roof-mounted galvanized supply/exhaust duct pipe & steel divider frames
    ac._add_bm_box(bm, (cx, y1 + 8.6, z_rf + 0.45), (in_w - 1.4, 0.45, 0.45), 10)
    ac._add_bm_box(bm, (cx, y1 + 4.8, z_rf + 0.10), (in_w - 2.0, 6.8, 0.20), 11)  # concrete equipment pad
    # Two clusters of realistic commercial exhaust cabinets, blowers & ducts seated on the south roof pad
    roof_unit_xs = [in_x0 + 4.5, in_x0 + 8.5, in_x0 + 12.5, in_x1 - 10.0, in_x1 - 5.5]
    for idx_u, ux in enumerate(roof_unit_xs):
        cab_mat = 8 if idx_u % 2 == 1 else 7
        # Steel equipment skid
        ac._add_bm_box(bm, (ux, y1 + 4.6, z_rf + 0.35), (2.6, 4.4, 0.30), 10)
        # Main galvanized / muted blue-grey electrostatic precipitator box
        ac._add_bm_box(bm, (ux, y1 + 4.2, z_rf + 1.25), (2.2, 2.8, 1.55), cab_mat)
        # Coupled cylindrical centrifugal exhaust fan + discharge duct
        ac._add_bm_cyl(bm, (ux, y1 + 6.2, z_rf + 1.15), 0.62, 0.62, 1.15, segments=12, mat_idx=7, rot_euler=(0, math.pi * 0.5, 0))
        ac._add_bm_box(bm, (ux, y1 + 2.4, z_rf + 1.05), (1.15, 1.4, 1.25), 7)
        # Stainless exhaust pipe stub rising cleanly from precipitator
        ac._add_bm_box(bm, (ux, y1 + 1.4, z_rf + 1.55), (0.85, 0.85, 1.45), 7)

    # 5. Exterior Facade Fenestration
    # West & East outer facades: 3 full stories
    for fl in range(3):
        zm = (fl + 0.54) * fh
        for j in range(9):
            wy = y1 + 3.0 + (d - 6.0) * (j + 0.5) / 9.0
            if not (fl == 2 and wy < y1 + 11.2):  # keep SW corner plaque clear
                ac._add_framed_window(bm, (x1 - 0.03, wy, zm), 3.4, 1.95, "WEST", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (x2 + 0.03, wy, zm), 3.4, 1.95, "EAST", 2, 3, 4, cols=3, rows=2)
    # South & North facades: 2 stories across full width + 3rd story ONLY on East & West raised wings
    for fl in range(3):
        zm = (fl + 0.54) * fh
        for i in range(8):
            wx = x1 + 3.0 + (w - 6.0) * (i + 0.5) / 8.0
            if fl == 2 and (in_x0 - 0.5 < wx < in_x1 + 0.5):
                continue
            ac._add_framed_window(bm, (wx, y1 - 0.03, zm), 3.4, 1.95, "SOUTH", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm, (wx, y2 + 0.03, zm), 3.4, 1.95, "NORTH", 2, 3, 4, cols=3, rows=2)

    obj = ac.finalize_bmesh(
        "NE2_NorthCanteen",
        bm,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Roof_Tar"],
            mats["Mat_Roof_Grey"], mats["Mat_Galvanized_Metal"],
            mats["Mat_HVAC_BlueGrey"], mats["Mat_AC_White"],
            mats["Mat_HVAC_SteelDark"], mats["Mat_Concrete_Light"],
        ],
        col,
    )

    # Gold corner plaque "日上餐饮" on SW corner facing Central Avenue
    ac.create_3d_text(
        "NE2_NorthCanteen_Sign",
        config.SIGNAGE_TEXT["north_canteen"],
        "plaque",
        size=1.45,
        extrude=0.07,
        location=(x1 - 0.28, y1 + 5.8, h_wing - 1.35),
        rotation_deg=(90.0, 0.0, -90.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
    )
    return obj


def _build_parking_carport_and_annex(mats: dict, trees: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build Dark-Asphalt Staff Parking Lot with parked cars + Curved Teal Carport with e-bikes,
    East wall tree screen, Middle 2F Red-Brick Annex, and East Side Gate + Kiosk (drone #12/#13/#18)."""
    ne = config.ZONES["ne_halls"]
    z_p = config.ELEV["plaza"]
    z_m = config.ELEV["marking"]

    # 1. Dark-Asphalt Staff Parking Lot + Curved Translucent Teal Corrugated Carport (drone #12/#13/#30)
    px1, py1, px2, py2 = config.bbox_px_to_m(*ne["parking_lot_px"])
    cx1, cy1, cx2, cy2 = config.bbox_px_to_m(*ne["carport_px"])
    bm_pk = bmesh.new()
    # Dark weathered asphalt parking lot surface + crisp painted white parking stalls
    ac._add_bm_box(bm_pk, (0.5 * (px1 + px2), 0.5 * (py1 + py2), z_p - 0.03), (px2 - px1, py2 - py1, 0.06), 0)
    for sy in range(int(py1 + 3), int(py2 - 3), 3):
        ac._add_bm_box(bm_pk, (cx1 - 8.5, float(sy), z_m - 0.01), (5.2, 0.10, 0.006), 1)
        ac._add_bm_box(bm_pk, (px1 + 5.5, float(sy), z_m - 0.01), (5.2, 0.10, 0.006), 1)
    # Curved cyan-teal corrugated carport canopy along east edge (multi-segment arched roof + steel posts)
    ccx = 0.5 * (cx1 + cx2)
    ccy = 0.5 * (cy1 + cy2)
    cw, cd = cx2 - cx1, cy2 - cy1
    n_arc = 7
    for i in range(n_arc):
        u0 = (i / n_arc) - 0.5
        u1 = ((i + 1) / n_arc) - 0.5
        um = 0.5 * (u0 + u1)
        seg_w = cw / n_arc + 0.12
        arch_z = 3.1 + math.cos(um * math.pi) * 0.75
        tilt = -math.sin(um * math.pi) * 0.35
        ac._add_bm_box(bm_pk, (ccx + um * cw, ccy, arch_z), (seg_w, cd, 0.10), 2, rot_euler=(0, tilt, 0))
    for py_post in range(int(cy1 + 1), int(cy2), 5):
        ac._add_bm_cyl(bm_pk, (cx1 + 0.5, float(py_post), 1.55), 0.09, 0.09, 3.1, segments=8, mat_idx=3)
        ac._add_bm_cyl(bm_pk, (cx2 - 0.5, float(py_post), 1.55), 0.09, 0.09, 3.1, segments=8, mat_idx=3)
    # Tiny red-roofed hut at SE corner of parking lot (drone #12/#13)
    ac._add_bm_box(bm_pk, (px2 - 3.5, py1 + 2.8, 1.5), (4.6, 3.8, 3.0), 4)
    ac._add_bm_box(bm_pk, (px2 - 3.5, py1 + 2.8, 3.25), (5.2, 4.4, 0.48), 5)

    ac.finalize_bmesh(
        "NE_Parking_Carport",
        bm_pk,
        [
            mats["Mat_Asphalt"], mats["Mat_White_Sign"],
            mats["Mat_Carport_Teal"], mats["Mat_Stainless_Steel"],
            mats["Mat_Plaster_White"], mats["Mat_Roof_Tile_Red"],
        ],
        col,
    )

    # Parked staff cars aligned cleanly in asphalt stalls + e-bikes tucked under teal carport
    car_keys = ("car_white", "car_silver", "car_dark")
    c_idx = 0
    for idx_s, sy in enumerate(range(int(py1 + 5), int(py2 - 5), 6)):
        c_idx += 1
        ac.place_instance(props[car_keys[idx_s % 3]], f"NE_ParkedCar_{c_idx:02d}", (cx1 - 8.5, float(sy), z_p), col, rot_z=math.pi * 0.5)
        if idx_s % 2 == 0:
            c_idx += 1
            ac.place_instance(props[car_keys[(idx_s + 1) % 3]], f"NE_ParkedCar_{c_idx:02d}", (px1 + 5.5, float(sy), z_p), col, rot_z=-math.pi * 0.5)
    for bi, by in enumerate(range(int(cy1 + 3), int(cy2 - 2), 2), 1):
        ac.place_instance(props["ebike"], f"NE_CarportEBike_{bi:02d}", (ccx, float(by), z_p), col, rot_z=math.pi * 0.5)
    # East perimeter wall trees bordering parking lot
    rng_ep = random.Random(418)
    for ti, ty in enumerate(range(int(py1 + 6), int(py2 - 4), 10), 1):
        sc = rng_ep.uniform(0.95, 1.25)
        ac.place_instance(trees["camphor"], f"Tree_EastParking_{ti:02d}", (px2 + 2.2, float(ty), 0.02), col, scale=(sc, sc, sc), rot_z=rng_ep.uniform(0, 6.28))

    # 2. Middle 2F E-W Red-Brick Annex (between South & North Canteens) + East Side Gate Kiosk (drone #11/#18)
    ax1, ay1, ax2, ay2 = config.bbox_px_to_m(*ne["ne_middle_annex_px"])
    aw, ad = ax2 - ax1, ay2 - ay1
    acx, acy = 0.5 * (ax1 + ax2), 0.5 * (ay1 + ay2)
    ah = 7.6
    bm_ax = bmesh.new()
    ac._add_bm_box(bm_ax, (acx, acy, ah * 0.5), (aw, ad, ah), 0)
    ac._add_bm_box(bm_ax, (acx, acy, ah + 0.10), (aw - 0.4, ad - 0.4, 0.20), 4)  # black flat tar roof
    # Parapet walls with concrete coping caps + rooftop vent cowls on Middle Annex
    for py_p in (ay1 + 0.20, ay2 - 0.20):
        ac._add_bm_box(bm_ax, (acx, py_p, ah + 0.48), (aw, 0.38, 0.85), 0)
        ac._add_bm_box(bm_ax, (acx, py_p, ah + 0.96), (aw + 0.10, 0.48, 0.10), 6)
    for px_p in (ax1 + 0.20, ax2 - 0.20):
        ac._add_bm_box(bm_ax, (px_p, acy, ah + 0.48), (0.38, ad, 0.85), 0)
        ac._add_bm_box(bm_ax, (px_p, acy, ah + 0.96), (0.48, ad + 0.10, 0.10), 6)
    for vx in (acx - 10.0, acx, acx + 10.0):
        ac._add_bm_box(bm_ax, (vx, acy, ah + 0.45), (0.95, 0.95, 0.52), 6)
        ac._add_bm_box(bm_ax, (vx, acy, ah + 0.78), (1.18, 1.18, 0.14), 5)
    for fl in range(2):
        zm = (fl + 0.55) * 3.7
        for i in range(7):
            wx = ax1 + 2.5 + (aw - 5.0) * (i + 0.5) / 7.0
            ac._add_framed_window(bm_ax, (wx, ay1 - 0.03, zm), 2.8, 1.8, "SOUTH", 1, 2, 3, cols=2, rows=2)
            ac._add_framed_window(bm_ax, (wx, ay2 + 0.03, zm), 2.8, 1.8, "NORTH", 1, 2, 3, cols=2, rows=2)
    # East Side Gate + tiny red-brick guard kiosk at east perimeter wall (drone #18)
    gx1, gy1, gx2, gy2 = config.bbox_px_to_m(*ne["ne_east_gate_px"])
    ac._add_bm_box(bm_ax, (74.8, 0.5 * (gy1 + gy2) - 2.2, 1.65), (4.2, 3.6, 3.3), 0)
    ac._add_bm_box(bm_ax, (74.8, 0.5 * (gy1 + gy2) - 2.2, 3.42), (4.6, 4.0, 0.24), 4)
    ac._add_bm_box(bm_ax, (78.2, 0.5 * (gy1 + gy2) + 2.2, 1.15), (0.35, 6.2, 2.2), 5)  # metal gate leaf

    ac.finalize_bmesh(
        "NE_Middle_Annex",
        bm_ax,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Window_Frame"],
            mats["Mat_Glass_Teal"], mats["Mat_Interior_Dark"],
            mats["Mat_Roof_Tar"], mats["Mat_Stainless_Steel"],
            mats["Mat_Concrete_Light"],
        ],
        col,
    )


def build_zone_north_living(mats: dict, trees: dict, props: dict) -> tuple[bpy.types.Collection, bpy.types.Collection]:
    """Build Zone 4 (Parking+Carport, South Canteen, Middle Annex, North Canteen 日上餐饮,
    NE3 & NE5 6F Flat-Roof Dorms, NE4 Fenced Mini Pitch) and Zone 5 (Terraced Shop/History Hall,
    3 Red-Brick Central Dorms + 1 Cream 4F Building, Central Avenue & Stepped Perimeter Walls)."""
    col_ne = ac.get_or_create_collection("Z4_NE_Halls")
    col_dorm = ac.get_or_create_collection("Z5_North_Dorms_And_Roads")
    ne = config.ZONES["ne_halls"]
    nc = config.ZONES["north_center"]

    # 1. Staff Parking Lot + Curved Teal Carport + Middle 2F Annex + East Side Gate
    _build_parking_carport_and_annex(mats, trees, props, col_ne)

    # 2. NE1 South Canteen & NE2 North Canteen (日上餐饮)
    _build_south_canteen(mats, props, col_ne)
    _build_north_canteen_rishang(mats, col_ne)

    # 3. NE3 & NE5 Matching 6-Story Red-Brick East Dorms (flat black tar roofs + rooftop tanks)
    tank_idx = 0
    for bname, key in (("NE3_EastDorm_South", "ne3_east_dorm_south_px"), ("NE5_EastDorm_North", "ne5_east_dorm_north_px")):
        bx1, by1, bx2, by2 = config.bbox_px_to_m(*ne[key])
        bx1 = max(bx1, 2.5)
        _, tank_idx = _build_flat_dorm_bar(
            bname, bx1, by1, bx2, by2, floors=6, floor_h=3.45,
            style="brick", roof_type="tar", blue_shed=False,
            mats=mats, props=props, col=col_ne, tank_idx=tank_idx,
        )

    # 4. NE4 Fenced E-W Artificial-Turf Mini Football Pitch (striped green turf + markings + goals + fence, drone #07/#08)
    cx1, cy1, cx2, cy2 = config.bbox_px_to_m(*ne["ne4_mini_pitch_px"])
    cx1 = max(cx1, 2.5)
    bm_ct = bmesh.new()
    cw, cd = cx2 - cx1, cy2 - cy1
    ccx, ccy = 0.5 * (cx1 + cx2), 0.5 * (cy1 + cy2)
    z_t = config.ELEV["track"]
    z_m = config.ELEV["marking"]
    ac._add_bm_box(bm_ct, (ccx, ccy, z_t - 0.03), (cw, cd, 0.06), 0)
    # Crisp white E-W mini football pitch markings (stepped 2mm to avoid coplanar overlap)
    pw_m, pd_m = cw * 0.88, cd * 0.84
    ac._add_bm_box(bm_ct, (ccx, ccy + pd_m * 0.5, z_m), (pw_m, 0.14, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx, ccy - pd_m * 0.5, z_m), (pw_m, 0.14, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx - pw_m * 0.5, ccy, z_m + 0.002), (0.14, pd_m, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx + pw_m * 0.5, ccy, z_m + 0.002), (0.14, pd_m, 0.01), 1)
    ac._add_bm_box(bm_ct, (ccx, ccy, z_m + 0.002), (0.14, pd_m, 0.01), 1)
    # Penalty boxes & mini goals on West & East ends
    for sign in (-1.0, 1.0):
        ex = ccx + sign * (pw_m * 0.5)
        ac._add_bm_box(bm_ct, (ex - sign * 7.5, ccy, z_m + 0.002), (0.12, 16.0, 0.01), 1)
        ac._add_bm_box(bm_ct, (ex - sign * 3.75, ccy + 8.0, z_m), (7.5, 0.12, 0.01), 1)
        ac._add_bm_box(bm_ct, (ex - sign * 3.75, ccy - 8.0, z_m), (7.5, 0.12, 0.01), 1)
        # Tubular steel goal
        ac._add_bm_cyl(bm_ct, (ex + sign * 0.2, ccy - 2.6, z_t + 1.1), 0.05, 0.05, 2.2, segments=6, mat_idx=2)
        ac._add_bm_cyl(bm_ct, (ex + sign * 0.2, ccy + 2.6, z_t + 1.1), 0.05, 0.05, 2.2, segments=6, mat_idx=2)
        ac._add_bm_box(bm_ct, (ex + sign * 0.2, ccy, z_t + 2.2), (0.10, 5.3, 0.10), 2)
    # Perimeter dark steel mesh fence posts & rails around mini pitch
    for fy_f in (cy1 + 0.4, cy2 - 0.4):
        ac._add_bm_box(bm_ct, (ccx, fy_f, z_t + 3.6), (cw, 0.07, 0.07), 3)
        for px_f in range(int(cx1), int(cx2), 6):
            ac._add_bm_box(bm_ct, (float(px_f), fy_f, z_t + 1.8), (0.08, 0.08, 3.6), 3)
    for fx_f in (cx1 + 0.4, cx2 - 0.4):
        ac._add_bm_box(bm_ct, (fx_f, ccy, z_t + 3.6), (0.07, cd, 0.07), 3)
        for py_f in range(int(cy1), int(cy2), 6):
            ac._add_bm_box(bm_ct, (fx_f, float(py_f), z_t + 1.8), (0.08, 0.08, 3.6), 3)
    ac.finalize_bmesh(
        "NE4_SportsCourt",
        bm_ct,
        [mats["Mat_Turf_Green"], mats["Mat_White_Sign"], mats["Mat_Stainless_Steel"], mats["Mat_Black_Iron"]],
        col_ne,
    )

    # 5. Terraced Campus Shop / History Hall (South 1F terrace + V-stairs, North 2F shop strip)
    _build_terraced_shop_hall(mats, col_dorm)

    # 6. Central Dormitory Column: 3 Red-Brick Student Dorms (5F, 4F, 4F) + 1 Cream 4F Building C4
    for idx_d, spec in enumerate(nc["dorms_cn"]):
        dx1, dy1, dx2, dy2 = config.bbox_px_to_m(*spec["px"])
        dx2 = min(dx2, -12.0)
        _, tank_idx = _build_flat_dorm_bar(
            spec["name"], dx1, dy1, dx2, dy2,
            floors=spec["floors"], floor_h=3.45,
            style=spec["style"], roof_type=spec["roof"], blue_shed=spec["blue_shed"],
            mats=mats, props=props, col=col_dorm, tank_idx=tank_idx,
        )
        # Covered translucent polycarbonate rain-shelter walkway & 2-tier grey steel storage/basin racks
        # along the south apron of Dorm_CN_1 (Photo 2)
        if idx_d == 0:
            bm_pw = bmesh.new()
            pw_len = (dx2 - dx1) - 10.0
            pw_cx = 0.5 * (dx1 + dx2)
            pw_y0 = dy1 - 3.6
            pw_y1 = dy1 - 0.15
            pw_cy = 0.5 * (pw_y0 + pw_y1)
            pw_d = pw_y1 - pw_y0
            # Translucent polycarbonate roof canopy + front fascia valence (mat 0)
            ac._add_bm_box(bm_pw, (pw_cx, pw_cy, 3.05), (pw_len, pw_d + 0.3, 0.07), 0, rot_euler=(math.radians(5), 0, 0))
            ac._add_bm_box(bm_pw, (pw_cx, pw_y0 - 0.12, 2.92), (pw_len, 0.06, 0.42), 0)
            # Dark-grey steel support columns & transverse roof purlins (mat 1)
            n_posts = 9
            for pi in range(n_posts):
                px = (pw_cx - pw_len * 0.5) + pw_len * (pi / (n_posts - 1))
                ac._add_bm_box(bm_pw, (px, pw_y0 + 0.15, 1.48), (0.10, 0.10, 2.96), 1)
                ac._add_bm_box(bm_pw, (px, pw_cy, 2.96), (0.08, pw_d, 0.09), 1)
            for ry in (pw_y0 + 0.35, pw_cy, pw_y1 - 0.35):
                ac._add_bm_box(bm_pw, (pw_cx, ry, 2.92), (pw_len, 0.07, 0.07), 1)
            # Long 2-tier grey steel storage/basin racks lining outer walkway edge (Photo 2, mat 2)
            rack_len = pw_len - 2.0
            for rz in (0.48, 1.08):
                ac._add_bm_box(bm_pw, (pw_cx, pw_y0 + 0.48, rz), (rack_len, 0.62, 0.04), 2)
            for ri in range(13):
                rx = (pw_cx - rack_len * 0.5) + rack_len * (ri / 12.0)
                ac._add_bm_box(bm_pw, (rx, pw_y0 + 0.20, 0.66), (0.04, 0.04, 1.32), 2)
                ac._add_bm_box(bm_pw, (rx, pw_y0 + 0.76, 0.66), (0.04, 0.04, 1.32), 2)
            # Round cast-iron manhole cover on walkway entrance apron (Photo 2)
            ac._add_bm_cyl(bm_pw, (dx2 - 3.2, pw_cy, config.ELEV["plaza"] + 0.015), 0.42, 0.42, 0.03, segments=16, mat_idx=1)
            ac.finalize_bmesh(
                "Dorm1_Polycarbonate_Walkway",
                bm_pw,
                [mats["Mat_Polycarbonate"], mats["Mat_Window_Frame_Dark"], mats["Mat_Galvanized_Metal"]],
                col_dorm,
            )

    # 7. Campus Internal Roads (non-overlapping, strictly clear of 300m track; Central Avenue runs into Dexin North Portal!)
    bm_rd = bmesh.new()
    z_p = config.ELEV["plaza"]
    # Central N-S Avenue between detached Zhili & Zhixing running directly into Dexin North Portal (y: 115..162)
    ac._add_bm_box(bm_rd, (0.0, 138.5, z_p - 0.03), (26.0, 47.0, 0.06), 0)
    # Central N-S spine boulevard between Central Dorms & NE Canteens/Halls (x: -11.5..+2.0, y: 162..450)
    ac._add_bm_box(bm_rd, (-4.75, 306.0, z_p - 0.03), (13.5, 288.0, 0.06), 0)
    # E-W cross avenue strictly east of track fence (x: -82.0..+75.0, y: 204.2..210.5), split around N-S spine
    ac._add_bm_box(bm_rd, (-46.75, 207.35, z_p - 0.03), (70.5, 6.3, 0.06), 0)
    ac._add_bm_box(bm_rd, (38.5, 207.35, z_p - 0.03), (73.0, 6.3, 0.06), 0)
    # West service lane alongside Central Dorms (strictly east of track/west wall: x: -82..-76, y: 210.5..380)
    ac._add_bm_box(bm_rd, (-79.0, 295.25, z_p - 0.03), (6.0, 169.5, 0.06), 0)
    ac.finalize_bmesh("Campus_Internal_Roads", bm_rd, [mats["Mat_Concrete_Light"]], col_dorm)

    # 8. Exact Stepped Campus Perimeter Boundary Walls (white north/east walls matching drone #00/#16/#18/#30/#31)
    per = config.ZONES["perimeter"]
    wx0, wx1, wy0 = per["x_min"], per["x_max"], per["y_min"]
    yn_w, yn_c, yn_e = per["y_max_west"], per["y_max_center"], per["y_max_east"]
    xs_w, xs_e = per["x_step_west"], per["x_step_east"]
    wh = per["wall_h"]
    bm_w = bmesh.new()

    # West boundary wall (y: -2.5..293.0)
    ac._add_bm_box(bm_w, (wx0, 0.5 * (wy0 + yn_w), wh * 0.5), (0.38, yn_w - wy0, wh), 2)
    # East divider wall (separating Yonghe from neighbor school, split around East Side Gate y=285..293)
    ac._add_bm_box(bm_w, (wx1, 0.5 * (wy0 + 285.0), wh * 0.5), (0.38, 285.0 - wy0, wh), 2)
    ac._add_bm_box(bm_w, (wx1, 0.5 * (293.0 + yn_e), wh * 0.5), (0.38, yn_e - 293.0, wh), 2)

    # Exact Stepped White North Boundary Wall (zero phantom NW/far-north off-campus blocks inside!)
    # Seg 1: E-W directly north of Sports Track (Y=293, X=-178..-84)
    ac._add_bm_box(bm_w, (0.5 * (wx0 + xs_w), yn_w, wh * 0.5), (xs_w - wx0, 0.42, wh), 2)
    # Seg 2: N-S stepping North along west edge of Central Dorms (X=-84, Y=293..381)
    ac._add_bm_box(bm_w, (xs_w, 0.5 * (yn_w + yn_c), wh * 0.5), (0.42, yn_c - yn_w, wh), 2)
    # Seg 3: E-W directly north of Building C4 (Y=381, X=-84..0)
    ac._add_bm_box(bm_w, (0.5 * (xs_w + xs_e), yn_c, wh * 0.5), (xs_e - xs_w, 0.42, wh), 2)
    # Seg 4: N-S stepping North along west edge of Mini Pitch & NE5 (X=0, Y=381..452)
    ac._add_bm_box(bm_w, (xs_e, 0.5 * (yn_c + yn_e), wh * 0.5), (0.42, yn_e - yn_c, wh), 2)
    # Seg 5: E-W directly behind NE5 East Dorm North (Y=452, X=0..78.5)
    ac._add_bm_box(bm_w, (0.5 * (xs_e + wx1), yn_e, wh * 0.5), (wx1 - xs_e, 0.42, wh), 2)

    # Low curved red-brick + iron south boundary walls flanking Main Gate (drone #00/#27)
    for sx0, sx1 in ((wx0, -23.5), (23.5, wx1)):
        ac._add_bm_box(bm_w, (0.5 * (sx0 + sx1), wy0, 0.55), (sx1 - sx0, 0.42, 1.10), 0)
        ac._add_bm_box(bm_w, (0.5 * (sx0 + sx1), wy0, wh - 0.15), (sx1 - sx0, 0.12, 0.12), 1)

    ac.finalize_bmesh(
        "Campus_Perimeter_Walls",
        bm_w,
        [mats["Mat_RedBrick_Tile"], mats["Mat_Black_Iron"], mats["Mat_Cream_Facade"]],
        col_dorm,
    )

    # 9. Central Spine Raised Granite Planter Beds + Boulevard Trees + Campus Lampposts (satellite / drone #12)
    bm_pl = bmesh.new()
    rng = random.Random(505)
    t_idx = 0
    for idx_t, ty in enumerate(range(215, 375, 14), 1):
        # Raised granite-curb rectangular planter bed with lush lawn soil around each Central Avenue tree
        ac._add_bm_box(bm_pl, (4.5, float(ty), 0.16), (3.4, 6.2, 0.32), 0)
        ac._add_bm_box(bm_pl, (4.5, float(ty), 0.30), (2.9, 5.7, 0.12), 1)
        t_idx += 1
        sc = rng.uniform(0.95, 1.22)
        ac.place_instance(trees["camphor"], f"Tree_Living_{t_idx:02d}", (4.5, float(ty), 0.30), col_dorm, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))
        ac.place_instance(trees["shrub_round"], f"Shrub_Spine_{idx_t:02d}a", (4.5, float(ty) - 2.1, 0.25), col_dorm, scale=(0.75, 0.75, 0.65))
        ac.place_instance(trees["shrub_round"], f"Shrub_Spine_{idx_t:02d}b", (4.5, float(ty) + 2.1, 0.25), col_dorm, scale=(0.75, 0.75, 0.65))
        if idx_t % 2 == 1:
            ac.place_instance(props["bronze_lamp"], f"Lamp_Spine_{idx_t:02d}", (1.8, float(ty) + 7.0, config.ELEV["plaza"]), col_dorm)
    ac.finalize_bmesh("Central_Spine_Planters", bm_pl, [mats["Mat_Granite_Beige"], mats["Mat_Lawn_Grass"]], col_dorm)
    # West-side boulevard trees tucked cleanly in wide open courtyard gaps (skip narrow Shop-to-Dorm1 gap!)
    for ty_gap in (207.0, 279.5, 317.5, 353.0):
        t_idx += 1
        sc = rng.uniform(0.90, 1.15)
        ac.place_instance(trees["camphor"], f"Tree_Living_{t_idx:02d}", (-14.5, ty_gap, 0.02), col_dorm, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    return col_ne, col_dorm
