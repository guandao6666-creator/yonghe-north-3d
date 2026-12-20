"""Zone 1: Campus ground, Beihuan Road (with medians, yellow grid, crosswalks, 礼让行人),
Modern Granite Main Gate, Guardhouse, Entry Reflecting Pool (terracotta rim) & Hedge Island,
Twin Heart-Shaped Ponds (dense West lotus / green East pond with NW railing), and Flag Plaza."""
import math
import random
import bpy
import bmesh
from mathutils import Vector
import config
import assets_common as ac


def _heart_points(cx: float, cy: float, rx: float, ry: float, n: int = 56, rot_deg: float = 0.0) -> list[tuple[float, float]]:
    """Return 2D heart outline points centered at (cx, cy), pointing south (-Y)."""
    pts = []
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for i in range(n):
        t = 2.0 * math.pi * i / n
        hx = 16.0 * (math.sin(t) ** 3) / 16.0
        hy = (13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)) / 15.0
        px = hx * rx
        py = hy * ry
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    return pts


def _point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _build_heart_pond(
    name: str,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    rot_deg: float,
    mats: dict,
    col: bpy.types.Collection,
    water_mat_key: str = "Mat_Water_Pond",
    add_nw_railing: bool = False,
) -> tuple[bpy.types.Object, list[tuple[float, float]]]:
    """Build a sunken heart-shaped pond with stone coping rim, basin wall, dark bed, and water."""
    pts = _heart_points(cx, cy, rx, ry, n=56, rot_deg=rot_deg)
    n = len(pts)
    z_bed = config.ELEV["pond_bed"]
    z_water = config.ELEV["water"]
    z_rim = 0.28

    # 1. Water mesh (named directly as Pond_Heart_West / East)
    bm_w = bmesh.new()
    w_verts = [bm_w.verts.new((px, py, z_water)) for px, py in pts]
    bm_w.faces.new(w_verts)
    bmesh.ops.triangulate(bm_w, faces=bm_w.faces[:])
    water_obj = ac.finalize_bmesh(name, bm_w, [mats[water_mat_key]], col)

    # 2. Basin bed + sloped stone embankment + raised stone coping rim + optional NW waterside railing
    bm_b = bmesh.new()
    bed_v = [bm_b.verts.new((px, py, z_bed)) for px, py in pts]
    f_bed = bm_b.faces.new(bed_v)
    f_bed.material_index = 1
    bmesh.ops.triangulate(bm_b, faces=[f_bed])

    inner_top = [bm_b.verts.new((px, py, z_rim)) for px, py in pts]
    outer_top = []
    outer_bot = []
    for px, py in pts:
        vx, vy = px - cx, py - cy
        ln = math.hypot(vx, vy) + 1e-6
        ox = px + vx / ln * 0.75
        oy = py + vy / ln * 0.75
        outer_top.append(bm_b.verts.new((ox, oy, z_rim)))
        outer_bot.append(bm_b.verts.new((ox, oy, z_bed)))

    for i in range(n):
        j = (i + 1) % n
        f1 = bm_b.faces.new((bed_v[i], bed_v[j], inner_top[j], inner_top[i]))
        f1.material_index = 0
        f2 = bm_b.faces.new((inner_top[i], inner_top[j], outer_top[j], outer_top[i]))
        f2.material_index = 0
        f3 = bm_b.faces.new((outer_top[i], outer_top[j], outer_bot[j], outer_bot[i]))
        f3.material_index = 0

    # Low bank-hugging weathered stone/wood shoreline railing along NW outer bank of East Heart Pond (drone #24/#26/#29)
    if add_nw_railing:
        nw_pts = [
            (px, py) for (px, py) in pts
            if px < cx - 3.5 and py > cy + 1.5
        ]
        for idx_p, (px, py) in enumerate(nw_pts):
            vx, vy = px - cx, py - cy
            ln = math.hypot(vx, vy) + 1e-6
            rx_p, ry_p = px + vx / ln * 0.78, py + vy / ln * 0.78
            if idx_p % 2 == 0:
                ac._add_bm_box(bm_b, (rx_p, ry_p, z_rim + 0.30), (0.10, 0.10, 0.60), 0)
            if idx_p + 1 < len(nw_pts):
                nx, ny = nw_pts[idx_p + 1]
                nvx, nvy = nx - cx, ny - cy
                nln = math.hypot(nvx, nvy) + 1e-6
                rx2, ry2 = nx + nvx / nln * 0.78, ny + nvy / nln * 0.78
                seg = math.hypot(rx2 - rx_p, ry2 - ry_p)
                if seg < 3.6:
                    ang = math.atan2(ry2 - ry_p, rx2 - rx_p)
                    mx, my = 0.5 * (rx_p + rx2), 0.5 * (ry_p + ry2)
                    ac._add_bm_box(bm_b, (mx, my, z_rim + 0.58), (seg + 0.04, 0.07, 0.07), 0, rot_euler=(0, 0, ang))
                    ac._add_bm_box(bm_b, (mx, my, z_rim + 0.32), (seg + 0.04, 0.05, 0.05), 0, rot_euler=(0, 0, ang))

    ac.finalize_bmesh(
        f"{name}_Basin",
        bm_b,
        [mats["Mat_Granite_Beige"], mats["Mat_Concrete_Dark"], mats["Mat_Cream_Facade"]],
        col,
    )
    return water_obj, pts


def _build_ground_with_pond_cutouts(
    west_pts: list[tuple[float, float]],
    east_pts: list[tuple[float, float]],
    mats: dict,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build Campus_Ground as a clean campus terrain slab with real recessed cutouts for both heart ponds."""
    bm = bmesh.new()
    z0 = config.ELEV["ground"]
    # Main campus base slabs outside front garden band (matching stepped north boundary)
    ac._add_bm_box(bm, (-50.0, 260.0, z0 - 0.50), (360.0, 430.0, 1.0), 0)  # y: 45..475
    ac._add_bm_box(bm, (-50.0, -5.0, z0 - 0.50), (360.0, 10.0, 1.0), 0)    # y: -10..0
    # Side strips west of SW garden and east of SE garden in y: 0..45
    ac._add_bm_box(bm, (-148.0, 22.5, z0 - 0.50), (164.0, 45.0, 1.0), 0)   # x: -230..-66
    ac._add_bm_box(bm, (104.0, 22.5, z0 - 0.50), (52.0, 45.0, 1.0), 0)     # x: 78..130
    ac._add_bm_box(bm, (0.0, 22.5, z0 - 0.50), (48.0, 45.0, 1.0), 0)       # x: -24..24 (entry corridor)

    # Smooth radial bridge lawn surrounding each heart pond (zero intrusion into water, zero gaps)
    z_lawn = config.ELEV["lawn"]
    for gx0, gx1, gy0, gy1, pcx, pcy, poly in (
        (-66.0, -24.0, 0.0, 45.0, -44.5, 24.5, west_pts),
        (24.0, 78.0, 0.0, 45.0, 51.0, 22.0, east_pts),
    ):
        n = len(poly)
        inner_v = []
        outer_v = []
        for px, py in poly:
            vx, vy = px - pcx, py - pcy
            ln = math.hypot(vx, vy) + 1e-6
            ux, uy = vx / ln, vy / ln
            ix = px + ux * 0.55
            iy = py + uy * 0.55
            t_max = 1e9
            if ux > 1e-6:
                t_max = min(t_max, (gx1 - pcx) / ux)
            elif ux < -1e-6:
                t_max = min(t_max, (gx0 - pcx) / ux)
            if uy > 1e-6:
                t_max = min(t_max, (gy1 - pcy) / uy)
            elif uy < -1e-6:
                t_max = min(t_max, (gy0 - pcy) / uy)
            ox = pcx + ux * t_max
            oy = pcy + uy * t_max
            inner_v.append(bm.verts.new((ix, iy, z_lawn)))
            outer_v.append(bm.verts.new((ox, oy, z_lawn)))
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((inner_v[i], outer_v[i], outer_v[j], inner_v[j]))
            f.material_index = 1

    return ac.finalize_bmesh("Campus_Ground", bm, [mats["Mat_Concrete_Light"], mats["Mat_Lawn_Grass"]], col)


def _build_beihuan_road(mats: dict, col: bpy.types.Collection) -> None:
    """Build South 4-lane Beihuan Avenue with green landscaped medians, yellow crosshatch box,
    twin zebra crosswalks, '礼让行人' road markings, and exposed gate asphalt forecourt (drone #25/#27)."""
    sr = config.ZONES["south_road"]
    rx_c = 0.5 * (sr["x_min"] + sr["x_max"])
    rx_w = sr["x_max"] - sr["x_min"]
    ry_c = 0.5 * (sr["y_min"] + sr["y_max"])
    ry_d = sr["y_max"] - sr["y_min"]
    z_rd = config.ELEV["road"]

    bm = bmesh.new()
    # Wide 4-lane asphalt roadway + outer non-motorized lanes
    ac._add_bm_box(bm, (rx_c, ry_c, z_rd - 0.15), (rx_w, ry_d, 0.30), 0)
    # North sidewalk SPLIT around gate forecourt [-26, +26] so dark asphalt apron & markings are exposed
    w_w = -26.0 - sr["x_min"]
    e_w = sr["x_max"] - 26.0
    ac._add_bm_box(bm, (sr["x_min"] + w_w * 0.5, sr["y_max"] + 3.8, z_rd + 0.08), (w_w, 7.6, 0.26), 1)
    ac._add_bm_box(bm, (26.0 + e_w * 0.5, sr["y_max"] + 3.8, z_rd + 0.08), (e_w, 7.6, 0.26), 1)
    # South sidewalk
    ac._add_bm_box(bm, (rx_c, sr["y_min"] - 3.5, z_rd + 0.08), (rx_w, 7.0, 0.26), 1)

    # Landscaped green median strips separating outer non-motorized lanes (broken around gate opening [-28, +28])
    for my in (ry_c + 10.2, ry_c - 10.2):
        mw = -28.0 - sr["x_min"]
        me = sr["x_max"] - 28.0
        ac._add_bm_box(bm, (sr["x_min"] + mw * 0.5, my, z_rd + 0.14), (mw, 1.8, 0.28), 4)
        ac._add_bm_box(bm, (28.0 + me * 0.5, my, z_rd + 0.14), (me, 1.8, 0.28), 4)

    # Double yellow center divider (flush on asphalt, broken across gate yellow box [-16, +16])
    for sx0, sx1 in ((sr["x_min"] + 4.0, -16.5), (16.5, sr["x_max"] - 4.0)):
        seg_c, seg_w = 0.5 * (sx0 + sx1), sx1 - sx0
        ac._add_bm_box(bm, (seg_c, ry_c - 0.18, z_rd + 0.003), (seg_w, 0.15, 0.004), 2)
        ac._add_bm_box(bm, (seg_c, ry_c + 0.18, z_rd + 0.003), (seg_w, 0.15, 0.004), 2)

    # Dashed white lane lines (flush on asphalt)
    for ly in (ry_c - 4.6, ry_c + 4.6):
        x = sr["x_min"] + 6.0
        while x < sr["x_max"] - 6.0:
            if not (-26.0 <= x <= 26.0):
                ac._add_bm_box(bm, (x, ly, z_rd + 0.003), (5.5, 0.14, 0.004), 3)
            x += 12.0

    # Large yellow diagonal crosshatch grid box flush on main road in front of gate (zero floating shadow)
    box_w, box_d = 30.0, 17.0
    ac._add_bm_box(bm, (0.0, ry_c + box_d * 0.5, z_rd + 0.003), (box_w, 0.22, 0.004), 2)
    ac._add_bm_box(bm, (0.0, ry_c - box_d * 0.5, z_rd + 0.003), (box_w, 0.22, 0.004), 2)
    ac._add_bm_box(bm, (-box_w * 0.5, ry_c, z_rd + 0.003), (0.22, box_d, 0.004), 2)
    ac._add_bm_box(bm, (box_w * 0.5, ry_c, z_rd + 0.003), (0.22, box_d, 0.004), 2)
    for k in range(-9, 10):
        ox = k * 2.2
        if abs(ox) < box_w * 0.42:
            ac._add_bm_box(bm, (ox, ry_c, z_rd + 0.0035), (0.18, box_d * 0.92, 0.004), 2, rot_euler=(0, 0, math.radians(38)))
            ac._add_bm_box(bm, (ox, ry_c, z_rd + 0.004), (0.18, box_d * 0.92, 0.004), 2, rot_euler=(0, 0, math.radians(-38)))

    # Flanking wide white zebra crosswalks West (x=-21) & East (x=+21) flush on road
    for cw_x in (-21.0, 21.0):
        for s in range(-8, 9):
            ac._add_bm_box(bm, (cw_x, ry_c + s * 1.05, z_rd + 0.0035), (4.6, 0.48, 0.004), 3)

    # Exposed dark asphalt gate forecourt apron (Z_top = +0.02)
    ac._add_bm_box(bm, (0.0, -5.8, -0.07), (52.0, 9.6, 0.18), 0)
    # Flush yellow diagonal crosshatch markings on forecourt apron
    for i in range(-10, 11):
        ac._add_bm_box(bm, (i * 1.4, -9.2, 0.022), (0.14, 1.8, 0.004), 2, rot_euler=(0, 0, math.radians(35)))

    ac.finalize_bmesh(
        "Beihuan_Road",
        bm,
        [
            mats["Mat_Asphalt"], mats["Mat_Concrete_Light"],
            mats["Mat_Marking_Yellow"], mats["Mat_White_Sign"],
            mats["Mat_Lawn_Grass"],
        ],
        col,
    )

    # Painted white road markings "礼让行人" on West & East approaches (drone #25/#27)
    for tag, rx_t, ry_t, rz_deg in (
        ("Road_Yield_West", -29.5, ry_c + 4.5, -90.0),
        ("Road_Yield_East", 29.5, ry_c - 4.5, 90.0),
    ):
        ac.create_3d_text(
            tag,
            config.SIGNAGE_TEXT["road_yield"],
            "slogan",
            size=1.8,
            extrude=0.012,
            location=(rx_t, ry_t, z_rd + 0.025),
            rotation_deg=(0.0, 0.0, rz_deg),
            mat=mats["Mat_White_Sign"],
            col=col,
            spacing=1.15,
        )


def _build_main_gate(mats: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build Yonghe High School's iconic black-granite trapezoidal sign monument with
    diagonal black granite strut, tall right main pier, true-brushstroke gold calligraphy
    ('固始永和高级中学 / 姜春云题'), red-brick flower planter with purple blossoms & 3 black
    uplights, ornate palace lamp, retractable scissor gate, and guardhouse."""
    import os
    rng_gate = random.Random(2026)

    # 1. Iconic Black-Granite Trapezoidal Sign Wall + Tall Right Pier + Diagonal Granite Strut
    bm_wall = bmesh.new()
    wall_cx = -17.6
    w_bot, w_top = 11.60, 11.12
    y_fb, y_ft = -0.56, -0.38   # slight realistic backward batter on front face
    y_bb, y_bt = 0.50, 0.40
    z_bot, z_top = 0.0, 3.35

    # Tapered trapezoidal main granite monolith (8 vertices -> 6 faces + subtle stone edge bevel)
    v_fbl = bm_wall.verts.new((wall_cx - w_bot * 0.5, y_fb, z_bot))
    v_fbr = bm_wall.verts.new((wall_cx + w_bot * 0.5, y_fb, z_bot))
    v_bbr = bm_wall.verts.new((wall_cx + w_bot * 0.5, y_bb, z_bot))
    v_bbl = bm_wall.verts.new((wall_cx - w_bot * 0.5, y_bb, z_bot))
    v_ftl = bm_wall.verts.new((wall_cx - w_top * 0.5, y_ft, z_top))
    v_ftr = bm_wall.verts.new((wall_cx + w_top * 0.5, y_ft, z_top))
    v_btr = bm_wall.verts.new((wall_cx + w_top * 0.5, y_bt, z_top))
    v_btl = bm_wall.verts.new((wall_cx - w_top * 0.5, y_bt, z_top))
    mono_faces = [
        bm_wall.faces.new((v_fbl, v_bbl, v_bbr, v_fbr)),  # bottom
        bm_wall.faces.new((v_ftl, v_ftr, v_btr, v_btl)),  # top
        bm_wall.faces.new((v_fbl, v_fbr, v_ftr, v_ftl)),  # south front
        bm_wall.faces.new((v_bbr, v_bbl, v_btl, v_btr)),  # north back
        bm_wall.faces.new((v_bbl, v_fbl, v_ftl, v_btl)),  # west
        bm_wall.faces.new((v_fbr, v_bbr, v_btr, v_ftr)),  # east
    ]
    for f in mono_faces:
        f.material_index = 0
    mono_edges = list({e for f in mono_faces for e in f.edges})
    bmesh.ops.bevel(bm_wall, geom=mono_edges, offset=0.035, segments=2, affect="EDGES", clamp_overlap=True)

    # Tall vertical black-granite main gate pier tightly abutting right end of sign wall
    ac._add_bm_box(bm_wall, (-11.05, 0.06, 0.16), (1.82, 1.56, 0.32), 1)
    ac._add_bm_box(bm_wall, (-11.05, 0.06, 3.30), (1.68, 1.44, 6.20), 0)
    ac._add_bm_box(bm_wall, (-11.05, 0.06, 6.46), (1.74, 1.50, 0.14), 1)

    # Low stepped dark-granite transition curb into retractable gate (x: -10.2 .. -8.2)
    n_arc = 8
    for k in range(n_arc):
        um = (k + 0.5) / n_arc
        sx = -10.15 + um * 1.85
        h_k = 0.42 + 1.55 * ((1.0 - um) ** 2.2)
        ac._add_bm_box(bm_wall, (sx, 0.04, h_k * 0.5), (1.85 / n_arc + 0.02, 0.96, h_k), 0)

    ac.finalize_bmesh(
        "Gate_SignWall",
        bm_wall,
        [mats["Mat_Gate_BlackGranite"], mats["Mat_Granite_Dark"]],
        col,
    )

    # 3 black architectural uplight floodlights + red-brick planter curb + dense green turf & right purple flowers
    bm_up = bmesh.new()
    # Low red-brick planter border in front of the black-granite sign wall
    ac._add_bm_box(bm_up, (wall_cx, -1.04, 0.09), (12.10, 0.14, 0.18), 1)  # front brick curb
    ac._add_bm_box(bm_up, (wall_cx - 6.00, -0.78, 0.09), (0.14, 0.58, 0.18), 1)  # west curb
    ac._add_bm_box(bm_up, (wall_cx + 6.00, -0.78, 0.09), (0.14, 0.58, 0.18), 1)  # east curb
    ac._add_bm_box(bm_up, (wall_cx, -0.78, 0.07), (11.86, 0.52, 0.14), 2)  # soil/grass bed

    # Fine natural tapered grass blades (dwarf mondo grass / Ophiopogon tufts, not chunky blocks)
    for gi in range(360):
        gx = wall_cx - 5.80 + rng_gate.uniform(0.0, 11.60)
        gy = rng_gate.uniform(-0.96, -0.56)
        gh = rng_gate.uniform(0.14, 0.26)
        r_base = rng_gate.uniform(0.016, 0.028)
        ac._add_bm_cyl(
            bm_up,
            (gx, gy, 0.13 + gh * 0.42),
            r_base,
            0.002,
            gh,
            segments=4,
            mat_idx=2,
            rot_euler=(rng_gate.uniform(-0.36, 0.36), rng_gate.uniform(-0.36, 0.36), rng_gate.uniform(0, 6.28)),
        )

    # Signature dense lilac/purple flower cluster beneath '姜春云题' (x in [-15.8, -13.1], matches photo!)
    for fi in range(210):
        fx = rng_gate.uniform(-15.75, -13.15)
        fy = rng_gate.uniform(-0.95, -0.57)
        fr = rng_gate.uniform(0.032, 0.062)
        ac._add_bm_ico(
            bm_up,
            (fx, fy, 0.17 + rng_gate.uniform(0.01, 0.09)),
            (fr * 1.25, fr, fr * 0.65),
            subdivisions=1,
            mat_idx=3,
        )

    # 3 detailed black die-cast uplight spotlights with U-brackets & warm glass lens aimed at calligraphy
    for lx in (-21.85, -17.60, -12.95):
        ac._add_bm_box(bm_up, (lx, -0.82, 0.16), (0.36, 0.26, 0.05), 0)  # base plate
        # Twin U-bracket arms
        ac._add_bm_box(bm_up, (lx - 0.23, -0.82, 0.30), (0.035, 0.065, 0.26), 0)
        ac._add_bm_box(bm_up, (lx + 0.23, -0.82, 0.30), (0.035, 0.065, 0.26), 0)
        # Tilted lamp housing + glowing warm lens face
        tilt = math.radians(-28.0)
        ac._add_bm_box(bm_up, (lx, -0.82, 0.35), (0.42, 0.28, 0.26), 0, rot_euler=(tilt, 0.0, 0.0))
        ac._add_bm_box(bm_up, (lx, -0.69, 0.42), (0.35, 0.03, 0.19), 4, rot_euler=(tilt, 0.0, 0.0))

    ac.finalize_bmesh(
        "Gate_SignWall_Uplights",
        bm_up,
        [
            mats["Mat_Black_Iron"],
            mats["Mat_RedBrick_Tile"],
            mats["Mat_Lawn_Grass"],
            mats["Mat_Flower_Purple"],
            mats["Mat_Lamp_Globe"],
        ],
        col,
    )

    # Ornate multi-globe palace streetlight behind right side of Gate Sign Wall (matches photo framing)
    ac.place_instance(props["bronze_lamp"], "Gate_Palace_Lamp", (-14.1, 2.1, 0.04), col, scale=(1.26, 1.26, 1.26))

    # Raised 3D Champagne-Gold Calligraphy: true traced brushstrokes from the real front-gate photo
    slope_deg = math.degrees(math.atan2(y_ft - y_fb, z_top - z_bot))
    callig_json = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_calligraphy_paths.json")
    if os.path.exists(callig_json):
        ac.create_calligraphy_mesh_from_json(
            "Gate_Text_Title",
            callig_json,
            "title",
            wall_width=w_bot * 0.96,
            wall_height=z_top,
            location=(wall_cx, y_fb - 0.012, z_bot),
            rotation_deg=(90.0 - slope_deg, 0.0, 0.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
            ny_bot=0.085,
            ny_top=0.585,
            extrude=0.036,
            bevel_depth=0.007,
        )
        ac.create_calligraphy_mesh_from_json(
            "Gate_Text_Signature",
            callig_json,
            "signature",
            wall_width=w_bot * 0.96,
            wall_height=z_top,
            location=(wall_cx, y_fb - 0.012, z_bot),
            rotation_deg=(90.0 - slope_deg, 0.0, 0.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
            ny_bot=0.085,
            ny_top=0.585,
            extrude=0.028,
            bevel_depth=0.005,
        )
        # Inner (north-facing) campus side title
        back_slope_deg = math.degrees(math.atan2(y_bb - y_bt, z_top - z_bot))
        ac.create_calligraphy_mesh_from_json(
            "Gate_Text_Title_Inner",
            callig_json,
            "title",
            wall_width=w_bot * 0.96,
            wall_height=z_top,
            location=(wall_cx, y_bb + 0.012, z_bot),
            rotation_deg=(90.0 - back_slope_deg, 0.0, 180.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
            ny_bot=0.085,
            ny_top=0.585,
            extrude=0.032,
            bevel_depth=0.006,
        )
    else:
        ac.create_3d_text(
            "Gate_Text_Title",
            config.SIGNAGE_TEXT["gate_title"],
            "calligraphy",
            size=1.22,
            extrude=0.06,
            location=(wall_cx, y_fb - 0.02, 1.94),
            rotation_deg=(90.0 - slope_deg, 0.0, 0.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
            spacing=1.08,
        )
        ac.create_3d_text(
            "Gate_Text_Signature",
            config.SIGNAGE_TEXT["gate_signature"],
            "calligraphy",
            size=0.52,
            extrude=0.06,
            location=(-14.1, y_fb - 0.02, 0.98),
            rotation_deg=(90.0 - slope_deg, 0.0, 0.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
        )
        ac.create_3d_text(
            "Gate_Text_Title_Inner",
            config.SIGNAGE_TEXT["gate_title"],
            "calligraphy",
            size=1.22,
            extrude=0.06,
            location=(wall_cx, y_bb + 0.02, 1.94),
            rotation_deg=(90.0, 0.0, 180.0),
            mat=mats["Mat_Gold_Calligraphy"],
            col=col,
            spacing=1.08,
        )

    # 2. Silver Stainless-Steel Retractable Scissor Gate (x in [-8.2, +8.8], ~17 m)
    bm_sc = bmesh.new()
    gx0, gx1 = -8.2, 8.8
    ac._add_bm_box(bm_sc, (gx1 - 0.35, 0.0, 0.92), (0.75, 0.65, 1.84), 0)
    ac._add_bm_box(bm_sc, (gx1 - 0.35, -0.34, 1.50), (0.62, 0.04, 0.24), 1)
    n_seg = 22
    seg_w = (gx1 - 0.75 - gx0) / n_seg
    for i in range(n_seg + 1):
        px = gx0 + i * seg_w
        ac._add_bm_box(bm_sc, (px, -0.22, 0.82), (0.05, 0.05, 1.60), 0)
        ac._add_bm_box(bm_sc, (px, 0.22, 0.82), (0.05, 0.05, 1.60), 0)
        ac._add_bm_box(bm_sc, (px, 0.0, 1.60), (0.05, 0.48, 0.05), 0)
        if i < n_seg:
            mx = px + seg_w * 0.5
            for y_off in (-0.22, 0.22):
                ac._add_bm_box(bm_sc, (mx, y_off, 0.82), (seg_w * 1.32, 0.035, 0.045), 0, rot_euler=(0, math.radians(48), 0))
                ac._add_bm_box(bm_sc, (mx, y_off, 0.82), (seg_w * 1.32, 0.035, 0.045), 0, rot_euler=(0, math.radians(-48), 0))
    # Slim open-frame yellow/black metal folding barricade strictly clear of bollards (y = -4.2, drone #25/#27)
    ac._add_bm_box(bm_sc, (0.0, -4.2, 0.88), (3.6, 0.05, 0.06), 2)
    ac._add_bm_box(bm_sc, (0.0, -4.2, 0.28), (3.6, 0.05, 0.06), 3)
    for bx_bar in (-1.75, -0.88, 0.0, 0.88, 1.75):
        ac._add_bm_box(bm_sc, (bx_bar, -4.2, 0.58), (0.05, 0.05, 0.66), 2 if bx_bar != 0.0 else 3)
    ac._add_bm_box(bm_sc, (-1.75, -4.2, 0.08), (0.08, 0.55, 0.08), 3)
    ac._add_bm_box(bm_sc, (1.75, -4.2, 0.08), (0.08, 0.55, 0.08), 3)
    ac.finalize_bmesh(
        "Gate_Scissor",
        bm_sc,
        [mats["Mat_Stainless_Steel"], mats["Mat_Bulletin_Red"], mats["Mat_Marking_Yellow"], mats["Mat_Black_Iron"]],
        col,
    )

    # 3. Right Guardhouse (门卫室) with recessed dark roof basin, slanted side fins & front notice board (drone #26/#27)
    bm_gh = bmesh.new()
    ac._add_bm_box(bm_gh, (16.6, 2.7, 0.22), (11.0, 7.2, 0.44), 1)
    ac._add_bm_box(bm_gh, (16.6, 2.7, 1.95), (10.6, 6.8, 3.05), 0)
    # Thick cantilevered flat roof slab with recessed dark roof basin
    ac._add_bm_box(bm_gh, (15.8, 2.7, 3.72), (13.4, 8.0, 0.46), 0)
    # Roof perimeter parapet rim around dark flat waterproof basin
    ac._add_bm_box(bm_gh, (15.8, -1.05, 4.10), (13.4, 0.50, 0.34), 0)
    ac._add_bm_box(bm_gh, (15.8, 6.45, 4.10), (13.4, 0.50, 0.34), 0)
    ac._add_bm_box(bm_gh, (9.35, 2.7, 4.10), (0.50, 7.0, 0.34), 0)
    ac._add_bm_box(bm_gh, (22.25, 2.7, 4.10), (0.50, 7.0, 0.34), 0)
    ac._add_bm_box(bm_gh, (15.8, 2.7, 3.98), (12.4, 7.0, 0.08), 6)  # dark recessed tar basin
    # Signature diagonal cantilevered structural fins (west + front corner)
    ac._add_bm_box(bm_gh, (10.4, 2.7, 2.15), (0.55, 1.15, 4.15), 0, rot_euler=(0.0, math.radians(-34.0), 0.0))
    ac._add_bm_box(bm_gh, (10.6, -0.3, 2.15), (0.48, 0.55, 4.05), 0, rot_euler=(0.0, math.radians(-30.0), 0.0))
    # Recessed glazed security office windows (clean granite facade, no overlapping red bars — gate.jpg)
    ac._add_framed_window(bm_gh, (15.8, -0.72, 1.95), 6.4, 2.05, "SOUTH", 2, 3, 4, cols=4, rows=2)
    ac._add_framed_window(bm_gh, (11.28, 2.7, 1.95), 4.2, 2.05, "WEST", 2, 3, 4, cols=3, rows=2)
    # Tall steel utility pole outside SE gate fence (drone #26/#27)
    ac._add_bm_cyl(bm_gh, (28.5, -5.2, 7.5), 0.24, 0.12, 15.0, segments=10, mat_idx=2)
    ac._add_bm_box(bm_gh, (28.5, -5.2, 13.8), (3.2, 0.14, 0.14), 2)
    ac._add_bm_box(bm_gh, (28.5, -5.2, 12.6), (2.6, 0.14, 0.14), 2)
    ac.finalize_bmesh(
        "Gate_Guardhouse",
        bm_gh,
        [
            mats["Mat_Granite_Beige"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame_Dark"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Bulletin_Red"],
            mats["Mat_Roof_Tar"], mats["Mat_White_Sign"],
        ],
        col,
    )

    # 4. Front Row Stainless Security Bollards (16, road edge y=-8.2) + Rear Row Granite Stone Spheres (y=-6.4, zero clumping — gate.jpg)
    for i in range(16):
        bx = -12.0 + i * 1.60
        ac.place_instance(props["bollard"], f"Gate_Bollard_{i+1:02d}", (bx, -8.2, 0.02), col)

    sphere_locs: list[tuple[float, float]] = []
    # Evenly spaced rear row of stone spheres behind the stainless bollards
    for i in range(13):
        sphere_locs.append((-11.4 + i * 1.90, -6.4))
    # Two clean N-S flanking lines (strictly clear of the rear row, no corner clumping)
    for sy in (-4.6, -2.8):
        sphere_locs.append((-11.4, sy))
        sphere_locs.append((11.4, sy))
    for idx, (sx, sy) in enumerate(sphere_locs, 1):
        ac.place_instance(props["stone_sphere"], f"Gate_Sphere_{idx:02d}", (sx, sy, 0.02), col)


def _build_entry_axis_and_plaza(mats: dict, trees: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build dual stone driveways, terracotta-rimmed reflecting pool, parterre with 6 red plaques
    & burgundy dome shrub, East+West bulletin boards, Flag Plaza, motto plinth & 3 flagpoles."""
    z_p = config.ELEV["plaza"]

    # 1. Entry paved corridor (y: 0..61.5) abutting U-shaped Flag-Raising Plaza (y: 61.5..89.5) with zero overlap
    bm_pl = bmesh.new()
    ac._add_bm_box(bm_pl, (0.0, 30.75, z_p - 0.04), (30.5, 61.5, 0.08), 0)
    ac._add_bm_box(bm_pl, (0.0, 75.50, z_p - 0.04), (37.0, 28.0, 0.08), 0)
    for gx in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        ac._add_bm_box(bm_pl, (gx, 75.5, z_p + 0.006), (0.38, 27.6, 0.012), 1)
    for gy in (63.0, 69.0, 75.0, 81.0, 87.0):
        ac._add_bm_box(bm_pl, (0.0, gy, z_p + 0.009), (36.0, 0.38, 0.012), 1)
    # Low yellow/blue display strip along ground base of East N-S wing (drone #02/#33)
    ac._add_bm_box(bm_pl, (18.4, 76.5, z_p + 0.45), (0.18, 18.0, 0.85), 2)
    ac._add_bm_box(bm_pl, (18.4, 76.5, z_p + 0.96), (0.20, 18.0, 0.22), 3)
    ac.finalize_bmesh(
        "Plaza_FlagPaving",
        bm_pl,
        [mats["Mat_Concrete_Light"], mats["Mat_Concrete_Dark"], mats["Mat_Sign_Blue"], mats["Mat_Marking_Yellow"]],
        col,
    )

    # 2. Central Sunken Reflecting Pool (y: 10..21) - terracotta-red tiled coping rim + white south slab (drone #00/#26)
    bm_rp = bmesh.new()
    ac._add_bm_box(bm_rp, (0.0, 10.15, 0.26), (10.4, 0.56, 0.46), 0)
    ac._add_bm_box(bm_rp, (0.0, 20.85, 0.26), (10.4, 0.56, 0.46), 0)
    ac._add_bm_box(bm_rp, (-4.92, 15.5, 0.26), (0.56, 10.2, 0.46), 0)
    ac._add_bm_box(bm_rp, (4.92, 15.5, 0.26), (0.56, 10.2, 0.46), 0)
    ac._add_bm_box(bm_rp, (0.0, 15.5, 0.32), (9.2, 10.2, 0.10), 1)
    ac._add_bm_box(bm_rp, (0.0, 9.55, 0.24), (3.8, 0.72, 0.40), 2)  # crisp white stone step/slab on south rim
    ac.finalize_bmesh(
        "Entry_ReflectingPool",
        bm_rp,
        [mats["Mat_Terracotta_Rim"], mats["Mat_Water_Pond"], mats["Mat_White_Sign"]],
        col,
    )

    # 3. Central Sculpted Boxwood Parterre Island (y: 23.5..46.0) + horizontal red motto plaque + leafy burgundy shrub
    bm_hi = bmesh.new()
    ac._add_bm_box(bm_hi, (0.0, 34.5, 0.18), (9.4, 22.0, 0.36), 0)
    # Two-tier sculpted geometric boxwood parterre hedge beds (aerial-gate.jpg)
    ac._add_bm_box(bm_hi, (0.0, 33.8, 0.54), (8.4, 19.2, 0.44), 1)
    ac._add_bm_box(bm_hi, (0.0, 32.5, 0.82), (6.2, 13.5, 0.28), 1)
    # Horizontal red motto plaque at south edge with gold trim
    ac._add_bm_box(bm_hi, (0.0, 23.28, 0.58), (6.8, 0.14, 0.62), 2)
    ac._add_bm_box(bm_hi, (0.0, 23.20, 0.84), (6.6, 0.04, 0.07), 4)
    ac.finalize_bmesh(
        "Entry_HedgeIsland",
        bm_hi,
        [
            mats["Mat_Granite_Beige"], mats["Mat_Foliage_Camphor"],
            mats["Mat_Bulletin_Red"], mats["Mat_Foliage_Burgundy"], mats["Mat_Gold_Sign"],
        ],
        col,
    )
    # Smooth leafy dark-burgundy manicured shrub cluster (红叶石楠) at north end of parterre (replaces jagged boulder!)
    for idx_b, (bx, by, sc) in enumerate(((0.0, 42.6, 2.35), (-1.45, 42.2, 1.55), (1.45, 42.2, 1.55)), 1):
        ac.place_instance(trees["shrub_burgundy"], f"Parterre_BurgundyShrub_{idx_b:02d}", (bx, by, 0.42), col, scale=(sc, sc, sc * 0.85), rot_z=idx_b * 1.4)

    # 4. Neat Covered Red-Framed Campus Bulletin Boards tucked along East curb (+ 1 West curb, aerial-gate.jpg)
    bm_bb = bmesh.new()
    board_specs = [(1.0, 15.0), (1.0, 22.5), (1.0, 30.0), (1.0, 37.5), (-1.0, 26.0)]
    for side, by in board_specs:
        bx = side * 15.6
        ac._add_bm_box(bm_bb, (bx, by - 1.5, 1.15), (0.12, 0.12, 2.3), 0)
        ac._add_bm_box(bm_bb, (bx, by + 1.5, 1.15), (0.12, 0.12, 2.3), 0)
        ac._add_bm_box(bm_bb, (bx, by, 1.55), (0.24, 3.2, 1.45), 0)
        ac._add_bm_box(bm_bb, (bx, by, 2.36), (0.85, 3.6, 0.14), 0)
        ac._add_bm_box(bm_bb, (bx - side * 0.13, by, 1.55), (0.03, 2.9, 1.2), 1)
    ac.finalize_bmesh("Entry_BulletinBoards", bm_bb, [mats["Mat_Bulletin_Red"], mats["Mat_Plaster_White"]], col)

    # 5. Stepped Black-Granite Flagpole Plinth + Raised White Motto "永怀梦想  和衷共济"
    fy = 70.7
    bm_fp = bmesh.new()
    ac._add_bm_box(bm_fp, (0.0, fy, z_p + 0.10), (7.6, 2.1, 0.20), 0)
    ac._add_bm_box(bm_fp, (0.0, fy, z_p + 0.38), (6.6, 1.35, 0.52), 0)
    ac.finalize_bmesh("Plaza_FlagPlinth", bm_fp, [mats["Mat_Granite_Dark"]], col)

    ac.create_3d_text(
        "Plaza_Text_Motto",
        config.SIGNAGE_TEXT["plaza_motto"],
        "slogan",
        size=0.38,
        extrude=0.04,
        location=(0.0, fy - 0.69, z_p + 0.39),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_White_Sign"],
        col=col,
    )

    # 6. Three Tapered Silver Flagpoles + Waving Flags (Center = standard Five-Star Red Flag with UV mapping)
    pole_specs = [
        ("Flagpole_Center", 0.0, 18.0, mats["Mat_Flag_Red"]),
        ("Flagpole_West", -2.35, 15.5, mats["Mat_Flag_Blue"]),
        ("Flagpole_East", 2.35, 15.5, mats["Mat_Flag_Yellow"]),
    ]
    for pname, px, ph, fmat in pole_specs:
        bm_p = bmesh.new()
        uv_layer = bm_p.loops.layers.uv.verify()
        ac._add_bm_cyl(bm_p, (px, fy, z_p + 0.64 + ph * 0.5), 0.095, 0.042, ph, segments=12, mat_idx=0)
        ac._add_bm_ico(bm_p, (px, fy, z_p + 0.64 + ph + 0.12), 0.13, subdivisions=2, mat_idx=1)
        fw, fh = (2.88, 1.92) if ph > 16.0 else (2.40, 1.60)
        nx, nz = (24, 12) if ph > 16.0 else (12, 6)
        z_top = z_p + 0.64 + ph - 0.25
        grid = []
        for ix in range(nx + 1):
            row = []
            u = ix / nx
            for iz in range(nz + 1):
                v = iz / nz
                wave_y = math.sin(u * 2.4 * math.pi) * 0.20 * u
                droop_z = -0.16 * (u ** 1.4)
                row.append(bm_p.verts.new((px + 0.08 + u * fw, fy + wave_y, z_top - v * fh + droop_z)))
            grid.append(row)
        for ix in range(nx):
            u0, u1 = ix / nx, (ix + 1) / nx
            for iz in range(nz):
                v0, v1 = 1.0 - iz / nz, 1.0 - (iz + 1) / nz
                f = bm_p.faces.new((grid[ix][iz], grid[ix + 1][iz], grid[ix + 1][iz + 1], grid[ix][iz + 1]))
                f.material_index = 2
                uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
        ac.finalize_bmesh(pname, bm_p, [mats["Mat_Stainless_Steel"], mats["Mat_Gold_Sign"], fmat], col, smooth=True)

    # 7. Cream-White Multi-Globe Floral Lampposts (11 along entry axis, gate pier & guardhouse roof)
    lamp_locs = [
        (-10.7, 0.0, 4.70),
        (20.8, -0.3, 4.22),
        (23.0, 0.8, 0.0),
        (-14.5, 11.0, z_p),
        (14.5, 11.0, z_p),
        (-14.5, 25.0, z_p),
        (14.5, 25.0, z_p),
        (-14.5, 39.0, z_p),
        (14.5, 39.0, z_p),
        (-14.5, 54.0, z_p),
        (14.5, 54.0, z_p),
    ]
    for idx, loc in enumerate(lamp_locs, 1):
        ac.place_instance(props["bronze_lamp"], f"Lamp_Entry_{idx:02d}", loc, col)

    # 8. Tall Organic Deodar Cedars flanking Flag Plaza (cleanly clear of East/West N-S wing walls!)
    cedar_locs = [(-15.2, 62.5), (15.2, 62.5), (-15.4, 74.0), (15.4, 74.0), (-15.2, 84.5), (15.2, 84.5)]
    for idx, (cx, cy) in enumerate(cedar_locs, 1):
        sc = 0.88 if idx <= 2 else 0.82
        ac.place_instance(trees["cedar"], f"Tree_Plaza_Cedar_{idx:02d}", (cx, cy, z_p), col, scale=(sc, sc, sc), rot_z=idx * 1.1)


def _populate_front_gardens(
    west_pts: list[tuple[float, float]],
    east_pts: list[tuple[float, float]],
    mats: dict,
    trees: dict,
    props: dict,
    col: bpy.types.Collection,
) -> None:
    """Populate SW and SE Heart-Pond Gardens with dense West lotus carpet, willows, and lush camphor canopy."""
    rng = random.Random(2026)

    # 1. Pack West Heart Pond ~90% with ~380 instanced green lotus pads (aerial-gate.jpg)
    z_lotus = config.ELEV["water"] + 0.025
    lotus_count = 0
    for _ in range(1400):
        lx = rng.uniform(-62.0, -26.0)
        ly = rng.uniform(9.5, 39.5)
        if _point_in_poly(lx, ly, west_pts):
            lotus_count += 1
            sc = rng.uniform(0.90, 1.75)
            ac.place_instance(
                props["lotus_pad"],
                f"Lotus_West_{lotus_count:03d}",
                (lx, ly, z_lotus),
                col,
                scale=(sc, sc, 1.0),
                rot_z=rng.uniform(0, 6.28),
            )
            if lotus_count >= 380:
                break

    # 2. Weeping willows around both heart pond banks
    willow_locs = [
        (-59.5, 34.0), (-58.0, 16.0), (-30.0, 35.0), (-29.0, 14.5), (-44.5, 7.0),
        (33.0, 35.0), (31.5, 16.0), (68.5, 34.0), (69.0, 14.0), (50.5, 5.5),
    ]
    for i, (wx, wy) in enumerate(willow_locs, 1):
        sc = rng.uniform(0.95, 1.25)
        ac.place_instance(trees["willow"], f"Tree_Willow_{i:02d}", (wx, wy, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 3. Delicate flowering accent trees tucked deeper in gardens
    blossom_locs = [(-29.0, 44.5), (29.5, 44.5), (44.0, 48.0)]
    for i, (bx, by) in enumerate(blossom_locs, 1):
        sc = rng.uniform(0.82, 1.0)
        ac.place_instance(trees["blossom"], f"Tree_Blossom_{i:02d}", (bx, by, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 4. Dense mature broadleaf camphor canopy around East & West Heart Ponds (drone #24/#26/#29)
    camphor_locs = [
        (-25.5, 4.8), (-19.5, 6.8), (-13.5, 7.2),
        (-63.0, 45.0), (-53.0, 47.0), (-41.0, 48.0), (-31.0, 51.0), (-64.0, 5.0),
        (-65.0, 26.0), (-26.5, 24.0), (-48.0, 54.0), (-36.0, 56.0),
        # Dense canopy shading East Heart Pond south & west banks (drone #24/#29)
        (26.0, 52.0), (38.0, 50.0), (52.0, 49.0), (64.0, 47.0), (72.5, 44.0),
        (28.0, 4.5), (36.0, 4.2), (44.0, 3.8), (58.0, 4.0), (66.0, 4.5), (72.0, 4.0),
        (27.5, 11.5), (27.0, 19.5), (26.5, 28.0), (28.5, 38.0), (32.0, 44.0),
        (45.0, 55.0), (60.0, 56.0), (-55.0, 55.0), (74.0, 26.0), (68.0, 52.0), (34.0, 56.0),
    ]
    # Round trimmed shrubs along low curved red-brick perimeter wall west of Sign Wall (drone #00/#27)
    for sx in range(-64, -24, 4):
        ac.place_instance(trees["shrub_round"], f"Shrub_WestWall_{abs(sx)}", (float(sx), -1.0, 0.02), col, scale=(1.1, 1.1, 1.0))

    # Boulevard street trees along extended Beihuan Road north & south sidewalks
    for sx in range(-280, 200, 14):
        if -28 <= sx <= 28:
            continue
        camphor_locs.append((float(sx), -6.5))
    for sx in range(-280, 200, 16):
        camphor_locs.append((float(sx), -43.0))

    for i, (cx, cy) in enumerate(camphor_locs, 1):
        sc = rng.uniform(1.12, 1.48)
        ac.place_instance(trees["camphor"], f"Tree_Camphor_Z1_{i:02d}", (cx, cy, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 5. Landscaped Garden Hillocks with winding stone stairs, low boxwood hedge & windmill palms (Photo 8, snow-free)
    bm_h = bmesh.new()
    for hx, hy, sx_dir in ((-54.0, 44.5, 1.0), (54.0, 45.5, -1.0)):
        # Gentle organic green earth mound
        ac._add_bm_ico(bm_h, (hx, hy, 0.35), (6.5, 4.2, 1.75), subdivisions=2, mat_idx=0)
        # Low trimmed evergreen boxwood hedge bordering the front walkway
        ac._add_bm_box(bm_h, (hx, hy - 4.4, 0.34), (11.5, 0.68, 0.68), 1)
        # Winding stone garden stairs ascending the green hillock
        for st in range(10):
            u = st / 9.0
            step_x = hx + sx_dir * (-2.4 + u * 2.2)
            step_y = hy - 3.9 + u * 4.4
            step_z = 0.08 + u * 1.45
            ac._add_bm_box(bm_h, (step_x, step_y, step_z), (1.35, 0.52, 0.16), 2)
    ac.finalize_bmesh(
        "Garden_Hillocks",
        bm_h,
        [mats["Mat_Lawn_Grass"], mats["Mat_Foliage_Camphor"], mats["Mat_Concrete_Light"]],
        col,
    )
    # Windmill palm clusters beside the garden hillocks (Photo 8)
    palm_locs = [
        (-50.5, 43.2), (-49.0, 44.6), (-52.2, 46.0),
        (50.5, 44.0), (49.2, 45.6), (52.4, 46.8),
    ]
    for i, (px, py) in enumerate(palm_locs, 1):
        sc = rng.uniform(0.88, 1.15)
        ac.place_instance(trees["palm"], f"Tree_Palm_Garden_{i:02d}", (px, py, 0.15), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))


def build_zone_gate_plaza(mats: dict, trees: dict, props: dict) -> bpy.types.Collection:
    """Build Zone 1: Ground, Beihuan Road, Main Gate, Twin Heart Ponds, and U-Flag Plaza."""
    col = ac.get_or_create_collection("Z1_Gate_And_Plaza")

    # Twin symmetrical heart-shaped ponds (West: dense lotus; East: green water + NW boardwalk railing)
    _, west_pts = _build_heart_pond(
        "Pond_Heart_West", cx=-44.5, cy=24.5, rx=17.5, ry=15.0, rot_deg=-8.0,
        mats=mats, col=col, water_mat_key="Mat_Water_Pond", add_nw_railing=False,
    )
    _, east_pts = _build_heart_pond(
        "Pond_Heart_East", cx=51.0, cy=22.0, rx=20.0, ry=16.5, rot_deg=6.0,
        mats=mats, col=col, water_mat_key="Mat_Water_EastPond", add_nw_railing=True,
    )

    # Wide muted suburban horizon plane far below campus/roads
    ac.create_box("Horizon_Ground", (-50.0, 230.0, -1.65), (4200.0, 4200.0, 0.5), mats["Mat_Lawn_Grass"], col)
    _build_ground_with_pond_cutouts(west_pts, east_pts, mats, col)
    _build_beihuan_road(mats, col)
    _build_main_gate(mats, props, col)
    _build_entry_axis_and_plaza(mats, trees, props, col)
    _populate_front_gardens(west_pts, east_pts, mats, trees, props, col)
    return col
