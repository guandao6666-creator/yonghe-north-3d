"""Reusable bmesh architectural builders, 3D Chinese signage, and instanced
tree/prop prototypes for North Yonghe High School (Blender 5.3.1)."""
import json
import math
import os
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


def create_calligraphy_mesh_from_json(
    name: str,
    json_path: str,
    region_key: str,
    wall_width: float,
    wall_height: float,
    location: tuple[float, float, float],
    rotation_deg: tuple[float, float, float],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    ny_bot: float = 0.09,
    ny_top: float = 0.59,
    extrude: float = 0.036,
    bevel_depth: float = 0.007,
) -> bpy.types.Object:
    """Build a true 3D beveled calligraphy mesh from extracted normalized contour loops."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    loops = data[region_key]["loops"]

    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "2D"
    curve_data.fill_mode = "BOTH"
    curve_data.extrude = extrude
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 2
    curve_data.resolution_u = 2

    ny_span = max(ny_top - ny_bot, 1e-4)
    for lp in loops:
        if len(lp) < 3:
            continue
        spline = curve_data.splines.new("POLY")
        spline.points.add(len(lp) - 1)
        for idx, (nx, ny) in enumerate(lp):
            lx = (nx - 0.50) * wall_width
            ly = ((ny - ny_bot) / ny_span) * wall_height
            spline.points[idx].co = (lx, ly, 0.0, 1.0)
        spline.use_cyclic_u = True

    tmp_obj = bpy.data.objects.new(f"{name}_Tmp", curve_data)
    tmp_obj.location = location
    tmp_obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    col.objects.link(tmp_obj)

    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(deps)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh.name = name
    mesh.materials.clear()
    mesh.materials.append(mat)

    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve_data)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    col.objects.link(obj)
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
    # Main red-brick shaft up to wing roof parapet level + recessed stair penthouse with solid red-brick parapet
    _add_bm_box(bm, (center_x, center_y, plinth_h + (main_h - plinth_h) * 0.5), (width, depth, main_h - plinth_h), 0)
    # Stairwell penthouse core + dark tar roof deck + solid red-brick parapet & subtle stone coping (zhili.jpg / aerial-gate.jpg)
    _add_bm_box(bm, (center_x, center_y, main_h + pent_h * 0.5), (width - 0.16, depth - 0.16, pent_h), 0)
    _add_bm_box(bm, (center_x, center_y, total_h + 0.08), (width - 0.50, depth - 0.50, 0.16), 6)
    par_h = 0.85
    for sy_p in (-depth * 0.5 + 0.24, depth * 0.5 - 0.24):
        _add_bm_box(bm, (center_x, center_y + sy_p, total_h + par_h * 0.5), (width - 0.16, 0.36, par_h), 0)
        _add_bm_box(bm, (center_x, center_y + sy_p, total_h + par_h + 0.06), (width - 0.04, 0.46, 0.12), 5)
    for sx_p in (-width * 0.5 + 0.24, width * 0.5 - 0.24):
        _add_bm_box(bm, (center_x + sx_p, center_y, total_h + par_h * 0.5), (0.36, depth - 0.16, par_h), 0)
        _add_bm_box(bm, (center_x + sx_p, center_y, total_h + par_h + 0.06), (0.46, depth - 0.04, 0.12), 5)
    # Subtle projecting cornice molding band between main shaft and penthouse
    _add_bm_box(bm, (center_x, center_y, main_h + 0.06), (width + 0.22, depth + 0.22, 0.18), 5)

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
        mats["Mat_Poster_Blue"],        # 10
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
        # Open corridor bays with 4-bar horizontal stainless-steel railings (matches 慧馨楼/智馨楼 ground photos)
        for b in range(num_bays):
            bx0 = x_min + 0.30 + b * bay_w
            bx1 = bx0 + bay_w
            bm_x = 0.5 * (bx0 + bx1)
            # Main pier at bay boundary
            if b > 0:
                _add_bm_box(bm, (bx0, corr_y, z_floor + floor_h * 0.5), (pier_w, 0.56, floor_h), 0)

            # 4-bar horizontal stainless-steel tubular guardrail across full open bay (floors >= 1)
            if fl >= 1:
                rail_x0 = bx0 + pier_w * 0.5
                rail_x1 = bx1 - pier_w * 0.5
                rail_len = rail_x1 - rail_x0
                rail_cx = 0.5 * (rail_x0 + rail_x1)
                if rail_len > 0.3:
                    for rz in (0.40, 0.65, 0.90, 1.15):
                        _add_bm_box(bm, (rail_cx, corr_y, z_floor + rz), (rail_len, 0.045, 0.045), 3)
                    # Slim intermediate stainless vertical posts
                    for frac in (0.33, 0.67):
                        px_k = rail_x0 + rail_len * frac
                        _add_bm_box(bm, (px_k, corr_y, z_floor + 0.72), (0.04, 0.04, 0.92), 3)

            # Framed classroom culture poster on white inner corridor wall between windows (慧馨楼/智馨楼 photos)
            poster_y = inner_wall_y - (0.055 if corridor_side == "SOUTH" else -0.055)
            _add_bm_box(bm, (bm_x, poster_y, z_floor + 1.82), (0.56, 0.03, 0.78), 10)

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


def _add_smooth_trunk(
    bm: bmesh.types.BMesh,
    rings: list[tuple[float, float, float, float]],
    segments: int = 10,
    mat_idx: int = 0,
) -> None:
    """Loft a continuous multi-ring tapered trunk/branch with ZERO internal caps
    so smooth shading has no dark horizontal seams."""
    if len(rings) < 2:
        return
    ring_verts = []
    for cx, cy, cz, rad in rings:
        rv = []
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            rv.append(bm.verts.new((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, cz)))
        ring_verts.append(rv)
    for r_idx in range(len(ring_verts) - 1):
        r0 = ring_verts[r_idx]
        r1 = ring_verts[r_idx + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
    top_f = bm.faces.new(tuple(ring_verts[-1]))
    top_f.material_index = mat_idx


def _add_leaf_blade(
    bm: bmesh.types.BMesh,
    pos: tuple[float, float, float],
    direction: Vector,
    length: float,
    width: float,
    mat_idx: int,
    roll: float = 0.0,
) -> None:
    """Add a crisp 4-vert 3D diamond leaf/twig-cluster blade oriented along `direction`."""
    d = direction.normalized() if direction.length > 1e-5 else Vector((0.0, 0.0, 1.0))
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    side = d.cross(ref).normalized()
    up = side.cross(d).normalized()
    if abs(roll) > 1e-4:
        cr, sr = math.cos(roll), math.sin(roll)
        side, up = side * cr + up * sr, up * cr - side * sr
    p0 = Vector(pos)
    v_base = bm.verts.new(p0)
    v_left = bm.verts.new(p0 + d * (length * 0.46) - side * (width * 0.5) + up * (width * 0.14))
    v_tip = bm.verts.new(p0 + d * length - up * (length * 0.08))
    v_right = bm.verts.new(p0 + d * (length * 0.46) + side * (width * 0.5) + up * (width * 0.14))
    f = bm.faces.new((v_base, v_left, v_tip, v_right))
    f.material_index = mat_idx


def _add_leaf_cloud(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radius: tuple[float, float, float],
    count: int,
    leaf_len: float,
    leaf_w: float,
    mat_dark: int,
    mat_light: int,
    rng: random.Random,
    droop: float = 0.0,
    light_bias: float = 0.5,
) -> None:
    """Populate an organic 3D cloud of angled leaf-cluster blades around `center`."""
    cx, cy, cz = center
    rx, ry, rz = radius
    for _ in range(count):
        # Random direction on unit sphere
        u = rng.uniform(-1.0, 1.0)
        phi = rng.uniform(0.0, 2.0 * math.pi)
        s = math.sqrt(max(0.0, 1.0 - u * u))
        nx, ny, nz = s * math.cos(phi), s * math.sin(phi), u
        dist = rng.uniform(0.35, 1.0)
        px = cx + nx * rx * dist
        py = cy + ny * ry * dist
        pz = cz + nz * rz * dist
        d = Vector((nx + rng.uniform(-0.35, 0.35), ny + rng.uniform(-0.35, 0.35), nz - droop + rng.uniform(-0.3, 0.3)))
        ll = leaf_len * rng.uniform(0.78, 1.25)
        lw = leaf_w * rng.uniform(0.78, 1.25)
        mat_i = mat_light if (nz > (0.35 - light_bias * 0.7) or rng.random() < light_bias * 0.45) else mat_dark
        _add_leaf_blade(bm, (px, py, pz), d, ll, lw, mat_i, roll=rng.uniform(-1.4, 1.4))


def create_tree_prototypes(mats: dict) -> dict[str, bpy.types.Object]:
    """Create 6 high-detail organic instanced vegetation prototypes with seamless tapered
    branching trunks and real 3D layered leaf-cluster blades (lightweight, crisp up close
    in both EEVEE and Cycles, zero balloon/blob artifacts)."""
    pcol = _make_prototype_collection()
    rng = random.Random(42)
    trees: dict[str, bpy.types.Object] = {}

    # 1. Deodar Cedar (雪松) - seamless tapered trunk + 11 tiers of feathery drooping needle-spray boughs
    bm = bmesh.new()
    _add_smooth_trunk(
        bm,
        [(0.0, 0.0, -0.05, 0.42), (0.01, -0.01, 0.8, 0.33), (0.03, -0.02, 4.5, 0.22), (-0.02, 0.02, 9.2, 0.10), (0.0, 0.0, 12.9, 0.025)],
        segments=10, mat_idx=0,
    )
    tiers = [
        (1.9, 3.25, 10), (2.9, 3.05, 10), (3.9, 2.82, 9), (4.9, 2.58, 9),
        (5.9, 2.30, 8), (6.9, 2.02, 8), (7.9, 1.72, 7), (8.9, 1.42, 7),
        (9.9, 1.12, 6), (10.8, 0.82, 5), (11.7, 0.52, 4),
    ]
    for idx_t, (zc, rad, n_boughs) in enumerate(tiers):
        # Small dark inner core so trunk never looks hollow
        _add_bm_ico(bm, (0.0, 0.0, zc + 0.1), (rad * 0.32, rad * 0.32, 0.55), subdivisions=1, mat_idx=1, jitter=0.15, rng=rng)
        for bi in range(n_boughs):
            ang = 2.0 * math.pi * bi / n_boughs + idx_t * 0.65 + rng.uniform(-0.14, 0.14)
            ca, sa = math.cos(ang), math.sin(ang)
            b_len = rad * rng.uniform(0.85, 1.12)
            p_mid = (ca * b_len * 0.52, sa * b_len * 0.52, zc - 0.16)
            if idx_t < 6:
                _add_branch_seg(bm, (0.0, 0.0, zc + 0.06), p_mid, 0.065, 0.025, segments=5, mat_idx=0)
            # Feathery needle-spray blades fanning along each drooping bough
            n_sprays = max(6, int(b_len * 4.2))
            for si in range(n_sprays):
                u = (si + 0.3) / n_sprays
                r_s = b_len * (0.22 + 0.82 * u)
                z_s = zc + 0.10 - 0.42 * (u ** 1.3) + rng.uniform(-0.12, 0.12)
                side_off = rng.uniform(-0.28, 0.28) * (1.0 - 0.35 * u)
                px = ca * r_s - sa * side_off
                py = sa * r_s + ca * side_off
                s_ang = ang + rng.uniform(-0.55, 0.55)
                d_vec = Vector((math.cos(s_ang), math.sin(s_ang), -0.32 + rng.uniform(-0.18, 0.22)))
                ll = rng.uniform(0.32, 0.54) * (1.05 - 0.3 * u)
                lw = rng.uniform(0.18, 0.30)
                mat_i = 2 if (u > 0.52 or idx_t >= 7) else 1
                _add_leaf_blade(bm, (px, py, z_s), d_vec, ll, lw, mat_i, roll=rng.uniform(-0.6, 0.6))
    # Feathery spire tip
    _add_leaf_cloud(bm, (0.0, 0.0, 12.55), (0.35, 0.35, 0.72), 26, 0.42, 0.22, 1, 2, rng, droop=-0.4, light_bias=0.7)
    trees["cedar"] = finalize_bmesh(
        "Proto_Tree_Cedar", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Cedar"], mats["Mat_Foliage_Cedar_Light"]],
        pcol, smooth=False,
    )

    # 2. Camphor Tree (香樟) - seamless flared trunk + 6 forked limbs + ~1000 crisp 3D leafy cluster blades
    bm = bmesh.new()
    _add_smooth_trunk(
        bm,
        [(0.0, 0.0, -0.05, 0.44), (0.02, 0.02, 0.65, 0.32), (0.05, 0.03, 1.8, 0.26), (0.02, -0.02, 3.15, 0.21)],
        segments=10, mat_idx=0,
    )
    limb_specs = [
        (0.20, 2.35, 5.1), (1.25, 2.25, 5.3), (2.30, 2.40, 5.0),
        (3.35, 2.20, 5.4), (4.40, 2.30, 5.1), (5.45, 2.15, 5.2),
    ]
    cloud_centers = [(0.0, 0.0, 6.7, 1.45, 0.80)]
    for ang, dist, top_z in limb_specs:
        ca, sa = math.cos(ang), math.sin(ang)
        p_elbow = (ca * dist * 0.54, sa * dist * 0.54, 4.05)
        p_end = (ca * dist, sa * dist, top_z)
        _add_branch_seg(bm, (0.02, -0.02, 2.95), p_elbow, 0.14, 0.085, segments=7, mat_idx=0)
        _add_branch_seg(bm, p_elbow, p_end, 0.085, 0.04, segments=6, mat_idx=0)
        cloud_centers.append((p_end[0], p_end[1], p_end[2] + 0.35, 1.25, 0.55))
        for da, z_off in ((-0.46, 0.55), (0.46, 0.72), (0.0, 1.15)):
            ang2 = ang + da
            p_sub = (math.cos(ang2) * dist * 1.05, math.sin(ang2) * dist * 1.05, top_z + z_off)
            _add_branch_seg(bm, p_elbow, p_sub, 0.06, 0.025, segments=5, mat_idx=0)
            cloud_centers.append((p_sub[0], p_sub[1], p_sub[2] + 0.20, 1.10, 0.65 if z_off > 0.6 else 0.45))

    # Recessed dark inner canopy core (small & hidden inside leaf clouds for rich depth)
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0
        _add_bm_ico(bm, (math.cos(a) * 1.15, math.sin(a) * 1.15, 5.35), (0.85, 0.85, 0.68), subdivisions=1, mat_idx=1, jitter=0.18, rng=rng)
    _add_bm_ico(bm, (0.0, 0.0, 5.85), (1.15, 1.15, 0.85), subdivisions=1, mat_idx=1, jitter=0.15, rng=rng)

    # Rich fine-grained 3D leafy twig-cluster blades across all 25 branchlet clouds (~1,300 fine blades)
    for cx, cy, cz, rad, lb in cloud_centers:
        _add_leaf_cloud(bm, (cx, cy, cz), (rad, rad, rad * 0.82), 52, 0.32, 0.21, 1, 2, rng, droop=0.10, light_bias=lb)

    trees["camphor"] = finalize_bmesh(
        "Proto_Tree_Camphor", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Camphor"], mats["Mat_Foliage_Camphor_Light"]],
        pcol, smooth=False,
    )

    # 3. Weeping Willow (垂柳) - seamless leaning trunk + leafy crown + 42 delicate cascading leaf-strand garlands
    bm = bmesh.new()
    _add_smooth_trunk(
        bm,
        [(0.0, 0.0, -0.05, 0.40), (0.08, 0.02, 0.9, 0.30), (0.22, 0.05, 2.3, 0.23), (0.45, -0.05, 4.3, 0.13)],
        segments=10, mat_idx=0,
    )
    for ang in (0.3, 1.55, 2.8, 4.05, 5.3):
        p_tip = (0.40 + math.cos(ang) * 2.35, math.sin(ang) * 2.35, 5.35)
        _add_branch_seg(bm, (0.40, -0.04, 3.85), p_tip, 0.105, 0.038, segments=6, mat_idx=0)
        _add_leaf_cloud(bm, (p_tip[0], p_tip[1], p_tip[2] + 0.35), (1.15, 1.15, 0.85), 34, 0.46, 0.22, 1, 2, rng, droop=0.35, light_bias=0.6)
    _add_leaf_cloud(bm, (0.40, 0.0, 6.15), (1.55, 1.55, 0.95), 55, 0.48, 0.24, 1, 2, rng, droop=0.25, light_bias=0.7)
    # 42 delicate weeping garlands made of chained slender drooping willow leaves (NO thick tubes!)
    for i in range(42):
        ang = 2.0 * math.pi * i / 42.0 + rng.uniform(-0.07, 0.07)
        r = rng.uniform(1.65, 3.25)
        dx = 0.4 + math.cos(ang) * r
        dy = math.sin(ang) * r
        z_start = rng.uniform(4.85, 5.75)
        drape_len = rng.uniform(2.6, 4.2)
        n_leaves = 11
        # Hair-thin central stem + cascading slender pointed willow leaf blades
        for li in range(n_leaves):
            u = li / n_leaves
            lx = dx + math.cos(ang) * (0.18 * u) + rng.uniform(-0.08, 0.08)
            ly = dy + math.sin(ang) * (0.18 * u) + rng.uniform(-0.08, 0.08)
            lz = z_start - drape_len * u
            mat_i = 2 if (i + li) % 2 == 0 else 1
            for sgn in (-1.0, 1.0):
                d_vec = Vector((math.cos(ang + sgn * 0.6) * 0.28, math.sin(ang + sgn * 0.6) * 0.28, -0.95))
                _add_leaf_blade(bm, (lx, ly, lz), d_vec, rng.uniform(0.38, 0.56), rng.uniform(0.11, 0.16), mat_i, roll=rng.uniform(-1.2, 1.2))
    trees["willow"] = finalize_bmesh(
        "Proto_Tree_Willow", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Willow"], mats["Mat_Foliage_Willow_Light"]],
        pcol, smooth=False,
    )

    # 4. Flowering Magnolia / Cherry (玉兰/樱花) - crooked trunk + 480 airy delicate blossom petal clusters
    bm = bmesh.new()
    _add_smooth_trunk(
        bm,
        [(0.0, 0.0, -0.05, 0.23), (0.02, 0.02, 0.8, 0.17), (0.05, 0.04, 1.9, 0.12)],
        segments=8, mat_idx=0,
    )
    blossom_pts = [(0.05, 0.04, 4.35, 1.05)]
    for ang in (0.3, 1.55, 2.8, 4.05, 5.3):
        ca, sa = math.cos(ang), math.sin(ang)
        p1 = (ca * 0.95, sa * 0.95, 3.05)
        p2 = (ca * 1.85, sa * 1.85, 4.05)
        _add_branch_seg(bm, (0.05, 0.04, 1.8), p1, 0.085, 0.045, segments=6, mat_idx=0)
        _add_branch_seg(bm, p1, p2, 0.045, 0.022, segments=5, mat_idx=0)
        blossom_pts.append((p1[0], p1[1], p1[2] + 0.2, 0.85))
        blossom_pts.append((p2[0], p2[1], p2[2] + 0.15, 0.95))
    for bx, by, bz, brad in blossom_pts:
        _add_leaf_cloud(bm, (bx, by, bz), (brad, brad, brad * 0.72), 42, 0.36, 0.28, 1, 1, rng, droop=0.05, light_bias=0.5)
    trees["blossom"] = finalize_bmesh("Proto_Tree_Blossom", bm, [mats["Mat_Bark"], mats["Mat_Foliage_Blossom"]], pcol, smooth=False)

    # 5. Windmill Palm (棕榈) - seamless slender trunk + 16 gracefully arching ribbed palm fronds
    bm = bmesh.new()
    _add_smooth_trunk(
        bm,
        [(0.0, 0.0, -0.05, 0.27), (0.03, 0.0, 1.4, 0.21), (0.05, 0.0, 2.9, 0.17), (0.0, 0.0, 4.55, 0.14)],
        segments=10, mat_idx=0,
    )
    for i in range(16):
        ang = 2.0 * math.pi * i / 16.0 + rng.uniform(-0.07, 0.07)
        ca, sa = math.cos(ang), math.sin(ang)
        elev = 0.55 if i % 2 == 0 else 0.18
        p_mid = (ca * 0.95, sa * 0.95, 4.55 + elev * 0.75)
        p_tip = (ca * 1.85, sa * 1.85, 4.45 + elev * 0.35 - 0.32)
        _add_branch_seg(bm, (0.0, 0.0, 4.42), p_mid, 0.04, 0.025, segments=5, mat_idx=1)
        for lf in (-2, -1, 0, 1, 2):
            l_ang = ang + lf * 0.24
            lx = p_mid[0] + math.cos(l_ang) * 0.95
            ly = p_mid[1] + math.sin(l_ang) * 0.95
            lz = p_tip[2] - abs(lf) * 0.08
            _add_branch_seg(bm, p_mid, (lx, ly, lz), 0.085, 0.014, segments=4, mat_idx=1 if lf % 2 == 0 else 2)
    trees["palm"] = finalize_bmesh(
        "Proto_Tree_Palm", bm,
        [mats["Mat_Bark"], mats["Mat_Foliage_Cedar"], mats["Mat_Foliage_Cedar_Light"]],
        pcol, smooth=True,
    )

    # 6. Clipped Round Shrub (黄杨球) - dark inner core + 300 fine tiny 3D leafy blades
    bm = bmesh.new()
    _add_bm_ico(bm, (0.0, 0.0, 0.52), (0.55, 0.55, 0.45), subdivisions=1, mat_idx=0, jitter=0.12, rng=rng)
    _add_leaf_cloud(bm, (0.0, 0.0, 0.55), (0.78, 0.78, 0.56), 300, 0.18, 0.12, 0, 1, rng, droop=0.05, light_bias=0.6)
    trees["shrub_round"] = finalize_bmesh(
        "Proto_Shrub_Round", bm,
        [mats["Mat_Foliage_Camphor"], mats["Mat_Foliage_Camphor_Light"]],
        pcol, smooth=False,
    )

    # 7. Manicured Dark-Burgundy Shrub (红叶石楠球, for entrance parterre — replaces jagged boulder)
    bm = bmesh.new()
    _add_bm_ico(bm, (0.0, 0.0, 0.62), (0.72, 0.72, 0.55), subdivisions=2, mat_idx=0, jitter=0.06, rng=rng)
    _add_leaf_cloud(bm, (0.0, 0.0, 0.66), (0.95, 0.95, 0.68), 340, 0.18, 0.13, 0, 0, rng, droop=0.06, light_bias=0.5)
    trees["shrub_burgundy"] = finalize_bmesh(
        "Proto_Shrub_Burgundy", bm,
        [mats["Mat_Foliage_Burgundy"]],
        pcol, smooth=False,
    )

    return trees


def create_prop_prototypes(mats: dict) -> dict[str, bpy.types.Object]:
    """Create reusable campus site-furniture and rooftop prototypes."""
    pcol = _make_prototype_collection()
    props: dict[str, bpy.types.Object] = {}

    # 1. Ornate Chinese Multi-Globe Palace Lamppost (金色雕花灯冠 + 6 弯臂白球 + 顶球, matches gate photo)
    bm = bmesh.new()
    # Stepped antique bronze pedestal & tapered shaft
    _add_bm_cyl(bm, (0, 0, 0.14), 0.30, 0.26, 0.28, segments=12, mat_idx=0)
    _add_bm_cyl(bm, (0, 0, 0.56), 0.22, 0.15, 0.56, segments=12, mat_idx=0)
    _add_bm_cyl(bm, (0, 0, 2.55), 0.115, 0.085, 3.45, segments=12, mat_idx=0)
    # Decorative gold collar rings along shaft
    _add_bm_cyl(bm, (0, 0, 0.86), 0.18, 0.18, 0.09, segments=12, mat_idx=2)
    _add_bm_cyl(bm, (0, 0, 4.18), 0.15, 0.22, 0.16, segments=12, mat_idx=2)
    # Iconic golden octagonal lantern crown basket (matches gate photo silhouette)
    _add_bm_cyl(bm, (0, 0, 4.60), 0.26, 0.36, 0.68, segments=8, mat_idx=2)
    _add_bm_cyl(bm, (0, 0, 4.98), 0.38, 0.24, 0.14, segments=8, mat_idx=2)
    # Vertical decorative ribs around the lantern crown
    for ri in range(8):
        ang = 2.0 * math.pi * ri / 8.0
        rx, ry = math.cos(ang) * 0.33, math.sin(ang) * 0.33
        _add_bm_box(bm, (rx, ry, 4.62), (0.045, 0.045, 0.72), 0, rot_euler=(0.0, 0.0, ang))
    # Top central pedestal + milky white top globe + finial
    _add_bm_cyl(bm, (0, 0, 5.14), 0.12, 0.10, 0.22, segments=10, mat_idx=3)
    _add_bm_ico(bm, (0, 0, 5.42), 0.24, subdivisions=2, mat_idx=1)
    _add_bm_cyl(bm, (0, 0, 5.66), 0.10, 0.02, 0.12, segments=8, mat_idx=2)
    # 6 graceful curved ivory-white scroll arms radiating outward with white milky globes
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        # Two-segment curved scroll arm (outward + upward sweep)
        p0 = (ca * 0.28, sa * 0.28, 4.45)
        p1 = (ca * 0.62, sa * 0.62, 4.62)
        p2 = (ca * 0.80, sa * 0.80, 4.96)
        _add_branch_seg(bm, p0, p1, 0.036, 0.030, segments=6, mat_idx=3)
        _add_branch_seg(bm, p1, p2, 0.030, 0.024, segments=6, mat_idx=3)
        # Small golden cup & milky white sphere globe
        _add_bm_cyl(bm, (p2[0], p2[1], p2[2] + 0.04), 0.08, 0.11, 0.08, segments=10, mat_idx=2)
        _add_bm_ico(bm, (p2[0], p2[1], p2[2] + 0.22), 0.18, subdivisions=2, mat_idx=1)
        # Inner upper tier 3 smaller globes for full rich floral cluster
        if i % 2 == 0:
            p3 = (ca * 0.46, sa * 0.46, 5.16)
            _add_branch_seg(bm, (ca * 0.26, sa * 0.26, 4.92), p3, 0.026, 0.020, segments=6, mat_idx=3)
            _add_bm_ico(bm, (p3[0], p3[1], p3[2] + 0.16), 0.145, subdivisions=2, mat_idx=1)
    props["bronze_lamp"] = finalize_bmesh(
        "Proto_Bronze_Lamp", bm,
        [mats["Mat_Bronze_Lamp"], mats["Mat_Lamp_Globe"], mats["Mat_Gold_Sign"], mats["Mat_White_Sign"]],
        pcol, smooth=True,
    )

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

    # 7. Low-poly Parked Cars (3 muted realistic colors for staff parking lot & SW hall apron)
    for cname, mat_key in (("car_silver", "Mat_Car_Silver"), ("car_dark", "Mat_Car_Dark"), ("car_white", "Mat_Car_White")):
        bm = bmesh.new()
        # Lower body chassis (4.4m x 1.8m)
        _add_bm_box(bm, (0.0, 0.0, 0.58), (1.80, 4.40, 0.68), 0)
        # Upper cabin + tinted windows
        _add_bm_box(bm, (0.0, -0.15, 1.15), (1.52, 2.25, 0.54), 1)
        _add_bm_box(bm, (0.0, -0.15, 1.42), (1.46, 2.00, 0.08), 0)  # roof panel
        # 4 dark wheels
        for wx in (-0.86, 0.86):
            for wy in (-1.35, 1.35):
                _add_bm_cyl(bm, (wx, wy, 0.32), 0.32, 0.32, 0.22, segments=10, mat_idx=2, rot_euler=(0.0, math.pi * 0.5, 0.0))
        props[cname] = finalize_bmesh(
            f"Proto_{cname}", bm,
            [mats[mat_key], mats["Mat_Glass_Teal"], mats["Mat_Black_Iron"]],
            pcol,
        )

    # 8. Campus E-Bike / Bicycle (for teal carport & gate)
    bm = bmesh.new()
    for wy in (-0.52, 0.52):
        _add_bm_cyl(bm, (0.0, wy, 0.28), 0.28, 0.28, 0.09, segments=10, mat_idx=0, rot_euler=(0.0, math.pi * 0.5, 0.0))
    _add_bm_box(bm, (0.0, 0.0, 0.52), (0.34, 1.15, 0.28), 1)   # body deck
    _add_bm_box(bm, (0.0, -0.18, 0.72), (0.30, 0.45, 0.14), 0) # seat
    _add_bm_box(bm, (0.0, 0.42, 0.92), (0.58, 0.08, 0.08), 0)  # handlebar
    _add_bm_box(bm, (0.0, 0.42, 0.68), (0.08, 0.12, 0.52), 1)  # steering stem
    props["ebike"] = finalize_bmesh("Proto_EBike", bm, [mats["Mat_Black_Iron"], mats["Mat_Car_Silver"]], pcol)

    # 9. Track Stadium Floodlight Mast (14m pole + twin LED floodlight bank)
    bm = bmesh.new()
    _add_bm_cyl(bm, (0.0, 0.0, 0.45), 0.26, 0.20, 0.90, segments=10, mat_idx=0)
    _add_bm_cyl(bm, (0.0, 0.0, 7.20), 0.16, 0.09, 13.6, segments=10, mat_idx=1)
    _add_bm_box(bm, (0.0, 0.0, 14.0), (2.20, 0.16, 0.18), 1)  # crossbar
    for lx in (-0.68, 0.68):
        _add_bm_box(bm, (lx, 0.16, 14.15), (0.62, 0.28, 0.42), 1, rot_euler=(0.35, 0.0, 0.0))
        _add_bm_box(bm, (lx, 0.30, 14.12), (0.54, 0.05, 0.34), 2, rot_euler=(0.35, 0.0, 0.0))
    props["floodlight_pole"] = finalize_bmesh(
        "Proto_Floodlight_Pole", bm,
        [mats["Mat_Concrete_Dark"], mats["Mat_Galvanized_Metal"], mats["Mat_Lamp_Globe"]],
        pcol,
    )

    # 10. Freestanding Yellow-Backed Covered Campus Bulletin Board (黄色宣传栏, 慧馨楼/智馨楼 photos)
    bm = bmesh.new()
    for px in (-1.65, 1.65):
        _add_bm_box(bm, (px, 0.0, 1.25), (0.09, 0.09, 2.50), 0)
    _add_bm_box(bm, (0.0, 0.0, 2.52), (3.85, 0.82, 0.10), 0, rot_euler=(0.08, 0.0, 0.0))  # sloped rain canopy
    _add_bm_box(bm, (0.0, 0.0, 1.48), (3.20, 0.12, 1.38), 0)  # outer stainless/dark frame
    _add_bm_box(bm, (0.0, -0.05, 1.48), (3.04, 0.04, 1.22), 1)  # yellow notice board backing
    _add_bm_box(bm, (0.0, 0.05, 1.48), (3.04, 0.04, 1.22), 1)
    for div_x in (-0.76, 0.0, 0.76):
        _add_bm_box(bm, (div_x, 0.0, 1.48), (0.04, 0.14, 1.24), 0)
    props["bulletin_yellow"] = finalize_bmesh(
        "Proto_Bulletin_Yellow", bm,
        [mats["Mat_Window_Frame_Dark"], mats["Mat_Bulletin_Yellow"]],
        pcol,
    )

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
