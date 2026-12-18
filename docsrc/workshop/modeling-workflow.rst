==========================================================
Fabrica Modeling, Inspection & Cloud-Cycles Workflow Guide
==========================================================

.. rubric:: Foundation First. Inspect Early in IngeTrazo. Render Heavy in the Cloud.

**Fabrica** unifies architectural modeling around a single parametric Python specification that compiles cleanly into **IngeTrazo**, **FreeCAD (Maker)**, **interactive WebGL2**, and **cloud Cycles** without geometry drift or duplicate material constants.

.. contents:: Workflow Sections
   :local:
   :depth: 2

---

Five-Stage Execution Pipeline
-----------------------------

1. **Stage 0 — Foundation Spec (``phiarchitect.fabrica``)**
   Define the project strictly from :class:`~phiarchitect.fabrica.foundation.DatumGrid` structural axes, named :class:`~phiarchitect.fabrica.foundation.ParameterSet` variables, closed :class:`~phiarchitect.fabrica.foundation.Sketch2D` profiles (counter-clockwise outer loops + clockwise inner voids), and push-pull :class:`~phiarchitect.fabrica.foundation.SolidOp` operations bound to :class:`~phiarchitect.fabrica.materials.SolidMaterialSpec` cards.

   *Verification gate:* ``unpaired_edges == 0`` on every solid plus deterministic analytical volume, surface area, mass, and embodied carbon totals.

2. **Stage 1 — Early Interactive Inspection in IngeTrazo (Primary Design Gate)**
   Immediately after Stage 0 compiles, emit an **IngeTrazo Early Inspection Pack** (``.igz`` + ``.igmat``) using :func:`~phiarchitect.fabrica.ingetrazo_kit.add_foundation_datum_layers`, :func:`~phiarchitect.fabrica.ingetrazo_kit.scaffold_material_layers`, and :func:`~phiarchitect.fabrica.ingetrazo_kit.attach_inspection_pack`. Review proportions, junctions, thermal continuity, and section hatches directly in IngeTrazo ``v0.6.5.1`` before committing to expensive raytracing, optionally alongside the live zero-install WebGL2 Section Explorer.

3. **Stage 2 — Fabrication B-Rep Verification (FreeCAD ``1.1.3`` / ``maker``)**
   When hardware fasteners, CNC joinery clearances, STEP exchange, or OpenCASCADE mass/CoG sign-off are required, compile the same ``FoundationModel`` into parametric ``App::VarSet`` + ``Sketcher::SketchObject`` + ``Part::Extrusion`` ``.FCStd`` assemblies and ``.FCMat`` cards.

4. **Stage 3 — Local Draft -> Dual-Lane Cloud Cycles (``render-ops``)**
   Run cheap local sanity passes first (IngeTrazo OpenGL viewport snaps at ~1 s/frame, WebGL2 at 60 fps, or 16–32 sample Cycles lookdev checks), then dispatch compact render bundles (~5–25 MB) to cloud GPUs (Colab G4/L4 or Runpod RTX 4090/5090 / L40S) via ``render-ops``.

5. **Stage 4 — Artifact Promotion & Living Documentation (``publish``)**
   Reconcile cross-engine metrics into ``metrics_report.json`` (``<= 0.50%`` gate, achieving ``< 0.04%`` in the material-sections study), promote curated web-ready plates into ``docsrc/_static/<project>/``, add gallery decks and distilled lessons in :mod:`phiarchitect.fabrica.lessons`, and compile with ``publish build``.

---

Stage 1 Contract: IngeTrazo Early Inspection Pack
-------------------------------------------------

Rather than opening raw untagged geometry, every Fabrica `.igz` delivers a structured workspace ready for one-click exploration:

.. list-table:: IngeTrazo ``v0.6.5.1`` Inspection Pack Structure
   :header-rows: 1
   :widths: 22 32 46

   * - Component
     - Standard Names / Folders
     - Purpose During Early Design Review
   * - **Layer Folder ``00_Foundation``**
     - ``00_Foundation_Datums`` (center, locked), ``00_Foundation_Sketches`` (dashed, locked)
     - Inspect datum gridlines, elevation frames, and 2D push-pull footprint loops under or without solids.
   * - **Layer Folder ``01_Materials``**
     - One ``Mat_<slug>`` layer per :class:`~phiarchitect.fabrica.materials.SolidMaterialSpec`
     - Pre-wired with native ``core.hatches`` pattern, ink color, ground tint, and ``cut_weight`` for independent system toggles and ``fill={"pattern": "layers"}`` section hatching.
   * - **Preset ``SectionPlane`` Cuts**
     - ``A-A`` (longitudinal/envelope), ``B-B`` (frame/cross), ``C-C`` (horizontal plan), ``D-D`` (oblique 3D cutaway)
     - Pre-positioned display cuts with layer hatches enabled; deactivated on file open so the model starts unclipped.
   * - **Scene Folder ``01_Overview``**
     - ``01_Iso_Overview``, ``01b_Iso_With_Sketches``
     - One-click perspective views with SSAO and NOAA June shadows, either clean or overlaid with foundation sketches.
   * - **Scene Folder ``02_Sections``**
     - ``02_<sym>_<cut>``, ``03_<sym>_Sketch``
     - Each tab activates its ``SectionPlane`` UID, frames the cut, and restores either shaded+hatches or ``hand_drawn`` sketch ink style.
   * - **Scene Folder ``03_Audits``**
     - ``07_Foundation_Sketches``, ``08_Structure_Only``, ``09_Thermal_Envelope``
     - Instant visibility isolation of sketches only, structural frame/foundation, or rigid insulation & glazing continuity.

---

Dual-Lane Cloud Cycles Handoff
------------------------------

Production Cycles runs split cleanly across two complementary cloud lanes orchestrated through the ``remote-render`` workflow and ``render-ops`` subagent:

.. list-table:: Dual-Lane Cloud GPU Render Strategy
   :header-rows: 1
   :widths: 18 38 44

   * - Lane
     - Payload & Engine
     - Ideal Deliverables & Advantages
   * - **Lane A: Render Studio**
     - ``.igz`` + ``fabrica_architectural_solids.igmat`` + ``job.json`` + IngeTrazo ``render_studio`` (``studio_scene.py`` + ``croquis_engine``)
     - Architectural lighting presets (``clear``, ``golden_hour``, ``white_model``, ``overcast``, ``interior``, ``night``), ``Material.render`` channels (``edge_radius``, ``brushed``, ``coat``, ``thin``), and ~4s ink outlines faithful to the IngeTrazo scene.
   * - **Lane B: 3D Solid Section**
     - ``scene.json`` + custom procedural Blender script (``build_blender_sections.py``) with ``EXACT`` Boolean cutters & object-space grain/aggregate shaders
     - Hero close-up material section cuts displaying true internal end-grain rings (aligned to ``grain_axis``), CLT cross-plies, concrete aggregate, and **binary-halving 30 fps QHD animation sweeps** (``stride 4 -> 2 -> 1``, ``--resume`` checkpoints, remote Pod MP4 encode, mandatory GPU teardown).

---

Strict Three-Tier Artifact Collection Policy
--------------------------------------------

Heavy CAD binaries and multi-megabyte raw render directories must not bloat Git history, while curated proofs and reproducible definitions must remain versioned:

.. list-table:: Three-Tier Artifact Storage Contract
   :header-rows: 1
   :widths: 20 34 16 30

   * - Tier
     - Location
     - Git Tracked
     - Contents & Purpose
   * - **Tier 1: Source & Curated Proofs**
     - ``src/phiarchitect/fabrica/``, ``projects/<slug>/*.py``, ``projects/<slug>/materials/``, ``projects/<slug>/metrics_report.json``, ``projects/<slug>/COMPARISON.md``, ``docsrc/_static/<slug>/``
     - **Yes**
     - Single-source foundation specs, ``.igmat`` / ``.FCMat`` cards, reconciled cross-engine takeoffs, comparison reports, and curated web-ready PNG plates for Sphinx docs & Git Snapshot Archaeology.
   * - **Tier 2: Local Build Cache**
     - ``projects/<slug>/outputs/``, ``projects/<slug>/viewer/``, ``projects/<slug>/renders/``, ``projects/<slug>/data/``
     - **No** (``.gitignore``)
     - Regenerable ``.igz``, ``.FCStd``, ``.blend``, ``.glb``, interactive ``scene.json`` caches, raw multi-engine PNG sweeps, and temporary Render Studio job trees.
   * - **Tier 3: Cloud Media Archive**
     - ``gdrive:PHOTON-MEDIA/<project>/`` (via ``studio`` / ``rclone``)
     - **No**
     - Production 4K / QHD Cycles stills, EXR passes, full ``2560x1440`` 30 fps MP4 masters, cloud frame checkpoints, and raw archival scans.

---

IngeTrazo ``v0.6.5.1`` Rendering Capabilities & Open Gaps
---------------------------------------------------------

Current verified capabilities tested in ``projects/material-sections/``:

- **Available now in OpenGL + Render Studio**: ``Capas 2.0`` foldered layers, native ``Layer.hatch`` fills across 60+ patterns, variable pixel ``section_cut_width``, GPU SSAO, NOAA solar shadows, ``hand_drawn`` sketch ink + hatched shadows, 1-click ``SavedView`` state round-tripping, and vendored ``render_studio`` (``v0.30.2``) with AgX grading, ``croquis_engine`` outlines, ``Material.render`` (15 channels), and ``Material.maps`` (`.pbr.json` auto-discovery).
- **Open upstream gaps handled via Dual-Lane handoff**: live OpenGL ``basic.frag`` does not yet shade ``Material.render`` / ``Material.maps`` textures at interactive framerates, and true 3D anisotropic solid-section grain shaders (orienting timber growth rings perpendicular to ``grain_axis``) still live in WebGL2 and Blender Lane B.
