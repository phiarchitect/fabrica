:navigation: footer
:order: 10
:nav_title: Usage
:excerpt: Python 3.13 CLI commands, demo runner, and verification gates for inspecting roles, trades, lessons, and building Fabrica docs.
:card_image: _static/diagrams/section_demos.svg

=====
Usage
=====

.. rubric:: Run the CLI. Verify Every Gate.

Inspect roles, trade divisions, and the 14-lesson ledger on Python 3.13:

.. code-block:: bash

   PYTHONPATH=src python3 -m phiarchitect.fabrica summary
   PYTHONPATH=src python3 -m phiarchitect.fabrica roles --json
   PYTHONPATH=src python3 -m phiarchitect.fabrica lessons
   PYTHONPATH=src python3 -m phiarchitect.fabrica trades
   PYTHONPATH=src python3 demos/demo.py

Verification gates:

.. code-block:: bash

   PYTHONPATH=src pytest tests
   ruff check src tests demos
   publish build --repo /home/phi/PROJECTS/phiarchitect/fabrica --jobs 4 --json
