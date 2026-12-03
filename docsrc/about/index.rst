:navigation: header
:order: 10

=====
About
=====

.. rubric:: Fabrica et Ratiocinatio — Practical Craft Joined to Reasoned Theory

Why Fabrica Exists
------------------

In Book I of *De Architectura*, Vitruvius wrote that architectural knowledge springs from two inseparable roots: *fabrica* (continuous practice and mastery of materials and construction) and *ratiocinatio* (reasoned explanation and proportion). Today, AI assistants and parametric 3D pipelines let a single architect prompt complex buildings into existence — yet real buildings still meet rain, gravity, soil bearing, building inspectors, carpenters, electricians, plumbers, and budgets.

``phiarchitect/fabrica`` is the grounded home for AI-augmented architectural practice under **phi ARCHITECT**:

1. **Engelbart's Augmented Architect, Operationalized**: Building directly on the 48-hour voice-driven reconstruction of Alvar Aalto's Mount Angel Abbey Library (``phiarchitect/mountangel``) and the 1962 *Augmenting Human Intellect* scorecard (``photon-platform/engelbart``).
2. **Real-World Trades, Codes & Materials**: Deliberately **not** tied to an organic or biomimetic design language. Every assembly maps to standard trades, IFC classes (``IfcWall``, ``IfcSlab``, ``IfcColumn``, ``IfcRoof``), code citations, and project-native material cards.
3. **Executable Thought Structures**: Code replaces opaque GUI clicks. Changing a survey elevation, setback, or wall assembly propagates cleanly through 3D solids, section cuts, heliodon studies, takeoffs, and the interactive Design Manual.

The Twin-Venture Split
----------------------

``fabrica`` works in partnership with its sibling repository `phiarchitect/holonica <https://github.com/phiarchitect/holonica>`_:

.. list-table::
   :header-rows: 1
   :widths: 22 39 39

   * - Dimension
     - **Fabrica** *(This Repository)*
     - **Holonica** *(Speculative Sibling)*
   * - **Orientation**
     - Grounded, buildable craft integrated into today's delivery pipelines.
     - Experimental, speculative, sci-fi-inflected living architecture.
   * - **Ontology**
     - Construction trades, building codes, BIM/IFC classes, material specs.
     - *"Bodies living in bodies"*: seven homeostatic organ systems and holarchies.
   * - **Primary Toolchain**
     - IngeTrazo BIM/IFC, FreeCAD (`phi-WORKS/maker`), PHOTON Publish & Studio.
     - Exact straightedge-and-compass unfolding (`geometor`), flow/homeostasis graphs.
   * - **Exchange**
     - Receives proven algorithms & assemblies via the **Graduation Bridge**.
     - Explores freely from first principles without conventional trade constraints.

Repository Architecture
-----------------------

- **Python Package**: ``src/phiarchitect/fabrica/`` (Python 3.13)
- **Workshop Charter & Docs**: ``docsrc/`` compiled by ``photon-platform/publish``
- **Verification**: ``tests/`` (``pytest`` + ``ruff``) and ``demos/demo.py``
