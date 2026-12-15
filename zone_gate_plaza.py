"""Zone 1: Campus ground, Beihuan Road, Modern Granite Main Gate, Guardhouse,
Entry Reflecting Pool & Hedge Island, Twin Heart-Shaped Ponds, and U-Shaped Flag Plaza."""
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
    water_obj = ac.finalize_bmesh(name, bm_w, [mats["Mat_Water_Pond"]], col)

    # 2. Basin bed + sloped stone embankment + raised stone coping rim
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
        # Inner bank wall
        f1 = bm_b.faces.new((bed_v[i], bed_v[j], inner_top[j], inner_top[i]))
        f1.material_index = 0
        # Top stone coping
        f2 = bm_b.faces.new((inner_top[i], inner_top[j], outer_top[j], outer_top[i]))
        f2.material_index = 0
        # Outer edge
        f3 = bm_b.faces.new((outer_top[i], outer_top[j], outer_bot[j], outer_bot[i]))
        f3.material_index = 0

    ac.finalize_bmesh(f"{name}_Basin", bm_b, [mats["Mat_Granite_Beige"], mats["Mat_Concrete_Dark"]], col)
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
    # Build main ground outside the front garden band (y in [45, 510], y in [-12, 0])
    # and subdivide front garden band y in [0, 45] cleanly, skipping pond interiors
    ac._add_bm_box(bm, (-50.0, 278.0, z0 - 0.50), (360.0, 466.0, 1.0), 0)  # y: 45..511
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
            # Start right on the stone coping rim (0.55m outside pond water edge)
            ix = px + ux * 0.55
            iy = py + uy * 0.55
            # Ray-cast from (pcx, pcy) along (ux, uy) to garden bounding rectangle [gx0,gx1] x [gy0,gy1]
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
    """Build South Beihuan Road (王审知大道 / 北环路) with curbs, lane dashes, and exposed gate forecourt."""
    sr = config.ZONES["south_road"]
    rx_c = 0.5 * (sr["x_min"] + sr["x_max"])
    rx_w = sr["x_max"] - sr["x_min"]
    ry_c = 0.5 * (sr["y_min"] + sr["y_max"])
    ry_d = sr["y_max"] - sr["y_min"]
    z_rd = config.ELEV["road"]

    bm = bmesh.new()
    # Asphalt roadway
    ac._add_bm_box(bm, (rx_c, ry_c, z_rd - 0.15), (rx_w, ry_d, 0.30), 0)
    # North sidewalk SPLIT around gate forecourt [-26, +26] so dark asphalt apron & markings are exposed
    w_w = -26.0 - sr["x_min"]
    e_w = sr["x_max"] - 26.0
    ac._add_bm_box(bm, (sr["x_min"] + w_w * 0.5, sr["y_max"] + 3.8, z_rd + 0.08), (w_w, 7.6, 0.26), 1)
    ac._add_bm_box(bm, (26.0 + e_w * 0.5, sr["y_max"] + 3.8, z_rd + 0.08), (e_w, 7.6, 0.26), 1)
    # South sidewalk
    ac._add_bm_box(bm, (rx_c, sr["y_min"] - 3.5, z_rd + 0.08), (rx_w, 7.0, 0.26), 1)
    # Double yellow center divider
    ac._add_bm_box(bm, (rx_c, ry_c - 0.18, z_rd + 0.02), (rx_w - 4.0, 0.15, 0.02), 2)
    ac._add_bm_box(bm, (rx_c, ry_c + 0.18, z_rd + 0.02), (rx_w - 4.0, 0.15, 0.02), 2)
    # Dashed white lane lines
    for ly in (ry_c - 5.2, ry_c + 5.2):
        x = sr["x_min"] + 6.0
        while x < sr["x_max"] - 6.0:
            ac._add_bm_box(bm, (x, ly, z_rd + 0.02), (5.5, 0.14, 0.02), 3)
            x += 12.0
    # Exposed dark asphalt gate forecourt apron (Z_top = +0.02)
    ac._add_bm_box(bm, (0.0, -5.8, -0.07), (52.0, 9.6, 0.18), 0)
    # Exposed yellow diagonal crosshatch markings on forecourt (Z_top = +0.036)
    for i in range(-10, 11):
        ac._add_bm_box(bm, (i * 1.4, -7.8, 0.028), (0.14, 2.2, 0.016), 2, rot_euler=(0, 0, math.radians(35)))

    ac.finalize_bmesh(
        "Beihuan_Road",
        bm,
        [mats["Mat_Asphalt"], mats["Mat_Concrete_Light"], mats["Mat_Marking_Yellow"], mats["Mat_White_Sign"]],
        col,
    )


def _build_main_gate(mats: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build Yonghe High School's iconic modern granite sign wall, retractable scissor gate,
    bollards/spheres, and cantilevered diagonal-fin guardhouse (hero-gate.jpg / gate.jpg)."""
    # 1. Left Sign Wall: stepped beige-granite wall + taller inner gate pier with flared toe
    bm_wall = bmesh.new()
    # Main wall: x in [-23.2, -12.0], height 3.0 m
    ac._add_bm_box(bm_wall, (-17.6, 0.0, 0.25), (11.5, 1.05, 0.50), 1)     # dark granite base plinth
    ac._add_bm_box(bm_wall, (-17.6, 0.0, 1.75), (11.2, 0.86, 2.50), 0)     # pale granite dry-hung courses
    ac._add_bm_box(bm_wall, (-17.6, 0.0, 3.08), (11.4, 0.96, 0.16), 0)     # stone coping cap
    # Taller inner gate pier: x in [-12.0, -9.4], height 4.65 m
    ac._add_bm_box(bm_wall, (-10.7, 0.0, 0.25), (2.8, 1.25, 0.50), 1)
    ac._add_bm_box(bm_wall, (-10.7, 0.0, 2.50), (2.6, 1.08, 4.10), 0)
    ac._add_bm_box(bm_wall, (-10.7, 0.0, 4.65), (2.8, 1.22, 0.20), 0)
    # Flared stone toe stepping toward gate opening
    ac._add_bm_box(bm_wall, (-8.9, 0.0, 0.48), (1.1, 0.96, 0.96), 0)
    ac._add_bm_box(bm_wall, (-9.15, 0.0, 1.15), (0.6, 0.96, 0.50), 0)
    ac.finalize_bmesh("Gate_SignWall", bm_wall, [mats["Mat_Granite_Beige"], mats["Mat_Granite_Dark"]], col)

    # Raised 3D Gold Calligraphy: 固始永和高级中学 + 姜春云题 (both front & inner faces)
    ac.create_3d_text(
        "Gate_Text_Title",
        config.SIGNAGE_TEXT["gate_title"],
        "calligraphy",
        size=1.08,
        extrude=0.06,
        location=(-17.6, -0.45, 1.92),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
    )
    ac.create_3d_text(
        "Gate_Text_Signature",
        config.SIGNAGE_TEXT["gate_signature"],
        "calligraphy",
        size=0.52,
        extrude=0.06,
        location=(-14.3, -0.46, 0.98),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
    )
    # Matching inner-facing gold inscription (inscription.jpg)
    ac.create_3d_text(
        "Gate_Text_Title_Inner",
        config.SIGNAGE_TEXT["gate_title"],
        "calligraphy",
        size=1.08,
        extrude=0.06,
        location=(-17.6, 0.45, 1.92),
        rotation_deg=(90.0, 0.0, 180.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
    )

    # 2. Silver Stainless-Steel Retractable Scissor Gate (x in [-8.2, +8.8], ~17 m)
    bm_sc = bmesh.new()
    gx0, gx1 = -8.2, 8.8
    # Motor head pillar on east side
    ac._add_bm_box(bm_sc, (gx1 - 0.35, 0.0, 0.92), (0.75, 0.65, 1.84), 0)
    ac._add_bm_box(bm_sc, (gx1 - 0.35, -0.34, 1.50), (0.62, 0.04, 0.24), 1)  # LED strip on head
    # Diamond cross-bars & vertical posts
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
    ac.finalize_bmesh("Gate_Scissor", bm_sc, [mats["Mat_Stainless_Steel"], mats["Mat_Bulletin_Red"]], col)

    # 3. Right Guardhouse (门卫室) with signature 40-deg cantilevered diagonal structural fin
    bm_gh = bmesh.new()
    # Base plinth & stone body: x in [11.2, 22.0], y in [-0.8, 6.2]
    ac._add_bm_box(bm_gh, (16.6, 2.7, 0.22), (11.0, 7.2, 0.44), 1)
    ac._add_bm_box(bm_gh, (16.6, 2.7, 1.95), (10.6, 6.8, 3.05), 0)
    # Thick cantilevered flat roof slab extending west to x=9.2 over gate entry
    ac._add_bm_box(bm_gh, (15.8, 2.7, 3.85), (13.4, 8.0, 0.72), 0)
    # Signature 40-degree diagonal cantilevered fin brace on west side (hero-gate.jpg)
    ac._add_bm_box(bm_gh, (10.4, 2.7, 2.15), (0.55, 1.15, 4.15), 0, rot_euler=(0.0, math.radians(-34.0), 0.0))
    # Recessed glazed security office windows (south & west)
    ac._add_framed_window(bm_gh, (15.8, -0.72, 1.95), 6.2, 1.95, "SOUTH", 2, 3, 4, cols=4, rows=2)
    ac._add_framed_window(bm_gh, (11.28, 2.7, 1.95), 4.2, 1.95, "WEST", 2, 3, 4, cols=3, rows=2)
    # Illuminated red LED ticker banner
    ac._add_bm_box(bm_gh, (15.8, -0.76, 3.15), (5.4, 0.08, 0.32), 5)
    ac.finalize_bmesh(
        "Gate_Guardhouse",
        bm_gh,
        [
            mats["Mat_Granite_Beige"], mats["Mat_Granite_Dark"],
            mats["Mat_Window_Frame_Dark"], mats["Mat_Glass_Teal"],
            mats["Mat_Interior_Dark"], mats["Mat_Bulletin_Red"],
        ],
        col,
    )

    # 4. Security Bollards (16) & Granite Stone Spheres (14) seated cleanly atop forecourt (Z = +0.02)
    for i in range(16):
        bx = -11.5 + i * 1.55
        ac.place_instance(props["bollard"], f"Gate_Bollard_{i+1:02d}", (bx, -6.8, 0.02), col)
    for i in range(14):
        sx = -10.4 + i * 1.65
        ac.place_instance(props["stone_sphere"], f"Gate_Sphere_{i+1:02d}", (sx, -4.0, 0.02), col)


def _build_entry_axis_and_plaza(mats: dict, trees: dict, props: dict, col: bpy.types.Collection) -> None:
    """Build dual stone driveways, central reflecting pool, hedge island, bulletin boards,
    U-shaped grid-paved Flag-Raising Plaza, motto plinth, and 3 silver flagpoles."""
    z_p = config.ELEV["plaza"]

    # 1. Entry paved corridor (y: 0..61.5) abutting U-shaped Flag-Raising Plaza (y: 61.5..89.5) with zero overlap
    bm_pl = bmesh.new()
    ac._add_bm_box(bm_pl, (0.0, 30.75, z_p - 0.04), (30.5, 61.5, 0.08), 0)
    ac._add_bm_box(bm_pl, (0.0, 75.50, z_p - 0.04), (37.0, 28.0, 0.08), 0)
    # Darker grey orthogonal grid accent bands on Flag-Raising Plaza (stepped 2mm to prevent coplanar intersection)
    for gx in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        ac._add_bm_box(bm_pl, (gx, 75.5, z_p + 0.006), (0.38, 27.6, 0.012), 1)
    for gy in (63.0, 69.0, 75.0, 81.0, 87.0):
        ac._add_bm_box(bm_pl, (0.0, gy, z_p + 0.009), (36.0, 0.38, 0.012), 1)
    ac.finalize_bmesh("Plaza_FlagPaving", bm_pl, [mats["Mat_Concrete_Light"], mats["Mat_Concrete_Dark"]], col)

    # 2. Central Rectangular Reflecting Pool (y: 10..21) - 4 hollow rim walls + exposed emerald water
    bm_rp = bmesh.new()
    ac._add_bm_box(bm_rp, (0.0, 10.15, 0.26), (10.2, 0.50, 0.44), 0)  # south rim
    ac._add_bm_box(bm_rp, (0.0, 20.85, 0.26), (10.2, 0.50, 0.44), 0)  # north rim
    ac._add_bm_box(bm_rp, (-4.85, 15.5, 0.26), (0.50, 10.2, 0.44), 0) # west rim
    ac._add_bm_box(bm_rp, (4.85, 15.5, 0.26), (0.50, 10.2, 0.44), 0)  # east rim
    ac._add_bm_box(bm_rp, (0.0, 15.5, 0.34), (9.2, 10.2, 0.10), 1)    # visible emerald water surface
    ac._add_bm_box(bm_rp, (0.0, 9.6, 0.22), (3.4, 0.7, 0.38), 2)      # south stone feature slab
    ac.finalize_bmesh("Entry_ReflectingPool", bm_rp, [mats["Mat_RedBrick_Dark"], mats["Mat_Water_Pond"], mats["Mat_Granite_Beige"]], col)

    # 3. Trimmed Boxwood Hedge Island (y: 23.5..45.5) + Burgundy round shrub at north end
    bm_hi = bmesh.new()
    ac._add_bm_box(bm_hi, (0.0, 34.5, 0.18), (9.4, 22.0, 0.36), 0)     # stone curb
    ac._add_bm_box(bm_hi, (0.0, 34.0, 0.62), (8.4, 19.8, 0.68), 1)     # trimmed boxwood hedge
    ac._add_bm_box(bm_hi, (0.0, 23.3, 0.45), (2.8, 0.35, 0.65), 2)     # red low plaque on south face
    ac._add_bm_ico(bm_hi, (0.0, 42.8, 0.95), (2.1, 2.1, 1.35), subdivisions=2, mat_idx=3)  # burgundy dome bush
    ac.finalize_bmesh(
        "Entry_HedgeIsland",
        bm_hi,
        [mats["Mat_Granite_Beige"], mats["Mat_Foliage_Camphor"], mats["Mat_Bulletin_Red"], mats["Mat_Foliage_Burgundy"]],
        col,
    )

    # 4. Curving row of 5 Red-Framed Campus Bulletin Boards along East side of Entry Driveway
    bm_bb = bmesh.new()
    for i in range(5):
        by = 14.0 + i * 7.8
        bx = 16.5 + math.sin(i * 0.55) * 1.4
        # Posts
        ac._add_bm_box(bm_bb, (bx, by - 1.5, 1.15), (0.12, 0.12, 2.3), 0)
        ac._add_bm_box(bm_bb, (bx, by + 1.5, 1.15), (0.12, 0.12, 2.3), 0)
        # Red showcase frame + canopy + poster board
        ac._add_bm_box(bm_bb, (bx, by, 1.55), (0.24, 3.2, 1.45), 0)
        ac._add_bm_box(bm_bb, (bx, by, 2.36), (0.85, 3.6, 0.14), 0)
        ac._add_bm_box(bm_bb, (bx - 0.13, by, 1.55), (0.03, 2.9, 1.2), 1)
    ac.finalize_bmesh("Entry_BulletinBoards", bm_bb, [mats["Mat_Bulletin_Red"], mats["Mat_Plaster_White"]], col)

    # 5. Stepped Black-Granite Flagpole Plinth + Raised White Motto "永怀梦想  和衷共济"
    fy = 70.7
    bm_fp = bmesh.new()
    ac._add_bm_box(bm_fp, (0.0, fy, z_p + 0.10), (7.6, 2.1, 0.20), 0)   # lower granite step
    ac._add_bm_box(bm_fp, (0.0, fy, z_p + 0.38), (6.6, 1.35, 0.52), 0)  # main dark granite plinth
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

    # 6. Three Tapered Silver Flagpoles + Waving Flags (Center 18m PRC Red, Left Cyan, Right Yellow)
    pole_specs = [
        ("Flagpole_Center", 0.0, 18.0, mats["Mat_Flag_Red"]),
        ("Flagpole_West", -2.35, 15.5, mats["Mat_Flag_Blue"]),
        ("Flagpole_East", 2.35, 15.5, mats["Mat_Flag_Yellow"]),
    ]
    for pname, px, ph, fmat in pole_specs:
        bm_p = bmesh.new()
        ac._add_bm_cyl(bm_p, (px, fy, z_p + 0.64 + ph * 0.5), 0.095, 0.042, ph, segments=12, mat_idx=0)
        ac._add_bm_ico(bm_p, (px, fy, z_p + 0.64 + ph + 0.12), 0.13, subdivisions=2, mat_idx=1)
        # Wavy flag cloth extending east (+X)
        fw, fh = (2.88, 1.92) if ph > 16.0 else (2.40, 1.60)
        nx, nz = 12, 6
        z_top = z_p + 0.64 + ph - 0.25
        grid = []
        for ix in range(nx + 1):
            row = []
            u = ix / nx
            for iz in range(nz + 1):
                v = iz / nz
                wave_y = math.sin(u * 2.4 * math.pi) * 0.22 * u
                droop_z = -0.18 * (u ** 1.4)
                row.append(bm_p.verts.new((px + 0.08 + u * fw, fy + wave_y, z_top - v * fh + droop_z)))
            grid.append(row)
        for ix in range(nx):
            for iz in range(nz):
                f = bm_p.faces.new((grid[ix][iz], grid[ix + 1][iz], grid[ix + 1][iz + 1], grid[ix][iz + 1]))
                f.material_index = 2
        ac.finalize_bmesh(pname, bm_p, [mats["Mat_Stainless_Steel"], mats["Mat_Gold_Sign"], fmat], col, smooth=True)

    # 7. Antique Bronze Multi-Globe Ceremonial Lampposts (11 along entry axis, gate pier & guardhouse roof)
    lamp_locs = [
        (-10.7, 0.0, 4.70),   # atop left gate tall pier
        (20.8, -0.3, 4.22),   # front corner of right guardhouse roof (hero-gate.jpg)
        (23.0, 0.8, 0.0),     # beside right guardhouse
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

    # 8. Tall Conical Deodar Cedars flanking U-shaped Flag Plaza (aerial-campus.jpg)
    cedar_locs = [(-17.0, 62.5), (17.0, 62.5), (-17.2, 74.0), (17.2, 74.0), (-16.8, 84.5), (16.8, 84.5)]
    for idx, (cx, cy) in enumerate(cedar_locs, 1):
        sc = 1.15 if idx <= 2 else 1.0
        ac.place_instance(trees["cedar"], f"Tree_Plaza_Cedar_{idx:02d}", (cx, cy, z_p), col, scale=(sc, sc, sc))


def _populate_front_gardens(
    west_pts: list[tuple[float, float]],
    east_pts: list[tuple[float, float]],
    trees: dict,
    props: dict,
    col: bpy.types.Collection,
) -> None:
    """Populate SW and SE Heart-Pond Gardens with lotus pads, willows, camphors, and blossoms."""
    rng = random.Random(2026)

    # 1. Pack West Heart Pond with ~130 instanced green lotus pads (aerial-gate.jpg)
    z_lotus = config.ELEV["water"] + 0.02
    lotus_count = 0
    for _ in range(420):
        lx = rng.uniform(-62.0, -26.0)
        ly = rng.uniform(9.5, 39.5)
        if _point_in_poly(lx, ly, west_pts):
            lotus_count += 1
            sc = rng.uniform(0.75, 1.45)
            ac.place_instance(
                props["lotus_pad"],
                f"Lotus_West_{lotus_count:03d}",
                (lx, ly, z_lotus),
                col,
                scale=(sc, sc, 1.0),
                rot_z=rng.uniform(0, 6.28),
            )
            if lotus_count >= 135:
                break

    # 2. Weeping willows around both heart pond banks
    willow_locs = [
        (-59.5, 34.0), (-58.0, 16.0), (-30.0, 35.0), (-29.0, 14.5), (-44.5, 7.0),
        (33.0, 35.0), (31.5, 16.0), (68.5, 34.0), (69.0, 14.0), (50.5, 5.5),
    ]
    for i, (wx, wy) in enumerate(willow_locs, 1):
        sc = rng.uniform(0.95, 1.25)
        ac.place_instance(trees["willow"], f"Tree_Willow_{i:02d}", (wx, wy, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 3. Delicate flowering accent trees tucked deeper in gardens (replace giant white blobs behind gate wall with lush green camphors)
    blossom_locs = [(-29.0, 44.5), (29.5, 44.5), (44.0, 48.0)]
    for i, (bx, by) in enumerate(blossom_locs, 1):
        sc = rng.uniform(0.82, 1.0)
        ac.place_instance(trees["blossom"], f"Tree_Blossom_{i:02d}", (bx, by, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    # 4. Lush dense camphor trees behind gate wall, around both heart ponds & along Beihuan Road
    camphor_locs = [
        (-25.5, 4.8), (-19.5, 6.8), (-13.5, 7.2),
        (-63.0, 45.0), (-53.0, 47.0), (-41.0, 48.0), (-31.0, 51.0), (-64.0, 5.0),
        (-65.0, 26.0), (-26.5, 24.0), (-48.0, 54.0), (-36.0, 56.0),
        (26.0, 52.0), (38.0, 50.0), (52.0, 49.0), (64.0, 47.0), (72.5, 44.0),
        (28.0, 4.5), (72.0, 4.0), (45.0, 55.0), (60.0, 56.0), (-55.0, 55.0),
        (74.0, 26.0), (26.5, 25.0), (68.0, 52.0), (34.0, 56.0),
    ]
    # Boulevard street trees along extended Beihuan Road north & south sidewalks
    for sx in range(-280, 200, 14):
        if -26 <= sx <= 26:
            continue
        camphor_locs.append((float(sx), -6.5))
    for sx in range(-280, 200, 16):
        camphor_locs.append((float(sx), -41.0))

    for i, (cx, cy) in enumerate(camphor_locs, 1):
        sc = rng.uniform(0.90, 1.25)
        ac.place_instance(trees["camphor"], f"Tree_Camphor_Z1_{i:02d}", (cx, cy, 0.02), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))


def build_zone_gate_plaza(mats: dict, trees: dict, props: dict) -> bpy.types.Collection:
    """Build Zone 1: Ground, Beihuan Road, Main Gate, Twin Heart Ponds, and U-Flag Plaza."""
    col = ac.get_or_create_collection("Z1_Gate_And_Plaza")

    # Twin symmetrical heart-shaped ponds (calibrated to yonghe_north_z18_grid.jpg)
    _, west_pts = _build_heart_pond("Pond_Heart_West", cx=-44.5, cy=24.5, rx=17.5, ry=15.0, rot_deg=-8.0, mats=mats, col=col)
    _, east_pts = _build_heart_pond("Pond_Heart_East", cx=51.0, cy=22.0, rx=20.0, ry=16.5, rot_deg=6.0, mats=mats, col=col)

    # Wide muted suburban horizon plane far below campus/roads to eliminate ocean-void edges
    ac.create_box("Horizon_Ground", (-50.0, 230.0, -1.65), (4200.0, 4200.0, 0.5), mats["Mat_Lawn_Grass"], col)
    _build_ground_with_pond_cutouts(west_pts, east_pts, mats, col)
    _build_beihuan_road(mats, col)
    _build_main_gate(mats, props, col)
    _build_entry_axis_and_plaza(mats, trees, props, col)
    _populate_front_gardens(west_pts, east_pts, trees, props, col)
    return col
