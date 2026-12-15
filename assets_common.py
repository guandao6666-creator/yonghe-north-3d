"""Reusable bmesh architectural builders, 3D Chinese signage, and instanced
tree/prop prototypes for North Yonghe High School (Blender 5.3.1)."""
import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector
import config


def get_or_create_collection(
    name: str, parent: bpy.types.Collection | None = None
) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    target = parent if parent is not None else bpy.context.scene.collection
    target.children.link(col)
    return col


_UNIT_CUBE_VERTS = (
    (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
    (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5),
)
_UNIT_CUBE_FACES = (
    (0, 3, 2, 1), (4, 5, 6, 7),
    (0, 1, 5, 4), (2, 3, 7, 6),
    (1, 2, 6, 5), (3, 0, 4, 7),
)


def _add_bm_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
) -> None:
    sx, sy, sz = size
    if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
        return
    cx, cy, cz = center
    if rot_euler is None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        vs = (
            bm.verts.new((cx - hx, cy - hy, cz - hz)),
            bm.verts.new((cx + hx, cy - hy, cz - hz)),
            bm.verts.new((cx + hx, cy + hy, cz - hz)),
            bm.verts.new((cx - hx, cy + hy, cz - hz)),
            bm.verts.new((cx - hx, cy - hy, cz + hz)),
            bm.verts.new((cx + hx, cy - hy, cz + hz)),
            bm.verts.new((cx + hx, cy + hy, cz + hz)),
            bm.verts.new((cx - hx, cy + hy, cz + hz)),
        )
    else:
        m = (
            Matrix.Translation(center)
            @ Matrix.Rotation(rot_euler[2], 4, "Z")
            @ Matrix.Rotation(rot_euler[1], 4, "Y")
            @ Matrix.Rotation(rot_euler[0], 4, "X")
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        vs = tuple(bm.verts.new(m @ Vector(p)) for p in _UNIT_CUBE_VERTS)
    for fi in _UNIT_CUBE_FACES:
        f = bm.faces.new((vs[fi[0]], vs[fi[1]], vs[fi[2]], vs[fi[3]]))
        f.material_index = mat_idx


def _add_bm_cyl(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    r1: float,
    r2: float,
    height: float,
    segments: int = 12,
    mat_idx: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
) -> None:
    m = Matrix.Translation(center)
    if rot_euler is not None:
        m = m @ Matrix.Rotation(rot_euler[2], 4, "Z") @ Matrix.Rotation(rot_euler[1], 4, "Y") @ Matrix.Rotation(rot_euler[0], 4, "X")
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=height,
        matrix=m,
    )
    verts = ret["verts"]
    vset = set(verts)
    for f in {f for v in verts for f in v.link_faces}:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _add_bm_ico(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radius: float | tuple[float, float, float],
    subdivisions: int = 2,
    mat_idx: int = 0,
    jitter: float = 0.0,
    rng: random.Random | None = None,
) -> None:
    if isinstance(radius, (int, float)):
        rx = ry = rz = float(radius)
    else:
        rx, ry, rz = radius
    m = Matrix.Translation(center) @ Matrix.Diagonal((rx, ry, rz, 1.0))
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0, matrix=m)
    verts = ret["verts"]
    if jitter > 0.0 and rng is not None:
        cx, cy, cz = center
        for v in verts:
            d = Vector((v.co.x - cx, v.co.y - cy, v.co.z - cz))
            scale = 1.0 + rng.uniform(-jitter, jitter)
            v.co = Vector((cx, cy, cz)) + d * scale
    vset = set(verts)
    for f in {f for v in verts for f in v.link_faces}:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def finalize_bmesh(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list[bpy.types.Material],
    col: bpy.types.Collection,
    smooth: bool = False,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def create_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
) -> bpy.types.Object:
    bm = bmesh.new()
    _add_bm_box(bm, (0.0, 0.0, 0.0), size, mat_idx=0)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    obj = finalize_bmesh(name, bm, [mat], col)
    obj.location = center
    return obj


def create_cylinder(
    name: str,
    center: tuple[float, float, float],
    radius: float,
    height: float,
    segments: int,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    _add_bm_cyl(bm, (0.0, 0.0, 0.0), radius, radius, height, segments=segments, mat_idx=0)
    obj = finalize_bmesh(name, bm, [mat], col, smooth=True)
    obj.location = center
    return obj


def _load_font(font_key: str) -> bpy.types.VectorFont:
    return bpy.data.fonts.load(config.FONTS[font_key], check_existing=True)


def create_3d_text(
    name: str,
    text: str,
    font_key: str,
    size: float,
    extrude: float,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    vertical: bool = False,
    spacing: float = 1.05,
    align_x: str = "CENTER",
) -> bpy.types.Object:
    """Create a real 3D extruded Chinese text mesh from Windows TTF/TTC fonts."""
    curve = bpy.data.curves.new(name=f"{name}_curve", type="FONT")
    curve.font = _load_font(font_key)
    curve.body = "\n".join(list(text)) if vertical else text
    curve.size = size
    curve.extrude = extrude * 0.5
    curve.bevel_depth = min(extrude * 0.14, 0.012)
    curve.bevel_resolution = 2
    curve.align_x = align_x
    curve.align_y = "CENTER"
    curve.space_character = spacing
    curve.space_line = 1.08

    tmp_obj = bpy.data.objects.new(f"{name}_tmp", curve)
    col.objects.link(tmp_obj)
    bpy.context.view_layer.update()

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name
    mesh.materials.append(mat)

    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve)

    if len(mesh.vertices) == 0:
        bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"create_3d_text produced empty mesh for '{name}' (text={text!r})")

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    col.objects.link(obj)
    bpy.context.view_layer.update()
    if any(d <= 1e-4 for d in obj.dimensions):
        raise RuntimeError(f"create_3d_text produced degenerate zero-size mesh for '{name}': dims={obj.dimensions}")
    return obj


def _add_framed_window(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    width: float,
    height: float,
    facing: str,
    frame_idx: int,
    glass_idx: int,
    back_idx: int,
    cols: int = 2,
    rows: int = 2,
    depth: float = 0.16,
) -> None:
    """Add a crisp architectural window unit proudly seated on the wall surface
    (dark backing -> reflective glass -> proud perimeter frame & mullions) with zero wall clipping."""
    cx, cy, cz = center
    fw = 0.07
    if facing in ("SOUTH", "NORTH"):
        out = -1.0 if facing == "SOUTH" else 1.0
        # Layer strictly outward along normal so solid wall behind never clips glass
        _add_bm_box(bm, (cx, cy + out * 0.02, cz), (width - 0.04, 0.04, height - 0.04), back_idx)
        _add_bm_box(bm, (cx, cy + out * 0.06, cz), (width - fw, 0.025, height - fw), glass_idx)
        _add_bm_box(bm, (cx, cy + out * 0.09, cz + height * 0.5 - fw * 0.5), (width, depth, fw), frame_idx)
        _add_bm_box(bm, (cx, cy + out * 0.09, cz - height * 0.5 + fw * 0.5), (width, depth, fw), frame_idx)
        _add_bm_box(bm, (cx - width * 0.5 + fw * 0.5, cy + out * 0.09, cz), (fw, depth, height), frame_idx)
        _add_bm_box(bm, (cx + width * 0.5 - fw * 0.5, cy + out * 0.09, cz), (fw, depth, height), frame_idx)
        for i in range(1, cols):
            mx = cx - width * 0.5 + width * (i / cols)
            _add_bm_box(bm, (mx, cy + out * 0.085, cz), (fw * 0.65, depth * 0.75, height - fw), frame_idx)
        for j in range(1, rows):
            mz = cz - height * 0.5 + height * (j / rows)
            _add_bm_box(bm, (cx, cy + out * 0.085, mz), (width - fw, depth * 0.75, fw * 0.65), frame_idx)
    else:
        out = 1.0 if facing == "EAST" else -1.0
        _add_bm_box(bm, (cx + out * 0.02, cy, cz), (0.04, width - 0.04, height - 0.04), back_idx)
        _add_bm_box(bm, (cx + out * 0.06, cy, cz), (0.025, width - fw, height - fw), glass_idx)
        _add_bm_box(bm, (cx + out * 0.09, cy, cz + height * 0.5 - fw * 0.5), (depth, width, fw), frame_idx)
        _add_bm_box(bm, (cx + out * 0.09, cy, cz - height * 0.5 + fw * 0.5), (depth, width, fw), frame_idx)
        _add_bm_box(bm, (cx + out * 0.09, cy - width * 0.5 + fw * 0.5, cz), (depth, fw, height), frame_idx)
        _add_bm_box(bm, (cx + out * 0.09, cy + width * 0.5 - fw * 0.5, cz), (depth, fw, height), frame_idx)
        for i in range(1, cols):
            my = cy - width * 0.5 + width * (i / cols)
            _add_bm_box(bm, (cx + out * 0.085, my, cz), (depth * 0.75, fw * 0.65, height - fw), frame_idx)
        for j in range(1, rows):
            mz = cz - height * 0.5 + height * (j / rows)
            _add_bm_box(bm, (cx + out * 0.085, cy, mz), (depth * 0.75, width - fw, fw * 0.65), frame_idx)


def build_stair_tower(
    name: str,
    center_x: float,
    center_y: float,
    width: float,
    depth: float,
    floors: int,
    floor_h: float,
    mats: dict,
    col: bpy.types.Collection,
    front_facing: str = "SOUTH",
    plaque_text: str = "",
    plaque_side: str = "RIGHT",
    skip_side: str | None = None,
) -> list[bpy.types.Object]:
    """Build Yonghe High School's signature projecting red-brick stair tower topped
    by an open-sided flat concrete pavilion canopy on 4 corner columns (drone #13/#21/#23),
    paired slit windows, and optional vertical metallic gold building name plaque."""
    mat_list = [
        mats["Mat_RedBrick_Tile"],      # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Window_Frame_Dark"],  # 2
        mats["Mat_Glass_Teal"],         # 3
        mats["Mat_Interior_Dark"],      # 4
        mats["Mat_Concrete_Light"],     # 5
        mats["Mat_Roof_Tar"],           # 6
        mats["Mat_Plaster_White"],      # 7
    ]
    bm = bmesh.new()
    # Main brick shaft rises (floors - 1) full stories + stair penthouse + open column canopy
    main_h = (floors - 1) * floor_h
    pent_h = floor_h * 0.72
    total_h = main_h + pent_h
    plinth_h = 0.65
    canopy_clear = 2.05
    canopy_thick = 0.42
    overhang = 1.05

    # Granite base plinth
    _add_bm_box(bm, (center_x, center_y, plinth_h * 0.5), (width + 0.16, depth + 0.16, plinth_h), 1)
    # Main red-brick shaft up to wing roof parapet level + recessed stair penthouse
    _add_bm_box(bm, (center_x, center_y, plinth_h + (main_h - plinth_h) * 0.5), (width, depth, main_h - plinth_h), 0)
    # Stairwell penthouse core + dark tar roof deck
    _add_bm_box(bm, (center_x, center_y, main_h + pent_h * 0.5), (width - 0.30, depth - 0.30, pent_h), 0)
    _add_bm_box(bm, (center_x, center_y, total_h + 0.08), (width - 0.50, depth - 0.50, 0.16), 6)

    # Open-sided flat concrete canopy supported on 4 corner columns (drone #13/#14/#21/#23)
    col_off_x = width * 0.5 - 0.55
    col_off_y = depth * 0.5 - 0.55
    for sx in (-col_off_x, col_off_x):
        for sy in (-col_off_y, col_off_y):
            _add_bm_box(bm, (center_x + sx, center_y + sy, total_h + canopy_clear * 0.5), (0.58, 0.58, canopy_clear), 7)
    # Cantilevered flat canopy slab (light concrete/plaster underside & fascia + dark tar top)
    cap_w = width + 2.0 * overhang
    cap_d = depth + 2.0 * overhang
    cap_z = total_h + canopy_clear + canopy_thick * 0.5
    _add_bm_box(bm, (center_x, center_y, cap_z), (cap_w, cap_d, canopy_thick), 7)
    _add_bm_box(bm, (center_x, center_y, total_h + canopy_clear + canopy_thick + 0.05), (cap_w - 0.45, cap_d - 0.45, 0.10), 6)

    # Paired narrow horizontal slit windows on south face (matching zhixing.jpg & drone)
    south_y = center_y - depth * 0.5
    slit_x_center = center_x - width * 0.22 if plaque_side == "RIGHT" else center_x + width * 0.22
    if not plaque_text:
        slit_x_center = center_x
    for fl in range(floors - 1):
        z_mid = (fl + 0.58) * floor_h
        for dz in (-0.42, 0.42):
            _add_framed_window(
                bm,
                (slit_x_center, south_y - 0.01, z_mid + dz),
                width=min(width * 0.32, 2.2),
                height=0.52,
                facing="SOUTH",
                frame_idx=2,
                glass_idx=3,
                back_idx=4,
                cols=2,
                rows=1,
            )

    # Side 2x2 windows (skip gable carrying plaque and skip side attached directly to wing)
    for side_x, side_dir in ((center_x - width * 0.5 - 0.01, "WEST"), (center_x + width * 0.5 + 0.01, "EAST")):
        if (front_facing == side_dir and plaque_text) or (skip_side == side_dir):
            continue
        for fl in range(floors - 1):
            z_mid = (fl + 0.55) * floor_h
            for dy in (-depth * 0.22, depth * 0.22):
                _add_framed_window(
                    bm,
                    (side_x, center_y + dy, z_mid),
                    width=2.1,
                    height=1.9,
                    facing=side_dir,
                    frame_idx=2,
                    glass_idx=3,
                    back_idx=4,
                    cols=2,
                    rows=2,
                )

    tower_obj = finalize_bmesh(name, bm, mat_list, col)
    objs = [tower_obj]

    if plaque_text:
        px = center_x + width * 0.22 if plaque_side == "RIGHT" else center_x - width * 0.22
        if front_facing == "SOUTH":
            loc = (px, south_y - 0.12, main_h * 0.62)
            rot = (90.0, 0.0, 0.0)
        elif front_facing == "WEST":
            loc = (center_x - width * 0.5 - 0.12, center_y, main_h * 0.62)
            rot = (90.0, 0.0, -90.0)
        else:
            loc = (center_x + width * 0.5 + 0.12, center_y, main_h * 0.62)
            rot = (90.0, 0.0, 90.0)
        plaque_obj = create_3d_text(
            f"{name}_Plaque_{plaque_text}",
            plaque_text,
            "plaque",
            size=1.85,
            extrude=0.09,
            location=loc,
            rotation_deg=rot,
            mat=mats["Mat_Gold_Sign"],
            col=col,
            vertical=True,
        )
        objs.append(plaque_obj)
    return objs


def build_open_corridor_wing(
    name: str,
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    floors: int,
    floor_h: float,
    mats: dict,
    col: bpy.types.Collection,
    corridor_side: str = "SOUTH",
    num_bays: int = 8,
) -> list[bpy.types.Object]:
    """Build a 5F Yonghe open-corridor red-brick teaching wing with granite plinth,
    structural brick piers, 0.7 m spandrel beams, 4-bar stainless guardrails,
    recessed white inner wall with framed classroom windows, dark interior floor slabs,
    and roof parapet."""
    mat_list = [
        mats["Mat_RedBrick_Tile"],      # 0
        mats["Mat_Granite_Dark"],       # 1
        mats["Mat_Plaster_White"],      # 2
        mats["Mat_Stainless_Steel"],    # 3
        mats["Mat_Window_Frame"],       # 4
        mats["Mat_Glass_Teal"],         # 5
        mats["Mat_Interior_Dark"],      # 6
        mats["Mat_Roof_Tar"],           # 7
        mats["Mat_Concrete_Light"],     # 8
        mats["Mat_AC_White"],           # 9
    ]
    bm = bmesh.new()
    w = x_max - x_min
    d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    total_h = floors * floor_h
    corr_depth = 2.15
    plinth_h = 0.60

    # Ground granite plinth
    _add_bm_box(bm, (cx, cy, plinth_h * 0.5), (w + 0.14, d + 0.14, plinth_h), 1)

    # Inner classroom core block (recessed from south open corridor)
    if corridor_side == "SOUTH":
        core_ymin = y_min + corr_depth
        core_ymax = y_max
        corr_y = y_min + 0.25
        inner_wall_y = core_ymin - 0.04
        back_wall_y = y_max + 0.02
    else:
        core_ymin = y_min
        core_ymax = y_max - corr_depth
        corr_y = y_max - 0.25
        inner_wall_y = core_ymax + 0.04
        back_wall_y = y_min - 0.02

    core_cy = 0.5 * (core_ymin + core_ymax)
    core_d = core_ymax - core_ymin

    # Main solid red-brick core (with north facade brick + white south corridor liner)
    _add_bm_box(bm, (cx, core_cy, plinth_h + (total_h - plinth_h) * 0.5), (w, core_d, total_h - plinth_h), 0)
    # Smooth off-white inner corridor wall face
    _add_bm_box(
        bm,
        (cx, inner_wall_y, plinth_h + (total_h - plinth_h) * 0.5),
        (w - 0.6, 0.08, total_h - plinth_h - 0.1),
        2,
    )

    # End gable walls (solid red brick wrapping full depth)
    for ex in (x_min + 0.30, x_max - 0.30):
        _add_bm_box(bm, (ex, cy, plinth_h + (total_h - plinth_h) * 0.5), (0.60, d, total_h - plinth_h), 0)

    # Open corridor structural grid (piers + spandrel beams + floor slabs + 4-bar stainless railings)
    bay_w = (w - 0.60) / num_bays
    pier_w = 0.62
    for fl in range(floors):
        z_floor = fl * floor_h
        # Corridor floor slab (recessed behind front red-brick spandrel edge so exterior reads burgundy brick)
        _add_bm_box(
            bm,
            (cx, y_min + corr_depth * 0.5 + 0.14 if corridor_side == "SOUTH" else y_max - corr_depth * 0.5 - 0.14, z_floor + 0.12),
            (w - 0.5, corr_depth - 0.28, 0.24),
            2,
        )
        # Red-brick fascia covering the corridor slab front edge
        _add_bm_box(bm, (cx, corr_y, z_floor + 0.12), (w, 0.36, 0.28), 0)
        # Horizontal red-brick spandrel beam at top of each floor (0.72 m tall)
        _add_bm_box(
            bm,
            (cx, corr_y, z_floor + floor_h - 0.36),
            (w, 0.52, 0.72),
            0,
        )
        # Low red-brick toe curb along corridor edge
        if fl > 0:
            _add_bm_box(bm, (cx, corr_y, z_floor + 0.30), (w - 0.4, 0.30, 0.34), 0)

        for b in range(num_bays):
            bx0 = x_min + 0.30 + b * bay_w
            bx1 = bx0 + bay_w
            bm_x = 0.5 * (bx0 + bx1)
            # Main pier at bay boundary
            if b > 0:
                _add_bm_box(bm, (bx0, corr_y, z_floor + floor_h * 0.5), (pier_w, 0.56, floor_h), 0)
            # Slim intermediate sub-pier (matching aerial-gate.jpg / zhili.jpg rhythm)
            _add_bm_box(bm, (bm_x, corr_y, z_floor + floor_h * 0.5), (0.30, 0.44, floor_h), 0)

            # 4-bar horizontal stainless-steel pipe guardrails (floors >= 1)
            if fl >= 1:
                for sub_x0, sub_x1 in ((bx0 + pier_w * 0.5, bm_x - 0.15), (bm_x + 0.15, bx1 - pier_w * 0.5)):
                    rail_len = sub_x1 - sub_x0
                    rail_cx = 0.5 * (sub_x0 + sub_x1)
                    if rail_len > 0.3:
                        for rz in (0.58, 0.76, 0.94, 1.12):
                            _add_bm_box(bm, (rail_cx, corr_y, z_floor + rz), (rail_len, 0.055, 0.055), 3)
                        # Center vertical stanchion
                        _add_bm_box(bm, (rail_cx, corr_y, z_floor + 0.78), (0.05, 0.05, 0.72), 3)

            # Inner corridor classroom windows & doors
            win_z = z_floor + 1.85
            _add_framed_window(
                bm,
                (bm_x - bay_w * 0.22, inner_wall_y - (0.04 if corridor_side == "SOUTH" else -0.04), win_z),
                width=min(bay_w * 0.38, 2.5),
                height=1.75,
                facing=corridor_side,
                frame_idx=4,
                glass_idx=5,
                back_idx=6,
                cols=3,
                rows=2,
            )
            _add_framed_window(
                bm,
                (bm_x + bay_w * 0.22, inner_wall_y - (0.04 if corridor_side == "SOUTH" else -0.04), win_z),
                width=min(bay_w * 0.34, 2.2),
                height=1.75,
                facing=corridor_side,
                frame_idx=4,
                glass_idx=5,
                back_idx=6,
                cols=2,
                rows=2,
            )

            # Back (north) facade recessed classroom windows + white AC outdoor condenser units (drone #13/#23)
            back_facing = "NORTH" if corridor_side == "SOUTH" else "SOUTH"
            ac_out = 0.24 if back_facing == "NORTH" else -0.24
            for dx_off in (-bay_w * 0.24, bay_w * 0.24):
                _add_framed_window(
                    bm,
                    (bm_x + dx_off, back_wall_y, win_z),
                    width=min(bay_w * 0.40, 2.7),
                    height=1.95,
                    facing=back_facing,
                    frame_idx=4,
                    glass_idx=5,
                    back_idx=6,
                    cols=3,
                    rows=2,
                )
            if fl >= 1:
                _add_bm_box(bm, (bm_x, back_wall_y + ac_out, z_floor + 0.40), (0.82, 0.34, 0.56), 9)

    # Roof deck, 1.15 m red-brick parapet with stone coping, plus realistic rooftop equipment
    parapet_h = 1.15
    _add_bm_box(bm, (cx, cy, total_h + 0.10), (w - 0.5, d - 0.5, 0.20), 7)
    _add_bm_box(bm, (cx, y_min + 0.20, total_h + parapet_h * 0.5), (w, 0.40, parapet_h), 0)
    _add_bm_box(bm, (cx, y_max - 0.20, total_h + parapet_h * 0.5), (w, 0.40, parapet_h), 0)
    _add_bm_box(bm, (x_min + 0.20, cy, total_h + parapet_h * 0.5), (0.40, d, parapet_h), 0)
    _add_bm_box(bm, (x_max - 0.20, cy, total_h + parapet_h * 0.5), (0.40, d, parapet_h), 0)
    # Stone coping cap + galvanized roof vents, drainage parapet scuppers & maintenance hatch
    _add_bm_box(bm, (cx, y_min + 0.20, total_h + parapet_h + 0.06), (w + 0.12, 0.50, 0.12), 8)
    _add_bm_box(bm, (cx, y_max - 0.20, total_h + parapet_h + 0.06), (w + 0.12, 0.50, 0.12), 8)
    _add_bm_box(bm, (x_min + 0.20, cy, total_h + parapet_h + 0.06), (0.50, d + 0.12, 0.12), 8)
    _add_bm_box(bm, (x_max - 0.20, cy, total_h + parapet_h + 0.06), (0.50, d + 0.12, 0.12), 8)
    # Raised roof ventilation curbs & exhaust cowls along north half of wing roof
    n_vents = max(3, int(w / 11.0))
    for vi in range(n_vents):
        vx = x_min + 5.0 + (w - 10.0) * (vi + 0.5) / n_vents
        vy = y_max - 2.6
        _add_bm_box(bm, (vx, vy, total_h + 0.48), (0.85, 0.85, 0.56), 8)
        _add_bm_box(bm, (vx, vy, total_h + 0.82), (1.08, 1.08, 0.14), 3)
        # Galvanized rainwater pipe stub near parapet
        _add_bm_cyl(bm, (vx + 1.8, y_max - 0.65, total_h + 0.45), 0.09, 0.09, 0.55, segments=8, mat_idx=3)
    # Maintenance roof access hatch & concrete curb
    _add_bm_box(bm, (cx - w * 0.28, y_max - 3.2, total_h + 0.42), (1.8, 1.5, 0.45), 8)
    _add_bm_box(bm, (cx - w * 0.28, y_max - 3.2, total_h + 0.70), (2.0, 1.7, 0.12), 3)

    wing_obj = finalize_bmesh(name, bm, mat_list, col)
    return [wing_obj]


def _make_prototype_collection() -> bpy.types.Collection:
    name = "_Prototypes"
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    # Keep unlinked from scene so prototypes never render at origin
    return bpy.data.collections.new(name)


def _add_branch_seg(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    segments: int = 7,
    mat_idx: int = 0,
) -> None:
    """Create a tapered cylindrical branch segment from p0 to p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return
    mid = 0.5 * (v0 + v1)
    quat = dv.normalized().to_track_quat("Z", "Y")
    m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=r0, radius2=r1, depth=length, matrix=m,
    )
    verts = ret["verts"]
    vset = set(verts)
    for f in {f for v in verts for f in v.link_faces}:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def create_tree_prototypes(mats: dict) -> dict[str, bpy.types.Object]:
    """Create 6 high-detail organic instanced vegetation prototypes with branching trunks,
    two-tone layered leafy canopies, hanging willow curtains, feathery cedars, and fan-blade palms."""
    pcol = _make_prototype_collection()
    rng = random.Random(42)
    trees: dict[str, bpy.types.Object] = {}

    # 1. Deodar Cedar (雪松) - graceful tapered trunk + 8 tiers of drooping feathery branch sprays
    bm = bmesh.new()
    _add_branch_seg(bm, (0, 0, 0.0), (0.04, -0.03, 4.5), 0.36, 0.24, segments=8, mat_idx=0)
    _add_branch_seg(bm, (0.04, -0.03, 4.5), (-0.02, 0.02, 9.2), 0.24, 0.11, segments=7, mat_idx=0)
    _add_branch_seg(bm, (-0.02, 0.02, 9.2), (0.0, 0.0, 13.0), 0.11, 0.03, segments=6, mat_idx=0)
    tiers = [
        (2.3, 3.3, 8), (3.7, 3.0, 8), (5.1, 2.65, 7), (6.5, 2.25, 7),
        (7.9, 1.85, 6), (9.3, 1.42, 6), (10.6, 1.00, 5), (11.7, 0.62, 4),
    ]
    for idx_t, (zc, rad, n_boughs) in enumerate(tiers):
        # Inner dark core
        _add_bm_ico(bm, (0.0, 0.0, zc + 0.15), (rad * 0.45, rad * 0.45, 0.55), subdivisions=1, mat_idx=1, jitter=0.18, rng=rng)
        for bi in range(n_boughs):
            ang = 2.0 * math.pi * bi / n_boughs + idx_t * 0.55 + rng.uniform(-0.18, 0.18)
            ca, sa = math.cos(ang), math.sin(ang)
            b_len = rad * rng.uniform(0.85, 1.12)
            # Visible wooden branch arm drooping slightly outward
            p_mid = (ca * b_len * 0.52, sa * b_len * 0.52, zc - 0.18)
            p_tip = (ca * b_len, sa * b_len, zc - 0.38 + rng.uniform(-0.12, 0.12))
            if idx_t < 5:
                _add_branch_seg(bm, (0, 0, zc + 0.08), p_mid, 0.075, 0.035, segments=5, mat_idx=0)
            # Inner shaded foliage pad + outer sunlit feathery tip pad
            _add_bm_ico(bm, p_mid, (b_len * 0.34, b_len * 0.28, 0.34), subdivisions=1, mat_idx=1, jitter=0.28, rng=rng)
            _add_bm_ico(bm, p_tip, (b_len * 0.28, b_len * 0.24, 0.26), subdivisions=1, mat_idx=2, jitter=0.30, rng=rng)
            # Side twig tuft for jagged organic silhouette
            side_ang = ang + rng.choice((-0.38, 0.38))
            _add_bm_ico(
                bm,
                (math.cos(side_ang) * b_len * 0.78, math.sin(side_ang) * b_len * 0.78, zc - 0.26),
                (b_len * 0.22, b_len * 0.20, 0.24),
                subdivisions=1, mat_idx=2, jitter=0.28, rng=rng,
            )
    _add_bm_ico(bm, (0.0, 0.0, 12.8), (0.42, 0.42, 0.78), subdivisions=1, mat_idx=2, jitter=0.25, rng=rng)
    trees["cedar"] = finalize_bmesh(
        "Proto_Tree_Cedar", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Cedar"], mats["Mat_Foliage_Cedar_Light"]],
        pcol, smooth=True,
    )

    # 2. Camphor Tree (香樟) - forked bark trunk + 4 primary limbs + ~48 layered two-tone leafy crown tufts
    bm = bmesh.new()
    # Slight natural lean in trunk + root flare
    _add_branch_seg(bm, (0, 0, 0.0), (0.06, 0.04, 1.3), 0.40, 0.29, segments=8, mat_idx=0)
    _add_branch_seg(bm, (0.06, 0.04, 1.3), (0.02, -0.02, 3.2), 0.29, 0.22, segments=8, mat_idx=0)
    # 5 forked primary limbs spreading into crown
    limb_specs = [
        (0.25, 2.25, 5.2), (1.50, 2.15, 5.4), (2.75, 2.35, 5.1),
        (4.05, 2.10, 5.5), (5.30, 2.20, 5.0),
    ]
    for ang, dist, top_z in limb_specs:
        ca, sa = math.cos(ang), math.sin(ang)
        p_elbow = (ca * dist * 0.55, sa * dist * 0.55, 4.15)
        p_end = (ca * dist, sa * dist, top_z)
        _add_branch_seg(bm, (0.02, -0.02, 3.05), p_elbow, 0.16, 0.10, segments=6, mat_idx=0)
        _add_branch_seg(bm, p_elbow, p_end, 0.10, 0.05, segments=5, mat_idx=0)
        # Secondary fork twig
        ang2 = ang + 0.45
        _add_branch_seg(bm, p_elbow, (math.cos(ang2) * dist * 0.95, math.sin(ang2) * dist * 0.95, top_z + 0.65), 0.07, 0.03, segments=5, mat_idx=0)

    # Inner shaded crown core (12 medium dark-green clusters)
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.4, 1.9)
        zc = rng.uniform(4.8, 6.6)
        _add_bm_ico(
            bm, (math.cos(ang) * r, math.sin(ang) * r, zc),
            (rng.uniform(1.05, 1.45), rng.uniform(1.05, 1.45), rng.uniform(0.85, 1.15)),
            subdivisions=1, mat_idx=1, jitter=0.26, rng=rng,
        )
    # Outer sunlit dappled crown puffs (36 smaller varied light/mid-green clusters)
    for i in range(36):
        phi = rng.uniform(0.0, 2.0 * math.pi)
        u_elev = rng.uniform(-0.18, 0.92)
        r_shell = rng.uniform(2.1, 3.35) * math.sqrt(max(0.12, 1.0 - u_elev * u_elev * 0.72))
        px = math.cos(phi) * r_shell
        py = math.sin(phi) * r_shell
        pz = 5.45 + u_elev * 2.35 + rng.uniform(-0.22, 0.22)
        s = rng.uniform(0.62, 1.08)
        mat_i = 2 if (u_elev > 0.22 or i % 3 == 0) else 1
        _add_bm_ico(bm, (px, py, pz), (s * 1.12, s * 1.05, s * 0.82), subdivisions=1, mat_idx=mat_i, jitter=0.28, rng=rng)
    trees["camphor"] = finalize_bmesh(
        "Proto_Tree_Camphor", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Camphor"], mats["Mat_Foliage_Camphor_Light"]],
        pcol, smooth=True,
    )

    # 3. Weeping Willow (垂柳) - curved leaning trunk + airy upper crown + 32 slender cascading willow curtains
    bm = bmesh.new()
    _add_branch_seg(bm, (0.0, 0.0, 0.0), (0.22, 0.05, 2.2), 0.34, 0.24, segments=8, mat_idx=0)
    _add_branch_seg(bm, (0.22, 0.05, 2.2), (0.45, -0.05, 4.3), 0.24, 0.14, segments=7, mat_idx=0)
    for ang in (0.4, 1.9, 3.5, 5.0):
        _add_branch_seg(bm, (0.40, -0.04, 3.9), (0.40 + math.cos(ang) * 2.2, math.sin(ang) * 2.2, 5.4), 0.11, 0.04, segments=5, mat_idx=0)
    # Multi-cluster airy upper dome
    for i in range(18):
        ang = 2.0 * math.pi * i / 18.0 + rng.uniform(-0.15, 0.15)
        r = rng.uniform(0.3, 2.6)
        pz = 5.4 + rng.uniform(-0.4, 1.2)
        s = rng.uniform(0.65, 1.05)
        _add_bm_ico(bm, (0.4 + math.cos(ang) * r, math.sin(ang) * r, pz), (s * 1.1, s * 1.0, s * 0.72), subdivisions=1, mat_idx=1 if i % 2 == 0 else 2, jitter=0.26, rng=rng)
    # 32 slender tapered drooping willow-frond curtains cascading gracefully down
    for i in range(32):
        ang = 2.0 * math.pi * i / 32.0 + rng.uniform(-0.08, 0.08)
        r = rng.uniform(1.85, 3.15)
        dx = 0.4 + math.cos(ang) * r
        dy = math.sin(ang) * r
        z_start = rng.uniform(4.9, 5.7)
        drape_len = rng.uniform(2.6, 4.1)
        mat_i = 2 if i % 2 == 0 else 1
        # Slender curved 2-segment drooping tassel (very narrow tip!)
        _add_branch_seg(bm, (dx * 0.92, dy * 0.92, z_start), (dx, dy, z_start - drape_len * 0.55), 0.22, 0.15, segments=5, mat_idx=mat_i)
        _add_branch_seg(bm, (dx, dy, z_start - drape_len * 0.55), (dx * 1.03, dy * 1.03, z_start - drape_len), 0.15, 0.03, segments=5, mat_idx=mat_i)
    trees["willow"] = finalize_bmesh(
        "Proto_Tree_Willow", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Willow"], mats["Mat_Foliage_Willow_Light"]],
        pcol, smooth=True,
    )

    # 4. Flowering Magnolia / Cherry (玉兰/樱花) - airy crooked branches + 26 delicate blossom tufts
    bm = bmesh.new()
    _add_branch_seg(bm, (0, 0, 0.0), (0.05, 0.04, 1.9), 0.20, 0.13, segments=7, mat_idx=0)
    for ang in (0.3, 1.8, 3.4, 4.9):
        ca, sa = math.cos(ang), math.sin(ang)
        p1 = (ca * 0.95, sa * 0.95, 3.1)
        p2 = (ca * 1.75, sa * 1.75, 4.1)
        _add_branch_seg(bm, (0.05, 0.04, 1.8), p1, 0.09, 0.05, segments=5, mat_idx=0)
        _add_branch_seg(bm, p1, p2, 0.05, 0.025, segments=5, mat_idx=0)
    for i in range(26):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r = rng.uniform(0.25, 2.15)
        pz = rng.uniform(3.1, 4.8)
        s = rng.uniform(0.38, 0.68)
        _add_bm_ico(bm, (math.cos(ang) * r, math.sin(ang) * r, pz), (s * 1.1, s * 1.0, s * 0.72), subdivisions=1, mat_idx=1, jitter=0.28, rng=rng)
    trees["blossom"] = finalize_bmesh("Proto_Tree_Blossom", bm, [mats["Mat_Bark"], mats["Mat_Foliage_Blossom"]], pcol, smooth=True)

    # 5. Windmill Palm (棕榈) - ringed slender trunk + 14 gracefully arching ribbed multi-blade palm fronds
    bm = bmesh.new()
    _add_branch_seg(bm, (0, 0, 0.0), (0.05, 0.0, 2.3), 0.24, 0.18, segments=8, mat_idx=0)
    _add_branch_seg(bm, (0.05, 0.0, 2.3), (0.0, 0.0, 4.5), 0.18, 0.15, segments=8, mat_idx=0)
    for i in range(14):
        ang = 2.0 * math.pi * i / 14.0 + rng.uniform(-0.08, 0.08)
        ca, sa = math.cos(ang), math.sin(ang)
        elev = 0.55 if i % 2 == 0 else 0.18
        # Petiole stalk arching out from crown
        p_mid = (ca * 0.95, sa * 0.95, 4.55 + elev * 0.75)
        p_tip = (ca * 1.85, sa * 1.85, 4.45 + elev * 0.35 - 0.32)
        _add_branch_seg(bm, (0.0, 0.0, 4.42), p_mid, 0.04, 0.025, segments=4, mat_idx=1)
        # Fan of 5 slender pointed palm leaflets radiating from frond apex
        for lf in (-2, -1, 0, 1, 2):
            l_ang = ang + lf * 0.24
            lx = p_mid[0] + math.cos(l_ang) * 0.95
            ly = p_mid[1] + math.sin(l_ang) * 0.95
            lz = p_tip[2] - abs(lf) * 0.08
            _add_branch_seg(bm, p_mid, (lx, ly, lz), 0.09, 0.015, segments=4, mat_idx=1 if lf % 2 == 0 else 2)
    trees["palm"] = finalize_bmesh(
        "Proto_Tree_Palm", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Cedar"], mats["Mat_Foliage_Cedar_Light"]],
        pcol, smooth=True,
    )

    # 6. Clipped Round Shrub (红叶石楠/黄杨球) - dense cluster of 14 small leafy tufts (no smooth ball!)
    bm = bmesh.new()
    for i in range(14):
        ang = 2.0 * math.pi * i / 14.0 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.0, 0.55)
        pz = rng.uniform(0.32, 0.82)
        s = rng.uniform(0.28, 0.44)
        _add_bm_ico(bm, (math.cos(ang) * r, math.sin(ang) * r, pz), (s * 1.1, s * 1.0, s * 0.85), subdivisions=1, mat_idx=0 if i % 2 == 0 else 1, jitter=0.25, rng=rng)
    trees["shrub_round"] = finalize_bmesh(
        "Proto_Shrub_Round", bm,
        [mats["Mat_Foliage_Camphor"], mats["Mat_Foliage_Camphor_Light"]],
        pcol, smooth=True,
    )

    return trees


def create_prop_prototypes(mats: dict) -> dict[str, bpy.types.Object]:
    """Create reusable campus site-furniture and rooftop prototypes."""
    pcol = _make_prototype_collection()
    props: dict[str, bpy.types.Object] = {}

    # 1. Cream-White Multi-Globe Floral Lamppost (8-globe top ring + center globe, drone #00/#25/#27)
    bm = bmesh.new()
    _add_bm_cyl(bm, (0, 0, 0.40), 0.24, 0.16, 0.80, segments=10, mat_idx=0)
    _add_bm_cyl(bm, (0, 0, 2.80), 0.11, 0.075, 4.20, segments=10, mat_idx=0)
    # Center top globe
    _add_bm_ico(bm, (0, 0, 5.15), 0.25, subdivisions=2, mat_idx=1)
    # 8 radial floral arms with round globes
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        ax, ay = math.cos(ang) * 0.64, math.sin(ang) * 0.64
        _add_bm_box(bm, (ax * 0.5, ay * 0.5, 4.55), (0.68, 0.045, 0.055), 0, rot_euler=(0.0, -0.25, ang))
        _add_bm_ico(bm, (ax, ay, 4.78), 0.18, subdivisions=2, mat_idx=1)
    props["bronze_lamp"] = finalize_bmesh("Proto_Bronze_Lamp", bm, [mats["Mat_Bronze_Lamp"], mats["Mat_Lamp_Globe"]], pcol, smooth=True)

    # 2. Sleek Tilted Rooftop Solar Collector Panel (drone #05 South Canteen parapet)
    bm = bmesh.new()
    _add_bm_box(bm, (-0.85, 0.0, 0.42), (0.05, 1.4, 0.84), 0)
    _add_bm_box(bm, (0.85, 0.0, 0.42), (0.05, 1.4, 0.84), 0)
    _add_bm_box(bm, (0.0, 0.0, 0.62), (2.25, 1.75, 0.06), 1, rot_euler=(math.radians(32.0), 0.0, 0.0))
    _add_bm_box(bm, (0.0, 0.0, 0.58), (2.32, 1.82, 0.04), 0, rot_euler=(math.radians(32.0), 0.0, 0.0))
    props["solar_heater"] = finalize_bmesh("Proto_Solar_Heater", bm, [mats["Mat_Stainless_Steel"], mats["Mat_Solar_Blue"]], pcol)

    # 3. Lotus Pad (for SW heart-shaped lotus pond)
    bm = bmesh.new()
    _add_bm_cyl(bm, (0, 0, 0.02), 0.42, 0.45, 0.04, segments=10, mat_idx=0)
    props["lotus_pad"] = finalize_bmesh("Proto_Lotus_Pad", bm, [mats["Mat_Lotus_Leaf"]], pcol, smooth=True)

    # 4. Security Bollard with yellow reflective band (hero-gate.jpg)
    bm = bmesh.new()
    _add_bm_cyl(bm, (0, 0, 0.42), 0.095, 0.095, 0.84, segments=12, mat_idx=0)
    _add_bm_cyl(bm, (0, 0, 0.72), 0.098, 0.098, 0.14, segments=12, mat_idx=1)
    props["bollard"] = finalize_bmesh("Proto_Bollard", bm, [mats["Mat_Stainless_Steel"], mats["Mat_Marking_Yellow"]], pcol, smooth=True)

    # 5. Granite Stone Sphere (hero-gate.jpg / drone #25/#27)
    bm = bmesh.new()
    _add_bm_cyl(bm, (0, 0, 0.05), 0.20, 0.18, 0.10, segments=12, mat_idx=0)
    _add_bm_ico(bm, (0, 0, 0.34), 0.28, subdivisions=2, mat_idx=0)
    props["stone_sphere"] = finalize_bmesh("Proto_Stone_Sphere", bm, [mats["Mat_Granite_Beige"]], pcol, smooth=True)

    # 6. Rooftop Stainless Water Tank Unit (for flat-roofed dormitories, drone #06/#07/#17)
    bm = bmesh.new()
    _add_bm_box(bm, (0.0, 0.0, 0.18), (3.4, 2.2, 0.36), 1)
    _add_bm_box(bm, (0.0, 0.0, 1.15), (3.0, 1.9, 1.60), 0)
    _add_bm_cyl(bm, (-0.95, 0.0, 2.15), 0.42, 0.42, 0.50, segments=12, mat_idx=0)
    props["water_tank"] = finalize_bmesh("Proto_Water_Tank", bm, [mats["Mat_Stainless_Steel"], mats["Mat_Concrete_Dark"]], pcol)

    return props


def place_instance(
    proto: bpy.types.Object,
    name: str,
    location: tuple[float, float, float],
    col: bpy.types.Collection,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    rot_z: float = 0.0,
) -> bpy.types.Object:
    """Create a zero-duplication linked instance sharing proto.data."""
    obj = bpy.data.objects.new(name, proto.data)
    obj.location = location
    obj.scale = scale
    obj.rotation_euler = (0.0, 0.0, rot_z)
    col.objects.link(obj)
    return obj
