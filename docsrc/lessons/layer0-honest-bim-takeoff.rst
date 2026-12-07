:type: lesson
:order: 13
:kicker: IngeTrazo · Codes & Quantities Clerk
:excerpt: Keep loose geometry on Layer 0 and assign semantic layers, IFC4.3 classes, and element status strictly to closed container groups.
:card_image: _static/diagrams/role_codes_quantities.svg

===============================
Layer 0 & Honest BIM Takeoffs
===============================

.. rubric:: Loose Faces on Layer 0. Semantic BIM on Closed Solids.

.. container:: spec-list

   **Source Project**
      IngeTrazo (``phi-WORKS/ingetrazo``)

   **Workshop Role**
      :doc:`Codes & Quantities Clerk </workshop/codes-quantities>`

   **Process Rule**
      Keep raw faces and edges on Layer 0; apply ``Capas 2.0`` layers, IFC4.3 classes, and ``EXISTING / DEMOLISH / NEW`` status strictly to closed container groups.

   **Verification Gate**
      ``solid_report`` passes ``unpaired == 0`` and ``get_takeoff`` matches ``IFC4X3_ADD2`` volumes.

   **Vocabulary**
      *IngeTrazo Layer 0 Rule* · *Honest BIM Takeoff* · *Element Status*
