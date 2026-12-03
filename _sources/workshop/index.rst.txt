:navigation: header
:order: 15
:nav_title: Workshop

==============================
The Augmented Architect Staff
==============================

.. rubric:: Organizing Human–Clerk Collaboration Across Five Grounded Architectural Roles

In October 1962, Douglas Engelbart observed that a lone knowledge worker gets trapped juggling nine concurrent roles (*policy maker, planner, specialist, clerk, janitor* — ``[2c5d1]``). Conventional CAD and BIM tools intensify that drag: the architect loses spatial flow fighting nested dialog boxes and manual sheet synchronization.

``fabrica`` restores the human architect to the **Executive & Eye-on-Truth** seat by decomposing architectural production into five specialized clerk roles — each anchored to concrete verification gates and Engelbart's 1962 loci:

.. list-table::
   :header-rows: 1
   :widths: 15 18 14 28 25

   * - Role Slug
     - Clerk Title
     - 1962 Loci
     - Responsibility
     - Verification Gate
   * - ``arch-survey``
     - **Surveyor Clerk**
     - ``[1a12]``, ``[1a13]``
     - Ingest terrain contours, utility tie points, and existing drawings onto one 3D working-point datum.
     - Registration proof overlays aligned within survey tolerance.
   * - ``arch-model``
     - **Master Builder Clerk**
     - ``[1a14]``, ``[1a15]``, ``[3b10t]``
     - Compile parametric assemblies, IFC tags, and FreeCAD fabrication hardware from Python specs.
     - Watertight 2-manifold solids (``unpaired == 0``) and valid IFC tagging.
   * - ``arch-code``
     - **Codes & Quantities Clerk**
     - ``[1a14]``, ``[1a17]``
     - Audit assemblies against building codes, egress, clearances, trade splits, and quantity takeoffs.
     - Zero uncovered requirements; deterministic trade schedules.
   * - ``arch-render``
     - **Lighting & Photography Clerk**
     - ``[1a16]``, ``[3b10t]``
     - Run heliodon solar/glare studies, Red Poché section cuts, and locked QHD camera suites.
     - Visual clash review across locked orthographic, section, and sun POVs.
   * - ``arch-docent``
     - **Docent & Manual Clerk**
     - ``[1a18]``, ``[3b10u]``
     - Publish the living Design Manual uniting WebGL2 3D, specs, print sheets, and rationale.
     - Zero-error Sphinx build and reproducible walkthroughs.

Toolchain Spine
---------------

Every workshop role plugs into existing, proven **phi ARCHITECT** tools rather than reinventing them:

- **IngeTrazo** (``phi-WORKS/ingetrazo``) — Push/pull 3D solid modeling, BIM/IFC tagging, live MCP bridge, section cuts, heliodon shadows, and honest quantity takeoffs.
- **Maker / FreeCAD** (``phi-WORKS/maker``) — Parametric fabrication components (`.FCStd`), project-native `.FCMat` material cards, mass and center-of-gravity verification.
- **PHOTON Publish & Studio** (``photon-platform/publish``, ``photon-platform/studio``) — Living Design Manuals, interactive web viewers, and 2560×1440 QHD architectural reviews.
