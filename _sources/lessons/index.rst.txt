:navigation: header
:order: 18
:nav_title: Lessons

==============================
Processes & Lessons Learned
==============================

.. rubric:: Instrumental Ledger Distilled from Mount Angel, GOR-9, and Maker — Building Our Architectural Language

``phiarchitect/fabrica`` serves as the **instrumental anchor** for all new design and analysis projects under **phi ARCHITECT**. Following Douglas Engelbart's **C-Activity** discipline (:ref:`[3b10u] <ahi-3b10u>` — *distilling working sessions into reusable methods and improved language*), every completed project deposits its durable workflows, anti-patterns, verification gates, and sharpened terms here.

Active Instrumental Ledger
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 20 15 12 28 25

   * - Pattern / Lesson
     - Source Project
     - Clerk Role
     - Process Rule
     - Vocabulary Contributed
   * - **Single Working-Point Datum**
     - ``mountangel``
     - ``arch-survey``
     - Register all survey data, drawings, and parametric builders onto one 3D working point (e.g. ``WP #4``) with 2D SVG overlay proofs before extruding 3D faces.
     - *Working Point (Datum)*, *Registration Proof*, *Regulating Rays*
   * - **Cut-and-Try Overlay Convergence**
     - ``mountangel``
     - ``arch-model``
     - Resolve illegible or irregular existing geometry via multi-pass parametric test polygons over rotated grids rather than one-off coordinate guesses.
     - *Cut-and-Try Loop*, *Executable Thought Structure*
   * - **Hermeticity + Locked Cameras**
     - ``mountangel``
     - ``arch-render``
     - Pair topological ``unpaired == 0`` manifold checks with locked QHD camera suites, Red Poché sections, and heliodon sun studies to catch visual clashes.
     - *Hermeticity Gate*, *Locked Camera Suite*, *Red Poché Section*
   * - **Single-Graph Dual Output**
     - ``GOR-9``
     - ``arch-docent``
     - Compile native CAD/BIM (``.igz``/``.obj``), live MCP viewport updates, and zero-install WebGL2 inspection bundles from one Python scene graph.
     - *Design Manual*, *Dual-Output Scene Graph*, *Live Bridge Reload*
   * - **Modular Components & Materials**
     - ``phi-WORKS/maker``
     - ``arch-model``
     - Isolate reusable hardware modules and project-native ``.FCMat`` material cards from project scripts; derive mass, CoG, and cut lists parametrically.
     - *Component Module*, *Material Card*, *Parametric Takeoff*
   * - **Small 90° Webs Over Hollow Cutouts**
     - ``timber-tectonics-2026``
     - ``arch-model``
     - Decompose spatial shells into small tessellating triangles, squares, golden ``36°–72°–72°`` triangles, and deep straight ``90°`` shear webs rather than large vacuated rings (>90% CNC yield, ~100× bending stiffness).
     - *Depth-by-90° Shear Web*, *Zero-Waste Tessellation*, *Phyllotactic Parastichy Web*
   * - **Active-Bent Geodesic Ribbons & Rib-Formed Portals**
     - ``timber-tectonics-2026``
     - ``arch-model``
     - Unroll exact geodesic curvature ``κ_g(s)`` into flat ``1/2"`` plywood boomerang strips (``R_min >= 150t``, zero steaming) nested spoon-to-spoon on ``4 × 8 ft`` sheets, and form ADA entrances directly from crossing structural ribs.
     - *Active-Bent Geodesic Ribbon*, *Rib-Formed Entrance Arch*, *Flared Tree-Column Canopy*

How New Projects Feed Back into the Anchors
-------------------------------------------

When any new design, reconstruction, or architectural analysis project finishes a major milestone:

1. **Instrumental capture → ``fabrica``**: Record repeatable CAD/BIM/code/rendering methods, anti-patterns avoided, and verification gates in :mod:`phiarchitect.fabrica.lessons`, ``docsrc/lessons/``, and ``docsrc/log/``.
2. **Theoretical capture → ``holonica``**: Record deeper systems insights, physiological invariants, geometric unfolding canons, and new conceptual terms in ``phiarchitect/holonica``.
3. **Language refinement**: Update both glossaries so our prompt vocabulary grows sharper, shorter, and higher-leverage with every building we touch.
