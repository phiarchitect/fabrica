:type: lesson
:order: 27
:kicker: Fabrica Cabin Systems · Codes & Quantities Clerk
:excerpt: Avoid the IfcCovering 2x closed-solid area trap: classify closed 3D sheet goods as 1-sided IfcWall/IfcSlab/IfcRoof SKUs across 4 storeys with watertight IfcSpace rooms.
:card_image: _static/cabin-systems/stage_7_bim_room_spaces.png

=======================================================================
One-Sided BIM Sheet Takeoffs, Stock SKUs & Watertight IfcSpace Rooms
=======================================================================

.. rubric:: Never Double-Count Sheetrock. Tag Real Storeys. Keep Live Cameras Intact.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:cabin-systems``

   **Workshop Role**
      :doc:`Codes & Quantities Clerk </workshop/codes-quantities>`

   **Process Rule**
      Avoid tagging closed 6-face 3D sheathing, sheetrock, or rigid-foam solids as ``IfcCovering`` (which sums front + back + thin edges to ``~2.02x`` real sheet area). Classify vertical wall/gable sheets as ``IfcWall`` (``SHEAR`` / ``USERDEFINED``), horizontal subfloor and ceiling sheetrock lids as ``IfcSlab`` (``FLOOR`` / ``USERDEFINED``), and sloped roof decks as ``IfcRoof`` (``GABLE_ROOF``) with canonical stock SKUs in ``delivery.object_type`` and ``group.definition``, bind every element to explicit ``IfcBuildingStorey`` datums (``S00``..``S03``), emit separate watertight ``IfcSpace`` room air-volumes (``room_number="101"..``, no ``material``/``tag``), and capture saved views via ``export_view`` so live user cameras are never moved.

   **Verification Gate**
      IngeTrazo ``get_takeoff`` matches exact 1-sided ``4x8`` sheet areas (``12.00`` net subfloor sheets on ``24x16 ft``) and ``save_ifc`` exports ``358 / 358`` elements cleanly in both ``IFC4`` and ``IFC4X3_ADD2``.

   **Vocabulary**
      *One-Sided Panel Takeoff* · *Stock ObjectType SKU* · *Watertight IfcSpace Volume* · *Dual IFC4 / IFC4.3 Export Gate*
