:type: log
:date: 26.340-173500
:author: phi ARCHITECT
:featured: 2
:categories: site-planning, architecture, lidar, ingetrazo, process
:tags: mount-angel, lidar, marion-county, webgl2, botany, building-refinement, aerial-tracing, fabrica
:featured_image: _static/mount-angel-site/mount_angel_broad_site_analysis.png
:featured_image_alt: 2x2 Mount Angel Abbey Butte broad-site 1m DOGAMI LiDAR, Marion County GIS, canopy height, and real-vs-synthetic bluff section plate
:excerpt: Applying Fabrica's site tools to the full 1.4 km × 1.2 km Mount Angel Abbey Butte (separate from the existing Library model) — revealing 293 ft of basalt relief, soils, NGS benchmarks, and why coarse LOD 1.5 buildings demand a structured hi-res aerial tracing & specimen-tree refinement workflow.

.. _mount-angel-broad-site-survey:

=====================================================================================
Mount Angel Abbey Butte: Broad-Site 1 m LiDAR Survey & Building Refinement Process
=====================================================================================

.. rubric:: Proving ``phiarchitect/fabrica`` Site Tools Across a 1.4 km Volcanic Butte — and Defining the Progressive Workflow from LOD 1.5 GIS Massing to Architectural-Grade Buildings & Specimen Trees

Why Survey the Broad Site Separately
------------------------------------

Before modifying anything in the existing detailed reconstruction (`phiarchitect/mountangel <https://github.com/phiarchitect/mountangel>`_), we ran **Fabrica**'s Oregon GIS, 1 m LiDAR, Willamette Valley botany, and WebGL2/IngeTrazo site tools across the full **Mount Angel Abbey Butte** inside a strictly isolated project directory (``projects/mount-angel-site/``).

The existing Library model covers a ``1,140 ft × 720 ft`` (``347 m × 219 m``) hilltop plateau using an analytical terrain curve. Expanding to a **`1,399 m × 1,204 m`** (``~415 acre``) authoritative survey anchored directly to **Working Point #3** (``45.0579° N, -122.7755° W``, UTM Zone 10N ``E = 517,676.20 m``, ``N = 4,989,406.90 m``, Reference North ``+26.81° CW``) puts Alvar Aalto's Library back into the real volcanic geography of the Willamette Valley.

.. image:: /_static/mount-angel-site/mount_angel_broad_site_analysis.png
   :alt: 2x2 Mount Angel Abbey Butte broad-site 1m DOGAMI LiDAR, Marion County GIS, canopy height, and real-vs-synthetic bluff section plate
   :align: center

| *Top-left: stitched Esri ortho with Marion County taxlots, 29 DOGAMI footprints, roadways, NGS benchmarks, and 10 m contours. Top-right: 1 m DOGAMI Bare-Earth DTM relief showing the NW–SE basalt ridge spine. Bottom-left: 1 m LiDAR Canopy Height Model (CHM). Bottom-right: Section A–A' through the Library comparing real 1 m LiDAR against the existing model's synthetic bluff curve.*

Authoritative Datasets Gathered
-------------------------------

.. list-table::
   :header-rows: 1
   :widths: 22 30 48

   * - Layer
     - Authoritative Source
     - Key Findings & Metrics
   * - **Bare-Earth DTM (1 m)**
     - Oregon DOGAMI LiDAR REST (``DIGITAL_TERRAIN_MODEL_MOSAIC``)
     - ``1,399 × 1,204`` float32, **100.0% valid** · ``194.8–487.4 ft`` (``59.4–148.6 m`` NAVD88) · **`292.7 ft` (`89.2 m`) vertical relief** · 99th-percentile slope ``28.4°``.
   * - **Highest-Hit DSM (1 m)**
     - Oregon DOGAMI LiDAR REST (``DIGITAL_SURFACE_MODEL_MOSAIC``)
     - **100.0% valid** · Max canopy height **`185.2 ft` (`56.4 m`)** on the NW old-growth nose · ``25.8%`` canopy cover ``> 5 m``.
   * - **Building Footprints**
     - Oregon DOGAMI Statewide Footprints (``ORBLD_ID``)
     - **29 footprints** (``18`` on Abbey hilltop campus, ``11`` valley/foothill) with ``ROOF_MEAN``, ``ROOF_MAX``, ``SQ_FT``, and ``YEAR_BUILT``.
   * - **Marion County Parcels**
     - Marion County GIS (``Public/Parcels``)
     - **11 taxlots** including **`061W110000400`** (``1 ABBEY DR``, ``MT ANGEL ABBEY``, **`310.93 ac`**, ``363,620 sf`` bldgs, ``EFU``) and **`061W110000402`** (``ABBEY FOUNDATION OF OREGON``, **`133.82 ac`**, ``EFU``).
   * - **NRCS / County Soils**
     - Marion County GIS (``Public/Soils``)
     - **10 soil polygons**: basalt crown ``NkC`` (*Nekia stony silty clay loam*), Missoula Flood benches ``SuC`` (*Silverton*) & ``WuC``/``WuD`` (*Woodburn*), hydric valley floor ``Am`` (*Amity*), ``Co`` (*Concord*), ``Wc`` (*Wapato*), plus historic basalt ``PITS``.
   * - **Geodetic Control**
     - Marion County GIS (``Public/SurveyControl``)
     - **3 NGS Monuments** + **3 BM_2000 Benchmarks**: ``RD2654`` (*ST BENEDICT*, accepted NGS level line in the Abbey Quad), ``RD2661`` (East Monastery), and ``RD2662`` (Abbey Drive NW).
   * - **Roads & Land Use**
     - Marion County ``Public/Roads`` & ``LandUsePlanningZoning``
     - ``ABBEY DR``, ``EAST COLLEGE RD NE``, ``SCHACHER LN NE`` · **8 land-use case records** (``CU96-017`` through ``AR12-008``, ``PLA04-029``, ``P/PLA12-002``).

Key Site Discoveries
--------------------

1. **The Basalt Spine Explains Reference North (``26.81° CW``)**:
   The 1 m Bare-Earth DTM shows Mount Angel Butte is an elongated NW–SE volcanic ridge whose crest runs perpendicular to ``26.81° CW``. The existing Library model box sits symmetrically along that natural ridge spine.
2. **Real 1 m LiDAR vs. Synthetic Bluff Curve (Section A–A')**:
   Across the Abbey Quad and immediate Library footing (``-200 ft`` to ``+88 ft`` along Reference North), the existing synthetic formula aligns remarkably well (**``0.00 m`` delta at ``-200 ft``**, **``0.09 m`` at the ``-42 ft`` crest**, **``0.11 m`` at the ``+88 ft`` north footing**). Beyond that box, real 1 m LiDAR reveals two major landforms the old curve truncated:

   - **The Full North Escarpment Plunge**: Past ``+240 ft``, the bluff drops another **``~180 ft`` (``55+ m``)** through dense slope canopy down to the valley floor at ``256.5 ft`` ASL (a **``230 ft`` vertical drop** below the Library crest).
   - **The Carved South Athletic Terrace**: At ``-450 ft``, real ground drops **``26.8 ft`` (``8.16 m``)** below the synthetic plateau into the flat athletic track bench at ``~130 m`` (``60 ft`` below the Quad).

3. **First-Pass 3D Models Compiled (``LOD 1.5`` Baseline)**:

   - **Watertight IngeTrazo Model**: ``projects/mount-angel-site/data/mount_angel_broad_site.igz`` (``462 KB``, **``350/350`` solid groups watertight** across Fabrica's ``Capas 2.0`` activity layers, with ``320`` instanced Willamette Valley trees).
   - **Interactive WebGL2 3D Viewer**: ``projects/mount-angel-site/viewer/index.html`` rendering ``29`` buildings and ``567`` LiDAR-detected Willamette trees (``293`` Giant Sequoias/conifers, ``239`` Oregon White Oaks, ``27`` Cedars of Lebanon, ``8`` Copper Beeches).

.. image:: /_static/mount-angel-site/mount_angel_3d_preview.png
   :alt: Live WebGL2 3D preview of Mount Angel Abbey Butte showing 1m LiDAR terrain, athletic terrace, campus buildings, and Willamette Valley trees
   :align: center

| *First-pass LOD 1.5 WebGL2 3D Butte view: terrain, athletic terrace, and forest silhouette read clearly, while the auto-extruded campus buildings immediately reveal why a dedicated architectural refinement stage is required.*

---

Honest Critique: Why LOD 1.5 Auto-Buildings Fall Short
------------------------------------------------------

Inspecting the live 3D render exposes four concrete weaknesses inherent to raw GIS footprint auto-extrusion:

1. **Merged Multi-Wing Footprints**: DOGAMI groups entire interconnected complexes (e.g., the ``35,210 sf`` Grand Monastery cloister, the ``13,215 sf`` Abbey Church + 118-ft Bell Tower, and stepped Seminary wings) into single monolithic polygons.
2. **Crude Single-Cap Roofs**: Fitting one hip/gable prism over an L-shaped, U-shaped, or courtyard polygon produces oversized pyramid caps or flat-roof fallbacks (``n > 14`` vertices), erasing ridges, wings, clerestories, apses, and bell towers.
3. **Tree-Contaminated Roof Heights**: Overhanging campus conifers spike DOGAMI's ``ROOF_MAX`` while courtyards depress ``ROOF_MEAN``, skewing eave and ridge proportions.
4. **Generic Auto-Canopy Around Architecture**: Pure CHM peak detection works well for outer slope forest, but around buildings it misses true species identity (Cedars of Lebanon vs. Copper Beeches vs. Giant Sequoias), drops trunks too close to eaves, and cannot encode human design intent or field notes.

---

The Fabrica Progressive Site Refinement Process (``LOD 1.5 → 2.5 → 3.0``)
-------------------------------------------------------------------------

To turn any coarse GIS reconnaissance baseline (Mount Angel Butte, Yachats properties, or future commissions) into an architectural-grade 3D site model without losing parametric discipline, we standardize a **five-stage refinement loop**:

Stage 1 — Reconnaissance Baseline (``LOD 1.5``, Automated)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Ingest authoritative 1 m LiDAR DTM/DSM, county parcels, soils, roads, geodetic control, DOGAMI building footprints, and automated CHM trees. Outputs a georeferenced datum, watertight terrain plinth, and initial diagnostic plate in minutes.

Stage 2 — High-Resolution Tracing Pack (``15–30 cm`` Aerial + ``1 m`` DSM Ridges)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Before tracing a single wall or roof, generate calibrated, north-aligned **architectural tracing sheets** for the focus area (e.g., the Abbey hilltop core):

- **High-Res Leaf-Off Orthophoto**: Pull Oregon OSIP (``0.5–1 ft`` / ``15–30 cm``) or Zoom 19–20 aerial imagery reprojected onto the exact site datum—sharp enough to read individual ridges, hips, valleys, skylights, parapets, walkways, and roof materials.
- **Paired ``1 m`` DSM Ridge & Elevation Sheet**: Render the exact same crop with normalized building/canopy heights (``DSM − DTM``), ``2 m`` roof-height contours, and DSM hillshade—so every wing height, gable ridge, stepped level, and tower jumps off the page unambiguously.
- **Coordinate Grid Overlay**: Stamp a crisp ``10 m`` / ``25 ft`` coordinate grid in the site's working frame (True North UTM or Reference North ``26.81° CW``) so every traced vertex maps 1:1 back into code and IngeTrazo.

Stage 3 — Multi-Wing Building Decomposition & Tracing (``site_overrides.json``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Replace coarse DOGAMI blobs declaratively via a clean, version-controlled **``site_overrides.json``** manifest (never mutating raw GIS files):

- **Decompose into Architectural ``parts``**: Break each complex building into clean primitive wings (e.g., Church Nave + Transept + Apse + Bell Tower; Monastery North/East/South/West Cloister Bars + Courtyard; Library Entry Wing + Fan Reading Room).
- **Explicit Roof Typologies**: Assign per-part ``roof_type`` (``gable`` with exact ridge axis, ``hip``, ``shed`` with slope azimuth, ``flat_parapet``, ``tower_pyramid``, or ``custom_igz`` drop-in reference), ``eave_h_m``, ``ridge_h_m``, ``overhang_m``, and calibrated ``wall_color`` / ``roof_color`` (Abbey buff stucco, terracotta clay tile, copper/slate, concrete).
- **Clean Replacement Binding**: Each refined building lists ``replaces_orbld_ids`` so the builder suppresses the coarse DOGAMI prism automatically and replaces it with the watertight multi-part assembly.
- **Two Tracing Paths**: Trace polygons interactively inside **IngeTrazo** (over a draped hi-res ortho plane and exported directly to ``site_overrides.json``) *or* iteratively digitize/verify parts over the gridded Stage 2 tracing sheets with multimodal visual inspection.

Stage 4 — Curated Specimen Trees & Canopy Reconciliation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Separate **hero/campus landscape** from **background forest** in the same ``site_overrides.json``:

- **Layer A — Curated Specimen Catalog**: Place specific trees with exact ``(x_m, y_m)``, true botanical species (``cedar_lebanon``, ``giant_sequoia``, ``copper_beech``, ``oregon_white_oak``, ``douglas_fir``, etc.), verified LiDAR peak height, spread radius, and stewardship/design status (``existing``, ``prune``, ``target_remove``, ``proposed``).
- **Layer B — Masked Background CHM Forest**: Keep ``detect_trees_from_chm`` for the broader Butte escarpment and valley perimeter, automatically excluding:
  1. Traced building footprints + ``3 m`` eave buffers,
  2. Walkways, Abbey Drive, courtyards, and athletic fields,
  3. An explicit ``clearance_radius_m`` around every curated Layer A specimen so auto-detection never double-plants on top of placed trees.

Stage 5 — Top-Down Overlay Proof, Locked Cameras & Solid Gate
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

After every refinement pass:

1. Render an **Aerial vs. Traced Footprint/Ridge Overlay Check** to verify sub-metre plan alignment across every wing and hero tree.
2. Run ``audit_scene_solids(scene)`` confirming ``unpaired == 0`` watertight 2-manifold solids on every new wing and tree prototype.
3. Re-export the standalone ``.igz`` and WebGL2 viewer and inspect locked architectural cameras (Quad, North Bluff, Valley Look-Up, East Ridge) before rolling up.

Next Step — Stage 2 Tracing Pack Ready
--------------------------------------

We immediately executed **Stage 2** on the Mount Angel Abbey hilltop core (``make_tracing_pack.py``), pulling a **`20 cm/px`** leaf-off **Oregon OSIP 2024** orthophoto (``OSIP_2024_SL``, ``2,855 × 2,105`` px) paired 1:1 with the ``1 m`` DOGAMI DSM roof-ridge hillshade and scaffolding ``projects/mount-angel-site/site_overrides.json`` (indexing all 18 campus buildings ``B01``–``B18``).

.. image:: /_static/mount-angel-site/02_quad_church_monastery_detail.png
   :alt: Close-up Stage 2 Roof Tracing Plate pairing 20cm Oregon OSIP 2024 aerial with 1m DOGAMI DSM roof-ridge relief across Mount Angel Quad, Library, Church, and Monastery
   :align: center

| *Stage 2 Close-Up Roof Tracing Plate (`20 m` grid from Library WP #3): the ``20 cm`` OSIP 2024 orthophoto (left) paired with ``1 m`` DSM roof-ridge relief (right) immediately reveals terracotta H-plan gable wings on the Church & Grand Monastery (``B07``), Anselm's courtyard U-wings (``B03``), Aalto's curved Library fan (``B01``), tree-overhang ``ROOF_MAX`` contamination on Aquinas (``B04``), and every individual Giant Sequoia and Cedar of Lebanon bullseye around the Quad.*
