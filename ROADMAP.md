# ROADMAP — `phiarchitect/fabrica`

Strategic roadmap for building a grounded, real-world AI-augmented architectural workshop under `phi ARCHITECT`.

---

## Phase 0 — Charter, Vocabulary & Workshop Foundation *(Complete · v0.1.0 -> Current · v0.4.0)*
- [x] Establish twin-venture split: `fabrica` (grounded real-world craft) alongside `holonica` (experimental living architecture).
- [x] Define baseline grounded vocabulary (`TradeDivision`, `ToolchainTarget`, `DesignRequirement`, `AssemblySpec`, `ProjectBrief`).
- [x] Codify the five Augmented Architect Workshop clerk roles (`arch-survey`, `arch-model`, `arch-code`, `arch-render`, `arch-docent`) mapped to Engelbart's 1962 loci (`[1a12]`–`[1a18]`).
- [x] Publish initial Sphinx Foundation documentation site and runnable hillside studio brief demo.

## Phase 1 — Executable Commission Briefs & IngeTrazo BIM Pipeline
- [ ] Define a canonical YAML/JSON project brief schema linking site datum (`WP #1`), code jurisdiction, requirements, and assembly schedules.
- [x] Build clean IngeTrazo Python bridge adapters emitting watertight `IfcWall`, `IfcSlab`, `IfcColumn`, `IfcRoof`, and `IfcFooting`/`IfcCovering` assemblies behind an `unpaired == 0` hermeticity gate (`ingetrazo_kit.py`, `foundation.py`, Early Inspection Pack with `Capas 2.0` folders, preset `SectionPlane` cuts & `SavedView` tabs).
- [x] Integrate `phi-WORKS/maker` FreeCAD `.FCMat` material cards and parametric `App::VarSet` / `Sketcher` / `Part::Extrusion` assemblies (`materials.py`, `projects/material-sections/build_freecad.py`).
- [x] Generate deterministic quantity takeoffs (volume, surface area, mass, embodied carbon, and live cut area) grouped by material and `TradeDivision` (`compute_foundation_metrics`, `reconcile_metrics.py`).
- [x] Build sequential multi-system framing, outer/inner shell, 7-stage IngeTrazo BIM, and honest 1-sided `IFC4` / `IFC4X3_ADD2` stock takeoff compiler (`systems.py`, `projects/cabin-systems/build_cabin_systems.py`).

## Phase 2 — Codes, Solar/Glare & Occupant Analysis (`[1a16]`–`[1a17]`)
- [x] Implement initial multi-system lint checks and locked blast-radius diffing (`lint_cabin_system`, `impact_cabin_system`: load-path, floor span, plate parity, bearing header sizing, `16 in.` stud rhythm, outer thermal shell closure, IRC R303 daylight, and circulation reachability).
- [ ] Decouple material-neutral **Fundamental Plan Geometry** (`PlanLine`, inward sides, bearing/non-bearing roles, topological `abut` line trims, derived room cavities) from swappable **Structure Kits** (`Wood Frame` `2x6`/`2x4` vs. `8 in.` running-bond `CMU Block`).
- [ ] Route **MEP (Mechanical, Electrical, Plumbing)** supply/DWV/duct runs through unfolded stud and `2x10` floor-joist bays with automated IRC R502.8 / R602.6 boring and notching clash linting.
- [ ] Implement expanded code-check rule sets (egress openings, stair geometry, guardrail heights, setback envelopes).
- [ ] Automate locked QHD camera presets, Red Poché section cuts, and solstice/equinox heliodon glare reports.
- [ ] Prototype Engelbart `[1a17]` functional analysis: door-swing conflict checks, circulation clearance envelopes, and peak utility demand summaries.

## Phase 3 — Living Design Manual (`[1a18]`) & Graduation Bridge
- [ ] Wire bidirectional Purple-Numbered links between prose specifications, code citations, Python assembly builders, and interactive WebGL2 scenes.
- [ ] Establish formal graduation criteria and case studies migrating mature compositional techniques from `phiarchitect/holonica` into buildable `fabrica` assemblies.
- [ ] Execute an end-to-end real buildable commission (from survey datum through permit-ready manual and takeoff).
