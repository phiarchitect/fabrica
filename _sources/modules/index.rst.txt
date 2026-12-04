:navigation: header
:order: 90

=======
Modules
=======

API summary for ``phiarchitect.fabrica``:

- :mod:`phiarchitect.fabrica` — Public package interface exporting ``__version__``, domain vocabulary, atelier role helpers, and CLI runner.
- :mod:`phiarchitect.fabrica.vocabulary` — Grounded domain dataclasses and enums (:class:`~phiarchitect.fabrica.vocabulary.TradeDivision`, :class:`~phiarchitect.fabrica.vocabulary.ToolchainTarget`, :class:`~phiarchitect.fabrica.vocabulary.DesignRequirement`, :class:`~phiarchitect.fabrica.vocabulary.AssemblySpec`, :class:`~phiarchitect.fabrica.vocabulary.ProjectBrief`).
- :mod:`phiarchitect.fabrica.atelier` — Canonical Augmented Architect Workshop roles (:data:`~phiarchitect.fabrica.atelier.ATELIER_ROLES`, :class:`~phiarchitect.fabrica.atelier.AtelierRole`, :func:`~phiarchitect.fabrica.atelier.get_role`).
- :mod:`phiarchitect.fabrica.lessons` — Instrumental lessons ledger (:data:`~phiarchitect.fabrica.lessons.LESSONS_LEDGER`, :class:`~phiarchitect.fabrica.lessons.ProcessLesson`, :func:`~phiarchitect.fabrica.lessons.lessons_for_project`).
- :mod:`phiarchitect.fabrica.tectonics` — CNC sheet-goods, vehicle pack-out, ergonomic lift, and dual-site constraint verifier (:class:`~phiarchitect.fabrica.tectonics.KitDesign`, :func:`~phiarchitect.fabrica.tectonics.evaluate_kit_constraints`).
- :mod:`phiarchitect.fabrica.app` — Command-line parser (:func:`~phiarchitect.fabrica.app.build_parser`), runner (:func:`~phiarchitect.fabrica.app.run`), and entry point (:func:`~phiarchitect.fabrica.app.main`).
