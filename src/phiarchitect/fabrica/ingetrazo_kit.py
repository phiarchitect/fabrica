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
import re
import sys
from collections.abc import Callable, Mapping, Sequence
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
from .foundation import (
    FoundationModel,
    compile_solid_mesh,
    plane_frame,
)
from .materials import (
    ALL_MATERIALS,
    CORE_ARCHITECTURAL_MATERIALS,
    SolidMaterialSpec,
    get_material,
    to_ingetrazo_dict,
)
from .vocabulary import CANONICAL_ACTIVITY_LAYERS, ActivityLayerSpec

__all__ = [
    "FAB_MATERIALS",
    "INSPECTION_LAYER_FOLDERS",
    "INSPECTION_SCENE_FOLDERS",
    "add_boundary_ribbon_m",
    "add_draped_terrain_m",
    "add_extruded_polygon_m",
    "add_foundation_datum_layers",
    "add_pitched_building_m",
    "attach_inspection_pack",
    "audit_scene_solids",
    "build_personal_component_library",
    "ensure_ingetrazo_on_path",
    "ensure_offscreen_qt",
    "foundation_bounding_box",
    "register_fabrica_materials",
    "scaffold_activity_layers",
    "scaffold_material_layers",
    "stamp_tree_group_m",
]

DEFAULT_INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")

#: Canonical ``Capas 2.0`` layer folder hierarchy for early IngeTrazo inspection.
INSPECTION_LAYER_FOLDERS: tuple[str, ...] = ("00_Foundation", "01_Materials")

#: Canonical ``SavedView`` folder hierarchy for 1-click IngeTrazo scene tabs.
INSPECTION_SCENE_FOLDERS: tuple[str, ...] = ("01_Overview", "02_Sections", "03_Audits")

#: Canonical named PBR materials for architectural site planning and terrain studies.
FAB_MATERIALS: dict[str, dict[str, Any]] = {
    "fab_terrain_earth": {"color": (0.42, 0.46, 0.34), "opacity": 1.0, "roughness": 0.92},
    "fab_terrain_plinth": {"color": (0.30, 0.27, 0.23), "opacity": 1.0, "roughness": 0.95},
    "fab_wall_siding": {"color": (0.86, 0.83, 0.77), "opacity": 1.0, "roughness": 0.78},
    "fab_wall_context": {"color": (0.76, 0.74, 0.70), "opacity": 1.0, "roughness": 0.85},
    "fab_roof_comp": {"color": (0.34, 0.36, 0.38), "opacity": 1.0, "roughness": 0.75},
    "fab_roof_metal": {"color": (0.28, 0.38, 0.36), "opacity": 1.0, "roughness": 0.45},
    "fab_roof_context": {"color": (0.48, 0.49, 0.50), "opacity": 1.0, "roughness": 0.82},
    "fab_wood_deck": {"color": (0.58, 0.42, 0.28), "opacity": 1.0, "roughness": 0.75},
    "fab_gravel_drive": {"color": (0.64, 0.62, 0.58), "opacity": 1.0, "roughness": 0.92},
    "fab_boundary_subject": {"color": (0.22, 0.85, 0.44), "opacity": 1.0, "roughness": 0.60},
    "fab_boundary_context": {"color": (0.82, 0.82, 0.82), "opacity": 0.60, "roughness": 0.70},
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


def add_boundary_ribbon_m(
    mesh: object,
    ring_xy_m: Sequence[tuple[float, float]],
    ground_z_fn: Callable[[float, float], float],
    attrs: dict[str, Any],
    *,
    width_m: float = 0.28,
    height_m: float = 0.22,
    step_m: float = 4.0,
) -> None:
    """Emit a terrain-following site boundary curb ribbon in SI metres."""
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

    Writes standalone watertight ``.igz`` botanical component files organized into subfolders:
      * ``Trees_Coastal_Oregon/`` (6 Pacific NW species)
      * ``Trees_Willamette/`` (4 Willamette Valley species)

    Args:
        library_root: Target library root directory.
        ingetrazo_root: Optional path to IngeTrazo repo root.

    Returns:
        List of generated ``.igz`` component :class:`Path` objects.
    """
    ensure_ingetrazo_on_path(ingetrazo_root)
    ensure_offscreen_qt()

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
        "western_redcedar": 22.0,
        "shore_pine": 10.0,
        "red_alder": 14.0,
        "pacific_rhododendron": 3.2,
        "california_laurel": 12.0,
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

    return written


def foundation_bounding_box(
    model: FoundationModel,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Compute the tight 3D axis-aligned bounding box across all solids in a model.

    Runs in pure Python with zero Qt or IngeTrazo dependencies.

    Args:
        model: Parametric :class:`FoundationModel` instance.

    Returns:
        Tuple ``((min_x, min_y, min_z), (max_x, max_y, max_z))`` in metres.
    """
    if not model.solids:
        return ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))

    min_x = min_y = min_z = math.inf
    max_x = max_y = max_z = -math.inf
    for op in model.solids:
        compiled = compile_solid_mesh(op)
        bmin = compiled.metrics.bbox_min
        bmax = compiled.metrics.bbox_max
        min_x = min(min_x, bmin[0])
        min_y = min(min_y, bmin[1])
        min_z = min(min_z, bmin[2])
        max_x = max(max_x, bmax[0])
        max_y = max(max_y, bmax[1])
        max_z = max(max_z, bmax[2])
    return ((min_x, min_y, min_z), (max_x, max_y, max_z))


def _ensure_folders(target: list[str], folders: Sequence[str]) -> None:
    for folder in folders:
        if folder not in target:
            target.append(folder)


def _short_view_label(label: str) -> str:
    cleaned = re.sub(r"^\s*section\s+[a-z]-[a-z]\s*", "", label, flags=re.IGNORECASE)
    token = re.sub(r"[^A-Za-z0-9]+", "_", cleaned).strip("_")
    if not token:
        token = re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_") or "Cut"
    return token[:24]


def add_foundation_datum_layers(
    scene: object,
    model: FoundationModel,
    *,
    datum_layer: str = "00_Foundation_Datums",
    sketch_layer: str = "00_Foundation_Sketches",
    folder: str = "00_Foundation",
) -> tuple[str, str]:
    """Register ``00_Foundation`` layers and populate 3D datum grids plus 2D sketch loops.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene`` instance.
        model: Parametric :class:`FoundationModel` whose grid and sketches are emitted.
        datum_layer: Layer name receiving 3D datum gridlines and level frames.
        sketch_layer: Layer name receiving 2D profile sketch boundaries.
        folder: ``Capas 2.0`` layer-folder name organizing foundation layers.

    Returns:
        Tuple ``(datum_layer, sketch_layer)``.
    """
    from core.group import Group
    from core.layers import Layer
    from PySide6.QtGui import QVector3D

    if not hasattr(scene, "layer_folders") or scene.layer_folders is None:
        scene.layer_folders = []
    _ensure_folders(scene.layer_folders, (folder,))

    existing = {lyr.name for lyr in getattr(scene, "layers", [])}
    if datum_layer not in existing:
        scene.layers.append(
            Layer(
                name=datum_layer,
                visible=True,
                locked=True,
                color=(0.30, 0.72, 0.88),
                folder=folder,
                linetype="center",
                lineweight=0.13,
                cut_weight=0.13,
                printable=True,
            )
        )
    if sketch_layer not in existing:
        scene.layers.append(
            Layer(
                name=sketch_layer,
                visible=True,
                locked=True,
                color=(0.24, 0.86, 0.52),
                folder=folder,
                linetype="dashed",
                lineweight=0.18,
                cut_weight=0.18,
                printable=True,
            )
        )

    (min_x, min_y, min_z), (max_x, max_y, max_z) = foundation_bounding_box(model)
    margin = 0.25
    x0, x1 = min_x - margin, max_x + margin
    y0, y1 = min_y - margin, max_y + margin
    z_base = 0.0 if any(abs(z) < 1e-6 for _, z in model.grid.z_levels) else min_z

    datum_group = Group(name="Foundation_Datums_Grid")
    datum_group.layer = datum_layer
    dmesh = datum_group.mesh

    def _add_datum_edge(p0: tuple[float, float, float], p1: tuple[float, float, float]) -> None:
        edge = dmesh.add_edge(QVector3D(*p0), QVector3D(*p1))
        if edge is not None:
            edge.layer = datum_layer

    for _, x_val in model.grid.x_axes:
        _add_datum_edge((x_val, y0, z_base), (x_val, y1, z_base))
        _add_datum_edge((x_val, min_y, min_z), (x_val, min_y, max_z + margin * 0.5))

    for _, y_val in model.grid.y_axes:
        _add_datum_edge((x0, y_val, z_base), (x1, y_val, z_base))
        _add_datum_edge((min_x, y_val, min_z), (min_x, y_val, max_z + margin * 0.5))

    for _, z_val in model.grid.z_levels:
        corners = (
            (x0, y0, z_val),
            (x1, y0, z_val),
            (x1, y1, z_val),
            (x0, y1, z_val),
        )
        for i in range(4):
            _add_datum_edge(corners[i], corners[(i + 1) % 4])

    scene.groups.append(datum_group)

    sketch_group = Group(name="Foundation_Sketches_2D")
    sketch_group.layer = sketch_layer
    smesh = sketch_group.mesh
    for op in model.solids:
        plane = op.sketch.plane
        origin, u_ax, v_ax, _ = plane_frame(plane)
        for ring in (op.sketch.outer, *op.sketch.holes):
            n = len(ring)
            for i in range(n):
                u0, v0 = ring[i]
                u1, v1 = ring[(i + 1) % n]
                p0 = QVector3D(
                    origin[0] + u0 * u_ax[0] + v0 * v_ax[0],
                    origin[1] + u0 * u_ax[1] + v0 * v_ax[1],
                    origin[2] + u0 * u_ax[2] + v0 * v_ax[2],
                )
                p1 = QVector3D(
                    origin[0] + u1 * u_ax[0] + v1 * v_ax[0],
                    origin[1] + u1 * u_ax[1] + v1 * v_ax[1],
                    origin[2] + u1 * u_ax[2] + v1 * v_ax[2],
                )
                edge = smesh.add_edge(p0, p1)
                if edge is not None:
                    edge.layer = sketch_layer

    scene.groups.append(sketch_group)
    return datum_layer, sketch_layer


def scaffold_material_layers(
    scene: object,
    materials: Mapping[str, SolidMaterialSpec] | None = None,
    *,
    folder: str = "01_Materials",
) -> tuple[dict[str, Any], dict[str, str]]:
    """Register solid materials and matching native-hatch ``Mat_*`` layers in IngeTrazo.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene`` instance.
        materials: Mapping of material slug to :class:`SolidMaterialSpec`. Defaults to
            :data:`phiarchitect.fabrica.materials.CORE_ARCHITECTURAL_MATERIALS`.
        folder: ``Capas 2.0`` layer-folder name organizing material layers.

    Returns:
        Tuple ``(mat_registry, layer_by_slug)`` mapping each material slug to its registered
        IngeTrazo ``Material`` object and ``Mat_*`` layer name.
    """
    from core.layers import Layer
    from core.materials import Material, register

    src = materials if materials is not None else CORE_ARCHITECTURAL_MATERIALS
    if not hasattr(scene, "layer_folders") or scene.layer_folders is None:
        scene.layer_folders = []
    _ensure_folders(scene.layer_folders, (folder,))

    existing = {lyr.name for lyr in getattr(scene, "layers", [])}
    mat_registry: dict[str, Any] = {}
    layer_by_slug: dict[str, str] = {}

    for slug, spec in src.items():
        info = to_ingetrazo_dict(spec)
        mat = Material.from_dict(info["material"])
        final_name = register(scene.materials, mat)
        mat_registry[slug] = scene.materials[final_name]
        layer_name = str(info["layer_name"])
        layer_by_slug[slug] = layer_name
        if layer_name not in existing:
            scene.layers.append(
                Layer(
                    name=layer_name,
                    visible=True,
                    locked=False,
                    color=spec.surface.base_color,
                    folder=folder,
                    lineweight=0.25,
                    cut_weight=0.35,
                    printable=True,
                    hatch=str(info["hatch"]),
                    hatch_color=spec.section.hatch_ink_color,
                    hatch_ground=spec.section.cut_color,
                )
            )
            existing.add(layer_name)

    return mat_registry, layer_by_slug


def attach_inspection_pack(
    scene: object,
    model: FoundationModel,
    section_presets: Mapping[str, Mapping[str, Any]],
    *,
    datum_layer: str = "00_Foundation_Datums",
    sketch_layer: str = "00_Foundation_Sketches",
    section_cut_width: float = 5.0,
    structural_slugs: Sequence[str] = (
        "concrete_board_formed",
        "timber_douglas_fir",
        "clt_plywood_laminated",
        "steel_a36",
        "stone_oregon_basalt",
        "brick_fired_clay",
        "wood_boxwood_oiled",
        "wood_walnut_oiled",
        "wood_beech_steamed",
    ),
    envelope_slugs: Sequence[str] = (
        "insulation_xps_rigid",
        "glass_architectural",
        "brick_fired_clay",
        "clt_plywood_laminated",
    ),
) -> list[dict[str, Any]]:
    """Populate preset ``SectionPlane`` cuts and 1-click ``SavedView`` inspection tabs.

    Configures scene shadows, ambient occlusion, layer-hatch fills, heavy section cut ink,
    section planes, and organized ``SavedView`` tabs across ``01_Overview``, ``02_Sections``,
    and ``03_Audits``. Starts with all section cuts deactivated so opening the ``.igz`` shows
    the full clean assembly while each saved tab activates its corresponding cut in one click.

    Args:
        scene: Live IngeTrazo ``core.scene.Scene`` instance.
        model: Parametric :class:`FoundationModel` instance.
        section_presets: Preset section definitions keyed by slug containing ``label``,
            ``normal``, ``d``, and ``active`` keys.
        datum_layer: Name of the foundation datum grid layer.
        sketch_layer: Name of the foundation 2D sketch layer.
        section_cut_width: Viewport section cut outline width in pixels.
        structural_slugs: Material slugs treated as structural elements in ``08_Structure_Only``.
        envelope_slugs: Material slugs treated as envelope elements in ``09_Thermal_Envelope``.

    Returns:
        List of summary dictionaries describing every registered :class:`SavedView`.
    """
    from core.saved_views import SavedView
    from core.section import SectionPlane
    from core.style import Style
    from PySide6.QtGui import QVector3D

    (min_x, min_y, min_z), (max_x, max_y, max_z) = foundation_bounding_box(model)
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)
    cz = 0.5 * (min_z + max_z)
    span = max(max_x - min_x, max_y - min_y, max_z - min_z, 0.5)

    scene.show_axes = False
    scene.shadows.enabled = True
    scene.shadows.month = 6
    scene.shadows.hour = 14
    scene.shadows.minute = 30

    scene.display_style.ambient_occlusion = True
    scene.display_style.ao_distance = 0.35
    scene.display_style.ao_intensity = 1.25
    scene.display_style.section_fill = True
    scene.display_style.section_fill_pattern = "layers"
    scene.display_style.section_cut_width = float(section_cut_width)

    shaded_style_dict = scene.display_style.to_dict()
    sketch_style = Style.from_dict(shaded_style_dict)
    sketch_style.hand_drawn = True
    sketch_style.hand_style = "sketch"
    sketch_style.hand_amount = 4
    sketch_style.hand_double = True
    sketch_style.shadow_fill = "hatch"
    sketch_style_dict = sketch_style.to_dict()
    shadow_dict = scene.shadows.to_dict()

    if not hasattr(scene, "scene_folders") or scene.scene_folders is None:
        scene.scene_folders = []
    _ensure_folders(scene.scene_folders, INSPECTION_SCENE_FOLDERS)

    registered_planes: list[tuple[Any, tuple[float, float, float], str]] = []
    for _, cfg in section_presets.items():
        if not cfg.get("active"):
            continue
        nx, ny, nz = (float(v) for v in cfg["normal"])  # type: ignore[union-attr]
        d = float(cfg["d"])  # type: ignore[arg-type]
        symbol = chr(ord("A") + len(scene.section_planes))
        sp = SectionPlane(
            point=QVector3D(nx * d, ny * d, nz * d),
            normal=QVector3D(nx, ny, nz),
            name=str(cfg["label"]),
            symbol=symbol,
            active=False,
            hidden=True,
        )
        sp.fill = {"pattern": "layers"}
        scene.section_planes.append(sp)
        registered_planes.append((sp, (nx, ny, nz), str(cfg["label"])))

    scene.set_active_section(None)
    scene.show_section_planes = False
    scene.show_section_cuts = True

    summaries: list[dict[str, Any]] = []

    def _add_view(
        *,
        name: str,
        folder: str,
        target: tuple[float, float, float],
        distance: float,
        yaw: float,
        pitch: float,
        perspective: bool,
        hidden_layers: Sequence[str],
        style_dict: dict[str, Any],
        active_uid: int | None,
        cuts_shown: bool = True,
    ) -> None:
        section_state = {
            "active": active_uid,
            "planes_shown": False,
            "cuts_shown": cuts_shown,
        }
        view = SavedView(
            name=name,
            target=target,
            distance=distance,
            yaw=yaw,
            pitch=pitch,
            fov_deg=45.0,
            perspective=perspective,
            hidden_layers=list(hidden_layers),
            style=style_dict,
            section=section_state,
            shadows=shadow_dict,
            folder=folder,
        )
        scene.saved_views.append(view)
        summaries.append(
            {
                "name": name,
                "folder": folder,
                "perspective": perspective,
                "active_section": active_uid,
                "hidden_layers": list(hidden_layers),
            }
        )

    foundation_layers = [datum_layer, sketch_layer]
    _add_view(
        name="01_Iso_Overview",
        folder="01_Overview",
        target=(cx, cy, cz),
        distance=span * 1.55,
        yaw=-0.82,
        pitch=0.44,
        perspective=True,
        hidden_layers=foundation_layers,
        style_dict=shaded_style_dict,
        active_uid=None,
    )
    _add_view(
        name="01b_Iso_With_Sketches",
        folder="01_Overview",
        target=(cx, cy, cz),
        distance=span * 1.55,
        yaw=-0.82,
        pitch=0.44,
        perspective=True,
        hidden_layers=[],
        style_dict=shaded_style_dict,
        active_uid=None,
    )

    for idx, (sp, (nx, ny, nz), label) in enumerate(registered_planes):
        if abs(nz) > 0.9:
            cam_perspective, cam_yaw, cam_pitch, cam_dist = False, 0.0, 1.55, span * 1.45
        elif abs(nx) > 0.2 and abs(ny) > 0.2:
            cam_perspective, cam_yaw, cam_pitch, cam_dist = True, -0.82, 0.48, span * 1.65
        elif abs(nx) >= abs(ny):
            cam_perspective = True
            cam_yaw = 0.68 if nx > 0 else -0.82
            cam_pitch, cam_dist = 0.44, span * 1.65
        else:
            cam_perspective = True
            cam_yaw = 2.35 if ny > 0 else -0.78
            cam_pitch, cam_dist = 0.44, span * 1.65

        short = _short_view_label(label)
        _add_view(
            name=f"02_{sp.symbol}_{short}",
            folder="02_Sections",
            target=(cx, cy, cz),
            distance=cam_dist,
            yaw=cam_yaw,
            pitch=cam_pitch,
            perspective=cam_perspective,
            hidden_layers=foundation_layers,
            style_dict=shaded_style_dict,
            active_uid=sp.uid,
            cuts_shown=True,
        )
        if idx == 0:
            _add_view(
                name=f"03_{sp.symbol}_Sketch",
                folder="02_Sections",
                target=(cx, cy, cz),
                distance=cam_dist,
                yaw=cam_yaw,
                pitch=cam_pitch,
                perspective=cam_perspective,
                hidden_layers=foundation_layers,
                style_dict=sketch_style_dict,
                active_uid=sp.uid,
                cuts_shown=True,
            )

    all_mat_layers = [
        lyr.name for lyr in getattr(scene, "layers", []) if str(lyr.name).startswith("Mat_")
    ]
    _add_view(
        name="07_Foundation_Sketches",
        folder="03_Audits",
        target=(cx, cy, cz),
        distance=span * 1.55,
        yaw=-0.82,
        pitch=0.44,
        perspective=True,
        hidden_layers=all_mat_layers,
        style_dict=shaded_style_dict,
        active_uid=None,
        cuts_shown=False,
    )

    used_slugs = {op.material_slug for op in model.solids}
    used_layers_by_slug: dict[str, str] = {}
    for slug in used_slugs:
        info = to_ingetrazo_dict(ALL_MATERIALS.get(slug) or get_material(slug))
        used_layers_by_slug[slug] = str(info["layer_name"])

    struct_set = set(structural_slugs)
    has_struct = bool(used_slugs & struct_set)
    has_non_struct = bool(used_slugs - struct_set)
    if has_struct and has_non_struct:
        hidden_struct = foundation_layers + [
            lyr_name
            for slug, lyr_name in used_layers_by_slug.items()
            if slug not in struct_set
        ]
        _add_view(
            name="08_Structure_Only",
            folder="03_Audits",
            target=(cx, cy, cz),
            distance=span * 1.55,
            yaw=-0.82,
            pitch=0.44,
            perspective=True,
            hidden_layers=sorted(set(hidden_struct)),
            style_dict=shaded_style_dict,
            active_uid=None,
        )

    env_set = set(envelope_slugs)
    has_env = bool(used_slugs & {"insulation_xps_rigid", "glass_architectural"})
    has_non_env = bool(used_slugs - env_set)
    if has_env and has_non_env:
        hidden_env = foundation_layers + [
            lyr_name
            for slug, lyr_name in used_layers_by_slug.items()
            if slug not in env_set
        ]
        _add_view(
            name="09_Thermal_Envelope",
            folder="03_Audits",
            target=(cx, cy, cz),
            distance=span * 1.55,
            yaw=-0.82,
            pitch=0.44,
            perspective=True,
            hidden_layers=sorted(set(hidden_env)),
            style_dict=shaded_style_dict,
            active_uid=None,
        )

    return summaries
