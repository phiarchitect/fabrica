:type: lesson
:order: 25
:kicker: Fabrica Cabin Systems · Master Builder Clerk
:excerpt: Anchor exterior framing to the chalk line, grow outer sheathing outward past interior tees, unfold discrete studs and 3-stud junctions, and keep Fundamental Plan Geometry separate from Structure Kits.
:card_image: _static/cabin-systems/stage_3_wall_framing.png

===========================================================================
Sequential Multi-Layer Framing Edges, Junctions & Outer vs. Inner Shells
===========================================================================

.. rubric:: Chalk Perimeter Invariant. Core Inward. Weather Shells Outward. Room Shells Inside.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:cabin-systems``

   **Workshop Role**
      :doc:`Master Builder Clerk </workshop/master-builder>`

   **Process Rule**
      Anchor exterior structure to the foundation chalk perimeter (core growing inward, continuous outer sheathing/XPS shells growing outward and lapping the rim joist to the mudsill); unfold discrete studs, 3-stud insulated California corners, 3-stud U-channel tees (zero solid blocks), flush interlocking double top plates, and bearing headers/jacks vs. flat non-bearing head nailers; wrap interior finishes room-by-room inside derived cavities; and decouple material-neutral **Fundamental Plan Geometry** (lines, inward sides, bearing/non-bearing roles, topological ``abut`` line IDs, derived room loops, and ``8 in. / 16 in.`` common modular anchors) from swappable **Structure Kits** (``2x6`` wood frame vs. ``8 in.`` running-bond CMU block).

   **Verification Gate**
      ``unpaired_edges == 0`` across all 355+ unfolded framing, foundation, roof, and shell solids, flush ``Z = wall_h`` interlocking double top plates, and zero solid intersection blocks.

   **Vocabulary**
      *Dual Framing Edges* · *3-Stud U-Channel Tee* · *Continuous Outer vs. Room Inner Shells* · *Material-Neutral Plan Geometry*
