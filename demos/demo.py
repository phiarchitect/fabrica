"""Runnable demonstration of a grounded ``phiarchitect.fabrica`` project brief."""

from __future__ import annotations

import json

from phiarchitect.fabrica import (
    ATELIER_ROLES,
    AssemblySpec,
    DesignRequirement,
    ProjectBrief,
    ToolchainTarget,
    TradeDivision,
)

__all__ = ["build_hillside_studio_brief", "main"]


def build_hillside_studio_brief() -> ProjectBrief:
    """Construct a sample grounded hillside studio brief echoing Engelbart ``[1a12]``.

    Returns:
        A :class:`ProjectBrief` linking code requirements to buildable BIM assemblies.
    """
    requirements = (
        DesignRequirement(
            ref_id="1a12",
            title="Step foundation cleanly into 20% north-facing bluff slope",
            discipline="site-and-structure",
            verification="Survey datum alignment and footing bearing check",
            code_reference="IRC R403",
        ),
        DesignRequirement(
            ref_id="1a14",
            title="Continuous insulated concrete stem wall and slab-on-grade",
            discipline="concrete-and-envelope",
            verification="unpaired == 0 manifold solid and continuous R-20 thermal line",
            code_reference="IECC R402",
        ),
        DesignRequirement(
            ref_id="1a16",
            title="Glare-free north clerestory daylighting with summer exterior shading",
            discipline="openings-and-lighting",
            verification="June 21 heliodon ray check across workplane and roadway",
            code_reference="IRC R303.1",
        ),
    )
    assemblies = (
        AssemblySpec(
            name="Bluff Retaining Stem Wall",
            ifc_class="IfcWall",
            trade=TradeDivision.CONCRETE,
            target=ToolchainTarget.INGETRAZO_BIM,
            nominal_thickness_mm=305,
            material_ref="concrete/cast_in_place_4000psi.FCMat",
            requirement_refs=("1a12", "1a14"),
        ),
        AssemblySpec(
            name="Insulated Studio Slab",
            ifc_class="IfcSlab",
            trade=TradeDivision.CONCRETE,
            target=ToolchainTarget.INGETRAZO_BIM,
            nominal_thickness_mm=152,
            material_ref="concrete/slab_troweled.FCMat",
            requirement_refs=("1a14",),
        ),
        AssemblySpec(
            name="North Clerestory Louver Bracket",
            ifc_class="IfcShadingDevice",
            trade=TradeDivision.METALS,
            target=ToolchainTarget.FREECAD_MAKER,
            nominal_thickness_mm=10,
            material_ref="metals/steel_a36_galv.FCMat",
            requirement_refs=("1a16",),
        ),
    )
    return ProjectBrief(
        name="Hillside Atelier Studio (Seed 01)",
        datum_name="WP #1 (Bench Survey Pin)",
        jurisdiction="Oregon Residential Specialty Code (IRC/IECC)",
        requirements=requirements,
        assemblies=assemblies,
    )


def main() -> None:
    """Print the sample project brief summary and active atelier clerk roster."""
    brief = build_hillside_studio_brief()
    print(json.dumps(brief.summary(), indent=2))
    print("\nAtelier Clerk Staff:")
    for role in ATELIER_ROLES:
        print(f"  - {role.slug}: {role.title}")


if __name__ == "__main__":
    main()
