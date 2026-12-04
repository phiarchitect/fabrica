"""Grounded CNC sheet-goods, logistics, and dual-site constraint verifier for ``fabrica``."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "FORD_TRANSIT_2025_MR",
    "LIMA_LIMINAL_SITE",
    "LIMA_PLY_18MM",
    "PHILOMATH_CHAMBERS_SITE",
    "US_PLY_3_4",
    "ConstraintCheck",
    "ConstraintReport",
    "KitDesign",
    "PanelPart",
    "PrefabModule",
    "SheetStock",
    "SiteEnvelope",
    "TransportEnvelope",
    "evaluate_kit_constraints",
]


@dataclass(frozen=True, slots=True)
class SheetStock:
    """Standard planar CNC plywood sheet specification.

    Attributes:
        label: Human-readable stock identifier (e.g. ``"US 23/32 in. Birch/Fir Ply"``).
        width_mm: Sheet short dimension in millimeters (standard 4 ft = 1219.2 mm / 1220 mm).
        length_mm: Sheet long dimension in millimeters (standard 8 ft = 2438.4 mm / 2440 mm).
        thickness_mm: Actual measured caliper thickness driving parametric CNC slot widths.
        density_kg_m3: Nominal structural plywood density in kg/m^3.
        kerf_mm: CNC router bit kerf diameter in millimeters (typical 1/4 in. = 6.35 mm).
    """

    label: str
    width_mm: float
    length_mm: float
    thickness_mm: float
    density_kg_m3: float = 640.0
    kerf_mm: float = 6.35

    @property
    def sheet_area_m2(self) -> float:
        """Gross area of one full plywood sheet in square meters."""
        return (self.width_mm / 1000.0) * (self.length_mm / 1000.0)

    @property
    def sheet_mass_kg(self) -> float:
        """Nominal mass of one uncut plywood sheet in kilograms."""
        return self.sheet_area_m2 * (self.thickness_mm / 1000.0) * self.density_kg_m3


@dataclass(frozen=True, slots=True)
class TransportEnvelope:
    """Vehicle cargo bay and human-handling ergonomic envelope.

    Attributes:
        name: Vehicle description.
        floor_length_mm: Usable flat cargo length in millimeters.
        width_between_wells_mm: Clear width between rear wheel arches in millimeters.
        door_height_mm: Clear rear cargo door opening height in millimeters.
        max_two_person_lift_kg: Ergonomic ceiling for a comfortable two-person manual carry.
    """

    name: str
    floor_length_mm: float
    width_between_wells_mm: float
    door_height_mm: float
    max_two_person_lift_kg: float = 45.0


@dataclass(frozen=True, slots=True)
class SiteEnvelope:
    """Spatial, safety, and code envelope for a target installation site.

    Attributes:
        name: Site display title.
        location: City and country.
        max_height_mm: Maximum permitted vertical elevation in millimeters.
        footprint_min_m2: Lower bound of reference footprint range.
        footprint_max_m2: Upper bound of reference footprint range.
        outdoor: Whether the site is exposed to outdoor wind and weather.
        allows_ground_penetration: Whether anchors may penetrate the floor or paving.
        ada_clear_width_mm: Minimum accessible pathway width (36 in. = 915 mm).
        min_headroom_mm: Minimum walk-through vertical clearance (80 in. = 2032 mm).
    """

    name: str
    location: str
    max_height_mm: float
    footprint_min_m2: float = 15.0
    footprint_max_m2: float = 20.0
    outdoor: bool = False
    allows_ground_penetration: bool = False
    ada_clear_width_mm: float = 915.0
    min_headroom_mm: float = 2032.0


@dataclass(frozen=True, slots=True)
class PanelPart:
    """Single repeating CNC-cut plywood component inside a prefabricated sub-assembly.

    Attributes:
        name: Part name.
        count: Quantity of this part within one module instance.
        bbox_w_mm: Bounding-box width on the CNC sheet in millimeters.
        bbox_l_mm: Bounding-box length on the CNC sheet in millimeters.
        net_area_m2: Cut face area of one part in square meters (excluding vacuated cutout).
        from_offcut: Whether the part is harvested from another part's vacuated interior.
    """

    name: str
    count: int
    bbox_w_mm: float
    bbox_l_mm: float
    net_area_m2: float
    from_offcut: bool = False


@dataclass(frozen=True, slots=True)
class PrefabModule:
    """Shop-assembled sub-module transported by van and lifted by two people on site.

    Attributes:
        name: Module label.
        count: Number of identical module instances in one pavilion installation.
        pack_w_mm: Packed width for van loading in millimeters.
        pack_l_mm: Packed length for van loading in millimeters.
        pack_h_mm: Packed thickness/height for van loading in millimeters.
        parts: Component parts comprising one module instance.
        site_bolts: Number of removable field bolts connecting this module on site.
    """

    name: str
    count: int
    pack_w_mm: float
    pack_l_mm: float
    pack_h_mm: float
    parts: tuple[PanelPart, ...]
    site_bolts: int = 4

    def unit_net_area_m2(self) -> float:
        """Return total net cut plywood area for one module instance in square meters."""
        return sum(part.net_area_m2 * part.count for part in self.parts)

    def unit_mass_kg(self, stock: SheetStock) -> float:
        """Compute physical mass of one prefabricated module for the given sheet stock.

        Args:
            stock: Target :class:`SheetStock` providing thickness and density.

        Returns:
            Module mass in kilograms.
        """
        return self.unit_net_area_m2() * (stock.thickness_mm / 1000.0) * stock.density_kg_m3

    def fits_vehicle(self, vehicle: TransportEnvelope) -> bool:
        """Check whether one packed module fits inside the cargo envelope (flat or edge-on).

        Args:
            vehicle: Target :class:`TransportEnvelope`.

        Returns:
            ``True`` if an orthogonal loading orientation fits inside the cargo bay.
        """
        dims = sorted((self.pack_w_mm, self.pack_l_mm, self.pack_h_mm))
        # Longest dim along cargo floor; middle dim either between wheel wells or vertical door.
        longest = dims[2]
        middle = dims[1]
        shortest = dims[0]
        if longest > vehicle.floor_length_mm:
            return False
        flat_fit = middle <= vehicle.width_between_wells_mm and shortest <= vehicle.door_height_mm
        edge_fit = middle <= vehicle.door_height_mm and shortest <= vehicle.width_between_wells_mm
        return flat_fit or edge_fit


@dataclass(frozen=True, slots=True)
class KitDesign:
    """Complete parametric plywood pavilion kit evaluated against real constraints.

    Attributes:
        slug: Short scheme identifier.
        title: Architectural scheme name.
        polyhedron_family: Underlying geometric solid family.
        dihedral_angles_deg: Distinct edge dihedral angles requiring CNC connectors.
        footprint_m2: Calibrated ground footprint in square meters.
        philomath_height_mm: Installed height inside Philomath City Council Chambers.
        lima_height_mm: Installed height outdoors at LIMINAL in Lima, Peru.
        ada_clear_width_mm: Narrowest intended walk-through opening width in millimeters.
        min_headroom_mm: Clear standing headroom along pedestrian path in millimeters.
        sheet_count_nested: Total 4 x 8 ft sheets consumed after CNC nesting.
        modules: Prefabricated sub-assemblies forming one complete installation.
        reversible_wood_joints: Whether primary intra-module connections are wood-to-wood.
        non_invasive_ballast: Whether stability requires zero floor/pavement penetration.
        parametric_thickness: Whether CNC slots adapt cleanly between US and Lima ply caliper.
    """

    slug: str
    title: str
    polyhedron_family: str
    dihedral_angles_deg: tuple[float, ...]
    footprint_m2: float
    philomath_height_mm: float
    lima_height_mm: float
    ada_clear_width_mm: float
    min_headroom_mm: float
    sheet_count_nested: int
    modules: tuple[PrefabModule, ...]
    reversible_wood_joints: bool = True
    non_invasive_ballast: bool = True
    parametric_thickness: bool = True

    def total_net_area_m2(self) -> float:
        """Total net cut plywood surface area across all module instances."""
        return sum(mod.unit_net_area_m2() * mod.count for mod in self.modules)

    def total_mass_kg(self, stock: SheetStock) -> float:
        """Total assembled pavilion wood mass in kilograms for the given sheet stock."""
        return sum(mod.unit_mass_kg(stock) * mod.count for mod in self.modules)

    def max_module_mass_kg(self, stock: SheetStock) -> float:
        """Heaviest single prefabricated module mass in kilograms."""
        if not self.modules:
            return 0.0
        return max(mod.unit_mass_kg(stock) for mod in self.modules)

    def total_site_bolts(self) -> int:
        """Total number of field-installed removable bolts across the kit."""
        return sum(mod.site_bolts * mod.count for mod in self.modules)

    def nesting_utilization_pct(self, stock: SheetStock) -> float:
        """Percentage of gross nested plywood stock converted into finished parts."""
        gross = self.sheet_count_nested * stock.sheet_area_m2
        if gross <= 0.0:
            return 0.0
        return (self.total_net_area_m2() / gross) * 100.0


@dataclass(frozen=True, slots=True)
class ConstraintCheck:
    """Single pass/fail engineering verification gate."""

    name: str
    passed: bool
    actual: str
    limit: str


@dataclass(frozen=True, slots=True)
class ConstraintReport:
    """Aggregated deterministic evaluation of a kit against brief constraints."""

    kit_slug: str
    kit_title: str
    checks: tuple[ConstraintCheck, ...]
    total_mass_kg: float
    max_module_mass_kg: float
    utilization_pct: float
    total_site_bolts: int

    @property
    def passed_all(self) -> bool:
        """Return ``True`` only when every single engineering gate passes."""
        return all(check.passed for check in self.checks)

    def to_dict(self) -> dict[str, object]:
        """Serialize report into a JSON-ready dictionary."""
        return {
            "kit_slug": self.kit_slug,
            "kit_title": self.kit_title,
            "passed_all": self.passed_all,
            "passed_count": sum(1 for c in self.checks if c.passed),
            "total_checks": len(self.checks),
            "total_mass_kg": round(self.total_mass_kg, 1),
            "max_module_mass_kg": round(self.max_module_mass_kg, 1),
            "utilization_pct": round(self.utilization_pct, 1),
            "total_site_bolts": self.total_site_bolts,
            "checks": [
                {
                    "name": c.name,
                    "passed": c.passed,
                    "actual": c.actual,
                    "limit": c.limit,
                }
                for c in self.checks
            ],
        }


US_PLY_3_4 = SheetStock(
    label="US 23/32 in. (18.25 mm) Structural Plywood",
    width_mm=1219.2,
    length_mm=2438.4,
    thickness_mm=18.25,
    density_kg_m3=640.0,
    kerf_mm=6.35,
)

LIMA_PLY_18MM = SheetStock(
    label="Lima 18.0 mm Phenolic/Birch Plywood",
    width_mm=1220.0,
    length_mm=2440.0,
    thickness_mm=18.0,
    density_kg_m3=660.0,
    kerf_mm=6.0,
)

FORD_TRANSIT_2025_MR = TransportEnvelope(
    name="UO Motor Pool 2025 Ford Transit 148 WB Cargo Van",
    floor_length_mm=3600.0,
    width_between_wells_mm=1364.0,
    door_height_mm=1595.0,
    max_two_person_lift_kg=45.0,
)

PHILOMATH_CHAMBERS_SITE = SiteEnvelope(
    name="Philomath City Council Chambers",
    location="980 Applegate St., Philomath, OR",
    max_height_mm=2743.0,
    footprint_min_m2=15.0,
    footprint_max_m2=20.0,
    outdoor=False,
    allows_ground_penetration=False,
)

LIMA_LIMINAL_SITE = SiteEnvelope(
    name="LIMINAL Campus Crossroads",
    location="Universidad Cientifica del Sur, Lima, Peru",
    max_height_mm=3000.0,
    footprint_min_m2=15.0,
    footprint_max_m2=20.0,
    outdoor=True,
    allows_ground_penetration=False,
)


def evaluate_kit_constraints(
    kit: KitDesign,
    *,
    stock: SheetStock = US_PLY_3_4,
    vehicle: TransportEnvelope = FORD_TRANSIT_2025_MR,
    philomath_site: SiteEnvelope = PHILOMATH_CHAMBERS_SITE,
    lima_site: SiteEnvelope = LIMA_LIMINAL_SITE,
    max_sheets: int = 20,
) -> ConstraintReport:
    """Evaluate a polyhedral plywood kit against every Timber Tectonics 2026 constraint.

    Args:
        kit: Candidate :class:`KitDesign` specification.
        stock: Reference :class:`SheetStock` used for mass and sheet-yield calculations.
        vehicle: Cargo transport and ergonomic lift :class:`TransportEnvelope`.
        philomath_site: Indoor Philomath City Hall site envelope.
        lima_site: Outdoor Lima LIMINAL festival site envelope.
        max_sheets: Hard upper limit on 4 x 8 ft plywood sheets per installation.

    Returns:
        Structured :class:`ConstraintReport` detailing every pass/fail engineering gate.
    """
    max_mod_kg = kit.max_module_mass_kg(stock)
    total_mass = kit.total_mass_kg(stock)
    util = kit.nesting_utilization_pct(stock)
    all_parts_fit_sheet = all(
        min(p.bbox_w_mm, p.bbox_l_mm) <= stock.width_mm
        and max(p.bbox_w_mm, p.bbox_l_mm) <= stock.length_mm
        for mod in kit.modules
        for p in mod.parts
    )
    all_mods_fit_van = all(mod.fits_vehicle(vehicle) for mod in kit.modules)
    thickness_ok = 12.7 <= stock.thickness_mm <= 19.05

    checks = (
        ConstraintCheck(
            name="Sheet budget",
            passed=kit.sheet_count_nested <= max_sheets and all_parts_fit_sheet,
            actual=f"{kit.sheet_count_nested} sheets ({util:.1f}% yield)",
            limit=f"<= {max_sheets} sheets (4x8 ft)",
        ),
        ConstraintCheck(
            name="Plywood thickness & US/Lima caliper",
            passed=thickness_ok and kit.parametric_thickness,
            actual=f"{stock.thickness_mm:.2f} mm (parametric={kit.parametric_thickness})",
            limit="12.70-19.05 mm (1/2-3/4 in.)",
        ),
        ConstraintCheck(
            name="Footprint range",
            passed=philomath_site.footprint_min_m2
            <= kit.footprint_m2
            <= philomath_site.footprint_max_m2,
            actual=f"{kit.footprint_m2:.1f} m2 ({kit.footprint_m2 * 10.7639:.0f} sq ft)",
            limit=f"{philomath_site.footprint_min_m2:.0f}-{philomath_site.footprint_max_m2:.0f} m2",
        ),
        ConstraintCheck(
            name="Philomath height limit",
            passed=kit.philomath_height_mm <= philomath_site.max_height_mm,
            actual=(
                f"{kit.philomath_height_mm / 1000.0:.2f} m "
                f"({kit.philomath_height_mm / 304.8:.2f} ft)"
            ),
            limit=f"<= {philomath_site.max_height_mm / 1000.0:.2f} m (9.00 ft)",
        ),
        ConstraintCheck(
            name="Lima LIMINAL height limit",
            passed=kit.lima_height_mm <= lima_site.max_height_mm,
            actual=f"{kit.lima_height_mm / 1000.0:.2f} m ({kit.lima_height_mm / 304.8:.2f} ft)",
            limit=f"<= {lima_site.max_height_mm / 1000.0:.2f} m (9.84 ft)",
        ),
        ConstraintCheck(
            name="Two-person lift weight",
            passed=max_mod_kg <= vehicle.max_two_person_lift_kg,
            actual=f"max {max_mod_kg:.1f} kg ({max_mod_kg * 2.20462:.0f} lb)",
            limit=f"<= {vehicle.max_two_person_lift_kg:.1f} kg (99 lb)",
        ),
        ConstraintCheck(
            name="2025 Ford Transit pack-out",
            passed=all_mods_fit_van,
            actual="All modules fit" if all_mods_fit_van else "Oversized module",
            limit=f"{vehicle.width_between_wells_mm:.0f} x {vehicle.floor_length_mm:.0f} mm bay",
        ),
        ConstraintCheck(
            name="ADA access & headroom",
            passed=(
                kit.ada_clear_width_mm >= philomath_site.ada_clear_width_mm
                and kit.min_headroom_mm >= philomath_site.min_headroom_mm
            ),
            actual=f"{kit.ada_clear_width_mm:.0f} mm W x {kit.min_headroom_mm:.0f} mm H",
            limit=(
                f">= {philomath_site.ada_clear_width_mm:.0f} mm W x "
                f"{philomath_site.min_headroom_mm:.0f} mm H"
            ),
        ),
        ConstraintCheck(
            name="Reversible wood joinery & non-invasive base",
            passed=kit.reversible_wood_joints and kit.non_invasive_ballast,
            actual=(
                f"wood-to-wood={kit.reversible_wood_joints}, "
                f"{kit.total_site_bolts()} site bolts"
            ),
            limit="Reversible wood-to-wood + zero floor anchors",
        ),
    )
    return ConstraintReport(
        kit_slug=kit.slug,
        kit_title=kit.title,
        checks=checks,
        total_mass_kg=total_mass,
        max_module_mass_kg=max_mod_kg,
        utilization_pct=util,
        total_site_bolts=kit.total_site_bolts(),
    )
