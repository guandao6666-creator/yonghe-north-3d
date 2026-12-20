"""Export yonghe_north.blend to a web-optimized Draco-compressed .glb for Three.js."""
import os
import sys
import bpy

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(PROJECT_ROOT, "yonghe_north.blend")
OUT_GLB = os.path.join(PROJECT_ROOT, "web", "public", "models", "campus.glb")


def export_campus_glb() -> None:
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    # Remove prototype helper collection objects from export (only export placed instances & scene meshes)
    proto_col = bpy.data.collections.get("_Prototypes")
    if proto_col is not None:
        for obj in list(proto_col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(proto_col)

    # Remove cameras/lights so Three.js manages its own optimized lighting & sky
    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Ensure every material has a clean base_color readable by glTF exporter (even procedural brick/noise shaders)
    # Extract primary swatch color from Mix / Brick / Principled nodes so Three.js gets accurate base colors immediately
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        bc_in = bsdf.inputs.get("Base Color")
        if bc_in and bc_in.is_linked:
            # Find a representative color from linked brick/mix node and set it as default, then unlink procedural nodes
            # so glTF exports clean Principled PBR material properties (we re-apply crisp Canvas PBR textures in Three.js)
            col = None
            for n in nt.nodes:
                if n.type == "TEX_BRICK":
                    col = tuple(n.inputs["Color1"].default_value)
                    break
            if col is None:
                for n in nt.nodes:
                    if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA":
                        col = tuple(n.inputs["A"].default_value)
                        break
            if col is not None:
                for lnk in list(bc_in.links):
                    nt.links.remove(lnk)
                bc_in.default_value = col
        # Unlink procedural normal/roughness links cleanly so glTF doesn't bake blank maps
        for sock_name in ("Normal", "Roughness"):
            sock = bsdf.inputs.get(sock_name)
            if sock and sock.is_linked:
                for lnk in list(sock.links):
                    nt.links.remove(lnk)

    # Generate crisp 1m-per-unit box-projected UVs on unique meshes so Three.js PBR textures
    # (brick courses, granite pavers, roof membranes, lawn) tile accurately in meters!
    processed_meshes = set()
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.data in processed_meshes:
            continue
        mesh = obj.data
        processed_meshes.add(mesh)
        # Preserve handcrafted UVs on meshes that carry image-texture materials (e.g. Five-Star Red Flag)
        has_image_tex = any(
            m and m.use_nodes and m.node_tree and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)
            for m in mesh.materials
        )
        if has_image_tex and mesh.uv_layers:
            continue
        if not mesh.uv_layers:
            mesh.uv_layers.new(name="UVMap")
        uv_layer = mesh.uv_layers.active.data
        verts = mesh.vertices
        for poly in mesh.polygons:
            nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
            for li in poly.loop_indices:
                co = verts[mesh.loops[li].vertex_index].co
                if nz >= nx and nz >= ny:
                    uv_layer[li].uv = (co.x, co.y)
                elif ny >= nx:
                    uv_layer[li].uv = (co.x, co.z)
                else:
                    uv_layer[li].uv = (co.y, co.z)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    unique_meshes = len({o.data for o in mesh_objs})
    print(f"Exporting {len(mesh_objs)} mesh objects ({unique_meshes} unique meshes, {total_polys} instanced polys)...", flush=True)

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=False,
        export_apply=False,            # Preserve linked mesh instancing!
        export_yup=True,               # Standard glTF +Y up for Three.js
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
        export_cameras=False,
        export_lights=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
    )
    size_mb = os.path.getsize(OUT_GLB) / (1024 * 1024)
    print(f"EXPORTED GLB: {OUT_GLB} ({size_mb:.2f} MB)", flush=True)


if __name__ == "__main__":
    export_campus_glb()
