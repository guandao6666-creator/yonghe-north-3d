"""Cycles PBR material library and Blender 5.3.1 sky worlds for North Yonghe High School."""
import math
import bpy
import numpy as np


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node, bpy.types.Node]:
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_brick_shader(
    name: str,
    col1: tuple,
    col2: tuple,
    mortar: tuple,
    scale: float,
    brick_w: float,
    row_h: float,
    mortar_size: float,
    roughness: float,
    bump_strength: float,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    # Map horizontal wall coordinate (X + Y) -> brick U and world height Z -> brick V
    # so brick courses ALWAYS run horizontally on N/S/E/W vertical walls!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = col1
    brick.inputs["Color2"].default_value = col2
    brick.inputs["Mortar"].default_value = mortar
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.5
    noise.inputs["Detail"].default_value = 6.0

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 0.28

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["B"].default_value = (0.76, 0.72, 0.70, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(brick.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _add_noise_pbr(
    name: str,
    base_col: tuple,
    alt_col: tuple,
    roughness: float,
    metallic: float = 0.0,
    noise_scale: float = 12.0,
    bump_strength: float = 0.08,
    coat: float = 0.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = base_col
    mix.inputs["B"].default_value = alt_col

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_simple_pbr(
    name: str,
    color: tuple,
    roughness: float = 0.5,
    metallic: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.45,
    coat: float = 0.0,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat, _, bsdf, _ = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    if transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _build_china_flag_material() -> bpy.types.Material:
    """Create a GB 12982-2004 compliant Five-Star Red Flag (五星红旗) PBR fabric material
    with an embedded, anti-aliased 1200x800 packed image texture."""
    img_name = "Tex_China_Flag"
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])

    w, h = 1200, 800
    # Grid coords: gx in [0, 30] left->right, gy in [0, 20] top->bottom
    xs = (np.arange(w, dtype=np.float32) + 0.5) / w * 30.0
    ys = (1.0 - (np.arange(h, dtype=np.float32) + 0.5) / h) * 20.0
    gx, gy = np.meshgrid(xs, ys)

    # Standard 5 stars: (cx, cy, R, theta0) in (x-right, y-down) coordinates
    stars = [
        (5.0, 5.0, 3.0, -math.pi * 0.5),
        (10.0, 2.0, 1.0, math.atan2(5.0 - 2.0, 5.0 - 10.0)),
        (12.0, 4.0, 1.0, math.atan2(5.0 - 4.0, 5.0 - 12.0)),
        (12.0, 7.0, 1.0, math.atan2(5.0 - 7.0, 5.0 - 12.0)),
        (10.0, 9.0, 1.0, math.atan2(5.0 - 9.0, 5.0 - 10.0)),
    ]
    sin36 = math.sin(math.radians(36.0))
    r_in_ratio = math.sin(math.radians(18.0)) / math.sin(math.radians(54.0))
    sector = 2.0 * math.pi / 5.0
    half_sector = math.pi / 5.0

    star_mask = np.zeros((h, w), dtype=np.float32)
    aa_w = 0.035  # smooth anti-aliasing edge width in grid units
    for cx, cy, R, theta0 in stars:
        dx = gx - cx
        dy = gy - cy
        r = np.hypot(dx, dy)
        ang = np.arctan2(dy, dx)
        rel = np.mod(ang - theta0, sector)
        phi = np.abs(rel - half_sector)
        phi = half_sector - phi  # 0 at tip, 36 deg at inner valley
        r_in = R * r_in_ratio
        r_edge = (R * r_in * sin36) / (r_in * np.sin(half_sector - phi) + R * np.sin(phi) + 1e-7)
        cov = np.clip((r_edge - r) / aa_w + 0.5, 0.0, 1.0)
        star_mask = np.maximum(star_mask, cov)

    # Rich authentic China Flag red & bright golden-yellow stars (calibrated for AgX sunlight)
    red_rgb = np.array([0.74, 0.032, 0.022], dtype=np.float32)
    gold_rgb = np.array([0.99, 0.78, 0.00], dtype=np.float32)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = red_rgb[None, None, :] * (1.0 - star_mask[:, :, None]) + gold_rgb[None, None, :] * star_mask[:, :, None]

    img = bpy.data.images.new(img_name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat, nt, bsdf, _ = _new_mat("Mat_Flag_Red")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # Subtle woven polyester/silk fabric grain & slight translucency
    n_fab = nt.nodes.new("ShaderNodeTexNoise")
    n_fab.inputs["Scale"].default_value = 90.0
    n_fab.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["UV"], n_fab.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(n_fab.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    return mat


def create_material_library() -> dict[str, bpy.types.Material]:
    """Build and return the complete Cycles PBR material library (drone-calibrated)."""
    mats: dict[str, bpy.types.Material] = {}

    # 1. Rich maroon-terracotta split-tile brick (calibrated to gate.jpg / zhili.jpg)
    mats["Mat_RedBrick_Tile"] = _add_brick_shader(
        "Mat_RedBrick_Tile",
        col1=(0.165, 0.030, 0.024, 1.0),
        col2=(0.112, 0.020, 0.018, 1.0),
        mortar=(0.052, 0.048, 0.046, 1.0),
        scale=3.8,
        brick_w=0.48,
        row_h=0.14,
        mortar_size=0.016,
        roughness=0.56,
        bump_strength=0.28,
    )
    # Slightly darker weathered maroon-brown brick for north dormitories & canteens
    mats["Mat_RedBrick_Dark"] = _add_brick_shader(
        "Mat_RedBrick_Dark",
        col1=(0.130, 0.026, 0.022, 1.0),
        col2=(0.088, 0.018, 0.016, 1.0),
        mortar=(0.044, 0.042, 0.042, 1.0),
        scale=3.8,
        brick_w=0.48,
        row_h=0.14,
        mortar_size=0.016,
        roughness=0.62,
        bump_strength=0.28,
    )

    # 2. Stone cladding & Cream institutional facades
    mats["Mat_Granite_Beige"] = _add_brick_shader(
        "Mat_Granite_Beige",
        col1=(0.36, 0.34, 0.30, 1.0),
        col2=(0.30, 0.28, 0.25, 1.0),
        mortar=(0.15, 0.145, 0.14, 1.0),
        scale=0.85,
        brick_w=1.2,
        row_h=0.65,
        mortar_size=0.012,
        roughness=0.42,
        bump_strength=0.14,
    )
    mats["Mat_Granite_Dark"] = _add_noise_pbr(
        "Mat_Granite_Dark",
        base_col=(0.022, 0.024, 0.028, 1.0),
        alt_col=(0.042, 0.045, 0.050, 1.0),
        roughness=0.18,
        noise_scale=28.0,
        bump_strength=0.04,
        coat=0.45,
    )
    mats["Mat_Cream_Facade"] = _add_noise_pbr(
        "Mat_Cream_Facade",
        base_col=(0.66, 0.64, 0.58, 1.0),
        alt_col=(0.58, 0.56, 0.51, 1.0),
        roughness=0.70,
        noise_scale=6.0,
        bump_strength=0.06,
    )
    mats["Mat_Terracotta_Rim"] = _add_noise_pbr(
        "Mat_Terracotta_Rim",
        base_col=(0.34, 0.095, 0.065, 1.0),
        alt_col=(0.26, 0.070, 0.048, 1.0),
        roughness=0.45,
        noise_scale=14.0,
        bump_strength=0.08,
    )

    # 3. Metals & Signage
    mats["Mat_Gold_Sign"] = _add_simple_pbr(
        "Mat_Gold_Sign", (0.85, 0.56, 0.14, 1.0), roughness=0.20, metallic=0.96, coat=0.2
    )
    mats["Mat_White_Sign"] = _add_simple_pbr(
        "Mat_White_Sign", (0.94, 0.94, 0.92, 1.0), roughness=0.25, metallic=0.15
    )
    # Silvery/blue-gray metallic geodesic observatory dome (gate.jpg / drone #03)
    mats["Mat_Dome_Metal"] = _add_noise_pbr(
        "Mat_Dome_Metal",
        base_col=(0.58, 0.62, 0.67, 1.0),
        alt_col=(0.48, 0.52, 0.57, 1.0),
        roughness=0.30,
        metallic=0.68,
        noise_scale=6.0,
        bump_strength=0.04,
        coat=0.25,
    )
    mats["Mat_Stainless_Steel"] = _add_simple_pbr(
        "Mat_Stainless_Steel", (0.76, 0.78, 0.80, 1.0), roughness=0.22, metallic=0.95
    )
    # Warm antique bronze/gold fluted shaft for gate & plaza palace lamps (gate.jpg)
    mats["Mat_Bronze_Lamp"] = _add_simple_pbr(
        "Mat_Bronze_Lamp", (0.48, 0.36, 0.18, 1.0), roughness=0.28, metallic=0.82, coat=0.15
    )
    mats["Mat_Lamp_Globe"] = _add_simple_pbr(
        "Mat_Lamp_Globe", (0.98, 0.94, 0.85, 1.0), roughness=0.18, emission_strength=1.5
    )
    mats["Mat_Rusty_Pergola"] = _add_noise_pbr(
        "Mat_Rusty_Pergola",
        base_col=(0.24, 0.085, 0.048, 1.0),
        alt_col=(0.14, 0.055, 0.035, 1.0),
        roughness=0.72,
        metallic=0.50,
        noise_scale=6.0,
        bump_strength=0.14,
    )
    mats["Mat_Black_Iron"] = _add_simple_pbr(
        "Mat_Black_Iron", (0.04, 0.042, 0.046, 1.0), roughness=0.38, metallic=0.82
    )
    mats["Mat_AC_White"] = _add_simple_pbr(
        "Mat_AC_White", (0.74, 0.74, 0.72, 1.0), roughness=0.52, metallic=0.15
    )
    mats["Mat_LED_Screen"] = _add_simple_pbr(
        "Mat_LED_Screen", (0.015, 0.018, 0.022, 1.0), roughness=0.14, coat=0.65
    )
    mats["Mat_Sign_Green"] = _add_simple_pbr(
        "Mat_Sign_Green", (0.022, 0.14, 0.062, 1.0), roughness=0.36
    )
    mats["Mat_Sign_Blue"] = _add_simple_pbr(
        "Mat_Sign_Blue", (0.028, 0.22, 0.56, 1.0), roughness=0.32
    )
    mats["Mat_Carport_Teal"] = _add_simple_pbr(
        "Mat_Carport_Teal", (0.075, 0.36, 0.40, 1.0), roughness=0.30, coat=0.35
    )
    mats["Mat_Roof_Blue"] = _add_simple_pbr(
        "Mat_Roof_Blue", (0.08, 0.30, 0.62, 1.0), roughness=0.40, metallic=0.35
    )

    # 4. Glazing, Frames & Walls (sleek dark anodized aluminum mullions + deep reflective glass)
    mats["Mat_Glass_Teal"] = _add_simple_pbr(
        "Mat_Glass_Teal",
        (0.012, 0.048, 0.075, 1.0),
        roughness=0.03,
        metallic=0.38,
        transmission=0.14,
        ior=1.52,
        coat=1.0,
    )
    mats["Mat_Window_Frame"] = _add_simple_pbr(
        "Mat_Window_Frame", (0.20, 0.22, 0.24, 1.0), roughness=0.30, metallic=0.72
    )
    mats["Mat_Window_Frame_Dark"] = _add_simple_pbr(
        "Mat_Window_Frame_Dark", (0.06, 0.068, 0.076, 1.0), roughness=0.28, metallic=0.78
    )
    mats["Mat_Interior_Dark"] = _add_simple_pbr(
        "Mat_Interior_Dark", (0.055, 0.06, 0.068, 1.0), roughness=0.85
    )
    mats["Mat_Plaster_White"] = _add_noise_pbr(
        "Mat_Plaster_White",
        base_col=(0.64, 0.62, 0.58, 1.0),
        alt_col=(0.56, 0.54, 0.51, 1.0),
        roughness=0.72,
        noise_scale=10.0,
        bump_strength=0.05,
    )
    mats["Mat_Lintel_Dark"] = _add_simple_pbr(
        "Mat_Lintel_Dark", (0.025, 0.028, 0.032, 1.0), roughness=0.28, coat=0.25
    )

    # 5. Sports, Paving, Roads & Water
    mats["Mat_Track_Rubber"] = _add_noise_pbr(
        "Mat_Track_Rubber",
        base_col=(0.24, 0.042, 0.032, 1.0),
        alt_col=(0.18, 0.032, 0.024, 1.0),
        roughness=0.84,
        noise_scale=35.0,
        bump_strength=0.12,
    )
    # Striped green athletic turf
    turf_mat, nt, bsdf, _ = _new_mat("Mat_Turf_Green")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 0.25
    mix_t = nt.nodes.new("ShaderNodeMix")
    mix_t.data_type = "RGBA"
    mix_t.inputs["A"].default_value = (0.042, 0.165, 0.035, 1.0)
    mix_t.inputs["B"].default_value = (0.065, 0.215, 0.048, 1.0)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_t.inputs["Factor"])
    nt.links.new(mix_t.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["Mat_Turf_Green"] = turf_mat

    # Patterned granite/concrete plaza pavers with subtle tile grid & weathering
    paver_mat, nt, bsdf, _ = _new_mat("Mat_Concrete_Light")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick_p = nt.nodes.new("ShaderNodeTexBrick")
    brick_p.offset = 0.5
    brick_p.inputs["Color1"].default_value = (0.37, 0.365, 0.345, 1.0)
    brick_p.inputs["Color2"].default_value = (0.30, 0.295, 0.278, 1.0)
    brick_p.inputs["Mortar"].default_value = (0.16, 0.158, 0.152, 1.0)
    brick_p.inputs["Scale"].default_value = 0.55
    brick_p.inputs["Brick Width"].default_value = 1.0
    brick_p.inputs["Row Height"].default_value = 0.65
    brick_p.inputs["Mortar Size"].default_value = 0.010
    noise_p = nt.nodes.new("ShaderNodeTexNoise")
    noise_p.inputs["Scale"].default_value = 0.20
    noise_p.inputs["Detail"].default_value = 5.0
    mix_p = nt.nodes.new("ShaderNodeMix")
    mix_p.data_type = "RGBA"
    mix_p.blend_type = "MULTIPLY"
    mix_p.inputs["B"].default_value = (0.78, 0.78, 0.76, 1.0)
    map_p = nt.nodes.new("ShaderNodeMapRange")
    map_p.inputs["To Min"].default_value = 0.0
    map_p.inputs["To Max"].default_value = 0.35
    bump_p = nt.nodes.new("ShaderNodeBump")
    bump_p.inputs["Strength"].default_value = 0.10
    bump_p.inputs["Distance"].default_value = 0.015
    nt.links.new(tc.outputs["Object"], brick_p.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_p.inputs["Vector"])
    nt.links.new(noise_p.outputs["Fac"], map_p.inputs["Value"])
    nt.links.new(map_p.outputs["Result"], mix_p.inputs["Factor"])
    nt.links.new(brick_p.outputs["Color"], mix_p.inputs["A"])
    nt.links.new(mix_p.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(brick_p.outputs["Fac"], bump_p.inputs["Height"])
    nt.links.new(bump_p.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.80
    mats["Mat_Concrete_Light"] = paver_mat
    mats["Mat_Concrete_Dark"] = _add_noise_pbr(
        "Mat_Concrete_Dark",
        base_col=(0.18, 0.18, 0.175, 1.0),
        alt_col=(0.14, 0.14, 0.138, 1.0),
        roughness=0.84,
        noise_scale=5.0,
        bump_strength=0.08,
    )
    mats["Mat_Asphalt"] = _add_noise_pbr(
        "Mat_Asphalt",
        base_col=(0.052, 0.054, 0.058, 1.0),
        alt_col=(0.034, 0.036, 0.040, 1.0),
        roughness=0.88,
        noise_scale=22.0,
        bump_strength=0.14,
    )
    # Dark olive-emerald reflecting pool & heart pond water (realistic sky reflection, not swimming-pool cyan)
    mats["Mat_Water_Pond"] = _add_noise_pbr(
        "Mat_Water_Pond",
        base_col=(0.012, 0.042, 0.024, 1.0),
        alt_col=(0.008, 0.030, 0.018, 1.0),
        roughness=0.03,
        noise_scale=18.0,
        bump_strength=0.025,
        coat=0.95,
    )
    mats["Mat_Water_EastPond"] = _add_noise_pbr(
        "Mat_Water_EastPond",
        base_col=(0.018, 0.058, 0.022, 1.0),
        alt_col=(0.012, 0.042, 0.016, 1.0),
        roughness=0.04,
        noise_scale=16.0,
        bump_strength=0.03,
        coat=0.90,
    )
    mats["Mat_Court_Turquoise"] = _add_simple_pbr(
        "Mat_Court_Turquoise", (0.032, 0.24, 0.22, 1.0), roughness=0.74
    )
    mats["Mat_Court_Terracotta"] = _add_simple_pbr(
        "Mat_Court_Terracotta", (0.34, 0.088, 0.058, 1.0), roughness=0.74
    )
    mats["Mat_Marking_Yellow"] = _add_simple_pbr(
        "Mat_Marking_Yellow", (0.78, 0.56, 0.05, 1.0), roughness=0.55
    )

    # 6. Roofs (realistic weathered bitumen membrane with seam bands & stained concrete), Flags, Bulletin, Solar
    # Procedural weathered tar roof with subtle waterproofing membrane seams & damp patches (works in EEVEE + Cycles)
    tar_mat, nt, bsdf, _ = _new_mat("Mat_Roof_Tar")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.85
    wave.inputs["Distortion"].default_value = 0.25
    wave.inputs["Detail"].default_value = 2.0
    noise_lg = nt.nodes.new("ShaderNodeTexNoise")
    noise_lg.inputs["Scale"].default_value = 0.14
    noise_lg.inputs["Detail"].default_value = 6.0
    noise_lg.inputs["Roughness"].default_value = 0.65
    noise_sm = nt.nodes.new("ShaderNodeTexNoise")
    noise_sm.inputs["Scale"].default_value = 4.5
    noise_sm.inputs["Detail"].default_value = 8.0
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.042, 0.044, 0.048, 1.0)
    mix_col.inputs["B"].default_value = (0.088, 0.090, 0.094, 1.0)
    mix_seam = nt.nodes.new("ShaderNodeMix")
    mix_seam.data_type = "RGBA"
    mix_seam.inputs["B"].default_value = (0.028, 0.030, 0.033, 1.0)
    mix_seam.inputs["Factor"].default_value = 0.30
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.68
    map_r.inputs["To Max"].default_value = 0.94
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_lg.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_sm.inputs["Vector"])
    nt.links.new(noise_lg.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], mix_seam.inputs["A"])
    nt.links.new(wave.outputs["Fac"], mix_seam.inputs["Factor"])
    nt.links.new(mix_seam.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise_lg.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise_sm.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["Mat_Roof_Tar"] = tar_mat

    mats["Mat_Roof_Tile_Red"] = _add_noise_pbr(
        "Mat_Roof_Tile_Red",
        base_col=(0.24, 0.062, 0.042, 1.0),
        alt_col=(0.17, 0.045, 0.032, 1.0),
        roughness=0.66,
        noise_scale=18.0,
        bump_strength=0.16,
    )
    # Weathered concrete roof with expansion joint grid & rain-stain variation
    rg_mat, nt, bsdf, _ = _new_mat("Mat_Roof_Grey")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick_g = nt.nodes.new("ShaderNodeTexBrick")
    brick_g.offset = 0.0
    brick_g.inputs["Color1"].default_value = (0.28, 0.285, 0.275, 1.0)
    brick_g.inputs["Color2"].default_value = (0.23, 0.235, 0.228, 1.0)
    brick_g.inputs["Mortar"].default_value = (0.11, 0.112, 0.110, 1.0)
    brick_g.inputs["Scale"].default_value = 0.28
    brick_g.inputs["Brick Width"].default_value = 1.0
    brick_g.inputs["Row Height"].default_value = 1.0
    brick_g.inputs["Mortar Size"].default_value = 0.012
    noise_g = nt.nodes.new("ShaderNodeTexNoise")
    noise_g.inputs["Scale"].default_value = 0.22
    noise_g.inputs["Detail"].default_value = 6.0
    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.blend_type = "MULTIPLY"
    mix_g.inputs["B"].default_value = (0.72, 0.72, 0.70, 1.0)
    map_g = nt.nodes.new("ShaderNodeMapRange")
    map_g.inputs["To Min"].default_value = 0.0
    map_g.inputs["To Max"].default_value = 0.45
    bump_g = nt.nodes.new("ShaderNodeBump")
    bump_g.inputs["Strength"].default_value = 0.14
    bump_g.inputs["Distance"].default_value = 0.02
    nt.links.new(tc.outputs["Object"], brick_g.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_g.inputs["Vector"])
    nt.links.new(noise_g.outputs["Fac"], map_g.inputs["Value"])
    nt.links.new(map_g.outputs["Result"], mix_g.inputs["Factor"])
    nt.links.new(brick_g.outputs["Color"], mix_g.inputs["A"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(brick_g.outputs["Fac"], bump_g.inputs["Height"])
    nt.links.new(bump_g.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["Mat_Roof_Grey"] = rg_mat

    # Galvanized sheet metal & muted industrial HVAC housing materials
    mats["Mat_Galvanized_Metal"] = _add_noise_pbr(
        "Mat_Galvanized_Metal",
        base_col=(0.56, 0.58, 0.60, 1.0),
        alt_col=(0.44, 0.46, 0.49, 1.0),
        roughness=0.38,
        metallic=0.82,
        noise_scale=12.0,
        bump_strength=0.05,
    )
    mats["Mat_HVAC_BlueGrey"] = _add_noise_pbr(
        "Mat_HVAC_BlueGrey",
        base_col=(0.14, 0.24, 0.34, 1.0),
        alt_col=(0.10, 0.18, 0.26, 1.0),
        roughness=0.45,
        metallic=0.45,
        noise_scale=8.0,
        bump_strength=0.04,
    )
    mats["Mat_HVAC_SteelDark"] = _add_noise_pbr(
        "Mat_HVAC_SteelDark",
        base_col=(0.16, 0.17, 0.18, 1.0),
        alt_col=(0.11, 0.12, 0.13, 1.0),
        roughness=0.48,
        metallic=0.72,
        noise_scale=10.0,
        bump_strength=0.05,
    )
    mats["Mat_Flag_Red"] = _build_china_flag_material()
    mats["Mat_Flag_Blue"] = _add_simple_pbr("Mat_Flag_Blue", (0.03, 0.24, 0.52, 1.0), roughness=0.72)
    mats["Mat_Flag_Yellow"] = _add_simple_pbr("Mat_Flag_Yellow", (0.75, 0.55, 0.08, 1.0), roughness=0.72)
    mats["Mat_Solar_Blue"] = _add_simple_pbr(
        "Mat_Solar_Blue", (0.02, 0.06, 0.20, 1.0), roughness=0.14, metallic=0.35, coat=0.7
    )
    mats["Mat_Bulletin_Red"] = _add_simple_pbr(
        "Mat_Bulletin_Red", (0.45, 0.03, 0.025, 1.0), roughness=0.38, metallic=0.25
    )

    # 7. Vegetation & Soil/Lawn (two-scale organic lawn turf + sunlit natural foliage)
    lawn_mat, nt, bsdf, _ = _new_mat("Mat_Lawn_Grass")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.14
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.58
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 14.0
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.70
    mix_macro = nt.nodes.new("ShaderNodeMix")
    mix_macro.data_type = "RGBA"
    mix_macro.inputs["A"].default_value = (0.042, 0.128, 0.026, 1.0)
    mix_macro.inputs["B"].default_value = (0.095, 0.215, 0.048, 1.0)
    mix_micro = nt.nodes.new("ShaderNodeMix")
    mix_micro.data_type = "RGBA"
    mix_micro.inputs["B"].default_value = (0.032, 0.095, 0.020, 1.0)
    map_micro = nt.nodes.new("ShaderNodeMapRange")
    map_micro.inputs["To Min"].default_value = 0.0
    map_micro.inputs["To Max"].default_value = 0.35
    bump_l = nt.nodes.new("ShaderNodeBump")
    bump_l.inputs["Strength"].default_value = 0.22
    bump_l.inputs["Distance"].default_value = 0.03
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], mix_macro.inputs["Factor"])
    nt.links.new(n_micro.outputs["Fac"], map_micro.inputs["Value"])
    nt.links.new(map_micro.outputs["Result"], mix_micro.inputs["Factor"])
    nt.links.new(mix_macro.outputs["Result"], mix_micro.inputs["A"])
    nt.links.new(mix_micro.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(n_micro.outputs["Fac"], bump_l.inputs["Height"])
    nt.links.new(bump_l.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.92
    mats["Mat_Lawn_Grass"] = lawn_mat
    mats["Mat_Foliage_Cedar"] = _add_noise_pbr(
        "Mat_Foliage_Cedar",
        base_col=(0.018, 0.072, 0.028, 1.0),
        alt_col=(0.034, 0.108, 0.040, 1.0),
        roughness=0.82,
        noise_scale=16.0,
        bump_strength=0.20,
    )
    mats["Mat_Foliage_Cedar_Light"] = _add_noise_pbr(
        "Mat_Foliage_Cedar_Light",
        base_col=(0.038, 0.125, 0.044, 1.0),
        alt_col=(0.058, 0.160, 0.056, 1.0),
        roughness=0.76,
        noise_scale=16.0,
        bump_strength=0.18,
    )
    mats["Mat_Foliage_Camphor"] = _add_noise_pbr(
        "Mat_Foliage_Camphor",
        base_col=(0.026, 0.095, 0.024, 1.0),
        alt_col=(0.048, 0.140, 0.034, 1.0),
        roughness=0.76,
        noise_scale=12.0,
        bump_strength=0.18,
    )
    mats["Mat_Foliage_Camphor_Light"] = _add_noise_pbr(
        "Mat_Foliage_Camphor_Light",
        base_col=(0.056, 0.175, 0.042, 1.0),
        alt_col=(0.090, 0.225, 0.054, 1.0),
        roughness=0.70,
        noise_scale=14.0,
        bump_strength=0.16,
    )
    mats["Mat_Foliage_Willow"] = _add_noise_pbr(
        "Mat_Foliage_Willow",
        base_col=(0.055, 0.165, 0.036, 1.0),
        alt_col=(0.095, 0.225, 0.052, 1.0),
        roughness=0.76,
        noise_scale=14.0,
        bump_strength=0.14,
    )
    mats["Mat_Foliage_Willow_Light"] = _add_noise_pbr(
        "Mat_Foliage_Willow_Light",
        base_col=(0.095, 0.235, 0.055, 1.0),
        alt_col=(0.135, 0.280, 0.072, 1.0),
        roughness=0.72,
        noise_scale=16.0,
        bump_strength=0.12,
    )
    mats["Mat_Foliage_Blossom"] = _add_noise_pbr(
        "Mat_Foliage_Blossom",
        base_col=(0.68, 0.56, 0.60, 1.0),
        alt_col=(0.78, 0.68, 0.72, 1.0),
        roughness=0.70,
        noise_scale=15.0,
        bump_strength=0.10,
    )
    mats["Mat_Foliage_Burgundy"] = _add_noise_pbr(
        "Mat_Foliage_Burgundy",
        base_col=(0.15, 0.022, 0.042, 1.0),
        alt_col=(0.10, 0.015, 0.030, 1.0),
        roughness=0.78,
        noise_scale=18.0,
        bump_strength=0.14,
    )
    mats["Mat_Lotus_Leaf"] = _add_noise_pbr(
        "Mat_Lotus_Leaf",
        base_col=(0.085, 0.24, 0.058, 1.0),
        alt_col=(0.058, 0.18, 0.042, 1.0),
        roughness=0.58,
        noise_scale=18.0,
        bump_strength=0.08,
    )
    mats["Mat_Bark"] = _add_noise_pbr(
        "Mat_Bark",
        base_col=(0.14, 0.095, 0.068, 1.0),
        alt_col=(0.09, 0.062, 0.044, 1.0),
        roughness=0.88,
        noise_scale=16.0,
        bump_strength=0.22,
    )
    # Extra campus life & architectural materials (car paints, basketball rim, muted context blocks)
    mats["Mat_Car_Silver"] = _add_simple_pbr("Mat_Car_Silver", (0.58, 0.60, 0.63, 1.0), roughness=0.18, metallic=0.80, coat=0.9)
    mats["Mat_Car_Dark"] = _add_simple_pbr("Mat_Car_Dark", (0.045, 0.052, 0.065, 1.0), roughness=0.16, metallic=0.65, coat=0.95)
    mats["Mat_Car_White"] = _add_simple_pbr("Mat_Car_White", (0.78, 0.79, 0.78, 1.0), roughness=0.20, metallic=0.15, coat=0.9)
    mats["Mat_Rim_Orange"] = _add_simple_pbr("Mat_Rim_Orange", (0.76, 0.18, 0.03, 1.0), roughness=0.35, metallic=0.60)
    mats["Mat_Context_Wall"] = _add_noise_pbr(
        "Mat_Context_Wall",
        base_col=(0.56, 0.54, 0.50, 1.0),
        alt_col=(0.46, 0.44, 0.41, 1.0),
        roughness=0.80,
        noise_scale=3.0,
        bump_strength=0.05,
    )
    # Photo-referenced architectural materials (green bleachers, frosted polycarbonate canopy, yellow bulletin, blue posters)
    mats["Mat_Bleacher_Green"] = _add_noise_pbr(
        "Mat_Bleacher_Green",
        base_col=(0.17, 0.28, 0.18, 1.0),
        alt_col=(0.12, 0.21, 0.13, 1.0),
        roughness=0.84,
        noise_scale=6.0,
        bump_strength=0.10,
    )
    mats["Mat_Polycarbonate"] = _add_simple_pbr(
        "Mat_Polycarbonate",
        (0.84, 0.87, 0.84, 1.0),
        roughness=0.28,
        metallic=0.05,
        coat=0.65,
    )
    mats["Mat_Bulletin_Yellow"] = _add_simple_pbr(
        "Mat_Bulletin_Yellow",
        (0.76, 0.62, 0.14, 1.0),
        roughness=0.52,
    )
    mats["Mat_Poster_Blue"] = _add_simple_pbr(
        "Mat_Poster_Blue",
        (0.14, 0.36, 0.60, 1.0),
        roughness=0.35,
        coat=0.40,
    )
    # Realistic flamed/honed dark charcoal-black granite blocks with subtle X-Z stone seams & mineral mottling
    mat_gbg, nt_gbg, bsdf_gbg, _ = _new_mat("Mat_Gate_BlackGranite")
    tc_gbg = nt_gbg.nodes.new("ShaderNodeTexCoord")

    # Map Object (X + Y, Z) -> Brick (U, V) so both horizontal & vertical granite slab seams show on vertical faces
    sep_gbg = nt_gbg.nodes.new("ShaderNodeSeparateXYZ")
    add_xy_gbg = nt_gbg.nodes.new("ShaderNodeMath")
    add_xy_gbg.operation = "ADD"
    comb_gbg = nt_gbg.nodes.new("ShaderNodeCombineXYZ")
    nt_gbg.links.new(tc_gbg.outputs["Object"], sep_gbg.inputs["Vector"])
    nt_gbg.links.new(sep_gbg.outputs["X"], add_xy_gbg.inputs[0])
    nt_gbg.links.new(sep_gbg.outputs["Y"], add_xy_gbg.inputs[1])
    nt_gbg.links.new(add_xy_gbg.outputs["Value"], comb_gbg.inputs["X"])
    nt_gbg.links.new(sep_gbg.outputs["Z"], comb_gbg.inputs["Y"])

    # Stone block seams (ashlar cladding panels ~1.10m x 0.60m)
    brk_gbg = nt_gbg.nodes.new("ShaderNodeTexBrick")
    brk_gbg.offset = 0.0
    brk_gbg.inputs["Scale"].default_value = 0.90
    brk_gbg.inputs["Brick Width"].default_value = 1.10
    brk_gbg.inputs["Row Height"].default_value = 0.60
    brk_gbg.inputs["Mortar Size"].default_value = 0.007
    brk_gbg.inputs["Mortar Smooth"].default_value = 0.20
    brk_gbg.inputs["Color1"].default_value = (0.018, 0.020, 0.024, 1.0)
    brk_gbg.inputs["Color2"].default_value = (0.012, 0.014, 0.017, 1.0)
    brk_gbg.inputs["Mortar"].default_value = (0.006, 0.007, 0.008, 1.0)
    nt_gbg.links.new(comb_gbg.outputs["Vector"], brk_gbg.inputs["Vector"])

    # Medium-scale granite clouding / weathered mineral mottling
    n_cloud = nt_gbg.nodes.new("ShaderNodeTexNoise")
    n_cloud.inputs["Scale"].default_value = 2.6
    n_cloud.inputs["Detail"].default_value = 8.0
    n_cloud.inputs["Roughness"].default_value = 0.68
    nt_gbg.links.new(tc_gbg.outputs["Object"], n_cloud.inputs["Vector"])

    # Fine crystalline granite grain
    n_fine = nt_gbg.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 55.0
    n_fine.inputs["Detail"].default_value = 6.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt_gbg.links.new(tc_gbg.outputs["Object"], n_fine.inputs["Vector"])

    # Mix subtle charcoal-gray stone veining into deep black granite (stays authentically dark!)
    mr_cloud = nt_gbg.nodes.new("ShaderNodeMapRange")
    mr_cloud.inputs["From Min"].default_value = 0.35
    mr_cloud.inputs["From Max"].default_value = 0.75
    mr_cloud.inputs["To Min"].default_value = 0.0
    mr_cloud.inputs["To Max"].default_value = 0.55
    nt_gbg.links.new(n_cloud.outputs["Fac"], mr_cloud.inputs["Value"])

    mix_col1 = nt_gbg.nodes.new("ShaderNodeMix")
    mix_col1.data_type = "RGBA"
    mix_col1.inputs["B"].default_value = (0.048, 0.052, 0.058, 1.0)
    nt_gbg.links.new(mr_cloud.outputs["Result"], mix_col1.inputs["Factor"])
    nt_gbg.links.new(brk_gbg.outputs["Color"], mix_col1.inputs["A"])

    # Subtle mineral speckle brightness modulation (dark charcoal range only)
    mr_fine = nt_gbg.nodes.new("ShaderNodeMapRange")
    mr_fine.inputs["From Min"].default_value = 0.3
    mr_fine.inputs["From Max"].default_value = 0.8
    mr_fine.inputs["To Min"].default_value = 0.0
    mr_fine.inputs["To Max"].default_value = 0.25
    nt_gbg.links.new(n_fine.outputs["Fac"], mr_fine.inputs["Value"])

    mix_col2 = nt_gbg.nodes.new("ShaderNodeMix")
    mix_col2.data_type = "RGBA"
    mix_col2.inputs["B"].default_value = (0.068, 0.072, 0.078, 1.0)
    nt_gbg.links.new(mr_fine.outputs["Result"], mix_col2.inputs["Factor"])
    nt_gbg.links.new(mix_col1.outputs["Result"], mix_col2.inputs["A"])
    nt_gbg.links.new(mix_col2.outputs["Result"], bsdf_gbg.inputs["Base Color"])

    # Subtle roughness variation (honed/flamed semi-gloss granite sheen)
    mr_gbg = nt_gbg.nodes.new("ShaderNodeMapRange")
    mr_gbg.inputs["From Min"].default_value = 0.25
    mr_gbg.inputs["From Max"].default_value = 0.75
    mr_gbg.inputs["To Min"].default_value = 0.28
    mr_gbg.inputs["To Max"].default_value = 0.50
    nt_gbg.links.new(n_cloud.outputs["Fac"], mr_gbg.inputs["Value"])
    nt_gbg.links.new(mr_gbg.outputs["Result"], bsdf_gbg.inputs["Roughness"])
    bsdf_gbg.inputs["Coat Weight"].default_value = 0.18
    bsdf_gbg.inputs["Coat Roughness"].default_value = 0.32

    # Combined bump: slab mortar seams + mineral grain
    m_bump = nt_gbg.nodes.new("ShaderNodeMath")
    m_bump.operation = "MULTIPLY_ADD"
    m_bump.inputs[1].default_value = 0.45
    nt_gbg.links.new(n_fine.outputs["Fac"], m_bump.inputs[0])
    nt_gbg.links.new(brk_gbg.outputs["Fac"], m_bump.inputs[2])
    bump_gbg = nt_gbg.nodes.new("ShaderNodeBump")
    bump_gbg.inputs["Strength"].default_value = 0.18
    bump_gbg.inputs["Distance"].default_value = 0.016
    nt_gbg.links.new(m_bump.outputs["Value"], bump_gbg.inputs["Height"])
    nt_gbg.links.new(bump_gbg.outputs["Normal"], bsdf_gbg.inputs["Normal"])
    mats["Mat_Gate_BlackGranite"] = mat_gbg

    # Warm champagne-gold brushed metal for front gate calligraphy ('固始永和高级中学 / 姜春云题')
    mats["Mat_Gold_Calligraphy"] = _add_simple_pbr(
        "Mat_Gold_Calligraphy",
        (0.95, 0.82, 0.48, 1.0),
        roughness=0.20,
        metallic=0.88,
        coat=0.35,
    )
    # Soft lilac/purple flower cluster at foot of gate sign wall
    mats["Mat_Flower_Purple"] = _add_noise_pbr(
        "Mat_Flower_Purple",
        base_col=(0.48, 0.22, 0.46, 1.0),
        alt_col=(0.30, 0.12, 0.30, 1.0),
        roughness=0.72,
        noise_scale=32.0,
        bump_strength=0.14,
    )
    return mats


def _make_sky_world(
    name: str,
    sun_elev_deg: float,
    sun_rot_deg: float,
    aerosol: float,
    strength: float,
) -> bpy.types.World:
    if name in bpy.data.worlds:
        bpy.data.worlds.remove(bpy.data.worlds[name])
    world = bpy.data.worlds.new(name)
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (400, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (160, 0)
    bg.inputs["Strength"].default_value = strength
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-160, 0)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 1.0
    sky.sun_elevation = math.radians(sun_elev_deg)
    sky.sun_rotation = math.radians(sun_rot_deg)
    sky.altitude = 80.0
    sky.air_density = 1.15
    sky.aerosol_density = aerosol
    sky.ozone_density = 1.2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def setup_worlds() -> tuple[bpy.types.World, bpy.types.World]:
    """Create sunny afternoon (active) and golden sunset sky worlds for Blender 5.3.1."""
    w_afternoon = _make_sky_world(
        "World_Afternoon", sun_elev_deg=34.0, sun_rot_deg=212.0, aerosol=1.45, strength=0.095
    )
    w_sunset = _make_sky_world(
        "World_Sunset", sun_elev_deg=7.5, sun_rot_deg=255.0, aerosol=2.40, strength=0.14
    )
    bpy.context.scene.world = w_afternoon
    return w_afternoon, w_sunset
