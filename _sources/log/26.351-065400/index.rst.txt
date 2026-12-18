:type: log
:date: 26.351-065400
:author: phi ARCHITECT
:featured: 3
:categories: materials, bim, cad, rendering, workflow
:tags: ingetrazo, freecad, webgl2, blender-5.3, wood-materials, pacioli, foundation-geometry, sections, mcp, fabrica
:featured_image: _static/wood-samples/wood_samples_boolean_solid_transverse_y.png
:featured_image_alt: Blender 5.3.0 Cycles volumetric wood transverse Y=0.14 section cut across five calibrated wood species in Fabrica
:excerpt: Uniting Foundation Geometry, 11 single-source material cards (including Pacioli-graduated hardwoods), IngeTrazo v0.6.5.1 Early Inspection Packs over live MCP, flush screen-space WebGL2 cut lines, and a five-platform Wood Material Study.

.. _foundation-solid-materials-wood-study-log:

===========================================================================
Foundation Geometry, Early IngeTrazo Inspection Packs & Wood Material Lab
===========================================================================

.. rubric:: One Parametric Graph Across IngeTrazo ``0.6.5.1``, FreeCAD ``1.1.3``, Interactive WebGL2, and Pacioli Volumetric Cycles

Single-Source Geometry & 11 Material Cards
------------------------------------------

Across our **Material Sections Lab** (``projects/material-sections/``), we replaced ad-hoc mesh coding with an explicit **Foundation Geometry** spine (:mod:`phiarchitect.fabrica.foundation`) driven by :class:`~phiarchitect.fabrica.foundation.DatumGrid` axes, :class:`~phiarchitect.fabrica.foundation.ParameterSet` variables, hole-bridged :class:`~phiarchitect.fabrica.foundation.Sketch2D` profiles, and push-pull :class:`~phiarchitect.fabrica.foundation.SolidOp` extrusions gated on ``unpaired_edges == 0``.

Every solid binds to one single-source :class:`~phiarchitect.fabrica.materials.SolidMaterialSpec` card in :mod:`phiarchitect.fabrica.materials` — exporting native **IngeTrazo ``.igmat``**, **FreeCAD ``.FCMat``**, and **WebGL2 / Cycles** shader contracts with sub-``0.04%`` volumetric drift across all four engines:

- **``tectonic_junction`` (14 watertight solids, 8 core materials)**: ``1.376231 m³`` across Analytical, IngeTrazo, FreeCAD B-Rep, and Blender ``bmesh`` (``0.03263%`` max delta; ``2,123.27 kg``; ``412.54 kgCO₂e``).
- **``material_coupons`` (16 watertight solids, 8 core materials)**: ``0.062671–0.062672 m³`` (``0.00747%`` max delta; ``146.04 kg``; ``134.94 kgCO₂e``).
- **``wood_samples`` (10 watertight solids, 5 wood species)**: ``0.035315 m³`` Analytical/IngeTrazo vs. ``0.035316 m³`` FreeCAD (``24.01 kg``; ``7.1 kgCO₂e``).

.. image:: /_static/material-sections/ingetrazo_studio_golden_section_aa.png
   :alt: IngeTrazo Render Studio v0.30.2 golden_hour Section A-A plate of tectonic_junction
   :align: center

.. image:: /_static/material-sections/webgl_junction_drafting_hatch.png
   :alt: WebGL2 Section Explorer Drafting Hatch mode with flush 4.5 px solid cut envelope and live cut area table
   :align: center

The Five-Stage Workflow & IngeTrazo Early Inspection Pack
---------------------------------------------------------

Codified in :doc:`/workshop/modeling-workflow` and our 24-entry craft ledger (:doc:`/lessons/foundation-geometry-solid-materials`, :doc:`/lessons/screen-space-cut-lines-section-parity`, :doc:`/lessons/early-ingetrazo-inspection-cloud-cycles`):

1. **Stage 0 — Foundation Spec**: Author parametric grids, sketches, and material specs in pure Python.
2. **Stage 1 — Early Inspection in IngeTrazo ``0.6.5.1``**: Automatically emit a full **Early Inspection Pack** (:func:`~phiarchitect.fabrica.ingetrazo_kit.add_foundation_datum_layers`, :func:`~phiarchitect.fabrica.ingetrazo_kit.scaffold_material_layers`, :func:`~phiarchitect.fabrica.ingetrazo_kit.attach_inspection_pack`) organizing ``00_Foundation`` and ``01_Materials`` into ``Capas 2.0`` folders, registering preset ``SectionPlane`` cuts (``fill={"pattern": "layers"}``), and pre-wiring 1-click ``SavedView`` tabs (``01_Overview``, ``02_Sections``, ``03_Audits``). Verified live over IngeTrazo ``0.6.5.1``'s dynamic-port multi-window MCP bridge alongside **O** (Orbit), **H** (Pan), and **Z** (Zoom) viewport controls, plus the interactive WebGL2 Explorer with single-pass flush screen-space cut ribbons (``4.5 px`` heavy outer envelope vs. ``1.35 px`` interior seams).
3. **Stage 2 — FreeCAD ``1.1.3`` B-Rep**: Emit parametric ``App::VarSet`` + ``Sketcher`` + ``Part::Extrusion`` ``.FCStd`` assemblies when fabrication tolerances, STEP exchange, or mass/CoG sign-off are needed.
4. **Stage 3 — Dual-Lane Cloud Cycles (``render-ops``)**: Hand off compact bundles either through **Lane A** (IngeTrazo ``render_studio`` ``v0.30.2`` + ``croquis_engine`` from ``.igz``) or **Lane B** (Fabrica volumetric 3D solid-cut Blender Cycles + QHD binary-halving sweeps).
5. **Stage 4 — Strict Three-Tier Artifact Collection**: Track Python definitions, ``.igmat``/``.FCMat`` cards, reconciled JSON/MD reports, and curated ``docsrc/_static/`` plates in Git; keep ``projects/*/outputs/`` and raw caches git-ignored; archive production QHD/4K media to ``gdrive:PHOTON-MEDIA``.

Pacioli Wood Graduation & Five-Platform Comparison
--------------------------------------------------

We graduated the dual-scale oiled woodgrain shader and calibrated hardwood palette from ``geometor/pacioli`` directly into :data:`~phiarchitect.fabrica.materials.FINE_WOOD_MATERIALS` (``wood_boxwood_oiled``, ``wood_walnut_oiled``, ``wood_beech_steamed``) alongside upgraded ``timber_douglas_fir`` and volumetric :func:`~phiarchitect.fabrica.blender_materials.build_pacioli_wood_shader`:

.. image:: /_static/wood-samples/wood_samples_boolean_solid_transverse_y.png
   :alt: Blender 5.3.0 Cycles volumetric Pacioli wood shader transverse Y=0.14 cut across all five wood species
   :align: center

By centering each Blender solid's origin on its bounding-box centroid, separating pure ``align_map`` rotation from non-uniform grain scaling, and driving long-grain vs. end-grain transitions from ``abs(dot(object_normal, grain_axis))``, solid wood sides retain oiled longitudinal pores while transverse and 45° miter Boolean cuts expose concentric heartwood growth rings and darker end-grain roughness automatically.

Explore the full comparative galleries in :doc:`/gallery/material-sections` and :doc:`/gallery/wood-materials`.
