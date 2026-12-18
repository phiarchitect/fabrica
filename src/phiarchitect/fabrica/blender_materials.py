"""Procedural Blender Cycles material builders graduated from ``geometor/pacioli``.

All Blender (``bpy`` / ``mathutils``) imports remain strictly lazy inside functions so that
``phiarchitect.fabrica`` stays pure-Python and testable offline in Python 3.13.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

__all__ = [
    "build_pacioli_wood_shader",
    "golden_tone_seed",
    "set_bsdf_input",
]


def golden_tone_seed(index: int) -> float:
    """Return a deterministic golden-ratio quasirandom wood-tone seed in ``[0, 1)``.

    Args:
        index: Zero-based piece or instance index.

    Returns:
        Deterministic float in ``[0, 1)`` for natural board-to-board variation.
    """
    return ((index * 0.6180339887498949) + 0.37) % 1.0


def set_bsdf_input(bsdf: object, names: tuple[str, ...], value: object) -> None:
    """Set a Principled BSDF input socket safely across Blender 4.x and 5.x versions.

    Args:
        bsdf: Blender ``ShaderNodeBsdfPrincipled`` node.
        names: Ordered candidate socket names (e.g. ``("Coat Weight", "Coat")``).
        value: Value to assign to the first matching socket.
    """
    inputs = getattr(bsdf, "inputs", None)
    if inputs is None:
        return
    for name in names:
        sock = inputs.get(name)
        if sock is not None:
            try:
                sock.default_value = value
                return
            except (TypeError, ValueError):
                continue


def _new_mix(
    nt: object,
    data_type: str,
    fac_val: float = 0.5,
) -> tuple[object, object, object, object, object]:
    """Create a Blender 4/5 ``ShaderNodeMix`` for ``RGBA`` or ``FLOAT`` blending."""
    node = nt.nodes.new("ShaderNodeMix")  # type: ignore[attr-defined]
    node.data_type = data_type
    node.clamp_factor = True
    fac_sock = node.inputs[0]
    fac_sock.default_value = fac_val
    if data_type == "RGBA":
        typed_ins = [s for s in node.inputs if s.type == "RGBA"]
        out_sock = next(s for s in node.outputs if s.type == "RGBA")
    else:
        typed_ins = [s for s in node.inputs if s.type == "VALUE" and s is not fac_sock]
        out_sock = next(s for s in node.outputs if s.type == "VALUE")
    return node, fac_sock, typed_ins[0], typed_ins[1], out_sock


def _tone_triplet(
    light_rgb: tuple[float, float, float],
    dark_rgb: tuple[float, float, float],
    tone_seed: float,
) -> tuple[tuple[float, float, float, float], ...]:
    """Compute subtle board-to-board dark/mid/light RGBA stops from a tone seed."""
    gain = 0.88 + 0.24 * tone_seed
    warm = 0.96 + 0.08 * math.sin(tone_seed * 6.283185307179586)
    c_light = (
        min(1.0, light_rgb[0] * gain * warm),
        min(1.0, light_rgb[1] * gain),
        min(1.0, light_rgb[2] * gain / warm),
        1.0,
    )
    c_dark = (
        min(1.0, dark_rgb[0] * gain),
        min(1.0, dark_rgb[1] * gain),
        min(1.0, dark_rgb[2] * gain),
        1.0,
    )
    c_mid = (
        0.5 * (c_light[0] + c_dark[0]),
        0.5 * (c_light[1] + c_dark[1]),
        0.5 * (c_light[2] + c_dark[2]),
        1.0,
    )
    return c_dark, c_mid, c_light


def build_pacioli_wood_shader(
    bpy: object,
    name: str,
    mat_spec: Mapping[str, Any],
    grain_axis: tuple[float, float, float],
    *,
    tone_seed: float = 0.5,
    clip_plane: tuple[tuple[float, float, float], float] | None = None,
) -> object:
    """Build a volumetric Blender Cycles wood shader with automatic end-grain cut detection.

    Combines the dual-scale macro growth-band + longitudinal pore shader graduated from
    ``geometor/pacioli`` with automatic object-space ``dot(normal, grain_axis)`` blending
    so long-grain sides show oiled timber figure while natural ends and Boolean section
    cuts automatically expose darker, rougher concentric end-grain growth rings.

    Args:
        bpy: Live Blender ``bpy`` module.
        name: Material name inside ``bpy.data.materials``.
        mat_spec: Shader contract dict emitted by :func:`~phiarchitect.fabrica.to_shader_dict`.
        grain_axis: Primary longitudinal timber grain vector in object space.
        tone_seed: Quasirandom board variation seed in ``[0, 1)``.
        clip_plane: Optional ``(normal, d)`` tuple for ``Is Camera Ray`` backface poché clipping.

    Returns:
        Configured Blender ``Material`` object.
    """
    from mathutils import Vector

    wg = dict(mat_spec.get("wood_grain") or {})
    cut_col_rgb = tuple(float(c) for c in mat_spec.get("cut_color", (0.78, 0.62, 0.42)))
    ink_col_rgb = tuple(float(c) for c in mat_spec.get("hatch_ink_color", (0.38, 0.22, 0.10)))

    light_rgb = tuple(float(c) for c in wg.get("light_rgb", cut_col_rgb))
    dark_rgb = tuple(float(c) for c in wg.get("dark_rgb", ink_col_rgb))
    end_light_rgb = tuple(
        float(c)
        for c in wg.get("end_grain_light_rgb", [round(v * 0.70, 4) for v in light_rgb])
    )
    end_dark_rgb = tuple(
        float(c)
        for c in wg.get("end_grain_dark_rgb", [round(v * 0.65, 4) for v in dark_rgb])
    )

    wave_scale = float(wg.get("wave_scale", 6.5))
    grain_scale = float(wg.get("grain_scale", 1.6))
    pore_scale = float(wg.get("pore_scale", 160.0))
    bump_strength = float(wg.get("bump_strength", mat_spec.get("bump", 0.14)))
    bump_distance_m = float(wg.get("bump_distance_m", 0.00025))
    ring_sharpness = float(wg.get("ring_sharpness", 0.72))
    end_roughness = float(wg.get("end_grain_roughness", 0.58))
    end_coat = float(wg.get("end_grain_coat", 0.02))
    end_wave_scale = float(wg.get("end_grain_wave_scale", 12.0))
    end_pore_scale = float(wg.get("end_grain_pore_scale", 240.0))
    end_bump_strength = float(wg.get("end_grain_bump_strength", 0.22))

    base_r = float(mat_spec.get("roughness", 0.44))
    base_coat = float(mat_spec.get("coat", 0.06))
    base_ior = float(mat_spec.get("ior", 1.48))

    mat = bpy.data.materials.new(name=name)  # type: ignore[attr-defined]
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, ("Metallic",), float(mat_spec.get("metallic", 0.0)))
    set_bsdf_input(bsdf, ("IOR",), base_ior)

    tex_coord = nodes.new("ShaderNodeTexCoord")

    # Stage 1: Pure rotation aligning arbitrary solid grain_axis onto local +Z
    g_raw = Vector(grain_axis)
    g_vec = g_raw.normalized() if g_raw.length > 1e-9 else Vector((0.0, 0.0, 1.0))
    rot_quat = g_vec.rotation_difference(Vector((0.0, 0.0, 1.0)))

    align_map = nodes.new("ShaderNodeMapping")
    align_map.inputs["Rotation"].default_value = rot_quat.to_euler()
    align_map.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    align_map.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    links.new(tex_coord.outputs["Object"], align_map.inputs["Vector"])

    # Stage 2A: Long-grain macro growth bands + fine longitudinal pores (grain aligned along +Z)
    long_wave_map = nodes.new("ShaderNodeMapping")
    long_wave_map.inputs["Location"].default_value = (
        tone_seed * 4.7,
        tone_seed * 2.3,
        tone_seed * 1.9,
    )
    long_wave_map.inputs["Scale"].default_value = (
        3.2 * grain_scale,
        3.2 * grain_scale,
        0.35 * grain_scale,
    )
    links.new(align_map.outputs["Vector"], long_wave_map.inputs["Vector"])

    long_wave = nodes.new("ShaderNodeTexWave")
    long_wave.wave_type = "BANDS"
    long_wave.bands_direction = "X"
    long_wave.wave_profile = "SAW"
    long_wave.inputs["Scale"].default_value = wave_scale
    long_wave.inputs["Distortion"].default_value = 4.2
    long_wave.inputs["Detail"].default_value = 6.0
    long_wave.inputs["Detail Scale"].default_value = 2.0
    if "Detail Roughness" in long_wave.inputs:
        long_wave.inputs["Detail Roughness"].default_value = 0.62
    links.new(long_wave_map.outputs["Vector"], long_wave.inputs["Vector"])

    long_pore_map = nodes.new("ShaderNodeMapping")
    long_pore_map.inputs["Location"].default_value = (
        tone_seed * 7.1,
        0.0,
        tone_seed * 3.3,
    )
    long_pore_map.inputs["Scale"].default_value = (
        6.5 * grain_scale,
        6.5 * grain_scale,
        0.10 * grain_scale,
    )
    links.new(align_map.outputs["Vector"], long_pore_map.inputs["Vector"])

    long_noise = nodes.new("ShaderNodeTexNoise")
    long_noise.inputs["Scale"].default_value = pore_scale
    long_noise.inputs["Detail"].default_value = 12.0
    long_noise.inputs["Roughness"].default_value = 0.72
    links.new(long_pore_map.outputs["Vector"], long_noise.inputs["Vector"])

    _, _, lw_col_a, lw_col_b, long_sig = _new_mix(nt, "FLOAT", 0.38)
    links.new(long_wave.outputs["Fac"], lw_col_a)
    links.new(long_noise.outputs["Fac"], lw_col_b)

    long_ramp = nodes.new("ShaderNodeValToRGB")
    l_dark, l_mid, l_light = _tone_triplet(light_rgb, dark_rgb, tone_seed)  # type: ignore[arg-type]
    long_ramp.color_ramp.elements[0].position = 0.18
    long_ramp.color_ramp.elements[0].color = l_dark
    l_mid_el = long_ramp.color_ramp.elements.new(0.52)
    l_mid_el.color = l_mid
    long_ramp.color_ramp.elements[2].position = 0.82
    long_ramp.color_ramp.elements[2].color = l_light
    links.new(long_sig, long_ramp.inputs["Fac"])

    cal_r = min(0.75, max(0.24, base_r + (tone_seed - 0.5) * 0.08))
    long_rough = nodes.new("ShaderNodeMapRange")
    long_rough.clamp = True
    long_rough.inputs["To Min"].default_value = min(0.85, cal_r + 0.14)
    long_rough.inputs["To Max"].default_value = max(0.18, cal_r - 0.08)
    links.new(long_sig, long_rough.inputs["Value"])

    long_bmp_w = 1.0 - ring_sharpness if ring_sharpness < 0.5 else 0.25
    _, _, lb_a, lb_b, long_bump_h = _new_mix(nt, "FLOAT", 0.75 * (1.0 - long_bmp_w * 0.35))
    links.new(long_wave.outputs["Fac"], lb_a)
    links.new(long_noise.outputs["Fac"], lb_b)

    # Stage 2B: End-grain concentric growth rings (cuts perpendicular to +Z grain axis)
    # Offset rings by pith eccentricity (off-center heartwood) so rings sweep naturally across faces
    end_ring_map = nodes.new("ShaderNodeMapping")
    end_ring_map.inputs["Location"].default_value = (
        0.025 + (tone_seed - 0.5) * 0.04,
        -0.018 + (tone_seed - 0.5) * 0.03,
        tone_seed * 0.4,
    )
    end_ring_map.inputs["Scale"].default_value = (
        1.15 * grain_scale,
        1.15 * grain_scale,
        0.25 * grain_scale,
    )
    links.new(align_map.outputs["Vector"], end_ring_map.inputs["Vector"])

    end_wave = nodes.new("ShaderNodeTexWave")
    end_wave.wave_type = "RINGS"
    end_wave.rings_direction = "Z"
    end_wave.wave_profile = "SAW"
    end_wave.inputs["Scale"].default_value = end_wave_scale
    end_wave.inputs["Distortion"].default_value = 3.2
    end_wave.inputs["Detail"].default_value = 5.0
    end_wave.inputs["Detail Scale"].default_value = 1.8
    links.new(end_ring_map.outputs["Vector"], end_wave.inputs["Vector"])

    end_pore_map = nodes.new("ShaderNodeMapping")
    end_pore_map.inputs["Scale"].default_value = (
        4.0 * grain_scale,
        4.0 * grain_scale,
        0.25 * grain_scale,
    )
    links.new(align_map.outputs["Vector"], end_pore_map.inputs["Vector"])

    end_noise = nodes.new("ShaderNodeTexNoise")
    end_noise.inputs["Scale"].default_value = end_pore_scale
    end_noise.inputs["Detail"].default_value = 12.0
    end_noise.inputs["Roughness"].default_value = 0.75
    links.new(end_pore_map.outputs["Vector"], end_noise.inputs["Vector"])

    _, _, ew_a, ew_b, end_sig = _new_mix(nt, "FLOAT", 0.35)
    links.new(end_wave.outputs["Fac"], ew_a)
    links.new(end_noise.outputs["Fac"], ew_b)

    end_ramp = nodes.new("ShaderNodeValToRGB")
    e_dark, e_mid, e_light = _tone_triplet(end_light_rgb, end_dark_rgb, tone_seed)  # type: ignore[arg-type]
    end_ramp.color_ramp.elements[0].position = 0.22
    end_ramp.color_ramp.elements[0].color = e_dark
    e_mid_el = end_ramp.color_ramp.elements.new(0.55)
    e_mid_el.color = e_mid
    end_ramp.color_ramp.elements[2].position = 0.85
    end_ramp.color_ramp.elements[2].color = e_light
    links.new(end_sig, end_ramp.inputs["Fac"])

    end_rough_map = nodes.new("ShaderNodeMapRange")
    end_rough_map.clamp = True
    end_rough_map.inputs["To Min"].default_value = min(0.92, end_roughness + 0.12)
    end_rough_map.inputs["To Max"].default_value = max(0.32, end_roughness - 0.08)
    links.new(end_sig, end_rough_map.inputs["Value"])

    # Stage 3: Orientation mask abs(dot(object_normal, grain_axis)) -> 0=long grain, 1=end grain
    geom = nodes.new("ShaderNodeNewGeometry")
    norm_xf = nodes.new("ShaderNodeVectorTransform")
    norm_xf.vector_type = "NORMAL"
    norm_xf.convert_from = "WORLD"
    norm_xf.convert_to = "OBJECT"
    links.new(geom.outputs["Normal"], norm_xf.inputs["Vector"])

    dot_grain = nodes.new("ShaderNodeVectorMath")
    dot_grain.operation = "DOT_PRODUCT"
    dot_grain.inputs[1].default_value = (g_vec.x, g_vec.y, g_vec.z)
    links.new(norm_xf.outputs["Vector"], dot_grain.inputs[0])

    abs_dot = nodes.new("ShaderNodeMath")
    abs_dot.operation = "ABSOLUTE"
    links.new(dot_grain.outputs["Value"], abs_dot.inputs[0])

    end_mask = nodes.new("ShaderNodeMapRange")
    end_mask.clamp = True
    end_mask.inputs["From Min"].default_value = 0.55
    end_mask.inputs["From Max"].default_value = 0.85
    end_mask.inputs["To Min"].default_value = 0.0
    end_mask.inputs["To Max"].default_value = 1.0
    links.new(abs_dot.outputs["Value"], end_mask.inputs["Value"])

    # Mix long-grain vs end-grain Base Color, Roughness, Coat Weight, Bump
    _, col_fac, col_long_in, col_end_in, final_col = _new_mix(nt, "RGBA")
    links.new(end_mask.outputs["Result"], col_fac)
    links.new(long_ramp.outputs["Color"], col_long_in)
    links.new(end_ramp.outputs["Color"], col_end_in)
    links.new(final_col, bsdf.inputs["Base Color"])

    _, rgh_fac, rgh_long_in, rgh_end_in, final_rgh = _new_mix(nt, "FLOAT")
    links.new(end_mask.outputs["Result"], rgh_fac)
    links.new(long_rough.outputs["Result"], rgh_long_in)
    links.new(end_rough_map.outputs["Result"], rgh_end_in)
    links.new(final_rgh, bsdf.inputs["Roughness"])

    coat_mix = nodes.new("ShaderNodeMapRange")
    coat_mix.clamp = True
    coat_mix.inputs["From Min"].default_value = 0.0
    coat_mix.inputs["From Max"].default_value = 1.0
    coat_mix.inputs["To Min"].default_value = base_coat
    coat_mix.inputs["To Max"].default_value = end_coat
    links.new(end_mask.outputs["Result"], coat_mix.inputs["Value"])
    for coat_name in ("Coat Weight", "Coat"):
        sock = bsdf.inputs.get(coat_name)
        if sock is not None:
            links.new(coat_mix.outputs["Result"], sock)
            break

    _, bh_fac, bh_long_in, bh_end_in, final_bump_h = _new_mix(nt, "FLOAT")
    links.new(end_mask.outputs["Result"], bh_fac)
    links.new(long_bump_h, bh_long_in)
    links.new(end_sig, bh_end_in)

    strength_map = nodes.new("ShaderNodeMapRange")
    strength_map.clamp = True
    strength_map.inputs["To Min"].default_value = bump_strength
    strength_map.inputs["To Max"].default_value = end_bump_strength
    links.new(end_mask.outputs["Result"], strength_map.inputs["Value"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = bump_distance_m
    links.new(strength_map.outputs["Result"], bump.inputs["Strength"])
    links.new(final_bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Optional sealed-envelope Camera-Ray section clip (compare vs Boolean Solid Cut)
    if clip_plane is not None:
        sec_n, sec_d = clip_plane
        lp = nodes.new("ShaderNodeLightPath")
        dot_clip = nodes.new("ShaderNodeVectorMath")
        dot_clip.operation = "DOT_PRODUCT"
        dot_clip.inputs[1].default_value = sec_n
        links.new(geom.outputs["Position"], dot_clip.inputs[0])

        cmp_gt = nodes.new("ShaderNodeMath")
        cmp_gt.operation = "GREATER_THAN"
        cmp_gt.inputs[1].default_value = sec_d
        links.new(dot_clip.outputs["Value"], cmp_gt.inputs[0])

        cam_mul = nodes.new("ShaderNodeMath")
        cam_mul.operation = "MULTIPLY"
        links.new(cmp_gt.outputs["Value"], cam_mul.inputs[0])
        links.new(lp.outputs["Is Camera Ray"], cam_mul.inputs[1])

        poche = nodes.new("ShaderNodeBsdfDiffuse")
        poche.inputs["Color"].default_value = (0.561, 0.141, 0.078, 1.0)
        mix_back = nodes.new("ShaderNodeMixShader")
        links.new(geom.outputs["Backfacing"], mix_back.inputs["Fac"])
        links.new(bsdf.outputs["BSDF"], mix_back.inputs[1])
        links.new(poche.outputs["BSDF"], mix_back.inputs[2])

        transp = nodes.new("ShaderNodeBsdfTransparent")
        mix_clip = nodes.new("ShaderNodeMixShader")
        links.new(cam_mul.outputs["Value"], mix_clip.inputs["Fac"])
        links.new(mix_back.outputs["Shader"], mix_clip.inputs[1])
        links.new(transp.outputs["BSDF"], mix_clip.inputs[2])
        links.new(mix_clip.outputs["Shader"], out.inputs["Surface"])
    else:
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat
