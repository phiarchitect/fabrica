=========
Changelog
=========

0.4.0 (2026-12-18)
------------------

**added**

- Added sequential multi-layer building systems & BIM takeoff compiler (``phiarchitect.fabrica.systems``) with ``24 x 16 ft`` three-room cabin testbed (``projects/cabin-systems/build_cabin_systems.py``):
  - **Foundational Geometry & Dual Framing Edges** (``CabinBaseGeometry``, ``FramingTypeSpec``, ``FramingEdgeSpec``) with explicit reference/opposite faces, ``through`` vs. ``butt`` trims, 3-stud California corners, 3-stud U-channel intersections (zero solid blocks), flush interlocking double top plates, bearing vs. non-bearing differentiation (headers/jacks vs. flat head nailers), and semantic opening anchors (``grid_label``, ``stud_station``, ``bay_span_m``).
  - **Foundation, Floor Platform & Birdsmouth Gable Roof** (``FoundationFloorSpec``, ``RoofCeilingSpec``) unfolding strip/pier footings, air-gapped girder pockets, stem XPS, treated mudsills, ``3-ply 2x10`` girder, ``16 in. o.c.`` floor joists, parallel-partition backing joist, staggered ``4x8`` subfloor sheets, ceiling ties, rafters, and beveled gable studs (``355 / 355`` watertight solids).
  - **Sequential Outer & Per-Room Inner Shells + Headless Compiler Loop** (``describe_cabin_system``, ``lint_cabin_system``, ``impact_cabin_system``, ``render_cabin_plan_svg``) verifying continuous outer sheathing/XPS lapping the rim joist and discrete per-room inner shells.
  - **Full BIM Stock Tagging & Dual IFC4 / IFC4.3 Export** (``BimStoreySpec``, ``BimTagSpec``, ``classify_bim_tag``, ``summarize_bim_stock_schedule``) mapping ``358`` elements (``355`` physical + ``3`` watertight ``IfcSpace`` room volumes) across 4 storeys with honest 1-sided sheet areas (``IfcWall``/``IfcSlab``/``IfcRoof``) into 7-stage IngeTrazo ``.igz``, ``cabin_takeoff.json``/``.csv``, and validated ``IFC4`` / ``IFC4X3_ADD2`` exports.
- Added Foundation Geometry compiler (``phiarchitect.fabrica.foundation``), 11 single-source architectural & Pacioli fine-wood material cards (``phiarchitect.fabrica.materials``, ``phiarchitect.fabrica.blender_materials``), IngeTrazo ``v0.6.5.1`` Early Inspection Packs (``attach_inspection_pack`` in ``ingetrazo_kit.py``), and the 4-engine ``projects/material-sections/`` benchmark.
- Expanded ``LESSONS_LEDGER`` from 21 to 27 instrumental process lessons across Foundation Geometry, Flush Screen-Space Cut Lines, Early IngeTrazo Inspection Packs, Sequential Framing Edges & Material-Neutral Plan Geometry, Describe/Lint/Impact Compiler Loops, and 1-Sided BIM/IFC4.3 Takeoffs, plus dated logs (``26.351-065400``, ``26.352-091600``) and galleries (``material-sections``, ``wood-materials``, ``cabin-systems``).
- Expanded coastal botany species catalog in ``phiarchitect.fabrica.botany`` with ``western_redcedar`` and ``california_laurel`` (12 total species).

0.3.0 (2026-12-11)
------------------

**added**

- Added Mount Angel Broad-Site survey/GIS pipeline (``projects/mount-angel-site/``) with 20 cm OSIP aerial geodetic calibration, 1 m LiDAR NAVD88 locking, Marion County layer fetchers, and 3D tracing packs.
- Expanded ``LESSONS_LEDGER`` from 16 to 21 instrumental craft lessons (lessons 17–21: ``osip-sub20cm-geodetic-datum-lock``, ``seamless-valley-apron-analytical-mist``, ``cycles-exterior-pbr-anti-flicker``, ``broad-site-director-and-sharded-l4``, ``git-snapshot-archaeology``) with mirrored Sphinx lesson cards.

0.2.1 (2026-12-07)
------------------

**added**

- Expanded ``LESSONS_LEDGER`` from 14 to 16 instrumental process lessons in ``phiarchitect.fabrica.lessons`` with mirrored Sphinx lesson cards:
  - ``remote-gpu-cycles-progressive-waves``: Direct-TCP ephemeral RTX 4090/5090 GPU rendering via ``studio remote``, container NVMe sync, OptiX GPU-only execution, binary-halving 30 fps slot grids, and remote Pod MP4 encoding.
  - ``celestial-sky-split-camera-vs-gi``: Camera/Glossy vs. lifted Diffuse GI World shader split, Polaris-centered sidereal stars, perspective-projected drifting clouds, and 2–3 px OIDN-safe star cores.
- Published dated studio dispatch ``docsrc/log/26.341-165500/index.rst`` documenting the Mount Angel Runpod RTX 4090 QHD production workflow with verified Midnight Stars and Dawn Clouds plates.

0.2.0 (2026-12-06)
------------------

**added**

- Added canonical 8-Activity architectural taxonomy (``ActivityDomain``, ``SiteDatum``, ``ActivityLayerSpec``, ``CANONICAL_ACTIVITY_LAYERS``, ``get_activity_layer``) aligned to ``phiarchitect/orders`` and ``phi-WORKS/orders`` (Yeomans Scale 1–8 and Permaculture Zones 0–5), plus ``TradeDivision.LANDSCAPE``/``FURNISHINGS`` and ``ToolchainTarget.BLENDER_CYCLES``/``INGETRAZO_EXTENSION`` in ``phiarchitect.fabrica.vocabulary``.
- Expanded ``LESSONS_LEDGER`` from 7 to 14 instrumental process lessons distilled from Mount Angel Library (v0.5–v0.11) and IngeTrazo v0.6.4.2+ (``phiarchitect.fabrica.lessons``), closing ``arch-code`` role coverage.
- Added pure-SI-metre Hybrid ``C+B+D`` Botanical Engine (``phiarchitect.fabrica.botany``) with 6 Coastal Oregon and 4 Willamette Valley species profiles, 2× supersampled alpha-dilated 3×2 WebP foliage atlas generation, and pure-NumPy 1 m LiDAR CHM tree-peak detection (``detect_trees_from_chm``).
- Added IngeTrazo BIM/CAD assembly kit (``phiarchitect.fabrica.ingetrazo_kit``) with watertight pitched buildings, site boundary ribbons, draped LiDAR terrain plinths, ``Capas 2.0`` activity layer scaffolding, native ``Group.xform`` + ``group.ext`` tree instancing, ``core.solids`` audit gate, and ``build_personal_component_library()``.
- Added manifest-driven WebGL2 3D Site Planner exporter and standalone interactive viewer (``phiarchitect.fabrica.webscene`` and ``assets/site_viewer.html``) with Mount Angel-aligned orbit/pan controls and 8-activity layer toggles.
- Added two IngeTrazo API 2 extensions (``extensions/fabrica_trees.py``, ``extensions/fabrica_site.py``, ``extensions/catalog.json``) and 10 watertight ``.igz`` botanical components under ``library/``.
- Added ``activities`` and ``species`` subcommands to the ``fabrica`` CLI and 21 new unit tests in ``tests/test_botany_and_activities.py``.

**changed**

- Refactored Sphinx workshop and lessons indexes (``docsrc/workshop/``, ``docsrc/lessons/``) into structured collection cards with dedicated per-role and per-lesson reference pages.
- Added package-data declaration in ``pyproject.toml`` so ``assets/site_viewer.html`` ships cleanly in distributions.

0.1.0 (2026-12-03)
------------------

- Initialized ``phiarchitect/fabrica`` as the grounded AI-augmented architecture sibling to ``phiarchitect/holonica``.
- Added grounded domain vocabulary (``TradeDivision``, ``ToolchainTarget``, ``DesignRequirement``, ``AssemblySpec``, ``ProjectBrief``) in ``phiarchitect.fabrica.vocabulary``.
- Codified the five Augmented Architect Workshop clerk roles mapped to Engelbart (1962) in ``phiarchitect.fabrica.atelier``.
- Added ``fabrica`` CLI (``summary``, ``roles``, ``trades``, ``--json``), runnable hillside studio brief demo, pytest suite, and Sphinx Foundation documentation site.
