"""Distilled process patterns and lessons learned from real design & analysis projects."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "LESSONS_LEDGER",
    "ProcessLesson",
    "lessons_for_project",
]


@dataclass(frozen=True, slots=True)
class ProcessLesson:
    """Reusable instrumental lesson captured from a design or analysis project.

    Attributes:
        slug: Short stable identifier for cross-referencing in specs and logs.
        title: Concise imperative summary of the lesson.
        source_project: Origin repository or commission (e.g. ``"phiarchitect/mountangel"``).
        clerk_role: Primary atelier clerk role slug owning this practice.
        process_rule: Actionable standard procedure to adopt in future projects.
        anti_pattern: Fragile habit or failure mode this lesson eliminates.
        vocabulary_terms: Shared terms introduced or sharpened by this lesson.
        verification_gate: Concrete check proving the lesson was applied.
    """

    slug: str
    title: str
    source_project: str
    clerk_role: str
    process_rule: str
    anti_pattern: str
    vocabulary_terms: tuple[str, ...]
    verification_gate: str


LESSONS_LEDGER: tuple[ProcessLesson, ...] = (
    ProcessLesson(
        slug="single-working-point-datum",
        title="Anchor every sheet and 3D assembly to one canonical Working Point datum",
        source_project="phiarchitect/mountangel",
        clerk_role="arch-survey",
        process_rule=(
            "Register survey contours, archival sheets, and parametric builders onto one shared "
            "3D datum (e.g. WP #4) and emit 2D SVG overlay proofs before extruding 3D geometry."
        ),
        anti_pattern=(
            "Tracing individual drawings in isolated local origins and eyeballing alignment "
            "across floors or elevations."
        ),
        vocabulary_terms=("Working Point (Datum)", "Registration Proof", "Regulating Rays"),
        verification_gate="Sub-pixel or survey-tolerance RMS alignment proof over source sheets.",
    ),
    ProcessLesson(
        slug="cut-and-try-overlay-convergence",
        title="Resolve illegible or irregular geometry via multi-pass parametric overlays",
        source_project="phiarchitect/mountangel",
        clerk_role="arch-model",
        process_rule=(
            "When existing dimensions are illegible or irregular, project parametric test "
            "polygons onto rotated local grids across rapid overlay passes until geometry "
            "locks cleanly to source ink, then rebuild the full 3D model from code."
        ),
        anti_pattern=(
            "Guessing hard-coded coordinates once and manually pushing vertices in a GUI."
        ),
        vocabulary_terms=("Cut-and-Try Loop", "Executable Thought Structure"),
        verification_gate="Approved overlay convergence proof prior to 3D extrusion.",
    ),
    ProcessLesson(
        slug="hermeticity-plus-locked-cameras",
        title="Pair topological manifold gates with locked multi-camera visual sweeps",
        source_project="phiarchitect/mountangel",
        clerk_role="arch-render",
        process_rule=(
            "Gate every solid on unpaired == 0 directed manifold edges, then run automated "
            "locked QHD studio cameras, Red Poche section cuts, and heliodon sun studies to "
            "catch spatial bleed-through and coplanar z-fighting."
        ),
        anti_pattern=(
            "Trusting clean script execution or ad-hoc viewport orbiting to catch clashes."
        ),
        vocabulary_terms=("Hermeticity Gate", "Locked Camera Suite", "Red Poche Section"),
        verification_gate="unpaired == 0 manifold check plus full locked-camera visual inspection.",
    ),
    ProcessLesson(
        slug="single-graph-dual-output",
        title="Compile native CAD/BIM and zero-install WebGL explorers from one Python graph",
        source_project="phiarchitect/GOR-9",
        clerk_role="arch-docent",
        process_rule=(
            "Author one modular Python scene builder that emits native IngeTrazo (.igz/.obj), "
            "live MCP viewport reloads, and browser-ready WebGL2 inspection bundles in one pass."
        ),
        anti_pattern=(
            "Maintaining separate manual CAD models and web presentation meshes that drift apart."
        ),
        vocabulary_terms=("Design Manual", "Dual-Output Scene Graph", "Live Bridge Reload"),
        verification_gate="Single-command regeneration producing synced native and web outputs.",
    ),
    ProcessLesson(
        slug="modular-components-and-materials",
        title="Separate reusable hardware components and physical material cards from assemblies",
        source_project="phi-WORKS/maker",
        clerk_role="arch-model",
        process_rule=(
            "Model commercial hardware and custom fixtures as standalone component modules with "
            "project-native .FCMat material cards, importing them into assemblies and computing "
            "parametric mass, center of gravity, and cut lists directly from model parameters."
        ),
        anti_pattern=(
            "Hardcoding RGB display colors, copying geometry inline across projects, or "
            "maintaining static hand-typed bills of materials."
        ),
        vocabulary_terms=("Component Module", "Material Card", "Parametric Takeoff"),
        verification_gate="Zero inline RGB constants; automated mass/CoG and takeoff generation.",
    ),
    ProcessLesson(
        slug="small-parts-90deg-web-nesting",
        title="Favor small tessellating parts and pure 90-deg deep shear webs over hollow cutouts",
        source_project="phiarchitect/fabrica:timber-tectonics-2026",
        clerk_role="arch-model",
        process_rule=(
            "Decompose curved or polyhedral canopies into small tessellating polygons "
            "(equilateral triangles, squares, 36-72-72 pentagonal golden triangles) and "
            "180-190 mm deep straight rectangular shear webs interlocking at pure 90-deg "
            "corners/half-laps to push 4x8 ft CNC nesting past 90% yield with ~100x stiffness."
        ),
        anti_pattern=(
            "Cutting oversized vacuated polygonal rings from flat plywood sheets, wasting "
            "25-45% of stock in awkward voids while relying on thin out-of-plane panels and "
            "bulky custom-angled external spline brackets."
        ),
        vocabulary_terms=(
            "Depth-by-90-deg Shear Web",
            "Zero-Waste Sheet Tessellation",
            "Pentagonal Golden Triangle Tile",
            "Phyllotactic Parastichy Web",
        ),
        verification_gate=(
            ">= 90% CNC 4x8 ft sheet utilization and pure 90-deg 3-axis wood joinery."
        ),
    ),
    ProcessLesson(
        slug="active-bending-geodesic-ribbons",
        title="Unroll geodesic curvature for flatwise active-bent ribbons and rib-formed portals",
        source_project="phiarchitect/fabrica:timber-tectonics-2026",
        clerk_role="arch-model",
        process_rule=(
            "Compute normal curvature k_n (enforcing R_min >= 150*t for cold-bent 1/2 in. ply) "
            "and geodesic curvature k_g(s) along each 3D spiral, unroll the exact 2D boomerang "
            "strip for spoon-to-spoon 4x8 ft CNC nesting, and let crossing structural ribs form "
            "natural pointed entrance arches rather than chopping ribs along an arbitrary cutout."
        ),
        anti_pattern=(
            "Forcing straight strips into non-geodesic spirals (inducing in-plane buckling) or "
            "shearing off dome ribs mid-span around an overlaid doorway silhouette."
        ),
        vocabulary_terms=(
            "Active-Bent Geodesic Ribbon",
            "Rib-Formed Entrance Arch",
            "Flared Tree-Column Canopy",
        ),
        verification_gate=(
            "Analytical R_min >= 150*t check, 2D unrolled nesting sheet proof, and zero chopped "
            "rib ends at the ADA portal threshold."
        ),
    ),
)


def lessons_for_project(source_project: str) -> list[ProcessLesson]:
    """Return all recorded lessons originating from a given project slug or substring.

    Args:
        source_project: Project identifier or substring (case-insensitive).

    Returns:
        List of matching :class:`ProcessLesson` records.
    """
    needle = source_project.strip().lower()
    return [lesson for lesson in LESSONS_LEDGER if needle in lesson.source_project.lower()]
