:type: lesson
:order: 23
:kicker: Fabrica Material Lab · Lighting & Photography Clerk
:excerpt: Draw heavy section boundaries as single-pass flush screen-space ribbons (4.5 px outer vs 1.35 px seam) alongside CPU-analytic WebGL2 caps, IngeTrazo hatches, FreeCAD B-Rep cuts, and Blender Boolean 3D grain.
:card_image: _static/material-sections/webgl_junction_drafting_hatch.png

========================================================
Screen-Space Cut Lines & Multi-Engine Section Parity
========================================================

.. rubric:: Solid Pixel-Locked Ink Outside. Honest Material Texture Inside.

.. container:: spec-list

   **Source Project**
      ``phiarchitect/fabrica:material-sections``

   **Workshop Role**
      :doc:`Lighting & Photography Clerk </workshop/lighting-photography>`

   **Process Rule**
      Render architectural section cut outlines as single-pass flush screen-space extruded ribbons (``bias = 0.0``, clip-space depth nudge under ``LEQUAL``) that maintain exact constant pixel width under zoom and separate heavy outer section silhouettes (``4.5 px``) from thin interior material seams (``1.35 px``). Pair live CPU-analytic WebGL2 section caps (live ``cm^2`` cut area) and IngeTrazo layer hatches with FreeCAD B-Rep cuts and Blender ``EXACT`` Boolean 3D procedural volume shaders aligned to per-solid ``grain_axis``.

   **Verification Gate**
      Solid non-dashed outer cut silhouette verified at ``>= 2.5x`` browser zoom plus confirmed anisotropic Douglas Fir end-grain rings and CLT cross-plies in Blender Cycles renders.

   **Vocabulary**
      *Flush Screen-Space Cut Ribbon* · *CPU-Analytic Cap Slicer* · *Anisotropic Grain Axis* · *Solid-Cut Shader Parity*
