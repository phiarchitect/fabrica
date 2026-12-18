# phi ARCHITECT • `fabrica` (`phiarchitect/fabrica`)

**Instrumental Anchor** for grounded AI-augmented architectural practice — capturing repeatable processes, lessons learned, buildable craft vocabulary, and **Engelbart's Augmented Architect Workshop** integrated into today's standard construction trades, building codes, materials, **IngeTrazo** BIM/IFC modeling, and **FreeCAD / `phi-WORKS/maker`** fabrication.

---

## 1. Repository Identity & Twin-Anchor Role

- **Organization**: `phiarchitect` (`phi ARCHITECT`)
- **Package**: `phiarchitect.fabrica` (`src/phiarchitect/fabrica/`)
- **Anchor Role**: **Instrumental Anchor** — distills concrete workflows, verification gates, anti-patterns, and practical terminology from every design and analysis project (`mountangel`, `GOR-9`, `maker`, and new commissions) so our buildable practice compounds over time (Engelbart C-Activity `[3b10u]`).
- **Theoretical Anchor Sibling**: [`phiarchitect/holonica`](file:///home/phi/PROJECTS/phiarchitect/holonica/GEMINI.md) — experimental, speculative living architecture ("bodies living in bodies"), systems theory, and evolving theoretical vocabulary.
- **Scope Boundary**: `fabrica` is deliberately **not** tied to an organic or biomimetic metaphor. It focuses on real-world buildability, standard trade divisions, building codes, deterministic IFC/quantity takeoffs, and conventional craft. Mature ideas proven in `holonica` graduate into `fabrica` once they map cleanly to buildable assemblies and standards.

---

## 2. Key Modules & Paths

- `src/phiarchitect/fabrica/vocabulary.py` — Grounded domain types (`ActivityDomain`, `SiteDatum`, `ActivityLayerSpec`, `CANONICAL_ACTIVITY_LAYERS`, `TradeDivision`, `ToolchainTarget`, `DesignRequirement`, `AssemblySpec`, `ProjectBrief`).
- `src/phiarchitect/fabrica/materials.py` & `blender_materials.py` — Canonical 8-solid architectural material library (`CORE_ARCHITECTURAL_MATERIALS`) plus graduated Pacioli fine-wood species (`FINE_WOOD_MATERIALS`: boxwood, walnut, beech), `WoodGrainRecipe`, `.FCMat` / `.igmat` / shader exporters, and volumetric dual-scale Cycles woodgrain + automatic end-grain shader (`build_pacioli_wood_shader()`).
- `src/phiarchitect/fabrica/foundation.py` — Parametric foundation modeling engine (`DatumGrid`, `DatumPlane`, `ParameterSet`, `Sketch2D`, `SolidOp`, `FoundationModel`) with hole-bridged ear clipping, `unpaired_edges == 0` 2-manifold verification, and aggregated quantity/mass/carbon takeoffs (`compute_foundation_metrics()`).
- `src/phiarchitect/fabrica/systems.py` — Sequential multi-layer building system compiler (`CabinBaseGeometry`, `FramingTypeSpec`, `FramingEdgeSpec`, `HostedOpeningSpec`, `FoundationFloorSpec`, `RoofCeilingSpec`, `ShellLayerSpec`, `RoomCavitySpec`, `BimStoreySpec`, `BimTagSpec`, `compile_cabin_system`, `describe_cabin_system`, `lint_cabin_system`, `impact_cabin_system`, `render_cabin_plan_svg`, `summarize_bim_stock_schedule`) unfolding discrete framing sticks, 3-stud California corners & U-channel tees, continuous outer sheathing/XPS, per-room inner shells, and 1-sided BIM/IFC4.3 takeoffs.
- `src/phiarchitect/fabrica/atelier.py` — Canonical Augmented Architect Workshop roles (`ATELIER_ROLES`: `arch-survey`, `arch-model`, `arch-code`, `arch-render`, `arch-docent`) linked to Engelbart's 1962 *Augmenting Human Intellect* loci (`[1a12]`–`[1a18]`, `[3b10t]`).
- `src/phiarchitect/fabrica/lessons.py` — Queryable instrumental lessons ledger (`LESSONS_LEDGER`, `ProcessLesson`, 27 distilled lessons) capturing durable workflows and terms from real projects.
- `src/phiarchitect/fabrica/botany.py` — Pure-SI-metre Hybrid `C+B+D` Botanical Engine (6 Coastal Oregon & 4 Willamette Valley species, 2× supersampled WebP foliage atlas, pure-NumPy 1 m LiDAR CHM peak detector).
- `src/phiarchitect/fabrica/ingetrazo_kit.py` — Watertight SI-metre IngeTrazo builders (buildings, site boundary ribbons, draped terrain plinths, `Capas 2.0` activity & material scaffolding, Early Inspection Pack generator `attach_inspection_pack` with preset `SectionPlane` cuts and 1-click `SavedView` tabs, instanced `Group.xform` trees, `core.solids` audit gate, and botanical component library generator).
- `src/phiarchitect/fabrica/webscene.py` & `src/phiarchitect/fabrica/assets/site_viewer.html` — Manifest-driven WebGL2 3D Site Planner exporter and standalone interactive viewer.
- `projects/material-sections/` — Cross-engine solid material & section benchmark (`specimens.py`, IngeTrazo `v0.6.5.1` + Render Studio `v0.30.2`, FreeCAD `1.1.3`, WebGL2 Section Explorer with flush screen-space cut line, Blender `5.3.0` Cycles, Tier-1 `materials/` cards, `metrics_report.json`, and `COMPARISON.md`).
- `projects/cabin-systems/` — ``24 x 16 ft`` sequential multi-layer cabin testbed (`build_cabin_systems.py`) emitting headless plan-section SVG, JSON ``describe``/``lint``/``impact`` report, 7-stage IngeTrazo ``.igz`` + ``.glb`` pack, ``cabin_takeoff.json``/``.csv``, and validated ``IFC4`` / ``IFC4X3_ADD2`` exports (``358`` elements across ``4`` storeys).
- `src/phiarchitect/fabrica/app.py` — `fabrica` CLI (`summary`, `roles`, `trades`, `activities`, `species`, `lessons`, `--json`).
- `extensions/` — IngeTrazo API 2 plugins (`fabrica_trees.py`, `fabrica_site.py`, `catalog.json`).
- `library/` — 12 watertight `.igz` personal components (`Trees_Coastal_Oregon/`, `Trees_Willamette/`, `Site_Structures/`).
- `docsrc/` — Sphinx Foundation documentation site, workshop charter (`docsrc/workshop/`), processes & lessons learned (`docsrc/lessons/`), glossary, demos, and project log.
- `demos/demo.py` — Sample hillside studio `ProjectBrief` bridging Engelbart `[1a12]`–`[1a16]` to IngeTrazo BIM and FreeCAD Maker assemblies.

---

## 3. Architectural & Engineering Guardrails

1. **Python 3.13 & Clean Standards**:
   - Every Python module begins with a module docstring followed immediately by `from __future__ import annotations`, built-in generic types, Google-style docstrings, and an explicit `__all__`.
2. **Buildable Craft & Tool Integration**:
   - Keep `fabrica` anchored to real trades, code citations, IFC classes, and reproducible verification gates (`unpaired == 0` 2-manifold solids, heliodon glare checks, deterministic quantity takeoffs).
   - Integrate with [`phi-WORKS/ingetrazo`](file:///home/phi/PROJECTS/phi-WORKS/ingetrazo/README.md) and [`phi-WORKS/maker`](file:///home/phi/PROJECTS/phi-WORKS/maker/GEMINI.md) without modifying upstream tool repos unless explicitly requested.
3. **Strict Write Boundary**:
   - Do not modify `photon-platform/publish`, `photon-platform/clerk`, `phi-WORKS/ingetrazo`, `phi-WORKS/maker`, or sibling `phiarchitect/holonica` unless explicitly requested.

---

## 4. Verification Commands (Offline Sandbox Safe)

```bash
PYTHONPATH=src pytest tests
ruff check src tests demos
publish build --repo /home/phi/PROJECTS/phiarchitect/fabrica --jobs 4 --json
```
