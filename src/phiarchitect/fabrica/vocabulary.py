"""Core domain vocabulary for grounded AI-augmented architectural practice."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

__all__ = [
    "AssemblySpec",
    "DesignRequirement",
    "ProjectBrief",
    "ToolchainTarget",
    "TradeDivision",
]


class TradeDivision(StrEnum):
    """Standard construction trade divisions aligned with real-world building delivery."""

    SITEWORK = "sitework"
    CONCRETE = "concrete"
    MASONRY = "masonry"
    METALS = "metals"
    WOOD_PLASTICS = "wood-and-plastics"
    THERMAL_MOISTURE = "thermal-and-moisture"
    OPENINGS = "openings"
    FINISHES = "finishes"
    MECHANICAL_HVAC = "mechanical-hvac"
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"


class ToolchainTarget(StrEnum):
    """Downstream buildable CAD, BIM, fabrication, and publication targets."""

    INGETRAZO_BIM = "ingetrazo-bim"
    FREECAD_MAKER = "freecad-maker"
    IFC_EXPORT = "ifc-export"
    WEBGL_MANUAL = "webgl-manual"
    STUDIO_QHD = "studio-qhd"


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
    """

    name: str
    datum_name: str
    jurisdiction: str
    requirements: tuple[DesignRequirement, ...] = field(default_factory=tuple)
    assemblies: tuple[AssemblySpec, ...] = field(default_factory=tuple)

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
        return {
            "name": self.name,
            "datum": self.datum_name,
            "jurisdiction": self.jurisdiction,
            "requirement_count": len(self.requirements),
            "assembly_count": len(self.assemblies),
            "trades_represented": sorted(trade.value for trade in by_trade),
            "uncovered_requirement_ids": [
                req.ref_id for req in self.unreferenced_requirements()
            ],
        }
