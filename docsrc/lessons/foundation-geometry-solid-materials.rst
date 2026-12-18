:type: lesson
:order: 22
:kicker: Fabrica Material Lab · Master Builder Clerk
:excerpt: Author assemblies as parametric DatumGrid axes, ParameterSet specs, Sketch2D loops, and push-pull SolidOp steps bound to single-source SolidMaterialSpec cards exporting .igmat, .FCMat, and shader contracts.
:card_image: _static/material-sections/ingetrazo_studio_coupons.png

====================================================
Foundation Geometry & Single-Source Material Cards
====================================================

.. rubric:: One Parametric Graph. Four Reconciled Engines.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:material-sections``

   **Workshop Role**
      :doc:`Master Builder Clerk </workshop/master-builder>`

   **Process Rule**
      Author architectural assemblies strictly as explicit ``DatumGrid`` axes, named ``ParameterSet`` variables, closed ``Sketch2D`` loops (CCW outer + CW inner holes), and push-pull ``SolidOp`` extrusions compiled through an ``unpaired_edges == 0`` manifold gate. Bind every solid to a single-source ``SolidMaterialSpec`` card exporting native IngeTrazo ``.igmat``, FreeCAD ``.FCMat``, and WebGL2/Cycles shader parameters so every downstream engine consumes identical geometry and physical properties.

   **Verification Gate**
      ``unpaired_edges == 0`` across all compiled solids and ``< 0.05%`` volume delta across Analytical, IngeTrazo ``solid_report``, FreeCAD OpenCASCADE B-Rep, and Blender ``bmesh`` takeoffs.

   **Vocabulary**
      *Foundation Geometry* · *SolidMaterialSpec Card* · *Hole-Bridged Ear Clipping* · *Cross-Engine Volume Reconciliation*
