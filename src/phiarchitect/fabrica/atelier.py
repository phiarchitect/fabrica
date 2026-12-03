"""Augmented Architect Workshop roles mapped from Engelbart (1962) to modern tools."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "ATELIER_ROLES",
    "AtelierRole",
    "get_role",
]


@dataclass(frozen=True, slots=True)
class AtelierRole:
    """Specialized clerk role within the Augmented Architect Workshop.

    Attributes:
        slug: Short canonical skill/role identifier (e.g. ``"arch-survey"``).
        title: Human-facing role title.
        engelbart_loci: Purple Number loci in *Augmenting Human Intellect* (1962).
        responsibility: Primary direct-contributive domain owned by this role.
        tools: Concrete PHOTON / phi-WORKS / CAD tools backing the role.
        verification_gate: Objective quality check guarding deliverables.
    """

    slug: str
    title: str
    engelbart_loci: tuple[str, ...]
    responsibility: str
    tools: tuple[str, ...]
    verification_gate: str


ATELIER_ROLES: tuple[AtelierRole, ...] = (
    AtelierRole(
        slug="arch-survey",
        title="Surveyor Clerk",
        engelbart_loci=("1a12", "1a13"),
        responsibility=(
            "Ingest site topography, utility tie points, and archival or existing-condition "
            "drawings onto one canonical 3D working-point datum."
        ),
        tools=("multimodal-vision", "svg-proof-overlay", "ingetrazo"),
        verification_gate="Sub-pixel or survey-tolerance registration proof against datum.",
    ),
    AtelierRole(
        slug="arch-model",
        title="Master Builder Clerk",
        engelbart_loci=("1a14", "1a15", "3b10t"),
        responsibility=(
            "Compile parametric assemblies, structural bays, BIM/IFC tags, and FreeCAD "
            "fabrication hardware from executable Python specifications."
        ),
        tools=("ingetrazo", "phi-works-maker", "freecad", "ifc"),
        verification_gate="Watertight 2-manifold geometry (unpaired == 0) and valid IFC tags.",
    ),
    AtelierRole(
        slug="arch-code",
        title="Codes & Quantities Clerk",
        engelbart_loci=("1a14", "1a17"),
        responsibility=(
            "Audit assemblies against building code constraints, clearances, egress, "
            "trade divisions, and deterministic quantity takeoffs."
        ),
        tools=("ingetrazo-ifc", "quantity-takeoff", "requirement-matrix"),
        verification_gate="Zero uncovered requirements and reconciled material takeoffs.",
    ),
    AtelierRole(
        slug="arch-render",
        title="Lighting & Photography Clerk",
        engelbart_loci=("1a16", "3b10t"),
        responsibility=(
            "Execute heliodon solar/glare studies, stencil-poche section cuts, and locked "
            "multi-camera QHD visual verification suites."
        ),
        tools=("ingetrazo-heliodon", "photon-studio", "qhd-cameras"),
        verification_gate="Visual clash review across locked orthographic, section, and sun views.",
    ),
    AtelierRole(
        slug="arch-docent",
        title="Docent & Manual Clerk",
        engelbart_loci=("1a18", "3b10u"),
        responsibility=(
            "Publish the interactive living Design Manual uniting 3D explorers, specifications, "
            "print sheets, and versioned rationale for clients, builders, and reviewers."
        ),
        tools=("photon-publish", "webgl2-viewer", "photon-studio"),
        verification_gate="Zero-error Sphinx publication and reproducible visual walkthroughs.",
    ),
)


def get_role(slug: str) -> AtelierRole:
    """Look up an :class:`AtelierRole` by its canonical slug.

    Args:
        slug: Role slug such as ``"arch-model"``.

    Returns:
        Matching :class:`AtelierRole` definition.

    Raises:
        KeyError: If no role matches ``slug``.
    """
    for role in ATELIER_ROLES:
        if role.slug == slug:
            return role
    msg = f"Unknown atelier role: {slug!r}"
    raise KeyError(msg)
