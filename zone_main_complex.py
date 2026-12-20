"""Zone 2: Central Symmetrical Red-Brick Complex — Dexin Hub & Matte-White Triangulated
Geodesic Dome, North Facade (永馨楼/和馨楼 towers, LED screen, glass canopy, through-portal),
5F Glazed Stair Connectors, 6 Open-Corridor Wings (Huixin, Zhixin, Hexin, Yongxin, detached
Zhili & Zhixing), 2x8 Rooftop Pergolas + Parapet Spines, Telecom Tower & Wooded Grove."""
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
    """Build Dexin 6F semicircular radial arched window embedded inside a continuous
    dark-mullion glass curtain-wall bay (glass continuing above arch shoulders, gate.jpg / corridor.jpg)."""
    bm = bmesh.new()
    n_seg = 18
    sign = -1.0 if facing == "SOUTH" else (1.0 if facing == "NORTH" else (-1.0 if facing == "WEST" else 1.0))

    # Semicircular glass & dark backing inside the arch
    def _pt(u: float, v_z: float, off: float) -> tuple[float, float, float]:
        if facing in ("SOUTH", "NORTH"):
            return (cx + u, y_face + sign * off, v_z)
        return (y_face + sign * off, cx + u, v_z)

    for off, mat_i, rad_s in ((0.02, 2, radius - 0.04), (0.06, 1, radius - 0.08)):
        ring = [bm.verts.new(_pt(math.cos(math.pi * i / n_seg) * rad_s, z_base + math.sin(math.pi * i / n_seg) * rad_s, off)) for i in range(n_seg + 1)]
        f = bm.faces.new(ring)
        f.material_index = mat_i
        bmesh.ops.triangulate(bm, faces=[f])

    # Semicircular arch ring & concentric inner ring + radial mullions (strictly radial, max_r <= radius + 0.10)
    for rad_ring, thick in ((radius, 0.14), (radius * 0.56, 0.07)):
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

    if facing in ("SOUTH", "NORTH"):
        for i in range(1, 6):
            ang = math.pi * i / 6.0
            um = math.cos(ang) * radius * 0.5
            zm = z_base + math.sin(ang) * radius * 0.5
            ac._add_bm_box(bm, (cx + um, y_face + sign * 0.085, zm), (radius, 0.10, 0.06), 0, rot_euler=(0.0, -ang, 0.0))
    else:
        for i in range(1, 6):
            ang = math.pi * i / 6.0
            um = math.cos(ang) * radius * 0.5
            zm = z_base + math.sin(ang) * radius * 0.5
            ac._add_bm_box(bm, (y_face + sign * 0.085, cx + um, zm), (0.10, radius, 0.06), 0, rot_euler=(ang, 0.0, 0.0))

    return ac.finalize_bmesh(name, bm, [mats["Mat_Window_Frame_Dark"], mats["Mat_Glass_Teal"], mats["Mat_Interior_Dark"]], col)


def _build_observatory_dome(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    radius: float,
    mats: dict,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build Dexin Building's opaque matte off-white triangulated geodesic observatory dome
    with true triangular facets and subtle dark recessed seam lines (drone #03/#20/#22)."""
    bm = bmesh.new()
    # Generate a subdivided icosphere hemisphere for authentic triangulated geodesic facets
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=3, radius=radius)
    # Keep upper hemisphere faces (center z >= -0.05) and clamp rim vertices to z=0
    tri_list = []
    for f in tmp.faces:
        cz = sum(v.co.z for v in f.verts) / len(f.verts)
        if cz >= -0.05:
            pts = []
            for v in f.verts:
                p = v.co.copy()
                if p.z < 0.0:
                    p.z = 0.0
                    ln = math.hypot(p.x, p.y)
                    if ln > 1e-6:
                        p.x = p.x / ln * radius
                        p.y = p.y / ln * radius
                pts.append(p)
            tri_list.append(pts)
    tmp.free()

    # Inner dark seam shell (98.4% radius) + inset matte white triangular geodesic panels
    for pts in tri_list:
        c = (pts[0] + pts[1] + pts[2]) / 3.0
        # Backing triangle for recessed seam lines
        vs_in = [bm.verts.new((cx + p.x * 0.984, cy + p.y * 0.984, z_base + p.z * 0.984)) for p in pts]
        fi = bm.faces.new(vs_in)
        fi.material_index = 1
        # Slightly inset outer matte white triangular panel
        vs_out = []
        for p in pts:
            q = c + (p - c) * 0.945
            vs_out.append(bm.verts.new((cx + q.x, cy + q.y, z_base + q.z)))
        fo = bm.faces.new(vs_out)
        fo.material_index = 0

    return ac.finalize_bmesh(name, bm, [mats["Mat_Dome_Metal"], mats["Mat_Window_Frame_Dark"]], col, smooth=False)


def _build_dexin_hub(mats: dict, col: bpy.types.Collection) -> None:
    """Build Central Hub Dexin Building (德馨楼): 6F main + full-width 7F setback attic +
    NW roof elevator penthouse + brick drum + white geodesic dome + detailed North facade
    (永馨楼/和馨楼 towers, LED screen, glass canopy, through-portal, drone #03/#20/#22)."""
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
        mats["Mat_Roof_Tar"],           # 7
        mats["Mat_Granite_Beige"],      # 8
        mats["Mat_LED_Screen"],         # 9
        mats["Mat_Stainless_Steel"],    # 10
    ]
    bm = bmesh.new()

    # South granite entry steps + plinth
    ac._add_bm_box(bm, (cx, y0 - 1.2, 0.16), (16.5, 2.4, 0.32), 8)
    ac._add_bm_box(bm, (cx, y0 - 0.7, 0.42), (15.0, 1.4, 0.24), 8)
    ac._add_bm_box(bm, (cx, cy, 0.32), (w + 0.16, d + 0.16, 0.64), 1)

    # 1F Recessed Lobby Portico (South) + Wide Central Avenue Through-Portal (North, drone #20)
    ac._add_bm_box(bm, (cx, cy + 0.4, 0.64 + (fh - 0.64) * 0.5), (w, d - 4.4, fh - 0.64), 0)
    ac._add_framed_window(bm, (cx, y0 + 2.55, 2.05), 14.5, 3.1, "SOUTH", 3, 4, 5, cols=6, rows=2)
    for px in (-11.5, -5.0, 5.0, 11.5):
        ac._add_bm_box(bm, (px, y0 + 0.55, fh * 0.5), (1.85, 1.15, fh), 0)
    ac._add_bm_box(bm, (cx, y0 + 0.30, fh + 0.02), (w + 0.35, 1.35, 0.72), 2)

    # North 1F through-portal recess + cantilevered glass entrance canopy (drone #20)
    ac._add_bm_box(bm, (cx, y1 - 0.9, 2.1), (10.8, 1.9, 3.5), 5)  # deep shaded portal opening
    ac._add_framed_window(bm, (cx, y1 - 1.65, 2.05), 9.6, 3.1, "NORTH", 3, 4, 5, cols=4, rows=2)
    # Cantilevered glass entrance canopy projecting north over the central avenue portal
    ac._add_bm_box(bm, (cx, y1 + 2.1, fh + 0.18), (11.2, 4.2, 0.12), 4)
    ac._add_bm_box(bm, (cx, y1 + 2.1, fh + 0.12), (11.4, 4.35, 0.08), 10)
    for tx in (-4.5, -1.5, 1.5, 4.5):
        ac._add_bm_box(bm, (tx, y1 + 1.9, fh + 0.95), (0.06, 3.6, 0.06), 10, rot_euler=(math.radians(24), 0, 0))

    # 2F–6F Main 6-Story Red-Brick Volume
    upper_h = h6 - fh
    ac._add_bm_box(bm, (cx, cy, fh + upper_h * 0.5), (w, d, upper_h), 0)

    # North flanking tall solid-brick buttress towers carrying 永馨楼 (East) & 和馨楼 (West) (Photo 1 / drone #20)
    for bx_t, pipe_x in ((-11.2, -8.78), (11.2, 8.78)):
        ac._add_bm_box(bm, (bx_t, y1 + 1.25, h6 * 0.5 + 0.55), (4.6, 2.5, h6 + 1.1), 0)
        ac._add_bm_box(bm, (bx_t, y1 + 1.25, h6 + 1.18), (4.85, 2.75, 0.16), 6)
        # White vertical rainwater downpipes along inner corners of North flanking towers (Photo 1)
        ac._add_bm_cyl(bm, (pipe_x, y1 + 2.42, h6 * 0.5), 0.075, 0.075, h6 - 0.4, segments=8, mat_idx=6)

    # 2F Wide Teal Grid Curtain Wall (South)
    ac._add_framed_window(bm, (cx, y0 - 0.04, fh * 1.54), 18.8, 2.75, "SOUTH", 3, 4, 5, cols=8, rows=2)
    for sx in (-11.4, 11.4):
        ac._add_framed_window(bm, (sx, y0 - 0.04, fh * 1.54), 2.5, 2.4, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # 3F–5F South Central Curtain Strip + Flanking Windows
    for fl in (2, 3, 4):
        zm = (fl + 0.54) * fh
        ac._add_framed_window(bm, (cx, y0 - 0.04, zm), 6.2, 3.15, "SOUTH", 3, 4, 5, cols=4, rows=2)
        for sx in (-5.1, 5.1):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 1.35, 2.95, "SOUTH", 3, 4, 5, cols=1, rows=2)
        for sx in (-8.4, 8.4):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 2.5, 2.45, "SOUTH", 3, 4, 5, cols=2, rows=2)
        for sx in (-11.7, 11.7):
            ac._add_framed_window(bm, (sx, y0 - 0.04, zm), 2.2, 2.35, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # 6F South Continuous Dark-Mullion Glass Curtain-Wall Bay behind central arch + flanking windows (gate.jpg / corridor.jpg)
    z6 = 5.54 * fh
    ac._add_framed_window(bm, (cx, y0 - 0.03, 5.08 * fh + 1.80), 6.45, 3.60, "SOUTH", 3, 4, 5, cols=4, rows=2)
    ac._add_framed_window(bm, (cx, y1 + 0.03, 5.08 * fh + 1.80), 6.45, 3.60, "NORTH", 3, 4, 5, cols=4, rows=2)
    for sx in (-5.6, 5.6):
        ac._add_framed_window(bm, (sx, y0 - 0.04, z6), 1.45, 2.75, "SOUTH", 3, 4, 5, cols=1, rows=2)
    for sx in (-9.6, 9.6):
        ac._add_framed_window(bm, (sx, y0 - 0.04, z6), 2.8, 2.45, "SOUTH", 3, 4, 5, cols=2, rows=2)

    # North Facade (2F–6F): Large black LED display screen with crisp white/silver outer border (Photo 1)
    ac._add_bm_box(bm, (cx, y1 + 0.20, fh * 1.78), (8.2, 0.22, 3.05), 9)   # Black LED display screen
    ac._add_bm_box(bm, (cx, y1 + 0.14, fh * 1.78), (9.0, 0.24, 3.65), 6)   # Crisp white/silver aluminum outer frame
    # Top attic clerestory strip (4 horizontal dark transom windows under North parapet, Photo 1)
    for cx_w in (-6.6, -2.2, 2.2, 6.6):
        ac._add_framed_window(bm, (cx_w, y1 + 0.04, h6 + 0.62), 2.8, 0.72, "NORTH", 3, 4, 5, cols=2, rows=1)
    for fl in (2, 3, 4):
        zm = (fl + 0.54) * fh
        ac._add_framed_window(bm, (cx, y1 + 0.04, zm), 6.2, 3.15, "NORTH", 3, 4, 5, cols=4, rows=2)
        for sx in (-5.8, 5.8):
            ac._add_framed_window(bm, (sx, y1 + 0.04, zm), 2.4, 2.35, "NORTH", 3, 4, 5, cols=2, rows=2)
    for sx in (-5.8, 5.8):
        ac._add_framed_window(bm, (sx, y1 + 0.04, z6), 2.4, 2.35, "NORTH", 3, 4, 5, cols=2, rows=2)

    # 6F Dark tar roof deck + parapet + wider 7F setback attic (drone #03/#20/#22)
    ac._add_bm_box(bm, (cx, cy, h6 + 0.12), (w - 0.4, d - 0.4, 0.24), 7)
    ac._add_bm_box(bm, (cx, y0 + 0.25, h6 + 0.65), (w + 0.12, 0.50, 1.30), 0)
    ac._add_bm_box(bm, (cx, y0 + 0.25, h6 + 1.35), (w + 0.24, 0.62, 0.14), 6)

    p7_h = 3.8
    p7_w = w - 1.6  # full-width setback attic per drone #03/#20
    p7_d = d - 4.4
    ac._add_bm_box(bm, (cx, cy + 1.2, h6 + p7_h * 0.5), (p7_w, p7_d, p7_h), 0)
    ac._add_bm_box(bm, (cx, cy + 1.2, h6 + p7_h + 0.08), (p7_w - 0.3, p7_d - 0.3, 0.16), 7)
    ac._add_bm_box(bm, (cx, cy + 1.2 - p7_d * 0.5 + 0.20, h6 + p7_h + 0.32), (p7_w, 0.40, 0.55), 0)
    # Paired dark 7F attic windows on left & right of dome drum (South & North)
    for sx in (-9.6, -6.8, 6.8, 9.6):
        ac._add_framed_window(bm, (sx, cy + 1.2 - p7_d * 0.5 - 0.02, h6 + p7_h * 0.52), 1.85, 1.75, "SOUTH", 3, 4, 5, cols=2, rows=2)
        ac._add_framed_window(bm, (sx, cy + 1.2 + p7_d * 0.5 + 0.02, h6 + p7_h * 0.52), 1.85, 1.75, "NORTH", 3, 4, 5, cols=2, rows=2)

    # Raised NW elevator/stair roof penthouse behind dome (drone #22)
    ac._add_bm_box(bm, (cx - 8.2, cy + 7.2, h6 + p7_h + 1.35), (5.2, 4.6, 2.7), 0)
    ac._add_bm_box(bm, (cx - 8.2, cy + 7.2, h6 + p7_h + 2.75), (5.4, 4.8, 0.14), 7)

    # Wider, shorter cylindrical red-brick observatory drum + stone coping ring (gate.jpg / drone #03)
    dome_cy = y0 + 10.5
    drum_r = mc["dome_radius"] + 0.52
    drum_z0 = h6 + p7_h
    drum_h = 2.45
    ac._add_bm_cyl(bm, (cx, dome_cy, drum_z0 + drum_h * 0.5), drum_r, drum_r, drum_h, segments=32, mat_idx=0)
    ac._add_bm_cyl(bm, (cx, dome_cy, drum_z0 + drum_h + 0.16), drum_r + 0.22, drum_r + 0.22, 0.32, segments=32, mat_idx=6)

    ac.finalize_bmesh("Dexin_Main", bm, mat_list, col)

    # South & North 6F Semicircular Arched Windows
    _build_arch_window("Dexin_ArchWindow", cx=cx, y_face=y0 - 0.06, z_base=5.08 * fh, radius=3.05, facing="SOUTH", mats=mats, col=col)
    _build_arch_window("Dexin_North_ArchWindow", cx=cx, y_face=y1 + 0.06, z_base=5.08 * fh, radius=3.05, facing="NORTH", mats=mats, col=col)

    # Opaque Matte-White Triangulated Geodesic Observatory Dome (apex ~35.2 m, diameter ~8.6 m)
    _build_observatory_dome("Dexin_Dome", cx=cx, cy=dome_cy, z_base=drum_z0 + drum_h + 0.30, radius=mc["dome_radius"], mats=mats, col=col)

    # Raised 3D Metallic Gold Signage on Dexin South & North Facades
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
    # North facade flanking tower gold plaques: 和馨楼 (West) & 永馨楼 (East) (drone #20)
    ac.create_3d_text(
        "Dexin_North_Plaque_Hexin",
        config.BUILDING_NAMES["w2"],
        "plaque",
        size=1.85,
        extrude=0.09,
        location=(-11.2, y1 + 2.58, h6 * 0.62),
        rotation_deg=(90.0, 0.0, 180.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
        vertical=True,
    )
    ac.create_3d_text(
        "Dexin_North_Plaque_Yongxin",
        config.BUILDING_NAMES["e2"],
        "plaque",
        size=1.85,
        extrude=0.09,
        location=(11.2, y1 + 2.58, h6 * 0.62),
        rotation_deg=(90.0, 0.0, 180.0),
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

    ac._add_bm_box(bm, (cx, cy, total_h * 0.5), (w - 0.5, d - 0.7, total_h - 0.4), 3)
    for fl in range(floors):
        zf = fl * floor_h
        ac._add_bm_box(bm, (cx, y_min + 0.12, zf + 0.18), (w, 0.32, 0.36), 0)
        ac._add_bm_box(bm, (cx, y_max - 0.12, zf + 0.18), (w, 0.32, 0.36), 0)
        ac._add_framed_window(bm, (cx, y_min - 0.02, zf + floor_h * 0.55), w - 0.25, floor_h - 0.42, "SOUTH", 1, 2, 3, cols=3, rows=2)
        ac._add_framed_window(bm, (cx, y_max + 0.02, zf + floor_h * 0.55), w - 0.25, floor_h - 0.42, "NORTH", 1, 2, 3, cols=3, rows=2)
    ac._add_bm_box(bm, (cx, cy, total_h + 0.20), (w + 0.1, d + 0.1, 0.40), 4)
    return ac.finalize_bmesh(
        name,
        bm,
        [mats["Mat_RedBrick_Tile"], mats["Mat_Window_Frame"], mats["Mat_Glass_Teal"], mats["Mat_Interior_Dark"], mats["Mat_Roof_Tar"]],
        col,
    )


def _build_rooftop_pergola(
    name: str,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    z_roof: float,
    spine_x_end: float,
    mats: dict,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build the 2x8 open-bay rusted terracotta-brown steel-frame grid pergola over the inner half
    of Huixin/Zhixin roofs + long narrow horizontal louvered parapet spine to outer tower (drone #23)."""
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    h = 2.05
    n_x = 8
    n_y = 2

    # Sturdy flat columns + 2x8 open rectangular bay white/light-grey trellis grid (aerial-gate.jpg)
    for ix in range(n_x + 1):
        px = x_min + w * (ix / n_x)
        if ix % 2 == 0 or ix == n_x:
            for py in (y_min, cy, y_max):
                ac._add_bm_box(bm, (px, py, z_roof + h * 0.5), (0.28, 0.28, h), 0)
        ac._add_bm_box(bm, (px, cy, z_roof + h), (0.26, d + 0.6, 0.34), 0)

    for iy in range(n_y + 1):
        py = y_min + d * (iy / n_y)
        ac._add_bm_box(bm, (cx, py, z_roof + h + 0.08), (w + 0.6, 0.28, 0.34), 0)

    # Long narrow horizontal louvered/ribbed parapet spine running from pergola to outer stair tower (drone #23)
    sp_x0 = min(x_min if spine_x_end < x_min else x_max, spine_x_end)
    sp_x1 = max(x_min if spine_x_end < x_min else x_max, spine_x_end)
    sp_w = sp_x1 - sp_x0
    if sp_w > 2.0:
        sp_cx = 0.5 * (sp_x0 + sp_x1)
        ac._add_bm_box(bm, (sp_cx, cy, z_roof + 1.05), (sp_w, 1.35, 0.22), 0)
        ac._add_bm_box(bm, (sp_cx, cy - 0.55, z_roof + 0.55), (sp_w, 0.16, 1.05), 0)
        ac._add_bm_box(bm, (sp_cx, cy + 0.55, z_roof + 0.55), (sp_w, 0.16, 1.05), 0)
        n_ribs = int(sp_w / 1.4)
        for r in range(n_ribs + 1):
            rx = sp_x0 + sp_w * (r / max(1, n_ribs))
            ac._add_bm_box(bm, (rx, cy, z_roof + 1.16), (0.14, 1.45, 0.16), 0)

    return ac.finalize_bmesh(name, bm, [mats["Mat_Plaster_White"]], col)


def _build_ns_return_corridor(
    name: str, x_min: float, x_max: float, y_min: float, y_max: float, floors: int, floor_h: float, mats: dict, col: bpy.types.Collection
) -> bpy.types.Object:
    """Build a 5-story N-S open-corridor connecting wing closing the front-middle courtyard (drone #03/#29/#33)."""
    bm = bmesh.new()
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    w = x_max - x_min
    d = y_max - y_min
    n_bays = max(4, int(round(d / 4.8)))
    bay_d = d / n_bays

    for fl in range(floors):
        zf = fl * floor_h
        ac._add_bm_box(bm, (cx, cy, zf + 0.14), (w, d, 0.28), 1)
        for sx in (x_min + 0.22, x_max - 0.22):
            ac._add_bm_box(bm, (sx, cy, zf + floor_h - 0.34), (0.44, d, 0.68), 0)
            if fl >= 1:
                ac._add_bm_box(bm, (sx, cy, zf + 0.34), (0.28, d, 0.36), 0)
                for rz in (0.62, 0.80, 0.98, 1.14):
                    ac._add_bm_box(bm, (sx, cy, zf + rz), (0.055, d, 0.055), 3)
            for b in range(n_bays + 1):
                py = y_min + b * bay_d
                ac._add_bm_box(bm, (sx, py, zf + floor_h * 0.5), (0.50, 0.50, floor_h), 0)

    top_z = floors * floor_h
    ac._add_bm_box(bm, (cx, cy, top_z + 0.15), (w + 0.1, d, 0.30), 4)
    for sx in (x_min + 0.20, x_max - 0.20):
        ac._add_bm_box(bm, (sx, cy, top_z + 0.65), (0.40, d, 1.05), 0)
        ac._add_bm_box(bm, (sx, cy, top_z + 1.22), (0.50, d, 0.12), 2)

    return ac.finalize_bmesh(
        name,
        bm,
        [mats["Mat_RedBrick_Tile"], mats["Mat_Plaster_White"], mats["Mat_Concrete_Light"], mats["Mat_Stainless_Steel"], mats["Mat_Roof_Tar"]],
        col,
    )


def _build_telecom_tower(name: str, cx: float, cy: float, mats: dict, col: bpy.types.Collection) -> bpy.types.Object:
    """Build tall lattice steel telecom antenna tower beside NE corner of Zhixing Building (drone #12/#13/#30)."""
    bm = bmesh.new()
    h = 34.0
    n_tiers = 8
    r_bot, r_top = 1.8, 0.45
    # 4 tapered steel corner legs + horizontal/diagonal bracing
    for t in range(n_tiers):
        z0 = h * (t / n_tiers)
        z1 = h * ((t + 1) / n_tiers)
        zm = 0.5 * (z0 + z1)
        r0 = r_bot + (r_top - r_bot) * (t / n_tiers)
        r1 = r_bot + (r_top - r_bot) * ((t + 1) / n_tiers)
        rm = 0.5 * (r0 + r1)
        th = z1 - z0
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                ac._add_bm_box(bm, (cx + sx * rm, cy + sy * rm, zm), (0.14, 0.14, th + 0.08), 0)
        # Horizontal frame collar
        ac._add_bm_box(bm, (cx, cy - r1, z1), (2 * r1, 0.10, 0.10), 0)
        ac._add_bm_box(bm, (cx, cy + r1, z1), (2 * r1, 0.10, 0.10), 0)
        ac._add_bm_box(bm, (cx - r1, cy, z1), (0.10, 2 * r1, 0.10), 0)
        ac._add_bm_box(bm, (cx + r1, cy, z1), (0.10, 2 * r1, 0.10), 0)
    # Antenna platform + cellular panel antennas + lightning spire
    ac._add_bm_cyl(bm, (cx, cy, h + 0.3), 1.05, 1.05, 0.25, segments=8, mat_idx=0)
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        ac._add_bm_box(bm, (cx + math.cos(ang) * 0.95, cy + math.sin(ang) * 0.95, h + 1.4), (0.22, 0.35, 1.8), 1, rot_euler=(0, 0, ang))
    ac._add_bm_cyl(bm, (cx, cy, h + 3.2), 0.06, 0.02, 5.2, segments=8, mat_idx=0)
    return ac.finalize_bmesh(name, bm, [mats["Mat_Stainless_Steel"], mats["Mat_White_Sign"]], col)


def build_zone_main_complex(mats: dict, trees: dict) -> bpy.types.Collection:
    """Build Zone 2: Dexin Hub + Matte-White Dome + North Facade, Glazed Stair Links,
    Connected Row 1-2 Courtyard Wings (Huixin/Zhixin/Hexin/Yongxin), and Detached Freestanding
    Row 3 Wings (Zhili & Zhixing) flanking Central N-S Avenue."""
    col = ac.get_or_create_collection("Z2_Main_Complex")
    mc = config.ZONES["main_complex"]
    wf = mc["wing_floors"]
    wfh = mc["wing_floor_h"]
    wing_top = wf * wfh

    # 1. Central Hub Dexin Building + Observatory Dome + North Facade
    _build_dexin_hub(mats, col)

    # 2. Flanking 5F Full-Height Glazed Stair Connectors (linking Dexin to Row 2 / Return Wing corners)
    _build_glass_connector("Dexin_GlassLink_West", -19.0, -13.5, 90.0, 114.0, wf, wfh, mats, col)
    _build_glass_connector("Dexin_GlassLink_East", 13.5, 19.0, 90.0, 114.0, wf, wfh, mats, col)

    # 3. Row 1 Front Wings: 慧馨楼 (W) & 智馨楼 (E) + Stair Pavilions + 2x8 Pergolas + Parapet Spines
    wx0, wy0, wx1, wy1 = mc["w1"]
    ac.build_open_corridor_wing("Wing_W1_Huixin", wx0 + 8.0, wy0, wx1, wy1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_W1_Huixin", wx0 + 4.0, 0.5 * (wy0 + wy1), 8.2, (wy1 - wy0) + 0.8,
        wf + 1, wfh, mats, col, front_facing="SOUTH", plaque_text=config.BUILDING_NAMES["w1"], plaque_side="RIGHT", skip_side="EAST",
    )
    _build_rooftop_pergola("Huixin_Pergola", -41.5, wy0 + 1.8, -19.8, wy1 - 1.8, wing_top + 0.20, wx0 + 8.5, mats, col)

    ex0, ey0, ex1, ey1 = mc["e1"]
    ac.build_open_corridor_wing("Wing_E1_Zhixin", ex0, ey0, ex1 - 8.0, ey1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_E1_Zhixin", ex1 - 4.0, 0.5 * (ey0 + ey1), 8.2, (ey1 - ey0) + 0.8,
        wf + 1, wfh, mats, col, front_facing="SOUTH", plaque_text=config.BUILDING_NAMES["e1"], plaque_side="LEFT", skip_side="WEST",
    )
    # Additional inner plaza-facing gold 智馨楼 plaque on west end gable of Front-East wing (drone #00/#03/#22)
    ac.create_3d_text(
        "Wing_E1_Inner_Plaque_Zhixin",
        config.BUILDING_NAMES["e1"],
        "plaque",
        size=1.85,
        extrude=0.09,
        location=(ex0 - 0.16, ey0 + 5.8, wing_top * 0.62),
        rotation_deg=(90.0, 0.0, -90.0),
        mat=mats["Mat_Gold_Sign"],
        col=col,
        vertical=True,
    )
    _build_rooftop_pergola("Zhixin_Pergola", 19.8, ey0 + 1.8, 41.5, ey1 - 1.8, wing_top + 0.20, ex1 - 8.5, mats, col)

    # 5-story N-S open-corridor inner return wings closing Flag Plaza & Row 1-Row 2 courtyards (drone #03/#29/#33)
    _build_ns_return_corridor("Return_Corridor_W1_W2", -25.0, -19.0, wy1, mc["w2"][1], wf, wfh, mats, col)
    _build_ns_return_corridor("Return_Corridor_E1_E2", 19.0, 25.0, ey1, mc["e2"][1], wf, wfh, mats, col)

    # 4. Row 2 Middle Wings: 和馨楼 (W) & 永馨楼 (E) (verified from drone gold plaques)
    for wname, tname, key, side in (
        ("Wing_W2_Hexin", "Tower_W2_Hexin", "w2", "WEST"),
        ("Wing_E2_Yongxin", "Tower_E2_Yongxin", "e2", "EAST"),
    ):
        bx0, by0, bx1, by1 = mc[key]
        if side == "WEST":
            ac.build_open_corridor_wing(wname, bx0 + 8.0, by0, bx1, by1, wf, wfh, mats, col, "SOUTH", num_bays=7)
            ac.build_stair_tower(
                tname, bx0 + 4.0, 0.5 * (by0 + by1), 8.2, (by1 - by0) + 0.8,
                wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES[key], "RIGHT", skip_side="EAST",
            )
        else:
            ac.build_open_corridor_wing(wname, bx0, by0, bx1 - 8.0, by1, wf, wfh, mats, col, "SOUTH", num_bays=7)
            ac.build_stair_tower(
                tname, bx1 - 4.0, 0.5 * (by0 + by1), 8.2, (by1 - by0) + 0.8,
                wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES[key], "LEFT", skip_side="WEST",
            )

    # 5. Row 3 Rear Wings: FREESTANDING DETACHED 知理楼 (W) & 知行楼 (E) (drone #12/#13/#20/#30)
    # Central N-S Avenue runs cleanly between them straight into Dexin's North portal (NO bridges!)
    w3x0, w3y0, w3x1, w3y1 = mc["w3"]
    ac.build_open_corridor_wing("Wing_W3_Zhili", w3x0 + 8.0, w3y0, w3x1, w3y1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_W3_Zhili", w3x0 + 4.0, 0.5 * (w3y0 + w3y1), 8.2, (w3y1 - w3y0) + 0.8,
        wf + 1, wfh, mats, col, "WEST", config.BUILDING_NAMES["w3"], "RIGHT", skip_side="EAST",
    )

    e3x0, e3y0, e3x1, e3y1 = mc["e3"]
    ac.build_open_corridor_wing("Wing_E3_Zhixing", e3x0, e3y0, e3x1 - 8.0, e3y1, wf, wfh, mats, col, "SOUTH", num_bays=7)
    ac.build_stair_tower(
        "Tower_E3_Zhixing", e3x1 - 4.0, 0.5 * (e3y0 + e3y1), 8.2, (e3y1 - e3y0) + 0.8,
        wf + 1, wfh, mats, col, "SOUTH", config.BUILDING_NAMES["e3"], "RIGHT", skip_side="WEST",
    )

    # Tall lattice steel telecom antenna tower beside NE corner of Zhixing Building (drone #12/#13/#30)
    _build_telecom_tower("Zhixing_Telecom_Tower", e3x1 + 1.5, e3y1 + 2.8, mats, col)

    # 5b. Photo-referenced Ground-Floor Details (Photos 1, 7, 9):
    # - 慧馨楼 & 智馨楼 1F white motto walls + freestanding yellow-backed covered bulletin boards
    # - 知行楼 & 知理楼 inner-corner glass bulletin showcases + spherical stone bollards facing Central Avenue
    bm_det = bmesh.new()
    # Yellow-backed covered bulletin boards in front of 慧馨楼 (W1) & 智馨楼 (E1) (Photos 7 & 9)
    for bbx, bby in ((-66.0, 60.5), (66.0, 60.5)):
        for px in (-1.65, 1.65):
            ac._add_bm_box(bm_det, (bbx + px, bby, 1.25), (0.09, 0.09, 2.50), 0)
        ac._add_bm_box(bm_det, (bbx, bby, 2.52), (3.85, 0.82, 0.10), 0, rot_euler=(0.08, 0.0, 0.0))
        ac._add_bm_box(bm_det, (bbx, bby, 1.48), (3.20, 0.12, 1.38), 0)
        ac._add_bm_box(bm_det, (bbx, bby - 0.05, 1.48), (3.04, 0.04, 1.22), 1)
        ac._add_bm_box(bm_det, (bbx, bby + 0.05, 1.48), (3.04, 0.04, 1.22), 1)
    # 慧馨楼 & 智馨楼 1F ground-floor white motto accent wall panels + red banner (Photos 7 & 9)
    ac._add_bm_box(bm_det, (-61.0, 66.5, 1.85), (5.8, 0.12, 2.8), 2)
    ac._add_bm_box(bm_det, (61.0, 66.5, 1.85), (5.8, 0.12, 2.8), 2)
    ac._add_bm_box(bm_det, (61.0, 66.40, 1.95), (5.2, 0.04, 0.72), 3)  # red motto banner on 智馨楼 1F
    # 知行楼 & 知理楼 inner-corner ground-floor bulletin showcases + spherical stone bollards (Photo 1)
    for sx_sign, gx_in in ((-1.0, w3x1), (1.0, e3x0)):
        ac._add_bm_box(bm_det, (gx_in + sx_sign * 0.18, w3y1 - 2.4, 1.55), (0.24, 3.8, 2.4), 0)
        ac._add_bm_box(bm_det, (gx_in + sx_sign * 0.31, w3y1 - 2.4, 1.55), (0.04, 3.5, 2.1), 1)
        for by_sp in (w3y1 - 0.4, w3y1 - 1.3, w3y1 - 2.2):
            ac._add_bm_ico(bm_det, (gx_in + sx_sign * 0.85, by_sp, 0.28), (0.28, 0.28, 0.28), subdivisions=2, mat_idx=4)
    ac.finalize_bmesh(
        "MainComplex_GroundDetails",
        bm_det,
        [
            mats["Mat_Window_Frame_Dark"], mats["Mat_Bulletin_Yellow"],
            mats["Mat_Plaster_White"], mats["Mat_Bulletin_Red"], mats["Mat_Concrete_Light"],
        ],
        col,
    )
    # 慧馨楼 1F school motto text (Photo 7)
    ac.create_3d_text(
        "Huixin_Motto_Text",
        "诚信和谐  勤奋创新",
        "slogan",
        size=0.44,
        extrude=0.02,
        location=(-61.0, 66.40, 2.05),
        rotation_deg=(90.0, 0.0, 0.0),
        mat=mats["Mat_Lintel_Dark"],
        col=col,
    )
    # Tall Deodar cedars flanking outer corners of 慧馨楼 & 智馨楼 (Photos 7 & 9)
    for idx_c, (cx_c, cy_c) in enumerate(((-77.5, 62.5), (-76.0, 68.0), (77.5, 62.5), (76.0, 68.0)), 1):
        ac.place_instance(trees["cedar"], f"Tree_WingCedar_{idx_c:02d}", (cx_c, cy_c, config.ELEV["lawn"]), col, scale=(1.12, 1.12, 1.18))

    # 6. Inner Courtyard Lawns & Walkways (between Row 1-2 and Row 2-3)
    bm_c = bmesh.new()
    z_l = config.ELEV["lawn"]
    for cx0, cx1, cy0, cy1 in (
        (-70.0, -27.0, 82.5, 103.5), (27.0, 70.0, 82.5, 103.5),
        (-70.0, -18.0, 122.5, 143.5), (18.0, 70.0, 122.5, 143.5),
    ):
        ac._add_bm_box(bm_c, (0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1), z_l - 0.05), (cx1 - cx0, cy1 - cy0, 0.10), 0)
        ac._add_bm_box(bm_c, (0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1), config.ELEV["plaza"] - 0.02), (cx1 - cx0, 2.4, 0.04), 1)
    ac.finalize_bmesh("Courtyard_Lawns_Z2", bm_c, [mats["Mat_Lawn_Grass"], mats["Mat_Concrete_Light"]], col)

    # 7. Landscaped Wooded Pocket Grove between Zhili & Terraced Shop Hall (drone #05/#12/#30)
    # Framed by raised granite curb, north forecourt paving, meandering stone footpath, benches & garden lamps
    bm_g = bmesh.new()
    gx0, gx1, gy0, gy1 = -75.5, -14.5, 164.0, 205.5
    gcx, gcy = 0.5 * (gx0 + gx1), 0.5 * (gy0 + gy1)
    gw, gd = gx1 - gx0, gy1 - gy0
    # Grove lawn bed (mat 0) + raised north concrete forecourt in front of Shop Hall V-stairs (mat 1, +1.5cm above road to avoid coplanar z-fighting)
    ac._add_bm_box(bm_g, (gcx, gcy, z_l - 0.05), (gw, gd, 0.10), 0)
    ac._add_bm_box(bm_g, (gcx, 209.25, config.ELEV["plaza"] + 0.015), (gw + 4.0, 7.6, 0.04), 1)
    # Raised beige-granite perimeter curb framing the wooded garden (mat 2)
    curb_h, curb_w = 0.18, 0.24
    for px, py, sx, sy in (
        (gcx, gy1, gw, curb_w),
        (gcx, gy0, gw, curb_w),
        (gx0, gcy, curb_w, gd),
        (gx1, gcy, curb_w, gd),
    ):
        ac._add_bm_box(bm_g, (px, py, z_l + curb_h * 0.5), (sx, sy, curb_h), 2)
    # Meandering natural stone-slab garden footpath winding gently through the grove
    path_pts = [
        (-15.5, 184.0), (-22.0, 186.5), (-30.0, 189.0), (-39.0, 188.5),
        (-48.0, 185.0), (-57.0, 183.5), (-66.0, 186.0), (-74.0, 188.5),
    ]
    for i in range(len(path_pts) - 1):
        x0p, y0p = path_pts[i]
        x1p, y1p = path_pts[i + 1]
        steps = 5
        for s in range(steps):
            u = (s + 0.5) / steps
            sx_p = x0p + (x1p - x0p) * u
            sy_p = y0p + (y1p - y0p) * u
            ang = math.atan2(y1p - y0p, x1p - x0p)
            ac._add_bm_box(bm_g, (sx_p, sy_p, z_l + 0.025), (1.45, 1.95, 0.05), 2, rot_euler=(0.0, 0.0, ang))
    # Branch path north to Shop Hall V-stairs forecourt
    for sy_b in range(190, 206, 2):
        ac._add_bm_box(bm_g, (-38.5 + math.sin(sy_b * 0.25) * 0.8, float(sy_b), z_l + 0.025), (2.0, 1.55, 0.05), 2)
    # 3 Campus garden park benches tucked along the winding path (timber slats = mat 3, iron legs = mat 4)
    for bx, by, rot_b in ((-28.0, 191.2, 0.22), (-46.5, 182.6, -0.35), (-60.0, 186.2, 0.25)):
        ac._add_bm_box(bm_g, (bx, by, z_l + 0.44), (1.75, 0.48, 0.06), 3, rot_euler=(0.0, 0.0, rot_b))
        ac._add_bm_box(bm_g, (bx - math.sin(rot_b) * 0.22, by + math.cos(rot_b) * 0.22, z_l + 0.72), (1.75, 0.06, 0.36), 3, rot_euler=(0.15, 0.0, rot_b))
        for dl in (-0.65, 0.65):
            ac._add_bm_box(bm_g, (bx + math.cos(rot_b) * dl, by + math.sin(rot_b) * dl, z_l + 0.22), (0.08, 0.44, 0.44), 4, rot_euler=(0.0, 0.0, rot_b))
    # 3 Curved-arm campus garden lampposts along the north curb facing Shop Hall (drone #12)
    for lx in (-64.0, -45.0, -24.0):
        ac._add_bm_cyl(bm_g, (lx, gy1 - 0.55, z_l + 2.3), 0.075, 0.05, 4.6, segments=8, mat_idx=5)
        ac._add_bm_box(bm_g, (lx, gy1 + 0.10, z_l + 4.55), (0.08, 1.35, 0.07), 5)
        ac._add_bm_box(bm_g, (lx, gy1 + 0.72, z_l + 4.50), (0.28, 0.44, 0.10), 6)
    # Low trimmed boxwood hedge strips along north & east curbs (drone #05/#12)
    for hx0, hx1 in ((-73.0, -41.5), (-35.5, -16.5)):
        ac._add_bm_box(bm_g, (0.5 * (hx0 + hx1), gy1 - 0.85, z_l + 0.38), (hx1 - hx0, 0.85, 0.76), 7)
    for hy0, hy1 in ((166.5, 181.5), (186.5, 203.0)):
        ac._add_bm_box(bm_g, (gx1 - 0.85, 0.5 * (hy0 + hy1), z_l + 0.38), (0.85, hy1 - hy0, 0.76), 7)
    ac.finalize_bmesh(
        "Pocket_Grove_Landscape",
        bm_g,
        [
            mats["Mat_Lawn_Grass"], mats["Mat_Concrete_Light"], mats["Mat_Granite_Beige"],
            mats["Mat_Bark"], mats["Mat_Black_Iron"], mats["Mat_Plaster_White"],
            mats["Mat_Lamp_Globe"], mats["Mat_Foliage_Camphor"],
        ],
        col,
    )

    rng = random.Random(77)
    t_idx = 0
    tree_specs = [
        # Enclosed courtyards between Row 1 and Row 2
        (-60, 93, "camphor"), (-46, 91, "blossom"), (-34, 95, "camphor"), (-52, 97, "camphor"),
        (34, 95, "camphor"), (46, 91, "blossom"), (60, 93, "camphor"), (52, 97, "camphor"),
        # Courtyards between Row 2 and Row 3 (keep Cam_04 sightline to Zhixing tower clear)
        (-62, 134, "palm"), (-54, 132, "camphor"), (-42, 136, "blossom"), (-30, 132, "camphor"), (-21, 135, "camphor"),
        (21, 135, "camphor"), (32, 132, "camphor"), (40, 136, "blossom"), (46, 138, "camphor"), (71, 138, "palm"),
        # Natural multi-species woodland planting in Pocket Grove (drone #05/#12):
        # Prominent weeping willow at NE corner facing Central Avenue + dense west track screen + mixed grove
        (-19.0, 196.5, "willow"), (-20.5, 174.0, "camphor"), (-27.0, 169.5, "camphor"),
        (-28.5, 198.0, "camphor"), (-33.0, 177.5, "cedar"), (-36.0, 168.5, "camphor"),
        (-42.5, 196.0, "cedar"), (-44.0, 174.0, "camphor"), (-50.5, 194.5, "camphor"),
        (-52.5, 170.5, "cedar"), (-55.0, 199.0, "blossom"), (-60.5, 175.5, "camphor"),
        (-62.5, 195.0, "camphor"), (-69.5, 169.0, "camphor"), (-71.0, 178.5, "camphor"),
        (-70.5, 191.5, "camphor"), (-70.0, 200.5, "camphor"), (-24.0, 182.0, "blossom"),
        # Understory ornamental shrubs softening tree bases & grove edges
        (-17.5, 189.0, "shrub_round"), (-23.0, 201.5, "shrub_round"), (-32.0, 202.0, "shrub_round"),
        (-44.0, 202.0, "shrub_round"), (-53.0, 189.0, "shrub_round"), (-65.0, 201.5, "shrub_round"),
        (-41.0, 182.0, "shrub_round"), (-18.0, 168.5, "shrub_round"),
    ]

    for tx, ty, kind in tree_specs:
        t_idx += 1
        sc = rng.uniform(0.92, 1.24) if kind != "shrub_round" else rng.uniform(0.85, 1.25)
        ac.place_instance(trees[kind], f"Tree_Z2_{kind}_{t_idx:02d}", (float(tx), float(ty), z_l), col, scale=(sc, sc, sc), rot_z=rng.uniform(0, 6.28))

    return col
