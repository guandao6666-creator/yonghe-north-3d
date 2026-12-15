# 固始县永和高级中学（北永和 / 本部）Blender 高精度三维建模实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a modular, script-driven Blender 5.3.1 (`.blend`) architectural 3D model of 固始县永和高级中学（北永和 / 本部）calibrated to the `z=18` sub-meter satellite blueprint (`0.5053 m/px`) and 12 real campus photos, complete with Cycles OptiX PBR materials, 3D Chinese signage, instanced multi-species vegetation, and 6-angle verification renders.

**Architecture:** All geometry is generated deterministically in Blender 5.3.1 Python (`bpy` + `bmesh`) across 6 focused modules sharing one coordinate/style source of truth (`config.py`), one Cycles PBR material/sky library (`materials.py`), and one instanced asset library (`assets_common.py`). Each campus zone (`Z1` Gate/Ponds/Plaza, `Z2` Central Red-Brick Complex & Dome, `Z3` West 300m Track & SW Complex, `Z4+Z5` NE Halls/`和馨楼` & 12 North Dorms) builds cleanly into its own Blender Collection and is verified headlessly via `E:\blender.exe --background --python ...` before final assembly and 6-camera Cycles OptiX rendering (`build_campus.py` + `cameras_render.py`).

**Architecture Diagram:**

```mermaid
graph TD
    subgraph "Foundation"
        CFG[config.py\nSub-meter coords, specs, fonts] --> MAT[materials.py\nCycles PBR + Sky Worlds]
        CFG --> COM[assets_common.py\nbmesh builders, 3D text, trees, lamps, solar]
        MAT --> COM
    end
    subgraph "Campus Zones"
        COM --> Z1[zone_gate_plaza.py\nGate, Heart Ponds, Flag Plaza]
        COM --> Z2[zone_main_complex.py\nDexin Dome + 6 Red-Brick Wings]
        COM --> Z3[zone_sports_west.py\n300m Track, Rostrum, SW Hall]
        COM --> Z45[zone_north_living.py\nCanteen, Hexin, 12 Dorms, Walls]
    end
    subgraph "Assembly & Render"
        Z1 --> BUILD[build_campus.py]
        Z2 --> BUILD
        Z3 --> BUILD
        Z45 --> BUILD
        CAM[cameras_render.py\n6 Cameras + OptiX GPU] --> BUILD
        BUILD --> OUT[yonghe_north.blend + renders/*.png]
    end
```

**Tech Stack:** Blender 5.3.1 (`E:\blender.exe`), Python `bpy` & `bmesh`, Cycles `OPTIX` (`NVIDIA GeForce RTX 5060`), Windows system Chinese fonts (`simkai.ttf`, `Source Han Serif SC Heavy (TrueType).ttf`, `msyhbd.ttc`).

**Spec:** [yonghe_north_design.md](file:///C:/Users/1/.gemini/antigravity/brain/e3b2bb4f-1a59-4b11-8837-05e8ae7db112/yonghe_north_design.md)

## Global Constraints

- **Project root:** `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender` (initialize git repo inside Task 1).
- **Blender executable & version:** `E:\blender.exe` (**Blender 5.3.1**); all tests and builds run headlessly via `& "E:\blender.exe" --background --python <script.py>`.
- **Blender 5.3.1 Shader APIs:** `ShaderNodeTexSky.sky_type = 'MULTIPLE_SCATTERING'` (never `'NISHITA'`); dust property is `aerosol_density` (never `dust_density`); `Principled BSDF` uses `'Base Color'`, `'Metallic'`, `'Roughness'`, `'IOR'`, `'Transmission Weight'`, `'Coat Weight'`, `'Normal'`, `'Emission Color'`, `'Emission Strength'`.
- **World coordinate system:** `1 BU = 1.0 m`; origin `(0, 0, 0)` = pixel `(442, 1024)` on `yonghe_north_z18_grid.jpg`; `+X` East, `+Y` North, `+Z` Up (`Z = 0.0` campus ground); `px_to_xy(px, py) -> ((px - 442) * 0.5053, (1024 - py) * 0.5053)`.
- **Exact signage text (must load Windows Chinese fonts with zero missing-glyph boxes):**
  - Gate wall (`simkai.ttf`): `固始永和高级中学` + signature `姜春云题`
  - Flagpole plinth (`msyhbd.ttc`): `永怀梦想  和衷共济`
  - `德馨楼` 2F slogan (`Source Han Serif SC Heavy (TrueType).ttf`): `走精品教育之路` / `创百年永和名校`
  - Vertical gold plaques (`Source Han Serif SC Heavy (TrueType).ttf`): `德馨楼`, `慧馨楼`, `智馨楼`, `知理楼`, `知行楼`, `永馨楼`, `致馨楼`, `和馨楼`
- **No flat-box buildings:** Every building must have recessed window openings, frames/glass, dark interior backing slabs (no sky bleed-through), parapet/roof detail, and ground plinth. High-repetition elements (trees, solar water heaters, lotus pads, bollards, lamps, dorm balconies/windows) must share Mesh Data blocks (instancing) to keep viewport fast.

## Review Focus

- **Blender 5.3.1 headless exit-code masking:** Blender exits 0 even when a Python script raises an uncaught exception unless `--python-exit-code 1` is passed; every test & build command must pass `--python-exit-code 1`.
- **Chinese font glyph extrusion & zero-size text:** Loading a missing font path or converting curve-to-mesh before font update can yield empty text meshes; Task 2's test asserts non-zero bounding-box width/height/thickness on every Chinese sign mesh.
- **Z-fighting on coplanar ground layers (roads, plazas, ponds, track lanes, court lines):** Overlapping planes at `Z = 0.0` flicker in Cycles; every surface layer must use explicit stepped elevation offsets (`road -0.15`, `pond water -0.25`, `ground 0.0`, `plaza +0.04`, `track +0.06`, `lane lines +0.075`). Task 3 & Task 5 tests assert distinct Z-bounds for overlapping horizontal layers.
- **Building overlap / collision between adjacent wings and roads:** Misaligned pixel-to-meter bounds could make `慧馨楼`/`智馨楼` clip into `德馨楼` or dorm rows clip into each other; Task 4 & Task 6 tests assert positive clearance gaps between parallel wing rows and dorm rows.
- **Cycles OptiX device activation & headless render crash:** On headless Windows, Cycles can silently fall back to CPU or fail if `scene.cycles.device = 'GPU'` is set without enabling the `OPTIX` device; Task 7's test verifies OptiX GPU activation and non-empty rendered PNGs for all 6 cameras.

---

### Task 1: Project Config, Coordinate Helpers & Cycles PBR Material / Sky Library

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\config.py`
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\materials.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_foundation.py`

**Interfaces:**
- Consumes: Blender 5.3.1 `bpy`, Windows system fonts in `C:\Windows\Fonts\`.
- Produces:
  - `config.py`:
    - `M_PER_PX = 0.5053`, `ORIGIN_PX = (442.0, 1024.0)`
    - `px_to_xy(px: float, py: float) -> tuple[float, float]`
    - `bbox_px_to_m(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float]` returning `(x_min, y_min, x_max, y_max)` in meters
    - `FONTS: dict[str, str]` with keys `'calligraphy'`, `'plaque'`, `'slogan'`
    - `ELEV: dict[str, float]` with keys `'road'`, `'water'`, `'pond_bed'`, `'ground'`, `'lawn'`, `'plaza'`, `'track'`, `'marking'`
    - `BUILDING_NAMES: dict[str, str]` mapping `'center'`, `'w1'`, `'e1'`, `'w2'`, `'e2'`, `'w3'`, `'e3'`, `'ne2'` to the exact Chinese names
    - `ZONES: dict[str, dict]` storing every shadow-corrected satellite pixel bbox and floor/height constant from Section 4 of `yonghe_north_design.md`
  - `materials.py`:
    - `create_material_library() -> dict[str, bpy.types.Material]` returning at least 18 named PBR materials (`Mat_RedBrick_Tile`, `Mat_RedBrick_Dark`, `Mat_Granite_Beige`, `Mat_Granite_Dark`, `Mat_Gold_Sign`, `Mat_White_Sign`, `Mat_Dome_Metal`, `Mat_Glass_Teal`, `Mat_Window_Frame`, `Mat_Interior_Dark`, `Mat_Plaster_White`, `Mat_Stainless_Steel`, `Mat_Bronze_Lamp`, `Mat_Rusty_Pergola`, `Mat_Track_Rubber`, `Mat_Turf_Green`, `Mat_Concrete_Light`, `Mat_Concrete_Dark`, `Mat_Asphalt`, `Mat_Water_Pond`, `Mat_Roof_Tile_Red`, `Mat_Roof_Grey`, `Mat_Flag_Red`, `Mat_Flag_Blue`, `Mat_Flag_Yellow`, `Mat_Foliage_Cedar`, `Mat_Foliage_Camphor`, `Mat_Foliage_Willow`, `Mat_Foliage_Blossom`, `Mat_Bark`, `Mat_Lotus_Leaf`, `Mat_Solar_Blue`, `Mat_Bulletin_Red`, `Mat_Black_Iron`)
    - `setup_worlds() -> tuple[bpy.types.World, bpy.types.World]` creating and setting `World_Afternoon` (active, `MULTIPLE_SCATTERING`, `sun_elevation=math.radians(28)`, `sun_rotation=math.radians(215)`, `aerosol_density=1.2`) and `World_Sunset` (`sun_elevation=math.radians(7)`, `sun_rotation=math.radians(255)`, `aerosol_density=2.5`)

- [ ] **Step 1: Initialize project directory, git repo, and write failing `tests/test_foundation.py`**

Initialize `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender` with `git init`, and create `tests/test_foundation.py` asserting:
- `px_to_xy(442, 1024) == (0.0, 0.0)`
- `bbox_px_to_m(404, 796, 474, 848)` yields width `~35.37 m` and depth `~26.28 m` (`y_min < y_max`, `x_min < x_max`)
- All font paths in `config.FONTS` exist on disk
- `config.ELEV['water'] < config.ELEV['ground'] < config.ELEV['plaza'] < config.ELEV['track'] < config.ELEV['marking']`
- `create_material_library()` creates all 34 named materials with valid `Principled BSDF` node links and zero broken nodes
- `setup_worlds()` creates `World_Afternoon` (active) and `World_Sunset`, both using `ShaderNodeTexSky` with `sky_type == 'MULTIPLE_SCATTERING'`

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_foundation.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'config'`)

- [ ] **Step 3: Implement `config.py` and `materials.py`**

Implement `config.py` with every shadow-corrected `z=18` pixel bounding box from `yonghe_north_design.md` Section 4 (including `Z0`, `Z1`, `Z2`, `Z3`, `Z4`, `Z5` — all 12 dorm bars `CN-1..CN-7`, `NW-1..NW-5`, twin heart ponds, dome center `(441, 832)` diameter `8.6 m`, flagpole `(440, 884)`).
Implement `materials.py` using procedural `ShaderNodeTexBrick` (240×60mm terracotta split tiles with dark grey mortar and Bump), granite speckled stone with panel grid lines, reflective teal glass (`Transmission Weight = 0.45`, `Roughness = 0.05`), metallic brushed gold, silver dome aluminum, rusty pergola metal, striped green turf, terracotta rubber track, dark emerald water with ripples, and both Blender 5.3.1 `MULTIPLE_SCATTERING` sky worlds.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_foundation.py"`
Expected: Exit code 0, prints `PASS test_foundation`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add config.py materials.py tests/test_foundation.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: add campus config blueprint and Cycles PBR material library"
```

---

### Task 2: Reusable Architectural & Landscape Asset Library (`assets_common.py`)

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\assets_common.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_assets_common.py`

**Interfaces:**
- Consumes: `config.FONTS`, `materials.create_material_library()`.
- Produces in `assets_common.py`:
  - `get_or_create_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection`
  - `create_box(name: str, center: tuple[float, float, float], size: tuple[float, float, float], mat: bpy.types.Material, col: bpy.types.Collection, bevel: float = 0.0) -> bpy.types.Object`
  - `create_cylinder(name: str, center: tuple[float, float, float], radius: float, height: float, segments: int, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object`
  - `create_3d_text(name: str, text: str, font_key: str, size: float, extrude: float, location: tuple[float, float, float], rotation_deg: tuple[float, float, float], mat: bpy.types.Material, col: bpy.types.Collection, vertical: bool = False, spacing: float = 1.05, align_x: str = 'CENTER') -> bpy.types.Object` — loads Chinese font, converts to mesh with real depth & bevel, asserts non-empty geometry
  - `build_stair_tower(name: str, center_x: float, center_y: float, width: float, depth: float, floors: int, floor_h: float, mats: dict, col: bpy.types.Collection, front_facing: str = 'SOUTH', plaque_text: str = '', plaque_side: str = 'RIGHT') -> list[bpy.types.Object]` — builds the signature projecting red-brick stairwell shaft with recessed shadow neck, 0.9 m cantilevered flat roof slab (`挑檐帽`), paired narrow slit windows per floor, side 2×2 windows, and optional vertical gold 3D plaque
  - `build_open_corridor_wing(name: str, x_min: float, y_min: float, x_max: float, y_max: float, floors: int, floor_h: float, mats: dict, col: bpy.types.Collection, corridor_side: str = 'SOUTH', num_bays: int = 8) -> list[bpy.types.Object]` — builds a 5F red-brick wing with granite plinth, south open-corridor piers, 0.7 m red-brick spandrel beams, 4-bar horizontal stainless-steel pipe railings, recessed white inner corridor wall, dark interior backing slabs, framed sliding windows on both facades, and roof parapet
  - `create_tree_prototypes(mats: dict) -> dict[str, bpy.types.Object]` — builds 5 low/mid-poly instancing prototypes stored in a hidden `_Prototypes` collection: `'cedar'`, `'camphor'`, `'willow'`, `'blossom'`, `'palm'`, plus `'shrub_round'`
  - `create_prop_prototypes(mats: dict) -> dict[str, bpy.types.Object]` — builds instancing prototypes: `'bronze_lamp'` (fluted post + 6 curved arms + frosted globes), `'solar_heater'` (angled rack + silver tank + blue vacuum tubes), `'lotus_pad'`, `'bollard'` (steel post + yellow band), `'stone_sphere'`
  - `place_instance(proto: bpy.types.Object, name: str, location: tuple[float, float, float], col: bpy.types.Collection, scale: tuple[float, float, float] = (1.0, 1.0, 1.0), rot_z: float = 0.0) -> bpy.types.Object` — shares `proto.data` (zero geometry duplication)

- [ ] **Step 1: Write failing `tests/test_assets_common.py`**

Assert:
- `create_3d_text("TestSign", "固始永和高级中学", "calligraphy", 0.9, 0.06, (0, 0, 2), (90, 0, 0), mats["Mat_Gold_Sign"], col)` produces a `MESH` object with `len(obj.data.vertices) > 500` and non-zero `dimensions.x > 3.0`, `dimensions.y > 0.04`, `dimensions.z > 0.5`.
- Vertical `create_3d_text("TestPlaque", "德馨楼", "plaque", 1.8, 0.08, ... , vertical=True)` has `dimensions.z > dimensions.x`.
- `build_stair_tower` produces cantilevered cap slab wider than shaft by `>= 1.4 m` on both X and Y.
- `build_open_corridor_wing` produces non-empty geometry whose bounding box matches `[x_min, x_max] × [y_min, y_max]` within `±0.5 m` and height `>= floors * floor_h`.
- `create_tree_prototypes` & `create_prop_prototypes` return all expected keys, and two `place_instance` calls share the exact same `obj.data` pointer (`inst1.data is inst2.data`).

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_assets_common.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'assets_common'`)

- [ ] **Step 3: Implement `assets_common.py`**

Use `bmesh` for clean manifold boxes/cylinders/window arrays/railings/rooftop caps, and multi-cluster icosphere/cone foliage canopies with tapered multi-branch trunks for realistic silhouettes under Cycles lighting.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_assets_common.py"`
Expected: Exit code 0, prints `PASS test_assets_common`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add assets_common.py tests/test_assets_common.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: add reusable bmesh architecture, 3D Chinese text, and instanced prop library"
```

---

### Task 3: Zone 1 — South Main Gate, Entry Axis, Twin Heart-Shaped Ponds & U-Shaped Flag Plaza

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\zone_gate_plaza.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone1_gate.py`

**Interfaces:**
- Consumes: `config` (`ZONES`, `ELEV`, `px_to_xy`, `bbox_px_to_m`), `materials.create_material_library`, `assets_common` (`get_or_create_collection`, `create_box`, `create_cylinder`, `create_3d_text`, `create_tree_prototypes`, `create_prop_prototypes`, `place_instance`).
- Produces:
  - `build_zone_gate_plaza(mats: dict, trees: dict, props: dict) -> bpy.types.Collection` creating collection `Z1_Gate_And_Plaza` containing:
    - Campus ground base (`Z = 0.0`) + South Beihuan Road (`Z = -0.15`, dashed lane lines, zebra crossings, curbs, tree-lined sidewalks)
    - Main Gate: left stepped beige-granite wall (`x ∈ [-23.2, -10.1]`, height `2.9 m` stepping to `4.5 m` inner pier with concave flared toe), 3D gold `固始永和高级中学` + `姜春云题`, 15 m stainless-steel scissor accordion gate, 15 bollards + 12 granite spheres on crosshatch apron, right stone-clad guardhouse (`x ∈ [11.1, 23.2]`) with 40° diagonal concrete/stone fin brace + recessed glazing + illuminated LED strip
    - Entry median: dual stone driveways flanking rectangular reflecting pool (`y ∈ [10, 21]`) and manicured boxwood hedge island (`y ∈ [23, 45.5]`, burgundy hemispherical shrub at north end)
    - **West & East Heart-Shaped Ponds** (parametric heart curve extruded as stone coping + recessed water plane at `Z = -0.25`; West pond populated with 120+ instanced lotus pads + blossoms; East pond clear reflective water; surrounding gardens with weeping willows, camphors, white magnolias behind gate wall, 8–10 bronze multi-globe lamps, and curving row of 5 red-framed bulletin boards along east driveway)
    - U-shaped Flag-Raising Plaza (`y ∈ [61.6, 88.9]`): dual-tone grey grid paving (`Z = +0.04`), stepped black-granite flagpole plinth centered at `(0.0, 70.7)` (`6.5 × 1.3 × 0.55 m`) with white raised 3D motto `永怀梦想  和衷共济` on its south face, 3 tapered silver flagpoles (18 m center + 15.5 m sides) with wavy flag meshes, and flanking conical deodar cedars

- [ ] **Step 1: Write failing `tests/test_zone1_gate.py`**

Assert:
- `Z1_Gate_And_Plaza` collection contains key named objects (`Gate_SignWall`, `Gate_Text_Title`, `Gate_Text_Signature`, `Gate_Scissor`, `Gate_Guardhouse`, `Pond_Heart_West`, `Pond_Heart_East`, `Plaza_FlagPlinth`, `Plaza_Text_Motto`, `Flagpole_Center`).
- `Pond_Heart_West` and `Pond_Heart_East` sit symmetrically on `-X` and `+X` sides of entry axis with water Z (`~ -0.25`) strictly below plaza Z (`+0.04`) and ground Z (`0.0`) (no Z-fighting).
- `Gate_Text_Title` and `Plaza_Text_Motto` are non-empty meshes positioned above ground (`z > 0.2`).
- At least 15 bollards, 12 stone spheres, 6 bronze lamps, and 40+ trees/lotus instances are created.

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone1_gate.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'zone_gate_plaza'`)

- [ ] **Step 3: Implement `zone_gate_plaza.py`**

Build parametric heart-shaped pond curb + recessed water geometry cleanly with `bmesh`, assemble the modern flat-stone gate and diagonal-fin guardhouse matching `hero-gate.jpg`/`gate.jpg`/`inscription.jpg`, and populate the entry axis, gardens, and U-shaped flagpole plaza matching `aerial-campus.jpg`.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone1_gate.py"`
Expected: Exit code 0, prints `PASS test_zone1_gate`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add zone_gate_plaza.py tests/test_zone1_gate.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: build Zone 1 main gate, twin heart-shaped ponds, and flag plaza"
```

---

### Task 4: Zone 2 — Central Red-Brick Complex (`德馨楼` + Dome, `慧馨楼`, `智馨楼`, Middle/Back Wings & Connectors)

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\zone_main_complex.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone2_complex.py`

**Interfaces:**
- Consumes: `config` (`ZONES`, `BUILDING_NAMES`, `bbox_px_to_m`), `materials`, `assets_common` (`build_stair_tower`, `build_open_corridor_wing`, `create_3d_text`, `create_box`, `create_cylinder`, `place_instance`).
- Produces:
  - `build_zone_main_complex(mats: dict, trees: dict) -> bpy.types.Collection` creating collection `Z2_Main_Complex` containing:
    - **`德馨楼` (`x ∈ [-17.7, +17.7], y ∈ [88.9, 115.2]`)**: 6F main block (`23.4 m`) with recessed 1F lobby (4 red-brick piers, 3 wide doorway bays, continuous dark charcoal lintel), 2F teal glass curtain wall carrying 2 horizontal lines of raised gold text (`走精品教育之路` / `创百年永和名校`), 3F–6F central glass strip with vertical gold `德馨楼` + 6F **semicircular multi-pane radial arched window**, flanking 2×2/3×3 window columns, recessed 7F brick penthouse (`26.8 m`), cylindrical red-brick drum with granite coping, and **`Ø8.6 m` 18-sector × 6-ring paneled silver geodesic observatory dome** reaching `~34.5 m`
    - **Flanking 5F Glazed Stair Connectors**: west (`x ∈ [-24.2, -17.7]`) & east (`x ∈ [+17.7, +24.2]`) full-height teal grid curtain walls with visible interior stair flights + slab bands
    - **Row 1 Front Wings**: `慧馨楼` (West, `x ∈ [-74.8, -18.7], y ∈ [63.7, 78.8]`) and `智馨楼` (East, `x ∈ [+15.2, +73.8], y ∈ [66.7, 82.9]`), each 5F open-corridor with 6F cantilevered outer stair tower + vertical gold name plaque, N-S inner courtyard return wing linking to `德馨楼`, and **weathered rusted open-grid steel rooftop pergola** (`9 × 2` bays on inner 1/3 of roof)
    - **Row 2 Middle Wings**: West (`永馨楼`) & East (`致馨楼`) 5F open-corridor bars (`y ∈ [108, 125]`) with outer stair towers + glazed courtyard connectors
    - **Row 3 Back Wings**: `知理楼` (West, `y ∈ [146, 164]`) & `知行楼` (East, `y ∈ [146, 164]`) 5F open-corridor bars with signature cantilevered stair towers, vertical gold plaques (`知理楼` on broad end gable matching `zhili.jpg`, `知行楼` beside paired stair slits matching `zhixing.jpg`), plus central N-S covered skybridge linking `德馨楼` to Row 3
    - **Inner Courtyards**: lush greenery, camphor/blossom/palm trees, walkways between Rows 1–2 and Rows 2–3, and the north inner park garden (`y ∈ [164, 210]`)

- [ ] **Step 1: Write failing `tests/test_zone2_complex.py`**

Assert:
- `Z2_Main_Complex` contains `Dexin_Main`, `Dexin_Dome`, `Dexin_ArchWindow`, `Dexin_Slogan_Top`, `Dexin_Slogan_Bottom`, `Dexin_Plaque`, `Huixin_Pergola`, `Zhixin_Pergola`, and vertical plaques for `慧馨楼`, `智馨楼`, `知理楼`, `知行楼`.
- `Dexin_Dome` top Z is in `[32.0, 36.5]` m and horizontal diameter is in `[7.8, 9.4]` m.
- Positive N-S courtyard clearance (`>= 20 m`) exists between Row 1 max-Y and Row 2 min-Y, and between Row 2 max-Y and Row 3 min-Y (no overlapping wing footprints).
- `Dexin_Main` X-bounds fit cleanly between West and East wing inner ends without gross body overlap.

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone2_complex.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'zone_main_complex'`)

- [ ] **Step 3: Implement `zone_main_complex.py`**

Construct `德馨楼`'s multi-tier facade, real radial semicircular arched window mullions, paneled hemispherical dome (18 vertical × 6 horizontal beveled metal panels), flanking glazed stair towers, both rusted steel rooftop pergolas, all 6 open-corridor red-brick wings, skybridge, and courtyard landscaping.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone2_complex.py"`
Expected: Exit code 0, prints `PASS test_zone2_complex`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add zone_main_complex.py tests/test_zone2_complex.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: build Zone 2 Dexin observatory dome hub and 6 red-brick teaching wings"
```

---

### Task 5: Zone 3 — West 300m Sports Track, Rostrum & SW Frontage Complex

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\zone_sports_west.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone3_sports.py`

**Interfaces:**
- Consumes: `config` (`ZONES`, `ELEV`, `bbox_px_to_m`), `materials`, `assets_common` (`get_or_create_collection`, `create_box`, `create_cylinder`, `place_instance`).
- Produces:
  - `build_zone_sports_west(mats: dict, trees: dict, props: dict) -> bpy.types.Collection` creating collection `Z3_Sports_And_West` containing:
    - **300 m Oval Running Track (`x ∈ [-167.8, -96.0], y ∈ [145.5, 284.0]`)**: red rubber stadium-oval surface (`Z = ELEV['track']`), west-side 100 m straight sprint chute extension, 7 crisp white lane stripe strips (`Z = ELEV['marking']`), white concrete inner & outer drainage curbs, green striped artificial turf infield (`46.5 × 70.7 m` + curved D-zones) with white football pitch lines, penalty boxes, center circle, and 2 tubular steel goal frames
    - **West Rostrum (`主席台`)**: stepped concrete terrace along west edge (`x ∈ [-181.9, -168.8]`) with centered red-brick/stone rostrum (`y ∈ [207, 230]`), cantilevered roof canopy, and railings
    - **Track Perimeter Fence & Screen**: `0.4 m` red-brick curb wall topped with `1.7 m` black vertical-picket wrought-iron fence around the east/south track edge + mature deciduous tree row screening the track from teaching wings
    - **SW Concrete Assembly & Court Plaza (`x ∈ [-178.9, -88.9], y ∈ [63.7, 142.5]`)**: concrete slab (`Z = ELEV['plaza']`) with painted outdoor basketball/volleyball court lines and backboards
    - **SW Frontage Building (`x ∈ [-172.8, -83.9], y ∈ [13.1, 40.4]`)**: 4–5F (`16.0 m`) multi-bay building with red-brick plinth & south entrance portico, regular recessed grid windows, light-grey flat roof with parapet wall & rooftop utility penthouse

- [ ] **Step 1: Write failing `tests/test_zone3_sports.py`**

Assert:
- `Z3_Sports_And_West` contains `Track_Surface`, `Track_Lanes`, `Track_Infield_Turf`, `Track_Rostrum`, `Track_Fence`, `SW_Plaza`, `SW_Frontage_Building`.
- `Track_Lanes` min-Z strictly exceeds `Track_Surface` max-Z (zero Z-fighting).
- `Track_Surface` spans `~71.8 m` E-W and `~138.5 m` N-S within `±3 m`.
- `SW_Frontage_Building` height is in `[14.5, 18.0]` m and sits south of `SW_Plaza` with no overlap.

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone3_sports.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'zone_sports_west'`)

- [ ] **Step 3: Implement `zone_sports_west.py`**

Build exact stadium-oval track and concentric white lane loops using parametric `bmesh` rings, add the west 100 m chute, striped turf infield with white soccer markings & goals, west rostrum + canopy, black picket fence on brick curb, SW plaza, and SW frontage building.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone3_sports.py"`
Expected: Exit code 0, prints `PASS test_zone3_sports`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add zone_sports_west.py tests/test_zone3_sports.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: build Zone 3 300m running track, rostrum, and SW complex"
```

---

### Task 6: Zone 4 & 5 — NE Canteen / `和馨楼`, 12 North Dormitory Bars, Perimeter Walls & Internal Road Network

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\zone_north_living.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone45_living.py`

**Interfaces:**
- Consumes: `config` (`ZONES`, `ELEV`, `BUILDING_NAMES`, `bbox_px_to_m`), `materials`, `assets_common` (`get_or_create_collection`, `create_box`, `create_3d_text`, `place_instance`).
- Produces:
  - `build_zone_north_living(mats: dict, trees: dict, props: dict) -> bpy.types.Collection` creating collections `Z4_NE_Halls` and `Z5_North_Dorms_And_Roads` containing:
    - **NE-1 South Square Hall (`学生食堂`, `53.6 × 51.5 m`, 3F `13.5 m`)**: red-brick square perimeter with grand stepped west/south entrance, wide dark-framed dining-hall glazing, recessed flat grey roof deck with red-brick parapet
    - **NE-2 North Square Hall (`和馨楼`, `55.6 × 54.6 m`, 5F `19.5 m`)**: red-brick courtyard hall incorporating `corridor.jpg`'s tall semicircular arched central multi-pane window, recessed attic vents, projecting window bays, and vertical 3D gold **`和馨楼`** plaque
    - **NE-3/4/5 North Twin Bars + Green Sports Court**: two 5F red-ridge E-W bars (`~71 × 20.5 m`) flanking the bright green NE sports court (`71.8 × 41.4 m`)
    - **12 North Dormitory Bars (`CN-1..CN-7` + `NW-1..NW-5`)**: 6F (`20.4 m`) dark red-brick E-W bars featuring recessed south-facing white-walled open balconies + stainless guardrails + sliding balcony doors, north corridor windows, pitched red-brown roof ridges along the north half, flat grey service decks packed with instanced solar water heaters (`solar_heater` prototype), and stairwell projections
    - **Far-North Perimeter Bar (`243.6 × 23.2 m`, 3 segments, 4–5F)**
    - **Campus Internal Road Spine & Perimeter Walls**: central N-S boulevard (`x ∈ [-22, -9]`), west dorm service road, east-west cross lanes, `2.4 m` perimeter brick/iron walls along west/north/east boundaries, and avenue camphor tree rows

- [ ] **Step 1: Write failing `tests/test_zone45_living.py`**

Assert:
- `Z4_NE_Halls` contains `NE1_Canteen`, `NE2_Hexin`, `NE2_Hexin_Plaque`, `NE2_Hexin_ArchWindow`, `NE4_SportsCourt`.
- `Z5_North_Dorms_And_Roads` contains all 7 `Dorm_CN_1`..`Dorm_CN_7` and all 5 `Dorm_NW_1`..`Dorm_NW_5` plus `North_Perimeter_Bar` and `Campus_Perimeter_Walls`.
- Adjacent dorm bars in both `CN` and `NW` columns maintain positive N-S courtyard clearance (`>= 10 m`, zero overlap).
- At least 100 instanced `solar_heater` objects exist on dorm roofs sharing the same Mesh Data.

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone45_living.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'zone_north_living'`)

- [ ] **Step 3: Implement `zone_north_living.py`**

Build a parameterized `build_dorm_bar(...)` helper for the 12 dormitories (true recessed white balconies, railings, windows, pitched red ridge, and instanced rooftop solar arrays), build `NE1_Canteen` and `NE2_Hexin` (with arched window and vertical gold `和馨楼`), NE twin bars + green court, far-north perimeter bar, internal roads, and campus perimeter walls + tree lines.

- [ ] **Step 4: Run test to verify it passes**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_zone45_living.py"`
Expected: Exit code 0, prints `PASS test_zone45_living`

- [ ] **Step 5: Commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add zone_north_living.py tests/test_zone45_living.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: build Zone 4/5 NE halls, Hexin Building, 12 north dorms, and perimeter"
```

---

### Task 7: Master Assembly, Cycles OptiX 6-Camera Suite & Visual Inspection Renders

**Files:**
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\cameras_render.py`
- Create: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\build_campus.py`
- Test: `C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_full_campus.py`

**Interfaces:**
- Consumes: `config`, `materials`, `assets_common`, `zone_gate_plaza`, `zone_main_complex`, `zone_sports_west`, `zone_north_living`.
- Produces:
  - `cameras_render.py`:
    - `configure_cycles_optix(scene: bpy.types.Scene, samples: int = 96, res_x: int = 1920, res_y: int = 1080) -> str` — enables Cycles + OptiX (`NVIDIA GeForce RTX 5060`), denoiser (`OPENIMAGEDENOISE`), AgX/Filmic view transform (if available), returns active compute backend name
    - `setup_cameras() -> list[bpy.types.Object]` — creates 6 targeted cameras in collection `Cameras`:
      1. `Cam_01_Aerial_South` (high drone view from south looking north across gate, twin heart ponds, red-brick complex, dome, track, and north dorms — matches `aerial-gate.jpg`)
      2. `Cam_02_Main_Gate` (eye-level view from Beihuan Road framing `固始永和高级中学 · 姜春云题`, bollards, guardhouse, and `德馨楼` dome in background — matches `hero-gate.jpg`)
      3. `Cam_03_Dexin_Plaza` (elevated courtyard view framing U-plaza, flagpole plinth `永怀梦想 和衷共济`, `德馨楼` slogans/dome, and `慧馨楼`/`智馨楼` pergolas — matches `aerial-campus.jpg`)
      4. `Cam_04_Teaching_Wings` (low 3/4 view along red-brick open corridors, cantilevered stair towers, and vertical gold plaques — matches `zhili.jpg`/`zhixing.jpg`)
      5. `Cam_05_Sports_Track` (southwest perspective over 300 m red track, green infield, rostrum, black iron fence, and teaching wings beyond — matches `track.jpg`)
      6. `Cam_06_Top_Orthographic` (pure orthographic top-down master plan render matching `yonghe_north_z18_campus.jpg` for 1:1 footprint audit)
    - `render_all_cameras(cameras: list[bpy.types.Object], output_dir: str, samples: int = 96, res_x: int = 1600, res_y: int = 900) -> list[str]`
  - `build_campus.py`:
    - `build_full_campus(save_path: str, render_dir: str | None = None, samples: int = 96) -> str` — resets scene cleanly, runs all 5 zone builders, configures Cycles OptiX + 6 cameras, packs external data if needed, saves `yonghe_north.blend`, and optionally renders all 6 verification PNGs. CLI entry point supports `--skip-render`, `--samples N`, `--res WxH`.

- [ ] **Step 1: Write failing `tests/test_full_campus.py`**

Assert:
- `build_full_campus` creates `yonghe_north.blend` (`> 2 MB`) containing all expected top-level Collections (`Z1_Gate_And_Plaza`, `Z2_Main_Complex`, `Z3_Sports_And_West`, `Z4_NE_Halls`, `Z5_North_Dorms_And_Roads`, `Cameras`).
- `configure_cycles_optix` activates `'OPTIX'` (or `'CUDA'` fallback) and sets `scene.cycles.device == 'GPU'`.
- All 6 cameras exist and rendering a quick verification pass (`samples=32, 1280x720`) outputs 6 non-empty PNG files (`> 50 KB` each) into `renders/`.

- [ ] **Step 2: Run test to verify it fails**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_full_campus.py"`
Expected: FAIL (`ModuleNotFoundError: No module named 'build_campus'`)

- [ ] **Step 3: Implement `cameras_render.py` and `build_campus.py`**

Implement GPU OptiX configuration, look-at camera helper, all 6 architectural cameras, and the clean one-command master builder `build_campus.py`.

- [ ] **Step 4: Run full build + test + high-res 6-angle render**

Run: `& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\tests\test_full_campus.py"`
Then run production render pass:
`& "E:\blender.exe" --background --python-exit-code 1 --python "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender\build_campus.py" -- --samples 96 --res 1920x1080`
Expected: `yonghe_north.blend` saved + 6 crisp `1920×1080` PNG renders in `renders/`.

- [ ] **Step 5: Visual inspection & polish pass (via subagent to preserve context hygiene)**

Inspect all 6 renders (`Cam_01` through `Cam_06`) against the reference photos (`aerial-gate.jpg`, `hero-gate.jpg`, `aerial-campus.jpg`, `zhili.jpg`, `track.jpg`, `yonghe_north_z18_campus.jpg`). Fix any visual defect (misplaced text, floating/clipping mesh, dark glass/exposure, camera framing), re-render affected angles, and confirm clean output.

- [ ] **Step 6: Final commit**

```powershell
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" add cameras_render.py build_campus.py tests/test_full_campus.py
git -C "C:\Users\1\.gemini\antigravity\scratch\yonghe-north-blender" commit -m "feat: assemble full North Yonghe campus and Cycles OptiX render suite"
```
