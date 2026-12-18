:type: lesson
:order: 26
:kicker: Fabrica Cabin Systems · Codes & Quantities Clerk
:excerpt: Layer headless describe, multi-system load-path and modular lint checks, and locked blast-radius impact diffs over semantic opening anchors without rendering screenshots.
:card_image: _static/cabin-systems/stage_1_geometry_openings.png

===========================================================================
Headless Describe, Multi-System Linting & Locked Blast-Radius Impact Diffs
===========================================================================

.. rubric:: Anchor to Named Datums. Verify Load Paths in Text. Lock the Exterior Envelope.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:cabin-systems``

   **Workshop Role**
      :doc:`Codes & Quantities Clerk </workshop/codes-quantities>`

   **Process Rule**
      Combine foundational chalk/grid datums and semantic opening anchors (``grid_label``, ``stud_station``, ``bay_span_m`` center, door ``swing``) with a three-stage headless compiler loop (``describe``, ``lint``, ``impact``) verifying circulation reachability, net room finish areas, IRC R303 daylight ratios, vertical bearing load-path continuity down to footings/girders, floor joist span and parallel-partition backing joists, treated concrete sill contact, bearing header sizing vs. non-bearing over-framing, ``16 in.`` stud / ``8 in.`` masonry module alignment, MEP stud/joist bay awareness, and locked exterior invariance across interior partition shifts.

   **Verification Gate**
      Baseline compiles with ``0`` lint findings, injected structural/module faults emit deterministic ``E_*``/``W_*`` codes, and partition shifts pass ``impact(..., locked=...)`` with ``lock_violations == []``.

   **Vocabulary**
      *Headless Describe-Lint-Impact Loop* · *Semantic Opening Anchor* · *Vertical Load-Path Lint* · *Locked Blast-Radius Diff*
