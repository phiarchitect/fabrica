"""SI-metre IngeTrazo ``v0.6.4+`` scene builder and component-library kit for ``fabrica``.

Uses IngeTrazo's native ``Capas 2.0`` layers, ``Group.xform`` component instancing,
``group.ext`` parametric metadata, ``core.bim`` IFC4.3 tagging, ``core.materials``
named material registry, and ``core.solids.solid_report`` manifold verification.

All geometric coordinates and dimensions are strictly in SI metres
(``+X = East``, ``+Y = North``, ``+Z = Up``).
"""

from __future__ import annotations

import math
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from .botany import (
    COASTAL_OREGON_SPECIES,
    SPECIES_CATALOG,
    WILLAMETTE_VALLEY_SPECIES,
    TreeMeshData,
    TreeSpec,
    build_approach_b_maquette,
    build_approach_c_sprigs,
    tree_instance_transform,
)
from .vocabulary import CANONICAL_ACTIVITY_LAYERS, ActivityLayerSpec

__all__ = [
    "FAB_MATERIALS",
    "add_draped_terrain_m",
    "add_extruded_polygon_m",
    "add_parcel_ribbon_m",
    "add_pitched_building_m",
    "add_yurt_m",
    "audit_scene_solids",
    "build_personal_component_library",
    "ensure_ingetrazo_on_path",
    "ensure_offscreen_qt",
    "register_fabrica_materials",
    "scaffold_activity_layers",
    "stamp_tree_group_m",
]

DEFAULT_INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")

#: Canonical named PBR materials for site planning and coastal Oregon architecture.
FAB_MATERIALS: dict[str, dict[str, Any]] = {
    "fab_terrain_earth": {"color": (0.42, 0.46, 0.34), "opacity": 1.0, "roughness": 0.92},
    "fab_terrain_plinth": {"color": (0.30, 0.27, 0.23), "opacity": 1.0, "roughness": 0.95},
    "fab_wall_siding": {"color": (0.86, 0.83, 0.77), "opacity": 1.0, "roughness": 0.78},
    "fab_wall_context": {"color": (0.76, 0.74, 0.70), "opacity": 1.0, "roughness": 0.85},
    "fab_roof_comp": {"color": (0.34, 0.36, 0.38), "opacity": 1.0, "roughness": 0.75},
    "fab_roof_metal": {"color": (0.28, 0.38, 0.36), "opacity": 1.0, "roughness": 0.45},
    "fab_roof_context": {"color": (0.48, 0.49, 0.50), "opacity": 1.0, "roughness": 0.82},
    "fab_yurt_canvas": {"color": (0.93, 0.90, 0.82), "opacity": 1.0, "roughness": 0.85},
    "fab_yurt_dome": {"color": (0.78, 0.88, 0.94), "opacity": 0.65, "roughness": 0.15},
    "fab_wood_deck": {"color": (0.58, 0.42, 0.28), "opacity": 1.0, "roughness": 0.75},
    "fab_gravel_drive": {"color": (0.64, 0.62, 0.58), "opacity": 1.0, "roughness": 0.92},
    "fab_parcel_managed": {"color": (0.22, 0.85, 0.44), "opacity": 1.0, "roughness": 0.60},
    "fab_parcel_context": {"color": (0.82, 0.82, 0.82), "opacity": 0.60, "roughness": 0.70},
    "fab_septic_zone": {"color": (0.78, 0.52, 0.22), "opacity": 0.55, "roughness": 0.80},
    "fab_tree_target": {"color": (0.88, 0.28, 0.22), "opacity": 1.0, "roughness": 0.65},
}


def ensure_ingetrazo_on_path(ingetrazo_root: Path | str | None = None) -> Path:
    """Add IngeTrazo's repository root to ``sys.path`` if not already importable.

    Args:
        ingetrazo_root: Explicit path to the IngeTrazo repository root. Falls back to
            ``$INGETRAZO_ROOT`` or :data:`DEFAULT_INGETRAZO_ROOT`.

    Returns:
        Resolved IngeTrazo root :class:`Path`.
    """
    root = Path(
        ingetrazo_root or os.environ.get("INGETRAZO_ROOT") or DEFAULT_INGETRAZO_ROOT
    ).resolve()
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root


def ensure_offscreen_qt() -> object:
    """Initialize a headless ``QApplication`` when none exists yet."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def scaffold_activity_layers(
    scene: object,
    layers: Sequence[ActivityLayerSpec] = CANONICAL_ACTIVITY_LAYERS,
) -> list[str]:
    """Ensure all canonical ``fabrica`` activity layers exist in an IngeTrazo ``Scene``.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene`` instance.
        layers: Ordered activity layer specifications to register.

    Returns:
        List of registered layer names in canonical order.
    """
    from core.layers import Layer

    existing = {lyr.name: lyr for lyr in getattr(scene, "layers", [])}
    created_names: list[str] = []
    for spec in layers:
        created_names.append(spec.layer_name)
        if spec.layer_name in existing:
            continue
        lyr = Layer(
            name=spec.layer_name,
            visible=True,
            locked=False,
            color=spec.color_rgb,
            lineweight=spec.line_weight_mm,
            cut_weight=spec.line_weight_mm,
            printable=spec.printable,
            hatch=spec.cut_hatch or None,
        )
        scene.layers.append(lyr)
    return created_names


def register_fabrica_materials(
    scene: object,
    materials: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Register named PBR materials into ``scene.materials`` and return face-attr dicts.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene`` instance.
        materials: Optional custom material table (defaults to :data:`FAB_MATERIALS`).

    Returns:
        Mapping from material name to face-attribute dict containing ``mat``, ``color``,
        and ``opacity``.
    """
    from core.materials import Material, register

    src = materials or FAB_MATERIALS
    face_attrs: dict[str, dict[str, Any]] = {}
    for name, spec in src.items():
        col = tuple(float(c) for c in spec["color"])
        op = float(spec.get("opacity", 1.0))
        if hasattr(scene, "materials") and name not in scene.materials:
            try:
                register(scene, Material(name=name, color=col, opacity=op))
            except Exception:
                scene.materials[name] = Material(name=name, color=col, opacity=op)
        face_attrs[name] = {"mat": name, "color": col, "opacity": op}
    return face_attrs


# ---------------------------------------------------------------------------
# Pure SI-Metre Concave Ear-Clipping & Watertight Solids
# ---------------------------------------------------------------------------


def _signed_area_2d(pts: Sequence[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _clean_ring_2d(
    pts: Sequence[tuple[float, float]], eps: float = 1e-4
) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for x, y in pts:
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) > eps:
            out.append((float(x), float(y)))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def _point_in_tri_2d(
    p: tuple[float, float],
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
) -> bool:
    def cross(u: tuple[float, float], v: tuple[float, float], w: tuple[float, float]) -> float:
        return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])

    c1 = cross(a, b, p)
    c2 = cross(b, c, p)
    c3 = cross(c, a, p)
    return c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9


def ear_clip_2d(poly: Sequence[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """Triangulate a simple (possibly concave) CCW 2D polygon into vertex index triples.

    Args:
        poly: CCW sequence of ``(x, y)`` vertices (no duplicate closing vertex).

    Returns:
        List of ``(i0, i1, i2)`` triangle index tuples into ``poly``.
    """
    n = len(poly)
    if n < 3:
        return []
    indices = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = n * n + 10
    while len(indices) > 3 and guard > 0:
        guard -= 1
        clipped = False
        m = len(indices)
        for k in range(m):
            i0 = indices[(k - 1) % m]
            i1 = indices[k]
            i2 = indices[(k + 1) % m]
            a, b, c = poly[i0], poly[i1], poly[i2]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-10:
                continue
            if any(
                _point_in_tri_2d(poly[idx], a, b, c) for idx in indices if idx not in (i0, i1, i2)
            ):
                continue
            tris.append((i0, i1, i2))
            indices.pop(k)
            clipped = True
            break
        if not clipped:
            # Degenerate collinear vertex fallback: pop flattest interior angle
            for k in range(len(indices)):
                i0 = indices[(k - 1) % len(indices)]
                i1 = indices[k]
                i2 = indices[(k + 1) % len(indices)]
                tris.append((i0, i1, i2))
                indices.pop(k)
                break
    if len(indices) == 3:
        tris.append((indices[0], indices[1], indices[2]))
    return tris


def _add_face_pts(
    mesh: object, pts: Sequence[tuple[float, float, float]], attrs: dict[str, Any]
) -> None:
    from PySide6.QtGui import QVector3D

    qpts = [QVector3D(float(p[0]), float(p[1]), float(p[2])) for p in pts]
    f = mesh.add_face(qpts)
    if f is not None and attrs:
        f.attrs.update(attrs)


def add_extruded_polygon_m(
    mesh: object,
    poly_xy_m: Sequence[tuple[float, float]],
    z0_m: float,
    z1_m: float,
    attrs: dict[str, Any],
    *,
    top_attrs: dict[str, Any] | None = None,
) -> None:
    """Emit a strictly watertight vertical prism from a 2D polygon in SI metres.

    Args:
        mesh: Target IngeTrazo ``core.mesh.Mesh``.
        poly_xy_m: 2D polygon vertices in SI metres (automatically normalized CCW).
        z0_m: Base Z elevation in metres.
        z1_m: Top Z elevation in metres (must exceed ``z0_m``).
        attrs: Side & bottom face attributes.
        top_attrs: Optional override attributes for the top cap.
    """
    ring = _clean_ring_2d(poly_xy_m)
    if len(ring) < 3 or z1_m <= z0_m + 1e-5:
        return
    if _signed_area_2d(ring) < 0:
        ring.reverse()
    tris = ear_clip_2d(ring)
    n = len(ring)

    # Bottom cap (CW when viewed from +Z -> normal -Z)
    for i0, i1, i2 in tris:
        _add_face_pts(
            mesh,
            [
                (ring[i0][0], ring[i0][1], z0_m),
                (ring[i2][0], ring[i2][1], z0_m),
                (ring[i1][0], ring[i1][1], z0_m),
            ],
            attrs,
        )
    # Top cap (CCW -> normal +Z)
    t_attrs = top_attrs or attrs
    for i0, i1, i2 in tris:
        _add_face_pts(
            mesh,
            [
                (ring[i0][0], ring[i0][1], z1_m),
                (ring[i1][0], ring[i1][1], z1_m),
                (ring[i2][0], ring[i2][1], z1_m),
            ],
            t_attrs,
        )
    # Side walls (triangulated for uniform manifold guarantees)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        p00 = (x0, y0, z0_m)
        p10 = (x1, y1, z0_m)
        p11 = (x1, y1, z1_m)
        p01 = (x0, y0, z1_m)
        _add_face_pts(mesh, [p00, p10, p11], attrs)
        _add_face_pts(mesh, [p00, p11, p01], attrs)


def add_pitched_building_m(
    mesh: object,
    poly_xy_m: Sequence[tuple[float, float]],
    z_base_m: float,
    eave_h_m: float,
    ridge_h_m: float,
    wall_attrs: dict[str, Any],
    roof_attrs: dict[str, Any],
) -> None:
    """Emit a watertight building shell with a pitched hip/gable roof in SI metres.

    Constructs a watertight wall shell up to ``z_base_m + eave_h_m`` topped by a
    watertight hipped roof pyramid/prism rising to ``z_base_m + ridge_h_m`` along
    the polygon's principal axis (falls back to clean flat roof when ``ridge_h_m``
    is within 0.35 m of ``eave_h_m``).

    Args:
        mesh: Target IngeTrazo ``core.mesh.Mesh``.
        poly_xy_m: Building footprint polygon vertices in SI metres.
        z_base_m: Foundation base elevation (embedded slightly below grade for slopes).
        eave_h_m: Wall height from ``z_base_m`` to eave line in metres.
        ridge_h_m: Total height from ``z_base_m`` to roof ridge in metres.
        wall_attrs: Face attributes for vertical walls.
        roof_attrs: Face attributes for roof slopes.
    """
    ring = _clean_ring_2d(poly_xy_m)
    if len(ring) < 3:
        return
    if _signed_area_2d(ring) < 0:
        ring.reverse()
    z_eave = z_base_m + max(1.8, eave_h_m)
    z_ridge = z_base_m + max(eave_h_m, ridge_h_m)

    if z_ridge - z_eave < 0.35 or len(ring) > 16:
        add_extruded_polygon_m(mesh, ring, z_base_m, z_ridge, wall_attrs, top_attrs=roof_attrs)
        return

    # Base solid to eave + clean watertight pitched roof cap joined on shared eave ring
    tris = ear_clip_2d(ring)
    n = len(ring)
    # Bottom cap
    for i0, i1, i2 in tris:
        _add_face_pts(
            mesh,
            [
                (ring[i0][0], ring[i0][1], z_base_m),
                (ring[i2][0], ring[i2][1], z_base_m),
                (ring[i1][0], ring[i1][1], z_base_m),
            ],
            wall_attrs,
        )
    # Side walls to eave
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        _add_face_pts(mesh, [(x0, y0, z_base_m), (x1, y1, z_base_m), (x1, y1, z_eave)], wall_attrs)
        _add_face_pts(mesh, [(x0, y0, z_base_m), (x1, y1, z_eave), (x0, y0, z_eave)], wall_attrs)

    # Compute roof apex/ridge using polygon centroid & longest edge direction
    cx = sum(p[0] for p in ring) / n
    cy = sum(p[1] for p in ring) / n
    # For convex-ish rectangles (n == 4), build a crisp ridge segment; else hipped apex
    if n == 4:
        e0 = math.hypot(ring[1][0] - ring[0][0], ring[1][1] - ring[0][1])
        e1 = math.hypot(ring[2][0] - ring[1][0], ring[2][1] - ring[1][1])
        if e0 >= e1:
            # Ridge runs along edge 0-1 & 2-3
            m_a = ((ring[0][0] + ring[3][0]) * 0.5, (ring[0][1] + ring[3][1]) * 0.5)
            m_b = ((ring[1][0] + ring[2][0]) * 0.5, (ring[1][1] + ring[2][1]) * 0.5)
            # Inset ridge endpoints slightly for hipped stability (or 0 for pure gable!)
            r_a = (m_a[0] + (m_b[0] - m_a[0]) * 0.08, m_a[1] + (m_b[1] - m_a[1]) * 0.08, z_ridge)
            r_b = (m_b[0] + (m_a[0] - m_b[0]) * 0.08, m_b[1] + (m_a[1] - m_b[1]) * 0.08, z_ridge)
            p = [(ring[k][0], ring[k][1], z_eave) for k in range(4)]
            # 2 trapezoidal slopes + 2 hipped gable ends (all CCW outward -> unpaired == 0!)
            _add_face_pts(mesh, [p[0], p[1], r_b], roof_attrs)
            _add_face_pts(mesh, [p[0], r_b, r_a], roof_attrs)
            _add_face_pts(mesh, [p[1], p[2], r_b], roof_attrs)
            _add_face_pts(mesh, [p[2], p[3], r_a], roof_attrs)
            _add_face_pts(mesh, [p[2], r_a, r_b], roof_attrs)
            _add_face_pts(mesh, [p[3], p[0], r_a], roof_attrs)
        else:
            m_a = ((ring[0][0] + ring[1][0]) * 0.5, (ring[0][1] + ring[1][1]) * 0.5)
            m_b = ((ring[2][0] + ring[3][0]) * 0.5, (ring[2][1] + ring[3][1]) * 0.5)
            r_a = (m_a[0] + (m_b[0] - m_a[0]) * 0.08, m_a[1] + (m_b[1] - m_a[1]) * 0.08, z_ridge)
            r_b = (m_b[0] + (m_a[0] - m_b[0]) * 0.08, m_b[1] + (m_a[1] - m_b[1]) * 0.08, z_ridge)
            p = [(ring[k][0], ring[k][1], z_eave) for k in range(4)]
            _add_face_pts(mesh, [p[0], p[1], r_a], roof_attrs)
            _add_face_pts(mesh, [p[1], p[2], r_b], roof_attrs)
            _add_face_pts(mesh, [p[1], r_b, r_a], roof_attrs)
            _add_face_pts(mesh, [p[2], p[3], r_b], roof_attrs)
            _add_face_pts(mesh, [p[3], p[0], r_a], roof_attrs)
            _add_face_pts(mesh, [p[3], r_a, r_b], roof_attrs)
    else:
        # General L/T/U footprint: watertight eave cap + pitched hipped pyramid to centroid
        # If centroid lies inside polygon, fan from eave ring (strictly 2-manifold).
        inside = _point_in_poly_2d(cx, cy, ring)
        if inside:
            apex = (cx, cy, z_ridge)
            for i in range(n):
                x0, y0 = ring[i]
                x1, y1 = ring[(i + 1) % n]
                _add_face_pts(mesh, [(x0, y0, z_eave), (x1, y1, z_eave), apex], roof_attrs)
        else:
            # Concave footprint whose centroid falls outside: step up flat deck at mean roof height
            z_mean = 0.5 * (z_eave + z_ridge)
            for i in range(n):
                x0, y0 = ring[i]
                x1, y1 = ring[(i + 1) % n]
                _add_face_pts(
                    mesh, [(x0, y0, z_eave), (x1, y1, z_eave), (x1, y1, z_mean)], roof_attrs
                )
                _add_face_pts(
                    mesh, [(x0, y0, z_eave), (x1, y1, z_mean), (x0, y0, z_mean)], roof_attrs
                )
            for i0, i1, i2 in tris:
                _add_face_pts(
                    mesh,
                    [
                        (ring[i0][0], ring[i0][1], z_mean),
                        (ring[i1][0], ring[i1][1], z_mean),
                        (ring[i2][0], ring[i2][1], z_mean),
                    ],
                    roof_attrs,
                )


def _point_in_poly_2d(x: float, y: float, ring: Sequence[tuple[float, float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def add_yurt_m(
    mesh: object,
    cx_m: float,
    cy_m: float,
    z_base_m: float,
    radius_m: float,
    wall_h_m: float,
    roof_rise_m: float,
    wall_attrs: dict[str, Any],
    roof_attrs: dict[str, Any],
    dome_attrs: dict[str, Any],
    *,
    sides: int = 24,
) -> None:
    """Emit a strictly watertight architectural yurt (cylinder + conical roof + skylight dome)."""
    z_eave = z_base_m + wall_h_m
    z_ring = z_eave + roof_rise_m * 0.82
    z_apex = z_eave + roof_rise_m
    r_sky = radius_m * 0.16

    bot = [
        (
            cx_m + radius_m * math.cos(math.tau * i / sides),
            cy_m + radius_m * math.sin(math.tau * i / sides),
            z_base_m,
        )
        for i in range(sides)
    ]
    eave = [(p[0], p[1], z_eave) for p in bot]
    sky = [
        (
            cx_m + r_sky * math.cos(math.tau * i / sides),
            cy_m + r_sky * math.sin(math.tau * i / sides),
            z_ring,
        )
        for i in range(sides)
    ]
    bot_c = (cx_m, cy_m, z_base_m)
    top_c = (cx_m, cy_m, z_apex)

    for i in range(sides):
        j = (i + 1) % sides
        _add_face_pts(mesh, [bot_c, bot[j], bot[i]], wall_attrs)
        _add_face_pts(mesh, [bot[i], bot[j], eave[j]], wall_attrs)
        _add_face_pts(mesh, [bot[i], eave[j], eave[i]], wall_attrs)
        _add_face_pts(mesh, [eave[i], eave[j], sky[j]], roof_attrs)
        _add_face_pts(mesh, [eave[i], sky[j], sky[i]], roof_attrs)
        _add_face_pts(mesh, [sky[i], sky[j], top_c], dome_attrs)


def add_parcel_ribbon_m(
    mesh: object,
    ring_xy_m: Sequence[tuple[float, float]],
    ground_z_fn: Callable[[float, float], float],
    attrs: dict[str, Any],
    *,
    width_m: float = 0.28,
    height_m: float = 0.22,
    step_m: float = 4.0,
) -> None:
    """Emit a terrain-following parcel boundary curb ribbon in SI metres."""
    ring = _clean_ring_2d(ring_xy_m)
    if len(ring) < 3:
        return
    # Densify edges along terrain relief
    pts: list[tuple[float, float]] = []
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(math.ceil(seg_len / step_m)))
        for s in range(steps):
            t = s / steps
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))

    m = len(pts)
    hw = width_m * 0.5
    for i in range(m):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % m]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            continue
        nx, ny = -dy / ln * hw, dx / ln * hw
        z0 = ground_z_fn(x0, y0)
        z1 = ground_z_fn(x1, y1)
        a0 = (x0 + nx, y0 + ny, z0 + height_m)
        b0 = (x0 - nx, y0 - ny, z0 + height_m)
        a1 = (x1 + nx, y1 + ny, z1 + height_m)
        b1 = (x1 - nx, y1 - ny, z1 + height_m)
        _add_face_pts(mesh, [a0, b0, b1], attrs)
        _add_face_pts(mesh, [a0, b1, a1], attrs)


def add_draped_terrain_m(
    scene: object,
    dtm_m: object,
    utm_e0: float,
    utm_n1: float,
    origin_e: float,
    origin_n: float,
    *,
    pixel_size_m: float = 1.0,
    stride: int = 4,
    ortho_rgb: object | None = None,
    group_name: str = "Terrain_1m_LiDAR",
    layer_name: str = "01_Site_Terrain_Access",
    plinth_depth_m: float = 4.0,
) -> object:
    """Create a watertight bare-earth terrain plinth group sampled from 1 m DTM.

    Args:
        scene: Target IngeTrazo ``core.scene.Scene``.
        dtm_m: 2D NumPy elevation grid in SI metres (row 0 = northmost ``utm_n1``).
        utm_e0: Western raster edge UTM Easting (m).
        utm_n1: Northern raster edge UTM Northing (m).
        origin_e: Local datum origin UTM Easting (m).
        origin_n: Local datum origin UTM Northing (m).
        pixel_size_m: DTM pixel pitch in metres.
        stride: Subsampling stride in pixels (``4`` -> 4 m mesh in CAD, fast & crisp).
        ortho_rgb: Optional RGB NumPy array of aligned orthophoto for per-cell face color.
        group_name: Name for the created ``Group``.
        layer_name: Target ``Capas 2.0`` layer name.
        plinth_depth_m: Solid earth plinth thickness below minimum terrain elevation.

    Returns:
        Created IngeTrazo ``core.group.Group`` appended to ``scene.groups``.
    """
    import numpy as np
    from core.bim import tag_group
    from core.group import Group
    from core.mesh import Mesh

    dtm = np.asarray(dtm_m, dtype=np.float32)
    rows, cols = dtm.shape
    r_idx = list(range(0, rows - 1, stride)) + [rows - 1]
    c_idx = list(range(0, cols - 1, stride)) + [cols - 1]
    nr, nc = len(r_idx), len(c_idx)

    # Precompute 3D grid vertices
    pts = [
        [
            (
                utm_e0 + (c + 0.5) * pixel_size_m - origin_e,
                utm_n1 - (r + 0.5) * pixel_size_m - origin_n,
                float(dtm[r, c]),
            )
            for c in c_idx
        ]
        for r in r_idx
    ]
    z_floor = float(np.nanmin(dtm)) - plinth_depth_m

    mesh = Mesh()
    oh, ow = (ortho_rgb.shape[0], ortho_rgb.shape[1]) if ortho_rgb is not None else (0, 0)
    earth_default = {"mat": "fab_terrain_earth", "color": (0.42, 0.46, 0.34), "opacity": 1.0}
    plinth_attrs = {"mat": "fab_terrain_plinth", "color": (0.30, 0.27, 0.23), "opacity": 1.0}

    for ir in range(nr - 1):
        for ic in range(nc - 1):
            # p00 = NW, p10 = NE, p11 = SE, p01 = SW (CCW looking from +Z: p00 -> p01 -> p11 -> p10)
            p00 = pts[ir][ic]
            p10 = pts[ir][ic + 1]
            p11 = pts[ir + 1][ic + 1]
            p01 = pts[ir + 1][ic]
            if ortho_rgb is not None:
                or_r = min(oh - 1, int(((r_idx[ir] + r_idx[ir + 1]) * 0.5) / rows * oh))
                or_c = min(ow - 1, int(((c_idx[ic] + c_idx[ic + 1]) * 0.5) / cols * ow))
                rgb = ortho_rgb[or_r, or_c]
                cell_attrs = {
                    "mat": "fab_terrain_earth",
                    "color": (
                        round(float(rgb[0]) / 255.0, 3),
                        round(float(rgb[1]) / 255.0, 3),
                        round(float(rgb[2]) / 255.0, 3),
                    ),
                    "opacity": 1.0,
                }
            else:
                cell_attrs = earth_default
            _add_face_pts(mesh, [p00, p01, p11], cell_attrs)
            _add_face_pts(mesh, [p00, p11, p10], cell_attrs)

    # Watertight skirt walls around all 4 edges + bottom cap
    # North edge (ir=0, ic: 0->nc-1, outward +Y)
    for ic in range(nc - 1):
        a, b = pts[0][ic], pts[0][ic + 1]
        ab, bb = (a[0], a[1], z_floor), (b[0], b[1], z_floor)
        _add_face_pts(mesh, [a, b, bb], plinth_attrs)
        _add_face_pts(mesh, [a, bb, ab], plinth_attrs)
    # South edge (ir=nr-1, ic: nc-1->0, outward -Y)
    for ic in range(nc - 1):
        a, b = pts[nr - 1][ic], pts[nr - 1][ic + 1]
        ab, bb = (a[0], a[1], z_floor), (b[0], b[1], z_floor)
        _add_face_pts(mesh, [b, a, ab], plinth_attrs)
        _add_face_pts(mesh, [b, ab, bb], plinth_attrs)
    # West edge (ic=0, ir: 0->nr-1, outward -X)
    for ir in range(nr - 1):
        a, b = pts[ir][0], pts[ir + 1][0]
        ab, bb = (a[0], a[1], z_floor), (b[0], b[1], z_floor)
        _add_face_pts(mesh, [b, a, ab], plinth_attrs)
        _add_face_pts(mesh, [b, ab, bb], plinth_attrs)
    # East edge (ic=nc-1, ir: 0->nr-1, outward +X)
    for ir in range(nr - 1):
        a, b = pts[ir][nc - 1], pts[ir + 1][nc - 1]
        ab, bb = (a[0], a[1], z_floor), (b[0], b[1], z_floor)
        _add_face_pts(mesh, [a, b, bb], plinth_attrs)
        _add_face_pts(mesh, [a, bb, ab], plinth_attrs)
    # Bottom cap (using perimeter loop fan to center for clean watertight closure)
    cx = 0.5 * (pts[0][0][0] + pts[0][-1][0])
    cy = 0.5 * (pts[0][0][1] + pts[-1][0][1])
    bot_c = (cx, cy, z_floor)
    perim_bot: list[tuple[float, float, float]] = []
    for ic in range(nc - 1):
        perim_bot.append((pts[0][ic][0], pts[0][ic][1], z_floor))
    for ir in range(nr - 1):
        perim_bot.append((pts[ir][nc - 1][0], pts[ir][nc - 1][1], z_floor))
    for ic in range(nc - 1, 0, -1):
        perim_bot.append((pts[nr - 1][ic][0], pts[nr - 1][ic][1], z_floor))
    for ir in range(nr - 1, 0, -1):
        perim_bot.append((pts[ir][0][0], pts[ir][0][1], z_floor))
    npb = len(perim_bot)
    for i in range(npb):
        _add_face_pts(mesh, [bot_c, perim_bot[i], perim_bot[(i + 1) % npb]], plinth_attrs)

    grp = Group(mesh=mesh, name=group_name)
    grp.layer = layer_name
    tag_group(grp, "IfcSite", group_name)
    scene.groups.append(grp)
    return grp


# ---------------------------------------------------------------------------
# Native Component Instancing for Trees + Solid Audit + Personal Library
# ---------------------------------------------------------------------------


def _tree_data_to_ingetrazo_mesh(
    data: TreeMeshData,
    *,
    species: str,
    status: str = "existing",
) -> object:
    """Convert :class:`TreeMeshData` into a native IngeTrazo ``core.mesh.Mesh``."""
    from core.mesh import Mesh

    mesh = Mesh()
    n_tris = data.tri_count
    p = data.pos
    c = data.col
    for i in range(n_tris):
        b9 = i * 9
        b12 = i * 12
        pts = [
            (p[b9], p[b9 + 1], p[b9 + 2]),
            (p[b9 + 3], p[b9 + 4], p[b9 + 5]),
            (p[b9 + 6], p[b9 + 7], p[b9 + 8]),
        ]
        if status == "target_remove" and data.mat_ids[i] != 0:
            col = (0.86, 0.30, 0.24)
        elif status == "proposed" and data.mat_ids[i] != 0:
            col = (0.34, 0.78, 0.42)
        else:
            col = (round(c[b12], 3), round(c[b12 + 1], 3), round(c[b12 + 2], 3))
        mat_name = f"fab_tree_{species}_{'bark' if data.mat_ids[i] == 0 else 'canopy'}"
        _add_face_pts(mesh, pts, {"mat": mat_name, "color": col, "opacity": 1.0})
    return mesh


def stamp_tree_group_m(
    scene: object,
    spec: TreeSpec,
    ground_z_fn: Callable[[float, float], float] | None = None,
    *,
    mode: str = "maquette",
    proto_cache: dict[tuple[str, str, str], Any] | None = None,
    layer_name: str = "02_Landscape_Trees",
) -> object:
    """Place a tree in an IngeTrazo ``Scene`` using native ``Group.xform`` instancing.

    Shares one canonical prototype ``Mesh`` across all instances of the same
    ``(mode, species, status)`` and persists full :class:`TreeSpec` parameters in
    ``group.ext["fabrica_trees"]``.

    Args:
        scene: Target IngeTrazo ``core.scene.Scene``.
        spec: Specimen specification in SI metres.
        ground_z_fn: Optional callback returning ground Z (m) at ``(x_m, y_m)``.
        mode: ``"maquette"`` (watertight Approach B) or ``"sprigs"`` (Approach C).
        proto_cache: Optional shared cache mapping ``(mode, species, status) -> Mesh``.
        layer_name: Target ``Capas 2.0`` layer name.

    Returns:
        Created IngeTrazo ``core.group.Group`` appended to ``scene.groups``.
    """
    from core.bim import tag_group
    from core.group import Group
    from PySide6.QtGui import QMatrix4x4

    cache = proto_cache if proto_cache is not None else {}
    key = (mode, spec.species, spec.status)
    if key not in cache:
        data = (
            build_approach_b_maquette(spec.species)
            if mode == "maquette"
            else build_approach_c_sprigs(spec.species)
        )
        cache[key] = _tree_data_to_ingetrazo_mesh(data, species=spec.species, status=spec.status)

    tx, ty, tz, rot_rad, sx, sy, sz = tree_instance_transform(spec, ground_z_fn)
    xform = QMatrix4x4()
    xform.translate(tx, ty, tz)
    xform.rotate(math.degrees(rot_rad), 0.0, 0.0, 1.0)
    if spec.lean_deg and spec.lean_az_deg is not None:
        # Tilt around axis perpendicular to lean azimuth
        az = math.radians(spec.lean_az_deg)
        ax_x, ax_y = math.cos(az), -math.sin(az)
        xform.rotate(float(spec.lean_deg), ax_x, ax_y, 0.0)
    xform.scale(sx, sy, sz)

    grp = Group(mesh=cache[key], name=spec.tree_id)
    grp.xform = xform
    grp.component = True
    grp.definition = f"fab_tree_{mode}_{spec.species}"
    grp.layer = layer_name
    grp.ext = {"fabrica_trees": {**spec.to_dict(ground_z_m=tz), "mode": mode}}
    tag_group(grp, "IfcGeographicElement", spec.tree_id)
    scene.groups.append(grp)
    return grp


def audit_scene_solids(scene: object) -> dict[str, Any]:
    """Run IngeTrazo's native ``core.solids.solid_report`` across all groups in ``scene``.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene``.

    Returns:
        Dictionary summarizing total groups, solid counts, non-solid names, and total volume.
    """
    from core.solids import solid_report

    results: list[dict[str, Any]] = []
    non_solid: list[str] = []
    seen_meshes: dict[int, tuple[bool, float | None]] = {}
    total_vol = 0.0
    for grp in scene.groups:
        if grp.mesh is None or not grp.mesh.faces:
            continue
        mid = id(grp.mesh)
        if mid not in seen_meshes:
            seen_meshes[mid] = solid_report(grp.mesh)
        is_solid, vol = seen_meshes[mid]
        results.append({"name": grp.name, "layer": grp.layer, "solid": is_solid, "volume_m3": vol})
        if is_solid and vol is not None:
            total_vol += abs(float(vol))
        elif not is_solid:
            non_solid.append(grp.name)
    return {
        "group_count": len(results),
        "solid_count": len(results) - len(non_solid),
        "non_solid_count": len(non_solid),
        "non_solid_names": non_solid,
        "total_volume_m3": round(total_vol, 3),
    }


def build_personal_component_library(
    library_root: Path | str,
    ingetrazo_root: Path | str | None = None,
) -> list[Path]:
    """Generate a Git-tracked IngeTrazo Personal Component Library (``$INGETRAZO_USER_LIBRARY``).

    Writes standalone watertight ``.igz`` component files organized into category subfolders:
      * ``Trees_Coastal_Oregon/`` (6 Pacific NW species)
      * ``Trees_Willamette/`` (4 Willamette Valley species)
      * ``Site_Structures/`` (``yurt_30ft.igz``, ``garden_shed_8x10.igz``)

    Args:
        library_root: Target library root directory.
        ingetrazo_root: Optional path to IngeTrazo repo root.

    Returns:
        List of generated ``.igz`` component :class:`Path` objects.
    """
    ensure_ingetrazo_on_path(ingetrazo_root)
    ensure_offscreen_qt()

    from core.bim import tag_group
    from core.group import Group
    from core.mesh import Mesh
    from core.scene import Scene
    from core.user_library import save_component

    root = Path(library_root)
    written: list[Path] = []

    def _write_tree_comp(folder: str, slug: str, default_h_m: float) -> None:
        prof = SPECIES_CATALOG[slug]
        sc = Scene()
        scaffold_activity_layers(sc)
        register_fabrica_materials(sc)
        r_m = default_h_m / prof.canonical_hr
        spec = TreeSpec(
            tree_id=slug,
            x_m=0.0,
            y_m=0.0,
            height_m=default_h_m,
            crown_radius_m=r_m,
            species=slug,
            source="library",
            note=f"{prof.common_name} ({prof.botanical_name})",
        )
        grp = stamp_tree_group_m(sc, spec, mode="maquette")
        out_dir = root / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = save_component(grp, sc, out_dir / f"{slug}.igz")
        written.append(Path(out_path))

    coastal_heights = {
        "sitka_spruce": 24.0,
        "western_hemlock": 20.0,
        "shore_pine": 10.0,
        "red_alder": 14.0,
        "pacific_rhododendron": 3.2,
        "fruit_orchard": 5.0,
    }
    for slug in COASTAL_OREGON_SPECIES:
        _write_tree_comp("Trees_Coastal_Oregon", slug, coastal_heights[slug])

    valley_heights = {
        "giant_sequoia": 30.0,
        "cedar_lebanon": 20.0,
        "copper_beech": 18.0,
        "oregon_white_oak": 16.0,
    }
    for slug in WILLAMETTE_VALLEY_SPECIES:
        _write_tree_comp("Trees_Willamette", slug, valley_heights[slug])

    # Site Structures: 30 ft diameter Yurt & 8x10 ft Garden Shed
    struct_dir = root / "Site_Structures"
    struct_dir.mkdir(parents=True, exist_ok=True)

    sc_yurt = Scene()
    scaffold_activity_layers(sc_yurt)
    mats = register_fabrica_materials(sc_yurt)
    m_yurt = Mesh()
    add_yurt_m(
        m_yurt,
        0.0,
        0.0,
        0.0,
        radius_m=4.572,  # 15 ft radius = 30 ft diameter
        wall_h_m=2.20,
        roof_rise_m=1.65,
        wall_attrs=mats["fab_yurt_canvas"],
        roof_attrs=mats["fab_roof_metal"],
        dome_attrs=mats["fab_yurt_dome"],
    )
    g_yurt = Group(mesh=m_yurt, name="Yurt_30ft")
    g_yurt.component = True
    g_yurt.definition = "fab_yurt_30ft"
    g_yurt.layer = "05_Envelope_And_Roof"
    g_yurt.ext = {"fabrica_site": {"kind": "yurt", "diameter_ft": 30.0}}
    tag_group(g_yurt, "IfcBuilding", "Yurt_30ft")
    sc_yurt.groups.append(g_yurt)
    written.append(Path(save_component(g_yurt, sc_yurt, struct_dir / "yurt_30ft.igz")))

    sc_shed = Scene()
    scaffold_activity_layers(sc_shed)
    mats_s = register_fabrica_materials(sc_shed)
    m_shed = Mesh()
    hw, hd = 2.438 * 0.5, 3.048 * 0.5  # 8 x 10 ft
    add_pitched_building_m(
        m_shed,
        [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)],
        z_base_m=0.0,
        eave_h_m=2.35,
        ridge_h_m=3.15,
        wall_attrs=mats_s["fab_wall_siding"],
        roof_attrs=mats_s["fab_roof_comp"],
    )
    g_shed = Group(mesh=m_shed, name="Garden_Shed_8x10ft")
    g_shed.component = True
    g_shed.definition = "fab_shed_8x10ft"
    g_shed.layer = "05_Envelope_And_Roof"
    g_shed.ext = {"fabrica_site": {"kind": "shed", "width_ft": 8.0, "length_ft": 10.0}}
    tag_group(g_shed, "IfcBuilding", "Garden_Shed_8x10ft")
    sc_shed.groups.append(g_shed)
    written.append(Path(save_component(g_shed, sc_shed, struct_dir / "garden_shed_8x10.igz")))

    return written
