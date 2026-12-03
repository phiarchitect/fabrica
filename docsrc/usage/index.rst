:navigation: header
:order: 20

=====
Usage
=====

Inspect the ``fabrica`` workshop roles, standard construction trade divisions, or run the local test and documentation suite on Python 3.13:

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
