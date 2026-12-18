"""Sequential multi-layer building systems, framing edges, and shell compiler for ``fabrica``.

Models walls and enclosures not as single-centerline composite extrusions, but as ordered
construction systems anchored to foundational chalk lines:

1. **Base Geometry** (:class:`CabinBaseGeometry`) — modular :class:`DatumGrid`, georeferenced
   :class:`SiteDatum`, foundation chalk perimeter, and substructure bearing support lines.
2. **Framing Types & Edges** (:class:`FramingTypeSpec`, :class:`FramingEdgeSpec`) — explicit
   reference and opposite framing faces (no imaginary sandwich centerlines), through-vs-butt
   junctions, bearing vs. non-bearing rules, and discrete member unfolding (plates, studs,
   3-stud California corners, 3-stud U-channel wall intersections, headers/jacks vs. flat
   non-bearing nailers).
3. **Sequential Outer & Inner Shells** (:class:`ShellLayerSpec`, :class:`ResolvedOuterShell`,
   :class:`ResolvedInnerShell`) — continuous exterior weather/thermal shells wrapping outside
   the frame past interior T-junctions, paired with discrete room-by-room interior shells
   wrapping each enclosed cavity, plus stepped rough/weather/finish openings.
4. **Headless System Verification** (:func:`describe_cabin_system`, :func:`lint_cabin_system`,
   :func:`impact_cabin_system`) — fast JSON topology, load-path/code linting, and locked
   blast-radius diffing.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .foundation import (
    DatumGrid,
    DatumPlane,
    FoundationMetrics,
    FoundationModel,
    ParameterSet,
    ParameterSpec,
    Sketch2D,
    SolidOp,
    Vec2,
    compute_foundation_metrics,
    polygon_area_2d,
    rect_sketch,
)
from .vocabulary import SiteDatum

__all__ = [
    "DEFAULT_FOUNDATION_FLOOR",
    "DEFAULT_FRAMING_TYPES",
    "DEFAULT_INNER_SHELL",
    "DEFAULT_OUTER_SHELLS",
    "DEFAULT_ROOF_CEILING",
    "FOOT_M",
    "INCH_M",
    "SHEET_4X8_AREA_M2",
    "BimStoreySpec",
    "BimTagSpec",
    "CabinBaseGeometry",
    "CabinSystemConfig",
    "CompiledCabinSystem",
    "FoundationFloorSpec",
    "FramingEdgeSpec",
    "FramingMember",
    "FramingTypeSpec",
    "HostedOpeningSpec",
    "JunctionRecord",
    "LintFinding",
    "ResolvedFramingEdge",
    "ResolvedInnerShell",
    "ResolvedOuterShell",
    "RoofCeilingSpec",
    "RoomCavitySpec",
    "ShellLayerSpec",
    "SteppedOpeningAperture",
    "build_cabin_system_config",
    "cabin_bim_storeys",
    "classify_bim_tag",
    "compile_cabin_system",
    "describe_cabin_system",
    "impact_cabin_system",
    "lint_cabin_system",
    "render_cabin_plan_svg",
    "summarize_bim_stock_schedule",
]

# Exact NIST PS 20 / imperial-to-SI conversion constants (1 in = 0.0254 m exact in decimal float).
INCH_M: float = 0.0254
FOOT_M: float = 0.3048
STUD_THICK_M: float = 1.5 * INCH_M  # 38.1 mm
DEPTH_2X4_M: float = 3.5 * INCH_M  # 88.9 mm
DEPTH_2X6_M: float = 5.5 * INCH_M  # 139.7 mm
HEADER_2X8_M: float = 7.25 * INCH_M  # 184.15 mm
HEADER_2X10_M: float = 9.25 * INCH_M  # 234.95 mm
SPACING_16OC_M: float = 16.0 * INCH_M  # 406.4 mm
SHEET_4FT_M: float = 48.0 * INCH_M  # 1219.2 mm
SHEET_4X8_AREA_M2: float = SHEET_4FT_M * (2.0 * SHEET_4FT_M)  # 2.972897 m^2 per 4x8 sheet


@dataclass(frozen=True, slots=True)
class FramingTypeSpec:
    """Structural and dimensional rules for a distinct wall-framing family.

    Attributes:
        slug: Canonical framing type identifier.
        label: Human-readable framing description.
        member_thick_m: Individual stud/plate thickness in metres (standard 1.5 in = 0.0381 m).
        depth_m: Framing cavity depth between inner and outer framing faces in metres.
        is_exterior: Whether this framing family forms part of the exterior thermal boundary.
        is_bearing: Whether this framing family carries floor or roof gravity loads from above.
        stud_spacing_m: Nominal on-center layout module in metres.
        top_plate_count: Number of top plates (2 for lapped bearing/exterior, 1 for partitions).
        head_deflection_gap_m: Slip gap above non-bearing top plates for roof/truss deflection.
        activity_layer: Canonical ``Capas 2.0`` activity layer name.
        material_slug: Canonical solid material key in ``fabrica.materials``.
    """

    slug: str
    label: str
    member_thick_m: float
    depth_m: float
    is_exterior: bool
    is_bearing: bool
    stud_spacing_m: float = SPACING_16OC_M
    top_plate_count: int = 2
    head_deflection_gap_m: float = 0.0
    activity_layer: str = "04_Primary_Structure"
    material_slug: str = "timber_douglas_fir"

    def to_dict(self) -> dict[str, object]:
        """Serialize the framing type specification to a JSON-safe dictionary."""
        return {
            "slug": self.slug,
            "label": self.label,
            "member_thick_m": round(self.member_thick_m, 5),
            "depth_m": round(self.depth_m, 5),
            "is_exterior": self.is_exterior,
            "is_bearing": self.is_bearing,
            "stud_spacing_m": round(self.stud_spacing_m, 5),
            "top_plate_count": self.top_plate_count,
            "head_deflection_gap_m": round(self.head_deflection_gap_m, 5),
            "activity_layer": self.activity_layer,
            "material_slug": self.material_slug,
        }


DEFAULT_FRAMING_TYPES: dict[str, FramingTypeSpec] = {
    "ext_bearing_2x6": FramingTypeSpec(
        slug="ext_bearing_2x6",
        label="2x6 Exterior Load-Bearing Frame (16 in. o.c., Double Top Plate)",
        member_thick_m=STUD_THICK_M,
        depth_m=DEPTH_2X6_M,
        is_exterior=True,
        is_bearing=True,
        top_plate_count=2,
        head_deflection_gap_m=0.0,
        activity_layer="04_Primary_Structure",
    ),
    "ext_nonbearing_2x6": FramingTypeSpec(
        slug="ext_nonbearing_2x6",
        label="2x6 Exterior Non-Bearing End Frame (16 in. o.c., Shear Tied)",
        member_thick_m=STUD_THICK_M,
        depth_m=DEPTH_2X6_M,
        is_exterior=True,
        is_bearing=False,
        top_plate_count=2,
        head_deflection_gap_m=0.0,
        activity_layer="04_Primary_Structure",
    ),
    "int_bearing_2x6": FramingTypeSpec(
        slug="int_bearing_2x6",
        label="2x6 Interior Girder/Bearing Frame (16 in. o.c., Double Top Plate)",
        member_thick_m=STUD_THICK_M,
        depth_m=DEPTH_2X6_M,
        is_exterior=False,
        is_bearing=True,
        top_plate_count=2,
        head_deflection_gap_m=0.0,
        activity_layer="04_Primary_Structure",
    ),
    "int_nonbearing_2x4": FramingTypeSpec(
        slug="int_nonbearing_2x4",
        label="2x4 Interior Non-Bearing Partition (16 in. o.c., Interlocking Double Top Plate)",
        member_thick_m=STUD_THICK_M,
        depth_m=DEPTH_2X4_M,
        is_exterior=False,
        is_bearing=False,
        top_plate_count=2,
        head_deflection_gap_m=0.0,
        activity_layer="06_Interiors_And_Furnishings",
    ),
}


@dataclass(frozen=True, slots=True)
class HostedOpeningSpec:
    """Stepped window or door assembly anchored to base geometry on a :class:`FramingEdgeSpec`.

    Openings can be positioned via four explicit geometric anchor modes (evaluated in priority):
    1. ``grid_label`` (with ``anchor_align``): locks to a named :class:`DatumGrid` axis.
    2. ``stud_station``: locks to the ``N``-th ``16 in. o.c.`` layout stud station.
    3. ``bay_span_m`` (with ``anchor_align``): aligns (default ``"center"``) within a room/bay span.
    4. ``offset_m``: explicit fallback distance in metres from ``p0``.

    Attributes:
        slug: Unique opening identifier.
        kind: Opening category (``"door"`` or ``"window"``).
        clear_width_m: Nominal unit/finish clear opening width in metres.
        sill_z_m: Sill height above top of subfloor in metres (``0.0`` for doors).
        head_z_m: Finish opening head elevation above top of subfloor in metres.
        offset_m: Fallback distance from host edge ``p0`` when no symbolic anchor is set.
        stud_station: Optional integer ``16 in. o.c.`` stud station index anchoring clear start.
        grid_label: Optional :class:`DatumGrid` axis label anchoring this opening.
        bay_span_m: Optional ``(u_min, u_max)`` room/bay interval along the host edge.
        anchor_align: Alignment relative to ``grid_label`` or ``bay_span_m``
            (``"start"``, ``"center"``, or ``"end"``).
        swing: Door swing hand (``"in_left"``, ``"in_right"``, ``"out_left"``, ``"out_right"``).
        rough_shim_gap_m: Per-side framing shim clearance added to form the Rough Opening.
        outer_trim_setback_m: Per-side weather/flange setback in outer shells.
        connects_rooms: Pair of space identifiers connected across this opening.
        header_depth_override_m: Optional manual header depth override for lint testing.
    """

    slug: str
    kind: str
    clear_width_m: float
    sill_z_m: float
    head_z_m: float
    offset_m: float = 0.0
    stud_station: int | None = None
    grid_label: str | None = None
    bay_span_m: tuple[float, float] | None = None
    anchor_align: str = "start"
    swing: str = "in_left"
    rough_shim_gap_m: float = 0.5 * INCH_M
    outer_trim_setback_m: float = 0.0
    connects_rooms: tuple[str, str] = ("", "")
    header_depth_override_m: float | None = None


@dataclass(frozen=True, slots=True)
class FramingEdgeSpec:
    """Chalk-line-anchored wall framing segment with explicit inward/offset orientation.

    Unlike single-centerline CAD walls, a :class:`FramingEdgeSpec` defines a jobsite chalk
    reference line ``p0 -> p1`` and grows its framing depth toward ``offset_side`` (``"left"``
    or ``"right"`` looking from ``p0`` toward ``p1``).

    Attributes:
        slug: Unique framing run identifier.
        framing_type: Key into :data:`DEFAULT_FRAMING_TYPES`.
        p0: Reference chalk-line start ``(x, y)`` in metres.
        p1: Reference chalk-line end ``(x, y)`` in metres.
        offset_side: Side of ``p0 -> p1`` into which the framing depth projects
            (``"left"`` = +90 deg CCW normal, ``"right"`` = -90 deg CW normal).
        start_end_rule: Corner/junction trim mode at ``p0`` (``"through"`` or ``"butt"``).
        end_end_rule: Corner/junction trim mode at ``p1`` (``"through"`` or ``"butt"``).
        butt_start_depth_m: Depth of intersecting perpendicular frame at ``p0`` when ``"butt"``.
        butt_end_depth_m: Depth of intersecting perpendicular frame at ``p1`` when ``"butt"``.
        openings: Sequence of openings hosted on this framing edge.
    """

    slug: str
    framing_type: str
    p0: Vec2
    p1: Vec2
    offset_side: str = "left"
    start_end_rule: str = "through"
    end_end_rule: str = "through"
    butt_start_depth_m: float = 0.0
    butt_end_depth_m: float = 0.0
    openings: tuple[HostedOpeningSpec, ...] = ()


@dataclass(frozen=True, slots=True)
class ShellLayerSpec:
    """Sequential exterior or interior shell layer wrapping framing faces.

    Attributes:
        slug: Unique layer identifier.
        label: Human-readable construction layer title.
        side: ``"outer"`` (wraps outside exterior framing) or ``"inner"`` (wraps room cavities).
        sequence_order: Integer installation order within its side (1, 2, ...).
        thickness_m: Layer thickness in metres.
        material_slug: Canonical solid material key in ``fabrica.materials``.
        ifc_class: BuildingSMART IFC class (typically ``"IfcCovering"``).
        activity_layer: Canonical ``Capas 2.0`` activity layer name.
        continuous_air_thermal: Whether this shell must form an unbroken perimeter ring.
    """

    slug: str
    label: str
    side: str
    sequence_order: int
    thickness_m: float
    material_slug: str
    ifc_class: str = "IfcWall"
    activity_layer: str = "05_Envelope_And_Roof"
    continuous_air_thermal: bool = False


DEFAULT_OUTER_SHELLS: tuple[ShellLayerSpec, ...] = (
    ShellLayerSpec(
        slug="outer_structural_sheathing",
        label="7/16 in. Structural Plywood Sheathing",
        side="outer",
        sequence_order=1,
        thickness_m=(7.0 / 16.0) * INCH_M,
        material_slug="clt_plywood_laminated",
        activity_layer="05_Envelope_And_Roof",
        continuous_air_thermal=True,
    ),
    ShellLayerSpec(
        slug="outer_continuous_xps",
        label="1.5 in. Continuous Rigid Exterior Insulation",
        side="outer",
        sequence_order=2,
        thickness_m=1.5 * INCH_M,
        material_slug="insulation_xps_rigid",
        activity_layer="05_Envelope_And_Roof",
        continuous_air_thermal=True,
    ),
)

DEFAULT_INNER_SHELL: ShellLayerSpec = ShellLayerSpec(
    slug="inner_room_lining",
    label="1/2 in. Interior Wood/Gypsum Room Lining",
    side="inner",
    sequence_order=1,
    thickness_m=0.5 * INCH_M,
    material_slug="clt_plywood_laminated",
    activity_layer="06_Interiors_And_Furnishings",
    continuous_air_thermal=False,
)


@dataclass(frozen=True, slots=True)
class RoomCavitySpec:
    """Enclosed interior room zone bounded by inner framing faces.

    Attributes:
        slug: Canonical room identifier.
        label: Human-readable room display name.
        habitable: Whether IRC R303 daylight/ventilation minimums apply.
        framing_bounds_min: ``(x_min, y_min)`` of the raw framing cavity in metres.
        framing_bounds_max: ``(x_max, y_max)`` of the raw framing cavity in metres.
        bounding_edges: Mapping of ``{"south", "north", "west", "east"}`` to framing edge slugs.
    """

    slug: str
    label: str
    habitable: bool
    framing_bounds_min: Vec2
    framing_bounds_max: Vec2
    bounding_edges: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CabinBaseGeometry:
    """Foundational chalk-line geometry, modular datum grid, and substructure bearing lines.

    Attributes:
        name: Base geometry identifier.
        site_datum: Georeferenced :class:`SiteDatum` for orientation and solar hooks.
        grid: Modular :class:`DatumGrid` anchoring bays and vertical elevations.
        length_x_m: Foundation outer chalk-line dimension along ``+X`` (East) in metres.
        width_y_m: Foundation outer chalk-line dimension along ``+Y`` (North) in metres.
        slab_thickness_m: Substructure slab thickness below ``Z = 0`` in metres.
        wall_height_m: Framing plate height above ``Z = 0`` in metres.
        bearing_supports: Line segments ``(p0, p1)`` providing substructure bearing support.
    """

    name: str
    site_datum: SiteDatum
    grid: DatumGrid
    length_x_m: float
    width_y_m: float
    slab_thickness_m: float
    wall_height_m: float
    bearing_supports: tuple[tuple[Vec2, Vec2], ...]

    @property
    def perimeter_ccw(self) -> tuple[Vec2, ...]:
        """Return the CCW foundation chalk perimeter (outer face of exterior framing)."""
        return (
            (0.0, 0.0),
            (self.length_x_m, 0.0),
            (self.length_x_m, self.width_y_m),
            (0.0, self.width_y_m),
        )


@dataclass(frozen=True, slots=True)
class FoundationFloorSpec:
    """Sequential crawlspace foundation, sill, girder, joist, and subfloor platform rules.

    Elevations descend from ``Z = 0.0`` (top of subfloor deck, where wall bottom plates sit):

    1. ``3/4 in.`` staggered ``4x8 ft`` T&G plywood subfloor sheets (``Z = [-subfloor_t, 0.0]``).
    2. ``2x10`` rim joists, ``16 in. o.c.`` in-line floor joists, parallel-partition backing joist,
       and mid-span solid blocking (``Z = [-subfloor_t - joist_d, -subfloor_t]``).
    3. ``2x6`` treated perimeter mudsills & ``3-ply 2x10`` central built-up dropped girder seated
       in concrete stem-wall beam pockets and interior concrete piers.
    4. ``8 in.`` concrete stem walls + ``1.5 in.`` exterior stem XPS + ``16x8 in.`` strip footing
       + ``24x24x8 in.`` interior pier spread footings.
    """

    subfloor_thick_m: float = 0.75 * INCH_M
    joist_depth_m: float = HEADER_2X10_M
    joist_spacing_m: float = SPACING_16OC_M
    max_joist_clear_span_m: float = 12.5 * FOOT_M
    sill_thick_m: float = STUD_THICK_M
    sill_width_m: float = DEPTH_2X6_M
    include_treated_sill: bool = True
    include_center_girder: bool = True
    girder_ply_count: int = 3
    include_parallel_partition_joist: bool = True
    stem_wall_thick_m: float = 8.0 * INCH_M
    stem_wall_height_m: float = 24.0 * INCH_M
    stem_xps_thick_m: float = 1.5 * INCH_M
    footing_width_m: float = 16.0 * INCH_M
    footing_thick_m: float = 8.0 * INCH_M
    pier_footing_size_m: float = 24.0 * INCH_M
    pier_column_size_m: float = 8.0 * INCH_M
    sheathing_laps_rim: bool = True


DEFAULT_FOUNDATION_FLOOR = FoundationFloorSpec()


@dataclass(frozen=True, slots=True)
class RoofCeilingSpec:
    """Sequential ceiling-joist tie, birdsmouth gable rafter, gable-stud, and roof-shell rules."""

    enabled: bool = True
    pitch_rise_over_run: float = 0.5
    rafter_depth_m: float = HEADER_2X8_M
    ceiling_joist_depth_m: float = DEPTH_2X6_M
    ridge_board_depth_m: float = HEADER_2X10_M
    heel_hap_m: float = 6.25 * INCH_M
    eave_overhang_m: float = 16.0 * INCH_M
    rake_overhang_m: float = 16.0 * INCH_M
    rafter_spacing_m: float = SPACING_16OC_M


DEFAULT_ROOF_CEILING = RoofCeilingSpec()


@dataclass(frozen=True, slots=True)
class CabinSystemConfig:
    """Complete parametric input configuration for a multi-layer cabin system study."""

    name: str
    title: str
    base: CabinBaseGeometry
    framing_types: dict[str, FramingTypeSpec]
    framing_edges: tuple[FramingEdgeSpec, ...]
    outer_shells: tuple[ShellLayerSpec, ...]
    inner_shell: ShellLayerSpec
    rooms: tuple[RoomCavitySpec, ...]
    foundation_floor: FoundationFloorSpec = DEFAULT_FOUNDATION_FLOOR
    roof_ceiling: RoofCeilingSpec = DEFAULT_ROOF_CEILING


@dataclass(frozen=True, slots=True)
class SteppedOpeningAperture:
    """Resolved rough, weather, and finish apertures for one hosted opening."""

    slug: str
    host_edge: str
    kind: str
    anchor_mode: str
    swing: str
    is_bearing_host: bool
    rough_u0_m: float
    rough_u1_m: float
    rough_sill_z_m: float
    rough_head_z_m: float
    finish_u0_m: float
    finish_u1_m: float
    finish_sill_z_m: float
    finish_head_z_m: float
    header_depth_m: float
    required_header_depth_m: float
    jack_stud_count: int
    connects_rooms: tuple[str, str]

    def to_dict(self) -> dict[str, object]:
        """Serialize stepped opening geometry to a JSON-safe dictionary."""
        return {
            "slug": self.slug,
            "host_edge": self.host_edge,
            "kind": self.kind,
            "anchor_mode": self.anchor_mode,
            "swing": self.swing,
            "is_bearing_host": self.is_bearing_host,
            "rough_span_m": round(self.rough_u1_m - self.rough_u0_m, 5),
            "finish_width_m": round(self.finish_u1_m - self.finish_u0_m, 5),
            "rough_z": [round(self.rough_sill_z_m, 5), round(self.rough_head_z_m, 5)],
            "finish_z": [round(self.finish_sill_z_m, 5), round(self.finish_head_z_m, 5)],
            "header_depth_m": round(self.header_depth_m, 5),
            "required_header_depth_m": round(self.required_header_depth_m, 5),
            "jack_stud_count": self.jack_stud_count,
            "connects_rooms": list(self.connects_rooms),
        }


@dataclass(frozen=True, slots=True)
class ResolvedFramingEdge:
    """Resolved dual-edge geometry and trimmed footprint for a wall framing run."""

    spec: FramingEdgeSpec
    ftype: FramingTypeSpec
    tangent: Vec2
    normal: Vec2
    untrimmed_length_m: float
    trim_start_m: float
    trim_end_m: float
    ref_edge_trimmed: tuple[Vec2, Vec2]
    opp_edge_trimmed: tuple[Vec2, Vec2]
    footprint_ccw: tuple[Vec2, ...]
    apertures: tuple[SteppedOpeningAperture, ...]

    @property
    def trimmed_length_m(self) -> float:
        """Return net framed plate length after start/end corner or T-butt trims."""
        return max(0.0, self.trim_end_m - self.trim_start_m)

    def to_dict(self) -> dict[str, object]:
        """Serialize resolved dual-edge framing geometry to a JSON-safe dictionary."""
        return {
            "slug": self.spec.slug,
            "framing_type": self.ftype.slug,
            "is_exterior": self.ftype.is_exterior,
            "is_bearing": self.ftype.is_bearing,
            "depth_m": round(self.ftype.depth_m, 5),
            "trimmed_length_m": round(self.trimmed_length_m, 5),
            "ref_edge_trimmed": [[round(p[0], 5), round(p[1], 5)] for p in self.ref_edge_trimmed],
            "opp_edge_trimmed": [[round(p[0], 5), round(p[1], 5)] for p in self.opp_edge_trimmed],
            "apertures": [ap.to_dict() for ap in self.apertures],
        }


@dataclass(frozen=True, slots=True)
class JunctionRecord:
    """Explicit system-to-system framing intersection record."""

    slug: str
    kind: str
    primary_edge: str
    secondary_edge: str
    location_xy: Vec2
    detail_rule: str
    host_u_span_m: tuple[float, float] = (0.0, 0.0)
    host_abut_side: str = "opp"

    def to_dict(self) -> dict[str, object]:
        """Serialize junction metadata to a JSON-safe dictionary."""
        return {
            "slug": self.slug,
            "kind": self.kind,
            "primary_edge": self.primary_edge,
            "secondary_edge": self.secondary_edge,
            "location_xy": [round(self.location_xy[0], 5), round(self.location_xy[1], 5)],
            "host_u_span_m": [round(self.host_u_span_m[0], 5), round(self.host_u_span_m[1], 5)],
            "host_abut_side": self.host_abut_side,
            "detail_rule": self.detail_rule,
        }


@dataclass(frozen=True, slots=True)
class FramingMember:
    """Discrete lumber stick generated during framing unfolding."""

    name: str
    edge_slug: str
    role: str
    bbox_min: tuple[float, float, float]
    bbox_max: tuple[float, float, float]
    solid_op: SolidOp


@dataclass(frozen=True, slots=True)
class ResolvedOuterShell:
    """Continuous exterior shell ring wrapping outside the framing perimeter."""

    spec: ShellLayerSpec
    offset_in_m: float
    offset_out_m: float
    inner_loop_ccw: tuple[Vec2, ...]
    outer_loop_ccw: tuple[Vec2, ...]
    ring_plan_area_m2: float

    def to_dict(self) -> dict[str, object]:
        """Serialize resolved outer shell loop geometry to a JSON-safe dictionary."""
        return {
            "slug": self.spec.slug,
            "label": self.spec.label,
            "sequence_order": self.spec.sequence_order,
            "thickness_m": round(self.spec.thickness_m, 5),
            "offset_range_m": [round(self.offset_in_m, 5), round(self.offset_out_m, 5)],
            "ring_plan_area_m2": round(self.ring_plan_area_m2, 6),
            "is_closed_ring": len(self.outer_loop_ccw) >= 4 and len(self.inner_loop_ccw) >= 4,
        }


@dataclass(frozen=True, slots=True)
class ResolvedInnerShell:
    """Discrete room-by-room interior finish shell wrapping an enclosed framing cavity."""

    room: RoomCavitySpec
    spec: ShellLayerSpec
    framing_cavity_ccw: tuple[Vec2, ...]
    finish_cavity_ccw: tuple[Vec2, ...]
    raw_cavity_area_m2: float
    net_finish_area_m2: float
    glazing_area_m2: float

    @property
    def daylight_ratio(self) -> float:
        """Return glazing-to-net-floor-area ratio for IRC R303 checks."""
        if self.net_finish_area_m2 <= 1e-9:
            return 0.0
        return self.glazing_area_m2 / self.net_finish_area_m2

    def to_dict(self) -> dict[str, object]:
        """Serialize resolved room inner shell geometry to a JSON-safe dictionary."""
        return {
            "room_slug": self.room.slug,
            "room_label": self.room.label,
            "habitable": self.room.habitable,
            "shell_slug": self.spec.slug,
            "thickness_m": round(self.spec.thickness_m, 5),
            "raw_cavity_area_m2": round(self.raw_cavity_area_m2, 4),
            "net_finish_area_m2": round(self.net_finish_area_m2, 4),
            "glazing_area_m2": round(self.glazing_area_m2, 4),
            "daylight_ratio": round(self.daylight_ratio, 4),
        }


@dataclass(frozen=True, slots=True)
class LintFinding:
    """Structured multi-system architectural lint diagnostic."""

    code: str
    severity: str
    system: str
    target_id: str
    message: str
    clause: str = ""
    fix_hint: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialize lint diagnostic to a JSON-safe dictionary."""
        return {
            "code": self.code,
            "severity": self.severity,
            "system": self.system,
            "target_id": self.target_id,
            "message": self.message,
            "clause": self.clause,
            "fix_hint": self.fix_hint,
        }


@dataclass(frozen=True, slots=True)
class BimStoreySpec:
    """BuildingSMART spatial storey elevation record for BIM containment and quantity takeoff.

    Attributes:
        id: Short immutable storey identifier (e.g. ``"S02"``).
        name: Human-readable storey title (e.g. ``"02_Main_Storey"``).
        elevation_m: Storey datum elevation in metres relative to top of subfloor ``Z = 0``.
    """

    id: str
    name: str
    elevation_m: float

    def to_dict(self) -> dict[str, object]:
        """Serialize storey record to IngeTrazo's ``storey`` / ``spatial.storeys`` format."""
        return {
            "id": self.id,
            "name": self.name,
            "elevation": round(self.elevation_m, 5),
        }


@dataclass(frozen=True, slots=True)
class BimTagSpec:
    """Builder-ready BIM classification, stock SKU, and IFC4 / IFC4.3 delivery metadata.

    Uses honest 1-sided panel classes (``IfcWall`` for vertical sheathing/sheetrock/XPS,
    ``IfcSlab`` for horizontal subfloor and ceiling lids, ``IfcRoof`` for sloped roof panels)
    so closed 3D solids report exact 1-sided ``NetSideArea`` / ``NetArea`` / ``GrossArea`` in
    IngeTrazo's ``takeoff`` rather than double-sided surface area.
    """

    ifc_class: str
    predefined_type: str
    object_type: str
    tag: str
    material_spec: str
    storey: BimStoreySpec
    status: str = "NEW"
    is_external: bool | None = None
    load_bearing: bool | None = None
    room_number: str = ""
    psets: dict[str, dict[str, object]] = field(default_factory=dict)
    system_layer: str = ""
    role: str = ""

    def to_ingetrazo_ifc(self, element_name: str) -> dict[str, object]:
        """Build a schema-valid ``group.ifc`` dict for IngeTrazo ``takeoff`` and ``save_ifc``."""
        if self.ifc_class == "IfcSpace":
            return {
                "class": "IfcSpace",
                "name": element_name,
                "status": self.status,
                "storey": self.storey.to_dict(),
                "delivery": {
                    "predefined_type": self.predefined_type,
                    "object_type": self.object_type,
                    "room_number": self.room_number,
                    "storey_id": self.storey.id,
                    "psets": self.psets,
                },
            }
        return {
            "class": self.ifc_class,
            "name": element_name,
            "status": self.status,
            "material": self.material_spec,
            "storey": self.storey.to_dict(),
            "delivery": {
                "predefined_type": self.predefined_type,
                "object_type": self.object_type,
                "tag": self.tag,
                "material": self.material_spec,
                "storey_id": self.storey.id,
                "psets": self.psets,
            },
        }


@dataclass(frozen=True, slots=True)
class CompiledCabinSystem:
    """Fully unfolded multi-layer cabin assembly with framing sticks, shells, and 3D solids."""

    config: CabinSystemConfig
    edges: dict[str, ResolvedFramingEdge]
    junctions: tuple[JunctionRecord, ...]
    members: tuple[FramingMember, ...]
    floor_members: tuple[FramingMember, ...]
    roof_members: tuple[FramingMember, ...]
    subfloor_sheets: tuple[SolidOp, ...]
    foundation_solids: tuple[SolidOp, ...]
    roof_shell_solids: tuple[SolidOp, ...]
    outer_shells: tuple[ResolvedOuterShell, ...]
    inner_shells: tuple[ResolvedInnerShell, ...]
    foundation_model: FoundationModel
    metrics: FoundationMetrics
    room_space_solids: tuple[SolidOp, ...] = ()


# ---------------------------------------------------------------------------
# Geometric Helpers & Standard Cabin Configuration
# ---------------------------------------------------------------------------


def _required_bearing_header_depth(rough_span_m: float) -> float:
    """Return prescriptive nominal header depth for a single-story bearing roof opening."""
    if rough_span_m <= 1.05:
        return DEPTH_2X6_M
    if rough_span_m <= 1.45:
        return HEADER_2X8_M
    return HEADER_2X10_M


def _rect_loop(x0: float, y0: float, x1: float, y1: float) -> tuple[Vec2, ...]:
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def _box_solid_op(
    name: str,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    *,
    material_slug: str,
    ifc_class: str,
    grain_axis: tuple[float, float, float] | None = None,
    note: str = "member",
) -> SolidOp:
    """Construct an axis-aligned watertight 3D box :class:`SolidOp`."""
    xa, xb = min(x0, x1), max(x0, x1)
    ya, yb = min(y0, y1), max(y0, y1)
    za, zb = min(z0, z1), max(z0, z1)
    sk = rect_sketch(f"sk_{name}", DatumPlane("XY", za), xa, ya, xb - xa, yb - ya)
    return SolidOp(
        name=name,
        sketch=sk,
        depth_m=zb - za,
        material_slug=material_slug,
        ifc_class=ifc_class,
        grain_axis=grain_axis,
        operation_note=note,
    )


def _elevation_panel_sketch(
    name: str,
    plane: DatumPlane,
    u0: float,
    u1: float,
    height_z: float,
    doors: list[tuple[float, float, float]],
    windows: list[tuple[float, float, float, float]],
    *,
    z_min: float = 0.0,
) -> Sketch2D:
    """Build a vertical wall shell :class:`Sketch2D` from ``z_min`` to ``height_z``.

    Doors sitting flush with ``z_min`` notch the bottom boundary; doors sitting above ``z_min``
    (e.g. when exterior sheathing laps down across the rim joist and mudsill below ``Z = 0``)
    become clean interior holes above the unbroken rim band.
    """
    notched_doors: list[tuple[float, float, float]] = []
    hole_rects: list[tuple[float, float, float, float]] = list(windows)
    for du0, du1, dh in doors:
        if z_min < -1e-3:
            hole_rects.append((du0, du1, 0.0, dh))
        else:
            notched_doors.append((du0, du1, dh))

    doors_sorted = sorted(notched_doors, key=lambda d: d[0])
    outer: list[Vec2] = [(u0, z_min)]
    for du0, du1, dh in doors_sorted:
        ca = max(u0 + 1e-4, min(u1 - 1e-4, du0))
        cb = max(u0 + 1e-4, min(u1 - 1e-4, du1))
        if cb - ca > 1e-4 and dh > z_min + 1e-4:
            outer.extend(
                [
                    (ca, z_min),
                    (ca, min(height_z - 1e-4, dh)),
                    (cb, min(height_z - 1e-4, dh)),
                    (cb, z_min),
                ]
            )
    outer.extend([(u1, z_min), (u1, height_z), (u0, height_z)])

    holes: list[tuple[Vec2, ...]] = []
    for wu0, wu1, wz0, wz1 in hole_rects:
        ca = max(u0 + 1e-3, min(u1 - 1e-3, wu0))
        cb = max(u0 + 1e-3, min(u1 - 1e-3, wu1))
        za = max(z_min + 1e-3, min(height_z - 1e-3, wz0))
        zb = max(z_min + 1e-3, min(height_z - 1e-3, wz1))
        if cb - ca > 1e-3 and zb - za > 1e-3:
            holes.append(((ca, za), (ca, zb), (cb, zb), (cb, za)))

    return Sketch2D(
        name=name,
        plane=plane,
        outer=tuple(outer),
        holes=tuple(holes),
        kind="polygon",
        params={"u0": u0, "u1": u1, "z_min": z_min, "height_z": height_z},
    )


def _elevation_panel_ops(
    base_name: str,
    plane: DatumPlane,
    u0: float,
    u1: float,
    height_z: float,
    depth_m: float,
    doors: list[tuple[float, float, float]],
    windows: list[tuple[float, float, float, float]],
    *,
    z_min: float = 0.0,
    material_slug: str,
    ifc_class: str,
    operation_note: str,
) -> list[SolidOp]:
    """Emit one or more non-overlapping vertical shell :class:`SolidOp` panels."""
    hole_candidates: list[tuple[float, float]] = [(w[0], w[1]) for w in windows]
    notch_doors = doors
    if z_min < -1e-3:
        hole_candidates.extend((d[0], d[1]) for d in doors)
        notch_doors = []

    holes_sorted = sorted(hole_candidates, key=lambda h: h[0])
    splits: list[float] = [u0]
    for idx in range(len(holes_sorted) - 1):
        mid = 0.5 * (holes_sorted[idx][1] + holes_sorted[idx + 1][0])
        for du0, du1, _ in notch_doors:
            if du0 - 0.02 <= mid <= du1 + 0.02:
                mid = 0.5 * (holes_sorted[idx][1] + du0)
        if splits[-1] + 0.05 < mid < u1 - 0.05:
            splits.append(mid)
    splits.append(u1)

    ops: list[SolidOp] = []
    for seg_i in range(len(splits) - 1):
        sa, sb = splits[seg_i], splits[seg_i + 1]
        seg_doors = [d for d in doors if d[1] > sa + 1e-4 and d[0] < sb - 1e-4]
        seg_wins = [w for w in windows if w[1] > sa + 1e-4 and w[0] < sb - 1e-4]
        suffix = "" if len(splits) == 2 else f"_p{seg_i}"
        p_name = f"{base_name}{suffix}"
        sk = _elevation_panel_sketch(
            f"sk_{p_name}",
            plane,
            sa,
            sb,
            height_z,
            seg_doors,
            seg_wins,
            z_min=z_min,
        )
        ops.append(
            SolidOp(
                name=p_name,
                sketch=sk,
                depth_m=depth_m,
                material_slug=material_slug,
                ifc_class=ifc_class,
                operation_note=operation_note,
            )
        )
    return ops


def build_cabin_system_config(
    *,
    partition_spine_x_m: float = 8.0 * FOOT_M,
    studio_south_win_offset_m: float | None = None,
    spine_is_bearing: bool = False,
    include_spine_footing: bool = False,
    foundation_floor: FoundationFloorSpec = DEFAULT_FOUNDATION_FLOOR,
    roof_ceiling: RoofCeilingSpec = DEFAULT_ROOF_CEILING,
) -> CabinSystemConfig:
    """Create the canonical 24 ft x 16 ft three-room sequential-shell cabin testbed.

    Rafters span North-South across the 16 ft width:

    - ``south_bearing`` and ``north_bearing`` are ``2x6`` **load-bearing** exterior frames.
    - ``west_end`` and ``east_end`` are ``2x6`` **non-bearing** exterior end frames.
    - ``partition_spine`` (at ``X = 8 ft`` by default) and ``partition_cross`` (at ``Y = 8 ft``)
      are ``2x4`` **non-bearing** interior partitions dividing ``main_studio``,
      ``sleeping_nook``, and ``bath_entry``.

    Args:
        partition_spine_x_m: East face coordinate of the North-South interior spine partition.
        studio_south_win_offset_m: Optional explicit override offset along ``south_bearing`` for
            testing off-module lint checks (defaults to ``None``, anchoring to ``DatumGrid`` ``C``).
        spine_is_bearing: Optional toggle to promote ``partition_spine`` to a bearing wall for
            testing substructure load-path linting.
        include_spine_footing: Whether ``03_Substructure`` includes a bearing girder beneath
            ``partition_spine``.
        foundation_floor: Sequential foundation, sill, girder, joist, and subfloor specification.
        roof_ceiling: Sequential ceiling joist, birdsmouth gable rafter, and roof shell rules.

    Returns:
        Configured :class:`CabinSystemConfig` ready for compilation and verification.
    """
    len_x = 24.0 * FOOT_M  # 7.3152 m (six 4 ft sheathing modules)
    wid_y = 16.0 * FOOT_M  # 4.8768 m (four 4 ft sheathing modules)
    wall_h = 8.0 * FOOT_M  # 2.4384 m
    slab_t = 0.5 * FOOT_M  # 0.1524 m (6 in. slab)
    cross_y = 8.0 * FOOT_M  # 2.4384 m

    grid = DatumGrid(
        name="cabin_4ft_module_grid",
        x_axes=(
            ("A", 0.0),
            ("B", 8.0 * FOOT_M),
            ("C", 16.0 * FOOT_M),
            ("D", len_x),
        ),
        y_axes=(
            ("1", 0.0),
            ("2", 8.0 * FOOT_M),
            ("3", wid_y),
        ),
        z_levels=(
            ("TOS_00", 0.0),
            ("SILL_36", 3.0 * FOOT_M),
            ("HEAD_80", (80.0 / 12.0) * FOOT_M),
            ("PLATE_96", wall_h),
        ),
    )

    supports: list[tuple[Vec2, Vec2]] = [
        ((0.0, 0.0), (len_x, 0.0)),
        ((0.0, wid_y), (len_x, wid_y)),
        ((0.0, 0.0), (0.0, wid_y)),
        ((len_x, 0.0), (len_x, wid_y)),
    ]
    if include_spine_footing:
        supports.append(((partition_spine_x_m, 0.0), (partition_spine_x_m, wid_y)))

    base = CabinBaseGeometry(
        name="cabin_24x16_chalk_base",
        site_datum=SiteDatum(
            name="Cabin Bench Datum WP #1",
            lat_deg=44.5401,
            lon_deg=-123.3675,
            elevation_m=92.0,
            north_offset_deg=0.0,
        ),
        grid=grid,
        length_x_m=len_x,
        width_y_m=wid_y,
        slab_thickness_m=slab_t,
        wall_height_m=wall_h,
        bearing_supports=tuple(supports),
    )

    door_h = 80.0 * INCH_M  # 2.032 m standard 6'-8" door
    win_sill = 36.0 * INCH_M  # 0.9144 m
    win_head = 80.0 * INCH_M  # 2.032 m

    spine_type = "int_bearing_2x6" if spine_is_bearing else "int_nonbearing_2x4"
    spine_depth = DEFAULT_FRAMING_TYPES[spine_type].depth_m

    south_win_spec = (
        HostedOpeningSpec(
            slug="studio_south_win",
            kind="window",
            clear_width_m=48.0 * INCH_M,
            sill_z_m=win_sill,
            head_z_m=win_head,
            grid_label="C",
            anchor_align="start",
            connects_rooms=("exterior", "main_studio"),
        )
        if studio_south_win_offset_m is None
        else HostedOpeningSpec(
            slug="studio_south_win",
            kind="window",
            clear_width_m=48.0 * INCH_M,
            sill_z_m=win_sill,
            head_z_m=win_head,
            offset_m=studio_south_win_offset_m,
            connects_rooms=("exterior", "main_studio"),
        )
    )

    edges: tuple[FramingEdgeSpec, ...] = (
        # 1. South Exterior Bearing 2x6 (runs full 24 ft through corners; grows +Y inward)
        FramingEdgeSpec(
            slug="south_bearing",
            framing_type="ext_bearing_2x6",
            p0=(0.0, 0.0),
            p1=(len_x, 0.0),
            offset_side="left",
            start_end_rule="through",
            end_end_rule="through",
            openings=(
                HostedOpeningSpec(
                    slug="entry_door",
                    kind="door",
                    clear_width_m=36.0 * INCH_M,
                    sill_z_m=0.0,
                    head_z_m=door_h,
                    stud_station=7,
                    swing="in_left",
                    connects_rooms=("exterior", "main_studio"),
                ),
                south_win_spec,
            ),
        ),
        # 2. North Exterior Bearing 2x6 (p0 West -> p1 East, right normal points -Y inward)
        FramingEdgeSpec(
            slug="north_bearing",
            framing_type="ext_bearing_2x6",
            p0=(0.0, wid_y),
            p1=(len_x, wid_y),
            offset_side="right",
            start_end_rule="through",
            end_end_rule="through",
            openings=(
                HostedOpeningSpec(
                    slug="nook_north_win",
                    kind="window",
                    clear_width_m=36.0 * INCH_M,
                    sill_z_m=win_sill,
                    head_z_m=win_head,
                    stud_station=2,
                    connects_rooms=("exterior", "sleeping_nook"),
                ),
                HostedOpeningSpec(
                    slug="studio_north_win",
                    kind="window",
                    clear_width_m=48.0 * INCH_M,
                    sill_z_m=win_sill,
                    head_z_m=win_head,
                    stud_station=10,
                    connects_rooms=("exterior", "main_studio"),
                ),
            ),
        ),
        # 3. West Exterior Non-Bearing End 2x6 (butts between South & North 2x6 inner edges)
        FramingEdgeSpec(
            slug="west_end",
            framing_type="ext_nonbearing_2x6",
            p0=(0.0, 0.0),
            p1=(0.0, wid_y),
            offset_side="right",
            start_end_rule="butt",
            end_end_rule="butt",
            butt_start_depth_m=DEPTH_2X6_M,
            butt_end_depth_m=DEPTH_2X6_M,
            openings=(
                HostedOpeningSpec(
                    slug="bath_west_win",
                    kind="window",
                    clear_width_m=24.0 * INCH_M,
                    sill_z_m=48.0 * INCH_M,
                    head_z_m=win_head,
                    stud_station=2,
                    connects_rooms=("exterior", "bath_entry"),
                ),
            ),
        ),
        # 4. East Exterior Non-Bearing End 2x6 (butts between South & North 2x6 inner edges)
        FramingEdgeSpec(
            slug="east_end",
            framing_type="ext_nonbearing_2x6",
            p0=(len_x, 0.0),
            p1=(len_x, wid_y),
            offset_side="left",
            start_end_rule="butt",
            end_end_rule="butt",
            butt_start_depth_m=DEPTH_2X6_M,
            butt_end_depth_m=DEPTH_2X6_M,
            openings=(
                HostedOpeningSpec(
                    slug="studio_east_win",
                    kind="window",
                    clear_width_m=48.0 * INCH_M,
                    sill_z_m=win_sill,
                    head_z_m=win_head,
                    stud_station=4,
                    connects_rooms=("exterior", "main_studio"),
                ),
            ),
        ),
        # 5. Interior Spine Partition (East face on partition_spine_x_m, grows -X into West bay)
        FramingEdgeSpec(
            slug="partition_spine",
            framing_type=spine_type,
            p0=(partition_spine_x_m, 0.0),
            p1=(partition_spine_x_m, wid_y),
            offset_side="left",
            start_end_rule="butt",
            end_end_rule="butt",
            butt_start_depth_m=DEPTH_2X6_M,
            butt_end_depth_m=DEPTH_2X6_M,
            openings=(
                HostedOpeningSpec(
                    slug="bath_door",
                    kind="door",
                    clear_width_m=30.0 * INCH_M,
                    sill_z_m=0.0,
                    head_z_m=door_h,
                    bay_span_m=(DEPTH_2X6_M, cross_y - DEPTH_2X4_M),
                    anchor_align="center",
                    swing="in_left",
                    connects_rooms=("main_studio", "bath_entry"),
                ),
                HostedOpeningSpec(
                    slug="nook_door",
                    kind="door",
                    clear_width_m=32.0 * INCH_M,
                    sill_z_m=0.0,
                    head_z_m=door_h,
                    bay_span_m=(cross_y, wid_y - DEPTH_2X6_M),
                    anchor_align="center",
                    swing="in_right",
                    connects_rooms=("main_studio", "sleeping_nook"),
                ),
            ),
        ),
        # 6. Interior Cross Partition (North face at Y = 8 ft, grows -Y, butts West & Spine)
        FramingEdgeSpec(
            slug="partition_cross",
            framing_type="int_nonbearing_2x4",
            p0=(0.0, cross_y),
            p1=(partition_spine_x_m, cross_y),
            offset_side="right",
            start_end_rule="butt",
            end_end_rule="butt",
            butt_start_depth_m=DEPTH_2X6_M,
            butt_end_depth_m=spine_depth,
            openings=(),
        ),
    )

    rooms: tuple[RoomCavitySpec, ...] = (
        RoomCavitySpec(
            slug="main_studio",
            label="Main Studio",
            habitable=True,
            framing_bounds_min=(partition_spine_x_m, DEPTH_2X6_M),
            framing_bounds_max=(len_x - DEPTH_2X6_M, wid_y - DEPTH_2X6_M),
            bounding_edges={
                "south": "south_bearing",
                "north": "north_bearing",
                "west": "partition_spine",
                "east": "east_end",
            },
        ),
        RoomCavitySpec(
            slug="bath_entry",
            label="Bath & Utility",
            habitable=False,
            framing_bounds_min=(DEPTH_2X6_M, DEPTH_2X6_M),
            framing_bounds_max=(partition_spine_x_m - spine_depth, cross_y - DEPTH_2X4_M),
            bounding_edges={
                "south": "south_bearing",
                "north": "partition_cross",
                "west": "west_end",
                "east": "partition_spine",
            },
        ),
        RoomCavitySpec(
            slug="sleeping_nook",
            label="Sleeping Nook",
            habitable=True,
            framing_bounds_min=(DEPTH_2X6_M, cross_y),
            framing_bounds_max=(partition_spine_x_m - spine_depth, wid_y - DEPTH_2X6_M),
            bounding_edges={
                "south": "partition_cross",
                "north": "north_bearing",
                "west": "west_end",
                "east": "partition_spine",
            },
        ),
    )

    return CabinSystemConfig(
        name="cabin_systems_v1",
        title="24x16 ft Sequential-Shell & Framing-Edge Cabin Testbed",
        base=base,
        framing_types=dict(DEFAULT_FRAMING_TYPES),
        framing_edges=edges,
        outer_shells=DEFAULT_OUTER_SHELLS,
        inner_shell=DEFAULT_INNER_SHELL,
        rooms=rooms,
        foundation_floor=foundation_floor,
        roof_ceiling=roof_ceiling,
    )


# ---------------------------------------------------------------------------
# Compiler: Framing Edges -> Members -> Sequential Outer & Inner Shells
# ---------------------------------------------------------------------------


def _resolve_opening_offset(
    op: HostedOpeningSpec,
    spec: FramingEdgeSpec,
    ftype: FramingTypeSpec,
    tangent: Vec2,
    grid: DatumGrid,
) -> tuple[float, str]:
    """Resolve symbolic grid, stud-station, or bay-span opening anchor to distance ``u``."""
    if op.grid_label is not None:
        axis_map = dict(grid.x_axes) if abs(tangent[0]) >= abs(tangent[1]) else dict(grid.y_axes)
        if op.grid_label not in axis_map:
            raise KeyError(f"Unknown grid_label {op.grid_label!r} on opening {op.slug!r}")
        coord = axis_map[op.grid_label]
        u_grid = (
            (coord - spec.p0[0]) * tangent[0]
            if abs(tangent[0]) >= abs(tangent[1])
            else (coord - spec.p0[1]) * tangent[1]
        )
        if op.anchor_align == "center":
            return u_grid - 0.5 * op.clear_width_m, f"grid:{op.grid_label}:center"
        if op.anchor_align == "end":
            return u_grid - op.clear_width_m, f"grid:{op.grid_label}:end"
        return u_grid, f"grid:{op.grid_label}:start"

    if op.stud_station is not None:
        return op.stud_station * ftype.stud_spacing_m, f"stud_station:{op.stud_station}"

    if op.bay_span_m is not None:
        b0, b1 = op.bay_span_m
        if op.anchor_align == "start":
            return b0, "bay:start"
        if op.anchor_align == "end":
            return b1 - op.clear_width_m, "bay:end"
        return 0.5 * (b0 + b1 - op.clear_width_m), "bay:center"

    return op.offset_m, f"offset:{op.offset_m:.4f}m"


def _resolve_framing_edge(
    spec: FramingEdgeSpec,
    ftype: FramingTypeSpec,
    grid: DatumGrid,
) -> ResolvedFramingEdge:
    dx = spec.p1[0] - spec.p0[0]
    dy = spec.p1[1] - spec.p0[1]
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        raise ValueError(f"FramingEdgeSpec {spec.slug!r} has zero length.")
    tx, ty = dx / length, dy / length
    if spec.offset_side == "left":
        nx, ny = -ty, tx
    elif spec.offset_side == "right":
        nx, ny = ty, -tx
    else:
        raise ValueError(f"Unsupported offset_side {spec.offset_side!r}")

    t_start = spec.butt_start_depth_m if spec.start_end_rule == "butt" else 0.0
    t_end = length - (spec.butt_end_depth_m if spec.end_end_rule == "butt" else 0.0)

    def pt_at(u: float, off: float) -> Vec2:
        return (spec.p0[0] + u * tx + off * nx, spec.p0[1] + u * ty + off * ny)

    r0, r1 = pt_at(t_start, 0.0), pt_at(t_end, 0.0)
    o0, o1 = pt_at(t_start, ftype.depth_m), pt_at(t_end, ftype.depth_m)
    if spec.offset_side == "left":
        fp = (r0, r1, o1, o0)
    else:
        fp = (o0, o1, r1, r0)

    apertures: list[SteppedOpeningAperture] = []
    for op in spec.openings:
        fin_u0, anchor_mode = _resolve_opening_offset(op, spec, ftype, (tx, ty), grid)
        fin_u1 = fin_u0 + op.clear_width_m
        r_u0 = fin_u0 - op.rough_shim_gap_m
        r_u1 = fin_u1 + op.rough_shim_gap_m
        r_sill = 0.0 if op.kind == "door" else max(0.0, op.sill_z_m - op.rough_shim_gap_m)
        r_head = op.head_z_m + op.rough_shim_gap_m
        rough_span = r_u1 - r_u0
        if ftype.is_bearing:
            req_hdr = _required_bearing_header_depth(rough_span)
            hdr_d = (
                op.header_depth_override_m if op.header_depth_override_m is not None else req_hdr
            )
            jacks = 2
        else:
            req_hdr = ftype.member_thick_m
            hdr_d = (
                op.header_depth_override_m
                if op.header_depth_override_m is not None
                else ftype.member_thick_m
            )
            jacks = 0
        apertures.append(
            SteppedOpeningAperture(
                slug=op.slug,
                host_edge=spec.slug,
                kind=op.kind,
                anchor_mode=anchor_mode,
                swing=op.swing,
                is_bearing_host=ftype.is_bearing,
                rough_u0_m=r_u0,
                rough_u1_m=r_u1,
                rough_sill_z_m=r_sill,
                rough_head_z_m=r_head,
                finish_u0_m=fin_u0,
                finish_u1_m=fin_u1,
                finish_sill_z_m=op.sill_z_m,
                finish_head_z_m=op.head_z_m,
                header_depth_m=hdr_d,
                required_header_depth_m=req_hdr,
                jack_stud_count=jacks,
                connects_rooms=op.connects_rooms,
            )
        )

    return ResolvedFramingEdge(
        spec=spec,
        ftype=ftype,
        tangent=(tx, ty),
        normal=(nx, ny),
        untrimmed_length_m=length,
        trim_start_m=t_start,
        trim_end_m=t_end,
        ref_edge_trimmed=(r0, r1),
        opp_edge_trimmed=(o0, o1),
        footprint_ccw=fp,
        apertures=tuple(apertures),
    )


def _unfold_edge_members(
    edge: ResolvedFramingEdge,
    wall_height_m: float,
    tee_specs: list[tuple[float, float, str]],
    upper_plate_lap_start_m: float = 0.0,
    upper_plate_lap_end_m: float = 0.0,
) -> list[FramingMember]:
    """Unfold plates, studs, 3-stud corners, 3-stud channel tees, and opening framing."""
    ft = edge.ftype
    mt = ft.member_thick_m
    tx, ty = edge.tangent
    nx, ny = edge.normal
    p0 = edge.spec.p0

    def stick_uv(
        role_slug: str,
        role: str,
        u0: float,
        u1: float,
        v0: float,
        v1: float,
        z0: float,
        z1: float,
        grain: tuple[float, float, float],
    ) -> FramingMember:
        c0 = (p0[0] + u0 * tx + v0 * nx, p0[1] + u0 * ty + v0 * ny)
        c1 = (p0[0] + u1 * tx + v1 * nx, p0[1] + u1 * ty + v1 * ny)
        c2 = (p0[0] + u1 * tx + v0 * nx, p0[1] + u1 * ty + v0 * ny)
        c3 = (p0[0] + u0 * tx + v1 * nx, p0[1] + u0 * ty + v1 * ny)
        xs = (c0[0], c1[0], c2[0], c3[0])
        ys = (c0[1], c1[1], c2[1], c3[1])
        xa, xb = min(xs), max(xs)
        ya, yb = min(ys), max(ys)
        za, zb = min(z0, z1), max(z0, z1)
        m_name = f"frm_{edge.spec.slug}_{role_slug}"
        op_ifc = "IfcBeam" if role == "bearing_header" else "IfcMember"
        op = _box_solid_op(
            m_name,
            xa,
            ya,
            za,
            xb,
            yb,
            zb,
            material_slug=ft.material_slug,
            ifc_class=op_ifc,
            grain_axis=grain,
            note=f"{edge.spec.slug}:{role}",
        )
        return FramingMember(
            name=m_name,
            edge_slug=edge.spec.slug,
            role=role,
            bbox_min=(xa, ya, za),
            bbox_max=(xb, yb, zb),
            solid_op=op,
        )

    def stick(
        role_slug: str,
        role: str,
        u0: float,
        u1: float,
        z0: float,
        z1: float,
        grain: tuple[float, float, float],
    ) -> FramingMember:
        return stick_uv(role_slug, role, u0, u1, 0.0, ft.depth_m, z0, z1, grain)

    members: list[FramingMember] = []
    u_start = edge.trim_start_m
    u_end = edge.trim_end_m
    top_frame_z = wall_height_m - ft.head_deflection_gap_m
    top_plates_h = ft.top_plate_count * mt
    stud_z0 = mt
    stud_z1 = top_frame_z - top_plates_h
    horiz_grain = (abs(tx), abs(ty), 0.0)
    vert_grain = (0.0, 0.0, 1.0)

    # 1. Bottom plate segments (interrupted cleanly across door rough openings)
    door_spans = sorted(
        [(ap.rough_u0_m, ap.rough_u1_m) for ap in edge.apertures if ap.kind == "door"]
    )
    cursor = u_start
    seg_idx = 0
    for du0, du1 in door_spans:
        if du0 - cursor > 1e-4:
            members.append(
                stick(f"btm_plate_{seg_idx}", "bottom_plate", cursor, du0, 0.0, mt, horiz_grain)
            )
            seg_idx += 1
        cursor = max(cursor, du1)
    if u_end - cursor > 1e-4:
        members.append(
            stick(f"btm_plate_{seg_idx}", "bottom_plate", cursor, u_end, 0.0, mt, horiz_grain)
        )

    # 2. Interlocking Top Plate(s):
    #    - Lower top plate (p_idx == 0) spans [u_start, u_end] continuously.
    #    - Upper tie plate (p_idx == 1) reverses corner laps and notches [gu0, gu1] sockets
    #      so intersecting partitions lap cleanly across the lower plate with flush Z = wall_h.
    for p_idx in range(ft.top_plate_count):
        pz0 = stud_z1 + p_idx * mt
        if p_idx == 0 or ft.top_plate_count == 1:
            members.append(
                stick("top_plate_0", "top_plate", u_start, u_end, pz0, pz0 + mt, horiz_grain)
            )
        else:
            tp1_start = u_start - upper_plate_lap_start_m
            tp1_end = u_end + upper_plate_lap_end_m
            tee_cuts = sorted((gu0, gu1) for gu0, gu1, _ in tee_specs)
            tp_cursor = tp1_start
            tp_seg = 0
            for cut_u0, cut_u1 in tee_cuts:
                if cut_u0 - tp_cursor > 1e-4:
                    members.append(
                        stick(
                            f"top_plate_{p_idx}_{tp_seg}",
                            "top_plate",
                            tp_cursor,
                            cut_u0,
                            pz0,
                            pz0 + mt,
                            horiz_grain,
                        )
                    )
                    tp_seg += 1
                tp_cursor = max(tp_cursor, cut_u1)
            if tp1_end - tp_cursor > 1e-4:
                members.append(
                    stick(
                        f"top_plate_{p_idx}_{tp_seg}",
                        "top_plate",
                        tp_cursor,
                        tp1_end,
                        pz0,
                        pz0 + mt,
                        horiz_grain,
                    )
                )

    # Track occupied horizontal intervals along u so regular 16" o.c. studs never collide
    occupied: list[tuple[float, float]] = []

    def reserve(a: float, b: float) -> None:
        occupied.append((a - 1e-4, b + 1e-4))

    def overlaps_reserved(a: float, b: float) -> bool:
        return any(not (b <= ra or a >= rb) for ra, rb in occupied)

    # 3. End studs & true 3-stud California corner assemblies (outer post + flat inner backer)
    members.append(
        stick("end_stud_start", "end_stud", u_start, u_start + mt, stud_z0, stud_z1, vert_grain)
    )
    reserve(u_start, u_start + mt)
    members.append(
        stick("end_stud_end", "end_stud", u_end - mt, u_end, stud_z0, stud_z1, vert_grain)
    )
    reserve(u_end - mt, u_end)

    if ft.is_exterior and edge.spec.start_end_rule == "through":
        # Flat 2x6 backer stud flush with inner face (v = depth - mt .. depth, u = mt .. depth + mt)
        # Leaves open insulation pocket and 1.5 in. drywall nailing lip past butt wall
        cb_u0, cb_u1 = u_start + mt, u_start + ft.depth_m + mt
        members.append(
            stick_uv(
                "cal_corner_backer_start",
                "california_corner_stud",
                cb_u0,
                cb_u1,
                ft.depth_m - mt,
                ft.depth_m,
                stud_z0,
                stud_z1,
                vert_grain,
            )
        )
        reserve(u_start, cb_u1)

    if ft.is_exterior and edge.spec.end_end_rule == "through":
        cb_u0, cb_u1 = u_end - ft.depth_m - mt, u_end - mt
        members.append(
            stick_uv(
                "cal_corner_backer_end",
                "california_corner_stud",
                cb_u0,
                cb_u1,
                ft.depth_m - mt,
                ft.depth_m,
                stud_z0,
                stud_z1,
                vert_grain,
            )
        )
        reserve(cb_u0, u_end)

    # 4. Opening assemblies: Kings, Jacks (bearing), Header vs Flat Nailer, Sills & Cripples
    for ap in edge.apertures:
        if ap.is_bearing_host:
            jack_l = (ap.rough_u0_m - mt, ap.rough_u0_m)
            jack_r = (ap.rough_u1_m, ap.rough_u1_m + mt)
            king_l = (jack_l[0] - mt, jack_l[0])
            king_r = (jack_r[1], jack_r[1] + mt)
            hdr_u0, hdr_u1 = jack_l[0], jack_r[1]
            members.append(
                stick(
                    f"{ap.slug}_jack_l",
                    "jack_stud",
                    jack_l[0],
                    jack_l[1],
                    stud_z0,
                    ap.rough_head_z_m,
                    vert_grain,
                )
            )
            members.append(
                stick(
                    f"{ap.slug}_jack_r",
                    "jack_stud",
                    jack_r[0],
                    jack_r[1],
                    stud_z0,
                    ap.rough_head_z_m,
                    vert_grain,
                )
            )
            hdr_role = "bearing_header"
        else:
            king_l = (ap.rough_u0_m - mt, ap.rough_u0_m)
            king_r = (ap.rough_u1_m, ap.rough_u1_m + mt)
            hdr_u0, hdr_u1 = ap.rough_u0_m, ap.rough_u1_m
            hdr_role = "nonbearing_head_nailer"

        members.append(
            stick(
                f"{ap.slug}_king_l",
                "king_stud",
                king_l[0],
                king_l[1],
                stud_z0,
                stud_z1,
                vert_grain,
            )
        )
        members.append(
            stick(
                f"{ap.slug}_king_r",
                "king_stud",
                king_r[0],
                king_r[1],
                stud_z0,
                stud_z1,
                vert_grain,
            )
        )
        hdr_z1 = min(stud_z1, ap.rough_head_z_m + ap.header_depth_m)
        members.append(
            stick(
                f"{ap.slug}_head",
                hdr_role,
                hdr_u0,
                hdr_u1,
                ap.rough_head_z_m,
                hdr_z1,
                horiz_grain,
            )
        )
        reserve(king_l[0], king_r[1])

        # Window sill + sill/head cripples on the 16 in. grid
        if ap.kind == "window" and ap.rough_sill_z_m > stud_z0 + mt + 1e-3:
            sill_z0 = ap.rough_sill_z_m - mt
            members.append(
                stick(
                    f"{ap.slug}_sill",
                    "rough_sill",
                    ap.rough_u0_m,
                    ap.rough_u1_m,
                    sill_z0,
                    ap.rough_sill_z_m,
                    horiz_grain,
                )
            )
            k = 1
            while k * ft.stud_spacing_m < ap.rough_u1_m - mt:
                cu = k * ft.stud_spacing_m - 0.5 * mt
                if cu > ap.rough_u0_m + 1e-3 and cu + mt < ap.rough_u1_m - 1e-3:
                    if sill_z0 - stud_z0 > 0.02:
                        members.append(
                            stick(
                                f"{ap.slug}_sill_cripple_{k}",
                                "cripple_stud",
                                cu,
                                cu + mt,
                                stud_z0,
                                sill_z0,
                                vert_grain,
                            )
                        )
                    if stud_z1 - hdr_z1 > 0.02:
                        members.append(
                            stick(
                                f"{ap.slug}_head_cripple_{k}",
                                "cripple_stud",
                                cu,
                                cu + mt,
                                hdr_z1,
                                stud_z1,
                                vert_grain,
                            )
                        )
                k += 1

    # 5. 3-Stud U-Channel Wall T-Intersections (flanking full-depth studs + flat backer stud)
    for t_idx, (gu0, gu1, abut_side) in enumerate(tee_specs):
        flank_l0, flank_l1 = gu0 - mt, gu0
        flank_r0, flank_r1 = gu1, gu1 + mt
        if (
            flank_l0 >= u_start + mt
            and flank_r1 <= u_end - mt
            and not overlaps_reserved(flank_l0, flank_r1)
        ):
            bv0, bv1 = (ft.depth_m - mt, ft.depth_m) if abut_side == "opp" else (0.0, mt)
            members.append(
                stick(
                    f"tee_{t_idx}_stud_l",
                    "tee_channel_stud",
                    flank_l0,
                    flank_l1,
                    stud_z0,
                    stud_z1,
                    vert_grain,
                )
            )
            members.append(
                stick_uv(
                    f"tee_{t_idx}_backer",
                    "tee_backer_stud",
                    gu0,
                    gu1,
                    bv0,
                    bv1,
                    stud_z0,
                    stud_z1,
                    vert_grain,
                )
            )
            members.append(
                stick(
                    f"tee_{t_idx}_stud_r",
                    "tee_channel_stud",
                    flank_r0,
                    flank_r1,
                    stud_z0,
                    stud_z1,
                    vert_grain,
                )
            )
            reserve(flank_l0, flank_r1)

    # 6. Repetitive Field Rule: 16 in. o.c. studs registered to the untrimmed 4x8 chalk origin
    k = 1
    while k * ft.stud_spacing_m < u_end:
        su0 = k * ft.stud_spacing_m - 0.5 * mt
        su1 = su0 + mt
        if su0 >= u_start and su1 <= u_end and not overlaps_reserved(su0, su1):
            members.append(
                stick(f"stud_{k:02d}", "field_stud", su0, su1, stud_z0, stud_z1, vert_grain)
            )
            reserve(su0, su1)
        k += 1

    return members


def _detect_junctions(edges: dict[str, ResolvedFramingEdge]) -> tuple[JunctionRecord, ...]:
    """Identify explicit corner and T-butt junctions across resolved framing edges."""
    records: list[JunctionRecord] = []
    # Four exterior California corners
    if {"south_bearing", "north_bearing", "west_end", "east_end"} <= edges.keys():
        len_x = edges["south_bearing"].untrimmed_length_m
        wid_y = edges["west_end"].untrimmed_length_m
        corners = (
            ("corner_sw", "south_bearing", "west_end", (0.0, 0.0)),
            ("corner_se", "south_bearing", "east_end", (len_x, 0.0)),
            ("corner_nw", "north_bearing", "west_end", (0.0, wid_y)),
            ("corner_ne", "north_bearing", "east_end", (len_x, wid_y)),
        )
        for slug, pri, sec, xy in corners:
            records.append(
                JunctionRecord(
                    slug=slug,
                    kind="california_corner",
                    primary_edge=pri,
                    secondary_edge=sec,
                    location_xy=xy,
                    detail_rule="3-stud insulated California corner + lapped double top plate",
                )
            )

    # Interior partition 3-stud U-channel T-junctions
    for slug, edge in edges.items():
        if not edge.ftype.is_exterior:
            r0, r1 = edge.ref_edge_trimmed
            o0, o1 = edge.opp_edge_trimmed
            ends = (
                ("start", r0, o0, (0.5 * (r0[0] + o0[0]), 0.5 * (r0[1] + o0[1]))),
                ("end", r1, o1, (0.5 * (r1[0] + o1[0]), 0.5 * (r1[1] + o1[1]))),
            )
            for end_tag, pa, pb, mid_pt in ends:
                host_slug = _find_host_inner_face(mid_pt, slug, edges)
                if host_slug is not None:
                    host = edges[host_slug]
                    hp0 = host.spec.p0
                    htx, hty = host.tangent
                    hnx, hny = host.normal
                    ua = (pa[0] - hp0[0]) * htx + (pa[1] - hp0[1]) * hty
                    ub = (pb[0] - hp0[0]) * htx + (pb[1] - hp0[1]) * hty
                    gu0, gu1 = min(ua, ub), max(ua, ub)
                    vhit = (mid_pt[0] - hp0[0]) * hnx + (mid_pt[1] - hp0[1]) * hny
                    abut_side = "opp" if abs(vhit - host.ftype.depth_m) <= abs(vhit) else "ref"
                    records.append(
                        JunctionRecord(
                            slug=f"tee_{slug}_{end_tag}",
                            kind="three_stud_tee",
                            primary_edge=host_slug,
                            secondary_edge=slug,
                            location_xy=mid_pt,
                            host_u_span_m=(gu0, gu1),
                            host_abut_side=abut_side,
                            detail_rule=(
                                "3-stud U-channel tee (2 flanking studs + flat backer stud); "
                                "outer thermal shell passes unbroken"
                            ),
                        )
                    )
    return tuple(records)


def _find_host_inner_face(
    pt: Vec2,
    guest_slug: str,
    edges: dict[str, ResolvedFramingEdge],
) -> str | None:
    for h_slug, h_edge in edges.items():
        if h_slug == guest_slug:
            continue
        for seg in (h_edge.opp_edge_trimmed, h_edge.ref_edge_trimmed):
            if _point_on_segment(pt, seg[0], seg[1], tol=1e-3):
                return h_slug
    return None


def _point_on_segment(pt: Vec2, a: Vec2, b: Vec2, tol: float = 1e-3) -> bool:
    dx, dy = b[0] - a[0], b[1] - a[1]
    seg_len2 = dx * dx + dy * dy
    if seg_len2 <= 1e-12:
        return math.hypot(pt[0] - a[0], pt[1] - a[1]) <= tol
    t = ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / seg_len2
    if t < -tol or t > 1.0 + tol:
        return False
    px, py = a[0] + t * dx, a[1] + t * dy
    return math.hypot(pt[0] - px, pt[1] - py) <= tol


def _unfold_foundation_and_floor(
    config: CabinSystemConfig,
    resolved_edges: dict[str, ResolvedFramingEdge],
) -> tuple[list[SolidOp], list[FramingMember], list[SolidOp]]:
    """Unfold sequential footings, stem walls, sills, girder, floor joists, and subfloor sheets."""
    ff = config.foundation_floor
    len_x = config.base.length_x_m
    wid_y = config.base.width_y_m
    mt = STUD_THICK_M
    cross_y = 0.5 * wid_y

    z_sub_btm = -ff.subfloor_thick_m
    z_joist_btm = z_sub_btm - ff.joist_depth_m
    z_sill_btm = z_joist_btm - (ff.sill_thick_m if ff.include_treated_sill else 0.0)
    z_girder_btm = z_joist_btm - ff.joist_depth_m
    z_pocket_btm = z_girder_btm - (ff.sill_thick_m if ff.include_treated_sill else 0.0)
    z_stem_top = z_sill_btm
    z_stem_btm = z_stem_top - ff.stem_wall_height_m
    z_foot_btm = z_stem_btm - ff.footing_thick_m

    fnd_ops: list[SolidOp] = []
    flr_members: list[FramingMember] = []
    subfloor_ops: list[SolidOp] = []

    def flr_stick(
        name: str,
        role: str,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        grain: tuple[float, float, float],
        note_prefix: str,
    ) -> FramingMember:
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        za, zb = min(z0, z1), max(z0, z1)
        op_ifc = "IfcBeam" if role == "center_girder_ply" else "IfcMember"
        op = _box_solid_op(
            name,
            xa,
            ya,
            za,
            xb,
            yb,
            zb,
            material_slug="timber_douglas_fir",
            ifc_class=op_ifc,
            grain_axis=grain,
            note=f"{note_prefix}:{role}",
        )
        return FramingMember(
            name=name,
            edge_slug=note_prefix,
            role=role,
            bbox_min=(xa, ya, za),
            bbox_max=(xb, yb, zb),
            solid_op=op,
        )

    # 1. Continuous reinforced concrete strip footing + interior pier spread footings
    stem_t = ff.stem_wall_thick_m
    toe = 0.5 * (ff.footing_width_m - stem_t)
    heel_in = stem_t + toe
    foot_outer = _rect_loop(-toe, -toe, len_x + toe, wid_y + toe)
    foot_hole = (
        (heel_in, heel_in),
        (heel_in, wid_y - heel_in),
        (len_x - heel_in, wid_y - heel_in),
        (len_x - heel_in, heel_in),
    )
    fnd_ops.append(
        SolidOp(
            name="fnd_perimeter_strip_footing",
            sketch=Sketch2D(
                name="sk_fnd_strip_footing",
                plane=DatumPlane("XY", z_foot_btm),
                outer=foot_outer,
                holes=(foot_hole,),
                kind="polygon",
            ),
            depth_m=ff.footing_thick_m,
            material_slug="concrete_board_formed",
            ifc_class="IfcFooting",
            operation_note="fnd_footing:strip_footing",
        )
    )

    # 2. Concrete perimeter stem walls (with half-depth beam pockets at West & East for girder)
    girder_w = ff.girder_ply_count * mt
    gy0 = cross_y - 0.5 * girder_w
    gy1 = cross_y + 0.5 * girder_w
    air_gap = 0.5 * INCH_M
    py0, py1 = gy0 - air_gap, gy1 + air_gap
    girder_bearing = 0.5 * stem_t

    fnd_ops.append(
        _box_solid_op(
            "fnd_stem_south",
            0.0,
            0.0,
            z_stem_btm,
            len_x,
            stem_t,
            z_stem_top,
            material_slug="concrete_board_formed",
            ifc_class="IfcWall",
            note="fnd_stem:south",
        )
    )
    fnd_ops.append(
        _box_solid_op(
            "fnd_stem_north",
            0.0,
            wid_y - stem_t,
            z_stem_btm,
            len_x,
            wid_y,
            z_stem_top,
            material_slug="concrete_board_formed",
            ifc_class="IfcWall",
            note="fnd_stem:north",
        )
    )

    for side_tag, x_plane, cheek_x0, cheek_x1 in (
        ("west", 0.0, 0.0, girder_bearing - air_gap),
        ("east", len_x - stem_t, len_x - girder_bearing + air_gap, len_x),
    ):
        ya, yb = stem_t, wid_y - stem_t
        if ff.include_center_girder:
            pocket_poly = (
                (ya, z_stem_btm),
                (yb, z_stem_btm),
                (yb, z_stem_top),
                (py1, z_stem_top),
                (py1, z_pocket_btm),
                (py0, z_pocket_btm),
                (py0, z_stem_top),
                (ya, z_stem_top),
            )
            fnd_ops.append(
                SolidOp(
                    name=f"fnd_stem_{side_tag}",
                    sketch=Sketch2D(
                        name=f"sk_fnd_stem_{side_tag}",
                        plane=DatumPlane("YZ", x_plane),
                        outer=pocket_poly,
                        kind="polygon",
                    ),
                    depth_m=stem_t,
                    material_slug="concrete_board_formed",
                    ifc_class="IfcWall",
                    operation_note=f"fnd_stem:{side_tag}",
                )
            )
            fnd_ops.append(
                _box_solid_op(
                    f"fnd_stem_{side_tag}_pocket_back",
                    cheek_x0,
                    py0,
                    z_pocket_btm,
                    cheek_x1,
                    py1,
                    z_stem_top,
                    material_slug="concrete_board_formed",
                    ifc_class="IfcWall",
                    note=f"fnd_stem:{side_tag}_pocket",
                )
            )
        else:
            fnd_ops.append(
                _box_solid_op(
                    f"fnd_stem_{side_tag}",
                    x_plane,
                    ya,
                    z_stem_btm,
                    x_plane + stem_t,
                    yb,
                    z_stem_top,
                    material_slug="concrete_board_formed",
                    ifc_class="IfcWall",
                    note=f"fnd_stem:{side_tag}",
                )
            )

    # Exterior stem-wall rigid XPS insulation down to top of footing
    sx_t = ff.stem_xps_thick_m
    if sx_t > 1e-4:
        fnd_ops.extend(
            (
                _box_solid_op(
                    "fnd_stem_xps_south",
                    -sx_t,
                    -sx_t,
                    z_stem_btm,
                    len_x + sx_t,
                    0.0,
                    z_stem_top,
                    material_slug="insulation_xps_rigid",
                    ifc_class="IfcWall",
                    note="fnd_stem_xps:south",
                ),
                _box_solid_op(
                    "fnd_stem_xps_north",
                    -sx_t,
                    wid_y,
                    z_stem_btm,
                    len_x + sx_t,
                    wid_y + sx_t,
                    z_stem_top,
                    material_slug="insulation_xps_rigid",
                    ifc_class="IfcWall",
                    note="fnd_stem_xps:north",
                ),
                _box_solid_op(
                    "fnd_stem_xps_west",
                    -sx_t,
                    0.0,
                    z_stem_btm,
                    0.0,
                    wid_y,
                    z_stem_top,
                    material_slug="insulation_xps_rigid",
                    ifc_class="IfcWall",
                    note="fnd_stem_xps:west",
                ),
                _box_solid_op(
                    "fnd_stem_xps_east",
                    len_x,
                    0.0,
                    z_stem_btm,
                    len_x + sx_t,
                    wid_y,
                    z_stem_top,
                    material_slug="insulation_xps_rigid",
                    ifc_class="IfcWall",
                    note="fnd_stem_xps:east",
                ),
            )
        )

    # 3. Treated 2x6 Mudsills + Central 3-Ply 2x10 Built-Up Girder on Interior Concrete Piers
    sw = ff.sill_width_m
    if ff.include_treated_sill:
        flr_members.append(
            flr_stick(
                "flr_mudsill_south",
                "treated_mudsill",
                0.0,
                0.0,
                z_sill_btm,
                len_x,
                sw,
                z_joist_btm,
                (1.0, 0.0, 0.0),
                "flr_sill_girder",
            )
        )
        flr_members.append(
            flr_stick(
                "flr_mudsill_north",
                "treated_mudsill",
                0.0,
                wid_y - sw,
                z_sill_btm,
                len_x,
                wid_y,
                z_joist_btm,
                (1.0, 0.0, 0.0),
                "flr_sill_girder",
            )
        )
        for side_tag, sx0, sx1 in (("west", 0.0, sw), ("east", len_x - sw, len_x)):
            if ff.include_center_girder:
                flr_members.append(
                    flr_stick(
                        f"flr_mudsill_{side_tag}_s",
                        "treated_mudsill",
                        sx0,
                        sw,
                        z_sill_btm,
                        sx1,
                        py0,
                        z_joist_btm,
                        (0.0, 1.0, 0.0),
                        "flr_sill_girder",
                    )
                )
                flr_members.append(
                    flr_stick(
                        f"flr_mudsill_{side_tag}_n",
                        "treated_mudsill",
                        sx0,
                        py1,
                        z_sill_btm,
                        sx1,
                        wid_y - sw,
                        z_joist_btm,
                        (0.0, 1.0, 0.0),
                        "flr_sill_girder",
                    )
                )
            else:
                flr_members.append(
                    flr_stick(
                        f"flr_mudsill_{side_tag}",
                        "treated_mudsill",
                        sx0,
                        sw,
                        z_sill_btm,
                        sx1,
                        wid_y - sw,
                        z_joist_btm,
                        (0.0, 1.0, 0.0),
                        "flr_sill_girder",
                    )
                )

    if ff.include_center_girder:
        if ff.include_treated_sill:
            flr_members.append(
                flr_stick(
                    "flr_pocket_pad_west",
                    "treated_bearing_pad",
                    girder_bearing,
                    gy0,
                    z_pocket_btm,
                    stem_t,
                    gy1,
                    z_girder_btm,
                    (0.0, 1.0, 0.0),
                    "flr_sill_girder",
                )
            )
            flr_members.append(
                flr_stick(
                    "flr_pocket_pad_east",
                    "treated_bearing_pad",
                    len_x - stem_t,
                    gy0,
                    z_pocket_btm,
                    len_x - girder_bearing,
                    gy1,
                    z_girder_btm,
                    (0.0, 1.0, 0.0),
                    "flr_sill_girder",
                )
            )
        # 3 discrete 2x10 laminations forming the built-up central girder
        for ply_i in range(ff.girder_ply_count):
            py_a = gy0 + ply_i * mt
            flr_members.append(
                flr_stick(
                    f"flr_center_girder_ply_{ply_i}",
                    "center_girder_ply",
                    girder_bearing,
                    py_a,
                    z_girder_btm,
                    len_x - girder_bearing,
                    py_a + mt,
                    z_joist_btm,
                    (1.0, 0.0, 0.0),
                    "flr_sill_girder",
                )
            )
        # Two interior concrete spread footings + pedestals + treated cap blocks at X = L/3, 2L/3
        pf_half = 0.5 * ff.pier_footing_size_m
        pc_half = 0.5 * ff.pier_column_size_m
        for p_idx, px in enumerate((len_x / 3.0, 2.0 * len_x / 3.0)):
            fnd_ops.append(
                _box_solid_op(
                    f"fnd_pier_footing_{p_idx}",
                    px - pf_half,
                    cross_y - pf_half,
                    z_foot_btm,
                    px + pf_half,
                    cross_y + pf_half,
                    z_stem_btm,
                    material_slug="concrete_board_formed",
                    ifc_class="IfcFooting",
                    note=f"fnd_footing:pier_{p_idx}",
                )
            )
            fnd_ops.append(
                _box_solid_op(
                    f"fnd_pier_pedestal_{p_idx}",
                    px - pc_half,
                    cross_y - pc_half,
                    z_stem_btm,
                    px + pc_half,
                    cross_y + pc_half,
                    z_pocket_btm,
                    material_slug="concrete_board_formed",
                    ifc_class="IfcColumn",
                    note=f"fnd_stem:pier_{p_idx}",
                )
            )
            if ff.include_treated_sill:
                flr_members.append(
                    flr_stick(
                        f"flr_pier_cap_{p_idx}",
                        "treated_bearing_pad",
                        px - pc_half,
                        cross_y - pc_half,
                        z_pocket_btm,
                        px + pc_half,
                        cross_y + pc_half,
                        z_girder_btm,
                        (1.0, 0.0, 0.0),
                        "flr_sill_girder",
                    )
                )

    # 4. 2x10 Floor Joist Platform (Rim Joists, End Joists, 16 in. o.c. Stacked Joists, Blocking)
    flr_members.append(
        flr_stick(
            "flr_rim_south",
            "rim_joist",
            0.0,
            0.0,
            z_joist_btm,
            len_x,
            mt,
            z_sub_btm,
            (1.0, 0.0, 0.0),
            "flr_joist_platform",
        )
    )
    flr_members.append(
        flr_stick(
            "flr_rim_north",
            "rim_joist",
            0.0,
            wid_y - mt,
            z_joist_btm,
            len_x,
            wid_y,
            z_sub_btm,
            (1.0, 0.0, 0.0),
            "flr_joist_platform",
        )
    )

    ns_joist_spans_x: list[tuple[float, float]] = [(0.0, mt), (len_x - mt, len_x)]
    flr_members.append(
        flr_stick(
            "flr_end_joist_west",
            "end_joist",
            0.0,
            mt,
            z_joist_btm,
            mt,
            wid_y - mt,
            z_sub_btm,
            (0.0, 1.0, 0.0),
            "flr_joist_platform",
        )
    )
    flr_members.append(
        flr_stick(
            "flr_end_joist_east",
            "end_joist",
            len_x - mt,
            mt,
            z_joist_btm,
            len_x,
            wid_y - mt,
            z_sub_btm,
            (0.0, 1.0, 0.0),
            "flr_joist_platform",
        )
    )

    def joist_overlaps(xa: float, xb: float) -> bool:
        return any(not (xb <= j0 + 1e-4 or xa >= j1 - 1e-4) for j0, j1 in ns_joist_spans_x)

    k = 1
    while k * ff.joist_spacing_m < len_x - mt:
        jx0 = k * ff.joist_spacing_m - 0.5 * mt
        jx1 = jx0 + mt
        if jx0 > mt and jx1 < len_x - mt and not joist_overlaps(jx0, jx1):
            flr_members.append(
                flr_stick(
                    f"flr_joist_{k:02d}",
                    "floor_joist",
                    jx0,
                    mt,
                    z_joist_btm,
                    jx1,
                    wid_y - mt,
                    z_sub_btm,
                    (0.0, 1.0, 0.0),
                    "flr_joist_platform",
                )
            )
            ns_joist_spans_x.append((jx0, jx1))
        k += 1

    # Parallel-partition backing joist beneath any North-South interior partition
    if ff.include_parallel_partition_joist:
        for slug, edge in resolved_edges.items():
            if not edge.ftype.is_exterior and abs(edge.tangent[1]) > 0.99:
                xs = [p[0] for p in edge.footprint_ccw]
                px_min, px_max = min(xs), max(xs)
                for cand_x0 in (px_min, px_max - mt):
                    cand_x1 = cand_x0 + mt
                    if not joist_overlaps(cand_x0, cand_x1):
                        flr_members.append(
                            flr_stick(
                                f"flr_part_joist_{slug}_{len(ns_joist_spans_x)}",
                                "partition_backing_joist",
                                cand_x0,
                                mt,
                                z_joist_btm,
                                cand_x1,
                                wid_y - mt,
                                z_sub_btm,
                                (0.0, 1.0, 0.0),
                                "flr_joist_platform",
                            )
                        )
                        ns_joist_spans_x.append((cand_x0, cand_x1))

    # Solid mid-span 2x10 row blocking along Y = cross_y (directly over center girder)
    ns_joist_spans_x.sort(key=lambda pair: pair[0])
    for b_idx in range(len(ns_joist_spans_x) - 1):
        bx0 = ns_joist_spans_x[b_idx][1]
        bx1 = ns_joist_spans_x[b_idx + 1][0]
        if bx1 - bx0 > 0.02:
            flr_members.append(
                flr_stick(
                    f"flr_mid_block_{b_idx:02d}",
                    "joist_blocking",
                    bx0,
                    cross_y - mt,
                    z_joist_btm,
                    bx1,
                    cross_y,
                    z_sub_btm,
                    (1.0, 0.0, 0.0),
                    "flr_joist_platform",
                )
            )

    # 5. Staggered 4x8 ft Running-Bond 3/4 in. T&G Plywood Subfloor Sheets (Z = [-0.01905, 0.0])
    sheet_w = SHEET_4FT_M
    sheet_l = 2.0 * SHEET_4FT_M
    row_idx = 0
    cy0 = 0.0
    while cy0 < wid_y - 1e-5:
        cy1 = min(wid_y, cy0 + sheet_w)
        stagger = 0.0 if (row_idx % 2 == 0) else SHEET_4FT_M
        cx0 = 0.0
        col_idx = 0
        if stagger > 1e-4:
            cx1 = min(len_x, stagger)
            subfloor_ops.append(
                _box_solid_op(
                    f"flr_subfloor_r{row_idx}_s{col_idx}",
                    cx0,
                    cy0,
                    z_sub_btm,
                    cx1,
                    cy1,
                    0.0,
                    material_slug="clt_plywood_laminated",
                    ifc_class="IfcSlab",
                    grain_axis=(1.0, 0.0, 0.0),
                    note="flr_subfloor_deck:sheet_4x8",
                )
            )
            cx0 = cx1
            col_idx += 1
        while cx0 < len_x - 1e-5:
            cx1 = min(len_x, cx0 + sheet_l)
            subfloor_ops.append(
                _box_solid_op(
                    f"flr_subfloor_r{row_idx}_s{col_idx}",
                    cx0,
                    cy0,
                    z_sub_btm,
                    cx1,
                    cy1,
                    0.0,
                    material_slug="clt_plywood_laminated",
                    ifc_class="IfcSlab",
                    grain_axis=(1.0, 0.0, 0.0),
                    note="flr_subfloor_deck:sheet_4x8",
                )
            )
            cx0 = cx1
            col_idx += 1
        cy0 = cy1
        row_idx += 1

    return fnd_ops, flr_members, subfloor_ops


def _unfold_ceiling_and_roof(
    config: CabinSystemConfig,
) -> tuple[list[FramingMember], list[SolidOp]]:
    """Unfold ceiling joists, ridge, birdsmouth rafters, gable studs, and roof shells."""
    rc = config.roof_ceiling
    if not rc.enabled:
        return [], []

    len_x = config.base.length_x_m
    wid_y = config.base.width_y_m
    wall_h = config.base.wall_height_m
    mt = STUD_THICK_M
    pitch = rc.pitch_rise_over_run
    mid_y = 0.5 * wid_y
    eave = rc.eave_overhang_m
    rake = rc.rake_overhang_m
    out_ext = sum(sh.thickness_m for sh in config.outer_shells)

    slope_factor = math.hypot(1.0, pitch)
    v_depth = rc.rafter_depth_m * slope_factor
    hap = rc.heel_hap_m
    y_seat = max(0.02, min(DEPTH_2X6_M - 0.01, (v_depth - hap) / pitch))
    yr_s = mid_y - 0.5 * mt
    yr_n = mid_y + 0.5 * mt

    def z_top_s(y_val: float) -> float:
        return wall_h + hap + pitch * y_val

    def z_bot_s(y_val: float) -> float:
        return z_top_s(y_val) - v_depth

    def z_top_n(y_val: float) -> float:
        return wall_h + hap + pitch * (wid_y - y_val)

    def z_bot_n(y_val: float) -> float:
        return z_top_n(y_val) - v_depth

    roof_members: list[FramingMember] = []
    roof_shells: list[SolidOp] = []

    def poly_member_yz(
        name: str,
        role: str,
        x0: float,
        dx: float,
        pts_yz: tuple[Vec2, ...],
        grain: tuple[float, float, float],
    ) -> FramingMember:
        ys = [p[0] for p in pts_yz]
        zs = [p[1] for p in pts_yz]
        op = SolidOp(
            name=name,
            sketch=Sketch2D(
                name=f"sk_{name}",
                plane=DatumPlane("YZ", x0),
                outer=pts_yz,
                kind="polygon",
            ),
            depth_m=dx,
            material_slug="timber_douglas_fir",
            ifc_class="IfcMember",
            grain_axis=grain,
            operation_note=f"roof_frame:{role}",
        )
        return FramingMember(
            name=name,
            edge_slug="roof_frame",
            role=role,
            bbox_min=(x0, min(ys), min(zs)),
            bbox_max=(x0 + dx, max(ys), max(zs)),
            solid_op=op,
        )

    # 1. 2x10 Ridge Board spanning full building length + West/East rake overhangs
    ridge_z_top = z_top_s(yr_s)
    ridge_z_btm = ridge_z_top - rc.ridge_board_depth_m
    ridge_op = _box_solid_op(
        "rf_ridge_board",
        -rake,
        yr_s,
        ridge_z_btm,
        len_x + rake,
        yr_n,
        ridge_z_top,
        material_slug="timber_douglas_fir",
        ifc_class="IfcMember",
        grain_axis=(1.0, 0.0, 0.0),
        note="roof_frame:ridge_board",
    )
    roof_members.append(
        FramingMember(
            name="rf_ridge_board",
            edge_slug="roof_frame",
            role="ridge_board",
            bbox_min=(-rake, yr_s, ridge_z_btm),
            bbox_max=(len_x + rake, yr_n, ridge_z_top),
            solid_op=ridge_op,
        )
    )

    # 2. Common & Barge Rafters (2x8 at 16 in. o.c., stacked over wall studs & floor joists)
    rafter_stations: list[tuple[str, float, bool]] = [
        ("barge_w", -rake, True),
        ("gable_w", 0.0, False),
    ]
    k = 1
    while k * rc.rafter_spacing_m < len_x - mt - 1e-3:
        rx0 = k * rc.rafter_spacing_m - 0.5 * mt
        if rx0 > mt + 1e-3 and rx0 + mt < len_x - mt - 1e-3:
            rafter_stations.append((f"{k:02d}", rx0, False))
        k += 1
    rafter_stations.extend(
        [
            ("gable_e", len_x - mt, False),
            ("barge_e", len_x + rake - mt, True),
        ]
    )

    s_grain = (0.0, 1.0 / slope_factor, pitch / slope_factor)
    n_grain = (0.0, -1.0 / slope_factor, pitch / slope_factor)

    for tag, rx0, is_barge in rafter_stations:
        role_name = "barge_rafter" if is_barge else "common_rafter"
        if is_barge:
            pts_s: tuple[Vec2, ...] = (
                (-eave, z_bot_s(-eave)),
                (yr_s, z_bot_s(yr_s)),
                (yr_s, z_top_s(yr_s)),
                (-eave, z_top_s(-eave)),
            )
            pts_n: tuple[Vec2, ...] = (
                (yr_n, z_bot_n(yr_n)),
                (wid_y + eave, z_bot_n(wid_y + eave)),
                (wid_y + eave, z_top_n(wid_y + eave)),
                (yr_n, z_top_n(yr_n)),
            )
        else:
            pts_s = (
                (-eave, z_bot_s(-eave)),
                (-out_ext, z_bot_s(-out_ext)),
                (-out_ext, wall_h),
                (y_seat, wall_h),
                (yr_s, z_bot_s(yr_s)),
                (yr_s, z_top_s(yr_s)),
                (-eave, z_top_s(-eave)),
            )
            pts_n = (
                (yr_n, z_bot_n(yr_n)),
                (wid_y - y_seat, wall_h),
                (wid_y + out_ext, wall_h),
                (wid_y + out_ext, z_bot_n(wid_y + out_ext)),
                (wid_y + eave, z_bot_n(wid_y + eave)),
                (wid_y + eave, z_top_n(wid_y + eave)),
                (yr_n, z_top_n(yr_n)),
            )
        roof_members.append(
            poly_member_yz(f"rf_rafter_s_{tag}", role_name, rx0, mt, pts_s, s_grain)
        )
        roof_members.append(
            poly_member_yz(f"rf_rafter_n_{tag}", role_name, rx0, mt, pts_n, n_grain)
        )

        # 3. 2x6 Ceiling Joist / Rafter Tie face-nailed alongside every interior common rafter
        if not is_barge and tag not in ("gable_w", "gable_e"):
            cj_x0 = rx0 + mt
            if cj_x0 + mt < len_x - DEPTH_2X6_M:
                cj_d = rc.ceiling_joist_depth_m
                y_clip = y_seat + cj_d / pitch
                cj_pts: tuple[Vec2, ...] = (
                    (y_seat, wall_h),
                    (wid_y - y_seat, wall_h),
                    (wid_y - y_clip, wall_h + cj_d),
                    (y_clip, wall_h + cj_d),
                )
                roof_members.append(
                    poly_member_yz(
                        f"rf_ceiling_joist_{tag}",
                        "ceiling_joist_tie",
                        cj_x0,
                        mt,
                        cj_pts,
                        (0.0, 1.0, 0.0),
                    )
                )

    # 4. South & North 2x8 Sub-Fascia Boards closing eave tails
    for f_tag, fy0, fy1, fz0, fz1 in (
        ("south", -eave - mt, -eave, z_bot_s(-eave), z_top_s(-eave)),
        ("north", wid_y + eave, wid_y + eave + mt, z_bot_n(wid_y + eave), z_top_n(wid_y + eave)),
    ):
        f_op = _box_solid_op(
            f"rf_subfascia_{f_tag}",
            -rake,
            fy0,
            fz0,
            len_x + rake,
            fy1,
            fz1,
            material_slug="timber_douglas_fir",
            ifc_class="IfcMember",
            grain_axis=(1.0, 0.0, 0.0),
            note="roof_frame:sub_fascia",
        )
        roof_members.append(
            FramingMember(
                name=f"rf_subfascia_{f_tag}",
                edge_slug="roof_frame",
                role="sub_fascia",
                bbox_min=(-rake, fy0, fz0),
                bbox_max=(len_x + rake, fy1, fz1),
                solid_op=f_op,
            )
        )

    # 5. Beveled 2x6 Gable-End Studs behind West & East gable rafters
    gable_stud_dx = DEPTH_2X6_M - mt
    for g_tag, gx0 in (("west", mt), ("east", len_x - DEPTH_2X6_M)):
        m_idx = 1
        while m_idx * SPACING_16OC_M < wid_y - DEPTH_2X6_M:
            gy_c = m_idx * SPACING_16OC_M
            ya, yb = gy_c - 0.5 * mt, gy_c + 0.5 * mt
            if ya > DEPTH_2X6_M and yb < yr_s - 1e-3 and z_bot_s(ya) > wall_h + 0.02:
                g_pts = ((ya, wall_h), (yb, wall_h), (yb, z_bot_s(yb)), (ya, z_bot_s(ya)))
                roof_members.append(
                    poly_member_yz(
                        f"rf_gable_stud_{g_tag}_{m_idx:02d}",
                        "gable_end_stud",
                        gx0,
                        gable_stud_dx,
                        g_pts,
                        (0.0, 0.0, 1.0),
                    )
                )
            elif ya > yr_n + 1e-3 and yb < wid_y - DEPTH_2X6_M and z_bot_n(yb) > wall_h + 0.02:
                g_pts = ((ya, wall_h), (yb, wall_h), (yb, z_bot_n(yb)), (ya, z_bot_n(ya)))
                roof_members.append(
                    poly_member_yz(
                        f"rf_gable_stud_{g_tag}_{m_idx:02d}",
                        "gable_end_stud",
                        gx0,
                        gable_stud_dx,
                        g_pts,
                        (0.0, 0.0, 1.0),
                    )
                )
            m_idx += 1

    # 6. Gable-End Outer Sheathing & XPS Pentagons + Sloped Roof Sheathing & Rigid XPS
    cur_off = 0.0
    for sh in sorted(config.outer_shells, key=lambda s: s.sequence_order):
        nxt_off = cur_off + sh.thickness_m
        dt = sh.thickness_m
        # Gable pentagons above Z = wall_h closing West & East gables under sloped roof deck
        g_poly = (
            (-cur_off, wall_h),
            (wid_y + cur_off, wall_h),
            (wid_y + cur_off, z_top_n(wid_y + cur_off)),
            (mid_y, z_top_s(mid_y)),
            (-cur_off, z_top_s(-cur_off)),
        )
        for g_side, gx_plane in (("west", -nxt_off), ("east", len_x + cur_off)):
            roof_shells.append(
                SolidOp(
                    name=f"sh_out_{sh.slug}_gable_{g_side}",
                    sketch=Sketch2D(
                        name=f"sk_{sh.slug}_gable_{g_side}",
                        plane=DatumPlane("YZ", gx_plane),
                        outer=g_poly,
                        kind="polygon",
                    ),
                    depth_m=dt,
                    material_slug=sh.material_slug,
                    ifc_class="IfcWall",
                    operation_note=f"outer_shell:{sh.slug}:gable_{g_side}",
                )
            )

        # Sloped South & North roof panels extruded across [-rake, len_x + rake]
        v_in = cur_off * slope_factor
        v_out = nxt_off * slope_factor
        y_eave_s = -eave - mt
        y_eave_n = wid_y + eave + mt
        roof_s_poly = (
            (y_eave_s, z_top_s(y_eave_s) + v_in),
            (mid_y, z_top_s(mid_y) + v_in),
            (mid_y, z_top_s(mid_y) + v_out),
            (y_eave_s, z_top_s(y_eave_s) + v_out),
        )
        roof_n_poly = (
            (mid_y, z_top_n(mid_y) + v_in),
            (y_eave_n, z_top_n(y_eave_n) + v_in),
            (y_eave_n, z_top_n(y_eave_n) + v_out),
            (mid_y, z_top_n(mid_y) + v_out),
        )
        for slope_tag, r_poly in (("south", roof_s_poly), ("north", roof_n_poly)):
            roof_shells.append(
                SolidOp(
                    name=f"sh_out_roof_{sh.slug}_{slope_tag}",
                    sketch=Sketch2D(
                        name=f"sk_roof_{sh.slug}_{slope_tag}",
                        plane=DatumPlane("YZ", -rake),
                        outer=r_poly,
                        kind="polygon",
                    ),
                    depth_m=len_x + 2.0 * rake,
                    material_slug=sh.material_slug,
                    ifc_class="IfcRoof",
                    operation_note=f"outer_roof:{sh.slug}:{slope_tag}",
                )
            )
        cur_off = nxt_off

    return roof_members, roof_shells


def compile_cabin_system(config: CabinSystemConfig) -> CompiledCabinSystem:
    """Compile foundation, floor platform, framing edges, members, and outer/inner shells.

    Args:
        config: Complete parametric cabin system specification.

    Returns:
        :class:`CompiledCabinSystem` containing resolved framing edges, members, sequential
        foundation/floor/shell layers, and verified watertight 3D :class:`FoundationModel` solids.
    """
    resolved_edges: dict[str, ResolvedFramingEdge] = {}
    for espec in config.framing_edges:
        resolved_edges[espec.slug] = _resolve_framing_edge(
            espec, config.framing_types[espec.framing_type], config.base.grid
        )

    junctions = _detect_junctions(resolved_edges)

    # Map 3-stud channel tee spans and interlocking upper-plate lap lengths
    tee_spec_map: dict[str, list[tuple[float, float, str]]] = {k: [] for k in resolved_edges}
    lap_start_map: dict[str, float] = {}
    lap_end_map: dict[str, float] = {}
    for slug, edge in resolved_edges.items():
        if edge.ftype.is_exterior:
            # Reverse corner lap on upper tie plate (through walls step back; butt walls extend)
            lap_start_map[slug] = (
                -DEPTH_2X6_M
                if edge.spec.start_end_rule == "through"
                else edge.spec.butt_start_depth_m
            )
            lap_end_map[slug] = (
                -DEPTH_2X6_M if edge.spec.end_end_rule == "through" else edge.spec.butt_end_depth_m
            )
        else:
            lap_start_map[slug] = 0.0
            lap_end_map[slug] = 0.0

    for junc in junctions:
        if junc.kind == "three_stud_tee":
            gu0, gu1 = junc.host_u_span_m
            tee_spec_map[junc.primary_edge].append((gu0, gu1, junc.host_abut_side))
            host_depth = resolved_edges[junc.primary_edge].ftype.depth_m
            if junc.slug.endswith("_start"):
                lap_start_map[junc.secondary_edge] = host_depth
            elif junc.slug.endswith("_end"):
                lap_end_map[junc.secondary_edge] = host_depth

    all_members: list[FramingMember] = []
    for slug, edge in resolved_edges.items():
        all_members.extend(
            _unfold_edge_members(
                edge,
                config.base.wall_height_m,
                tee_spec_map[slug],
                upper_plate_lap_start_m=lap_start_map[slug],
                upper_plate_lap_end_m=lap_end_map[slug],
            )
        )

    fnd_ops, flr_members, subfloor_ops = _unfold_foundation_and_floor(config, resolved_edges)

    solid_ops: list[SolidOp] = []
    len_x = config.base.length_x_m
    wid_y = config.base.width_y_m
    wall_h = config.base.wall_height_m

    # 1. Foundation concrete footings, stem walls, piers, floor framing, and subfloor deck
    solid_ops.extend(fnd_ops)
    solid_ops.extend(fm.solid_op for fm in flr_members)
    solid_ops.extend(subfloor_ops)

    # 2. All discrete wall framing member solids
    solid_ops.extend(m.solid_op for m in all_members)

    # Helper extracting doors & windows on exterior edges for stepped shell elevation cuts
    def exterior_openings_on(
        edge_slug: str, setback: float
    ) -> tuple[
        list[tuple[float, float, float]],
        list[tuple[float, float, float, float]],
    ]:
        doors_out: list[tuple[float, float, float]] = []
        wins_out: list[tuple[float, float, float, float]] = []
        if edge_slug not in resolved_edges:
            return doors_out, wins_out
        for ap in resolved_edges[edge_slug].apertures:
            u0 = ap.finish_u0_m - setback
            u1 = ap.finish_u1_m + setback
            if ap.kind == "door":
                doors_out.append((u0, u1, ap.finish_head_z_m + setback))
            else:
                wins_out.append(
                    (u0, u1, max(0.05, ap.finish_sill_z_m - setback), ap.finish_head_z_m + setback)
                )
        return doors_out, wins_out

    # 3. Sequential Outer Shells (lapping down across subfloor, rim joist, and mudsill!)
    ff = config.foundation_floor
    rim_lap_z_min = (
        -(
            ff.subfloor_thick_m
            + ff.joist_depth_m
            + (ff.sill_thick_m if ff.include_treated_sill else 0.0)
        )
        if ff.sheathing_laps_rim
        else 0.0
    )
    outer_resolved: list[ResolvedOuterShell] = []
    cur_off = 0.0
    for sh in sorted(config.outer_shells, key=lambda s: s.sequence_order):
        nxt_off = cur_off + sh.thickness_m
        dt = sh.thickness_m
        in_loop = _rect_loop(-cur_off, -cur_off, len_x + cur_off, wid_y + cur_off)
        out_loop = _rect_loop(-nxt_off, -nxt_off, len_x + nxt_off, wid_y + nxt_off)
        ring_area = polygon_area_2d(out_loop, (in_loop,))
        outer_resolved.append(
            ResolvedOuterShell(
                spec=sh,
                offset_in_m=cur_off,
                offset_out_m=nxt_off,
                inner_loop_ccw=in_loop,
                outer_loop_ccw=out_loop,
                ring_plan_area_m2=ring_area,
            )
        )

        # Four corner-lapped elevation panels (South & North span full width, West & East butt)
        s_doors, s_wins = exterior_openings_on("south_bearing", 0.0)
        n_doors, n_wins = exterior_openings_on("north_bearing", 0.0)
        w_doors, w_wins = exterior_openings_on("west_end", 0.0)
        e_doors, e_wins = exterior_openings_on("east_end", 0.0)

        solid_ops.extend(
            _elevation_panel_ops(
                f"sh_out_{sh.slug}_south",
                DatumPlane("XZ", -nxt_off),
                -nxt_off,
                len_x + nxt_off,
                wall_h,
                dt,
                s_doors,
                s_wins,
                z_min=rim_lap_z_min,
                material_slug=sh.material_slug,
                ifc_class=sh.ifc_class,
                operation_note=f"outer_shell:{sh.slug}:south",
            )
        )
        solid_ops.extend(
            _elevation_panel_ops(
                f"sh_out_{sh.slug}_north",
                DatumPlane("XZ", wid_y + cur_off),
                -nxt_off,
                len_x + nxt_off,
                wall_h,
                dt,
                n_doors,
                n_wins,
                z_min=rim_lap_z_min,
                material_slug=sh.material_slug,
                ifc_class=sh.ifc_class,
                operation_note=f"outer_shell:{sh.slug}:north",
            )
        )
        solid_ops.extend(
            _elevation_panel_ops(
                f"sh_out_{sh.slug}_west",
                DatumPlane("YZ", -nxt_off),
                -cur_off,
                wid_y + cur_off,
                wall_h,
                dt,
                w_doors,
                w_wins,
                z_min=rim_lap_z_min,
                material_slug=sh.material_slug,
                ifc_class=sh.ifc_class,
                operation_note=f"outer_shell:{sh.slug}:west",
            )
        )
        solid_ops.extend(
            _elevation_panel_ops(
                f"sh_out_{sh.slug}_east",
                DatumPlane("YZ", len_x + cur_off),
                -cur_off,
                wid_y + cur_off,
                wall_h,
                dt,
                e_doors,
                e_wins,
                z_min=rim_lap_z_min,
                material_slug=sh.material_slug,
                ifc_class=sh.ifc_class,
                operation_note=f"outer_shell:{sh.slug}:east",
            )
        )
        cur_off = nxt_off

    # 4. Discrete Per-Room Inner Shells (wrapping each room cavity inside framing faces)
    inner_resolved: list[ResolvedInnerShell] = []
    ish = config.inner_shell
    idt = ish.thickness_m
    for room in config.rooms:
        rx0, ry0 = room.framing_bounds_min
        rx1, ry1 = room.framing_bounds_max
        raw_loop = _rect_loop(rx0, ry0, rx1, ry1)
        fin_loop = _rect_loop(rx0 + idt, ry0 + idt, rx1 - idt, ry1 - idt)
        raw_area = polygon_area_2d(raw_loop)
        net_area = polygon_area_2d(fin_loop)

        # Collect room-specific openings & total daylight glazing area
        glazing_m2 = 0.0
        side_openings: dict[
            str,
            tuple[list[tuple[float, float, float]], list[tuple[float, float, float, float]]],
        ] = {k: ([], []) for k in ("south", "north", "west", "east")}

        for side_key, edge_slug in room.bounding_edges.items():
            if edge_slug not in resolved_edges:
                continue
            for ap in resolved_edges[edge_slug].apertures:
                if room.slug not in ap.connects_rooms:
                    continue
                if ap.kind == "door":
                    side_openings[side_key][0].append(
                        (ap.finish_u0_m, ap.finish_u1_m, ap.finish_head_z_m)
                    )
                else:
                    w_area = (ap.finish_u1_m - ap.finish_u0_m) * (
                        ap.finish_head_z_m - ap.finish_sill_z_m
                    )
                    if "exterior" in ap.connects_rooms:
                        glazing_m2 += w_area
                    side_openings[side_key][1].append(
                        (ap.finish_u0_m, ap.finish_u1_m, ap.finish_sill_z_m, ap.finish_head_z_m)
                    )

        inner_resolved.append(
            ResolvedInnerShell(
                room=room,
                spec=ish,
                framing_cavity_ccw=raw_loop,
                finish_cavity_ccw=fin_loop,
                raw_cavity_area_m2=raw_area,
                net_finish_area_m2=net_area,
                glazing_area_m2=glazing_m2,
            )
        )

        # Emit 4 corner-lapped room lining panels (South & North full rx0..rx1, West & East butt)
        solid_ops.append(
            SolidOp(
                name=f"sh_in_{room.slug}_south",
                sketch=_elevation_panel_sketch(
                    f"sk_in_{room.slug}_south",
                    DatumPlane("XZ", ry0),
                    rx0,
                    rx1,
                    wall_h,
                    *side_openings["south"],
                ),
                depth_m=idt,
                material_slug=ish.material_slug,
                ifc_class=ish.ifc_class,
                operation_note=f"inner_shell:{room.slug}:south",
            )
        )
        solid_ops.append(
            SolidOp(
                name=f"sh_in_{room.slug}_north",
                sketch=_elevation_panel_sketch(
                    f"sk_in_{room.slug}_north",
                    DatumPlane("XZ", ry1 - idt),
                    rx0,
                    rx1,
                    wall_h,
                    *side_openings["north"],
                ),
                depth_m=idt,
                material_slug=ish.material_slug,
                ifc_class=ish.ifc_class,
                operation_note=f"inner_shell:{room.slug}:north",
            )
        )
        solid_ops.append(
            SolidOp(
                name=f"sh_in_{room.slug}_west",
                sketch=_elevation_panel_sketch(
                    f"sk_in_{room.slug}_west",
                    DatumPlane("YZ", rx0),
                    ry0 + idt,
                    ry1 - idt,
                    wall_h,
                    *side_openings["west"],
                ),
                depth_m=idt,
                material_slug=ish.material_slug,
                ifc_class=ish.ifc_class,
                operation_note=f"inner_shell:{room.slug}:west",
            )
        )
        solid_ops.append(
            SolidOp(
                name=f"sh_in_{room.slug}_east",
                sketch=_elevation_panel_sketch(
                    f"sk_in_{room.slug}_east",
                    DatumPlane("YZ", rx1 - idt),
                    ry0 + idt,
                    ry1 - idt,
                    wall_h,
                    *side_openings["east"],
                ),
                depth_m=idt,
                material_slug=ish.material_slug,
                ifc_class=ish.ifc_class,
                operation_note=f"inner_shell:{room.slug}:east",
            )
        )
        # Room ceiling shell lid tucked cleanly inside the 4 room inner wall panels
        solid_ops.append(
            _box_solid_op(
                f"sh_in_{room.slug}_ceiling",
                rx0 + idt,
                ry0 + idt,
                wall_h - idt,
                rx1 - idt,
                ry1 - idt,
                wall_h,
                material_slug=ish.material_slug,
                ifc_class="IfcSlab",
                note=f"inner_ceiling:{room.slug}",
            )
        )

    # 4a. Watertight IfcSpace Room Air-Volume Solids (kept off FoundationModel mass solids)
    room_space_ops: list[SolidOp] = []
    for r_idx, room in enumerate(config.rooms):
        rx0, ry0 = room.framing_bounds_min
        rx1, ry1 = room.framing_bounds_max
        room_num = f"{101 + r_idx}"
        room_space_ops.append(
            _box_solid_op(
                f"space_{room.slug}",
                rx0 + idt,
                ry0 + idt,
                0.0,
                rx1 - idt,
                ry1 - idt,
                wall_h - idt,
                material_slug="glass_architectural",
                ifc_class="IfcSpace",
                note=f"room_space:{room.slug}:{room_num}",
            )
        )

    # 4b. Ceiling Joists, Gable Rafters, Gable Studs, and Outer Sloped Roof Shells
    roof_members, roof_shell_solids = _unfold_ceiling_and_roof(config)
    solid_ops.extend(rm.solid_op for rm in roof_members)
    solid_ops.extend(roof_shell_solids)

    # 5. Stepped Window Glazing Panes centered on the exterior framing outer weather plane
    glass_t = 0.018
    for edge_slug, edge in resolved_edges.items():
        if not edge.ftype.is_exterior:
            continue
        for ap in edge.apertures:
            if ap.kind != "window":
                continue
            tx, ty = edge.tangent
            nx, ny = edge.normal
            p0 = edge.spec.p0
            c0 = (
                p0[0] + ap.finish_u0_m * tx + 0.02 * nx,
                p0[1] + ap.finish_u0_m * ty + 0.02 * ny,
            )
            c1 = (
                p0[0] + ap.finish_u1_m * tx + (0.02 + glass_t) * nx,
                p0[1] + ap.finish_u1_m * ty + (0.02 + glass_t) * ny,
            )
            solid_ops.append(
                _box_solid_op(
                    f"glazing_{ap.slug}",
                    c0[0],
                    c0[1],
                    ap.finish_sill_z_m,
                    c1[0],
                    c1[1],
                    ap.finish_head_z_m,
                    material_slug="glass_architectural",
                    ifc_class="IfcWindow",
                    note=f"opening:{edge_slug}:{ap.slug}",
                )
            )

    params = ParameterSet(
        params=(
            ParameterSpec("length_x_m", len_x, "m", "Base", "Foundation outer chalk X length"),
            ParameterSpec("width_y_m", wid_y, "m", "Base", "Foundation outer chalk Y width"),
            ParameterSpec("wall_height_m", wall_h, "m", "Framing", "Framing plate height"),
        )
    )
    f_model = FoundationModel(
        name=config.name,
        title=config.title,
        description=(
            "Sequential multi-layer framing edges, continuous outer shells, and room inner shells."
        ),
        grid=config.base.grid,
        parameters=params,
        solids=tuple(solid_ops),
    )
    metrics = compute_foundation_metrics(f_model)

    return CompiledCabinSystem(
        config=config,
        edges=resolved_edges,
        junctions=junctions,
        members=tuple(all_members),
        floor_members=tuple(flr_members),
        roof_members=tuple(roof_members),
        subfloor_sheets=tuple(subfloor_ops),
        foundation_solids=tuple(fnd_ops),
        roof_shell_solids=tuple(roof_shell_solids),
        outer_shells=tuple(outer_resolved),
        inner_shells=tuple(inner_resolved),
        foundation_model=f_model,
        metrics=metrics,
        room_space_solids=tuple(room_space_ops),
    )


# ---------------------------------------------------------------------------
# BIM Storey Containment, Stock SKU Classification, and Quantity Takeoff
# ---------------------------------------------------------------------------


def cabin_bim_storeys(config: CabinSystemConfig) -> tuple[BimStoreySpec, ...]:
    """Return the 4 canonical BuildingSMART storeys for a compiled cabin system.

    Args:
        config: Cabin system parametric configuration.

    Returns:
        Ordered tuple ``(S00_Substructure, S01_Floor_Platform, S02_Main_Storey, S03_Roof)``.
    """
    ff = config.foundation_floor
    z_sub_btm = -ff.subfloor_thick_m
    z_joist_btm = z_sub_btm - ff.joist_depth_m
    z_sill_btm = z_joist_btm - (ff.sill_thick_m if ff.include_treated_sill else 0.0)
    z_foot_btm = z_sill_btm - ff.stem_wall_height_m - ff.footing_thick_m
    return (
        BimStoreySpec("S00", "00_Substructure", z_foot_btm),
        BimStoreySpec("S01", "01_Floor_Platform", z_joist_btm),
        BimStoreySpec("S02", "02_Main_Storey", 0.0),
        BimStoreySpec("S03", "03_Roof_Structure", config.base.wall_height_m),
    )


def classify_bim_tag(op: SolidOp, compiled: CompiledCabinSystem) -> BimTagSpec:
    """Resolve schema-valid IFC4 / IFC4.3 BIM tags and stock SKUs for any cabin :class:`SolidOp`.

    Args:
        op: Physical or :class:`IfcSpace` room solid generated by :func:`compile_cabin_system`.
        compiled: Compiled cabin system providing framing edge and room metadata.

    Returns:
        :class:`BimTagSpec` with 1-sided panel class semantics, stock ``object_type`` SKU,
        storey assignment, and validated ``Pset_*Common`` properties.
    """
    s00, s01, s02, s03 = cabin_bim_storeys(compiled.config)
    note = op.operation_note

    # 1. Storey S00: Concrete Footings, Stem Walls, Piers, Stem XPS, and Treated Sills/Pads
    if note == "fnd_footing:strip_footing":
        return BimTagSpec(
            ifc_class="IfcFooting",
            predefined_type="STRIP_FOOTING",
            object_type="Concrete_StripFooting_16x8in",
            tag="FND-FTG-STRIP",
            material_spec="Concrete_C25",
            storey=s00,
            is_external=True,
            load_bearing=True,
            system_layer="Sys_01_Footings_And_StemWall",
            role="strip_footing",
        )
    if note.startswith("fnd_footing:pier_"):
        return BimTagSpec(
            ifc_class="IfcFooting",
            predefined_type="PAD_FOOTING",
            object_type="Concrete_PierFooting_24x24x8in",
            tag="FND-FTG-PIER",
            material_spec="Concrete_C25",
            storey=s00,
            is_external=False,
            load_bearing=True,
            system_layer="Sys_01_Footings_And_StemWall",
            role="pier_footing",
        )
    if note.startswith("fnd_stem:pier_"):
        return BimTagSpec(
            ifc_class="IfcColumn",
            predefined_type="PILASTER",
            object_type="Concrete_PierPedestal_8x8in",
            tag="FND-COL-PIER",
            material_spec="Concrete_C25",
            storey=s00,
            is_external=False,
            load_bearing=True,
            psets={"Pset_ColumnCommon": {"LoadBearing": True}},
            system_layer="Sys_01_Footings_And_StemWall",
            role="pier_pedestal",
        )
    if note.startswith("fnd_stem:"):
        return BimTagSpec(
            ifc_class="IfcWall",
            predefined_type="SOLIDWALL",
            object_type="Concrete_StemWall_8in",
            tag="FND-WALL-STEM",
            material_spec="Concrete_C25",
            storey=s00,
            is_external=True,
            load_bearing=True,
            psets={"Pset_WallCommon": {"IsExternal": True}},
            system_layer="Sys_01_Footings_And_StemWall",
            role="stem_wall",
        )
    if note.startswith("fnd_stem_xps:"):
        return BimTagSpec(
            ifc_class="IfcWall",
            predefined_type="USERDEFINED",
            object_type="Foam_4x8_1_5in_StemXPS",
            tag="FND-INS-XPS",
            material_spec="XPS_Rigid_250kPa",
            storey=s00,
            is_external=True,
            load_bearing=False,
            psets={"Pset_WallCommon": {"IsExternal": True}},
            system_layer="Sys_09_Outer_Continuous_XPS",
            role="stem_xps",
        )
    if note == "flr_sill_girder:treated_mudsill":
        return BimTagSpec(
            ifc_class="IfcMember",
            predefined_type="PLATE",
            object_type="Lumber_2x6_PT_Mudsill",
            tag="FND-SILL-2X6PT",
            material_spec="DouglasFir_PT_UC4A",
            storey=s00,
            is_external=True,
            load_bearing=True,
            psets={"Pset_MemberCommon": {"IsExternal": True}},
            system_layer="Sys_02_Sills_And_Girder",
            role="treated_mudsill",
        )
    if note == "flr_sill_girder:treated_bearing_pad":
        return BimTagSpec(
            ifc_class="IfcMember",
            predefined_type="PLATE",
            object_type="Lumber_2x6_PT_BearingPad",
            tag="FND-PAD-2X6PT",
            material_spec="DouglasFir_PT_UC4A",
            storey=s00,
            is_external=False,
            load_bearing=True,
            psets={"Pset_MemberCommon": {"IsExternal": False}},
            system_layer="Sys_02_Sills_And_Girder",
            role="treated_bearing_pad",
        )

    # 2. Storey S01: Built-up Central Girder, 2x10 Floor Joist Platform, and 4x8 Subfloor Sheets
    if note == "flr_sill_girder:center_girder_ply":
        return BimTagSpec(
            ifc_class="IfcBeam",
            predefined_type="JOIST",
            object_type="Lumber_2x10_DF_GirderPly",
            tag="FLR-GRD-2X10",
            material_spec="DouglasFir_No2",
            storey=s01,
            is_external=False,
            load_bearing=True,
            system_layer="Sys_02_Sills_And_Girder",
            role="center_girder_ply",
        )
    if note.startswith("flr_joist_platform:"):
        flr_role = note.split(":", 1)[1]
        if flr_role == "rim_joist":
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="PLATE",
                object_type="Lumber_2x10_DF_RimJoist",
                tag="FLR-RIM-2X10",
                material_spec="DouglasFir_No2",
                storey=s01,
                is_external=True,
                load_bearing=True,
                psets={"Pset_MemberCommon": {"IsExternal": True}},
                system_layer="Sys_03_Floor_Joist_Platform",
                role=flr_role,
            )
        if flr_role == "joist_blocking":
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="BRACE",
                object_type="Lumber_2x10_DF_Blocking",
                tag="FLR-BLK-2X10",
                material_spec="DouglasFir_No2",
                storey=s01,
                is_external=False,
                load_bearing=False,
                psets={"Pset_MemberCommon": {"IsExternal": False}},
                system_layer="Sys_03_Floor_Joist_Platform",
                role=flr_role,
            )
        is_ext_j = flr_role == "end_joist"
        return BimTagSpec(
            ifc_class="IfcMember",
            predefined_type="USERDEFINED",
            object_type="Lumber_2x10_DF_FloorJoist",
            tag="FLR-JST-2X10",
            material_spec="DouglasFir_No2",
            storey=s01,
            is_external=is_ext_j,
            load_bearing=True,
            psets={"Pset_MemberCommon": {"IsExternal": is_ext_j}},
            system_layer="Sys_03_Floor_Joist_Platform",
            role=flr_role,
        )
    if note.startswith("flr_subfloor_deck:"):
        return BimTagSpec(
            ifc_class="IfcSlab",
            predefined_type="FLOOR",
            object_type="Sheet_4x8_3_4in_TG_Subfloor",
            tag="FLR-SHT-3Q-TG",
            material_spec="Plywood_TG_19mm",
            storey=s01,
            is_external=False,
            load_bearing=True,
            psets={"Pset_SlabCommon": {"IsExternal": False}},
            system_layer="Sys_04_Subfloor_Deck_4x8",
            role="subfloor_sheet",
        )

    # 3. Storey S03: Ceiling Ties, Birdsmouth Gable Roof Frame, Gable Pentagons, and Sloped Roof
    if note.startswith("roof_frame:"):
        rf_role = note.split(":", 1)[1]
        if rf_role == "ridge_board":
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="PURLIN",
                object_type="Lumber_2x10_DF_Ridge",
                tag="ROOF-RDG-2X10",
                material_spec="DouglasFir_No2",
                storey=s03,
                is_external=False,
                load_bearing=True,
                psets={"Pset_MemberCommon": {"IsExternal": False}},
                system_layer="Sys_07_Ceiling_And_Roof_Frame",
                role=rf_role,
            )
        if rf_role in ("common_rafter", "barge_rafter"):
            is_barge = rf_role == "barge_rafter"
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="RAFTER",
                object_type="Lumber_2x8_DF_Rafter",
                tag="ROOF-RFT-2X8",
                material_spec="DouglasFir_No2",
                storey=s03,
                is_external=is_barge,
                load_bearing=True,
                psets={"Pset_MemberCommon": {"IsExternal": is_barge}},
                system_layer="Sys_07_Ceiling_And_Roof_Frame",
                role=rf_role,
            )
        if rf_role == "ceiling_joist_tie":
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="COLLAR",
                object_type="Lumber_2x6_DF_CeilingTie",
                tag="ROOF-TIE-2X6",
                material_spec="DouglasFir_No2",
                storey=s03,
                is_external=False,
                load_bearing=True,
                psets={"Pset_MemberCommon": {"IsExternal": False}},
                system_layer="Sys_07_Ceiling_And_Roof_Frame",
                role=rf_role,
            )
        if rf_role == "sub_fascia":
            return BimTagSpec(
                ifc_class="IfcMember",
                predefined_type="PLATE",
                object_type="Lumber_2x8_DF_SubFascia",
                tag="ROOF-FSC-2X8",
                material_spec="DouglasFir_No2",
                storey=s03,
                is_external=True,
                load_bearing=False,
                psets={"Pset_MemberCommon": {"IsExternal": True}},
                system_layer="Sys_07_Ceiling_And_Roof_Frame",
                role=rf_role,
            )
        return BimTagSpec(
            ifc_class="IfcMember",
            predefined_type="STUD",
            object_type="Lumber_2x6_DF_GableStud",
            tag="ROOF-GBL-2X6",
            material_spec="DouglasFir_No2",
            storey=s03,
            is_external=True,
            load_bearing=False,
            psets={"Pset_MemberCommon": {"IsExternal": True}},
            system_layer="Sys_07_Ceiling_And_Roof_Frame",
            role=rf_role,
        )

    if note.startswith("outer_roof:"):
        parts = note.split(":")
        sh_slug = parts[1] if len(parts) > 1 else ""
        if "sheathing" in sh_slug:
            return BimTagSpec(
                ifc_class="IfcRoof",
                predefined_type="GABLE_ROOF",
                object_type="Sheet_4x8_7_16in_RoofSheathing",
                tag="ROOF-PLY-7_16",
                material_spec="Plywood_Structural_11mm",
                storey=s03,
                is_external=True,
                load_bearing=True,
                psets={"Pset_RoofCommon": {"IsExternal": True}},
                system_layer="Sys_08_Outer_Sheathing",
                role="roof_sheathing",
            )
        return BimTagSpec(
            ifc_class="IfcRoof",
            predefined_type="GABLE_ROOF",
            object_type="Foam_4x8_1_5in_RoofXPS",
            tag="ROOF-XPS-1_5",
            material_spec="XPS_Rigid_250kPa",
            storey=s03,
            is_external=True,
            load_bearing=False,
            psets={"Pset_RoofCommon": {"IsExternal": True}},
            system_layer="Sys_09_Outer_Continuous_XPS",
            role="roof_xps",
        )

    # 4. Storey S02 (and Gable Pentagons on S03): Outer Wall Shells, Inner Room Shells, Windows
    if note.startswith("outer_shell:"):
        parts = note.split(":")
        sh_slug = parts[1] if len(parts) > 1 else ""
        face_tag = parts[2] if len(parts) > 2 else ""
        target_storey = s03 if face_tag.startswith("gable_") else s02
        if "sheathing" in sh_slug:
            return BimTagSpec(
                ifc_class="IfcWall",
                predefined_type="SHEAR",
                object_type="Sheet_4x8_7_16in_WallSheathing",
                tag="SHL-PLY-WALL",
                material_spec="Plywood_Structural_11mm",
                storey=target_storey,
                is_external=True,
                load_bearing=True,
                psets={"Pset_WallCommon": {"IsExternal": True}},
                system_layer="Sys_08_Outer_Sheathing",
                role="gable_sheathing" if face_tag.startswith("gable_") else "wall_sheathing",
            )
        return BimTagSpec(
            ifc_class="IfcWall",
            predefined_type="USERDEFINED",
            object_type="Foam_4x8_1_5in_WallXPS",
            tag="SHL-XPS-WALL",
            material_spec="XPS_Rigid_250kPa",
            storey=target_storey,
            is_external=True,
            load_bearing=False,
            psets={"Pset_WallCommon": {"IsExternal": True}},
            system_layer="Sys_09_Outer_Continuous_XPS",
            role="gable_xps" if face_tag.startswith("gable_") else "wall_xps",
        )

    if note.startswith("inner_shell:"):
        return BimTagSpec(
            ifc_class="IfcWall",
            predefined_type="USERDEFINED",
            object_type="Sheet_4x8_1_2in_WallSheetrock",
            tag="INT-GYP-WALL",
            material_spec="Gypsum_TypeX_12.7mm",
            storey=s02,
            is_external=False,
            load_bearing=False,
            psets={"Pset_WallCommon": {"IsExternal": False}},
            system_layer="Sys_10_Inner_Room_Wall_Shells",
            role="room_wall_sheetrock",
        )
    if note.startswith("inner_ceiling:"):
        return BimTagSpec(
            ifc_class="IfcSlab",
            predefined_type="USERDEFINED",
            object_type="Sheet_4x8_1_2in_CeilingSheetrock",
            tag="INT-GYP-CEIL",
            material_spec="Gypsum_TypeX_12.7mm",
            storey=s02,
            is_external=False,
            load_bearing=False,
            psets={"Pset_SlabCommon": {"IsExternal": False}},
            system_layer="Sys_11_Inner_Ceiling_Shells",
            role="room_ceiling_sheetrock",
        )
    if note.startswith("opening:"):
        return BimTagSpec(
            ifc_class="IfcWindow",
            predefined_type="WINDOW",
            object_type="Window_Insulated_IGU",
            tag="WIN-IGU",
            material_spec="IGU_DoubleGlazed",
            storey=s02,
            is_external=True,
            load_bearing=False,
            psets={"Pset_WindowCommon": {"IsExternal": True}},
            system_layer="Sys_12_Openings_Glazing",
            role="window_glazing",
        )
    if note.startswith("room_space:"):
        parts = note.split(":")
        r_slug = parts[1] if len(parts) > 1 else ""
        r_num = parts[2] if len(parts) > 2 else "100"
        room_map = {r.slug: r for r in compiled.config.rooms}
        hab = room_map[r_slug].habitable if r_slug in room_map else True
        idt = compiled.config.inner_shell.thickness_m
        sub_t = compiled.config.foundation_floor.subfloor_thick_m
        return BimTagSpec(
            ifc_class="IfcSpace",
            predefined_type="INTERNAL",
            object_type="Space_Habitable_Room" if hab else "Space_Utility_Room",
            tag="",
            material_spec="",
            storey=s02,
            room_number=r_num,
            psets={
                "Pset_SpaceCoveringRequirements": {
                    "FloorCovering": "Plywood_TG_19mm",
                    "FloorCoveringThickness": round(sub_t, 5),
                    "WallCovering": "Gypsum_TypeX_12.7mm",
                    "WallCoveringThickness": round(idt, 5),
                    "CeilingCovering": "Gypsum_TypeX_12.7mm",
                    "CeilingCoveringThickness": round(idt, 5),
                }
            },
            system_layer="Sys_13_BIM_Room_Spaces",
            role="room_space",
        )

    # 5. Storey S02 Wall Framing Sticks ({edge_slug}:{role})
    edge_key, _, w_role = note.partition(":")
    edge = compiled.edges.get(edge_key)
    is_ext = edge.ftype.is_exterior if edge is not None else False
    is_brg = edge.ftype.is_bearing if edge is not None else False
    depth_m = edge.ftype.depth_m if edge is not None else DEPTH_2X4_M
    nom_dim = "2x6" if depth_m > 0.11 else "2x4"
    sys_lyr = "Sys_05_Bearing_Wall_Frame" if is_brg else "Sys_06_NonBearing_Wall_Frame"

    if w_role == "bearing_header":
        hdr_h = abs(op.depth_m)
        hdr_nom = "2x10" if hdr_h >= 0.21 else ("2x8" if hdr_h >= 0.16 else "2x6")
        return BimTagSpec(
            ifc_class="IfcBeam",
            predefined_type="LINTEL",
            object_type=f"Lumber_{hdr_nom}_DF_Header",
            tag=f"FRM-HDR-{hdr_nom.upper()}",
            material_spec="DouglasFir_No2",
            storey=s02,
            is_external=is_ext,
            load_bearing=True,
            system_layer=sys_lyr,
            role=w_role,
        )
    if w_role in ("bottom_plate", "top_plate", "rough_sill", "nonbearing_head_nailer"):
        return BimTagSpec(
            ifc_class="IfcMember",
            predefined_type="PLATE",
            object_type=f"Lumber_{nom_dim}_DF_Plate",
            tag=f"FRM-PLT-{nom_dim.upper()}",
            material_spec="DouglasFir_No2",
            storey=s02,
            is_external=is_ext,
            load_bearing=is_brg,
            psets={"Pset_MemberCommon": {"IsExternal": is_ext}},
            system_layer=sys_lyr,
            role=w_role,
        )
    return BimTagSpec(
        ifc_class="IfcMember",
        predefined_type="STUD",
        object_type=f"Lumber_{nom_dim}_DF_Stud",
        tag=f"FRM-STD-{nom_dim.upper()}",
        material_spec="DouglasFir_No2",
        storey=s02,
        is_external=is_ext,
        load_bearing=is_brg,
        psets={"Pset_MemberCommon": {"IsExternal": is_ext}},
        system_layer=sys_lyr,
        role=w_role or "field_stud",
    )


def _solid_linear_length_m(op: SolidOp) -> float:
    """Compute exact board axis length in metres for linear framing members and beams."""
    us = [p[0] for p in op.sketch.outer]
    vs = [p[1] for p in op.sketch.outer]
    du = max(us) - min(us)
    dv = max(vs) - min(vs)
    dw = abs(op.depth_m)
    if op.sketch.plane.axis == "YZ" and op.grain_axis is not None:
        _, gy, gz = op.grain_axis
        g_norm = math.hypot(gy, gz)
        if g_norm > 0.5 and abs(gy) > 1e-4 and abs(gz) > 1e-4:
            projs = [(u * gy + v * gz) / g_norm for u, v in op.sketch.outer]
            return max(projs) - min(projs)
    return max(du, dv, dw)


def _solid_one_sided_panel_area_m2(op: SolidOp) -> tuple[float, float]:
    """Compute exact 1-sided ``(gross_area_m2, net_area_m2)`` for closed 3D sheet/panel solids."""
    us = [p[0] for p in op.sketch.outer]
    vs = [p[1] for p in op.sketch.outer]
    du = max(us) - min(us)
    dv = max(vs) - min(vs)
    dw = abs(op.depth_m)

    if op.ifc_class == "IfcRoof" and len(op.sketch.outer) >= 4:
        # Sloped roof panel extruded on YZ: top face connects outer[2] -> outer[3]
        p2, p3 = op.sketch.outer[2], op.sketch.outer[3]
        slope_w = math.hypot(p3[0] - p2[0], p3[1] - p2[1])
        area = slope_w * dw
        return area, area

    if op.sketch.plane.axis in ("XZ", "YZ") and dw < 0.12:
        net_a = polygon_area_2d(op.sketch.outer, op.sketch.holes)
        gross_a = polygon_area_2d(op.sketch.outer) if len(op.sketch.outer) == 5 else du * dv
        return max(gross_a, net_a), net_a

    if op.sketch.plane.axis == "XY" and dw < 0.12:
        net_a = polygon_area_2d(op.sketch.outer, op.sketch.holes)
        gross_a = polygon_area_2d(op.sketch.outer)
        return gross_a, net_a

    # Vertically extruded XY box panel (e.g. stem-wall rigid XPS)
    area = max(du, dv) * dw
    return area, area


def summarize_bim_stock_schedule(compiled: CompiledCabinSystem) -> dict[str, object]:
    """Aggregate builder-ready BIM takeoff by stock ``object_type`` SKU and BuildingSMART storey.

    Reports linear metres/feet for dimensional lumber, honest 1-sided ``NetArea`` / ``GrossArea``
    and ``4x8 ft`` sheet equivalents (`2.9729 m²`) for plywood/sheetrock/XPS, cubic metres for
    concrete footings/stems/piers, unit counts for windows, and net floor area + clear volume for
    ``IfcSpace`` rooms.
    """
    storeys = cabin_bim_storeys(compiled.config)
    sku_buckets: dict[str, dict[str, object]] = {}
    storey_counts: dict[str, int] = {s.name: 0 for s in storeys}
    spaces_summary: list[dict[str, object]] = []

    for op in (*compiled.foundation_model.solids, *compiled.room_space_solids):
        btag = classify_bim_tag(op, compiled)
        storey_counts[btag.storey.name] = storey_counts.get(btag.storey.name, 0) + 1
        vol_m3 = polygon_area_2d(op.sketch.outer, op.sketch.holes) * abs(op.depth_m)

        if btag.ifc_class == "IfcSpace":
            flr_m2 = polygon_area_2d(op.sketch.outer, op.sketch.holes)
            spaces_summary.append(
                {
                    "name": op.name,
                    "room_number": btag.room_number,
                    "object_type": btag.object_type,
                    "storey": btag.storey.name,
                    "height_m": round(abs(op.depth_m), 4),
                    "net_floor_area_m2": round(flr_m2, 4),
                    "clear_volume_m3": round(vol_m3, 4),
                }
            )
            continue

        bucket = sku_buckets.get(btag.object_type)
        if bucket is None:
            bucket = {
                "object_type": btag.object_type,
                "ifc_class": btag.ifc_class,
                "predefined_type": btag.predefined_type,
                "material": btag.material_spec,
                "storeys": {btag.storey.name},
                "piece_count": 0,
                "volume_m3": 0.0,
                "linear_m": 0.0,
                "net_area_1sided_m2": 0.0,
                "gross_area_1sided_m2": 0.0,
            }
            sku_buckets[btag.object_type] = bucket
        else:
            bucket["storeys"].add(btag.storey.name)  # type: ignore[union-attr]

        bucket["piece_count"] = int(bucket["piece_count"]) + 1  # type: ignore[arg-type]
        bucket["volume_m3"] = float(bucket["volume_m3"]) + vol_m3  # type: ignore[arg-type]

        if btag.ifc_class in ("IfcMember", "IfcBeam"):
            bucket["linear_m"] = (
                float(bucket["linear_m"]) + _solid_linear_length_m(op)  # type: ignore[arg-type]
            )
        elif btag.object_type.startswith(("Sheet_4x8_", "Foam_4x8_")):
            g_a, n_a = _solid_one_sided_panel_area_m2(op)
            bucket["gross_area_1sided_m2"] = (
                float(bucket["gross_area_1sided_m2"]) + g_a  # type: ignore[arg-type]
            )
            bucket["net_area_1sided_m2"] = (
                float(bucket["net_area_1sided_m2"]) + n_a  # type: ignore[arg-type]
            )

    sku_rows: list[dict[str, object]] = []
    for sku in sorted(sku_buckets):
        raw = sku_buckets[sku]
        lin_m = float(raw["linear_m"])  # type: ignore[arg-type]
        net_a = float(raw["net_area_1sided_m2"])  # type: ignore[arg-type]
        gross_a = float(raw["gross_area_1sided_m2"])  # type: ignore[arg-type]
        vol = float(raw["volume_m3"])  # type: ignore[arg-type]
        storey_set = sorted(raw["storeys"])  # type: ignore[arg-type]
        row: dict[str, object] = {
            "object_type": raw["object_type"],
            "ifc_class": raw["ifc_class"],
            "predefined_type": raw["predefined_type"],
            "material": raw["material"],
            "storey": " + ".join(storey_set),
            "piece_count": raw["piece_count"],
            "volume_m3": round(vol, 4),
        }
        if lin_m > 0.0:
            row["total_linear_m"] = round(lin_m, 3)
            row["total_linear_ft"] = round(lin_m / FOOT_M, 2)
        if net_a > 0.0:
            row["net_area_1sided_m2"] = round(net_a, 3)
            row["gross_area_1sided_m2"] = round(gross_a, 3)
            row["net_4x8_sheets_exact"] = round(net_a / SHEET_4X8_AREA_M2, 2)
            row["order_4x8_sheets_ceil_gross"] = math.ceil(gross_a / SHEET_4X8_AREA_M2 - 1e-6)
        sku_rows.append(row)

    return {
        "storeys": [s.to_dict() for s in storeys],
        "element_counts_by_storey": storey_counts,
        "tagged_physical_elements": len(compiled.foundation_model.solids),
        "tagged_room_spaces": len(compiled.room_space_solids),
        "spaces": spaces_summary,
        "stock_skus": sku_rows,
    }


# ---------------------------------------------------------------------------
# Headless Verification Loop: describe, lint, impact, and Plan-Section SVG
# ---------------------------------------------------------------------------


def _build_circulation_graph(compiled: CompiledCabinSystem) -> dict[str, list[str]]:
    graph: dict[str, set[str]] = {"exterior": set()}
    for room in compiled.config.rooms:
        graph.setdefault(room.slug, set())
    for edge in compiled.edges.values():
        for ap in edge.apertures:
            if ap.kind == "door":
                a, b = ap.connects_rooms
                if a and b:
                    graph.setdefault(a, set()).add(b)
                    graph.setdefault(b, set()).add(a)
    return {k: sorted(v) for k, v in sorted(graph.items())}


def _reachable_from_exterior(graph: dict[str, list[str]]) -> set[str]:
    seen: set[str] = {"exterior"}
    queue = ["exterior"]
    while queue:
        cur = queue.pop(0)
        for nxt in graph.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def describe_cabin_system(compiled: CompiledCabinSystem) -> dict[str, object]:
    """Produce an image-free structural, spatial, and shell summary of a compiled cabin.

    Args:
        compiled: Compiled multi-layer cabin system.

    Returns:
        Structured dictionary reporting base areas, framing stick breakdown, shell continuity,
        net room areas, circulation reachability, and mass/carbon takeoffs.
    """
    role_counts: dict[str, int] = {}
    for m in compiled.members:
        role_counts[m.role] = role_counts.get(m.role, 0) + 1
    floor_role_counts: dict[str, int] = {}
    for fm in compiled.floor_members:
        floor_role_counts[fm.role] = floor_role_counts.get(fm.role, 0) + 1
    roof_role_counts: dict[str, int] = {}
    for rm in compiled.roof_members:
        roof_role_counts[rm.role] = roof_role_counts.get(rm.role, 0) + 1

    circ = _build_circulation_graph(compiled)
    reachable = _reachable_from_exterior(circ)
    base_area = polygon_area_2d(compiled.config.base.perimeter_ccw)
    gross_outer = (
        polygon_area_2d(compiled.outer_shells[-1].outer_loop_ccw)
        if compiled.outer_shells
        else base_area
    )
    net_rooms_sum = sum(r.net_finish_area_m2 for r in compiled.inner_shells)

    return {
        "name": compiled.config.name,
        "title": compiled.config.title,
        "areas_m2": {
            "gross_outer_envelope_m2": round(gross_outer, 4),
            "foundation_chalk_base_m2": round(base_area, 4),
            "net_walkable_rooms_total_m2": round(net_rooms_sum, 4),
        },
        "foundation_and_floor": {
            "foundation_solid_count": len(compiled.foundation_solids),
            "floor_framing_sticks": len(compiled.floor_members),
            "floor_member_counts_by_role": dict(sorted(floor_role_counts.items())),
            "subfloor_sheet_count": len(compiled.subfloor_sheets),
        },
        "ceiling_and_roof": {
            "roof_framing_sticks": len(compiled.roof_members),
            "roof_member_counts_by_role": dict(sorted(roof_role_counts.items())),
            "roof_shell_solid_count": len(compiled.roof_shell_solids),
        },
        "framing_edges": [e.to_dict() for e in compiled.edges.values()],
        "junctions": [j.to_dict() for j in compiled.junctions],
        "member_counts_by_role": dict(sorted(role_counts.items())),
        "total_framing_sticks": len(compiled.members),
        "outer_shells": [s.to_dict() for s in compiled.outer_shells],
        "inner_room_shells": [r.to_dict() for r in compiled.inner_shells],
        "circulation_graph": circ,
        "reachable_spaces": sorted(reachable - {"exterior"}),
        "solids_summary": {
            "solid_count": compiled.metrics.solid_count,
            "watertight_count": compiled.metrics.watertight_count,
            "total_mass_kg": round(compiled.metrics.total_mass_kg, 2),
            "total_embodied_carbon_kgco2": round(compiled.metrics.total_embodied_carbon_kgco2, 2),
        },
        "bim_stock_schedule": summarize_bim_stock_schedule(compiled),
    }


def _edge_has_bearing_support(
    edge: ResolvedFramingEdge,
    supports: tuple[tuple[Vec2, Vec2], ...],
) -> bool:
    """Check whether a bearing wall's reference line lies along a substructure support line."""
    r0, r1 = edge.ref_edge_trimmed
    o0, o1 = edge.opp_edge_trimmed
    for s0, s1 in supports:
        if (
            _point_on_segment(r0, s0, s1, tol=1e-2) and _point_on_segment(r1, s0, s1, tol=1e-2)
        ) or (_point_on_segment(o0, s0, s1, tol=1e-2) and _point_on_segment(o1, s0, s1, tol=1e-2)):
            return True
    return False


def lint_cabin_system(compiled: CompiledCabinSystem) -> tuple[LintFinding, ...]:
    """Audit geometric, structural, envelope, and habitability rules across all cabin layers.

    Args:
        compiled: Compiled multi-layer cabin system.

    Returns:
        Tuple of structured :class:`LintFinding` errors (``E_*``) and warnings (``W_*``).
    """
    findings: list[LintFinding] = []

    # 1. Hermeticity gate (unpaired_edges == 0 on every solid)
    for sm in compiled.metrics.solids:
        if sm.unpaired_edges != 0:
            findings.append(
                LintFinding(
                    code="E_SOLID_NOT_WATERTIGHT",
                    severity="error",
                    system="geometry",
                    target_id=sm.name,
                    message=f"Solid {sm.name!r} has {sm.unpaired_edges} unpaired manifold edges.",
                    fix_hint="Verify closed CCW outer and CW hole loops on host Sketch2D.",
                )
            )

    # 2. Foundation, floor platform, and inner/outer wall plate height parity checks
    ff = compiled.config.foundation_floor
    if not ff.include_treated_sill:
        findings.append(
            LintFinding(
                code="E_UNTREATED_CONCRETE_CONTACT",
                severity="error",
                system="foundation",
                target_id="foundation_sill",
                message=(
                    "Untreated wood floor joists/girder bear directly on concrete "
                    "without treated mudsill."
                ),
                clause="IRC R317.1",
                fix_hint="Install pressure-treated 2x6 mudsills and beam-pocket bearing pads.",
            )
        )

    clear_joist_span = (
        0.5 * compiled.config.base.width_y_m - ff.stem_wall_thick_m
        if ff.include_center_girder
        else compiled.config.base.width_y_m - 2.0 * ff.stem_wall_thick_m
    )
    if clear_joist_span > ff.max_joist_clear_span_m:
        findings.append(
            LintFinding(
                code="E_FLOOR_JOIST_OVERSPAN",
                severity="error",
                system="floor",
                target_id="floor_joist_platform",
                message=(
                    f"Floor joist clear span {clear_joist_span:.2f} m exceeds allowable "
                    f"{ff.max_joist_clear_span_m:.2f} m without an intermediate girder."
                ),
                clause="IRC R502.3",
                fix_hint="Enable central dropped built-up girder on interior concrete piers.",
            )
        )

    if not ff.include_parallel_partition_joist:
        for slug, edge in compiled.edges.items():
            if not edge.ftype.is_exterior and abs(edge.tangent[1]) > 0.99:
                findings.append(
                    LintFinding(
                        code="E_PARALLEL_PARTITION_UNSUPPORTED",
                        severity="error",
                        system="floor",
                        target_id=slug,
                        message=(
                            f"Interior partition {slug!r} runs parallel to floor joists without "
                            "dedicated sister/backing joist support beneath subfloor."
                        ),
                        clause="IRC R502.4",
                        fix_hint=(
                            "Add parallel-partition backing joist under unsupported plate edge."
                        ),
                    )
                )

    wall_h = compiled.config.base.wall_height_m
    for slug, edge in compiled.edges.items():
        top_z = wall_h - edge.ftype.head_deflection_gap_m
        if abs(top_z - wall_h) > 1e-4 or edge.ftype.top_plate_count < 2:
            findings.append(
                LintFinding(
                    code="W_PLATE_HEIGHT_MISMATCH",
                    severity="warning",
                    system="structure",
                    target_id=slug,
                    message=(
                        f"Framing edge {slug!r} top plate does not match outer framing height "
                        "or lacks an interlocking double top plate."
                    ),
                    clause="IRC R602.3.2",
                    fix_hint="Match inner and outer plate height with lapped double top plates.",
                )
            )

    # 3. Bearing vs. non-bearing load path, header sizing, and 4 ft sheathing module checks
    supports = compiled.config.base.bearing_supports
    for slug, edge in compiled.edges.items():
        if edge.ftype.is_bearing and not _edge_has_bearing_support(edge, supports):
            findings.append(
                LintFinding(
                    code="E_UNSUPPORTED_BEARING_WALL",
                    severity="error",
                    system="structure",
                    target_id=slug,
                    message=(
                        f"Bearing wall {slug!r} has no continuous footing, stem wall, or "
                        "girder support in 03_Substructure."
                    ),
                    clause="IRC R403.1 / Vertical Load Path",
                    fix_hint=(
                        "Add a foundation grade beam beneath this line or reclassify non-bearing."
                    ),
                )
            )

        for ap in edge.apertures:
            # Corner / junction clearance check
            min_edge_clear = edge.trim_start_m + 2.0 * edge.ftype.member_thick_m
            max_edge_clear = edge.trim_end_m - 2.0 * edge.ftype.member_thick_m
            if ap.rough_u0_m < min_edge_clear or ap.rough_u1_m > max_edge_clear:
                findings.append(
                    LintFinding(
                        code="E_OPENING_CLIPS_CORNER",
                        severity="error",
                        system="structure",
                        target_id=ap.slug,
                        message=(
                            f"Rough opening {ap.slug!r} intrudes into corner/end stud pack "
                            f"on {slug!r}."
                        ),
                        fix_hint=(
                            "Shift opening away from wall end to preserve king/jack/corner studs."
                        ),
                    )
                )

            if edge.ftype.is_bearing and ap.header_depth_m + 1e-6 < ap.required_header_depth_m:
                findings.append(
                    LintFinding(
                        code="E_BEARING_HEADER_UNDERSIZED",
                        severity="error",
                        system="structure",
                        target_id=ap.slug,
                        message=(
                            f"Bearing opening {ap.slug!r} header depth "
                            f"{ap.header_depth_m * 1000:.1f} mm "
                            f"is below required {ap.required_header_depth_m * 1000:.1f} mm."
                        ),
                        clause="IRC R602.7",
                        fix_hint="Upsize bearing header depth or narrow clear opening span.",
                    )
                )

            if not edge.ftype.is_bearing and ap.header_depth_m > edge.ftype.member_thick_m + 1e-4:
                findings.append(
                    LintFinding(
                        code="W_NONBEARING_OVERFRAMED",
                        severity="warning",
                        system="structure",
                        target_id=ap.slug,
                        message=(
                            f"Opening {ap.slug!r} on non-bearing wall {slug!r} uses a deep header "
                            "where a flat single head nailer suffices."
                        ),
                        clause="Advanced Framing / OVE",
                        fix_hint=(
                            "Replace deep header with a flat nailer to save lumber and insulation."
                        ),
                    )
                )

            # Check 16 in. stud / 4 ft sheathing module alignment for exterior windows
            if edge.ftype.is_exterior and ap.kind == "window":
                rem = ap.finish_u0_m % edge.ftype.stud_spacing_m
                dist_to_module = min(rem, edge.ftype.stud_spacing_m - rem)
                if dist_to_module > 0.040:
                    findings.append(
                        LintFinding(
                            code="W_OFF_STUD_MODULE",
                            severity="warning",
                            system="structure",
                            target_id=ap.slug,
                            message=(
                                f"Exterior window {ap.slug!r} start is "
                                f"{dist_to_module * 1000:.0f} mm "
                                "off the 16 in. layout grid, interrupting sheet/stud rhythm."
                            ),
                            clause="4x8 Sheathing & OVE Module",
                            fix_hint="Snap window offset near a 16 in. (406.4 mm) stud station.",
                        )
                    )

    # 3. Continuous outer air/thermal shell check
    for sh in compiled.outer_shells:
        if sh.spec.continuous_air_thermal and sh.ring_plan_area_m2 <= 1e-6:
            findings.append(
                LintFinding(
                    code="E_OUTER_SHELL_DISCONTINUOUS",
                    severity="error",
                    system="envelope",
                    target_id=sh.spec.slug,
                    message=(
                        f"Outer shell {sh.spec.slug!r} failed continuous perimeter ring closure."
                    ),
                    clause="IECC R402.4",
                )
            )

    # 4. Circulation reachability & IRC R303 habitable daylight check
    circ = _build_circulation_graph(compiled)
    reachable = _reachable_from_exterior(circ)
    for r_shell in compiled.inner_shells:
        r_slug = r_shell.room.slug
        if r_slug not in reachable:
            findings.append(
                LintFinding(
                    code="E_UNREACHABLE_ROOM",
                    severity="error",
                    system="circulation",
                    target_id=r_slug,
                    message=f"Room {r_slug!r} has no connected door path from the exterior.",
                    clause="IRC R311",
                )
            )
        if r_shell.room.habitable and r_shell.daylight_ratio < 0.08:
            findings.append(
                LintFinding(
                    code="W_DAYLIGHT_RATIO_LOW",
                    severity="warning",
                    system="habitability",
                    target_id=r_slug,
                    message=(
                        f"Habitable room {r_slug!r} glazing ratio {r_shell.daylight_ratio:.1%} "
                        "is below the 8.0% IRC R303.1 natural-light guideline."
                    ),
                    clause="IRC R303.1",
                )
            )

    return tuple(findings)


def impact_cabin_system(
    before: CompiledCabinSystem,
    after: CompiledCabinSystem,
    *,
    locked: tuple[str, ...] = (),
) -> dict[str, object]:
    """Compare two compiled cabin revisions and verify locked edges or shells stayed invariant.

    Args:
        before: Baseline compiled cabin system.
        after: Modified compiled cabin system.
        locked: Edge, outer-shell, or room slugs guaranteed not to shift geometry.

    Returns:
        Structured impact report detailing lock violations, shifted edges, room area deltas,
        stick count deltas, and total mass/carbon deltas.
    """

    def snapshot_signatures(c: CompiledCabinSystem) -> dict[str, object]:
        sigs: dict[str, object] = {}
        for slug, edge in c.edges.items():
            sigs[slug] = (
                tuple((round(x, 6), round(y, 6)) for x, y in edge.footprint_ccw),
                tuple(
                    (ap.slug, round(ap.rough_u0_m, 6), round(ap.rough_u1_m, 6))
                    for ap in edge.apertures
                ),
            )
        for osh in c.outer_shells:
            sigs[osh.spec.slug] = tuple((round(x, 6), round(y, 6)) for x, y in osh.outer_loop_ccw)
        for ish in c.inner_shells:
            sigs[ish.room.slug] = tuple(
                (round(x, 6), round(y, 6)) for x, y in ish.finish_cavity_ccw
            )
        return sigs

    sig_a = snapshot_signatures(before)
    sig_b = snapshot_signatures(after)

    changed_ids = sorted(k for k in set(sig_a) | set(sig_b) if sig_a.get(k) != sig_b.get(k))
    lock_violations = [lid for lid in locked if lid in changed_ids]

    rooms_a = {r.room.slug: r.net_finish_area_m2 for r in before.inner_shells}
    rooms_b = {r.room.slug: r.net_finish_area_m2 for r in after.inner_shells}
    room_deltas = {
        k: round(rooms_b.get(k, 0.0) - rooms_a.get(k, 0.0), 4)
        for k in sorted(set(rooms_a) | set(rooms_b))
        if abs(rooms_b.get(k, 0.0) - rooms_a.get(k, 0.0)) > 1e-5
    }

    return {
        "ok": len(lock_violations) == 0,
        "locked_ids": list(locked),
        "lock_violations": lock_violations,
        "changed_elements": changed_ids,
        "room_net_area_deltas_m2": room_deltas,
        "framing_stick_delta": len(after.members) - len(before.members),
        "mass_delta_kg": round(after.metrics.total_mass_kg - before.metrics.total_mass_kg, 3),
        "carbon_delta_kgco2": round(
            after.metrics.total_embodied_carbon_kgco2 - before.metrics.total_embodied_carbon_kgco2,
            3,
        ),
    }


def render_cabin_plan_svg(
    compiled: CompiledCabinSystem,
    *,
    cut_z_m: float = 1.20,
) -> str:
    """Render a multi-layer horizontal plan-section SVG cutting through framing and shells.

    Args:
        compiled: Compiled multi-layer cabin system.
        cut_z_m: Horizontal section cut elevation in metres above top of slab.

    Returns:
        Standalone SVG document string visualizing base datums, framing edges, discrete studs,
        continuous outer shells, and per-room inner shells.
    """
    len_x = compiled.config.base.length_x_m
    wid_y = compiled.config.base.width_y_m
    scale = 125.0  # pixels per metre
    pad_x = 125.0
    pad_y = 105.0
    svg_w = int(round(len_x * scale + 2 * pad_x))
    svg_h = int(round(wid_y * scale + 2 * pad_y + 95))

    def sx(x_m: float) -> float:
        return pad_x + x_m * scale

    def sy(y_m: float) -> float:
        return pad_y + (wid_y - y_m) * scale

    def poly_pts(loop: tuple[Vec2, ...]) -> str:
        return " ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in loop)

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
        f'width="{svg_w}" height="{svg_h}" font-family="ui-monospace, SFMono-Regular, monospace">',
        f'<rect width="{svg_w}" height="{svg_h}" fill="#14171c"/>',
        f'<text x="{pad_x:.0f}" y="36" fill="#f2efe9" font-size="18" font-weight="700">'
        f"{compiled.config.title} — Plan Section @ Z = {cut_z_m:.2f} m</text>",
        f'<text x="{pad_x:.0f}" y="58" fill="#9aa4b2" font-size="12">'
        f"Sequential Layers: Base Chalk Grid -&gt; Bearing/Non-Bearing Framing Edges "
        f"-&gt; Continuous Outer Shells -&gt; Per-Room Inner Shells</text>",
    ]

    # 1. Modular 4 ft / 8 ft datum gridlines
    for lbl, gx in compiled.config.base.grid.x_axes:
        px = sx(gx)
        lines.append(
            f'<line x1="{px:.2f}" y1="{sy(-0.35):.2f}" x2="{px:.2f}" y2="{sy(wid_y + 0.35):.2f}" '
            'stroke="#3a4250" stroke-width="1" stroke-dasharray="5,5"/>'
        )
        lines.append(
            f'<text x="{px:.2f}" y="{sy(wid_y + 0.42):.2f}" fill="#8a96a8" '
            f'font-size="11" text-anchor="middle">Grid {lbl} ({gx:.2f}m)</text>'
        )
    for lbl, gy in compiled.config.base.grid.y_axes:
        py = sy(gy)
        lines.append(
            f'<line x1="{sx(-0.35):.2f}" y1="{py:.2f}" x2="{sx(len_x + 0.35):.2f}" y2="{py:.2f}" '
            'stroke="#3a4250" stroke-width="1" stroke-dasharray="5,5"/>'
        )
        lines.append(
            f'<text x="{sx(-0.42):.2f}" y="{py + 4:.2f}" fill="#8a96a8" '
            f'font-size="11" text-anchor="end">Grid {lbl}</text>'
        )

    # 2. Outer Shells (outermost first so layers stack cleanly at cut_z)
    shell_colors = {
        "outer_continuous_xps": ("#2c7da0", "#56cfe1"),
        "outer_structural_sheathing": ("#8f5d38", "#d4a373"),
    }
    for osh in reversed(compiled.outer_shells):
        fill_c, stroke_c = shell_colors.get(osh.spec.slug, ("#4a5568", "#a0aec0"))
        path_d = (
            "M "
            + " L ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in osh.outer_loop_ccw)
            + " Z M "
            + " L ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in reversed(osh.inner_loop_ccw))
            + " Z"
        )
        lines.append(
            f'<path d="{path_d}" fill="{fill_c}" fill-opacity="0.65" fill-rule="evenodd" '
            f'stroke="{stroke_c}" stroke-width="1.1"/>'
        )

    # 3. Framing Zone Footprints (gold tint for bearing, slate tint for non-bearing)
    for edge in compiled.edges.values():
        zone_fill = "#5c3d1e" if edge.ftype.is_bearing else "#2b3340"
        zone_stroke = "#f4a261" if edge.ftype.is_bearing else "#7f8ea3"
        lines.append(
            f'<polygon points="{poly_pts(edge.footprint_ccw)}" fill="{zone_fill}" '
            f'fill-opacity="0.45" stroke="{zone_stroke}" stroke-width="1.1"/>'
        )

    # 4. Per-Room Inner Shells & Room Net Area Callouts
    room_palette = {
        "main_studio": ("#2a9d8f", "#72efdd"),
        "sleeping_nook": ("#9b5de5", "#cdb4db"),
        "bath_entry": ("#e76f51", "#f4a261"),
    }
    for rsh in compiled.inner_shells:
        rf, rs = room_palette.get(rsh.room.slug, ("#48cae4", "#90e0ef"))
        ring_d = (
            "M "
            + " L ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in rsh.framing_cavity_ccw)
            + " Z M "
            + " L ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in reversed(rsh.finish_cavity_ccw))
            + " Z"
        )
        lines.append(
            f'<path d="{ring_d}" fill="{rf}" fill-opacity="0.72" fill-rule="evenodd" '
            f'stroke="{rs}" stroke-width="1.2"/>'
        )
        lines.append(
            f'<polygon points="{poly_pts(rsh.finish_cavity_ccw)}" fill="{rf}" fill-opacity="0.08" '
            'stroke="none"/>'
        )
        cx = 0.5 * (rsh.finish_cavity_ccw[0][0] + rsh.finish_cavity_ccw[2][0])
        cy = 0.5 * (rsh.finish_cavity_ccw[0][1] + rsh.finish_cavity_ccw[2][1])
        lines.append(
            f'<text x="{sx(cx):.2f}" y="{sy(cy) - 8:.2f}" fill="#f2efe9" '
            f'font-size="13" font-weight="700" text-anchor="middle">{rsh.room.label}</text>'
        )
        lines.append(
            f'<text x="{sx(cx):.2f}" y="{sy(cy) + 10:.2f}" fill="{rs}" '
            f'font-size="11" text-anchor="middle">'
            f"Net {rsh.net_finish_area_m2:.2f} m² (Glass {rsh.daylight_ratio:.1%})</text>"
        )

    # 5. Clear Opening Cutouts across Outer + Framing + Inner Shells at cut_z_m
    for edge in compiled.edges.values():
        tx, ty = edge.tangent
        nx, ny = edge.normal
        p0 = edge.spec.p0
        out_ext = compiled.outer_shells[-1].offset_out_m if compiled.outer_shells else 0.0
        in_ext = compiled.config.inner_shell.thickness_m
        for ap in edge.apertures:
            if not (ap.finish_sill_z_m <= cut_z_m <= ap.finish_head_z_m):
                continue
            off_a = -out_ext if edge.ftype.is_exterior else -in_ext
            off_b = edge.ftype.depth_m + in_ext
            q0 = (
                p0[0] + ap.finish_u0_m * tx + off_a * nx,
                p0[1] + ap.finish_u0_m * ty + off_a * ny,
            )
            q1 = (
                p0[0] + ap.finish_u1_m * tx + off_a * nx,
                p0[1] + ap.finish_u1_m * ty + off_a * ny,
            )
            q2 = (
                p0[0] + ap.finish_u1_m * tx + off_b * nx,
                p0[1] + ap.finish_u1_m * ty + off_b * ny,
            )
            q3 = (
                p0[0] + ap.finish_u0_m * tx + off_b * nx,
                p0[1] + ap.finish_u0_m * ty + off_b * ny,
            )
            lines.append(
                f'<polygon points="{poly_pts((q0, q1, q2, q3))}" fill="#14171c" stroke="none"/>'
            )
            if ap.kind == "window":
                g0 = (
                    p0[0] + ap.finish_u0_m * tx + 0.025 * nx,
                    p0[1] + ap.finish_u0_m * ty + 0.025 * ny,
                )
                g1 = (
                    p0[0] + ap.finish_u1_m * tx + 0.025 * nx,
                    p0[1] + ap.finish_u1_m * ty + 0.025 * ny,
                )
                lines.append(
                    f'<line x1="{sx(g0[0]):.2f}" y1="{sy(g0[1]):.2f}" '
                    f'x2="{sx(g1[0]):.2f}" y2="{sy(g1[1]):.2f}" '
                    'stroke="#72efdd" stroke-width="3.2"/>'
                )
            else:
                d0 = (
                    p0[0] + ap.finish_u0_m * tx + 0.02 * nx,
                    p0[1] + ap.finish_u0_m * ty + 0.02 * ny,
                )
                d1 = (
                    p0[0] + ap.finish_u1_m * tx + 0.02 * nx,
                    p0[1] + ap.finish_u1_m * ty + 0.02 * ny,
                )
                lines.append(
                    f'<line x1="{sx(d0[0]):.2f}" y1="{sy(d0[1]):.2f}" '
                    f'x2="{sx(d1[0]):.2f}" y2="{sy(d1[1]):.2f}" '
                    'stroke="#e9c46a" stroke-width="1.5" stroke-dasharray="4,3"/>'
                )

    # 6. Discrete Timber Members intersected by horizontal plane Z = cut_z_m
    for m in compiled.members:
        x0, y0, z0 = m.bbox_min
        x1, y1, z1 = m.bbox_max
        if not (z0 <= cut_z_m <= z1):
            continue
        rx = sx(x0)
        ry = sy(y1)
        rw = max(1.5, (x1 - x0) * scale)
        rh = max(1.5, (y1 - y0) * scale)
        fill = "#e9c46a" if "jack" in m.role or "king" in m.role else "#d4a373"
        if "corner" in m.role or "tee_" in m.role:
            fill = "#f4a261"
        lines.append(
            f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" height="{rh:.2f}" '
            f'fill="{fill}" stroke="#3d2814" stroke-width="0.9"/>'
        )
        lines.append(
            f'<line x1="{rx:.2f}" y1="{ry:.2f}" x2="{rx + rw:.2f}" y2="{ry + rh:.2f}" '
            'stroke="#5c3d1e" stroke-width="0.7"/>'
        )

    # 7. Foundation Chalk Perimeter Reference Highlight (Dashed Red-Gold Chalk Line)
    chalk_pts = poly_pts(compiled.config.base.perimeter_ccw)
    lines.append(
        f'<polygon points="{chalk_pts}" fill="none" stroke="#ff6b6b" '
        'stroke-width="1.5" stroke-dasharray="7,4"/>'
    )

    # 8. Bottom Legend Bar
    ly = svg_h - 56
    legend_items = (
        ("#ff6b6b", "Base Chalk Perimeter (Outer Framing Face)"),
        ("#f4a261", "Bearing 2x6 Edges + Jacks/Headers"),
        ("#7f8ea3", "Non-Bearing 2x6 / 2x4 Edges"),
        ("#2c7da0", "Continuous Outer Shells (Sheathing + XPS)"),
        ("#2a9d8f", "Discrete Per-Room Inner Shells"),
    )
    lx = pad_x
    for idx, (col, text) in enumerate(legend_items):
        row = idx // 3
        col_idx = idx % 3
        ix = lx + col_idx * 315
        iy = ly + row * 22
        lines.append(f'<rect x="{ix:.0f}" y="{iy - 10:.0f}" width="14" height="10" fill="{col}"/>')
        lines.append(
            f'<text x="{ix + 20:.0f}" y="{iy:.0f}" fill="#cbd5e1" font-size="11">{text}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"
