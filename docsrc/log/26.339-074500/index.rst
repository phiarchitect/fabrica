:type: log
:date: 26.339-074500
:author: phi ARCHITECT
:categories: process, augmented-architect, design-experiment
:tags: timber-tectonics-2026, dialogue, behind-the-scenes, code-generation, mcp, visual-review, phyllo-notch-node, arborea-90
:featured_image: _static/timber-tectonics-2026/phone/02_notched_node_exploded.png
:featured_image_alt: Solid 4-sided corner-slotted polygon connector and notched straight struts developed through human-AI architectural dialogue
:excerpt: How a single bounded studio brief became a live demonstration of the architect as orchestrator - tracing eight prompt-driven stages from PDF brief to solid 4-sided CNC connectors on a phone at the review, and opening the hood on code generation, MCP tools, deterministic rendering, and visual critique.

.. _timber-tectonics-2026-dialogue-story:

===============================================================================
The Architect as Orchestrator: Behind the Scenes of the *Tectonica* Dialogue
===============================================================================

.. rubric:: A Process Story for Fellow Architects - Code Generation, MCP, Deterministic Rendering, and Human-Led Iteration

Why Share This Story
--------------------

As I was working to instantiate the **Fabrica** project, I was also preparing to attend a special design review with architecture students from the **University of Oregon** and **Oregon State University**. They were challenged to design a reusable pavilion made primarily with plywood (``<= 20`` sheets) and a CNC machine, to be fabricated both here in Oregon (Philomath City Council Chambers) and in Lima, Peru (LIMINAL Festival).

I felt those straightforward, concrete requirements would make a good first test for **Fabrica** - whose broader mission is facilitating the transformation of real-world requirements into physical form with the help of agentic AI and scriptable modeling tools like **IngeTrazo** and FreeCAD. So I handed over the PDF brief and prompted my way to some very interesting results. Below is the summary of the thread where we pursued two different development styles. I started the afternoon before the meeting, but did most of the interaction with the agent in the early morning before walking in. The experience was extraordinary, watching ideas take shape.

I want to say my little adventure with the requirements for the project gave me a deep appreciation for the results developed by the students. **Great job.**

Throughout this thread, **there was no part of this project I was not a part of.** Architects have always been **integrators and orchestrators** - directing consultants, structural engineers, model makers, fabricators, and BIM tools. This is simply another instrument in the orchestrator's hand.

Rather than describing that collaboration in the abstract, this log traces **the actual dialogue in eight collapsed stages**, demarcated by summaries of my own prompts, showing what happened **behind the scenes** and how each investigation clarified the work.

---

What Actually Runs Behind the Scenes
------------------------------------

Before walking through the eight stages, it helps to open the hood. **Not a single architectural render in this project came from a diffusion or text-to-image AI model.** Every picture is a deterministic 3D projection computed straight from exact Python geometry and verified against physical fabrication constraints:

.. raw:: html

   <div id="tectonica-workflow" style="margin: 1.5rem auto; padding: 1.25rem; background: #1a1c20; border: 1px solid #32363f; border-radius: 10px; overflow-x: auto; text-align: center;"></div>
   <script type="module">
     import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
     mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'loose' });
     const graphDef = `flowchart TD
       A["Architect as Orchestrator<br/>PDF Brief, Geometric Intuition &amp; Boxed Visual Critique"]:::human
       B["Executable Code Generation (Python 3.13)<br/>9-Gate Constraint Engine (tectonics.py + pytest)<br/>12 Parametric 3D Builders + geometor Libraries"]:::code
       C["Deterministic 3D Output (Zero AI Pixel Guessing)<br/>15 Exported .obj/.mtl Meshes + JSON Scorecard<br/>Sunlit Z-Buffered PNGs (Cast Shadows + 9 ft Datum)"]:::render
       D["Stage 1 Review: Agent Multimodal Vision<br/>Reads Back PNGs - Catches Floating Parts &amp; Clipped Text"]:::check
       E["Stage 2 Review: Architect Eye-on-Truth<br/>Zooms In &amp; Annotates Exact Regions on Renders"]:::human
       F["MCP &amp; Live Publishing Pipeline<br/>clerk + publish (Sphinx) + GitHub Actions<br/>Live HTTPS Phone Deck &amp; Log (~45s)"]:::mcp
       G["Fabrica BIM / Fabrication Graduation<br/>IngeTrazo MCP (BIM/IFC) &amp; FreeCAD maker"]:::cad

       A --> B
       B --> C
       C --> D
       D -- "Fix &amp; Re-Render" --> B
       D --> E
       E -- "Next Cut-and-Try Turn" --> A
       E --> F
       C -. "Ready for Full BIM / CNC" .-> G

       classDef human fill:#5b3d28,stroke:#e5b870,stroke-width:2px,color:#f5efe4
       classDef code fill:#252a33,stroke:#88a4c8,stroke-width:1.5px,color:#ece8df
       classDef render fill:#2d3129,stroke:#a8c686,stroke-width:1.5px,color:#ece8df
       classDef check fill:#352c26,stroke:#d9a066,stroke-width:1.5px,color:#f5efe4
       classDef mcp fill:#1f332c,stroke:#4cc38a,stroke-width:2px,color:#e9f7f0
       classDef cad fill:#24262c,stroke:#7e8594,stroke-dasharray:5 5,color:#cfc9bd
     `;
     const { svg } = await mermaid.render('tectonica-workflow-svg', graphDef);
     document.getElementById('tectonica-workflow').innerHTML = svg;
   </script>

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Layer
     - How It Operated Behind the Scenes
   * - **Code Generation**
     - Instead of dragging vertices in a GUI, every tectonic idea was written as reproducible Python 3.13 code (``12`` parametric builders, ``13`` evaluated schemes in ``scorecard.json``, ``15`` exported ``.obj`` meshes), importing exact polyhedra from ``geometor.polyhedra`` and golden-angle spirals from ``geometor.phyllotaxis``.
   * - **MCP (Model Context Protocol)**
     - MCP servers act as structured bridges so the AI works directly with workspace tools instead of living isolated in chat. During this sprint, ``clerk`` handled repo scaffolding and workspace health checks while ``publish`` compiled Sphinx documentation, chronological log collections, and GitHub Actions Pages deployments. In the broader ``fabrica`` workshop, the ``ingetrazo`` MCP server (``phi-WORKS/ingetrazo``) and FreeCAD ``maker`` sit right beside them for full BIM/IFC buildings - for this rapid conceptual sprint, lightweight standalone Python rendering gave 5-second iteration speed while keeping exact ``.obj`` geometry ready for CAD graduation.
   * - **Deterministic Image Generation**
     - Every image was rasterized directly from the exact 3D triangles of the Python model (``renderer.py``) with analytical cast ground shadows, a ``1.73 m`` human scale figure, and a dashed red ``9'-0"`` Philomath ceiling datum. What appears in the image matches the sheet takeoff and 3D mesh 1-to-1.
   * - **Two-Stage Visual Review**
     - After every run, the agent inspected its own output PNGs via multimodal vision - catching floating pieces, clipped text, and misoriented joints - before presenting plates for human review, where I annotated specific image regions directly to challenge structure, material waste, and craft.
   * - **Versioned Iteration**
     - Every turning point was linted, tested, committed to Git (``8`` sprint commits from ``b3734bc`` to ``382543d``), logged chronologically in ``docsrc/log/``, and pushed straight to an HTTPS mobile review deck.

---

Stage 1 - Handing Over the Brief & Establishing Ground Rules
------------------------------------------------------------

   *"I'm attending a student review tomorrow - here's the brief PDF, I haven't even read it yet. Let's use this simple scope to experiment with our process. Start shaping ideas around polyhedra and show me renderings as we go."*

**Behind the Scenes**: The clerk read the 3-page UO ARCH 484/584 PDF directly and - *before generating a single piece of geometry* - wrote an executable 9-gate verification engine (``src/phiarchitect/fabrica/tectonics.py`` with ``pytest`` tests). That code encoded every real constraint from the brief: ``<= 20`` ``4 × 8 ft`` plywood sheets, dual-country caliper (US ``18.25 mm`` vs. Lima ``18.0 mm``), ``15–20 m²`` footprint, Philomath ``9'-0"`` and Lima ``3.0 m`` ceiling caps, 2025 Ford Transit cargo bay pack-out, ``<= 45 kg`` two-person lift modules, ADA clearance, and zero floor anchors. Only then did it write ``polyhedral_kits.py`` (pulling exact solids from ``geometor.polyhedra``) and ``renderer.py`` to produce sunlit architectural plates and ``.obj`` exports.

**Investigation & Clarification**: Three hollow polyhedral frames (*Rhombica*, *Corpus Vacuum*, *Kelvin Arch*) passed all nine numeric gates (``13–15/20`` sheets). During its own visual verification pass, the agent caught and fixed floating lower hexagons and bulky dihedral splines - yet the moment I looked at the rendered triptych, a deeper tectonic truth jumped off the page.

.. image:: /_static/timber-tectonics-2026/render_04_triptych_comparison.png
   :alt: Iteration 1 baseline hollow polyhedral frames Rhombica, Corpus Vacuum, and Kelvin Arch
   :align: center

| *Stage 1 output - Three technically compliant polyhedral frames (``13–15`` sheets, ``68–75%`` yield) whose hollow cutouts immediately revealed unacceptable plywood waste.*

---

Stage 2 - Calling Out Waste & Pivoting to Small 90° Kits and Phyllotactic Webs
------------------------------------------------------------------------------

   *"These are wasteful designs. Let's think about kits of smaller pieces fitting together - connecting at 90° on their corners like regular triangles, squares, and pentagonal triangles - and phyllotactic webs. Log our progress as we go."*

**Behind the Scenes**: That single architectural critique threw out large vacuated polygonal frames entirely. In ``cellular_phyllo_kits.py``, the clerk switched to small tessellating polygons, deep edge-on ``90°`` shear webs, and opposing Fibonacci spirals driven by ``geometor.phyllotaxis`` (golden divergence ``137.508°``). We also started writing structured RST progress logs under ``docsrc/log/``, compiling the site locally via ``publish``.

**Investigation & Clarification**: Turning flat ``18 mm`` plywood edge-on (``190 mm`` deep) raised out-of-plane bending stiffness roughly ``100×`` while cutting sheet waste dramatically - jumping CNC utilization from ``~70%`` past ``92%`` (``10–12/20`` sheets). Auditing the generated plate caught an over-optimistic ``101%`` yield bug on 11 sheets (corrected honestly to 12) and trimmed a stray portal rib stub.

.. image:: /_static/timber-tectonics-2026/render_09_zero_waste_nesting.png
   :alt: Zero-waste 4x8 ft CNC nesting proof at 92-95 percent sheet yield and pure 90-degree joint anatomy
   :align: center

| *Stage 2 output - Decomposing curved shells into small tessellating polygons and straight ``90°`` webs pushed ``4 × 8 ft`` sheet yield past ``92%`` with zero compound-angle bevels.*

---

Stage 3 - Stripping Back to Pure Corner 90° Polygons & Closing the Crown
------------------------------------------------------------------------

   *"Forget the benches for now. Imagine triangles and squares connecting strictly at their corners at 90°, and keep pushing the opposing-spiral phyllo web. This lotus form is great - [boxing the open crown on the render] - but it needs to come together at the top."*

**Behind the Scenes**: Setting furniture aside isolated pure structure. Across ``corner90_kits.py``, ``phyllo_pure_web.py``, and ``closed_lotus90.py``, the code enforced an algebraic orthogonality gate (``|n_A · n_B| < 1e-6``, exact ``90.000°``) at every polygon corner slot and added binary-search ellipse clipping so ``13 CW × 21 CCW`` opposing spirals landed flush into doorways.

**Investigation & Clarification**: Three lean, bench-free studies emerged: ``VERTEX-90`` (built from only two repeating tile shapes in ``9/20`` sheets, ``0`` bolts), ``PHYLLO-WEB PURE`` (``8/20`` sheets), and - answering my boxed visual annotation on the open top of the lotus render - ``CLOSED LOTUS-90``, which unified all eight golden-triangle and square ribs into a two-tier ``90°`` octagram star keystone using **only 3 of 20 plywood sheets** (``19.1 m²``, ``0`` bolts, ``9/9 PASS``).

.. image:: /_static/timber-tectonics-2026/phone/16_corner90_closeup.png
   :alt: Macro study of triangles, squares, and golden triangles interlocking at exact 90 degrees on their corners
   :align: center

.. image:: /_static/timber-tectonics-2026/phone/11_lotus90_persp.png
   :alt: CLOSED LOTUS-90 8-rib golden-triangle and square pavilion unified at the octagram crown in 3 plywood sheets
   :align: center

| *Stage 3 outputs - Pure ``90.0°`` corner-bisector joinery (top) scaled into ``CLOSED LOTUS-90`` (bottom), closing the boxed open top into an octagram keystone on only ``3 / 20`` sheets.*

---

Stage 4 - Two Parallel Forks: Bending the Ribs & Growing Branched 90° Columns
-----------------------------------------------------------------------------

   *"On the phyllo dome, how can we shape the ribs so we're bending them to curve, and let's see if the entrance can work with the ribs? On the 90° polygons, let's look at making columns that widen at the bottom for stability - connecting to adjoining columns - and bridge across the top to make a canopy. Also, I don't see our log entries showing up in ``docsrc``."*

**Behind the Scenes**: This exchange split our study cleanly into **two parallel architectural lineages** - while also exposing a real publishing workflow bug:

1. **Phyllo Fork (``phyllo_bend_ribs.py``)**: Computed differential geometry along every 3D spiral, separating normal curvature ``κ_n`` (verifying cold-bent ``1/2"`` plywood ``R_min = 2.05 m >= 150t``, zero steaming) from geodesic curvature ``κ_g(s)``, then integrating ``θ_2D(s) = ∫ κ_g(s) ds`` to unroll exact flat CNC boomerang strips nested spoon-to-spoon on ``8/20`` sheets. Twin double-laminated crossing spirals naturally framed a pointed ``2.27 m`` Gothic ADA arch with zero chopped ends.
2. **Polygon Column-and-Canopy Fork (``arborea90_canopy.py``)**: Built four flared pure-``90°`` tree-columns whose widened dark buttress roots linked adjoining flank columns along the floor while spreading capitals bridged overhead into a canopy. During agent vision inspection, detached inner coffer triangles and odd/even grid parity mismatches stood out immediately - rebuilding the canopy onto an **even-hub / odd-web ``3 × 3`` lattice** with inverted golden-triangle capital pins eliminated every floating piece (``8/20`` sheets, ``19.8 m²``, ``0`` site bolts).
3. **Log Publishing Fix (``publish`` + Git)**: Investigating why the log page looked stale revealed two root causes: incremental Sphinx builds were not refreshing the ``.. collection::`` grid in ``docs/log/index.html``, and three local commits had not yet been pushed to GitHub. Running ``publish clean`` + ``publish build`` + ``git push`` brought the full chronological log online.

.. image:: /_static/timber-tectonics-2026/phone/07_phyllo_bend_persp.png
   :alt: PHYLLO-BEND active-bent curved plywood ribbons with twin crossing ribs forming a natural pointed entrance arch
   :align: center

.. image:: /_static/timber-tectonics-2026/phone/09_arborea90_persp.png
   :alt: ARBOREA-90 four flared 90-degree polygon columns with linked floor roots bridging into a continuous canopy
   :align: center

| *Stage 4 outputs - Branch A: cold-bent geodesic ribbons with rib-formed Gothic portals (top, ``8`` sheets). Branch B: flared ``90°`` polygon columns bridging into a canopy (bottom, ``8`` sheets, ``0`` bolts) - a rigid column-with-branches direction that proved strikingly close to the students' own structural approach.*

---

Stage 5 - Testing Crossing Tectonics & Getting Pics Onto a Phone
----------------------------------------------------------------

   *"Let's try two variations on the bent-rib dome: one where the ribs are vertical and interlock at the crossing, and another where each rib is a short piece fitting into connectors cut to just the right angles at each crossing node. And I'd like to show some of these pics on my phone."*

**Behind the Scenes**: In ``phyllo_variations.py``, the dome's exact ``16``-fold rotational symmetry revealed a major fabrication win: every crossing node on a given latitude ring shares the exact same crossing angle, collapsing all ``74`` crossing hubs down to **only 5 unique CNC ring templates** (``N1: 41.3°``, ``N2: 52.1°``, ``N3: 59.5°``, ``N4: 64.0°``, ``N5: 66.4°``). Two full ``18.25 mm`` US / ``18.0 mm`` Lima variations were built and scored:

- **``PHYLLO-DEEP-LAP``**: Continuous ``145 mm`` deep vertical edge-on ribs notched ``50/50`` to lock flush top-and-bottom (``11/20`` sheets, ``9/9 PASS``).
- **``PHYLLO-NODE-KIT``**: ``168`` short straight rectangular struts (``~95%`` straight-strip nesting!) slotting into twin-plate walnut hubs (``10/20`` sheets, ``9/9 PASS``).

For mobile review, we created ``phone.html`` and ``docsrc/gallery/`` and verified ``fabrica``'s GitHub Actions workflow auto-deployed live HTTPS pages to ``phiarchitect.github.io/fabrica`` in ~45 seconds.

.. image:: /_static/timber-tectonics-2026/render_29_iter7_variations_diptych.png
   :alt: Side-by-side comparison of PHYLLO-DEEP-LAP vertical interlocking ribs and PHYLLO-NODE-KIT short straight struts with custom-angle node hubs
   :align: center

| *Stage 5 output - Identical ``16 × 16`` rib-formed arch dome realized via continuous ``145 mm`` vertical half-laps (left) vs. short straight struts with exact-angle crossing hubs (right).*

---

Stage 6 - Unifying Both Grammars Into Single-Plate 90° Notched Connectors
-------------------------------------------------------------------------

   *"I see the connectors as notched intersections - much like the triangle and square connections."*

**Behind the Scenes**: That observation bridged our two design branches cleanly. In ``phyllo_notched_nodes.py``, the twin-plate sandwich hubs and dowel pins disappeared completely, replaced by **one single flat ``18.25 mm`` connector plate** tangent to the dome at every crossing. Each short vertical straight bar receives a mid-depth end half-lap slot that slides straight onto the connector plate's radial slot at **exact ``90.000°``** (``|n_hub · n_bar| = 0.000``), with a slight in-plane slot tilt on the bar end encoding the dome's meridian curvature on a standard 3-axis CNC router - **zero bolts, zero pins, zero double plates**.

**Investigation & Clarification**: Cutting hub plates in half lowered the entire ``19.3 m²`` pavilion to ``9/20`` sheets with zero metal hardware, and exploded + locked 3D macro views made the click-together puzzle logic readable at a glance.

---

Stage 7 - Tuning for the Room: Phone Ergonomics & Short-Strut Close-Ups
-----------------------------------------------------------------------

   *"Pick images that fit on a phone better - not sure swipe works, I may want to pinch-zoom. Give me more shots on the short struts."*

**Behind the Scenes**: Opening the first phone gallery on a real handset immediately exposed two UX flaws: wide ``2.6:1`` desktop diptychs shrank into tiny strips on portrait screens, and custom JavaScript touch-swipe handlers fought native OS pinch-to-zoom. We wrote ``make_phone_plates.py`` (cropping away desktop title bars and diptychs into ``~5:4`` single-subject mobile plates) and ``render_short_struts_phone_pack.py`` (six dedicated short-strut views: standing-inside look-up, threshold close-up, side elevation, overhead plan, 4-node diamond bay zoom, and a ``4 × 8 ft`` CNC nesting sheet), then rewrote ``phone.html`` with zero swipe hijacking and 100% native pinch-zoom plus raw full-res links.

**Investigation & Clarification**: The agent's vision check caught an unnecessary corner sky-patch artifact and shifted the threshold camera clear of the scale figure. Better still, zooming closely into those six fresh short-strut plates immediately triggered the three most decisive craft critiques of the entire sprint.

---

Stage 8 - Three Rapid Craft Critiques Walking Out the Door
----------------------------------------------------------

   *"[Boxing a connector in the interior look-up] What are the lines along the connectors? ... [Boxing the top ring in the overhead plan] No way to make this ring at the top - use connectors and struts. ... On the connectors, don't carve out the V between struts - some are too thin; make them a 4-sided polygon connecting at the corners. Heading to the meeting - push when ready."*

**Behind the Scenes & Clarification**: In the final 15 minutes before the meeting, three sharp human catches transformed a promising prototype into a genuinely buildable CNC timber kit:

1. **The Stray Lines Along the Connectors**: Traced in seconds to a two-line vertex mismatch in ``_build_notched_star_2d()`` where the ink perimeter outline jumped straight across empty air from outer arm tip to valley instead of hugging the slot cheek base - fixed cleanly across every render.
2. **Eliminating the Impossible Bent Top Ring**: Removed the curved cylindrical top drum completely and replaced it with a **16-sided faceted compression oculus (``N0``)** built strictly from **16 short straight notched bars and 16 identical single-plate crown connectors** - eliminating the last bent component in the entire dome.
3. **Solid 4-Sided Corner-Slotted Polygons (Zero Thin Fingers)**: Removing the carved V-notches between struts unlocked an unexpected geometric gift - on rings ``N1–N5``, a solid 4-sided polygon connecting the four equal-reach strut corners is literally a **pure rectangle** (``271 × 102 mm`` → ``242 × 159 mm``) whose diagonals lock the exact crossing angles (``41.3°–66.4°``). That single change gave thick plywood shear cheeks around every slot, simplified CNC toolpaths, and enabled ``>92%`` edge-to-edge rectangular nesting (``184`` straight notched bars + ``90`` solid 4-gon connectors across **9 / 20 sheets**, ``30.4 kg`` max crate, ``0`` hardware, ``9/9 PASS`` on both US and Lima stock).
4. **Live on the Phone**: Re-ran all renders, verified the cleaned plates visually, ran ``publish build`` (``0`` warnings), committed (``382543d``), and pushed to GitHub Pages - updating live on my phone as I walked into the review.

.. image:: /_static/timber-tectonics-2026/phone/02_notched_node_exploded.png
   :alt: Exploded 90-degree solid 4-sided rectangular walnut connector and four notched straight vertical struts
   :align: center

.. image:: /_static/timber-tectonics-2026/phone/01e_notchnode_overhead_plan.png
   :alt: Overhead plan of PHYLLO-NOTCH-NODE showing the faceted 16-gon compression oculus built strictly from straight struts and N0 crown connectors
   :align: center

.. image:: /_static/timber-tectonics-2026/phone/04_notched_node_templates.png
   :alt: All six solid 4-sided corner-slotted polygon connector templates N0 crown quad through N5 rectangle
   :align: center

.. image:: /_static/timber-tectonics-2026/phone/01f_notchnode_diamond_bay_zoom.png
   :alt: Close-up architectural zoom on four adjacent solid rectangular walnut connectors and straight notched struts forming a curved dome bay
   :align: center

| *Stage 8 outputs - Top to bottom: exploded solid 4-gon corner-slotted connector (zero thin V-fingers), faceted 16-gon strut-and-connector crown (zero bent parts), all six flat CNC templates ``N0–N5``, and a close-up diamond bay showing straight bars weaving a curved shell.*

---

Takeaway for Architects - And What Comes Next
---------------------------------------------

Looking back over those eight stages, the lesson for fellow architects is straightforward: **nothing in this workflow replaced architectural judgment.** Every rejection of waste, every demand for buildable joinery, every catch of an impossible bent ring or fragile cheek width, and even how the images needed to feel on a phone in a critique room came directly from human eyes and craft instinct. What the AI clerk changed was the **cost of testing an idea honestly** - compressing days of parametric geometry, dual-country sheet takeoffs, multi-angle rendering, bug fixing, and mobile publishing into a live, versioned dialogue.

We spent much of that sprint refining the opposing-spiral **phyllotactic** branch, yet the **pure-``90°`` polygon lineage** (``VERTEX-90`` → ``CLOSED LOTUS-90`` → ``ARBOREA-90``) surfaced something equally compelling: **a rigid column with branches bridging overhead into a canopy** - which aligns directly with the structural direction the UO and OSU students themselves are pursuing. That rigid branched-column polygon study is where our *Tectonica* exploration picks up next.

A Note on Context: Not a Cold Start
-----------------------------------

One important caveat for any architect reading this: **this was not a cold start.** Moving from a raw PDF brief to 13 scored structural schemes, 15 CAD meshes, and a live phone review deck in a single morning was only possible because we have been steadily building and perfecting our tools and processes beforehand - our symbolic geometry libraries (``geometor``), our publishing and repository tooling (``photon-platform/clerk`` and ``publish``), our scriptable CAD/BIM stack (``IngeTrazo`` and FreeCAD ``maker``), and the human–clerk workshop discipline refined through earlier reconstructions like Alvar Aalto's Mount Angel Abbey Library. The speed of the morning was the compounding payoff of investing in the craft of the workshop itself.

Related Artifacts & Technical Logs
----------------------------------

- **Live Mobile Review Deck**: `Open Phone Deck (Pinch-Zoom Ready) <../../_static/timber-tectonics-2026/phone.html>`_ · :doc:`../../gallery/index`
- **Technical Iteration Logs**: :doc:`../26.338-025000/index` (Iter 1–2) · :doc:`../26.338-032500/index` (Iter 3–4 & Lotus-90) · :doc:`../26.338-043000/index` (Iter 5–6) · :doc:`../26.338-083500/index` (Iter 7) · :doc:`../26.338-090000/index` (Iter 8)
- **Workshop Charter & Reusable Lessons**: :doc:`../../workshop/index` · :doc:`../../lessons/index`
