"""Zone 3: West 300m Oval Running Track with 100m Sprint Chute, Green Turf Soccer Pitch,
West Rostrum (主席台), Black Wrought-Iron Perimeter Fence, SW Court Plaza & SW Frontage Building."""
import math
import random
import bpy
import bmesh
import config
import assets_common as ac


def _stadium_loop(cx: float, cy: float, half_straight: float, radius: float, n_arc: int = 24) -> list[tuple[float, float]]:
    """Return 2D CCW stadium-oval perimeter points (N-S oriented)."""
    pts: list[tuple[float, float]] = []
    # Top (North) semicircle: angle 0 -> pi
    for i in range(n_arc + 1):
        a = math.pi * i / n_arc
        pts.append((cx + radius * math.cos(a), cy + half_straight + radius * math.sin(a)))
    # Bottom (South) semicircle: angle pi -> 2*pi
    for i in range(n_arc + 1):
        a = math.pi + math.pi * i / n_arc
        pts.append((cx + radius * math.cos(a), cy - half_straight + radius * math.sin(a)))
    return pts


def _add_ring_ribbon(
    bm: bmesh.types.BMesh,
    outer_pts: list[tuple[float, float]],
    inner_pts: list[tuple[float, float]],
    z_bot: float,
    z_top: float,
    mat_idx: int,
) -> None:
    """Create a 3D flat-topped closed ribbon between outer_pts and inner_pts."""
    n = len(outer_pts)
    vo_t = [bm.verts.new((x, y, z_top)) for x, y in outer_pts]
    vi_t = [bm.verts.new((x, y, z_top)) for x, y in inner_pts]
    vo_b = [bm.verts.new((x, y, z_bot)) for x, y in outer_pts]
    vi_b = [bm.verts.new((x, y, z_bot)) for x, y in inner_pts]
    for i in range(n):
        j = (i + 1) % n
        for quad in (
            (vo_t[i], vo_t[j], vi_t[j], vi_t[i]),
            (vo_b[i], vo_b[j], vo_t[j], vo_t[i]),
            (vi_t[i], vi_t[j], vi_b[j], vi_b[i]),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_idx


def _build_running_track(mats: dict, col: bpy.types.Collection) -> tuple[float, float, float, float]:
    """Build 300m red rubber track, west 100m sprint chute, white lane lines, turf infield & goals."""
    sw = config.ZONES["sports_west"]
    tx1, ty1, tx2, ty2 = config.bbox_px_to_m(*sw["track_px"])
    cx = 0.5 * (tx1 + tx2)
    cy = 0.5 * (ty1 + ty2)
    r_out = 0.5 * (tx2 - tx1)       # ~35.9 m
    r_in = r_out - 9.8              # ~26.1 m (8 lanes * 1.22 m)
    half_str = max(10.0, 0.5 * (ty2 - ty1) - r_out)  # ~33.3 m -> straightaway ~66.6 m

    z_track = config.ELEV["track"]
    z_mark = config.ELEV["marking"]

    # 1. Track_Surface: red rubber stadium oval + west 100m straight sprint chute
    bm_t = bmesh.new()
    outer_pts = _stadium_loop(cx, cy, half_str, r_out, n_arc=28)
    inner_pts = _stadium_loop(cx, cy, half_str, r_in, n_arc=28)
    _add_ring_ribbon(bm_t, outer_pts, inner_pts, z_track - 0.04, z_track, 0)
    # West 100m sprint chute extending south past the SW curve (visible on satellite)
    chute_w = 9.8
    ac._add_bm_box(bm_t, (cx - r_out + chute_w * 0.5, cy - half_str - r_out * 0.52, z_track - 0.02), (chute_w, r_out * 1.04, 0.04), 0)
    ac.finalize_bmesh("Track_Surface", bm_t, [mats["Mat_Track_Rubber"]], col)

    # Raised white concrete inner & outer drainage curbs (separate object so Track_Surface Z is exact)
    bm_c = bmesh.new()
    curb_in_pts = _stadium_loop(cx, cy, half_str, r_in - 0.35, n_arc=28)
    _add_ring_ribbon(bm_c, inner_pts, curb_in_pts, z_track - 0.03, z_track + 0.035, 0)
    curb_out_pts = _stadium_loop(cx, cy, half_str, r_out + 0.40, n_arc=28)
    _add_ring_ribbon(bm_c, curb_out_pts, outer_pts, z_track - 0.03, z_track + 0.035, 0)
    ac.finalize_bmesh("Track_Curbs", bm_c, [mats["Mat_Concrete_Light"]], col)

    # 2. Track_Lanes: 7 crisp white lane divider lines strictly above z_track (zero Z-fighting, clean tangent chute)
    bm_l = bmesh.new()
    n_lanes = 8
    lane_w = (r_out - r_in) / n_lanes
    for k in range(1, n_lanes):
        rk = r_in + k * lane_w
        p_out = _stadium_loop(cx, cy, half_str, rk + 0.045, n_arc=28)
        p_in = _stadium_loop(cx, cy, half_str, rk - 0.045, n_arc=28)
        _add_ring_ribbon(bm_l, p_out, p_in, z_mark, z_mark + 0.008, 0)
        # Only extend the outer 3 sprint-chute lines strictly south of the curve tangent without criss-crossing inner curves
        if k >= n_lanes - 3:
            lx = cx - rk
            dy_curve = math.sqrt(max(0.0, r_out * r_out - rk * rk))
            y_start = cy - half_str - dy_curve - 0.4
            y_end = cy - half_str - r_out * 1.02
            if y_start > y_end + 1.0:
                ac._add_bm_box(bm_l, (lx, 0.5 * (y_start + y_end), z_mark + 0.004), (0.09, y_start - y_end, 0.008), 0)
    ac.finalize_bmesh("Track_Lanes", bm_l, [mats["Mat_White_Sign"]], col)

    # 3. Track_Infield_Turf: green striped turf + white football field markings + 2 goals
    bm_g = bmesh.new()
    turf_pts = _stadium_loop(cx, cy, half_str, r_in - 0.38, n_arc=28)
    t_verts = [bm_g.verts.new((px, py, z_track - 0.005)) for px, py in turf_pts]
    f_t = bm_g.faces.new(t_verts)
    f_t.material_index = 0
    bmesh.ops.triangulate(bm_g, faces=[f_t])

    # Soccer pitch white lines (44m x 72m)
    pw, pl = 44.0, 72.0
    lw = 0.14
    zl = z_mark + 0.004
    ac._add_bm_box(bm_g, (cx, cy + pl * 0.5, zl), (pw, lw, 0.01), 1)
    ac._add_bm_box(bm_g, (cx, cy - pl * 0.5, zl), (pw, lw, 0.01), 1)
    ac._add_bm_box(bm_g, (cx - pw * 0.5, cy, zl), (lw, pl, 0.01), 1)
    ac._add_bm_box(bm_g, (cx + pw * 0.5, cy, zl), (lw, pl, 0.01), 1)
    ac._add_bm_box(bm_g, (cx, cy, zl), (pw, lw, 0.01), 1)  # halfway line
    # Center circle
    c_out = [(cx + 6.5 * math.cos(2 * math.pi * i / 28), cy + 6.5 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
    c_in = [(cx + 6.35 * math.cos(2 * math.pi * i / 28), cy + 6.35 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
    _add_ring_ribbon(bm_g, c_out, c_in, z_mark, z_mark + 0.01, 1)
    # Penalty boxes & soccer goals (N and S ends)
    for sign in (-1.0, 1.0):
        ey = cy + sign * (pl * 0.5)
        ac._add_bm_box(bm_g, (cx, ey - sign * 11.0, zl), (24.0, lw, 0.01), 1)
        ac._add_bm_box(bm_g, (cx - 12.0, ey - sign * 5.5, zl), (lw, 11.0, 0.01), 1)
        ac._add_bm_box(bm_g, (cx + 12.0, ey - sign * 5.5, zl), (lw, 11.0, 0.01), 1)
        # Tubular white steel soccer goalposts
        gy = ey + sign * 0.4
        ac._add_bm_cyl(bm_g, (cx - 3.66, gy, z_track + 1.22), 0.06, 0.06, 2.44, segments=8, mat_idx=2)
        ac._add_bm_cyl(bm_g, (cx + 3.66, gy, z_track + 1.22), 0.06, 0.06, 2.44, segments=8, mat_idx=2)
        ac._add_bm_box(bm_g, (cx, gy, z_track + 2.44), (7.44, 0.12, 0.12), 2)
        ac._add_bm_box(bm_g, (cx - 3.66, gy + sign * 0.9, z_track + 1.22), (0.06, 1.8, 2.40), 2)
        ac._add_bm_box(bm_g, (cx + 3.66, gy + sign * 0.9, z_track + 1.22), (0.06, 1.8, 2.40), 2)

    ac.finalize_bmesh("Track_Infield_Turf", bm_g, [mats["Mat_Turf_Green"], mats["Mat_White_Sign"], mats["Mat_Stainless_Steel"]], col)
    return tx1, ty1, tx2, ty2


def _build_rostrum_and_fence(tx1: float, ty1: float, tx2: float, ty2: float, mats: dict, trees: dict, col: bpy.types.Collection) -> None:
    """Build West Rostrum (主席台) with terraced steps & canopy, plus black iron picket track fence."""
    cy = 0.5 * (ty1 + ty2)
    # 1. West Concrete Bleacher Terrace & Rostrum (主席台)
    bm_r = bmesh.new()
    rx_mid = tx1 - 6.5
    # Long concrete apron along west straightaway
    ac._add_bm_box(bm_r, (rx_mid, cy, 0.12), (11.5, ty2 - ty1, 0.24), 0)
    # 5 stepped bleacher tiers flanking the central rostrum
    for step in range(5):
        sx = tx1 - 2.2 - step * 1.15
        sh = 0.45 * (step + 1)
        ac._add_bm_box(bm_r, (sx, cy, sh * 0.5), (1.15, 68.0, sh), 0)
    # Central elevated Rostrum podium (24 m long) + red-brick backdrop wall + cantilevered white canopy
    ac._add_bm_box(bm_r, (tx1 - 5.2, cy, 1.25), (7.2, 24.0, 2.50), 1)
    ac._add_bm_box(bm_r, (tx1 - 8.4, cy, 3.65), (0.65, 24.0, 4.80), 1)
    # Steel columns supporting cantilevered rostrum roof canopy
    for dy in (-10.5, -3.5, 3.5, 10.5):
        ac._add_bm_cyl(bm_r, (tx1 - 7.8, cy + dy, 4.4), 0.18, 0.18, 4.2, segments=10, mat_idx=2)
    ac._add_bm_box(bm_r, (tx1 - 4.8, cy, 6.45), (8.6, 26.0, 0.42), 3, rot_euler=(0.0, math.radians(-5.0), 0.0))
    # Stainless podium front railing
    ac._add_bm_box(bm_r, (tx1 - 1.7, cy, 3.15), (0.08, 23.6, 0.08), 2)
    ac._add_bm_box(bm_r, (tx1 - 1.7, cy, 2.85), (0.06, 23.6, 0.06), 2)
    ac.finalize_bmesh(
        "Track_Rostrum",
        bm_r,
        [mats["Mat_Concrete_Light"], mats["Mat_RedBrick_Tile"], mats["Mat_Stainless_Steel"], mats["Mat_Plaster_White"]],
        col,
    )

    # 2. Track_Fence: low 0.42m red-brick curb + 1.7m black wrought-iron picket fence (track.jpg)
    bm_f = bmesh.new()
    fx_east = tx2 + 2.2
    # East straight fence (y: ty1..ty2)
    flen = ty2 - ty1
    ac._add_bm_box(bm_f, (fx_east, cy, 0.21), (0.36, flen, 0.42), 0)
    ac._add_bm_box(bm_f, (fx_east, cy, 0.65), (0.07, flen, 0.07), 1)
    ac._add_bm_box(bm_f, (fx_east, cy, 2.02), (0.07, flen, 0.07), 1)
    # Brick fence pillars every 8 m & vertical black iron pickets every 0.55 m
    y = ty1
    while y <= ty2:
        ac._add_bm_box(bm_f, (fx_east, y, 1.12), (0.48, 0.48, 2.24), 0)
        y += 8.0
    y = ty1 + 0.6
    while y < ty2:
        ac._add_bm_box(bm_f, (fx_east, y, 1.32), (0.04, 0.04, 1.55), 1)
        y += 0.65
    # South fence segment separating track from SW plaza
    fy_south = ty1 - 1.8
    sw_len = tx2 - tx1 + 4.0
    ac._add_bm_box(bm_f, (0.5 * (tx1 + tx2), fy_south, 0.21), (sw_len, 0.36, 0.42), 0)
    ac._add_bm_box(bm_f, (0.5 * (tx1 + tx2), fy_south, 2.02), (sw_len, 0.07, 0.07), 1)
    x = tx1 - 1.0
    while x <= tx2 + 2.0:
        ac._add_bm_box(bm_f, (x, fy_south, 1.32), (0.04, 0.04, 1.55), 1)
        x += 0.85
    ac.finalize_bmesh("Track_Fence", bm_f, [mats["Mat_RedBrick_Tile"], mats["Mat_Black_Iron"]], col)

    # 3. Mature deciduous camphor tree screen along east side of track (track.jpg)
    rng = random.Random(303)
    for i, ty in enumerate(range(int(ty1 + 6), int(ty2 - 4), 10), 1):
        sc = rng.uniform(1.0, 1.32)
        ac.place_instance(trees["camphor"], f"Tree_TrackScreen_{i:02d}", (fx_east + 5.2, float(ty), 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))


def _build_sw_plaza_and_hall(mats: dict, trees: dict, col: bpy.types.Collection) -> None:
    """Build SW concrete court/assembly plaza and SW 4-5F frontage academic/comprehensive building."""
    sw = config.ZONES["sports_west"]
    px1, py1, px2, py2 = config.bbox_px_to_m(*sw["sw_plaza_px"])
    hx1, hy1, hx2, hy2 = config.bbox_px_to_m(*sw["sw_hall_px"])
    # Ensure clean separation between SW building north face and SW plaza south edge
    if hy2 > py1 - 1.5:
        py1 = hy2 + 2.0

    # 1. SW Concrete Plaza + 4 Outdoor Basketball Courts
    bm_p = bmesh.new()
    z_p = config.ELEV["plaza"]
    z_m = config.ELEV["marking"]
    pw, pd = px2 - px1, py2 - py1
    pcx, pcy = 0.5 * (px1 + px2), 0.5 * (py1 + py2)
    ac._add_bm_box(bm_p, (pcx, pcy, z_p - 0.04), (pw, pd, 0.08), 0)
    # 4 painted turquoise-and-white outdoor basketball courts arranged 2x2 in north half of SW plaza
    for ix, ox in enumerate((-20.0, 18.0)):
        for iy, oy in enumerate((-14.0, 16.0)):
            ccx, ccy = pcx + ox, pcy + oy
            cw, cd = 26.0, 14.0
            ac._add_bm_box(bm_p, (ccx, ccy, z_p + 0.012), (cw, cd, 0.016), 1)
            # White court perimeter & center line
            ac._add_bm_box(bm_p, (ccx, ccy + cd * 0.5, z_m), (cw, 0.12, 0.01), 2)
            ac._add_bm_box(bm_p, (ccx, ccy - cd * 0.5, z_m), (cw, 0.12, 0.01), 2)
            ac._add_bm_box(bm_p, (ccx - cw * 0.5, ccy, z_m), (0.12, cd, 0.01), 2)
            ac._add_bm_box(bm_p, (ccx + cw * 0.5, ccy, z_m), (0.12, cd, 0.01), 2)
            ac._add_bm_box(bm_p, (ccx, ccy, z_m), (0.12, cd, 0.01), 2)
            # Basketball hoops on west & east baselines
            for side in (-1.0, 1.0):
                bx = ccx + side * (cw * 0.5 + 0.9)
                ac._add_bm_box(bm_p, (bx, ccy, z_p + 1.6), (0.14, 0.14, 3.2), 3)
                ac._add_bm_box(bm_p, (bx - side * 0.85, ccy, z_p + 3.15), (0.08, 1.8, 1.05), 2)
    ac.finalize_bmesh(
        "SW_Plaza",
        bm_p,
        [mats["Mat_Concrete_Light"], mats["Mat_Court_Turquoise"], mats["Mat_White_Sign"], mats["Mat_Black_Iron"]],
        col,
    )

    # 2. SW Frontage Building (88.9 x 27.3 m, 4F = 16.0 m + parapet = 17.2 m)
    bm_h = bmesh.new()
    hw, hd = hx2 - hx1, hy2 - hy1
    hcx, hcy = 0.5 * (hx1 + hx2), 0.5 * (hy1 + hy2)
    floors = 4
    fh = 4.0
    total_h = floors * fh  # 16.0 m

    # Dark granite base plinth + main 4F red-brick volume + light horizontal stringcourses
    ac._add_bm_box(bm_h, (hcx, hcy, 0.35), (hw + 0.2, hd + 0.2, 0.70), 1)
    ac._add_bm_box(bm_h, (hcx, hcy, 0.70 + (total_h - 0.70) * 0.5), (hw, hd, total_h - 0.70), 0)
    # South grand stepped entrance portico
    ac._add_bm_box(bm_h, (hcx, hy1 - 1.6, 0.20), (18.0, 3.2, 0.40), 5)
    ac._add_bm_box(bm_h, (hcx, hy1 - 1.2, 4.15), (16.5, 2.8, 0.55), 5)
    for px in (-7.2, -2.6, 2.6, 7.2):
        ac._add_bm_box(bm_h, (hcx + px, hy1 - 2.1, 2.1), (0.75, 0.75, 3.8), 0)

    # Regular recessed 3x2 grid windows on both South and North facades across 12 bays
    n_bays = 12
    bay_w = (hw - 4.0) / n_bays
    for fl in range(floors):
        zm = (fl + 0.55) * fh
        # Subtle horizontal stone stringcourse
        ac._add_bm_box(bm_h, (hcx, hcy, (fl + 1) * fh - 0.08), (hw + 0.24, hd + 0.24, 0.16), 5)
        for b in range(n_bays):
            bx = hx1 + 2.0 + (b + 0.5) * bay_w
            ac._add_framed_window(bm_h, (bx, hy1 - 0.03, zm), min(bay_w * 0.62, 4.2), 2.15, "SOUTH", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm_h, (bx, hy2 + 0.03, zm), min(bay_w * 0.62, 4.2), 2.15, "NORTH", 2, 3, 4, cols=3, rows=2)

    # Flat light-grey roof + red-brick parapet + rooftop stair penthouses
    ac._add_bm_box(bm_h, (hcx, hcy, total_h + 0.12), (hw - 0.6, hd - 0.6, 0.24), 6)
    for py_p in (hy1 + 0.22, hy2 - 0.22):
        ac._add_bm_box(bm_h, (hcx, py_p, total_h + 0.60), (hw, 0.44, 1.20), 0)
        ac._add_bm_box(bm_h, (hcx, py_p, total_h + 1.25), (hw + 0.12, 0.52, 0.12), 5)
    for px_p in (hx1 + 0.22, hx2 - 0.22):
        ac._add_bm_box(bm_h, (px_p, hcy, total_h + 0.60), (0.44, hd, 1.20), 0)
        ac._add_bm_box(bm_h, (px_p, hcy, total_h + 1.25), (0.52, hd + 0.12, 0.12), 5)

    ac.finalize_bmesh(
        "SW_Frontage_Building",
        bm_h,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Concrete_Light"],
            mats["Mat_Roof_Grey"],
        ],
        col,
    )

    # South frontage lawn strip & ornamental trees
    ac.create_box("SW_Frontage_Lawn", (hcx, hy1 - 5.5, config.ELEV["lawn"] - 0.05), (hw, 8.5, 0.10), mats["Mat_Lawn_Grass"], col)
    rng = random.Random(305)
    for i in range(7):
        tx = hx1 + 7.0 + i * 12.5
        ac.place_instance(trees["camphor"], f"Tree_SW_Front_{i+1:02d}", (tx, hy1 - 6.8, 0.02), col, scale=(1.05, 1.05, 1.05), rot_z=rng.uniform(0, 6.28))


def build_zone_sports_west(mats: dict, trees: dict, props: dict) -> bpy.types.Collection:
    """Build Zone 3: 300m Track, Turf Pitch, Rostrum, Iron Fence, SW Plaza & SW Frontage Building."""
    col = ac.get_or_create_collection("Z3_Sports_And_West")
    tx1, ty1, tx2, ty2 = _build_running_track(mats, col)
    _build_rostrum_and_fence(tx1, ty1, tx2, ty2, mats, trees, col)
    _build_sw_plaza_and_hall(mats, trees, col)
    return col
