=========
Changelog
=========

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
