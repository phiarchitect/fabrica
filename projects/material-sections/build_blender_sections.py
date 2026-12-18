"""Blender Cycles solid-material & section-cut comparison script.

Reads ``viewer/scene.json`` (exported from ``FoundationModel``) and builds true
3D procedural Cycles PBR materials for all 8 core architectural solids, comparing:
  1. ``shader_clip`` — Sealed-envelope ``Is Camera Ray`` shader clip (no light leaks,
     hollow backface terracotta poché).
  2. ``boolean_solid`` — True geometric Boolean solid slice (``EXACT``/``MANIFOLD``)
     exposing the 3D internal procedural solid shader on flat cut faces with real shadows.

Usage:
    blender -b --factory-startup --python build_blender_sections.py -- \
        --model tectonic_junction --mode boolean_solid --preset section_aa --samples 32
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import sys
from pathlib import Path
from typing import Any

PROJ_DIR = Path(__file__).resolve().parent
FAB_SRC = PROJ_DIR.parents[1] / "src"
if str(FAB_SRC) not in sys.path:
    sys.path.insert(0, str(FAB_SRC))

from phiarchitect.fabrica.blender_materials import (  # noqa: E402
    build_pacioli_wood_shader,
    golden_tone_seed,
)

DEFAULT_SCENE_JSON = PROJ_DIR / "viewer" / "scene.json"
DEFAULT_OUT_DIR = PROJ_DIR / "outputs" / "blender"


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Fabrica Blender Cycles section comparison")
    ap.add_argument("--scene-json", type=Path, default=DEFAULT_SCENE_JSON)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument(
        "--model",
        default="tectonic_junction",
        choices=("tectonic_junction", "material_coupons", "wood_samples"),
    )
    ap.add_argument(
        "--mode",
        default="boolean_solid",
        choices=("boolean_solid", "shader_clip", "both"),
    )
    ap.add_argument("--preset", default="section_aa")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--skip-render", action="store_true")
    return ap.parse_args(argv)


def _ensure_bpy() -> tuple[object, object, tuple[object, object, object]]:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

    return bpy, bmesh, (Matrix, Vector, Euler)


def _srgb_rgba(
    rgb: list[float] | tuple[float, ...],
    alpha: float = 1.0,
) -> tuple[float, float, float, float]:
    """Convert sRGB 0..1 triple from WebGL/IngeTrazo specs into linear Cycles RGBA."""
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (_lin(float(rgb[0])), _lin(float(rgb[1])), _lin(float(rgb[2])), float(alpha))


def _set_sock(node: object, names: tuple[str, ...], value: object) -> None:
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            try:
                sock.default_value = value
                return
            except (TypeError, ValueError):
                continue


def _new_mix_rgba(
    nt: object, fac_val: float = 0.5
) -> tuple[object, object, object, object, object]:
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.clamp_factor = True
    node.inputs[0].default_value = fac_val
    rgba_ins = [s for s in node.inputs if s.type == "RGBA"]
    rgba_out = next(s for s in node.outputs if s.type == "RGBA")
    return node, node.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def _build_3d_solid_material(
    bpy: object,
    mat_name: str,
    mat_spec: dict[str, Any],
    grain_axis: tuple[float, float, float],
    *,
    tone_seed: float = 0.5,
    clip_plane: tuple[tuple[float, float, float], float] | None = None,
) -> object:
    """Construct a true 3D object/world-space procedural Cycles material."""
    if mat_spec["solid_shader_kind"] == "timber_grain":
        return build_pacioli_wood_shader(
            bpy,
            mat_name,
            mat_spec,
            grain_axis,
            tone_seed=tone_seed,
            clip_plane=clip_plane,
        )

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    base = _srgb_rgba(mat_spec["base_color"])
    cut_col = _srgb_rgba(mat_spec["cut_color"])
    kind = mat_spec["solid_shader_kind"]

    _set_sock(bsdf, ("Roughness",), float(mat_spec["roughness"]))
    _set_sock(bsdf, ("Metallic",), float(mat_spec["metallic"]))
    _set_sock(bsdf, ("IOR",), float(mat_spec["ior"]))

    if kind == "concrete_aggregate":
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 42.0
        nt.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = _srgb_rgba((0.30, 0.31, 0.33))
        ramp.color_ramp.elements[1].position = 0.35
        ramp.color_ramp.elements[1].color = base
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    elif kind == "laminated_ply":
        from mathutils import Vector

        g = Vector(grain_axis).normalized()
        rot_quat = g.rotation_difference(Vector((0.0, 0.0, 1.0)))
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = rot_quat.to_euler()
        nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.wave_profile = "SAW"
        wave.inputs["Scale"].default_value = 26.0
        wave.inputs["Distortion"].default_value = 0.8
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        grain_noise = nt.nodes.new("ShaderNodeTexNoise")
        grain_noise.inputs["Scale"].default_value = 55.0
        grain_noise.inputs["Detail"].default_value = 8.0
        nt.links.new(mapping.outputs["Vector"], grain_noise.inputs["Vector"])

        mul_ply = nt.nodes.new("ShaderNodeMath")
        mul_ply.operation = "MULTIPLY"
        mul_ply.inputs[1].default_value = 0.72
        nt.links.new(wave.outputs["Fac"], mul_ply.inputs[0])

        mul_fib = nt.nodes.new("ShaderNodeMath")
        mul_fib.operation = "MULTIPLY"
        mul_fib.inputs[1].default_value = 0.28
        nt.links.new(grain_noise.outputs["Fac"], mul_fib.inputs[0])

        add_ply = nt.nodes.new("ShaderNodeMath")
        add_ply.operation = "ADD"
        add_ply.use_clamp = True
        nt.links.new(mul_ply.outputs["Value"], add_ply.inputs[0])
        nt.links.new(mul_fib.outputs["Value"], add_ply.inputs[1])

        mix, fac, a_in, b_in, res = _new_mix_rgba(nt)
        a_in.default_value = cut_col
        b_in.default_value = (cut_col[0] * 0.68, cut_col[1] * 0.66, cut_col[2] * 0.62, 1.0)
        nt.links.new(add_ply.outputs["Value"], fac)
        nt.links.new(res, bsdf.inputs["Base Color"])

    elif kind == "fired_masonry":
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 24.0
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        mix, fac, a_in, b_in, res = _new_mix_rgba(nt)
        a_in.default_value = base
        b_in.default_value = cut_col
        nt.links.new(noise.outputs["Fac"], fac)
        nt.links.new(res, bsdf.inputs["Base Color"])

    elif kind == "architectural_glass":
        bsdf.inputs["Base Color"].default_value = base
        _set_sock(bsdf, ("Transmission Weight", "Transmission"), 0.88)
        _set_sock(bsdf, ("Roughness",), 0.02)

    else:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 40.0
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        mix, fac, a_in, b_in, res = _new_mix_rgba(nt)
        a_in.default_value = base
        b_in.default_value = cut_col
        nt.links.new(noise.outputs["Fac"], fac)
        nt.links.new(res, bsdf.inputs["Base Color"])

    # Optional sealed-envelope Camera-Ray section clip (compare vs Boolean Solid Cut!)
    if clip_plane is not None:
        sec_n, sec_d = clip_plane
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        lp = nt.nodes.new("ShaderNodeLightPath")

        dot_node = nt.nodes.new("ShaderNodeVectorMath")
        dot_node.operation = "DOT_PRODUCT"
        dot_node.inputs[1].default_value = sec_n
        nt.links.new(geom.outputs["Position"], dot_node.inputs[0])

        cmp_gt = nt.nodes.new("ShaderNodeMath")
        cmp_gt.operation = "GREATER_THAN"
        cmp_gt.inputs[1].default_value = sec_d
        nt.links.new(dot_node.outputs["Value"], cmp_gt.inputs[0])

        cam_mul = nt.nodes.new("ShaderNodeMath")
        cam_mul.operation = "MULTIPLY"
        nt.links.new(cmp_gt.outputs["Value"], cam_mul.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], cam_mul.inputs[1])

        poche = nt.nodes.new("ShaderNodeBsdfDiffuse")
        poche.inputs["Color"].default_value = (0.561, 0.141, 0.078, 1.0)
        mix_back = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix_back.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix_back.inputs[1])
        nt.links.new(poche.outputs["BSDF"], mix_back.inputs[2])

        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_clip = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cam_mul.outputs["Value"], mix_clip.inputs["Fac"])
        nt.links.new(mix_back.outputs["Shader"], mix_clip.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_clip.inputs[2])
        nt.links.new(mix_clip.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat


def _build_mesh_object(
    bpy: object,
    bmesh: object,
    name: str,
    pos: list[float],
    mat: object,
    *,
    edge_radius_m: float = 0.0,
) -> tuple[object, float, float]:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = []
    for i in range(0, len(pos), 3):
        verts.append(bm.verts.new((pos[i], pos[i + 1], pos[i + 2])))
    bm.verts.ensure_lookup_table()
    for t in range(0, len(verts), 3):
        try:
            bm.faces.new((verts[t], verts[t + 1], verts[t + 2]))
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    vol = abs(bm.calc_volume())
    area = sum(f.calc_area() for f in bm.faces)

    # Center local Object coordinates on the solid's AABB centroid so 3D grain & growth
    # rings emanate from inside each structural timber rather than world origin (0,0,0).
    coords = [v.co for v in bm.verts]
    cx = 0.5 * (min(c.x for c in coords) + max(c.x for c in coords))
    cy = 0.5 * (min(c.y for c in coords) + max(c.y for c in coords))
    cz = 0.5 * (min(c.z for c in coords) + max(c.z for c in coords))
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= cz

    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if edge_radius_m >= 0.0015 and len(mesh.vertices) < 500:
        bevel = obj.modifiers.new(name="EdgeBevel", type="BEVEL")
        bevel.width = min(0.003, float(edge_radius_m))
        bevel.segments = 2
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = math.radians(22.0)
    return obj, vol, area


def _setup_lighting_and_camera(
    bpy: object,
    mathutils_tup: tuple[object, object, object],
    bounds: list[float],
    preset_cfg: dict[str, Any],
) -> None:
    _Matrix, Vector, _Euler = mathutils_tup
    scene = bpy.context.scene

    # World sky & AgX tone mapping
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"

    world = bpy.data.worlds.new("FabricaStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = _srgb_rgba((0.76, 0.78, 0.82))
        bg.inputs["Strength"].default_value = 0.58

    # Key sun light + subtle warm plaster-style bounce fill so wood end-grain pores read crisply
    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 3.0
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(42.0), math.radians(15.0), math.radians(38.0))

    fill_data = bpy.data.lights.new("BounceFill", type="AREA")
    fill_data.energy = 10.0
    fill_data.color = (1.0, 0.96, 0.90)
    fill_data.size = 3.2
    fill_obj = bpy.data.objects.new("BounceFill", fill_data)
    scene.collection.objects.link(fill_obj)

    # Camera looking toward center from cut side (aspect-aware framing)
    dx = bounds[3] - bounds[0]
    dy = bounds[4] - bounds[1]
    dz = bounds[5] - bounds[2]
    cx = 0.5 * (bounds[0] + bounds[3])
    cy = 0.5 * (bounds[1] + bounds[4])
    cz = 0.5 * (bounds[2] + bounds[5])
    span = math.sqrt(dx * dx + dy * dy + dz * dz)
    nx, ny, nz = preset_cfg["normal"]
    wide_bench = dx > 2.0 * max(dy, 0.01) and dz < 0.4
    if wide_bench and abs(ny) > 0.9:
        eye_dir = Vector((0.36, 0.95, 0.56)).normalized()
        dist = span * 1.24
    elif wide_bench and abs(nx) > 0.2 and abs(ny) > 0.2:
        eye_dir = Vector((0.72, 0.85, 0.58)).normalized()
        dist = span * 1.32
    else:
        eye_dir = Vector((nx + 0.55, ny + 0.45, nz + 0.42)).normalized()
        dist = span * 1.72
    eye = Vector((cx, cy, cz)) + eye_dir * dist

    fill_pos = Vector((cx - span * 0.9, cy + span * 1.3, cz + span * 0.55))
    fill_obj.location = fill_pos
    fill_obj.rotation_euler = (Vector((cx, cy, cz)) - fill_pos).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    direction = Vector((cx, cy, cz)) - eye
    cam_obj.location = eye
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj


def run_mode(
    scene_data: dict[str, Any],
    model_key: str,
    mode: str,
    preset_key: str,
    out_dir: Path,
    samples: int,
    width: int,
    height: int,
    skip_render: bool,
) -> dict[str, Any]:
    """Build scene in Blender, measure bmesh volume/area, save .blend, and render."""
    bpy, bmesh, mathutils_tup = _ensure_bpy()
    _Matrix, Vector, _Euler = mathutils_tup

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass
    scene.render.resolution_x = width
    scene.render.resolution_y = height

    model = scene_data["models"][model_key]
    materials = scene_data["materials"]
    preset_cfg = model["presets"].get(preset_key) or next(iter(model["presets"].values()))
    sec_n = tuple(float(v) for v in preset_cfg["normal"])
    sec_d = float(preset_cfg["d"])

    clip_arg = (sec_n, sec_d) if mode == "shader_clip" else None
    solid_metrics: list[dict[str, Any]] = []
    built_objs: list[Any] = []

    for idx, s in enumerate(model["solids"]):
        mat_spec = materials[s["materialSlug"]]
        mat_name = f"Mat_{mode}_{s['name']}_{idx}"
        mat = _build_3d_solid_material(
            bpy,
            mat_name,
            mat_spec,
            tuple(s["grainAxis"]),
            tone_seed=golden_tone_seed(idx),
            clip_plane=clip_arg,
        )
        obj, vol_m3, area_m2 = _build_mesh_object(
            bpy,
            bmesh,
            s["name"],
            s["pos"],
            mat,
            edge_radius_m=float(mat_spec.get("edge_radius_m", 0.0)),
        )
        built_objs.append(obj)
        solid_metrics.append(
            {
                "name": s["name"],
                "material_slug": s["materialSlug"],
                "volume_m3": round(vol_m3, 6),
                "surface_area_m2": round(area_m2, 6),
            }
        )

    if mode == "boolean_solid" and preset_cfg.get("active", True):
        # Create half-space cutter box for dot(p, sec_n) > sec_d
        cutter_mesh = bpy.data.meshes.new("Section_Cutter")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=10.0)
        bm.to_mesh(cutter_mesh)
        bm.free()
        cutter = bpy.data.objects.new("Section_Cutter", cutter_mesh)
        scene.collection.objects.link(cutter)

        n_vec = Vector(sec_n).normalized()
        rot = Vector((0.0, 0.0, 1.0)).rotation_difference(n_vec)
        cutter.rotation_euler = rot.to_euler()
        cutter.location = n_vec * (sec_d + 5.0)
        cutter.hide_render = True
        cutter.display_type = "WIRE"

        for obj in built_objs:
            mod = obj.modifiers.new(name="SectionSlice", type="BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.object = cutter
            mod.solver = "EXACT"

    _setup_lighting_and_camera(bpy, mathutils_tup, model["bounds"], preset_cfg)

    out_dir.mkdir(parents=True, exist_ok=True)
    renders_dir = out_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    blend_path = out_dir / f"{model_key}_{mode}_{preset_key}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    png_path = renders_dir / f"{model_key}_{mode}_{preset_key}.png"
    if not skip_render:
        scene.render.filepath = str(png_path)
        bpy.ops.render.render(write_still=True)

    return {
        "model": model_key,
        "mode": mode,
        "preset": preset_key,
        "blend_path": str(blend_path),
        "render_png": str(png_path) if not skip_render else None,
        "solid_count": len(solid_metrics),
        "total_volume_m3": round(sum(s["volume_m3"] for s in solid_metrics), 6),
        "total_surface_area_m2": round(sum(s["surface_area_m2"] for s in solid_metrics), 6),
        "solids": solid_metrics,
    }


def main() -> None:
    """Entry point inside Blender."""
    args = _parse_args()
    scene_data = json.loads(args.scene_json.read_text(encoding="utf-8"))
    modes = ("shader_clip", "boolean_solid") if args.mode == "both" else (args.mode,)

    results = []
    for m in modes:
        results.append(
            run_mode(
                scene_data,
                args.model,
                m,
                args.preset,
                args.out_dir,
                args.samples,
                args.width,
                args.height,
                args.skip_render,
            )
        )

    metrics_path = args.out_dir / "blender_metrics.json"
    existing = {}
    if metrics_path.exists():
        try:
            existing = json.loads(metrics_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    by_key = {(r["model"], r["mode"], r["preset"]): r for r in existing.get("runs", [])}
    for r in results:
        by_key[(r["model"], r["mode"], r["preset"])] = r
    metrics_path.write_text(json.dumps({"runs": list(by_key.values())}, indent=2), encoding="utf-8")
    print(f"Wrote {metrics_path}")


if __name__ == "__main__":
    main()
