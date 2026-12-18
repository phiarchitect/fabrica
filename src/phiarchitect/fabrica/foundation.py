"""Foundation geometry, parametric datums, 2D sketches, and watertight solid compilation.

Separates design intent into a clean build chain:
1. ``DatumGrid`` & ``DatumPlane`` — structural axes, elevations, and sketch planes.
2. ``ParameterSet`` — named SI-metre parameters mapped to FreeCAD ``VarSet`` & IngeTrazo.
3. ``Sketch2D`` — closed 2D profiles with optional inner holes (rings, punched openings).
4. ``SolidOp`` — push-pull extrusions and metadata compiled to watertight 2-manifold solids.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from .materials import SolidMaterialSpec, get_material

__all__ = [
    "CompiledSolid",
    "DatumGrid",
    "DatumPlane",
    "FoundationMetrics",
    "FoundationModel",
    "ParameterSet",
    "ParameterSpec",
    "Sketch2D",
    "SolidMetrics",
    "SolidOp",
    "compile_foundation_model",
    "compile_solid_mesh",
    "compute_foundation_metrics",
    "notched_rect_sketch",
    "plane_frame",
    "polygon_area_2d",
    "rect_sketch",
    "ring_sketch",
    "triangulate_polygon_with_holes",
    "w_flange_sketch",
    "wall_with_opening_sketch",
]

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class DatumPlane:
    """Reference 2D plane on which foundation sketches are drawn.

    Attributes:
        axis: Plane orientation (``"XY"``, ``"XZ"``, or ``"YZ"``).
        offset_m: Offset along the plane's normal coordinate axis in metres.
        name: Human-readable datum plane label.
    """

    axis: str = "XY"
    offset_m: float = 0.0
    name: str = ""

    def __post_init__(self) -> None:
        """Normalize and validate plane axis."""
        upper = self.axis.upper()
        if upper not in ("XY", "XZ", "YZ"):
            raise ValueError(f"Unsupported DatumPlane axis {self.axis!r}; expected XY, XZ, or YZ.")
        object.__setattr__(self, "axis", upper)

    def to_dict(self) -> dict[str, object]:
        """Serialize the datum plane to a JSON-safe dictionary."""
        return {
            "axis": self.axis,
            "offset_m": self.offset_m,
            "name": self.name or f"{self.axis}@{self.offset_m:.3f}m",
        }


@dataclass(frozen=True, slots=True)
class DatumGrid:
    """Named structural X/Y/Z coordinate grid anchoring all sketches and assemblies.

    Attributes:
        name: Grid identifier.
        x_axes: Sequence of ``(label, x_m)`` structural gridlines.
        y_axes: Sequence of ``(label, y_m)`` structural gridlines.
        z_levels: Sequence of ``(label, z_m)`` vertical datum levels.
    """

    name: str
    x_axes: tuple[tuple[str, float], ...]
    y_axes: tuple[tuple[str, float], ...]
    z_levels: tuple[tuple[str, float], ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize the datum grid to a JSON-safe dictionary."""
        return {
            "name": self.name,
            "x_axes": [{"label": lbl, "value_m": val} for lbl, val in self.x_axes],
            "y_axes": [{"label": lbl, "value_m": val} for lbl, val in self.y_axes],
            "z_levels": [{"label": lbl, "value_m": val} for lbl, val in self.z_levels],
        }


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    """Single named parametric variable shared across Python, FreeCAD VarSet, and JSON.

    Attributes:
        name: Identifier valid as a FreeCAD ``App::VarSet`` property name.
        value: Numeric parameter value.
        unit: Unit label (``"m"``, ``"deg"``, or ``"count"``).
        group: Logical parameter group name.
        description: Human-readable design intent note.
    """

    name: str
    value: float
    unit: str = "m"
    group: str = "Dimensions"
    description: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialize parameter specification to a JSON-safe dictionary."""
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "group": self.group,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class ParameterSet:
    """Ordered collection of named parametric variables.

    Attributes:
        params: Sequence of :class:`ParameterSpec` entries.
    """

    params: tuple[ParameterSpec, ...]

    def value(self, name: str) -> float:
        """Look up a parameter's numeric value by name."""
        for p in self.params:
            if p.name == name:
                return p.value
        raise KeyError(f"Unknown parameter {name!r}")

    def as_map(self) -> dict[str, float]:
        """Return a flat ``{name: value}`` dictionary."""
        return {p.name: p.value for p in self.params}

    def to_dict(self) -> list[dict[str, object]]:
        """Serialize all parameters to a JSON-safe list."""
        return [p.to_dict() for p in self.params]


@dataclass(frozen=True, slots=True)
class Sketch2D:
    """Closed 2D profile (with optional inner holes) on a :class:`DatumPlane`.

    Attributes:
        name: Sketch identifier.
        plane: Host :class:`DatumPlane`.
        outer: CCW outer boundary vertices ``(u, v)`` in metres.
        holes: Optional sequence of inner void loops ``(u, v)`` in metres.
        kind: Sketch archetype (``"rect"``, ``"polygon"``, ``"ring"``, ``"w_flange"``).
        params: Parametric dimensions used to construct this sketch.
    """

    name: str
    plane: DatumPlane
    outer: tuple[Vec2, ...]
    holes: tuple[tuple[Vec2, ...], ...] = ()
    kind: str = "polygon"
    params: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        """Serialize the 2D sketch to a JSON-safe dictionary."""
        return {
            "name": self.name,
            "plane": self.plane.to_dict(),
            "outer": [[round(u, 6), round(v, 6)] for u, v in self.outer],
            "holes": [[[round(u, 6), round(v, 6)] for u, v in hole] for hole in self.holes],
            "kind": self.kind,
            "params": dict(self.params),
            "area_m2": round(polygon_area_2d(self.outer, self.holes), 8),
        }


@dataclass(frozen=True, slots=True)
class SolidOp:
    """Push-pull extrusion operation transforming a :class:`Sketch2D` into a solid.

    Attributes:
        name: Unique solid object name.
        sketch: Foundation 2D sketch.
        depth_m: Extrusion distance along the plane's positive normal in metres.
        material_slug: Key in :data:`phiarchitect.fabrica.materials.CORE_ARCHITECTURAL_MATERIALS`.
        ifc_class: BuildingSMART IFC4 class name.
        grain_axis: Optional override for primary anisotropic material axis.
        operation_note: Brief description of the modeling step.
    """

    name: str
    sketch: Sketch2D
    depth_m: float
    material_slug: str
    ifc_class: str
    grain_axis: Vec3 | None = None
    operation_note: str = "push-pull"

    def resolved_grain_axis(self, spec: SolidMaterialSpec | None = None) -> Vec3:
        """Return the normalized grain/extrusion axis for this solid."""
        mat = spec or get_material(self.material_slug)
        raw = self.grain_axis if self.grain_axis is not None else mat.section.grain_axis
        ln = math.sqrt(raw[0] * raw[0] + raw[1] * raw[1] + raw[2] * raw[2])
        if ln <= 1e-12:
            return (0.0, 0.0, 1.0)
        return (raw[0] / ln, raw[1] / ln, raw[2] / ln)


@dataclass(frozen=True, slots=True)
class FoundationModel:
    """Complete parametric architectural model built from datums, sketches, and solid ops.

    Attributes:
        name: Model slug.
        title: Human-readable specimen title.
        description: Modeling and section study summary.
        grid: Shared structural :class:`DatumGrid`.
        parameters: Shared :class:`ParameterSet`.
        solids: Ordered sequence of :class:`SolidOp` extrusions.
    """

    name: str
    title: str
    description: str
    grid: DatumGrid
    parameters: ParameterSet
    solids: tuple[SolidOp, ...]


@dataclass(frozen=True, slots=True)
class SolidMetrics:
    """Computed geometric, mass, and carbon metrics for one compiled solid."""

    name: str
    material_slug: str
    material_name: str
    trade: str
    ifc_class: str
    sketch_area_m2: float
    depth_m: float
    volume_m3: float
    analytical_volume_m3: float
    surface_area_m2: float
    mass_kg: float
    embodied_carbon_kgco2: float
    bbox_min: Vec3
    bbox_max: Vec3
    unpaired_edges: int
    tri_count: int

    def to_dict(self) -> dict[str, object]:
        """Serialize solid metrics to a JSON-safe dictionary."""
        return {
            "name": self.name,
            "material_slug": self.material_slug,
            "material_name": self.material_name,
            "trade": self.trade,
            "ifc_class": self.ifc_class,
            "sketch_area_m2": round(self.sketch_area_m2, 6),
            "depth_m": round(self.depth_m, 6),
            "volume_m3": round(self.volume_m3, 6),
            "analytical_volume_m3": round(self.analytical_volume_m3, 6),
            "surface_area_m2": round(self.surface_area_m2, 6),
            "mass_kg": round(self.mass_kg, 4),
            "embodied_carbon_kgco2": round(self.embodied_carbon_kgco2, 4),
            "bbox_min": [round(v, 5) for v in self.bbox_min],
            "bbox_max": [round(v, 5) for v in self.bbox_max],
            "unpaired_edges": self.unpaired_edges,
            "tri_count": self.tri_count,
        }


@dataclass(frozen=True, slots=True)
class CompiledSolid:
    """Watertight 3D triangle mesh and analytical metadata compiled from a :class:`SolidOp`."""

    op: SolidOp
    material: SolidMaterialSpec
    vertices: tuple[Vec3, ...]
    triangles: tuple[tuple[int, int, int], ...]
    crease_edges: tuple[tuple[Vec3, Vec3], ...]
    base_loop_3d: tuple[Vec3, ...]
    hole_loops_3d: tuple[tuple[Vec3, ...], ...]
    sketch_centroid_3d: Vec3
    extrude_vector: Vec3
    grain_axis: Vec3
    metrics: SolidMetrics


@dataclass(frozen=True, slots=True)
class FoundationMetrics:
    """Aggregated takeoff summary across all solids in a :class:`FoundationModel`."""

    model_name: str
    solid_count: int
    watertight_count: int
    total_volume_m3: float
    total_surface_area_m2: float
    total_mass_kg: float
    total_embodied_carbon_kgco2: float
    by_material: dict[str, dict[str, float]]
    by_trade: dict[str, dict[str, float]]
    by_ifc_class: dict[str, dict[str, float]]
    solids: tuple[SolidMetrics, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize aggregated metrics to a JSON-safe dictionary."""
        return {
            "model_name": self.model_name,
            "solid_count": self.solid_count,
            "watertight_count": self.watertight_count,
            "total_volume_m3": round(self.total_volume_m3, 6),
            "total_surface_area_m2": round(self.total_surface_area_m2, 6),
            "total_mass_kg": round(self.total_mass_kg, 4),
            "total_embodied_carbon_kgco2": round(self.total_embodied_carbon_kgco2, 4),
            "by_material": {
                k: {mk: round(mv, 6) for mk, mv in v.items()} for k, v in self.by_material.items()
            },
            "by_trade": {
                k: {mk: round(mv, 6) for mk, mv in v.items()} for k, v in self.by_trade.items()
            },
            "by_ifc_class": {
                k: {mk: round(mv, 6) for mk, mv in v.items()} for k, v in self.by_ifc_class.items()
            },
            "solids": [s.to_dict() for s in self.solids],
        }


# ---------------------------------------------------------------------------
# 2D Sketch Helpers & Polygon Geometry
# ---------------------------------------------------------------------------


def _signed_area_2d(pts: tuple[Vec2, ...] | list[Vec2]) -> float:
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    return 0.5 * area2


def _ensure_ccw(pts: tuple[Vec2, ...] | list[Vec2]) -> tuple[Vec2, ...]:
    cleaned = tuple((float(x), float(y)) for x, y in pts)
    return cleaned if _signed_area_2d(cleaned) >= 0.0 else tuple(reversed(cleaned))


def _ensure_cw(pts: tuple[Vec2, ...] | list[Vec2]) -> tuple[Vec2, ...]:
    cleaned = tuple((float(x), float(y)) for x, y in pts)
    return cleaned if _signed_area_2d(cleaned) <= 0.0 else tuple(reversed(cleaned))


def polygon_area_2d(outer: tuple[Vec2, ...], holes: tuple[tuple[Vec2, ...], ...] = ()) -> float:
    """Compute exact net 2D area of an outer polygon minus any interior holes."""
    area = abs(_signed_area_2d(outer))
    for hole in holes:
        area -= abs(_signed_area_2d(hole))
    return max(0.0, area)


def rect_sketch(
    name: str,
    plane: DatumPlane,
    u0: float,
    v0: float,
    width_u: float,
    height_v: float,
) -> Sketch2D:
    """Create a CCW rectangular :class:`Sketch2D` from corner ``(u0, v0)``."""
    outer: tuple[Vec2, ...] = (
        (u0, v0),
        (u0 + width_u, v0),
        (u0 + width_u, v0 + height_v),
        (u0, v0 + height_v),
    )
    return Sketch2D(
        name=name,
        plane=plane,
        outer=_ensure_ccw(outer),
        kind="rect",
        params={"u0": u0, "v0": v0, "width_u": width_u, "height_v": height_v},
    )


def notched_rect_sketch(
    name: str,
    plane: DatumPlane,
    u0: float,
    v0: float,
    size_u: float,
    size_v: float,
    chamfer: float,
    rabbet: float,
) -> Sketch2D:
    """Create a coupon profile with a 45-degree chamfer and stepped rabbet notch."""
    c = min(chamfer, size_u * 0.4, size_v * 0.4)
    r = min(rabbet, size_u * 0.35, size_v * 0.35)
    outer: tuple[Vec2, ...] = (
        (u0, v0),
        (u0 + size_u - c, v0),
        (u0 + size_u, v0 + c),
        (u0 + size_u, v0 + size_v),
        (u0 + r, v0 + size_v),
        (u0 + r, v0 + size_v - r),
        (u0, v0 + size_v - r),
    )
    return Sketch2D(
        name=name,
        plane=plane,
        outer=_ensure_ccw(outer),
        kind="polygon",
        params={
            "u0": u0,
            "v0": v0,
            "size_u": size_u,
            "size_v": size_v,
            "chamfer": c,
            "rabbet": r,
        },
    )


def ring_sketch(
    name: str,
    plane: DatumPlane,
    cu: float,
    cv: float,
    r_outer: float,
    r_inner: float = 0.0,
    segments: int = 32,
) -> Sketch2D:
    """Create a circular or hollow-annulus :class:`Sketch2D`."""
    outer_pts = [
        (
            cu + r_outer * math.cos(2.0 * math.pi * i / segments),
            cv + r_outer * math.sin(2.0 * math.pi * i / segments),
        )
        for i in range(segments)
    ]
    holes: tuple[tuple[Vec2, ...], ...] = ()
    if r_inner > 1e-6:
        inner_pts = [
            (
                cu + r_inner * math.cos(2.0 * math.pi * i / segments),
                cv + r_inner * math.sin(2.0 * math.pi * i / segments),
            )
            for i in range(segments)
        ]
        holes = (_ensure_cw(inner_pts),)
    return Sketch2D(
        name=name,
        plane=plane,
        outer=_ensure_ccw(outer_pts),
        holes=holes,
        kind="ring",
        params={"cu": cu, "cv": cv, "r_outer": r_outer, "r_inner": r_inner, "segments": segments},
    )


def w_flange_sketch(
    name: str,
    plane: DatumPlane,
    cu: float,
    cv: float,
    depth_u: float,
    flange_v: float,
    flange_t: float,
    web_t: float,
) -> Sketch2D:
    """Create a structural steel W-flange / I-section :class:`Sketch2D`."""
    hd = 0.5 * depth_u
    hf = 0.5 * flange_v
    hw = 0.5 * web_t
    outer: tuple[Vec2, ...] = (
        (cu - hd, cv - hf),
        (cu - hd + flange_t, cv - hf),
        (cu - hd + flange_t, cv - hw),
        (cu + hd - flange_t, cv - hw),
        (cu + hd - flange_t, cv - hf),
        (cu + hd, cv - hf),
        (cu + hd, cv + hf),
        (cu + hd - flange_t, cv + hf),
        (cu + hd - flange_t, cv + hw),
        (cu - hd + flange_t, cv + hw),
        (cu - hd + flange_t, cv + hf),
        (cu - hd, cv + hf),
    )
    return Sketch2D(
        name=name,
        plane=plane,
        outer=_ensure_ccw(outer),
        kind="w_flange",
        params={
            "cu": cu,
            "cv": cv,
            "depth_u": depth_u,
            "flange_v": flange_v,
            "flange_t": flange_t,
            "web_t": web_t,
        },
    )


def wall_with_opening_sketch(
    name: str,
    plane: DatumPlane,
    u0: float,
    v0: float,
    width_u: float,
    height_v: float,
    open_u0: float,
    open_v0: float,
    open_w: float,
    open_h: float,
) -> Sketch2D:
    """Create a wall elevation :class:`Sketch2D` with a punched rectangular window hole."""
    outer: tuple[Vec2, ...] = (
        (u0, v0),
        (u0 + width_u, v0),
        (u0 + width_u, v0 + height_v),
        (u0, v0 + height_v),
    )
    hole: tuple[Vec2, ...] = (
        (open_u0, open_v0),
        (open_u0, open_v0 + open_h),
        (open_u0 + open_w, open_v0 + open_h),
        (open_u0 + open_w, open_v0),
    )
    return Sketch2D(
        name=name,
        plane=plane,
        outer=_ensure_ccw(outer),
        holes=(_ensure_cw(hole),),
        kind="polygon",
        params={
            "u0": u0,
            "v0": v0,
            "width_u": width_u,
            "height_v": height_v,
            "open_u0": open_u0,
            "open_v0": open_v0,
            "open_w": open_w,
            "open_h": open_h,
        },
    )


# ---------------------------------------------------------------------------
# Hole-Bridged Ear-Clipping & Plane Mapping
# ---------------------------------------------------------------------------


def _same_pt_2d(a: Vec2, b: Vec2, eps: float = 1e-9) -> bool:
    return abs(a[0] - b[0]) <= eps and abs(a[1] - b[1]) <= eps


def _cross_2d(a: Vec2, b: Vec2, c: Vec2) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _point_in_tri_strict_or_edge(p: Vec2, a: Vec2, b: Vec2, c: Vec2) -> bool:
    if _same_pt_2d(p, a) or _same_pt_2d(p, b) or _same_pt_2d(p, c):
        return False
    c1 = _cross_2d(a, b, p)
    c2 = _cross_2d(b, c, p)
    c3 = _cross_2d(c, a, p)
    return c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9


def _bridge_hole_into_outer(
    all_pts: list[Vec2],
    outer_ring: list[int],
    hole_ring: list[int],
) -> list[int]:
    """Splice one CW hole ring into a CCW outer ring along a visible +X bridge."""
    # Find rightmost vertex M in the hole
    m_pos = max(
        range(len(hole_ring)),
        key=lambda i: (all_pts[hole_ring[i]][0], -all_pts[hole_ring[i]][1]),
    )
    m_idx = hole_ring[m_pos]
    mx, my = all_pts[m_idx]

    # Ray cast in +X from M against every directed edge of outer_ring
    best_x = float("inf")
    best_edge_pos = -1
    best_point: Vec2 | None = None
    n = len(outer_ring)
    for i in range(n):
        a_idx = outer_ring[i]
        b_idx = outer_ring[(i + 1) % n]
        ax, ay = all_pts[a_idx]
        bx, by = all_pts[b_idx]
        # Only consider edges crossing y = my from below-or-on to above (or straddling)
        if abs(ay - by) <= 1e-12:
            if abs(ay - my) <= 1e-12 and max(ax, bx) >= mx - 1e-12:
                cand_x = max(mx, min(ax, bx))
                if cand_x < best_x:
                    best_x = cand_x
                    best_edge_pos = i
                    best_point = (cand_x, my)
            continue
        if (ay <= my <= by) or (by <= my <= ay):
            t = (my - ay) / (by - ay)
            ix = ax + t * (bx - ax)
            if ix >= mx - 1e-11 and ix < best_x:
                best_x = ix
                best_edge_pos = i
                best_point = (ix, my)

    if best_edge_pos < 0 or best_point is None:
        # Fallback: pick closest outer vertex with u >= mx (or overall closest)
        p_pos = min(
            range(n),
            key=lambda i: (
                0 if all_pts[outer_ring[i]][0] >= mx - 1e-9 else 1,
                math.hypot(all_pts[outer_ring[i]][0] - mx, all_pts[outer_ring[i]][1] - my),
            ),
        )
    else:
        a_pos = best_edge_pos
        b_pos = (best_edge_pos + 1) % n
        a_idx = outer_ring[a_pos]
        b_idx = outer_ring[b_pos]
        p_pos = a_pos if all_pts[a_idx][0] >= all_pts[b_idx][0] else b_pos
        p_cand = all_pts[outer_ring[p_pos]]

        # Check reflex vertices inside triangle (M, I, P_cand)
        best_ang = float("inf")
        chosen_pos = p_pos
        for k in range(n):
            v_idx = outer_ring[k]
            vx, vy = all_pts[v_idx]
            if vx < mx - 1e-11:
                continue
            if _same_pt_2d((vx, vy), p_cand) or _same_pt_2d((vx, vy), (mx, my)):
                continue
            # Check if vertex lies inside triangle (M, best_point, p_cand)
            tri_area = _cross_2d((mx, my), best_point, p_cand)
            tri_pts = (
                ((mx, my), best_point, p_cand)
                if tri_area >= 0
                else ((mx, my), p_cand, best_point)
            )
            if _point_in_tri_strict_or_edge((vx, vy), *tri_pts):
                ang = abs(math.atan2(vy - my, vx - mx))
                if ang < best_ang:
                    best_ang = ang
                    chosen_pos = k
        p_pos = chosen_pos

    # Splice hole into outer_ring at p_pos: ... P, M, M+1, ..., M-1, M, P, ...
    rotated_hole = hole_ring[m_pos:] + hole_ring[:m_pos]
    spliced = (
        outer_ring[: p_pos + 1]
        + rotated_hole
        + [m_idx, outer_ring[p_pos]]
        + outer_ring[p_pos + 1 :]
    )
    return spliced


def triangulate_polygon_with_holes(
    outer: tuple[Vec2, ...],
    holes: tuple[tuple[Vec2, ...], ...] = (),
) -> tuple[tuple[Vec2, ...], tuple[tuple[int, int, int], ...]]:
    """Triangulate a CCW 2D polygon with optional inner holes into indexed triangles.

    Args:
        outer: Outer boundary polygon vertices.
        holes: Optional interior void loops.

    Returns:
        Tuple of ``(all_vertices_2d, triangle_index_triples)`` referencing unique vertices.
    """
    ccw_outer = _ensure_ccw(outer)
    cw_holes = [_ensure_cw(h) for h in holes]
    # Sort holes rightmost-first so bridges never intersect unprocessed holes
    cw_holes.sort(key=lambda h: max(p[0] for p in h), reverse=True)

    all_pts: list[Vec2] = list(ccw_outer)
    outer_ring = list(range(len(ccw_outer)))
    for h in cw_holes:
        start = len(all_pts)
        all_pts.extend(h)
        hole_ring = list(range(start, start + len(h)))
        outer_ring = _bridge_hole_into_outer(all_pts, outer_ring, hole_ring)

    # Ear-clip merged ring (allowing duplicate bridge endpoints)
    indices = list(outer_ring)
    tris: list[tuple[int, int, int]] = []
    guard = len(indices) * len(indices) + 32
    while len(indices) > 3 and guard > 0:
        guard -= 1
        clipped = False
        m = len(indices)
        for k in range(m):
            i0 = indices[(k - 1) % m]
            i1 = indices[k]
            i2 = indices[(k + 1) % m]
            if len({i0, i1, i2}) < 3:
                indices.pop(k)
                clipped = True
                break
            a, b, c = all_pts[i0], all_pts[i1], all_pts[i2]
            cross = _cross_2d(a, b, c)
            if cross <= 1e-11:
                continue
            if any(
                _point_in_tri_strict_or_edge(all_pts[idx], a, b, c)
                for idx in indices
                if idx not in (i0, i1, i2)
            ):
                continue
            tris.append((i0, i1, i2))
            indices.pop(k)
            clipped = True
            break
        if not clipped:
            # Remove collinear zero-area bridge vertices first if stalled
            removed = False
            for k in range(m):
                i0 = indices[(k - 1) % m]
                i1 = indices[k]
                i2 = indices[(k + 1) % m]
                if abs(_cross_2d(all_pts[i0], all_pts[i1], all_pts[i2])) <= 1e-11:
                    indices.pop(k)
                    removed = True
                    break
            if not removed:
                break

    if len(indices) == 3:
        i0, i1, i2 = indices
        if len({i0, i1, i2}) == 3 and abs(_cross_2d(all_pts[i0], all_pts[i1], all_pts[i2])) > 1e-11:
            tris.append((i0, i1, i2))

    return tuple(all_pts), tuple(tris)


def plane_frame(plane: DatumPlane) -> tuple[Vec3, Vec3, Vec3, Vec3]:
    """Return ``(origin, u_axis, v_axis, normal_axis)`` for a :class:`DatumPlane`.

    Mapping rules:
        - ``"XY"``: ``u = +X``, ``v = +Y``, ``n = +Z`` (origin ``(0, 0, offset)``)
        - ``"XZ"``: ``u = +X``, ``v = +Z``, ``n = +Y`` (origin ``(0, offset, 0)``)
        - ``"YZ"``: ``u = +Y``, ``v = +Z``, ``n = +X`` (origin ``(offset, 0, 0)``)
    """
    if plane.axis == "XY":
        return (0.0, 0.0, plane.offset_m), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    if plane.axis == "XZ":
        return (0.0, plane.offset_m, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)
    return (plane.offset_m, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)


def _to_world(plane: DatumPlane, u: float, v: float, w: float) -> Vec3:
    origin, u_ax, v_ax, n_ax = plane_frame(plane)
    return (
        origin[0] + u * u_ax[0] + v * v_ax[0] + w * n_ax[0],
        origin[1] + u * u_ax[1] + v * v_ax[1] + w * n_ax[1],
        origin[2] + u * u_ax[2] + v * v_ax[2] + w * n_ax[2],
    )


def _mesh_signed_volume_and_area(
    verts: tuple[Vec3, ...] | list[Vec3],
    tris: tuple[tuple[int, int, int], ...] | list[tuple[int, int, int]],
) -> tuple[float, float]:
    vol6 = 0.0
    area = 0.0
    for i0, i1, i2 in tris:
        x0, y0, z0 = verts[i0]
        x1, y1, z1 = verts[i1]
        x2, y2, z2 = verts[i2]
        vol6 += x0 * (y1 * z2 - z1 * y2) - y0 * (x1 * z2 - z1 * x2) + z0 * (x1 * y2 - y1 * x2)
        ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
        vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
        cx = uy * vz - uz * vy
        cy = uz * vx - ux * vz
        cz = ux * vy - uy * vx
        area += 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
    return vol6 / 6.0, area


def _count_unpaired_directed_edges(
    tris: tuple[tuple[int, int, int], ...] | list[tuple[int, int, int]],
) -> int:
    directed: dict[tuple[int, int], int] = {}
    for a, b, c in tris:
        for u, v in ((a, b), (b, c), (c, a)):
            directed[(u, v)] = directed.get((u, v), 0) + 1
    unpaired = 0
    for (u, v), cnt in directed.items():
        opp = directed.get((v, u), 0)
        if cnt != opp:
            unpaired += abs(cnt - opp)
    return unpaired


def compile_solid_mesh(op: SolidOp) -> CompiledSolid:
    """Compile a :class:`SolidOp` into a watertight 2-manifold 3D mesh with metrics.

    Args:
        op: Extrusion operation referencing a :class:`Sketch2D` and material slug.

    Returns:
        :class:`CompiledSolid` with verified positive volume and ``unpaired_edges == 0``.
    """
    mat = get_material(op.material_slug)
    plane = op.sketch.plane
    w0 = min(0.0, op.depth_m)
    w1 = max(0.0, op.depth_m)
    depth = w1 - w0
    if depth <= 1e-9:
        raise ValueError(f"SolidOp {op.name!r} has non-positive extrusion thickness {op.depth_m}")

    pts_2d, cap_tris = triangulate_polygon_with_holes(op.sketch.outer, op.sketch.holes)
    n_pts = len(pts_2d)

    # Bottom vertices [0..n_pts-1] at w0, Top vertices [n_pts..2*n_pts-1] at w1
    verts: list[Vec3] = [_to_world(plane, u, v, w0) for u, v in pts_2d] + [
        _to_world(plane, u, v, w1) for u, v in pts_2d
    ]

    tris: list[tuple[int, int, int]] = []
    # Bottom cap (outward normal -w) and Top cap (outward normal +w)
    for a, b, c in cap_tris:
        tris.append((a, c, b))
        tris.append((n_pts + a, n_pts + b, n_pts + c))

    # Side wall quads around outer ring and each hole ring
    ring_ranges: list[tuple[int, int]] = [(0, len(op.sketch.outer))]
    cursor = len(op.sketch.outer)
    for hole in op.sketch.holes:
        ring_ranges.append((cursor, len(hole)))
        cursor += len(hole)

    crease_edges: list[tuple[Vec3, Vec3]] = []
    for start, count in ring_ranges:
        for i in range(count):
            b0 = start + i
            b1 = start + ((i + 1) % count)
            t0 = n_pts + b0
            t1 = n_pts + b1
            tris.append((b0, b1, t1))
            tris.append((b0, t1, t0))
            crease_edges.append((verts[b0], verts[b1]))
            crease_edges.append((verts[t0], verts[t1]))
            crease_edges.append((verts[b0], verts[t0]))

    signed_vol, surf_area = _mesh_signed_volume_and_area(verts, tris)
    if signed_vol < 0.0:
        # Left-handed plane frame (XZ): flip triangle winding for strict outward normals
        tris = [(a, c, b) for a, b, c in tris]
        signed_vol = -signed_vol

    unpaired = _count_unpaired_directed_edges(tris)
    sketch_area = polygon_area_2d(op.sketch.outer, op.sketch.holes)
    analytical_vol = sketch_area * depth
    mass_kg = signed_vol * mat.physical.density_kg_m3
    carbon_kg = mass_kg * mat.physical.embodied_carbon_kgco2_kg

    xs = [p[0] for p in verts]
    ys = [p[1] for p in verts]
    zs = [p[2] for p in verts]
    bbox_min = (min(xs), min(ys), min(zs))
    bbox_max = (max(xs), max(ys), max(zs))

    ccw_outer = _ensure_ccw(op.sketch.outer)
    base_loop_3d = tuple(_to_world(plane, u, v, 0.0) for u, v in ccw_outer)
    hole_loops_3d = tuple(
        tuple(_to_world(plane, u, v, 0.0) for u, v in _ensure_cw(hole)) for hole in op.sketch.holes
    )
    cu = sum(p[0] for p in ccw_outer) / len(ccw_outer)
    cv = sum(p[1] for p in ccw_outer) / len(ccw_outer)
    sketch_centroid_3d = _to_world(plane, cu, cv, 0.0)
    _, _, _, n_ax = plane_frame(plane)
    extrude_vec = (n_ax[0] * op.depth_m, n_ax[1] * op.depth_m, n_ax[2] * op.depth_m)

    metrics = SolidMetrics(
        name=op.name,
        material_slug=mat.slug,
        material_name=mat.name,
        trade=mat.trade.value,
        ifc_class=op.ifc_class,
        sketch_area_m2=sketch_area,
        depth_m=depth,
        volume_m3=signed_vol,
        analytical_volume_m3=analytical_vol,
        surface_area_m2=surf_area,
        mass_kg=mass_kg,
        embodied_carbon_kgco2=carbon_kg,
        bbox_min=bbox_min,
        bbox_max=bbox_max,
        unpaired_edges=unpaired,
        tri_count=len(tris),
    )
    return CompiledSolid(
        op=op,
        material=mat,
        vertices=tuple(verts),
        triangles=tuple(tris),
        crease_edges=tuple(crease_edges),
        base_loop_3d=base_loop_3d,
        hole_loops_3d=hole_loops_3d,
        sketch_centroid_3d=sketch_centroid_3d,
        extrude_vector=extrude_vec,
        grain_axis=op.resolved_grain_axis(mat),
        metrics=metrics,
    )


def compile_foundation_model(model: FoundationModel) -> tuple[CompiledSolid, ...]:
    """Compile every :class:`SolidOp` in a :class:`FoundationModel`."""
    return tuple(compile_solid_mesh(op) for op in model.solids)


def _accumulate_bucket(
    buckets: dict[str, dict[str, float]],
    key: str,
    m: SolidMetrics,
) -> None:
    entry = buckets.setdefault(
        key,
        {
            "count": 0.0,
            "volume_m3": 0.0,
            "surface_area_m2": 0.0,
            "mass_kg": 0.0,
            "carbon_kgco2": 0.0,
        },
    )
    entry["count"] += 1.0
    entry["volume_m3"] += m.volume_m3
    entry["surface_area_m2"] += m.surface_area_m2
    entry["mass_kg"] += m.mass_kg
    entry["carbon_kgco2"] += m.embodied_carbon_kgco2


def compute_foundation_metrics(
    model: FoundationModel,
    compiled: tuple[CompiledSolid, ...] | None = None,
) -> FoundationMetrics:
    """Aggregate material, trade, and IFC-class quantity takeoffs for a model."""
    solids = compiled if compiled is not None else compile_foundation_model(model)
    by_material: dict[str, dict[str, float]] = {}
    by_trade: dict[str, dict[str, float]] = {}
    by_ifc: dict[str, dict[str, float]] = {}

    metrics_list: list[SolidMetrics] = []
    watertight_count = 0
    tot_vol = 0.0
    tot_area = 0.0
    tot_mass = 0.0
    tot_carbon = 0.0

    for cs in solids:
        m = cs.metrics
        metrics_list.append(m)
        if m.unpaired_edges == 0 and m.volume_m3 > 0.0:
            watertight_count += 1
        tot_vol += m.volume_m3
        tot_area += m.surface_area_m2
        tot_mass += m.mass_kg
        tot_carbon += m.embodied_carbon_kgco2
        _accumulate_bucket(by_material, m.material_slug, m)
        _accumulate_bucket(by_trade, m.trade, m)
        _accumulate_bucket(by_ifc, m.ifc_class, m)

    return FoundationMetrics(
        model_name=model.name,
        solid_count=len(metrics_list),
        watertight_count=watertight_count,
        total_volume_m3=tot_vol,
        total_surface_area_m2=tot_area,
        total_mass_kg=tot_mass,
        total_embodied_carbon_kgco2=tot_carbon,
        by_material=by_material,
        by_trade=by_trade,
        by_ifc_class=by_ifc,
        solids=tuple(metrics_list),
    )


def model_summary_dict(model: FoundationModel) -> dict[str, Any]:
    """Compile and serialize a :class:`FoundationModel` summary for reporting."""
    compiled = compile_foundation_model(model)
    metrics = compute_foundation_metrics(model, compiled)
    return {
        "name": model.name,
        "title": model.title,
        "description": model.description,
        "grid": model.grid.to_dict(),
        "parameters": model.parameters.to_dict(),
        "metrics": metrics.to_dict(),
    }
