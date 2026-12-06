"""Core domain vocabulary for grounded AI-augmented architectural practice."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

__all__ = [
    "CANONICAL_ACTIVITY_LAYERS",
    "ActivityDomain",
    "ActivityLayerSpec",
    "AssemblySpec",
    "DesignRequirement",
    "ProjectBrief",
    "SiteDatum",
    "ToolchainTarget",
    "TradeDivision",
    "get_activity_layer",
]


class TradeDivision(StrEnum):
    """Standard construction trade divisions aligned with real-world building delivery."""

    SITEWORK = "sitework"
    LANDSCAPE = "landscape"
    CONCRETE = "concrete"
    MASONRY = "masonry"
    METALS = "metals"
    WOOD_PLASTICS = "wood-and-plastics"
    THERMAL_MOISTURE = "thermal-and-moisture"
    OPENINGS = "openings"
    FINISHES = "finishes"
    FURNISHINGS = "furnishings"
    MECHANICAL_HVAC = "mechanical-hvac"
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"


class ActivityDomain(StrEnum):
    """Eight canonical architectural and site-modeling activities bridging Orders to BIM."""

    SURVEY_DATUM = "survey-datum"
    SITE_PLAN = "site-plan"
    LANDSCAPE_TREES = "landscape-trees"
    SUBSTRUCTURE = "substructure"
    STRUCTURE = "structure"
    ENVELOPE_ROOF = "envelope-roof"
    INTERIORS_FURNISHINGS = "interiors-furnishings"
    SERVICES_DOCENT = "services-docent"


class ToolchainTarget(StrEnum):
    """Downstream buildable CAD, BIM, fabrication, and publication targets."""

    INGETRAZO_BIM = "ingetrazo-bim"
    INGETRAZO_EXTENSION = "ingetrazo-extension"
    FREECAD_MAKER = "freecad-maker"
    IFC_EXPORT = "ifc-export"
    WEBGL_MANUAL = "webgl-manual"
    BLENDER_CYCLES = "blender-cycles"
    STUDIO_QHD = "studio-qhd"


@dataclass(frozen=True, slots=True)
class SiteDatum:
    """Georeferenced site working point anchoring 2D sheets, 3D BIM, and GIS layers.

    All internal geometry derived from a :class:`SiteDatum` uses SI metres
    (``+X = Plan East``, ``+Y = Plan North``, ``+Z = Up``).

    Attributes:
        name: Human-readable working point label (e.g. ``"Yachats North WP #1"``).
        lat_deg: Origin latitude in WGS84 decimal degrees.
        lon_deg: Origin longitude in WGS84 decimal degrees.
        utm_zone: UTM zone identifier (e.g. ``"10N"``).
        utm_easting: Origin UTM easting in metres.
        utm_northing: Origin UTM northing in metres.
        elevation_m: Reference datum elevation in metres above sea level (NAVD88).
        north_offset_deg: Clockwise rotation of Plan North from True North in degrees.
    """

    name: str
    lat_deg: float
    lon_deg: float
    utm_zone: str = "10N"
    utm_easting: float = 0.0
    utm_northing: float = 0.0
    elevation_m: float = 0.0
    north_offset_deg: float = 0.0

    def to_dict(self) -> dict[str, object]:
        """Serialize the site datum to a JSON-safe dictionary.

        Returns:
            Dictionary representation of the datum parameters.
        """
        return {
            "name": self.name,
            "lat_deg": self.lat_deg,
            "lon_deg": self.lon_deg,
            "utm_zone": self.utm_zone,
            "utm_easting": self.utm_easting,
            "utm_northing": self.utm_northing,
            "elevation_m": self.elevation_m,
            "north_offset_deg": self.north_offset_deg,
        }


@dataclass(frozen=True, slots=True)
class ActivityLayerSpec:
    """Canonical layer specification mapping an architectural activity to Orders and IngeTrazo.

    Attributes:
        activity: High-level architectural activity domain.
        layer_name: Canonical IngeTrazo ``Capas 2.0`` layer/folder name.
        role: Machine-readable semantic role for generic viewers and exporters.
        clerk_role: Primary Engelbart atelier clerk slug owning this layer.
        yeomans_ranks: Related Yeomans Scale of Permanence layer names.
        brand_6s: Corresponding Stewart Brand 6S shearing layer.
        uniformat: ASTM UniFormat II classification code(s).
        ifc_classes: Primary buildingSMART IFC entity class names.
        trade: Default construction trade division.
        line_weight_mm: Standard architectural sheet cut/projection pen weight (mm).
        cut_hatch: Native IngeTrazo section cut hatch identifier (``core/hatches.py``).
        color_rgb: Display accent color as ``(r, g, b)`` floats in ``0..1``.
        printable: Whether this layer prints on Sheet Composer PDF drawings by default.
    """

    activity: ActivityDomain
    layer_name: str
    role: str
    clerk_role: str
    yeomans_ranks: tuple[str, ...]
    brand_6s: str
    uniformat: str
    ifc_classes: tuple[str, ...]
    trade: TradeDivision
    line_weight_mm: float
    cut_hatch: str
    color_rgb: tuple[float, float, float]
    printable: bool = True

    def to_dict(self) -> dict[str, object]:
        """Serialize the activity layer specification to a JSON-safe dictionary.

        Returns:
            Dictionary containing taxonomy, BIM, and IngeTrazo layer attributes.
        """
        return {
            "activity": self.activity.value,
            "layer_name": self.layer_name,
            "role": self.role,
            "clerk_role": self.clerk_role,
            "yeomans_ranks": list(self.yeomans_ranks),
            "brand_6s": self.brand_6s,
            "uniformat": self.uniformat,
            "ifc_classes": list(self.ifc_classes),
            "trade": self.trade.value,
            "line_weight_mm": self.line_weight_mm,
            "cut_hatch": self.cut_hatch,
            "color_rgb": list(self.color_rgb),
            "printable": self.printable,
        }


CANONICAL_ACTIVITY_LAYERS: tuple[ActivityLayerSpec, ...] = (
    ActivityLayerSpec(
        activity=ActivityDomain.SURVEY_DATUM,
        layer_name="00_Survey_Datum",
        role="guides",
        clerk_role="arch-survey",
        yeomans_ranks=("1. Climate", "2. Landform"),
        brand_6s="Site",
        uniformat="G10 Site Preparation",
        ifc_classes=("IfcSite",),
        trade=TradeDivision.SITEWORK,
        line_weight_mm=0.18,
        cut_hatch="",
        color_rgb=(0.88, 0.72, 0.25),
        printable=False,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.SITE_PLAN,
        layer_name="01_Site_Terrain_Access",
        role="site",
        clerk_role="arch-survey",
        yeomans_ranks=("2. Landform", "3. Water", "4. Access", "7. Subdivisions"),
        brand_6s="Site",
        uniformat="G20-G40 Site Improvements & Utilities",
        ifc_classes=("IfcSite", "IfcGeographicElement", "IfcCivilElement"),
        trade=TradeDivision.SITEWORK,
        line_weight_mm=0.25,
        cut_hatch="earth",
        color_rgb=(0.45, 0.62, 0.36),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.LANDSCAPE_TREES,
        layer_name="02_Landscape_Trees",
        role="trees",
        clerk_role="arch-render",
        yeomans_ranks=("5. Trees & Forests", "8. Soil"),
        brand_6s="Site / Skin",
        uniformat="G2050 Landscaping",
        ifc_classes=("IfcGeographicElement",),
        trade=TradeDivision.LANDSCAPE,
        line_weight_mm=0.18,
        cut_hatch="",
        color_rgb=(0.24, 0.52, 0.28),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.SUBSTRUCTURE,
        layer_name="03_Substructure",
        role="substructure",
        clerk_role="arch-model",
        yeomans_ranks=("6. Buildings",),
        brand_6s="Site / Structure",
        uniformat="A10 Foundations",
        ifc_classes=("IfcFooting", "IfcSlab", "IfcWall"),
        trade=TradeDivision.CONCRETE,
        line_weight_mm=0.50,
        cut_hatch="concrete",
        color_rgb=(0.56, 0.56, 0.54),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.STRUCTURE,
        layer_name="04_Primary_Structure",
        role="structure",
        clerk_role="arch-model",
        yeomans_ranks=("6. Buildings",),
        brand_6s="Structure",
        uniformat="B10 Superstructure",
        ifc_classes=("IfcColumn", "IfcBeam", "IfcMember", "IfcSlab"),
        trade=TradeDivision.WOOD_PLASTICS,
        line_weight_mm=0.50,
        cut_hatch="wood",
        color_rgb=(0.68, 0.52, 0.34),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.ENVELOPE_ROOF,
        layer_name="05_Envelope_And_Roof",
        role="envelope",
        clerk_role="arch-model",
        yeomans_ranks=("6. Buildings",),
        brand_6s="Skin",
        uniformat="B20-B30 Exterior Enclosures",
        ifc_classes=("IfcWall", "IfcRoof", "IfcWindow", "IfcDoor", "IfcShadingDevice"),
        trade=TradeDivision.THERMAL_MOISTURE,
        line_weight_mm=0.35,
        cut_hatch="insulation",
        color_rgb=(0.78, 0.68, 0.56),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.INTERIORS_FURNISHINGS,
        layer_name="06_Interiors_And_Furnishings",
        role="interior",
        clerk_role="arch-model",
        yeomans_ranks=("6. Buildings", "7. Subdivisions"),
        brand_6s="Space Plan / Stuff",
        uniformat="C10-C30 Interiors & E20 Furnishings",
        ifc_classes=("IfcSpace", "IfcStair", "IfcFurnishingElement"),
        trade=TradeDivision.FINISHES,
        line_weight_mm=0.25,
        cut_hatch="wood",
        color_rgb=(0.74, 0.64, 0.48),
        printable=True,
    ),
    ActivityLayerSpec(
        activity=ActivityDomain.SERVICES_DOCENT,
        layer_name="07_Services_And_Analysis",
        role="services",
        clerk_role="arch-code",
        yeomans_ranks=("1. Climate", "3. Water"),
        brand_6s="Services",
        uniformat="D20-D60 Services",
        ifc_classes=("IfcPipeSegment", "IfcDuctSegment", "IfcLightFixture", "IfcSensor"),
        trade=TradeDivision.ELECTRICAL,
        line_weight_mm=0.18,
        cut_hatch="",
        color_rgb=(0.28, 0.62, 0.82),
        printable=True,
    ),
)


def get_activity_layer(activity: ActivityDomain | str) -> ActivityLayerSpec:
    """Return the canonical :class:`ActivityLayerSpec` for an activity domain or slug.

    Args:
        activity: :class:`ActivityDomain` member or matching slug/role string.

    Returns:
        Matching :class:`ActivityLayerSpec`.

    Raises:
        KeyError: If no canonical activity layer matches ``activity``.
    """
    needle = (
        activity.value if isinstance(activity, ActivityDomain) else str(activity).strip().lower()
    )
    for spec in CANONICAL_ACTIVITY_LAYERS:
        if needle in (spec.activity.value, spec.role, spec.layer_name.lower()):
            return spec
    raise KeyError(f"Unknown fabrica activity layer: {activity!r}")


@dataclass(frozen=True, slots=True)
class DesignRequirement:
    """Traceable code, site, or program requirement linked to a project brief.

    Attributes:
        ref_id: Stable Purple-Number-style reference identifier (e.g. ``"1a1"``).
        title: Concise statement of the requirement.
        discipline: Responsible trade or architectural domain.
        verification: Concrete check confirming satisfaction in model or review.
        code_reference: Optional building code or standard citation (e.g. ``"IRC R303"``).
    """

    ref_id: str
    title: str
    discipline: str
    verification: str
    code_reference: str = ""


@dataclass(frozen=True, slots=True)
class AssemblySpec:
    """Buildable architectural assembly tagged for BIM/IFC and quantity takeoff.

    Attributes:
        name: Human-readable assembly identifier.
        ifc_class: Canonical IFC entity class (e.g. ``"IfcWall"``, ``"IfcSlab"``).
        trade: Construction trade division responsible for execution.
        target: Primary modeling or fabrication toolchain target.
        nominal_thickness_mm: Optional nominal section thickness in millimeters.
        material_ref: Reference to a project-native material card or finish spec.
        hermetic_required: Whether the 3D solid must pass an ``unpaired == 0`` manifold gate.
        requirement_refs: Tuple of :attr:`DesignRequirement.ref_id` keys satisfied.
    """

    name: str
    ifc_class: str
    trade: TradeDivision
    target: ToolchainTarget = ToolchainTarget.INGETRAZO_BIM
    nominal_thickness_mm: int | None = None
    material_ref: str = ""
    hermetic_required: bool = True
    requirement_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ProjectBrief:
    """Executable thought structure for a buildable architectural commission.

    Attributes:
        name: Project display title.
        datum_name: Shared 3D survey working point (e.g. ``"WP #1"``).
        jurisdiction: Applicable building code or planning jurisdiction.
        requirements: Traceable program, site, and code requirements.
        assemblies: Buildable BIM/fabrication assemblies comprising the work.
        site_datum: Optional georeferenced :class:`SiteDatum` for site-aware commissions.
    """

    name: str
    datum_name: str
    jurisdiction: str
    requirements: tuple[DesignRequirement, ...] = field(default_factory=tuple)
    assemblies: tuple[AssemblySpec, ...] = field(default_factory=tuple)
    site_datum: SiteDatum | None = None

    def assemblies_by_trade(self) -> dict[TradeDivision, list[AssemblySpec]]:
        """Group project assemblies by construction trade division.

        Returns:
            Mapping from each represented :class:`TradeDivision` to its assemblies.
        """
        grouped: dict[TradeDivision, list[AssemblySpec]] = {}
        for assembly in self.assemblies:
            grouped.setdefault(assembly.trade, []).append(assembly)
        return grouped

    def unreferenced_requirements(self) -> list[DesignRequirement]:
        """Return requirements not yet linked to at least one buildable assembly.

        Returns:
            List of :class:`DesignRequirement` objects lacking assembly coverage.
        """
        covered = {ref for assembly in self.assemblies for ref in assembly.requirement_refs}
        return [req for req in self.requirements if req.ref_id not in covered]

    def summary(self) -> dict[str, object]:
        """Produce a structured machine-readable summary of the commission brief.

        Returns:
            Dictionary containing datum, jurisdiction, counts, and trade coverage.
        """
        by_trade = self.assemblies_by_trade()
        payload: dict[str, object] = {
            "name": self.name,
            "datum": self.datum_name,
            "jurisdiction": self.jurisdiction,
            "requirement_count": len(self.requirements),
            "assembly_count": len(self.assemblies),
            "trades_represented": sorted(trade.value for trade in by_trade),
            "uncovered_requirement_ids": [req.ref_id for req in self.unreferenced_requirements()],
        }
        if self.site_datum is not None:
            payload["site_datum"] = self.site_datum.to_dict()
        return payload
