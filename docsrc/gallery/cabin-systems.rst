:type: gallery
:order: 5
:kicker: Cabin Systems Lab · Sequential Framing · IngeTrazo BIM · IFC4.3
:excerpt: Seven progressive construction stages, stud-level California corners and U-channel tees, cross-section B-B, plan SVG, and a 358-element 1-sided BIM/IFC4.3 stock takeoff.
:card_image: _static/cabin-systems/stage_4_ceiling_roof_framing.png

=============================================================================
Cabin Systems Testbed — Sequential Framing, Shells & BIM Stock Takeoff
=============================================================================

.. rubric:: 24 x 16 ft Three-Room Cabin. 355 Watertight Solids + 3 IfcSpace Volumes. 7 Saved Stages.

All views below are projected straight from :mod:`phiarchitect.fabrica.systems` via ``projects/cabin-systems/build_cabin_systems.py`` into IngeTrazo (``export_view`` on saved stage tabs) and verified against ``IFC4`` and ``IFC4X3_ADD2`` schemas.

Stage 1 — Foundational Geometry, Framing Faces & Opening Envelopes
------------------------------------------------------------------

.. figure:: /_static/cabin-systems/stage_1_geometry_openings.png
   :alt: Stage 1 wireframe datum grid, dual framing faces, outer/inner shell loops, and rough vs finish opening boxes
   :align: center

   ``Geo_01..Geo_04``: Modular ``4 ft / 8 ft`` chalk grid, ridge axis, dual framing edges, shell loops, stepped opening wireframes, and 90-degree door swing arcs.

Stage 2 & 3 — Foundation, Floor Joist Platform & Wall Framing
-------------------------------------------------------------

.. figure:: /_static/cabin-systems/stage_2_foundation_floor.png
   :alt: Stage 2 concrete strip footing, stem wall pockets, pier footings, treated sills, 3-ply girder, and 2x10 floor joists
   :align: center

   ``Stage_2_Foundation_And_Floor``: Strip/pier footings, ``8 in.`` stem walls with ``1/2 in.`` air-gapped girder pockets, treated ``2x6`` sills, ``3-ply 2x10`` central girder, ``16 in. o.c.`` joists, parallel-partition backing joist, and mid-span blocking.

.. figure:: /_static/cabin-systems/stage_3_wall_framing.png
   :alt: Stage 3 staggered 4x8 subfloor deck and 150-stick wall framing with California corners and 3-stud U-channel tees
   :align: center

   ``Stage_3_Subfloor_And_Wall_Framing``: Staggered running-bond ``4x8`` subfloor sheets supporting ``150`` wall framing sticks with flush interlocking ``Z = 2.4384 m`` double top plates.

.. figure:: /_static/cabin-systems/cabin_stud_intersections_closeup.png
   :alt: Close-up of 3-stud California corner, U-channel tee, and reverse-lapped tie plates
   :align: center

   Detail: 3-stud California exterior corner pocket and 3-stud U-channel T-intersection (zero solid blocks).

Stage 4, 5 & 6 — Roof Framing, Per-Room Inner Shells & Continuous Outer Shells
------------------------------------------------------------------------------

.. figure:: /_static/cabin-systems/stage_4_ceiling_roof_framing.png
   :alt: Stage 4 2x6 ceiling joist ties, 2x10 ridge board, 6:12 birdsmouth rafters, and beveled gable-end studs
   :align: center

   ``Stage_4_Ceiling_And_Roof_Framing``: ``2x6`` ceiling ties, ``2x10`` ridge, ``2x8`` birdsmouth common and barge rafters (``HAP = 6.25 in.``), ``2x8`` sub-fascia, and beveled gable-end studs.

.. figure:: /_static/cabin-systems/stage_5_inner_room_shells.png
   :alt: Stage 5 discrete 1/2 in. interior room shells wrapping Main Studio, Sleeping Nook, and Bath & Utility
   :align: center

   ``Stage_5_Inner_Room_Shells``: Discrete room-by-room ``1/2 in.`` lining enclosing each cavity separately.

.. figure:: /_static/cabin-systems/stage_6_outer_shells_roof.png
   :alt: Stage 6 continuous outer 7/16 in. sheathing and 1.5 in. rigid XPS lapping rim joists and gable roof
   :align: center

   ``Stage_6_Outer_Shells_And_Roof``: Unbroken outer sheathing and ``1.5 in.`` XPS thermal jacket lapping down to the mudsill and across the gable roof slopes.

Stage 7 — ``IfcSpace`` Room Air Volumes & Cross-Section B-B
-----------------------------------------------------------

.. figure:: /_static/cabin-systems/stage_7_bim_room_spaces.png
   :alt: Stage 7 translucent IfcSpace room volumes #101 Main Studio, #102 Bath & Utility, and #103 Sleeping Nook
   :align: center

   ``Stage_7_BIM_Room_Spaces``: Translucent ``IfcSpace`` air volumes (``#101`` ``21.54 m2``, ``#102`` ``4.77 m2``, ``#103`` ``4.97 m2``).

.. figure:: /_static/cabin-systems/stage_7_full_section_bb.png
   :alt: Cross-section B-B at X = 3.60 m cutting footing, stem wall, girder, subfloor, wall framing, ceiling ties, and gable roof
   :align: center

   Cross-Section B-B (``X = 3.60 m``): Full vertical cut from ``-1.105 m`` concrete strip footing through girder, subfloor, interior/exterior plates, ceiling tie, and ``6:12`` ridge.

.. figure:: /_static/cabin-systems/cabin_systems_plan.svg
   :alt: Parametric plan section SVG at Z = 1.20 m showing chalk perimeter, studs, outer shells, and room net areas
   :align: center

   Headless plan-section SVG (``Z = 1.20 m``) generated alongside JSON ``describe``, ``lint``, and ``impact`` verification.

1-Sided BIM Stock Takeoff Summary (``358`` IFC4 / IFC4.3 Elements)
------------------------------------------------------------------

.. list-table:: Verified Stock SKUs Across ``S00``–``S03``
   :header-rows: 1
   :widths: 30 22 10 18 20

   * - Stock SKU (``object_type``)
     - IFC Class
     - Count
     - Takeoff (``metrado``)
     - Builder Order
   * - Concrete Footings, Stems & Piers
     - ``IfcFooting`` / ``IfcWall`` / ``IfcColumn``
     - 11
     - ``5.041 m3``
     - ``6.60 yd3`` concrete
   * - PT ``2x6`` Sills & Bearing Pads
     - ``IfcMember`` (``PLATE``)
     - 10
     - ``24.18 m``
     - ``79.3 lin ft`` PT ``2x6``
   * - Floor Framing (``2x10`` Girder/Joists/Blocking)
     - ``IfcBeam`` / ``IfcMember``
     - 44
     - ``138.73 m``
     - ``455.2 lin ft`` DF ``2x10``
   * - Wall Framing (``2x6`` & ``2x4`` Studs/Plates/Headers)
     - ``IfcMember`` / ``IfcBeam``
     - 150
     - ``328.39 m``
     - ``1,077.4 lin ft`` lumber
   * - Roof Framing (``2x6``–``2x10`` Ties/Rafters/Ridge/Gable)
     - ``IfcMember``
     - 82
     - ``262.08 m``
     - ``859.8 lin ft`` lumber
   * - ``Sheet_4x8_3_4in_TG_Subfloor``
     - ``IfcSlab`` (``FLOOR``)
     - 14
     - ``35.675 m2`` (1-sided)
     - ``12`` ``4x8`` sheets (``12.00`` net)
   * - ``Sheet_4x8_7_16in_WallSheathing``
     - ``IfcWall`` (``SHEAR``)
     - 8
     - ``66.733 m2`` net (``74.20 m2`` gross)
     - ``25`` ``4x8`` sheets
   * - ``Sheet_4x8_7_16in_RoofSheathing``
     - ``IfcRoof`` (``GABLE_ROOF``)
     - 2
     - ``52.396 m2`` (1-sided sloped)
     - ``18`` ``4x8`` sheets
   * - Rigid XPS (``Stem``, ``Wall``, ``Roof`` ``1.5 in.``)
     - ``IfcWall`` / ``IfcRoof``
     - 14
     - ``134.630 m2`` net (``142.09 m2`` gross)
     - ``50`` ``4x8`` foam boards
   * - ``1/2 in.`` Sheetrock (``Wall`` + ``Ceiling``)
     - ``IfcWall`` / ``IfcSlab``
     - 15
     - ``106.107 m2`` net (``119.97 m2`` gross)
     - ``41`` ``4x8`` gypsum boards
   * - ``Window_Insulated_IGU`` + ``IfcSpace`` Rooms
     - ``IfcWindow`` / ``IfcSpace``
     - 8
     - ``5`` units · ``31.279 m2`` rooms
     - ``5`` IGU windows + ``75.87 m3`` air
