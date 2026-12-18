:type: log
:date: 26.352-091600
:author: phi ARCHITECT
:featured: 4
:categories: architecture, systems, bim, ifc, framing, verification
:tags: cabin-systems, archlang, foundational-geometry, framing-edges, sequential-shells, ingetrazo, ifc4, ifc4x3, takeoff, mep, cmu-block
:featured_image: _static/cabin-systems/stage_3_wall_framing.png
:featured_image_alt: 7-stage sequential multi-layer cabin framing, crawlspace platform, and BIM takeoff in IngeTrazo
:excerpt: Replacing single-line composite walls with foundational chalk geometry, dual framing edges, 3-stud junctions, sequential outer/inner shells, 7-stage IngeTrazo BIM/IFC4.3 stock takeoffs, and a material-neutral Plan Geometry contract for Wood vs. CMU Block.

.. _cabin-systems-sequential-bim-log:

======================================================================================
Sequential Building Systems, 1-Sided BIM/IFC Takeoffs & Material-Neutral Plan Geometry
======================================================================================

.. rubric:: From Foundational Chalk Lines to Honest ``358 / 358`` Watertight IFC4.3 Assemblies

1. Lessons from ``ArchLang`` vs. Foundational Chalk Geometry
------------------------------------------------------------

Reviewing `ChanMeng666/archlang <https://github.com/ChanMeng666/archlang>`_ sharpened a clear architectural split for :mod:`phiarchitect.fabrica.systems`:

- **What not to copy**: Room-packing abstractions and single-centerline composite wall ribbons trap layouts in boxy rectangles and erase real structural junctions, stud centers, headers, sheathing seams, and floor-joist bays.
- **What to borrow**: A fast, image-free compiler loop layered directly over real foundational geometry and unfolded members:

  - ``describe_cabin_system`` — computes gross envelope, chalk footprint, net walkable room finish areas, stick counts by role, circulation graphs, and material/stock schedules in JSON without screenshots.
  - ``lint_cabin_system`` — enforces structured ``E_*`` errors and ``W_*`` warnings across foundation, floor platform, framing, envelope, and habitability rules.
  - ``impact_cabin_system`` — locks chosen exterior walls/shells across revisions and proves that shifting an interior partition leaves locked structural/thermal boundaries invariant (``lock_violations == []``).

2. Sequential Multi-System Cabin Testbed (``24 x 16 ft``, ``355`` Watertight Physical Solids)
-----------------------------------------------------------------------------------------------

Built in :mod:`phiarchitect.fabrica.systems` and ``projects/cabin-systems/build_cabin_systems.py``, the testbed replaces monolithic walls with ordered construction systems anchored to named datums:

.. image:: /_static/cabin-systems/stage_1_geometry_openings.png
   :alt: Stage 1 IngeTrazo wireframe base geometry, datum grid, dual framing faces, and semantic opening envelopes with door swing arcs
   :align: center

1. **Base Geometry & Semantic Opening Anchors**: ``24 x 16 ft`` (``7.3152 x 4.8768 m``) foundation chalk perimeter, ``4 ft / 8 ft`` modular :class:`~phiarchitect.fabrica.foundation.DatumGrid`, georeferenced :class:`~phiarchitect.fabrica.vocabulary.SiteDatum`, ridge axis, dual framing face footprints, and stepped rough-vs-finish openings anchored via ``grid_label`` (``"C"``), ``stud_station`` (``2``, ``4``, ``7``, ``10``), or ``bay_span_m`` (``anchor_align="center"``) plus 90-degree door swing arcs.
2. **Substructure & Floor Platform (``54`` floor sticks, ``14`` subfloor sheets, ``11`` concrete/XPS solids)**: Continuous ``16 x 8 in.`` concrete strip footing, two ``24 x 24 x 8 in.`` interior pier footings and ``8 x 8 in.`` pedestals, ``8 x 24 in.`` stem walls with ``1/2 in.`` air-gapped beam pockets and ``1.5 in.`` exterior stem XPS, treated ``2x6`` mudsills and bearing pads, a ``3-ply 2x10`` built-up dropped central girder, ``2x10`` rim/end/``16 in. o.c.`` floor joists, parallel-partition backing joist under ``partition_spine``, mid-span ``2x10`` blocking, and ``14`` running-bond ``4x8 ft`` ``3/4 in.`` T&G subfloor sheets.
3. **Bearing vs. Non-Bearing Wall Framing & Real Member Junctions (``150`` wall sticks)**:

   .. image:: /_static/cabin-systems/stage_3_wall_framing.png
      :alt: Stage 3 subfloor deck and 2x6 bearing vs 2x4 non-bearing wall framing with flush interlocking top plates
      :align: center

   - ``south_bearing`` and ``north_bearing`` (``2x6`` load-bearing exterior) unfold jack studs and span-sized structural headers (``2x6`` / ``2x8``).
   - ``west_end``, ``east_end`` (``2x6`` non-bearing gable ends), ``partition_spine``, and ``partition_cross`` (``2x4`` non-bearing partitions) unfold ``0`` jack studs and flat ``1.5 in.`` head nailers.
   - Four **3-stud insulated California corners** and four **3-stud U-channel wall intersections** (two flanking studs + flat vertical backer stud; **zero solid blocks**) tie into flush ``Z = 2.4384 m`` interlocking double top plates.

   .. image:: /_static/cabin-systems/cabin_stud_intersections_closeup.png
      :alt: Close-up of 3-stud California corner pocket, 3-stud U-channel T-intersection, and interlocking double top plate sockets
      :align: center

4. **Ceiling & ``6:12`` Birdsmouth Gable Roof (``82`` roof sticks, ``8`` roof/gable shell solids)**: ``2x6`` ceiling joist ties face-nailed beside common rafters, ``2x10`` ridge board, ``2x8`` energy-heel (``HAP = 6.25 in.``) birdsmouth rafters and barge rafters, ``2x8`` sub-fascia, and beveled ``2x6`` gable-end studs.
5. **Continuous Outer Shells & Discrete Per-Room Inner Shells**: Outer ``7/16 in.`` structural plywood sheathing and ``1.5 in.`` continuous rigid XPS grow **outward** from the chalk line and lap down across the rim joist to the mudsill (``Z = -0.2921 m``), while ``1/2 in.`` interior wall/ceiling linings wrap each room cavity independently (**Main Studio** ``21.54 m2``, **Bath & Utility** ``4.77 m2``, **Sleeping Nook** ``4.97 m2``).

3. 7-Stage IngeTrazo Scene & Honest 1-Sided BIM / ``IFC4`` / ``IFC4.3`` Takeoff
---------------------------------------------------------------------------------

Every element exports with schema-valid ``group.ifc``, ``group.definition`` stock SKUs, and ``group.ext["fabrica"]`` metadata across four explicit BuildingSMART storeys (``S00_Substructure`` through ``S03_Roof_Structure``):

.. image:: /_static/cabin-systems/stage_7_bim_room_spaces.png
   :alt: Stage 7 translucent IfcSpace room air volumes (#101 Main Studio, #102 Bath & Utility, #103 Sleeping Nook)
   :align: center

- **Solving the ``IfcCovering`` 2-Sided Area Trap**: On closed 6-face 3D sheetrock/sheathing solids, ``IfcCovering`` sums front + back + thin edges (``~2.02x`` actual sheet area). Tagging vertical wall/gable sheets as ``IfcWall`` (``SHEAR`` / ``USERDEFINED``), horizontal subfloor & ceiling lids as ``IfcSlab`` (``FLOOR`` / ``USERDEFINED``), and sloped roof decks as ``IfcRoof`` (``GABLE_ROOF``) makes IngeTrazo ``get_takeoff`` and ``IFC4`` / ``IFC4X3_ADD2`` ``Qto_*BaseQuantities`` report **exact 1-sided areas** (``35.675 m2`` = exactly ``12.00`` net ``4x8`` subfloor sheets on ``24x16 ft``; ``31.279 m2`` net ceiling sheetrock; ``74.828 m2`` net / ``88.691 m2`` gross wall sheetrock).
- **Watertight ``IfcSpace`` Room Volumes**: Three translucent room air-volumes (``#101``, ``#102``, ``#103``) are kept separate from structural mass while exporting cleanly to ``Stage_7_BIM_Room_Spaces`` and ``IFC4`` / ``IFC4X3_ADD2`` (with ``room_number`` and ``Pset_SpaceCoveringRequirements``, omitting invalid ``material``/``tag`` fields).
- **Non-Disruptive Stage Inspection**: All 7 stages plus Section B-B are captured via ``export_view`` on saved views so a designer's live viewport camera stays untouched.

4. What Open ``.ifc`` & Member-Level MEP Unlock
-----------------------------------------------

Exporting plain-text ISO 10303-21 ``.ifc`` models (`cabin_systems_ifc4.ifc` & `cabin_systems_ifc4x3.ifc`, ``358 / 358`` elements) with real framing sticks instead of hollow walls enables five downstream workflows:

1. **Zero-Lock-In CAD/BIM Exchange** across FreeCAD BIM, Blender + Bonsai, Revit, Archicad, and Rhino with full storey containment and individual studs/joists intact.
2. **5D Costing & Revision Diffs**: Budgeting pipelines read ``Qto_*BaseQuantities`` and deterministic ``GlobalId`` keys directly to price only changed sticks and sheet cuts across revisions.
3. **MEP (Mechanical, Electrical, Plumbing) Bay Routing & Code Linting**: Because actual ``16 in. o.c.`` studs, ``2x10`` floor joists, and ``3-ply`` girders are modeled, drains, vents, HRV ducts, and wiring can snap into real cavities and lint against **IRC R502.8 / R602.6** boring and notching limits before hole-saws touch lumber.
4. **Energy & Structural Isolation**: ``IfcSpace`` air volumes (`52.25 m3`, `11.57 m3`, `12.05 m3`), ``IsExternal`` envelope flags, and ``LoadBearing`` frames feed simulation tools cleanly.
5. **Interactive Browser Field Manuals**: Static ``web-ifc`` viewers inside :doc:`/workshop/index` docs let field builders inspect cuts, lengths, and SKUs on site.

5. Specification — Material-Neutral Fundamental Plan Geometry (Wood vs. CMU Block)
-----------------------------------------------------------------------------------

To swap wall structures from **Wood Frame** (`2x6` / `2x4`) to **CMU Block** (`8x8x16` / `4x8x16`)—or a hybrid—without rewriting plan coordinates, the next compiler refactor splits **Plan Geometry** from **Structure Kits**:

.. list-table:: Decoupling Plan Invariants from Structure Assemblies
   :header-rows: 1
   :widths: 22 39 39

   * - Concern
     - Wood Frame Kit (``2x6`` / ``2x4``)
     - CMU Block Kit (``8x8x16`` / ``4x8x16``)
   * - **Chalk / Core Rule**
     - Exterior chalk line fixes outer framing face; framing grows inward, outer shells outward.
     - Same exterior chalk line fixes outer CMU face; block core grows inward (``7-5/8 in.``), exterior insulation outward.
   * - **Plan Anchors & Trims**
     - Interior lines abut intersecting IDs (no hardcoded ``DEPTH_2X6_M``); room cavities derived.
     - Same topological ``abut`` lines and derived cavities; ``16 in.`` module aligns with both ``16 in. o.c.`` studs and ``8 in.`` half-block grid.
   * - **Corners & Tees**
     - 3-stud California corner + 3-stud U-channel tee + lapped double top plates.
     - Alternating running-bond corner weave + tied block or flat ``2x4`` furring strip tee + top U-block bond beam.
   * - **Openings & Linting**
     - Jack studs + headers (``E_BEARING_HEADER_UNDERSIZED``, ``W_OFF_STUD_MODULE``).
     - Precast / bond-beam lintels + ``8 in.`` bearing (``W_OFF_MASONRY_MODULE``, ``E_MASONRY_ON_WOOD_FLOOR``).

Explore the full 7-stage visual breakdown and stock schedule in :doc:`/gallery/cabin-systems`.
