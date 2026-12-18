:type: gallery
:order: 3
:kicker: Material Lab · IngeTrazo · FreeCAD · WebGL2 · Blender
:excerpt: Cross-engine solid material sections across IngeTrazo v0.6.5.1, Render Studio v0.30.2, FreeCAD 1.1.3, interactive WebGL2 screen-space cut lines, and Blender 5.3.0 Cycles (< 0.04% volume delta).
:card_image: _static/material-sections/ingetrazo_studio_golden_section_aa.png

============================================================
Material Sections & Foundation Geometry - Multi-Engine Study
============================================================

.. rubric:: One Foundation Model. Eight Architectural Solids. Four Reconciled Engines.

This comparative deck documents two parametric specimens built cleanly from :mod:`phiarchitect.fabrica.foundation` and :mod:`phiarchitect.fabrica.materials`:

- **``material_coupons`` (16 watertight solids)** — Eight architectural solids (Oregon Basalt, Board-Formed Concrete, Rigid XPS, Fired Clay Brick, Laminated CLT, Architectural Glass, ASTM A36 Steel, Douglas Fir Timber), each cast as a notched chamfered block and a hollow-bore cylinder.
- **``tectonic_junction`` (14 watertight solids)** — A ``1.60 m x 1.20 m`` architectural corner assembly uniting basalt footing, thermal-break concrete slab, cavity brick/XPS/CLT wall with punched low-iron glazing, steel W-flange pedestal, and orthogonal Douglas Fir post & girder.

Reconciled Cross-Engine Metrics
-------------------------------

.. list-table:: Cross-Tool Verification Gate (``<= 0.50%`` Tolerance)
   :header-rows: 1
   :widths: 22 14 16 14 14 20

   * - Specimen
     - Solids
     - Total Volume (m3)
     - Max Delta
     - Mass / Carbon
     - Inspection Pack
   * - ``tectonic_junction``
     - 14 / 14 watertight
     - ``1.376231``
     - ``0.03263%`` (PASS)
     - ``2,123.27 kg`` / ``412.54 kgCO2e``
     - 11 layers, 4 cuts, 10 SavedViews
   * - ``material_coupons``
     - 16 / 16 watertight
     - ``0.062671–0.062672``
     - ``0.00747%`` (PASS)
     - ``146.04 kg`` / ``134.94 kgCO2e``
     - 11 layers, 3 cuts, 9 SavedViews

IngeTrazo ``v0.6.5.1`` Native OpenGL Viewport
---------------------------------------------

Live viewport captures demonstrating GPU SSAO, NOAA June solar shadows, ``section_cut_width = 5.0 px``, native layer-bound ``core.hatches``, and ``hand_drawn`` architectural ink mode.

.. image:: /_static/material-sections/ingetrazo_junction_iso.png
   :alt: IngeTrazo v0.6.5.1 OpenGL isometric view of tectonic_junction with SSAO and NOAA shadows
   :align: center

.. image:: /_static/material-sections/ingetrazo_junction_section_aa_layers.png
   :alt: IngeTrazo v0.6.5.1 Section A-A cut showing native Mat_* layer hatches and 5.0 px cut outline
   :align: center

.. image:: /_static/material-sections/ingetrazo_junction_sketch_style.png
   :alt: IngeTrazo v0.6.5.1 hand_drawn sketch style with hatched shadows and active Section A-A cut
   :align: center

.. image:: /_static/material-sections/ingetrazo_coupons_section.png
   :alt: IngeTrazo v0.6.5.1 horizontal plan cut Z=0.09 across all 16 material coupons showing native hatches
   :align: center

IngeTrazo Render Studio ``v0.30.2`` Cycles & ``croquis_engine``
---------------------------------------------------------------

Headless Cycles plates generated directly from the ``.igz`` Inspection Pack via IngeTrazo's vendored ``plugins/render_studio`` presets, ``croquis_engine`` outlines, and AgX color grading.

.. image:: /_static/material-sections/ingetrazo_studio_clear_iso.png
   :alt: IngeTrazo Render Studio clear preset isometric Cycles render of tectonic_junction
   :align: center

.. image:: /_static/material-sections/ingetrazo_studio_golden_section_aa.png
   :alt: IngeTrazo Render Studio golden_hour preset Section A-A Cycles render with capped section materials
   :align: center

.. image:: /_static/material-sections/ingetrazo_studio_white_model.png
   :alt: IngeTrazo Render Studio white_model clay presentation with croquis ink contours
   :align: center

.. image:: /_static/material-sections/ingetrazo_studio_coupons.png
   :alt: IngeTrazo Render Studio clear preset Cycles render of the 16-solid coupon calibration matrix
   :align: center

FreeCAD ``1.1.3`` OpenCASCADE B-Rep Boolean Cuts
------------------------------------------------

Parametric ``App::VarSet`` + ``Sketcher`` + ``Part::Extrusion`` solids sliced cleanly by OpenCASCADE Boolean half-spaces using exported ``.FCMat`` cards.

.. image:: /_static/material-sections/tectonic_junction_section_AA.png
   :alt: FreeCAD 1.1.3 orthographic Boolean Section A-A cut through tectonic_junction
   :align: center

.. image:: /_static/material-sections/material_coupons_section_z90.png
   :alt: FreeCAD 1.1.3 Boolean Plan Z=0.09 slice exposing notched blocks and hollow cylinder bores
   :align: center

Interactive WebGL2 Explorer & Screen-Space Cut Line Proof
---------------------------------------------------------

Zero-dependency WebGL2 explorer featuring a CPU-analytic triangle-plane cap slicer (live ``cm^2`` cut area), four cut modes, Foundation Sketch overlay, and a flush single-pass screen-space cut ribbon (``4.5 px`` solid outer ink vs ``1.35 px`` interior seam).

.. image:: /_static/material-sections/webgl_junction_drafting_hatch.png
   :alt: WebGL2 Section Explorer Drafting Hatch mode with heavy 4.5 px solid cut envelope and live cut area table
   :align: center

.. image:: /_static/material-sections/webgl_junction_3d_solid.png
   :alt: WebGL2 Section Explorer 3D Material Cut mode showing solid timber rings, CLT plies, brick courses, and aggregate
   :align: center

.. image:: /_static/material-sections/webgl_junction_zoom_check.png
   :alt: 2.5x browser zoom inspection confirming flush bias=0.0 alignment and constant 4.5 px non-dashed screen-space cut line
   :align: center

.. image:: /_static/material-sections/webgl_junction_xray_foundation.png
   :alt: WebGL2 Section Explorer X-Ray Skeleton mode overlaying Foundation 2D sketches beneath wireframe solids
   :align: center

Blender ``5.3.0`` Cycles — Shader Clip vs. Exact Boolean Solid Cut
------------------------------------------------------------------

Side-by-side Cycles verification demonstrating why exact Boolean cutters paired with object-space procedural shaders outperform hollow backface shader clipping for interior material sections. The ``boolean_solid`` pass incorporates the dual-scale oiled woodgrain & end-grain ring shader graduated from ``geometor/pacioli`` (:mod:`phiarchitect.fabrica.blender_materials` and ``FINE_WOOD_MATERIALS``).

.. image:: /_static/material-sections/tectonic_junction_shader_clip_section_aa.png
   :alt: Blender 5.3.0 Cycles shader_clip Is Camera Ray hollow backface poche section cut
   :align: center

.. image:: /_static/material-sections/tectonic_junction_boolean_solid_section_aa.png
   :alt: Blender 5.3.0 Cycles exact Boolean solid section cut revealing Douglas Fir growth rings and concrete aggregate
   :align: center
