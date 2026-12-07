:type: log
:date: 26.340-154000
:author: phi ARCHITECT
:categories: architecture, site-planning, ingetrazo, botany
:tags: fabrica, mount-angel, ingetrazo, botany, lidar, webgl2, site-planning
:card_image: _static/mount-angel-site/mount_angel_3d_preview.png
:excerpt: Distilling Mount Angel's Hybrid C+B+D tree engine and 3D model composition into Fabrica v0.2.0 - 8 canonical activities, 14 lessons, Pacific Northwest botany, IngeTrazo API 2 extensions, and a manifest-driven WebGL2 Site Planner.

.. _fabrica-v020-site-botany-ingetrazo:

====================================================================
Fabrica v0.2.0: 8-Activity Site Architecture & Botanical Tree Engine
====================================================================

.. rubric:: Generalizing Mount Angel's 3D Composition into Site-Agnostic Modules for ``phiarchitect/fabrica``

Why Generalize Now
------------------

Studying the `phiarchitect/mountangel <https://github.com/phiarchitect/mountangel>`_ model composition (v0.5-v0.11) alongside upstream `IngeTrazo <https://github.com/ingelibre/ingetrazo>`_ ``v0.6.4.2+`` surfaced reusable primitives that belong in **Fabrica** rather than inside any single commission:

1. **8-Activity Architectural Layer Taxonomy** (``vocabulary.py``) - Aligns ``0_Datum_And_Earthworks`` through ``7_Landscape_And_Botany`` across ``phiarchitect/orders``, ``phi-WORKS/orders`` (Yeomans Scale of Permanence 1-8 and Permaculture Zones 0-5), and IngeTrazo ``Capas 2.0`` layer groups.
2. **14-Lesson Instrumental Ledger** (``lessons.py``) - Expanded ``LESSONS_LEDGER`` from 7 to 14 concrete rules, adding pure-SI-metre modeling discipline, Hybrid ``C+B+D`` tree fidelity, native ``Group.xform`` instancing, LiDAR CHM tree extraction, ``core.solids`` audit gates, and manifest-driven WebGL2 scene exports.
3. **Hybrid ``C+B+D`` Botanical Engine** (``botany.py``) - Pure-SI-metre procedural tree builder covering 6 Coastal Oregon species (``sitka_spruce``, ``western_hemlock``, ``shore_pine``, ``red_alder``, ``pacific_rhododendron``, ``fruit_orchard``) and 4 Willamette Valley species, with 2x supersampled alpha-dilated 3x2 WebP foliage atlases and a pure-NumPy 1 m LiDAR Canopy Height Model (CHM) peak detector.
4. **IngeTrazo Assembly Kit, Extensions & Personal Library** (``ingetrazo_kit.py``, ``extensions/``, ``library/``) - Watertight pitched buildings, site boundary ribbons, draped terrain plinths, two IngeTrazo API 2 plugins (``fabrica_trees.py`` and ``fabrica_site.py`` with SHA-256 ``catalog.json``), and 10 watertight botanical ``.igz`` library components.
5. **Manifest-Driven WebGL2 Site Planner** (``webscene.py``, ``assets/site_viewer.html``) - Standalone interactive 3D site viewer with Mount Angel-aligned right-handed orbit and screen-plane pan controls, 8-activity layer toggles, solid/ghost/wireframe modes, and site focus presets.

Verification Summary
--------------------

- ``pytest`` - ``26`` passed, ``1`` skipped (including ``unpaired_edge_count() == 0`` across all 10 Approach B tree maquettes and isotropic ``Group.xform`` invariants).
- ``ruff check src tests demos`` - ``0`` warnings or errors.
- ``IngeTrazo`` API 2 plugin discovery (``core.extensions.discover_plugins()``) - ``fabrica_site`` and ``fabrica_trees`` load cleanly with zero errors.
- ``publish build`` - Sphinx Foundation site compiled with zero warnings.
