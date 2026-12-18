phi ARCHITECT • fabrica
=======================

**Visit the Online Documentation:** https://phiarchitect.github.io/fabrica/

**Grounded AI-augmented architectural practice — Engelbart's Augmented Architect workshop integrated with modern trades, building codes, IngeTrazo BIM/IFC, and FreeCAD fabrication.**

Mission
-------

Vitruvius opened *De Architectura* with *fabrica et ratiocinatio* — practical craft joined to reasoned theory. ``phiarchitect/fabrica`` translates the voice-first, human-clerk workflow pioneered in `phiarchitect/mountangel <https://github.com/phiarchitect/mountangel>`_ and documented in `photon-platform/engelbart <https://github.com/photon-platform/engelbart>`_ into a repeatable, grounded studio framework for designing real, permittable, buildable architecture today.

``fabrica`` is intentionally **not** bound to a biomimetic or speculative model. It speaks the language of real construction — working-point survey datums, trade divisions, building codes, IFC classes, hermetic 3D assemblies, heliodon solar verification, and quantity takeoffs — while serving as the **graduation target** for proven concepts emerging from its speculative sibling, `phiarchitect/holonica <https://github.com/phiarchitect/holonica>`_.

Sibling Ventures
----------------

- **``phiarchitect/fabrica`` (this repository)** — Grounded AI architecture: modern trades, codes, materials, IngeTrazo BIM/IFC, FreeCAD/Maker fabrication, and Engelbart's Augmented Architect Workshop.
- **``phiarchitect/holonica``** — Experimental living architecture: *"bodies living in bodies,"* homeostatic organ systems, holarchic composition, and straightedge-and-compass algorithmic unfolding.

Repository Contents
-------------------

- ``src/phiarchitect/fabrica/`` — Core Python 3.13 domain vocabulary, 8-Activity taxonomy, atelier role registry, 27-lesson ledger, Foundation Geometry & 11 single-source material cards, sequential multi-system cabin compiler (``systems.py``), Hybrid ``C+B+D`` Botanical Engine, SI-metre IngeTrazo kit, WebGL2 site planner exporter, and CLI.
- ``projects/cabin-systems/`` & ``projects/material-sections/`` — Sequential ``24 x 16 ft`` multi-layer framing/shell/BIM-takeoff cabin testbed and cross-engine solid material & section benchmark (IngeTrazo ``0.6.5.1``, FreeCAD ``1.1.3``, WebGL2, Blender ``5.3``).
- ``extensions/`` — Custom IngeTrazo API 2 plugins (``fabrica_trees.py``, ``fabrica_site.py``) and extension catalog.
- ``library/`` — 12 watertight ``.igz`` botanical & site structure components (Coastal Oregon & Willamette Valley trees).
- ``docsrc/`` — Sphinx Foundation documentation site compiled by `PHOTON publish <https://github.com/photon-platform/publish>`_.
- ``tests/`` & ``demos/`` — Automated verification suite and runnable architectural brief examples.

Local Build & Verification
--------------------------

.. code-block:: bash

   PYTHONPATH=src pytest tests
   ruff check src tests demos
   publish build --repo /home/phi/PROJECTS/phiarchitect/fabrica --jobs 4 --json
