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
            "3D datum (or polycentric WP family with explicit Reference North) and emit 2D SVG "
            "overlay proofs before extruding 3D geometry."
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
            "project-native .FCMat/.igmat material cards, importing them into assemblies and "
            "computing parametric mass, center of gravity, and cut lists directly from parameters."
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
    ProcessLesson(
        slug="georeferenced-lidar-site-datum",
        title=(
            "Fuse official taxlots, 1m bare-earth DTM/DSM LiDAR, and orthoimagery onto one datum"
        ),
        source_project="phiarchitect/mountangel",
        clerk_role="arch-survey",
        process_rule=(
            "Project authoritative cadastral taxlot polygons, 1 m bare-earth DTM, highest-hit "
            "DSM (for CHM = DSM - DTM roof and canopy heights), and orthophotos onto one shared "
            "SI-metre UTM local datum with explicit pre-construction ground state before modeling."
        ),
        anti_pattern=(
            "Relying on flat z=0 KML sketches, 30 m global DEMs for small residential lots, or "
            "mixing imperial XY feet with metric Z elevations inside geometry builders."
        ),
        vocabulary_terms=(
            "UTM Local Datum",
            "Canopy Height Model (CHM)",
            "Pre-Construction Bare Terrain",
        ),
        verification_gate=(
            "Sub-metre alignment diagnostic overlay of official parcels, buildings, and LiDAR CHM "
            "over orthophoto."
        ),
    ),
    ProcessLesson(
        slug="field-photo-survey-reconciliation",
        title="Reconcile archival drawings against EXIF camera-station maps and photo-match wipes",
        source_project="phiarchitect/mountangel",
        clerk_role="arch-survey",
        process_rule=(
            "Catalog site photography by architectural zone on a datum-anchored station plan, "
            "then run exact-aspect photo-vs-model wipe/onion-skin checks (or IngeTrazo Camera from "
            "Photo) to catch as-built deviations from permit or archival drawings."
        ),
        anti_pattern=(
            "Assuming archival or permit drawings match as-built field conditions without "
            "calibrated photographic verification."
        ),
        vocabulary_terms=(
            "Camera Station Map",
            "Photo-Match Calibration",
            "As-Built Reconciliation",
        ),
        verification_gate=(
            "Station-referenced photo-vs-model overlay audit signed off before release."
        ),
    ),
    ProcessLesson(
        slug="hybrid-c-b-d-botanical-trees",
        title=(
            "Drive watertight maquettes, GPU sprig cards, and Cycles heroes from one tree manifest"
        ),
        source_project="phiarchitect/mountangel",
        clerk_role="arch-render",
        process_rule=(
            "Author canonical tree species at isotropic aspect ratio R=1, H=HR so scaling never "
            "distorts branches or foliage, and emit three synchronized views from one TreeSpec "
            "manifest: Approach B watertight contour maquettes (CAD/Ghost), Approach C instanced "
            "dilated-atlas sprig cards (WebGL2 dappled shadows), and Approach D Cycles heroes."
        ),
        anti_pattern=(
            "Baking high-poly triangle soup into CAD/WebGL layers or scaling one generic sphere "
            "non-uniformly across varied species heights."
        ),
        vocabulary_terms=(
            "Hybrid C+B+D Trees",
            "Canonical Isotropic Aspect Ratio (HR)",
            "Alpha-Dilated Foliage Atlas",
        ),
        verification_gate=(
            "unpaired == 0 on all Approach B maquettes, <20 KB tree instance layer JSON, and "
            "zero dark mipmap halos on Approach C foliage cards."
        ),
    ),
    ProcessLesson(
        slug="native-component-instancing-and-materials",
        title="Use native IngeTrazo Group.xform instancing, named materials, and USD/GLB export",
        source_project="phiarchitect/mountangel+phi-WORKS/ingetrazo",
        clerk_role="arch-model",
        process_rule=(
            "Represent repeated architectural elements as shared-mesh IngeTrazo components with "
            "Group.xform transforms, named core.materials PBR definitions (.igmat), and "
            "group.ext parametric metadata so .igz, glTF/GLB, USD, WebGL2, and Blender Cycles "
            "share one honest instanced scene graph."
        ),
        anti_pattern=(
            "Monkey-patching custom instance attributes onto meshes, duplicating world geometry "
            "in CAD exports, or reverse-guessing Cycles PBR materials from quantized vertex RGB."
        ),
        vocabulary_terms=(
            "Native Component Instancing",
            "Named PBR Registry",
            "group.ext Metadata",
        ),
        verification_gate=(
            "Zero quantized-RGB material heuristics; instanced counts verified across .igz, GLB, "
            "and WebGL2 manifest."
        ),
    ),
    ProcessLesson(
        slug="cross-layer-structural-isolation",
        title=(
            "Separate primary structure across all levels via explicit BIM tags and activity layers"
        ),
        source_project="phiarchitect/mountangel",
        clerk_role="arch-model",
        process_rule=(
            "Assign every model group to one of the 8 canonical Capas 2.0 activity layers while "
            "tagging primary structural members consistently across floors so structure isolates "
            "cleanly without overloading unrelated site or furniture vertex buckets."
        ),
        anti_pattern=(
            "Hardcoding numeric layer-name prefix checks inside viewers or overloading furniture "
            "and post-construction sitework into a single shader slice."
        ),
        vocabulary_terms=("Activity Layer Role", "Cross-Layer Structural Isolation", "Capas 2.0"),
        verification_gate=(
            "Manifest-driven viewer toggles structure, envelope, terrain, and trees purely by "
            "declared layer role and IFC tag."
        ),
    ),
    ProcessLesson(
        slug="layer0-honest-bim-takeoff",
        title="Enforce IngeTrazo Layer 0, IFC4.3 status tags, and volume-verified BIM takeoffs",
        source_project="phi-WORKS/ingetrazo",
        clerk_role="arch-code",
        process_rule=(
            "Keep loose faces/edges on Layer 0 and assign semantic Capas 2.0 layers, core.bim "
            "IFC4.3 classes, and PEnum_ElementStatus (EXISTING/DEMOLISH/NEW) strictly to closed "
            "container groups so IngeTrazo core.bim_shape and get_takeoff emit authoritative, "
            "volume-verified quantities matching IFC export and Git-diffable JSON .igz files."
        ),
        anti_pattern=(
            "Putting loose geometry on semantic layers, exporting unverified solid volumes, or "
            "hardcoding flat building heights and ad-hoc area estimates outside the BIM graph."
        ),
        vocabulary_terms=(
            "IngeTrazo Layer 0 Rule",
            "Honest BIM Takeoff",
            "Element Status (EXISTING/DEMOLISH/NEW)",
        ),
        verification_gate=(
            "core.solids.solid_report passes unpaired == 0 and core.takeoff.get_takeoff matches "
            "IFC4X3_ADD2 quantities."
        ),
    ),
    ProcessLesson(
        slug="ingetrazo-extensions-over-core-forks",
        title=(
            "Deliver custom studio tools as IngeTrazo Extension API 2 plugins and local libraries"
        ),
        source_project="phi-WORKS/ingetrazo+phiarchitect/fabrica",
        clerk_role="arch-docent",
        process_rule=(
            "Package custom site, botanical, and activity workflows as pure-Python Extension API 2 "
            "(setup(app)) plugins using SnapshotImport undo, group.ext persistence, add_overlay, "
            "add_sheet_annotations, and Git-tracked $INGETRAZO_USER_LIBRARY component trees while "
            "keeping upstream IngeTrazo cleanly upgradeable."
        ),
        anti_pattern=(
            "Forking core CAD internals for domain workflows or rebuilding features already "
            "solved by upstream headless PDF/video export and community catalog extensions."
        ),
        vocabulary_terms=(
            "Extension API 2 (setup(app))",
            "Personal Component Library",
            "Sheet Vector Annotations",
        ),
        verification_gate=(
            "Plugins load cleanly via local Extension Manager source with 1-step undo/redo, "
            "multi-tab safety, and save/reopen persistence."
        ),
    ),
    ProcessLesson(
        slug="remote-gpu-cycles-progressive-waves",
        title=(
            "Offload QHD Cycles sequences to ephemeral Direct-TCP RTX GPUs with "
            "binary-halving waves and remote MP4 encoding"
        ),
        source_project="phiarchitect/mountangel+photon-platform/studio",
        clerk_role="arch-render",
        process_rule=(
            "Connect to ephemeral Runpod RTX 4090/5090 (or Vultr L40S) workers via Direct-TCP "
            "SSH ('SSH over exposed TCP', never the PTY-only ssh.runpod.io proxy), sync minimal "
            "~25 MB scene/script/audio payloads onto local container NVMe (/root/<repo>, avoiding "
            "/workspace FUSE chown/mkstemp errors) using studio remote, run Cycles OptiX GPU-only "
            "(disabling CPU tiles and enabling GPU OIDN), gate lookdev with a 10-second JPG "
            "check, render binary-halving permanent 30 fps slot waves (stride 4 -> 2 -> 1), and "
            "encode the QHD MP4 directly on the Pod CPU in parallel while the next wave renders "
            "so only the compact ~35 MB MP4 crosses WAN."
        ),
        anti_pattern=(
            "Path-tracing multi-hundred-frame QHD films on a 4-core CPU (~5 min/frame), using "
            "Runpod's no-SCP SSH proxy, syncing into FUSE /workspace with rsync -a, pulling "
            "multi-GB raw PNG directories over residential WAN, or issuing dozens of ad-hoc "
            "shell commands that repeatedly interrupt the architect for approval."
        ),
        vocabulary_terms=(
            "Direct-TCP GPU Worker",
            "Binary-Halving Slot Grid",
            "Remote Pod MP4 Encoding",
            "OptiX GPU-Only Execution",
        ),
        verification_gate=(
            "studio remote setup/sync/pull runs unattended with <= 4 s/frame QHD OptiX throughput "
            "and ffprobe-verified 2560x1440 30 fps CFR MP4 delivery."
        ),
    ),
    ProcessLesson(
        slug="celestial-sky-split-camera-vs-gi",
        title=(
            "Split camera/glossy celestial shaders from lifted diffuse GI domes and size "
            "star cores for OIDN survival"
        ),
        source_project="phiarchitect/mountangel",
        clerk_role="arch-render",
        process_rule=(
            "For 24-hour Midnight-to-Midnight architectural sun studies, separate the World "
            "shader via max(Is Camera Ray, Is Glossy Ray): render Polaris-centered Voronoi stars "
            "and perspective-projected wind-advected cirrus wisps strictly on camera/glossy rays "
            "(zero Cycles GI fireflies), size star cores to 2-3 px so OpenImageDenoise preserves "
            "them, and drive the diffuse GI branch with a softly lifted moonlit sapphire dome "
            "plus a soft directional Moon SUN lamp so sleeping interiors stay legible under stars."
        ),
        anti_pattern=(
            "Crushing nocturnal architecture to solid black under tiny 0.02-strength night "
            "domes, injecting high-contrast procedural stars into diffuse GI (causing path-tracer "
            "fireflies), or rendering 1-pixel star pinpoints that OIDN silently erases."
        ),
        vocabulary_terms=(
            "Camera/GI World Split",
            "OIDN-Safe Star Core",
            "Perspective-Projected Cloud Plane",
            "Sidereal Pole Rotation",
        ),
        verification_gate=(
            "10-second 4-frame QHD JPG visual check (00:00, 02:00, 04:30, 22:30) confirms crisp "
            "wheeling stars, drifting moonlit clouds, legible vaulted interior, and zero fireflies."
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
