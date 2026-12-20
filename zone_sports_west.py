"""Zone 3: West 300m Oval Running Track (8-lane West straight with N & S sprint chutes,
unmarked solid green grass infield, North D-zone volleyball court & shot-put circles),
Full-Length West Bleachers & Covered Rostrum (主席台), 3-Band Multi-Sport Courts (5 bare
concrete + 5 turquoise/terracotta painted basketball + 6 fenced volleyball/badminton courts),
3F SW Frontage Building (AI 智能自习室), Kindergarten Yard & Pond-Side Parking Yard."""
import math
import random
import bpy
import bmesh
import config
import assets_common as ac


def _stadium_loop(cx: float, cy: float, half_straight: float, radius: float, n_arc: int = 24) -> list[tuple[float, float]]:
    """Return 2D CCW stadium-oval perimeter points (N-S oriented)."""
    pts: list[tuple[float, float]] = []
    for i in range(n_arc + 1):
        a = math.pi * i / n_arc
        pts.append((cx + radius * math.cos(a), cy + half_straight + radius * math.sin(a)))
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


def _add_circle_ring(bm: bmesh.types.BMesh, cx: float, cy: float, r: float, lw: float, z0: float, z1: float, mat_idx: int) -> None:
    c_out = [(cx + (r + lw * 0.5) * math.cos(2 * math.pi * i / 20), cy + (r + lw * 0.5) * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    c_in = [(cx + (r - lw * 0.5) * math.cos(2 * math.pi * i / 20), cy + (r - lw * 0.5) * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    _add_ring_ribbon(bm, c_out, c_in, z0, z1, mat_idx)


def _build_running_track(mats: dict, col: bpy.types.Collection) -> tuple[float, float, float, float]:
    """Build 300m crimson rubber track with 8-lane west straightaway (N & S sprint chutes),
    unmarked solid green grass infield, and North/South red D-zones with volleyball court
    and shot-put circles (drone #16/#30/#31)."""
    sw = config.ZONES["sports_west"]
    tx1, ty1, tx2, ty2 = config.bbox_px_to_m(*sw["track_px"])
    cx = 0.5 * (tx1 + tx2)
    cy = 0.5 * (ty1 + ty2)
    r_out = 0.5 * (tx2 - tx1)       # ~35.8 m
    r_in = r_out - 8.4              # ~27.4 m (6 main oval lanes; west straight widens to 8 lanes)
    half_str = max(10.0, 0.5 * (ty2 - ty1) - r_out)

    z_track = config.ELEV["track"]
    z_mark = config.ELEV["marking"]

    # 1. Track_Surface: red rubber stadium oval + 8-lane west straightaway with BOTH North & South sprint chutes
    bm_t = bmesh.new()
    outer_pts = _stadium_loop(cx, cy, half_str, r_out, n_arc=28)
    inner_pts = _stadium_loop(cx, cy, half_str, r_in, n_arc=28)
    _add_ring_ribbon(bm_t, outer_pts, inner_pts, z_track - 0.04, z_track, 0)
    # 8-lane west sprint chute strip extending cleanly N & S inside track boundaries (strictly clear of south fence!)
    chute_w = 10.6
    chute_len = half_str * 2.0 + r_out * 1.38
    chute_x0 = cx - r_out - 2.4
    ac._add_bm_box(bm_t, (chute_x0 + chute_w * 0.5, cy, z_track - 0.02), (chute_w, chute_len, 0.04), 0)

    # Red rubber D-zone aprons inside north & south semicircles (drone #16/#31)
    n_arc_d = 24
    for sign in (1.0, -1.0):
        d_pts = []
        for i in range(n_arc_d + 1):
            a = (0.0 if sign > 0 else math.pi) + math.pi * i / n_arc_d
            d_pts.append((cx + (r_in - 0.42) * math.cos(a), cy + sign * half_str + (r_in - 0.42) * math.sin(a)))
        dv = [bm_t.verts.new((px, py, z_track - 0.004)) for px, py in d_pts]
        fd = bm_t.faces.new(dv)
        fd.material_index = 0
        bmesh.ops.triangulate(bm_t, faces=[fd])

    ac.finalize_bmesh("Track_Surface", bm_t, [mats["Mat_Track_Rubber"]], col)

    # Raised white concrete inner drainage curb + clean outer curb (omitting segments that would cut across west chute)
    bm_c = bmesh.new()
    curb_in_pts = _stadium_loop(cx, cy, half_str, r_in - 0.35, n_arc=28)
    _add_ring_ribbon(bm_c, inner_pts, curb_in_pts, z_track - 0.03, z_track + 0.035, 0)
    # Outer curb along east straightaway and curved east-side arcs, plus straight outer border along west chute
    ac._add_bm_box(bm_c, (chute_x0 - 0.22, cy, z_track + 0.005), (0.44, chute_len + 0.4, 0.065), 0)
    ac._add_bm_box(bm_c, (cx + r_out + 0.22, cy, z_track + 0.005), (0.44, half_str * 2.0, 0.065), 0)
    ac.finalize_bmesh("Track_Curbs", bm_c, [mats["Mat_Concrete_Light"]], col)

    # 2. Track_Lanes: crisp white lane lines + clean tangent west sprint chute + D-zone markings
    bm_l = bmesh.new()
    n_lanes = 6
    lane_w = (r_out - r_in) / n_lanes
    for k in range(1, n_lanes):
        rk = r_in + k * lane_w
        p_out = _stadium_loop(cx, cy, half_str, rk + 0.045, n_arc=28)
        p_in = _stadium_loop(cx, cy, half_str, rk - 0.045, n_arc=28)
        _add_ring_ribbon(bm_l, p_out, p_in, z_mark, z_mark + 0.008, 0)

    # Extra 2 outer sprint lanes on west straightaway running cleanly inside chute_len (zero overhang!)
    for extra in (0, 1, 2):
        lx = cx - r_out - extra * 1.15
        ac._add_bm_box(bm_l, (lx, cy, z_mark + 0.004), (0.09, chute_len - 0.6, 0.008), 0)
    # Finish / start line across west straightaway
    ac._add_bm_box(bm_l, (chute_x0 + chute_w * 0.5, cy - half_str, z_mark + 0.006), (chute_w - 0.4, 0.14, 0.008), 0)

    # North Red D-zone: White-lined Volleyball Court (18m x 9m) + net + 2 shot-put circles (drone #16/#31)
    vc_y = cy + half_str + r_in * 0.44
    vw, vd = 18.0, 9.0
    zl = z_mark + 0.004
    ac._add_bm_box(bm_l, (cx, vc_y + vd * 0.5, zl), (vw, 0.12, 0.008), 0)
    ac._add_bm_box(bm_l, (cx, vc_y - vd * 0.5, zl), (vw, 0.12, 0.008), 0)
    ac._add_bm_box(bm_l, (cx - vw * 0.5, vc_y, zl + 0.002), (0.12, vd, 0.008), 0)
    ac._add_bm_box(bm_l, (cx + vw * 0.5, vc_y, zl + 0.002), (0.12, vd, 0.008), 0)
    ac._add_bm_box(bm_l, (cx, vc_y, zl + 0.002), (0.12, vd, 0.008), 0)
    # Volleyball net posts & sleek open-wire net (thin white top/bottom tape + slender dark mesh bars)
    ac._add_bm_cyl(bm_l, (cx, vc_y - vd * 0.5 - 0.5, z_track + 1.25), 0.05, 0.05, 2.5, segments=8, mat_idx=1)
    ac._add_bm_cyl(bm_l, (cx, vc_y + vd * 0.5 + 0.5, z_track + 1.25), 0.05, 0.05, 2.5, segments=8, mat_idx=1)
    ac._add_bm_box(bm_l, (cx, vc_y, z_track + 2.38), (0.04, vd + 0.8, 0.07), 0)  # white top tape
    ac._add_bm_box(bm_l, (cx, vc_y, z_track + 1.50), (0.03, vd + 0.8, 0.04), 1)  # dark bottom cable
    for k_m in range(7):
        my_m = vc_y - vd * 0.45 + (vd * 0.90) * (k_m / 6.0)
        ac._add_bm_box(bm_l, (cx, my_m, z_track + 1.94), (0.025, 0.025, 0.86), 1)
    # Shot-put circles in North & South D-zones
    for sign in (1.0, -1.0):
        dy_sp = cy + sign * (half_str + r_in * 0.72)
        _add_circle_ring(bm_l, cx - 10.5, dy_sp, 1.15, 0.12, z_mark, z_mark + 0.008, 0)
        _add_circle_ring(bm_l, cx + 10.5, dy_sp, 1.15, 0.12, z_mark, z_mark + 0.008, 0)

    # South Red D-zone: jump/court boundary markings (drone #31)
    sc_y = cy - half_str - r_in * 0.44
    ac._add_bm_box(bm_l, (cx, sc_y + 4.2, zl), (16.0, 0.12, 0.008), 0)
    ac._add_bm_box(bm_l, (cx, sc_y - 4.2, zl), (16.0, 0.12, 0.008), 0)
    ac._add_bm_box(bm_l, (cx - 8.0, sc_y, zl + 0.002), (0.12, 8.4, 0.008), 0)
    ac._add_bm_box(bm_l, (cx + 8.0, sc_y, zl + 0.002), (0.12, 8.4, 0.008), 0)

    ac.finalize_bmesh("Track_Lanes", bm_l, [mats["Mat_White_Sign"], mats["Mat_Black_Iron"]], col)

    # 3. Track_Infield_Turf: COMPLETELY UNMARKED solid green grass rectangle (NO soccer lines/goals, drone #16/#31)
    bm_g = bmesh.new()
    ac._add_bm_box(bm_g, (cx, cy, z_track - 0.004), ((r_in - 0.45) * 2.0, half_str * 2.0, 0.012), 0)
    ac.finalize_bmesh("Track_Infield_Turf", bm_g, [mats["Mat_Turf_Green"]], col)
    return tx1, ty1, tx2, ty2


def _build_rostrum_and_fence(tx1: float, ty1: float, tx2: float, ty2: float, mats: dict, trees: dict, col: bpy.types.Collection) -> None:
    """Build full-length West 10-tier Concrete Bleachers + Central Red-Brick Covered Rostrum
    (主席台), black wrought-iron track fence, and dense East tree screen (drone #16/#30/#31)."""
    cy = 0.5 * (ty1 + ty2)
    bleacher_len = min(108.0, (ty2 - ty1) - 10.0)  # spans nearly the entire west straightaway

    # 1. Full-Length West Concrete Bleachers (7 realistic gentle green tiers, 2.1m high)
    #    + Flush Central Covered Red-Brick Rostrum (主席台, Photo 3 proportions)
    bm_r = bmesh.new()
    bleach_x0 = tx1 - 3.6  # clear of 8-lane west sprint chute
    ac._add_bm_box(bm_r, (bleach_x0 - 3.6, cy, 0.10), (9.2, bleacher_len + 4.0, 0.20), 0)

    rostrum_len = 30.0
    wing_len = (bleacher_len - rostrum_len) * 0.5
    n_tiers = 7
    tier_d = 0.85
    tier_h = 0.30
    top_h = n_tiers * tier_h  # 2.10 m (realistic school stadium bleacher height, Photo 3)

    for sign in (-1.0, 1.0):
        w_cy = cy + sign * (rostrum_len * 0.5 + wing_len * 0.5)
        for step in range(n_tiers):
            sx = bleach_x0 - step * tier_d
            sh = tier_h * (step + 1)
            ac._add_bm_box(bm_r, (sx, w_cy, sh * 0.5), (tier_d + 0.02, wing_len, sh), 6)  # green concrete bleachers
        # Central concrete stair aisle cutting each bleacher wing
        for step in range(n_tiers):
            sx = bleach_x0 - step * tier_d
            sh = tier_h * (step + 1) + 0.03
            ac._add_bm_box(bm_r, (sx, w_cy, sh * 0.5), (tier_d + 0.04, 1.8, sh), 4)
        # Low back safety wall along top tier
        ac._add_bm_box(bm_r, (bleach_x0 - n_tiers * tier_d - 0.15, w_cy, top_h + 0.48), (0.34, wing_len, 0.96), 0)

    # Lower 3 gentle green seating tiers directly in front of the central Rostrum (Photo 3)
    for step in range(3):
        sx = bleach_x0 - step * tier_d
        sh = tier_h * (step + 1)
        ac._add_bm_box(bm_r, (sx, cy, sh * 0.5), (tier_d + 0.02, rostrum_len - 4.8, sh), 6)

    # Two symmetrical flanking staircases ascending the red-brick Rostrum podium (Photo 3)
    for sign in (-1.0, 1.0):
        st_y = cy + sign * (rostrum_len * 0.5 - 1.15)
        for st in range(7):
            ac._add_bm_box(bm_r, (bleach_x0 - st * 0.42, st_y, (st + 1) * 0.16), (0.44, 2.1, (st + 1) * 0.32), 0)
        ac._add_bm_box(bm_r, (bleach_x0 - 1.35, st_y + sign * 1.02, 1.45), (3.1, 0.14, 0.72), 1, rot_euler=(0, math.radians(-28), 0))

    # Central Red-Brick Covered Rostrum (主席台) flush with bleacher height (Photo 3):
    # 2.15m red-brick podium base with small storage windows + 10 white square columns + red banner fascia roof
    podium_x = bleach_x0 - 4.5
    ac._add_bm_box(bm_r, (podium_x, cy, top_h * 0.5 + 0.05), (4.8, rostrum_len, top_h + 0.10), 1)
    # Recessed small ground-floor storage windows along podium front face (Photo 3)
    for wy in (-9.6, -6.4, -3.2, 0.0, 3.2, 6.4, 9.6):
        ac._add_bm_box(bm_r, (podium_x + 2.42, cy + wy, 1.35), (0.10, 0.92, 0.88), 4)
        ac._add_bm_box(bm_r, (podium_x + 2.45, cy + wy, 1.35), (0.05, 0.76, 0.72), 3)
    ac._add_bm_box(bm_r, (podium_x - 2.2, cy, top_h + 1.55), (0.55, rostrum_len, 3.10), 1)  # rear brick backdrop
    # 10 crisp white/cream square colonnade pillars supporting cantilevered roof (Photo 3)
    for idx_c in range(10):
        dy = -13.5 + idx_c * 3.0
        ac._add_bm_box(bm_r, (podium_x + 2.15, cy + dy, top_h + 1.55), (0.36, 0.36, 3.10), 3)
    # Sleek cantilevered flat roof slab + vivid red banner fascia across the full front (Photo 3)
    ac._add_bm_box(bm_r, (podium_x + 0.4, cy, top_h + 3.28), (6.4, rostrum_len + 1.6, 0.44), 1)
    ac._add_bm_box(bm_r, (podium_x + 3.62, cy, top_h + 3.28), (0.06, rostrum_len + 1.4, 0.34), 7)  # vivid red banner fascia
    ac._add_bm_box(bm_r, (podium_x + 0.4, cy, top_h + 3.54), (5.9, rostrum_len + 1.1, 0.10), 5)
    # Stainless podium front guardrail
    ac._add_bm_box(bm_r, (podium_x + 2.35, cy, top_h + 1.02), (0.07, rostrum_len - 0.6, 0.07), 2)
    ac._add_bm_box(bm_r, (podium_x + 2.35, cy, top_h + 0.68), (0.05, rostrum_len - 0.6, 0.05), 2)

    ac.finalize_bmesh(
        "Track_Rostrum",
        bm_r,
        [
            mats["Mat_Concrete_Light"], mats["Mat_RedBrick_Tile"],
            mats["Mat_Stainless_Steel"], mats["Mat_Plaster_White"],
            mats["Mat_Concrete_Dark"], mats["Mat_Roof_Tar"],
            mats["Mat_Bleacher_Green"], mats["Mat_Bulletin_Red"],
        ],
        col,
    )

    # 2. Track_Fence: low 0.42m red-brick curb + 1.7m black wrought-iron picket fence
    #    with a clean 6.0m open entrance gate at gate_y = ty1 + 26.0 (Photo 4)
    bm_f = bmesh.new()
    fx_east = tx2 + 2.2
    gate_y = ty1 + 26.0
    gate_half = 3.0
    g_y0, g_y1 = gate_y - gate_half, gate_y + gate_half

    # Split east fence cleanly into south & north segments around the open entrance gate
    for seg_y0, seg_y1 in ((ty1, g_y0), (g_y1, ty2)):
        seg_len = seg_y1 - seg_y0
        seg_cy = 0.5 * (seg_y0 + seg_y1)
        if seg_len > 0.5:
            ac._add_bm_box(bm_f, (fx_east, seg_cy, 0.21), (0.36, seg_len, 0.42), 0)
            ac._add_bm_box(bm_f, (fx_east, seg_cy, 0.65), (0.07, seg_len, 0.07), 1)
            ac._add_bm_box(bm_f, (fx_east, seg_cy, 2.02), (0.07, seg_len, 0.07), 1)
            y = seg_y0 + 0.6
            while y < seg_y1 - 0.3:
                ac._add_bm_box(bm_f, (fx_east, y, 1.32), (0.04, 0.04, 1.55), 1)
                y += 0.65
    y = ty1
    while y <= ty2:
        if not (g_y0 - 0.8 < y < g_y1 + 0.8):
            ac._add_bm_box(bm_f, (fx_east, y, 1.12), (0.48, 0.48, 2.24), 0)
        y += 8.0
    # Two substantial red-brick gate piers framing the open track entrance + open picket iron gate leaves
    for py_g, leaf_dir in ((g_y0, -1.0), (g_y1, 1.0)):
        ac._add_bm_box(bm_f, (fx_east, py_g, 1.22), (0.62, 0.62, 2.44), 0)
        # Open wrought-iron picket gate leaf swung neatly inward (west) along track edge
        ly_leaf = py_g + leaf_dir * 0.16
        ac._add_bm_box(bm_f, (fx_east - 1.35, ly_leaf, 1.92), (2.2, 0.06, 0.06), 1)  # top rail
        ac._add_bm_box(bm_f, (fx_east - 1.35, ly_leaf, 0.36), (2.2, 0.06, 0.06), 1)  # bottom rail
        for k_p in range(7):
            px_leaf = fx_east - 0.35 - k_p * (2.0 / 6.0)
            ac._add_bm_box(bm_f, (px_leaf, ly_leaf, 1.14), (0.04, 0.04, 1.56), 1)

    fy_south = ty1 - 2.8
    sw_len = tx2 - tx1 + 7.2
    ac._add_bm_box(bm_f, (0.5 * (tx1 + tx2) - 1.2, fy_south, 0.21), (sw_len, 0.36, 0.42), 0)
    ac._add_bm_box(bm_f, (0.5 * (tx1 + tx2) - 1.2, fy_south, 2.02), (sw_len, 0.07, 0.07), 1)
    x = tx1 - 4.2
    while x <= tx2 + 2.0:
        ac._add_bm_box(bm_f, (x, fy_south, 1.32), (0.04, 0.04, 1.55), 1)
        x += 0.85
    ac.finalize_bmesh("Track_Fence", bm_f, [mats["Mat_RedBrick_Tile"], mats["Mat_Black_Iron"]], col)

    # 3. Dense wall of tall mature broadleaf trees lining the entire east border of the track
    #    (skip the open gate entrance gap so no trunk blocks entry!)
    rng = random.Random(303)
    for i, ty in enumerate(range(int(ty1 + 4), int(ty2 - 2), 7), 1):
        if g_y0 - 2.2 <= float(ty) <= g_y1 + 2.2:
            continue
        sc = rng.uniform(1.08, 1.42)
        ac.place_instance(trees["camphor"], f"Tree_TrackScreen_{i:02d}", (fx_east + 4.8, float(ty), 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 4. Sycamore Pedestrian Avenue (梧桐大道) details between Track East Fence & Teaching Wings (Photos 4 & 5):
    #    solid grounded entrance landing at the open gate, curbed tree planter beds, hedges, streetlamps & palms
    bm_av = bmesh.new()
    # Solid flush-grounded concrete entrance apron & low threshold seamlessly connecting avenue through the open gate
    ac._add_bm_box(bm_av, (fx_east + 0.8, gate_y, 0.04), (2.4, 6.2, 0.08), 0)
    # Continuous curbed green tree-planter strip under the TrackScreen trees (broken cleanly at the gate entrance)
    for seg_y0, seg_y1 in ((ty1 + 1.0, g_y0 - 0.6), (g_y1 + 0.6, ty2 - 1.0)):
        seg_len = seg_y1 - seg_y0
        seg_cy = 0.5 * (seg_y0 + seg_y1)
        if seg_len > 1.0:
            ac._add_bm_box(bm_av, (fx_east + 4.8, seg_cy, 0.08), (2.3, seg_len, 0.16), 0)  # concrete planter curb
            ac._add_bm_box(bm_av, (fx_east + 4.8, seg_cy, 0.14), (1.95, seg_len - 0.35, 0.08), 5)  # lush lawn soil bed
    # East curb low trimmed evergreen hedge strip along the teaching wing gables (Photo 4)
    ac._add_bm_box(bm_av, (-76.2, 112.0, 0.36), (0.85, 96.0, 0.72), 1)
    # Tall silver horizontal-arm streetlamps along Sycamore Avenue (Photo 4)
    for ly in (78.0, 108.0, 138.0, 168.0):
        ac._add_bm_cyl(bm_av, (-76.6, ly, 3.6), 0.09, 0.06, 7.2, segments=8, mat_idx=2)
        ac._add_bm_box(bm_av, (-77.5, ly, 7.1), (1.8, 0.08, 0.08), 2)
        ac._add_bm_box(bm_av, (-78.3, ly, 7.02), (0.46, 0.24, 0.10), 3)
    # Dark vertical-bar iron perimeter fence strictly OUTSIDE east edge of SW basketball courts (Photo 5)
    ac._add_bm_box(bm_av, (-82.6, 92.0, 0.18), (0.30, 82.0, 0.36), 0)
    ac._add_bm_box(bm_av, (-82.6, 92.0, 1.52), (0.06, 82.0, 0.06), 4)
    ac._add_bm_box(bm_av, (-82.6, 92.0, 0.52), (0.05, 82.0, 0.05), 4)
    for fy_p in range(52, 133, 2):
        ac._add_bm_box(bm_av, (-82.6, float(fy_p), 1.02), (0.04, 0.04, 1.05), 4)
    ac.finalize_bmesh(
        "Sycamore_Avenue_Details",
        bm_av,
        [
            mats["Mat_Concrete_Light"], mats["Mat_Foliage_Camphor"],
            mats["Mat_Stainless_Steel"], mats["Mat_Lamp_Globe"], mats["Mat_Black_Iron"],
            mats["Mat_Lawn_Grass"],
        ],
        col,
    )
    # Windmill palms tucked beside the red-brick teaching-wing gables along Sycamore Avenue (Photo 4)
    for pi, py_p in enumerate((88.0, 128.0, 142.0), 1):
        ac.place_instance(trees["palm"], f"Tree_AvenuePalm_{pi:02d}", (-76.4, py_p, 0.04), col, scale=(0.95, 0.95, 1.05))


def _add_basketball_court_ns(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    cw: float,
    cd: float,
    z_p: float,
    z_m: float,
    painted: bool,
) -> None:
    """Add one N-S oriented basketball court with 3-point arcs, free-throw lanes,
    angled steel backboard braces, orange rims & nets."""
    # Materials: 0=Concrete_Light, 1=Court_Turquoise, 2=Court_Terracotta, 3=White_Sign, 4=Sign_Blue, 5=Black_Iron, 6=Rim_Orange
    if painted:
        ac._add_bm_box(bm, (cx, cy, z_p + 0.010), (cw + 1.8, cd + 2.0, 0.014), 2)
        ac._add_bm_box(bm, (cx, cy, z_p + 0.016), (cw, cd, 0.012), 1)
        for sign in (-1.0, 1.0):
            ac._add_bm_box(bm, (cx, cy + sign * (cd * 0.5 - 2.6), z_p + 0.020), (4.4, 5.2, 0.010), 2)
    # Crisp white perimeter, center line & center circle
    ac._add_bm_box(bm, (cx, cy + cd * 0.5, z_m), (cw, 0.12, 0.008), 3)
    ac._add_bm_box(bm, (cx, cy - cd * 0.5, z_m), (cw, 0.12, 0.008), 3)
    ac._add_bm_box(bm, (cx - cw * 0.5, cy, z_m + 0.002), (0.12, cd, 0.008), 3)
    ac._add_bm_box(bm, (cx + cw * 0.5, cy, z_m + 0.002), (0.12, cd, 0.008), 3)
    ac._add_bm_box(bm, (cx, cy, z_m), (cw, 0.12, 0.008), 3)
    _add_circle_ring(bm, cx, cy, 1.75, 0.10, z_m, z_m + 0.008, 3)

    # Free-throw boxes, free-throw circles, 3-point arcs, and detailed basketball hoops on N & S baselines
    for sign in (-1.0, 1.0):
        base_y = cy + sign * (cd * 0.5)
        ft_y = base_y - sign * 5.2
        # Free-throw key outline
        ac._add_bm_box(bm, (cx, ft_y, z_m + 0.002), (4.4, 0.10, 0.008), 3)
        ac._add_bm_box(bm, (cx - 2.2, 0.5 * (base_y + ft_y), z_m + 0.002), (0.10, 5.2, 0.008), 3)
        ac._add_bm_box(bm, (cx + 2.2, 0.5 * (base_y + ft_y), z_m + 0.002), (0.10, 5.2, 0.008), 3)
        _add_circle_ring(bm, cx, ft_y, 1.65, 0.09, z_m, z_m + 0.008, 3)
        # 3-point arc (14 segments centered at hoop)
        hoop_y = base_y - sign * 1.25
        r3 = min(5.6, cw * 0.44)
        n_arc = 14
        for k in range(n_arc):
            a0 = (math.pi if sign > 0 else 0.0) + math.pi * (k / n_arc)
            a1 = (math.pi if sign > 0 else 0.0) + math.pi * ((k + 1) / n_arc)
            am = 0.5 * (a0 + a1)
            seg_l = 2.0 * r3 * math.sin(math.pi / (2.0 * n_arc)) + 0.04
            ax = cx + r3 * math.cos(am)
            ay = hoop_y + r3 * math.sin(am)
            ac._add_bm_box(bm, (ax, ay, z_m + 0.002), (seg_l, 0.10, 0.008), 3, rot_euler=(0, 0, am + math.pi * 0.5))

        # Detailed basketball stanchion: blue steel column + cantilevered arm + angled brace + backboard + orange rim + net
        by = base_y + sign * 0.90
        ac._add_bm_box(bm, (cx, by, z_p + 1.55), (0.16, 0.16, 3.10), 4)
        ac._add_bm_box(bm, (cx, by - sign * 0.45, z_p + 3.02), (0.12, 0.95, 0.12), 4)
        ac._add_bm_box(bm, (cx, by - sign * 0.38, z_p + 2.55), (0.08, 0.95, 0.08), 4, rot_euler=(sign * 0.65, 0.0, 0.0))
        ac._add_bm_box(bm, (cx, by - sign * 0.90, z_p + 3.12), (1.80, 0.07, 1.05), 3)
        # Orange steel rim + white open net cone
        rim_y = by - sign * 1.18
        ac._add_bm_cyl(bm, (cx, rim_y, z_p + 2.86), 0.24, 0.24, 0.04, segments=12, mat_idx=6)
        ac._add_bm_cyl(bm, (cx, rim_y, z_p + 2.66), 0.14, 0.22, 0.36, segments=10, mat_idx=3)


def _build_sw_plaza_and_hall(mats: dict, trees: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build 3-band outdoor multi-sport courts (5 concrete + 5 painted basketball + 6 fenced
    volleyball/badminton courts), 3F SW Building (AI 智能自习室), Kindergarten Yard & Pond Parking Yard."""
    sw = config.ZONES["sports_west"]
    px1, py1, px2, py2 = config.bbox_px_to_m(*sw["sw_plaza_px"])
    hx1, hy1, hx2, hy2 = config.bbox_px_to_m(*sw["sw_hall_px"])
    if hy2 > py1 - 1.5:
        py1 = hy2 + 2.0

    # 1. SW_Plaza: 3 Distinct E-W Bands (South -> North: 5 concrete BB, 5 painted BB, 6 fenced VB/Badminton)
    bm_p = bmesh.new()
    z_p = config.ELEV["plaza"]
    z_m = config.ELEV["marking"]
    pw, pd = px2 - px1, py2 - py1
    pcx, pcy = 0.5 * (px1 + px2), 0.5 * (py1 + py2)
    # Base concrete slab spanning all 3 court bands
    ac._add_bm_box(bm_p, (pcx, pcy, z_p - 0.04), (pw, pd, 0.08), 0)

    # Band 1 (South): 5 bare grey concrete N-S basketball courts (drone #14/#15/#28/#34)
    c1x1, c1y1, c1x2, c1y2 = config.bbox_px_to_m(*sw["sw_courts_concrete_px"])
    c1y1 = max(c1y1, py1 + 1.0)
    b1_cy = 0.5 * (c1y1 + c1y2)
    b1_cd = min(25.5, (c1y2 - c1y1) - 3.5)
    for i in range(5):
        ccx = c1x1 + 9.0 + i * ((c1x2 - c1x1 - 18.0) / 4.0)
        _add_basketball_court_ns(bm_p, ccx, b1_cy, 13.5, b1_cd, z_p, z_m, painted=False)

    # Band 2 (Middle): 5 vivid turquoise-green & terracotta-red silicon-PU basketball courts (drone #14/#28/#34)
    c2x1, c2y1, c2x2, c2y2 = config.bbox_px_to_m(*sw["sw_courts_painted_px"])
    b2_cy = 0.5 * (c2y1 + c2y2)
    b2_cd = min(25.0, (c2y2 - c2y1) - 3.5)
    for i in range(5):
        ccx = c2x1 + 9.0 + i * ((c2x2 - c2x1 - 18.0) / 4.0)
        _add_basketball_court_ns(bm_p, ccx, b2_cy, 13.5, b2_cd, z_p, z_m, painted=True)

    # Band 3 (North): 6 grey concrete volleyball/badminton courts enclosed by wire-mesh fence + west fitness bars (drone #14/#31)
    c3x1, c3y1, c3x2, c3y2 = config.bbox_px_to_m(*sw["sw_courts_volleyball_px"])
    c3y1 += 1.6  # crisp walkway clearance between Band-2 hoops and Band-3 perimeter fence
    b3_cy = 0.5 * (c3y1 + c3y2)
    vb_x0 = c3x1 + 11.0  # reserve far-west 10m for outdoor fitness bars
    vb_w_tot = c3x2 - vb_x0 - 2.0
    slot_w = vb_w_tot / 6.0
    for i in range(6):
        vcx = vb_x0 + (i + 0.5) * slot_w
        vw_c, vd_c = min(slot_w - 2.4, 9.5), min((c3y2 - c3y1) - 4.8, 16.5)
        ac._add_bm_box(bm_p, (vcx, b3_cy + vd_c * 0.5, z_m), (vw_c, 0.14, 0.008), 3)
        ac._add_bm_box(bm_p, (vcx, b3_cy - vd_c * 0.5, z_m), (vw_c, 0.14, 0.008), 3)
        ac._add_bm_box(bm_p, (vcx - vw_c * 0.5, b3_cy, z_m + 0.002), (0.14, vd_c, 0.008), 3)
        ac._add_bm_box(bm_p, (vcx + vw_c * 0.5, b3_cy, z_m + 0.002), (0.14, vd_c, 0.008), 3)
        ac._add_bm_box(bm_p, (vcx, b3_cy, z_m), (vw_c, 0.14, 0.008), 3)
        # Sleek open-wire net: thin white top tape + slender dark mesh bars on posts (no opaque white wall!)
        ac._add_bm_cyl(bm_p, (vcx - vw_c * 0.5 - 0.3, b3_cy, z_p + 1.15), 0.04, 0.04, 2.3, segments=6, mat_idx=5)
        ac._add_bm_cyl(bm_p, (vcx + vw_c * 0.5 + 0.3, b3_cy, z_p + 1.15), 0.04, 0.04, 2.3, segments=6, mat_idx=5)
        ac._add_bm_box(bm_p, (vcx, b3_cy, z_p + 2.22), (vw_c + 0.4, 0.035, 0.06), 3)
        ac._add_bm_box(bm_p, (vcx, b3_cy, z_p + 1.48), (vw_c + 0.4, 0.025, 0.035), 5)
        for k_m in range(6):
            mx_m = vcx - vw_c * 0.45 + (vw_c * 0.90) * (k_m / 5.0)
            ac._add_bm_box(bm_p, (mx_m, b3_cy, z_p + 1.85), (0.022, 0.022, 0.72), 5)
    # Clean anchored north boundary fence ONLY (removed extra bisecting south fence protruding into walkway!)
    fh_f = 3.2
    fy_north = c3y2 - 0.5
    fence_x1 = c3x2 - 1.5
    ac._add_bm_box(bm_p, (0.5 * (vb_x0 + fence_x1), fy_north, z_p + fh_f), (fence_x1 - vb_x0, 0.07, 0.07), 5)
    ac._add_bm_box(bm_p, (0.5 * (vb_x0 + fence_x1), fy_north, z_p + fh_f * 0.5), (fence_x1 - vb_x0, 0.05, 0.05), 5)
    n_posts = max(4, int((fence_x1 - vb_x0) / 5.0))
    for pi in range(n_posts + 1):
        px_f = vb_x0 + (fence_x1 - vb_x0) * (pi / n_posts)
        ac._add_bm_box(bm_p, (px_f, fy_north, z_p + fh_f * 0.5), (0.08, 0.08, fh_f), 5)
    # Outdoor fitness/horizontal bars on far west end of Band 3 seated on a terracotta safety pad
    ac._add_bm_box(bm_p, (c3x1 + 5.5, b3_cy - 2.75, z_p + 0.015), (9.0, 5.2, 0.03), 2)
    for k in range(4):
        fx = c3x1 + 2.5 + k * 2.0
        ac._add_bm_cyl(bm_p, (fx, b3_cy - 4.0, z_p + 1.25), 0.04, 0.04, 2.5, segments=6, mat_idx=4)
        ac._add_bm_cyl(bm_p, (fx, b3_cy - 1.5, z_p + 1.25), 0.04, 0.04, 2.5, segments=6, mat_idx=4)
        ac._add_bm_box(bm_p, (fx, b3_cy - 2.75, z_p + 2.45), (0.06, 2.55, 0.06), 4)

    ac.finalize_bmesh(
        "SW_Plaza",
        bm_p,
        [
            mats["Mat_Concrete_Light"], mats["Mat_Court_Turquoise"],
            mats["Mat_Court_Terracotta"], mats["Mat_White_Sign"],
            mats["Mat_Sign_Blue"], mats["Mat_Black_Iron"],
            mats["Mat_Rim_Orange"],
        ],
        col,
    )

    # Complete the South Half of the West-Campus Tree Belt (between SW courts and West teaching wings, drone #28-#34)
    rng_sw = random.Random(319)
    for ti, ty in enumerate(range(int(py1 + 4), int(py2 - 2), 8), 1):
        sc = rng_sw.uniform(1.08, 1.40)
        ac.place_instance(trees["camphor"], f"Tree_SWCourtBelt_{ti:02d}", (px2 + 4.2, float(ty), 0.02), col, scale=(sc, sc, sc), rot_z=rng_sw.uniform(0, 6.28))

    # 2. SW 3-Story Frontage Building (3F = 12.0 m + parapet = 13.2 m, drone #14/#15/#28/#33/#34)
    bm_h = bmesh.new()
    hw, hd = hx2 - hx1, hy2 - hy1
    hcx, hcy = 0.5 * (hx1 + hx2), 0.5 * (hy1 + hy2)
    floors = 3
    fh = 4.0
    total_h = floors * fh  # 12.0 m

    ac._add_bm_box(bm_h, (hcx, hcy, 0.35), (hw + 0.2, hd + 0.2, 0.70), 1)
    ac._add_bm_box(bm_h, (hcx, hcy, 0.70 + (total_h - 0.70) * 0.5), (hw, hd, total_h - 0.70), 0)

    # Renovated South face: white vertical pilasters + teal window frames + blue AI 智能自习室 fascia (drone #28/#33/#34)
    n_bays = 14
    bay_w = (hw - 4.0) / n_bays
    for b in range(n_bays + 1):
        px = hx1 + 2.0 + b * bay_w
        ac._add_bm_box(bm_h, (px, hy1 - 0.10, total_h * 0.5 + 0.3), (0.48, 0.22, total_h - 0.4), 7)
    # Bright blue horizontal signboard fascia on South face ("AI 智能自习室")
    ac._add_bm_box(bm_h, (hcx + 12.0, hy1 - 0.18, fh * 1.08), (22.0, 0.16, 1.35), 8)

    for fl in range(floors):
        zm = (fl + 0.55) * fh
        ac._add_bm_box(bm_h, (hcx, hcy, (fl + 1) * fh - 0.08), (hw + 0.22, hd + 0.22, 0.16), 5)
        for b in range(n_bays):
            bx = hx1 + 2.0 + (b + 0.5) * bay_w
            ac._add_framed_window(bm_h, (bx, hy1 - 0.03, zm), min(bay_w * 0.68, 4.0), 2.15, "SOUTH", 2, 3, 4, cols=3, rows=2)
            ac._add_framed_window(bm_h, (bx, hy2 + 0.03, zm), min(bay_w * 0.64, 3.8), 2.10, "NORTH", 2, 3, 4, cols=3, rows=2)
            # White outdoor AC condenser units seated cleanly on red-brick spandrel below window sill (drone #15)
            if fl >= 1:
                ac._add_bm_box(bm_h, (bx + bay_w * 0.28, hy2 + 0.24, fl * fh + 0.44), (0.82, 0.34, 0.54), 9)

    # Light-grey flat concrete roof + red-brick parapet + 2 small stair housings (drone #14/#15/#28)
    ac._add_bm_box(bm_h, (hcx, hcy, total_h + 0.12), (hw - 0.6, hd - 0.6, 0.24), 6)
    for py_p in (hy1 + 0.22, hy2 - 0.22):
        ac._add_bm_box(bm_h, (hcx, py_p, total_h + 0.55), (hw, 0.44, 1.10), 0)
        ac._add_bm_box(bm_h, (hcx, py_p, total_h + 1.15), (hw + 0.12, 0.52, 0.12), 5)
    for px_p in (hx1 + 0.22, hx2 - 0.22):
        ac._add_bm_box(bm_h, (px_p, hcy, total_h + 0.55), (0.44, hd, 1.10), 0)
        ac._add_bm_box(bm_h, (px_p, hcy, total_h + 1.15), (0.52, hd + 0.12, 0.12), 5)
    for sh_x in (hcx - hw * 0.26, hcx + hw * 0.26):
        ac._add_bm_box(bm_h, (sh_x, hcy + hd * 0.22, total_h + 1.55), (6.5, 5.2, 2.9), 7)
        ac._add_bm_box(bm_h, (sh_x, hcy + hd * 0.22, total_h + 3.06), (6.8, 5.5, 0.16), 6)
    # Rooftop exhaust curbs & solar/vent equipment on SW Building roof
    for rx in (hcx - hw * 0.36, hcx - hw * 0.10, hcx + hw * 0.10, hcx + hw * 0.36):
        ac._add_bm_box(bm_h, (rx, hcy - hd * 0.15, total_h + 0.52), (1.4, 1.4, 0.58), 5)
        ac._add_bm_box(bm_h, (rx, hcy - hd * 0.15, total_h + 0.88), (1.65, 1.65, 0.14), 9)

    ac.finalize_bmesh(
        "SW_Frontage_Building",
        bm_h,
        [
            mats["Mat_RedBrick_Tile"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Concrete_Light"],
            mats["Mat_Roof_Grey"], mats["Mat_Plaster_White"],
            mats["Mat_Sign_Blue"], mats["Mat_AC_White"],
        ],
        col,
    )

    # Raised 3D white text "AI 智能自习室" on SW Building south blue fascia (drone #28/#33)
    ac.create_3d_text(
        "SW_Building_Sign_AI",
        config.SIGNAGE_TEXT["sw_study_room"],
        "slogan",
        size=0.82,
        extrude=0.05,
        location=(hcx + 12.0, hy1 - 0.30, fh * 1.08),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_White_Sign"],
        col=col,
    )

    # 3. Kindergarten Activity Yard (green turf + red mini-track strip + colorful playground slides, drone #28/#33/#34)
    kx1, ky1, kx2, ky2 = config.bbox_px_to_m(*sw["sw_kindergarten_px"])
    ky2 = min(ky2, hy1 - 0.8)
    if ky2 > ky1 + 3.0:
        bm_k = bmesh.new()
        kcx, kcy = 0.5 * (kx1 + kx2), 0.5 * (ky1 + ky2)
        kw, kd = kx2 - kx1, ky2 - ky1
        ac._add_bm_box(bm_k, (kcx, kcy, config.ELEV["lawn"] - 0.03), (kw, kd, 0.06), 0)
        # Red mini-track strip running E-W inside kindergarten yard
        ac._add_bm_box(bm_k, (kcx - 8.0, kcy, config.ELEV["track"] - 0.015), (kw * 0.58, 3.6, 0.03), 1)
        # Colorful playground slide structure on east side of kindergarten yard
        sx_sl = kcx + kw * 0.24
        ac._add_bm_box(bm_k, (sx_sl, kcy, 1.45), (3.2, 3.2, 2.9), 2)
        ac._add_bm_box(bm_k, (sx_sl, kcy, 3.15), (3.8, 3.8, 0.55), 3)
        ac._add_bm_box(bm_k, (sx_sl - 2.6, kcy, 1.05), (3.2, 1.1, 0.22), 4, rot_euler=(0, math.radians(-30), 0))
        ac.finalize_bmesh(
            "SW_Kindergarten_Yard",
            bm_k,
            [
                mats["Mat_Turf_Green"], mats["Mat_Track_Rubber"],
                mats["Mat_Marking_Yellow"], mats["Mat_Bulletin_Red"], mats["Mat_Sign_Blue"],
            ],
            col,
        )

    # 4. Concrete car parking/access yard between SW Building and West Heart Pond (drone #00/#28/#33)
    pkx1, pky1, pkx2, pky2 = config.bbox_px_to_m(*sw["sw_parking_px"])
    pkx1 = max(pkx1, hx2 + 0.5)
    pkx2 = min(pkx2, -65.5)
    if pkx2 > pkx1 + 2.0:
        ac.create_box(
            "SW_Parking_Yard",
            (0.5 * (pkx1 + pkx2), 0.5 * (pky1 + pky2), config.ELEV["plaza"] - 0.03),
            (pkx2 - pkx1, pky2 - pky1, 0.06),
            mats["Mat_Asphalt"],
            col,
        )
        # Parked cars on SW hall apron (drone #28)
        car_keys = ("car_white", "car_silver", "car_dark")
        for ci, cy_c in enumerate(range(int(pky1 + 5), int(pky2 - 5), 6), 1):
            ac.place_instance(props[car_keys[ci % 3]], f"SW_Car_{ci:02d}", (0.5 * (pkx1 + pkx2), float(cy_c), config.ELEV["plaza"]), col, rot_z=math.pi * 0.5)


def build_zone_sports_west(mats: dict, trees: dict, props: dict) -> bpy.types.Collection:
    """Build Zone 3: 300m Track, Unmarked Turf, Full-Length Bleachers & Rostrum,
    3-Band Multi-Sport Courts, 3F SW Building, Kindergarten Yard & Pond Parking Yard."""
    col = ac.get_or_create_collection("Z3_Sports_And_West")
    tx1, ty1, tx2, ty2 = _build_running_track(mats, col)
    _build_rostrum_and_fence(tx1, ty1, tx2, ty2, mats, trees, col)
    # 4 Track stadium floodlight masts cleanly behind bleacher back wall & east fence
    cy_t = 0.5 * (ty1 + ty2)
    for fi, (fx, fy, rot_z) in enumerate((
        (tx1 - 11.2, cy_t - 34.0, -math.pi * 0.5),
        (tx1 - 11.2, cy_t + 34.0, -math.pi * 0.5),
        (tx2 + 3.2, cy_t - 34.0, math.pi * 0.5),
        (tx2 + 3.2, cy_t + 34.0, math.pi * 0.5),
    ), 1):
        ac.place_instance(props["floodlight_pole"], f"Track_Floodlight_{fi:02d}", (fx, fy, 0.0), col, rot_z=rot_z)
    _build_sw_plaza_and_hall(mats, trees, props, col)
    return col
