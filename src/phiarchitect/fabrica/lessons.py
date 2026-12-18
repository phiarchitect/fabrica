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
    ProcessLesson(
        slug="osip-sub20cm-geodetic-datum-lock",
        title=(
            "Cross-check WGS84 origins and DOGAMI building footprints against 20 cm OSIP "
            "aerials and 1 m LiDAR NAVD88 elevations"
        ),
        source_project="phiarchitect/mountangel+phiarchitect/fabrica",
        clerk_role="arch-survey",
        process_rule=(
            "Never trust 4-decimal WGS84 coordinates (up to ~11 m error) or raw statewide "
            "building polygons without visual orthophoto registration: lock the building "
            "origin to 20 cm OSIP aerials in UTM 10N metres, measure systematic DOGAMI-to-OSIP "
            "footprint drift before extruding campus neighbors, and tie vertical Z=0 strictly "
            "to surveyed 1 m bare-earth DTM NAVD88 datum elevations."
        ),
        anti_pattern=(
            "Seating architectural CAD models onto uncalibrated 4-decimal lat/lon points or "
            "blindly trusting statewide GIS footprints without sub-metre aerial registration, "
            "leaving buildings shifted half a bay off sidewalks and hovering over steep slopes."
        ),
        vocabulary_terms=(
            "20 cm OSIP Aerial Calibration",
            "DOGAMI-to-OSIP Footprint Offset",
            "NAVD88 Datum Lock",
            "Survey-True Promontory Registration",
        ),
        verification_gate=(
            "Automated alignment audit confirms <= 0.02 m crest/footing vertical error, "
            "0.000000 m terrain-seam delta, and exact centroid match on 20 cm OSIP aerial."
        ),
    ),
    ProcessLesson(
        slug="seamless-valley-apron-analytical-mist",
        title=(
            "Stitch a C1 radial valley apron with zero-noise analytical Cycles aerial "
            "perspective and close-up procedural turf"
        ),
        source_project="phiarchitect/mountangel+phiarchitect/fabrica",
        clerk_role="arch-render",
        process_rule=(
            "Extend high-resolution 1 m LiDAR terrain seamlessly to an 18 km horizon with an "
            "exponentially spaced radial apron sharing exact boundary vertices, edge RGB "
            "sampling, and Earth curvature drop; render atmospheric distance haze and "
            "height-stratified basin mist analytically via Camera+Transmission ray masks "
            "(synced to Nishita solar elevation with zero volumetric noise), and cross-fade "
            "close-range terrain (< 80 m) from 20 cm orthoimagery into procedural turf."
        ),
        anti_pattern=(
            "Leaving architectural sites floating on abrupt square plinths, driving Cycles "
            "with noisy homogeneous world volumetrics, or letting blurry 20 cm aerial pixels "
            "show directly beneath pedestrian eye-level cameras."
        ),
        vocabulary_terms=(
            "C1 Radial Valley Apron",
            "Analytical Aerial Perspective",
            "Height-Stratified Basin Mist",
            "Distance-Blended Ortho-to-Turf",
        ),
        verification_gate=(
            "0.000000 m perimeter seam delta across all apron boundary vertices and 6-angle "
            "HD Cycles lookdev check proving invisible horizon dissolve from dawn to dusk."
        ),
    ),
    ProcessLesson(
        slug="cycles-exterior-pbr-anti-flicker",
        title=(
            "Eliminate Cycles exterior video flicker via zero-coplanar solids, zero flat-mesh "
            "terminator offset, MIP-faded PBR, and anti-alias sampling"
        ),
        source_project="phiarchitect/mountangel",
        clerk_role="arch-render",
        process_rule=(
            "Eliminate exterior path-traced video shimmer across four coupled layers: "
            "(1) enforce 4-12 mm vertical/lateral offsets between adjacent building wings, "
            "cornices, and belfry lintels so Cycles BVH sees zero coplanar faces "
            "(open == 0, shared_tangent == 0); "
            "(2) zero shadow_terminator_geometry_offset and shadow_terminator_shading_offset "
            "on flat architectural meshes (keeping 0.08 strictly on smooth terrain); "
            "(3) build dedicated camera-distance MIP-attenuated PBR shaders for BOTH hero and "
            "adjacent buildings (running-bond brick, terracotta barrel tiles, honed limestone, "
            "dark Fresnel window glazing, standing-seam metal/slate roofs, mineral gravel, "
            "scored concrete plaza, brushed bronze, vertical timber), binding Blender 5.2 "
            "ShaderNodeMix RGBA sockets explicitly by socket type; and "
            "(4) lock temporal sampling with use_animated_seed=True, adaptive_min_samples >= 16, "
            "adaptive_threshold <= 0.025, and Blackman-Harris 1.65 pixel filtering."
        ),
        anti_pattern=(
            "Applying non-zero shadow terminator offsets to flat architectural triangle soups "
            "(causing random pitch-black frame pops), stacking coplanar boxes on neighbor "
            "buildings, leaving un-MIP'd high-frequency procedural noise on distant facades, "
            "or colliding dark neighbor windows with matte interior steel colors."
        ),
        vocabulary_terms=(
            "Zero-Terminator Flat Mesh Rule",
            "Camera-Distance Procedural MIP",
            "Explicit RGBA Socket Binding",
            "Anti-Flicker Temporal Sampling",
        ),
        verification_gate=(
            "open == 0, shared_tangent == 0 across all adjacent campus buildings plus visual "
            "verification of consecutive motion frames confirming zero polygon pops or shimmer."
        ),
    ),
    ProcessLesson(
        slug="broad-site-director-and-sharded-l4",
        title=(
            "Choreograph outdoor flyovers in a 60 fps WebGL2 PCHIP Director App before "
            "dispatching sharded parallel Colab L4 OptiX renders"
        ),
        source_project="phiarchitect/mountangel+photon-platform/studio",
        clerk_role="arch-docent",
        process_rule=(
            "Embed the exact PCHIP camera spline evaluator, live beat scrubbers, WASD/QE "
            "free-fly, keyframe JSON export, and full 3D GIS/LiDAR + tree context inside a "
            "60 fps browser Director App; programmatically audit every interpolated 30 fps "
            "frame against all tree crowns (0 collisions, >= 2 m clearance) before packing "
            "the self-contained ~25 MB scene bundle to Google Drive and running parallel "
            "frame-sharded Colab L4 OptiX workers with 25-frame Drive checkpoints."
        ),
        anti_pattern=(
            "Guessing exterior drone camera coordinates blindly in Python scripts, clipping "
            "conifer crowns mid-flight during expensive GPU renders, or running 1,200-frame "
            "QHD sequences serially on a single uncheckpointed notebook runtime."
        ),
        vocabulary_terms=(
            "60 fps WebGL2 PCHIP Director App",
            "Spline-to-Canopy Collision Audit",
            "Sharded Parallel OptiX Lanes",
            "25-Frame Drive Checkpointing",
        ),
        verification_gate=(
            "0 JS console errors in Director App, 0 tree-crown collisions across all 30 fps "
            "frames, and resumable Drive-checkpointed sharded L4 notebook verified end-to-end."
        ),
    ),
    ProcessLesson(
        slug="git-snapshot-archaeology",
        title=(
            "Commit deterministic locked-camera QHD snapshots on every architectural milestone "
            "and mine full git trees to build synchronized multi-view evolution time-lapses"
        ),
        source_project="phiarchitect/mountangel+phi-WORKS/maker+geometor",
        clerk_role="arch-docent",
        process_rule=(
            "Maintain deterministic named camera presets (`studio_01..20`, `photo_match_01..08`) "
            "captured at native 2560x1440 QHD across commits; mine complete git history via "
            "`git ls-tree -r` across all refs (capturing merges skipped by `git log --raw`), "
            "deduplicate blobs by SHA-1, compute edge-correlation similarity between adjacent "
            "revisions to automatically flag camera recalibrations vs pixel-locked evolutions, "
            "and compile synchronized 4-Up matrices, beat-synced QHD reels, and interactive "
            "browser scrubbers with drag-to-wipe real-photograph comparators."
        ),
        anti_pattern=(
            "Overwriting ad-hoc screenshots outside git or sampling only a few release tags via "
            "`git log --raw`, losing dozens of intermediate locked-camera iterations and missing "
            "visual proof of geometry bug catches and horizon calibration milestones."
        ),
        vocabulary_terms=(
            "Git Snapshot Archaeology",
            "Locked-Camera Commit Provenance",
            "Edge-Correlation Reframe Detection",
            "Synchronized 4-Up Git Matrix",
        ),
        verification_gate=(
            "All unique multi-revision blobs extracted via `git ls-tree -r`, adjacent similarity "
            "scored cleanly, QHD evolution MP4 verified (`2560x1440 @ 30 fps`), and interactive "
            "browser scrubber verified with 0 JS console errors and 0 broken WebP frames."
        ),
    ),
    ProcessLesson(
        slug="foundation-geometry-solid-materials",
        title=(
            "Compile solids from parametric datums and 2D sketches bound to single-source "
            "material cards"
        ),
        source_project="phiarchitect/fabrica:material-sections",
        clerk_role="arch-model",
        process_rule=(
            "Author assemblies strictly as `DatumGrid` axes, `ParameterSet` variables, `Sketch2D` "
            "loops (CCW outer + CW holes), and push-pull `SolidOp` steps compiled via an "
            "`unpaired_edges == 0` manifold compiler; bind every solid to a `SolidMaterialSpec` "
            "card emitting `.igmat`, `.FCMat`, and shader contracts so FreeCAD, IngeTrazo, "
            "WebGL2, and Blender operate on one geometric and material source of truth."
        ),
        anti_pattern=(
            "Hand-coding raw triangle vertex buffers without datum provenance or duplicating RGB, "
            "density, hatch, and carbon values inside CAD, viewer, and render scripts."
        ),
        vocabulary_terms=(
            "Foundation Geometry",
            "SolidMaterialSpec Card",
            "Hole-Bridged Ear Clipping",
            "Cross-Engine Volume Reconciliation",
        ),
        verification_gate=(
            "unpaired_edges == 0 across all compiled solids and < 0.05% volume delta across "
            "analytical, IngeTrazo, FreeCAD B-Rep, and Blender bmesh takeoffs."
        ),
    ),
    ProcessLesson(
        slug="screen-space-cut-lines-section-parity",
        title=(
            "Render flush screen-space section cut lines and true solid interior texture across "
            "real-time and path-traced views"
        ),
        source_project="phiarchitect/fabrica:material-sections",
        clerk_role="arch-render",
        process_rule=(
            "Draw architectural section cut outlines as single-pass flush screen-space extruded "
            "ribbons (`bias = 0.0`, subtle clip-space depth nudge under `LEQUAL`) separating a "
            "constant-pixel heavy outer cut envelope (`4.5 px`) from thin interior material seams "
            "(`1.35 px`), pair CPU-analytic WebGL2 caps (live `cm^2` cut area) and IngeTrazo layer "
            "hatches with FreeCAD B-Rep slices and Blender `EXACT` Boolean 3D procedural shaders "
            "whose growth rings orient to per-solid `grain_axis`."
        ),
        anti_pattern=(
            "Using dual-pass overlapping stipple halos with positive 3D normal bias (causing "
            "Z-fighting dashes and zoom parallax) or relying solely on hollow `Is Camera Ray` "
            "backface poché that conceals timber end-grain, concrete aggregate, and CLT plies."
        ),
        vocabulary_terms=(
            "Flush Screen-Space Cut Ribbon",
            "CPU-Analytic Cap Slicer",
            "Anisotropic Grain Axis",
            "Solid-Cut Shader Parity",
        ),
        verification_gate=(
            "Solid non-dashed 4.5 px outer cut silhouette verified at >= 2.5x browser zoom plus "
            "verified end-grain rings and ply orientation in Blender exact Boolean Cycles renders."
        ),
    ),
    ProcessLesson(
        slug="early-ingetrazo-inspection-cloud-cycles",
        title=(
            "Emit early IngeTrazo inspection packs with SavedView tabs before dual-lane cloud "
            "Cycles and 3-tier archival"
        ),
        source_project="phiarchitect/fabrica:material-sections",
        clerk_role="arch-docent",
        process_rule=(
            "Auto-generate an IngeTrazo `v0.6.5.1` Inspection Pack right after Stage 0 "
            "(`00_Foundation` & `01_Materials` `Capas 2.0` layer folders, preset `SectionPlane` "
            "cuts with `fill={'pattern':'layers'}`, and 1-click `SavedView` tabs across Overview, "
            "Sections, and Audits) for early architect review; once approved, dispatch production "
            "Cycles through dual cloud lanes (`render-ops` — Lane A Render Studio `.igz` stills + "
            "Lane B Fabrica 3D solid-cut & QHD sweeps) and enforce strict 3-tier artifact hygiene."
        ),
        anti_pattern=(
            "Dumping raw layerless `.igz` files with manual camera hunting, locking local CPUs on "
            "high-sample Cycles sweeps, or committing multi-megabyte binary renders into Git."
        ),
        vocabulary_terms=(
            "Early Inspection Pack",
            "1-Click SavedView Tab",
            "Dual-Lane Cloud Cycles",
            "Three-Tier Artifact Collection",
        ),
        verification_gate=(
            "Reloaded `.igz` preserves layer_folders, scene_folders, SectionPlanes, and valid "
            "SavedView UID links; cloud runs teardown cleanly and `projects/*/outputs/` stays "
            "git-ignored."
        ),
    ),
    ProcessLesson(
        slug="sequential-systems-dual-framing-edges",
        title=(
            "Model buildings as sequential framing edges, member-level junctions, and continuous "
            "outer vs. discrete room inner shells"
        ),
        source_project="phiarchitect/fabrica:cabin-systems",
        clerk_role="arch-model",
        process_rule=(
            "Anchor exterior structure to the foundation chalk perimeter (core growing inward, "
            "continuous outer sheathing/XPS shells growing outward and lapping the rim joist to "
            "the mudsill); unfold discrete studs, 3-stud insulated California corners, 3-stud "
            "U-channel tees (zero solid blocks), flush interlocking double top plates, and "
            "bearing headers/jacks vs. flat non-bearing head nailers; wrap interior finishes "
            "room-by-room inside derived cavities; and decouple material-neutral Fundamental Plan "
            "Geometry (lines, inward sides, bearing/non-bearing roles, topological abut line IDs, "
            "derived room loops, and 8 in. / 16 in. common modular anchors) from swappable "
            "Structure Kits (2x6 wood frame vs. 8 in. running-bond CMU block)."
        ),
        anti_pattern=(
            "Drawing walls as single-centerline monolithic ribbons, filling corners or T-junctions "
            "with solid blocks, mismatching interior/exterior top-plate heights, or hardcoding "
            "DEPTH_2X6_M into room bounds and butt trims."
        ),
        vocabulary_terms=(
            "Dual Framing Edges",
            "3-Stud U-Channel Tee",
            "Continuous Outer vs. Room Inner Shells",
            "Material-Neutral Plan Geometry",
        ),
        verification_gate=(
            "unpaired_edges == 0 across all 355+ unfolded framing/foundation/roof/shell solids, "
            "flush Z = wall_h interlocking plates, and 0 solid intersection blocks."
        ),
    ),
    ProcessLesson(
        slug="compiler-loop-describe-lint-impact",
        title=(
            "Layer image-free describe, multi-system code linting, and locked blast-radius "
            "impact diffs over foundational geometry"
        ),
        source_project="phiarchitect/fabrica:cabin-systems",
        clerk_role="arch-code",
        process_rule=(
            "Combine foundational chalk/grid datums and semantic opening anchors (grid_label, "
            "stud_station, bay_span_m center, door swing) with a three-stage headless compiler "
            "loop (describe, lint, impact) verifying circulation reachability, net room finish "
            "areas, IRC R303 daylight ratios, vertical bearing load-path continuity down to "
            "footings/girders, floor joist span and parallel-partition backing joists, treated "
            "concrete sill contact, bearing header sizing vs. non-bearing over-framing, 16 in. "
            "stud / 8 in. masonry module alignment, MEP stud/joist bay awareness, and locked "
            "exterior invariance across interior partition shifts."
        ),
        anti_pattern=(
            "Letting LLMs or scripts emit raw floating opening coordinates without modular "
            "anchors, relying on viewport screenshots to check spatial reachability, or "
            "modifying interior layouts without locking the exterior structural/thermal envelope."
        ),
        vocabulary_terms=(
            "Headless Describe-Lint-Impact Loop",
            "Semantic Opening Anchor",
            "Vertical Load-Path Lint",
            "Locked Blast-Radius Diff",
        ),
        verification_gate=(
            "Baseline compiles with 0 lint findings, injected structural/module faults emit "
            "deterministic E_*/W_* codes, and partition shifts pass impact(..., locked=...) with "
            "lock_violations == []."
        ),
    ),
    ProcessLesson(
        slug="one-sided-bim-sheets-and-ifc-spaces",
        title=(
            "Tag closed 3D sheet solids with 1-sided BIM panel classes, stock ObjectType SKUs, "
            "4 storeys, and watertight IfcSpace rooms"
        ),
        source_project="phiarchitect/fabrica:cabin-systems",
        clerk_role="arch-code",
        process_rule=(
            "Avoid tagging closed 6-face 3D sheathing, sheetrock, or rigid-foam solids as "
            "IfcCovering (which sums front + back + thin edges to ~2.02x real sheet area). "
            "Classify vertical wall/gable sheets as IfcWall (SHEAR / USERDEFINED), horizontal "
            "subfloor and ceiling sheetrock lids as IfcSlab (FLOOR / USERDEFINED), and sloped "
            "roof decks as IfcRoof (GABLE_ROOF) with canonical stock SKUs in "
            "delivery.object_type and group.definition, bind every element to explicit "
            "IfcBuildingStorey datums (S00..S03), emit separate watertight IfcSpace room "
            "air-volumes (room_number='101'.., no material/tag), and capture saved views via "
            "export_view so live user cameras are never moved."
        ),
        anti_pattern=(
            "Tagging closed 3D drywall/plywood solids as IfcCovering (doubling sheet orders), "
            "attaching material or tag to IfcSpace entities (failing IFC4/IFC4.3 validation), or "
            "hijacking the live viewport camera with set_camera + screenshot."
        ),
        vocabulary_terms=(
            "One-Sided Panel Takeoff",
            "Stock ObjectType SKU",
            "Watertight IfcSpace Volume",
            "Dual IFC4 / IFC4.3 Export Gate",
        ),
        verification_gate=(
            "IngeTrazo get_takeoff matches exact 1-sided 4x8 sheet areas (12.00 net subfloor "
            "sheets on 24x16 ft) and save_ifc exports 358/358 elements cleanly in IFC4 and "
            "IFC4X3_ADD2."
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
