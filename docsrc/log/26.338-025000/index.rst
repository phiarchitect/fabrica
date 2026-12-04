:type: log
:date: 26.338-025000
:author: phi ARCHITECT
:categories: design-experiment, cnc-tectonics, lessons-learned
:tags: timber-tectonics-2026, philomath, lima, polyhedra, phyllotaxis, zero-waste, 90-deg-joinery
:featured_image: _static/timber-tectonics-2026/render_07_phyllo_web.png
:featured_image_alt: Scheme E PHYLLO-WEB Fibonacci 8x13 parastichy timber dome built from 10 plywood sheets at 92 percent nesting yield
:excerpt: First real-world Fabrica design experiment against UO ARCH 484/584 Timber Tectonics 2026 (Philomath OR + Lima Peru) — tracing the pivot from wasteful hollow polyhedral rings (~70% yield) to pure 90-deg small-piece cellular kits and an 8x13 phyllotactic web dome (10-12 sheets at 92% yield).

.. _timber-tectonics-2026-log:

===============================================================================
Timber Tectonics 2026: From Hollow Cutouts to 90° Cellular & Phyllotactic Webs
===============================================================================

.. rubric:: First Grounded ``fabrica`` Experiment — Capturing the Critique, Yield Math, and Language Shift Ahead of the Dec. 4 Philomath Review

The Challenge: One Digital Kit, Two Continents
----------------------------------------------

To stress-test ``phiarchitect/fabrica`` on a real buildable brief ahead of the **December 4, 2026** student review in Philomath, Oregon, we encoded the **University of Oregon ARCH 484/584 *Timber Tectonics 2026*** project challenge directly into a deterministic constraint engine (:mod:`phiarchitect.fabrica.tectonics`):

- **Dual Sites**: Philomath City Council Chambers (``980 Applegate St.``, ``<= 9'-0" / 2.74 m`` ceiling, indoor civic timber heritage) and **LIMINAL** at Universidad Científica del Sur in Lima, Peru (``<= 3.0 m``, outdoor intersecting concrete campus paths).
- **Hard Fabrication & Logistics Gates**: Maximum **20 standard ``4 × 8 ft`` (``122 × 244 cm``) plywood sheets**; parametric sheet caliper adapting between US ``23/32"`` (``18.25 mm``) and Lima ``18.0 mm`` stock; reversible wood-to-wood joinery with minimal metal; **2-person liftability (``<= 45 kg``)** per sub-module; **2025 Ford Transit 148" WB** cargo pack-out (``53.7" / 1364 mm`` between wheel wells); ``15–20 m²`` footprint; zero ground/floor penetration; and universal ADA access.

---

Iteration 1: Vacuated Polyhedral Frames (*Rhombica*, *Corpus Vacuum*, *Kelvin Arch*)
------------------------------------------------------------------------------------

Drawing directly from ``geometor/polyhedra`` (``rhombic-dodecahedron``, ``dodecahedron``, and ``truncated-octahedron``), we generated three full-scale thickened CNC plywood schemes using Leonardo da Vinci's hollow *Corpora Vacua* frames joined by zero-bevel slotted dihedral spline brackets (``120°``, ``116.57°``, and ``109.47°/125.26°``):

.. image:: /_static/timber-tectonics-2026/render_04_triptych_comparison.png
   :alt: Iteration 1 comparative triptych showing Schemes A Rhombica, B Corpus Vacuum, and C Kelvin Arch
   :align: center

| *Figure 1 — Iteration 1 (Schemes A–C): Visually bold and 9/9 compliant on constraints, yet wasteful in sheet utilization (68–75% yield) and structurally shallow out-of-plane.*

The Honest Critique: Why Iteration 1 Was Wasteful
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Inspecting Iteration 1 exposed three fundamental tectonic flaws worth recording permanently in ``fabrica``:

1. **Hollow Void Waste**: Cutting large polygonal rings (``1.2–1.8 m`` across) from flat ``4 × 8 ft`` sheets sacrifices 25–32% of material to awkward offcuts even when repurposing cutouts as benches.
2. **Shallow Out-of-Plane Stiffness**: Flat ``18 mm`` plywood rings bend easily perpendicular to their face unless doubled up (``36 mm``), burning weight and sheet count just to stay stiff.
3. **Bulky Angled Connectors**: Meeting flat panels at ``116.6°`` or ``120°`` forces external notched spline blocks along every edge rather than exploiting plywood's natural strength.

---

Iteration 2: Small Tessellating Pieces, Pure 90° Corners & Phyllotactic Webs
----------------------------------------------------------------------------

Pivoting directly from that critique, we replaced large hollow frames with **kits of small, edge-to-edge tessellating pieces**—straight ``165–190 mm`` deep shear-web strips paired with small **equilateral triangles (``60°``), squares (``90°``), and pentagonal golden triangles (``36°–72°–72°``, ratio ``1 : φ : φ``)**—where **every structural connection meets at a pure ``90°`` CNC slot/corner lock**:

.. image:: /_static/timber-tectonics-2026/render_08_iteration2_diptych.png
   :alt: Iteration 2 diptych comparing Scheme D TESSERA-90 and Scheme E PHYLLO-WEB
   :align: center

| *Figure 2 — Iteration 2: Scheme D (TESSERA-90, 12 sheets at 92% yield) and Scheme E (PHYLLO-WEB, 10 sheets at 92% yield) — both achieving ~100× out-of-plane rib stiffness via pure 90° deep webs.*

Scheme D — **TESSERA-90** *(Small-Piece 90° Cellular Web)*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Five golden-stepped cellular arches built from short ``795 × 190 mm`` rectangular shear webs interlocking at exact ``90°`` half-laps with longitudinal purlins, stiffened on the outer and inner corners by small ``36°–72°–72°`` pentagonal triangles, equilateral triangles, and ``90°`` walnut square node locks. Integrated flanking benches slot straight through the lower web legs to ballast the pavilion with zero floor anchors (**12 / 20 sheets, 92.3% yield, 32.2 kg max lift**).

Scheme E — **PHYLLO-WEB** *(Fibonacci 8 × 13 Phyllotactic Interlocking Web)*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Powered directly by ``geometor.phyllotaxis`` (golden divergence ``137.508°``), opposing Fibonacci parastichy spirals (**8 CW × 13 CCW**) unfold into a ``4.84 m`` diameter (``18.2 m²``), ``2.66 m`` tall timber dome with two opposing ADA walk-through thresholds and curved perimeter ballast benches. Every crossing is a pure ``90°`` eggcrate half-lap in ``165 mm`` deep short straight rib chords capped by golden-angle triangular shade/shear plates (**10 / 20 sheets — half the budget! — at 91.9% yield and 29.7 kg max lift**).

.. image:: /_static/timber-tectonics-2026/render_07_phyllo_web.png
   :alt: Scheme E PHYLLO-WEB architectural perspective render with Fibonacci spiral shadows and scale figure
   :align: center

| *Figure 3 — Scheme E (PHYLLO-WEB): 10 standard 4 × 8 ft sheets yield an 18.2 m² Fibonacci 8 × 13 parastichy pavilion casting sunflower spiral shadows across the floor.*

---

Zero-Waste CNC Nesting & Efficiency Proof
-----------------------------------------

.. image:: /_static/timber-tectonics-2026/render_09_zero_waste_nesting.png
   :alt: Zero-waste 4x8 ft CNC nesting sheets showing 95 percent shear web strips and 92 percent tessellated golden and equilateral triangles
   :align: center

| *Figure 4 — True-to-scale 4 × 8 ft nesting proof: Sheet A packs 18 notched 190 mm deep shear webs at 95% yield; Sheet B packs 19 pentagonal golden triangles, 10 equilateral triangles, and 6 square 90° node caps at 92% yield.*

.. list-table::
   :header-rows: 1
   :widths: 30 14 14 22 20

   * - Scheme & Paradigm
     - Sheets
     - CNC Yield
     - Joinery Grammar
     - Max 2-Person Lift
   * - Iter 1A: *Rhombica* (Hollow Rhombi)
     - 13 / 20
     - 72%
     - ``120°`` spline brackets
     - 23.4 kg (51 lb)
   * - Iter 1B: *Corpus Vacuum* (Hollow Rings)
     - 14 / 20
     - 75%
     - ``116.6°`` spline brackets
     - 39.5 kg (87 lb)
   * - Iter 1C: *Kelvin Arch* (Hollow Hexes)
     - 15 / 20
     - 68%
     - ``109.5° / 125.3°`` splines
     - 22.9 kg (50 lb)
   * - **Iter 2D: TESSERA-90 (Small 90° Webs)**
     - **12 / 20**
     - **92%**
     - **Pure 90° half-lap & corner cap**
     - **32.2 kg (71 lb)**
   * - **Iter 2E: PHYLLO-WEB (8 × 13 Spiral)**
     - **10 / 20**
     - **92%**
     - **Pure 90° eggcrate & node cap**
     - **29.7 kg (66 lb)**

---

Lesson Distilled & Vocabulary Added to ``fabrica``
--------------------------------------------------

This design pivot was immediately codified as **Lesson #6** (``small-parts-90deg-web-nesting``) in :mod:`phiarchitect.fabrica.lessons` and added four permanent terms to :doc:`../../glossary`:

- :term:`Depth-by-90° Shear Web`
- :term:`Zero-Waste Sheet Tessellation`
- :term:`Pentagonal Golden Triangle Tile`
- :term:`Phyllotactic Parastichy Web`
