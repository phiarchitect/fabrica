"""Sphinx configuration for Fabrica."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = _REPO_ROOT.parent
_PROJECTS_ROOT = _WORKSPACE_ROOT.parent
for _extra_path in (
    _REPO_ROOT / "src",
    _WORKSPACE_ROOT / ".venv" / "lib" / "python3.13" / "site-packages",
):
    if _extra_path.exists() and str(_extra_path) not in sys.path:
        sys.path.insert(0, str(_extra_path))

from photon_platform.publish.global_conf import *  # noqa: E402, F403

import phiarchitect.fabrica as module  # noqa: E402

version = module.__version__

org = "phiarchitect"
org_name = "phi ARCHITECT"

repo = "fabrica"
repo_name = "fabrica"

setup_globals(org, org_name, repo, repo_name)  # noqa: F405

# Restrict intersphinx_mapping strictly to offline local inventories present on disk:
for _key in list(intersphinx_mapping.keys()):  # noqa: F405
    _entry = intersphinx_mapping[_key]  # noqa: F405
    _target = _entry[1] if isinstance(_entry, tuple) and len(_entry) >= 2 else None
    _local_file = _target[0] if isinstance(_target, tuple) and _target else _target
    if not (isinstance(_local_file, str) and Path(_local_file).is_file()):
        intersphinx_mapping.pop(_key, None)  # noqa: F405

for _name, _url, _inv in (
    (
        "phiarchitect",
        "https://phiarchitect.com",
        _WORKSPACE_ROOT / "phiarchitect.com" / "docs" / "objects.inv",
    ),
    (
        "holonica",
        "https://phiarchitect.github.io/holonica",
        _WORKSPACE_ROOT / "holonica" / "docs" / "objects.inv",
    ),
    (
        "geometor",
        "https://geometor.com",
        _PROJECTS_ROOT / "geometor" / "geometor.com" / "docs" / "objects.inv",
    ),
    (
        "engelbart",
        "https://photon-platform.github.io/engelbart",
        _PROJECTS_ROOT / "photon-platform" / "engelbart" / "docs" / "objects.inv",
    ),
):
    if _inv.is_file():
        intersphinx_mapping[_name] = (_url, (os.fspath(_inv), None))  # noqa: F405

html_theme = "foundation"
site_title = "Fabrica"
html_title = f"{site_title} • {org_name}"
blog_title = site_title
project = site_title
html_logo = "_static/medallion.svg"
html_favicon = "_static/logo.png"
html_baseurl = "https://phiarchitect.github.io/fabrica/"
html_base_url = "https://phiarchitect.github.io/fabrica/"
blog_baseurl = "https://phiarchitect.github.io/fabrica/"
html_static_path: list[str] = ["_static"]
html_css_files = [*list(globals().get("html_css_files", [])), "css/image_lightbox.css"]
html_js_files = [*list(globals().get("html_js_files", [])), "js/image_lightbox.js"]
autoapi_add_toctree_entry = False
napoleon_use_ivar = True
if "intro.rst" not in exclude_patterns:  # noqa: F405
    exclude_patterns.append("intro.rst")  # noqa: F405
suppress_warnings = ["autoapi.python_import_resolution"]
