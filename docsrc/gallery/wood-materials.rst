:type: gallery
:order: 4
:kicker: Wood Material Lab · Pacioli · IngeTrazo · FreeCAD · WebGL2 · Blender
:excerpt: Cross-platform wood rendering study comparing five calibrated timber and fine hardwood species across Blender volumetric shaders, IngeTrazo OpenGL & Render Studio, FreeCAD B-Rep, and WebGL2.
:card_image: _static/wood-samples/wood_samples_boolean_solid_transverse_y.png

===========================================================
Wood Materials & Cross-Platform Rendering Study (5x2 Bench)
===========================================================

.. rubric:: Oiled Long Grain Outside. Concentric End-Grain Inside. Five Platforms Compared.

This study benchmarks five calibrated solid and laminated wood species graduated from ``geometor/pacioli`` into :mod:`phiarchitect.fabrica.materials` and :mod:`phiarchitect.fabrica.blender_materials` using the ``wood_samples`` specimen (**10/10 watertight solids**, ``0.035315–0.035316 m3``, ``24.01 kg``, ``7.1 kgCO2e``).

Five Calibrated Wood Species
----------------------------

.. list-table:: Physical, Surface & Grain Recipe Calibration
   :header-rows: 1
   :widths: 20 12 10 12 22 24

   * - Material Slug
     - Density (kg/m3)
     - E (MPa)
     - Carbon (kgCO2e/kg)
     - Finish / Roughness / Coat
     - ``WoodGrainRecipe`` Highlights
   * - ``timber_douglas_fir``
     - 530
     - 12,400
     - 0.26
     - ``satin`` · ``0.44`` · coat ``0.06``
     - Structural bands (``wave_scale=4.2``), dark end-grain rings (``5.2``)
   * - ``clt_plywood_laminated``
     - 560
     - 9,500
     - 0.38
     - ``satin`` · ``0.52`` · coat ``0.00``
     - Alternating ``19 mm`` plies + internal grain noise
   * - ``wood_boxwood_oiled``
     - 950
     - 13,800
     - 0.30
     - ``varnished`` · ``0.36`` · coat ``0.06``
     - Pacioli honey boxwood, fine pores (``160`` / ``240`` end-grain)
   * - ``wood_walnut_oiled``
     - 640
     - 11,600
     - 0.28
     - ``satin`` · ``0.54`` · coat ``0.04``
     - Deep chocolate walnut heartwood + rich oil-soaked end-grain
   * - ``wood_beech_steamed``
     - 720
     - 14,300
     - 0.27
     - ``satin`` · ``0.46`` · coat ``0.03``
     - Ultra-tight steamed beech pores (``260`` / ``300`` end-grain)

Blender ``5.3.0`` Cycles — Volumetric Pacioli Wood Shader
---------------------------------------------------------

Chained rotation-then-scale mapping around each object's centroid paired with automatic ``abs(dot(object_normal, grain_axis))`` blending exposes concentric end-grain growth rings on both transverse (``Y=0.14``) and oblique (``45 deg``) Boolean cuts while keeping oiled long-grain along side and collar faces.

.. image:: /_static/wood-samples/wood_samples_boolean_solid_transverse_y.png
   :alt: Blender 5.3.0 Cycles volumetric wood transverse Y=0.14 section cut across all 5 species
   :align: center

.. image:: /_static/wood-samples/wood_samples_boolean_solid_oblique_45.png
   :alt: Blender 5.3.0 Cycles 45-degree oblique miter cut across rabbeted blocks and upright collars
   :align: center

IngeTrazo ``v0.6.5.1`` OpenGL Viewport & Render Studio ``v0.30.2``
------------------------------------------------------------------

Side-by-side comparison showing IngeTrazo's real-time vector ``Layer.hatch`` patterns (``wood_end`` rings and ``clt`` plies) alongside Render Studio's AgX daylight + beveled PBR ``varnished`` / ``satin`` surfaces (where cut caps remain neutral grey unless driven by Lane B volumetric shaders or ``.pbr.json`` UV maps).

.. image:: /_static/wood-samples/wood_samples_ingetrazo_opengl.png
   :alt: IngeTrazo v0.6.5.1 OpenGL viewport showing native layer hatches, shadows, and 00_Foundation_Datums gridlines
   :align: center

.. image:: /_static/wood-samples/wood_samples_ingetrazo_studio.png
   :alt: IngeTrazo Render Studio v0.30.2 Cycles clear preset render from wood_samples.igz
   :align: center

FreeCAD ``1.1.3`` OpenCASCADE B-Rep & Interactive WebGL2 Explorer
-----------------------------------------------------------------

Exact B-Rep geometry (``.FCStd`` + ``.FCMat``) paired with zero-install browser WebGL2 captures showing **``[2] 3D Material Cut``** and **``[1] Drafting Hatch``** with flush ``4.5 px`` screen-space cut silhouettes and live ``200.0 cm2`` per-species cut area metrics.

.. image:: /_static/wood-samples/wood_samples_freecad_section.png
   :alt: FreeCAD 1.1.3 orthographic Boolean Y=140mm cut across the 5 wood blocks
   :align: center

.. image:: /_static/wood-samples/wood_samples_webgl_3d_cut.png
   :alt: WebGL2 Section Explorer 3D Material Cut across Wood Samples with 4.5 px cut line and live metrics
   :align: center

.. image:: /_static/wood-samples/wood_samples_webgl_drafting_hatch.png
   :alt: WebGL2 Section Explorer Drafting Hatch mode across all five wood species
   :align: center
