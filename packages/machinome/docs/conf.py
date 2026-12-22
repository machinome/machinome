# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import glob
import os
import sys

# Make machinome importable for autodoc without installing it, with every
# package beside it under packages/, whose modules the core's package paths
# admit as portions (machinome._namespace_portions). The browser viewer's
# directory is among them: the manual takes the repository's viewer, which
# the framework finds through its seam of viewers, its bundle built with npm
# before Sphinx runs (change `viewer-seam`).
sys.path[:0] = [os.path.abspath('..'),
                *sorted(glob.glob(os.path.abspath('../../machinome-*')))]
# The manual's own extension, docs/_ext/ (change `manual-extras`).
sys.path.insert(0, os.path.abspath('_ext'))

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'Machinome'
copyright = '2023-2026, Luis Henrique Cassis Fagundes'
author = 'Luis Henrique Cassis Fagundes'
release = '0.9.0'
version = '0.9'
html_title = 'Machinome — Source code for machines'

# -- Release facts -----------------------------------------------------------
# The one place the manual states versions and dates. Pages use the
# substitutions below (|release| and |version| are Sphinx's own) so a
# release edits this block and the status page and nothing else.

release_date = '31 October 2026'
# The viewer, numbered with the set (packages/machinome-viewer/pyproject.toml);
# its API and document versions are its widget's, which tests hold them to.
viewer_version = '0.9.0'
viewer_api = '29'               # a clocked machine captured on demand
document_versions = '1 to 13'    # supported by the released paired viewer
# Source capabilities after that release; publication state lives in status.
source_viewer_api = '37'
source_document_versions = '17 to 17'
framework_licence = 'GPL-2.0-or-later or CERN-OHL-S-2.0-or-later'
# The studio's, held to its source by the studio's documentation test
# (packages/machinome-studio/tests/test_documentation.py, change
# `join-studio`): the viewer API it requires, the Claude models and efforts
# a project may select, the qualified Codex and its models and efforts, and
# the build volume its Build area shows.
studio_viewer_api = '20'
studio_claude_models = ('sonnet', 'opus', 'fable')
studio_claude_efforts = ('low', 'medium', 'high')
studio_codex_version = 'codex-cli 0.157.1'
studio_codex_models = ('gpt-6-astra', 'gpt-6-sol')
studio_codex_efforts = ('low', 'medium', 'high', 'xhigh', 'max', 'ultra')
studio_build_volume = '250 × 210 × 220 mm'


def literals(names):
    return ', '.join(f'``{name}``' for name in names)


rst_prolog = f'''
.. |release_date| replace:: {release_date}
.. |viewer_version| replace:: {viewer_version}
.. |viewer_api| replace:: {viewer_api}
.. |document_versions| replace:: {document_versions}
.. |source_viewer_api| replace:: {source_viewer_api}
.. |source_document_versions| replace:: {source_document_versions}
.. |framework_licence| replace:: {framework_licence}
.. |studio_viewer_api| replace:: {studio_viewer_api}
.. |studio_claude_models| replace:: {literals(studio_claude_models)}
.. |studio_claude_efforts| replace:: {literals(studio_claude_efforts)}
.. |studio_codex_version| replace:: {studio_codex_version}
.. |studio_codex_models| replace:: {literals(studio_codex_models)}
.. |studio_codex_efforts| replace:: {literals(studio_codex_efforts)}
.. |studio_build_volume| replace:: {studio_build_volume}
'''

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ['sphinx.ext.autodoc', 'sphinx.ext.napoleon',
              'sphinx.ext.doctest', 'machinome.sphinx', 'manual_extras']

# The release notes are history: the one place a page declares no extras.
manual_extras_exempt = ['releases/*']

# Every cross-reference must resolve, so a warnings-as-errors build (CI,
# Read the Docs) refuses a link to nothing.
nitpicky = True

# The runtime dependencies are mocked so autodoc can import machinome from
# the source tree with Sphinx, the theme and the viewer installed and
# nothing else: the documentation build runs no CAD stack.
autodoc_mock_imports = [
    'trimesh',
    'numpy',
    'watchdog',
    'cadquery',
    'solid2',
    'manifold3d',
    'build123d',
    'molejo',
    'scipy',
    'rtree',
    'OCP',
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'tutorial/counter/**', 'Thumbs.db',
                    '.DS_Store']

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
# The browser viewer's guides: the click-to-load demo and its frame, and the
# viewer's reference entries on narrow screens.
html_js_files = ['viewer-demo.js']
html_css_files = ['viewer-demo.css']


def copy_the_embedding_example(app, exception):
    """The embedding guide's working host page, beside the built guide, with
    the committed spinner export it loads and the installed viewer's bundle
    (change `join-viewer`)."""
    import shutil
    from pathlib import Path

    from machinome import viewer as viewers

    if exception is not None or app.builder.format != 'html':
        return
    source = Path(app.srcdir)
    target = Path(app.outdir) / 'howto' / 'embed-the-viewer'
    shutil.copytree(source / 'howto' / 'embed-the-viewer', target,
                    dirs_exist_ok=True)
    shutil.copytree(source / '_exports' / 'spinner', target / 'spinner',
                    dirs_exist_ok=True)
    web = viewers.require('web', 'embed', 'the manual')
    shutil.copy2(web.files()['machinome-viewer.js'],
                 target / 'machinome-viewer.js')


def setup(app):
    app.connect('build-finished', copy_the_embedding_example)
