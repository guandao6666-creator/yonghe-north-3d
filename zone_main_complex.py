"""Zone 2: Central Symmetrical Red-Brick Complex — Dexin Hub & Silver Geodesic Dome,
5F Glazed Stair Connectors, 6 Open-Corridor Wings (Huixin, Zhixin, Yongxin, Zhixin2,
Zhili, Zhixing), Rooftop Rusted Steel Pergolas, N-S Skybridge & Courtyard Gardens."""
import math
import random
import bpy
import bmesh
from mathutils import Vector
import config
import assets_common as ac


def _build_arch_window(
    name: str,
    cx: float,
    y_face: float,
    z_base: float,
    radius: float,
    facing: str,
    mats: dict,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build a crisp 3D semicircular radial multi-pane arched window (Dexin 6F / Hexin)."""
    bm = bmesh.new()
    n_seg = 16
    depth = 0.28
    sign = -1.0 if facing == "SOUTH" else (1.0 if facing == "NORTH" else (-1.0 if facing == "WEST" else 1.0))

    def _pt(u: float, v_z: float, off: float) -> tuple[float, float, float]:
        if facing in ("SOUTH", "NORTH"):
            return (cx + u, y_face + sign * off, v_z)
        return (y_face + sign * off, cx + u, v_z)

    # Semicircular dark backing -> reflective glass -> proud radial mullions (zero wall clipping)
    for off, mat_i, rad_s in ((0.02, 2, radius - 0.04), (0.06, 1, radius - 0.08)):
        ring = [bm.verts.new(_pt(math.cos(math.pi * i / n_seg) * rad_s, z_base + math.sin(math.pi * i / n_seg) * rad_s, off)) for i in range(n_seg + 1)]
        f = bm.faces.new(ring)
        f.material_index = mat_i
        bmesh.ops.triangulate(bm, faces=[f])

    # Outer arch ring segments + inner concentric half-ring
    for rad_ring, thick in ((radius, 0.16), (radius * 0.56, 0.08)):
        for i in range(n_seg):
            a0 = math.pi * i / n_seg
            a1 = math.pi * (i + 1) / n_seg
            am = 0.5 * (a0 + a1)
            seg_len = 2.0 * rad_ring * math.sin(math.pi / (2.0 * n_seg)) + 0.04
            u = math.cos(am) * rad_ring
            vz = z_base + math.sin(am) * rad_ring
            if facing in ("SOUTH", "NORTH"):
                ac._add_bm_box(bm, (cx + u, y_face + sign * 0.09, vz), (seg_len, 0.16, thick), 0, rot_euler=(0.0, math.pi * 0.5 - am, 0.0))
            else:
                ac._add_bm_box(bm, (y_face + sign * 0.09, cx + u, vz), (0.16, seg_len, thick), 0, rot_euler=(am - math.pi * 0.5, 0.0, 0.0))

    # Horizontal base sill & radial mullions
    if facing in ("SOUTH", "NORTH"):
        ac._add_bm_box(bm, (cx, y_face + sign * 0.09, z_base), (radius * 2.04, 0.20, 0.14), 0)
        for i in range(1, 6):
            ang = math.pi * i / 6.0
            um = math.cos(ang) * radius * 0.5
            zm = z_base + math.sin(ang) * radius * 0.5
            ac._add_bm_box(bm, (cx + um, y_face + sign * 0.085, zm), (radius, 0.10, 0.07), 0, rot_euler=(0.0, -ang, 0.0))
    else:
        ac._add_bm_box(bm, (y_face + sign * 0.09, cx, z_base), (0.20, radius * 2.04, 0.14), 0)
        for i in range(1, 6):
            ang = math.pi * i / 6.0
            um = math.cos(ang) * radius * 0.5
            zm = z_base + math.sin(ang) * radius * 0.5
            ac._add_bm_box(bm, (y_face + sign * 0.085, cx + um, zm), (0.10, radius, 0.07), 0, rot_euler=(ang, 0.0, 0.0))

    return ac.finalize_bmesh(name, bm, [mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"], mats["Mat_Interior_Dark"]], col)


def _build_observatory_dome(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    radius: float,
    mats: dict,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build Dexin Building's signature silver-grey geodesic observatory dome with
    18 vertical x 6 horizontal trapezoidal metal panels and recessed seam lines."""
    bm = bmesh.new()
    n_lon = 18
    n_lat = 6

    # Inner dark backing shell so panel seams catch subtle crisp shadow
    for i_lat in range(n_lat):
        th0 = (math.pi * 0.5) * (i_lat / n_lat)
        th1 = (math.pi * 0.5) * ((i_lat + 1) / n_lat)
        r_in = radius * 0.982
        for i_lon in range(n_lon):
            ph0 = 2.0 * math.pi * i_lon / n_lon
            ph1 = 2.0 * math.pi * (i_lon + 1) / n_lon
            p00 = (cx + r_in * math.cos(th0) * math.cos(ph0), cy + r_in * math.cos(th0) * math.sin(ph0), z_base + r_in * math.sin(th0))
            p10 = (cx + r_in * math.cos(th0) * math.cos(ph1), cy + r_in * math.cos(th0) * math.sin(ph1), z_base + r_in * math.sin(th0))
            p11 = (cx + r_in * math.cos(th1) * math.cos(ph1), cy + r_in * math.cos(th1) * math.sin(ph1), z_base + r_in * math.sin(th1))
            p01 = (cx + r_in * math.cos(th1) * math.cos(ph0), cy + r_in * math.cos(th1) * math.sin(ph0), z_base + r_in * math.sin(th1))
            vs = [bm.verts.new(p00), bm.verts.new(p10), bm.verts.new(p11), bm.verts.new(p01)] if i_lat < n_lat - 1 else [bm.verts.new(p00), bm.verts.new(p10), bm.verts.new((cx, cy, z_base + r_in))]
            f = bm.faces.new(vs)
            f.material_index = 1

    # Outer individually inset trapezoidal silver aluminum panels
    gap_ph = 0.014
    gap_th = 0.012
    for i_lat in range(n_lat):
        th0 = (math.pi * 0.5) * (i_lat / n_lat) + gap_th
        th1 = (math.pi * 0.5) * ((i_lat + 1) / n_lat) - (gap_th if i_lat < n_lat - 1 else 0.0)
        for i_lon in range(n_lon):
            ph0 = 2.0 * math.pi * i_lon / n_lon + gap_ph
            ph1 = 2.0 * math.pi * (i_lon + 1) / n_lon - gap_ph
            pts_o = [
                (cx + radius * math.cos(th0) * math.cos(ph0), cy + radius * math.cos(th0) * math.sin(ph0), z_base + radius * math.sin(th0)),
                (cx + radius * math.cos(th0) * math.cos(ph1), cy + radius * math.cos(th0) * math.sin(ph1), z_base + radius * math.sin(th0)),
            ]
            if i_lat < n_lat - 1:
                pts_o.extend([
                    (cx + radius * math.cos(th1) * math.cos(ph1), cy + radius * math.cos(th1) * math.sin(ph1), z_base + radius * math.sin(th1)),
                    (cx + radius * math.cos(th1) * math.cos(ph0), cy + radius * math.cos(th1) * math.sin(ph0), z_base + radius * math.sin(th1)),
                ])
            else:
                pts_o.append((cx, cy, z_base + radius))
            vs = [bm.verts.new(p) for p in pts_o]
            f = bm.faces.new(vs)
            f.material_index = 0

    return ac.finalize_bmesh(name, bm, [mats["Mat_Dome_Metal"], mats["Mat_Window_Frame_Dark"]], col, smooth=False)


def _build_dexin_hub(mats: dict, col: bpy.types.Collection) -> None:
    """Build Central Hub Dexin Building (德馨楼): 6F main + 7F penthouse + drum + geodesic dome."""
    mc = config.ZONES["main_complex"]
    x0, x1 = mc["dexin_core_x"]
    y0, y1 = mc["dexin_y"]
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    w = x1 - x0
    d = y1 - y0
    fh = mc["dexin_floor_h"]
    floors = mc["dexin_floors"]
    h6 = floors * fh  # 23.1 m

    mat_list = [
        mats["Mat_RedBrick_Tile"],      # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Lintel_Dark"],        # 2
        mats["Mat_Window_Frame"],       # 3
        mats["Mat_Glass_Teal"],         # 4
        mats["Mat_Interior_Dark"],      # 5
        mats["Mat_Concrete_Light"],     # 6
        mats["Mat_Roof_Grey"],          # 7
        mats["Mat_Granite_Beige"],      # 8
    ]
    bm = bmesh.new()

    # Granite entry steps + plinth
    ac._add_bm_box(bm, (cx, y0 - 1.2, 0.16), (16.5, 2.4, 0.32), 8)
    ac._add_bm_box(bm, (cx, y0 - 0.7, 0.42), (15.0, 1.4, 0.24), 8)
    ac._add_bm_box(bm, (cx, cy, 0.32), (w + 0.16, d + 0.16, 0.64), 1)

    # 1F Recessed Lobby Portico (4 red-brick piers framing 3 wide doorway bays + dark charcoal lintel)
    ac._add_bm_box(bm, (cx, cy + 1.4, 0.64 + (fh - 0.64) * 0.5), (w, d - 2.8, fh - 0.64), 0)
    # Recessed glazed entry doors
    ac._add_framed_window(bm, (cx, y0 + 2.75, 2.05), 14.5, 3.1, "SOUTH", 3, 4, 5, cols=6, rows=2)
    # 4 front red-brick lobby piers
    for px in (-11.5, -5.0, 5.0, 11.5):
        ac._add_bm_box(bm, (px, y0 + 0.55, fh * 0.5), (1.85, 1.15, fh), 0)
    # Continuous dark charcoal horizontal lintel band over 1F lobby (aerial-campus.jpg)
    ac._add_bm_box(bm, (cx, y0 + 0.30, fh + 0.02), (w + 0.35, 1.35, 0.72), 2)

    # 2F–6F Main 6-Story Red-Brick Volume
    upper_h = h6 - fh
    ac._add_bm_box(bm, (cx, cy, fh + upper_h * 0.5), (w, d, upper_h), 0)

    # 2F Wide Teal Grid Curtain Wall (carrying the 2-line raised gold school motto)
    ac._add_framed_window(bm, (cx, y0 - 0.04, fh * 1.54), 18.8, 2.75, "SOUTH", 3, 4, 5, cols=8, rows=2)
    # Flanking 2F corner windows
    for sx in (-11.4, 11.4):
        ac._add_framed_window(bm, (sx, y0 - 0.04, fh * 1.54), 2.5, 2.4, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # 3F–5F Central Curtain Strip + Flanking Paired Vertical & Corner Windows
    for fl in (2, 3, 4):
        zm = (fl + 0.54) * fh
        ac._add_framed_window(bm, (cx, y0 - 0.04, zm), 6.2, 3.15, "SOUTH", 3, 4, 5, cols=4, rows=2)
        for sx in (-5.1, 5.1):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 1.35, 2.95, "SOUTH", 3, 4, 5, cols=1, rows=2)
        for sx in (-8.4, 8.4):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 2.5, 2.45, "SOUTH", 3, 4, 5, cols=2, rows=2)
        for sx in (-11.7, 11.7):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 2.2, 2.35, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # 6F Flanking windows beside the central semicircular arched window
    z6 = 5.54 * fh
    for sx in (-5.6, 5.6):
        ac._add_framed_window(bm, (sx, y0 - 0.04, z6), 1.45, 2.75, "SOUTH", 3, 4, 5, cols=1, rows=2)
    for sx in (-9.6, 9.6):
        ac._add_framed_window(bm, (sx, y0 - 0.04, z6), 2.8, 2.45, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # North facade windows (2F–6F)
    for fl in range(1, floors):
        zm = (fl + 0.54) * fh
        for sx in (-10.0, -5.0, 0.0, 5.0, 10.0):
            ac._add_framed_window(bm, (sx, y1 + 0.04, zm), 3.1, 2.15, "NORTH", 3, 4, 5, cols=3, rows=2)

    # 6F Roof parapet + recessed 7F brick penthouse attic (z: 23.1..26.9 m)
    ac._add_bm_box(bm, (cx, cy, h6 + 0.12), (w - 0.4, d - 0.4, 0.24), 7)
    ac._add_bm_box(bm, (cx, y0 + 0.25, h6 + 0.65), (w + 0.12, 0.50, 1.30), 0)
    ac._add_bm_box(bm, (cx, y0 + 0.25, h6 + 1.35), (w + 0.24, 0.62, 0.14), 6)

    p7_h = 3.8
    ac._add_bm_box(bm, (cx, cy + 1.0, h6 + p7_h * 0.5), (w - 4.0, d - 5.0, p7_h), 0)
    ac._add_bm_box(bm, (cx, cy + 1.0, h6 + p7_h + 0.08), (w - 3.6, d - 4.6, 0.16), 6)
    for sx in (-8.2, -5.6, 5.6, 8.2):
        ac._add_framed_window(bm, (sx, y0 + 3.45, h6 + p7_h * 0.52), 1.6, 1.6, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # Cylindrical red-brick observatory drum + grey stone coping ring
    dome_cy = y0 + 10.5
    drum_r = mc["dome_radius"] + 0.18
    drum_z0 = h6 + p7_h
    drum_h = 3.2
    ac._add_bm_cyl(bm, (cx, dome_cy, drum_z0 + drum_h * 0.5), drum_r, drum_r, drum_h, segments=24, mat_idx=0)
    ac._add_bm_cyl(bm, (cx, dome_cy, drum_z0 + drum_h + 0.15), drum_r + 0.18, drum_r + 0.18, 0.30, segments=24, mat_idx=6)

    ac.finalize_bmesh("Dexin_Main", bm, mat_list, col)

    # 6F Semicircular Arched Window (separate hero object for testing & close-up inspection)
    _build_arch_window("Dexin_ArchWindow", cx=cx, y_face=y0 - 0.06, z_base=5.08 * fh, radius=3.05, facing="SOUTH", mats=mats, col=col)

    # Silver Geodesic Observatory Dome (apex ~34.7 m, diameter ~8.6 m)
    _build_observatory_dome("Dexin_Dome", cx=cx, cy=dome_cy, z_base=drum_z0 + drum_h + 0.30, radius=mc["dome_radius"], mats=mats, col=col)

    # Raised 3D Metallic Gold Signage on Dexin Front Facade
    ac.create_3d_text(
        "Dexin_Slogan_Top",
        config.SIGNAGE_TEXT["dexin_slogan_top"],
        "plaque",
        size=1.05,
        extrude=0.07,
        location=(cx, y0 - 0.16, fh * 1.72),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
        spacing=1.18,
    )
    ac.create_3d_text(
        "Dexin_Slogan_Bottom",
        config.SIGNAGE_TEXT["dexin_slogan_bottom"],
        "plaque",
        size=1.05,
        extrude=0.07,
        location=(cx, y0 - 0.16, fh * 1.32),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
        spacing=1.18,
    )
    ac.create_3d_text(
        "Dexin_Plaque",
        config.BUILDING_NAMES["center"],
        "plaque",
        size=2.15,
        extrude=0.09,
        location=(cx, y0 - 0.18, fh * 3.55),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
        vertical=True,
    )


def _build_glass_connector(
    name: str, x_min: float, x_max: float, y_min: float, y_max: float, floors: int, floor_h: float, mats: dict, col: bpy.types.Collection
) -> bpy.types.Object:
    """Build a 5F full-height teal glazed stair connector with exposed red-brick slab bands."""
    bm = bmesh.new()
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    w = x_max - x_min
    d = y_max - y_min
    total_h = floors * floor_h

    # Dark interior core with stepped floor slabs
    ac._add_bm_box(bm, (cx, cy, total_h * 0.5), (w - 0.5, d - 0.7, total_h - 0.4), 3)
    # Full-height teal glass curtain wall south & north
    for fl in range(floors):
        zf = fl * floor_h
        # Exposed horizontal red-brick slab band
        ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.18), (w, 0.32, 0.36), 0)
        ac._add_bm_box(bm, (cx, y_max - 0.12, zf + 0.18), (w, 0.32, 0.36), 0)
        ac._add_framed_window(bm, (cx, y_min - 0.02, zf + floor_h * 0.55), w - 0.25, floor_h - 0.42, "SOUTH", 1, 2, 3, cols=3, rows=2)
        ac._add_framed_window(bm, (cx, y_max + 0.02, zf + floor_h * 0.55), w - 0.25, floor_h - 0.42, "NORTH", 1, 2, 3, cols=3, rows=2)
    # Roof cap
    ac._add_bm_box(bm, (cx, cy, total_h + 0.20), (w + 0.1, d + 0.1, 0.40), 0)
    return ac.finalize_bmesh(name, bm, [mats["Mat_RedBrick_Tile"], mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"], mats["Mat_Interior_Dark"]], col)


def _build_rooftop_pergola(
    name: str, x_min: float, y_min: float, x_max: float, y_max: float, z_roof: float, mats: dict, col: bpy.types.Collection
) -> bpy.types.Object:
    """Build the signature weathered rusted open-grid steel rooftop pergola on Huixin & Zhixin roofs."""
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    h = 2.85
    n_x = 9
    n_y = 2

    # Perimeter + interior steel columns
    for ix in range(n_x + 1):
        px = x_min + w * (ix / n_x)
        if ix % 3 == 0 or ix == n_x:
            for py in (y_min, cy, y_max):
                ac._add_bm_box(bm, (px, py, z_roof + h * 0.5), (0.20, 0.20, h), 0)
        # Overhead N-S cross joists
        ac._add_bm_box(bm, (px, cy, z_roof + h), (0.16, d + 0.5, 0.24), 0)

    # Longitudinal E-W beams
    for iy in range(n_y + 1):
        py = y_min + d * (iy / n_y)
        ac._add_bm_box(bm, (cx, py, z_roof + h + 0.12), (w + 0.5, 0.18, 0.22), 0)

    return ac.finalize_bmesh(name, bm, [mats["Mat_Rusty_Pergola"]], col)


def _build_ns_return_corridor(
    name: str, x_min: float, x_max: float, y_min: float, y_max: float, floors: int, floor_h: float, mats: dict, col: bpy.types.Collection
) -> bpy.types.Object:
    """Build an elevated multi-story open-sided covered N-S link corridor (corridor.jpg)."""
    bm = bmesh.new()
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    w = x_max - x_min
    d = y_max - y_min
    n_bays = max(3, int(round(d / 5.0)))
    bay_d = d / n_bays

    for fl in range(floors):
        zf = fl * floor_h
        # Slab (white ceiling underside)
        ac._add_bm_box(bm, (cx, cy, zf + 0.14), (w, d, 0.28), 1)
        # Side spandrel beams & grey parapet + stainless handrails
        for sx in (x_min + 0.22, x_max - 0.22):
            ac._add_bm_box(bm, (sx, cy, zf + floor_h - 0.34), (0.44, d, 0.68), 0)
            if fl >= 1:
                ac._add_bm_box(bm, (sx, cy, zf + 0.55), (0.28, d, 0.72), 2)
                ac._add_bm_box(bm, (sx, cy, zf + 1.08), (0.06, d, 0.06), 3)
            for b in range(n_bays + 1):
                py = y_min + b * bay_d
                ac._add_bm_box(bm, (sx, py, zf + floor_h * 0.5), (0.48, 0.48, floor_h), 0)

    # Top roof slab + brick parapet
    top_z = floors * floor_h
    ac._add_bm_box(bm, (cx, cy, top_z + 0.15), (w + 0.1, d, 0.30), 4)
    for sx in (x_min + 0.20, x_max - 0.20):
        ac._add_bm_box(bm, (sx, cy, top_z + 0.60), (0.40, d, 0.90), 0)

    return ac.finalize_bmesh(
        name,
        bm,
        [mats["Mat_RedBrick_Tile"], mats["Mat_Plaster_White"], mats["Mat_Concrete_Light"], mats["Mat_Stainless_Steel"], mats["Mat_Roof_Grey"]],
        col,
    )


def build_zone_main_complex(mats: dict, trees: dict) -> bpy.types.Collection:
    """Build Zone 2: Dexin Hub + Dome, Glazed Stair Links, 6 Red-Brick Wings, Pergolas, Skybridge & Courtyards."""
    col = ac.get_or_create_collection("Z2_Main_Complex")
    mc = config.ZONES["main_complex"]
    wf = mc["wing_floors"]
    wfh = mc["wing_floor_h"]
    wing_top = wf * wfh

    # 1. Central Hub Dexin Building + Observatory Dome
    _build_dexin_hub(mats, col)

    # 2. Flanking 5F Full-Height Glazed Stair Connectors
    _build_glass_connector("Dexin_GlassLink_West", -19.0, -13.5, 90.0, 114.0, wf, wfh, mats, col)
    _build_glass_connector("Dexin_GlassLink_East", 13.5, 19.0, 90.0, 114.0, wf, wfh, mats, col)

    # 3. Row 1 Front Wings: Huixin (W) & Zhixin (E) + Stair Towers + Rooftop Pergolas + N-S Returns
    wx0, wy0, wx1, wy1 = mc["w1"]
    ac.build_open_corridor_wing("Wing_W1_Huixin", wx0 + 8.0, wy0, wx1, wy1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_W1_Huixin", wx0 + 4.0, 0.5 * (wy0 + wy1), 8.2, (wy1 - wy0) + 0.8,
        wf + 1, wfh, mats, col, front_facing="SOUTH", plaque_text=config.BUILDING_NAMES["w1"], plaque_side="RIGHT",
    )
    _build_rooftop_pergola("Huixin_Pergola", -41.5, wy0 + 1.8, -19.8, wy1 - 1.8, wing_top + 0.20, mats, col)

    ex0, ey0, ex1, ey1 = mc["e1"]
    ac.build_open_corridor_wing("Wing_E1_Zhixin", ex0, ey0, ex1 - 8.0, ey1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_E1_Zhixin", ex1 - 4.0, 0.5 * (ey0 + ey1), 8.2, (ey1 - ey0) + 0.8,
        wf + 1, wfh, mats, col, front_facing="SOUTH", plaque_text=config.BUILDING_NAMES["e1"], plaque_side="LEFT",
    )
    _build_rooftop_pergola("Zhixin_Pergola", 19.8, ey0 + 1.8, 41.5, ey1 - 1.8, wing_top + 0.20, mats, col)

    # N-S Return Corridors closing U-Courtyard sides between Row 1 and Row 2
    _build_ns_return_corridor("Return_Corridor_W1_W2", -24.5, -19.0, wy1, mc["w2"][1], wf, wfh, mats, col)
    _build_ns_return_corridor("Return_Corridor_E1_E2", 19.0, 24.5, ey1, mc["e2"][1], wf, wfh, mats, col)

    # 4. Row 2 Middle Wings: Yongxin (W) & Zhixin2 (E)
    for wname, tname, key, side in (
        ("Wing_W2_Yongxin", "Tower_W2_Yongxin", "w2", "WEST"),
        ("Wing_E2_Zhixin2", "Tower_E2_Zhixin2", "e2", "EAST"),
    ):
        bx0, by0, bx1, by1 = mc[key]
        if side == "WEST":
            ac.build_open_corridor_wing(wname, bx0 + 8.0, by0, bx1, by1, wf, wfh, mats, col, "SOUTH", num_bays=7)
            ac.build_stair_tower(tname, bx0 + 4.0, 0.5 * (by0 + by1), 8.2, (by1 - by0) + 0.8, wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES[key], "RIGHT")
        else:
            ac.build_open_corridor_wing(wname, bx0, by0, bx1 - 8.0, by1, wf, wfh, mats, col, "SOUTH", num_bays=7)
            ac.build_stair_tower(tname, bx1 - 4.0, 0.5 * (by0 + by1), 8.2, (by1 - by0) + 0.8, wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES[key], "LEFT")

    # 5. Row 3 Back Wings: Zhili (W, matching zhili.jpg) & Zhixing (E, matching zhixing.jpg)
    w3x0, w3y0, w3x1, w3y1 = mc["w3"]
    ac.build_open_corridor_wing("Wing_W3_Zhili", w3x0 + 8.0, w3y0, w3x1, w3y1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower("Tower_W3_Zhili", w3x0 + 4.0, 0.5 * (w3y0 + w3y1), 8.2, (w3y1 - w3y0) + 0.8, wf + 1, wfh, mats, col, "WEST", config.BUILDING_NAMES["w3"], "RIGHT")

    e3x0, e3y0, e3x1, e3y1 = mc["e3"]
    ac.build_open_corridor_wing("Wing_E3_Zhixing", e3x0, e3y0, e3x1 - 8.0, e3y1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower("Tower_E3_Zhixing", e3x1 - 4.0, 0.5 * (e3y0 + e3y1), 8.2, (e3y1 - e3y0) + 0.8, wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES["e3"], "RIGHT")

    # 6. Central N-S Covered Skybridge linking Dexin to Row 3 + Row 3 Central Bridge + Outer End Links
    _build_ns_return_corridor("Central_Skybridge", -6.5, 6.5, mc["dexin_y"][1], w3y0, 4, wfh, mats, col)
    ac.build_open_corridor_wing("Row3_Central_Bridge", w3x1, w3y0, e3x0, w3y1, 4, wfh, mats, col, "SOUTH", num_bays=5)
    _build_ns_return_corridor("Outer_Link_W2_W3", -24.5, -19.0, mc["w2"][3], w3y0, 4, wfh, mats, col)
    _build_ns_return_corridor("Outer_Link_E2_E3", 19.0, 24.5, mc["e2"][3], e3y0, 4, wfh, mats, col)

    # 7. Inner Courtyard Lawns, Walkways & Signature Campus Trees (camphor, blossom, palm)
    bm_c = bmesh.new()
    z_l = config.ELEV["lawn"]
    for cx0, cx1, cy0, cy1 in (
        (-70.0, -27.0, 82.5, 103.5), (27.0, 70.0, 82.5, 103.5),
        (-70.0, -27.0, 122.5, 143.5), (27.0, 70.0, 122.5, 143.5),
        (-76.0, -18.0, 164.0, 204.0),  # North inner park garden behind Zhili
    ):
        ac._add_bm_box(bm_c, (0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1), z_l - 0.05), (cx1 - cx0, cy1 - cy0, 0.10), 0)
        # Concrete footpath across courtyard
        ac._add_bm_box(bm_c, (0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1), config.ELEV["plaza"] - 0.02), (cx1 - cx0, 2.4, 0.04), 1)
    ac.finalize_bmesh("Courtyard_Lawns_Z2", bm_c, [mats["Mat_Lawn_Grass"], mats["Mat_Concrete_Light"]], col)

    rng = random.Random(77)
    t_idx = 0
    for tx, ty, kind in [
        # West & East courtyards between Row 1 and Row 2
        (-58, 93, "camphor"), (-44, 91, "blossom"), (-34, 95, "camphor"),
        (34, 95, "camphor"), (46, 91, "blossom"), (58, 93, "camphor"),
        # Courtyards between Row 2 and Row 3 (palms & camphors near Zhili / Zhixing)
        (-62, 134, "palm"), (-54, 132, "camphor"), (-42, 136, "blossom"), (-32, 132, "camphor"),
        (32, 132, "camphor"), (40, 136, "blossom"), (48, 133, "camphor"), (65, 131, "palm"),
        # Lush park garden behind Row 3 West (y: 168..200)
        (-66, 174, "camphor"), (-52, 176, "camphor"), (-38, 172, "blossom"), (-26, 178, "camphor"),
        (-62, 192, "camphor"), (-46, 190, "camphor"), (-30, 194, "cedar"), (-70, 186, "palm"),
    ]:
        t_idx += 1
        sc = rng.uniform(0.92, 1.18)
        ac.place_instance(trees[kind], f"Tree_Z2_{kind}_{t_idx:02d}", (float(tx), float(ty), z_l), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    return col
