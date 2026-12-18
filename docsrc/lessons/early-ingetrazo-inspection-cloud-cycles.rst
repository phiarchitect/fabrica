:type: lesson
:order: 24
:kicker: Fabrica Material Lab · Docent & Manual Clerk
:excerpt: Emit full IngeTrazo Inspection Packs (Capas 2.0 folders, SectionPlanes, 1-click SavedView tabs) for early architect review, then render via dual cloud Cycles lanes under a strict 3-tier artifact policy.
:card_image: _static/material-sections/ingetrazo_studio_golden_section_aa.png

==========================================================
Early IngeTrazo Inspection Packs & Dual-Lane Cloud Cycles
==========================================================

.. rubric:: Review Live BIM Early. Offload Heavy Raytracing to Cloud GPUs.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:material-sections``

   **Workshop Role**
      :doc:`Docent & Manual Clerk </workshop/docent-manual>`

   **Process Rule**
      Auto-emit a complete IngeTrazo ``v0.6.5.1`` Early Inspection Pack immediately after Stage 0 — organizing ``00_Foundation`` and ``01_Materials`` into ``Capas 2.0`` layer folders, registering preset ``SectionPlane`` cuts (``fill={"pattern": "layers"}``), and pre-wiring 1-click ``SavedView`` tabs across ``01_Overview``, ``02_Sections``, and ``03_Audits``. After sign-off, hand off compact render bundles to cloud GPUs (``render-ops``) across two lanes: **Lane A** (IngeTrazo Render Studio + ``croquis_engine``) and **Lane B** (Fabrica 3D solid-section shaders & QHD sweeps), keeping Tier-2 caches out of Git.

   **Verification Gate**
      Round-trip ``.igz`` reload preserves ``layer_folders``, ``scene_folders``, ``section_planes``, and valid ``SavedView`` UID references; cloud pods tear down cleanly; ``projects/*/outputs/`` stays git-ignored.

   **Vocabulary**
      *Early Inspection Pack* · *1-Click SavedView Tab* · *Dual-Lane Cloud Cycles* · *Three-Tier Artifact Collection*
