# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import re
import os
import shutil
from unittest import TestCase
from machinome.node.base import StlRenderStart
from .utils import format_codes


BASEDIR = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(BASEDIR, '_build')

os.environ['SOLID_BUILD_DIR'] = BUILD_DIR

def scad_code(node):
    """A node's SCAD text: a family leaf's own (`OpenScadNode` composes it
    with its source) or a stand-in's, any other node's through the OpenSCAD
    node family's writer (OpenSpec change `openscad-out`)."""
    if (getattr(type(node), 'scad_code', None) is not None
            or 'scad_code' in vars(node)):
        return node.scad_code
    from machinome.node.openscad.writer import scad_code as written
    return written(node)


def _forget_assembly(node):
    node._assembled = False
    for child in node.children:
        _forget_assembly(child)


class BaseNodeTest(TestCase):

    def setUp(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        self.basedir = BASEDIR
        self.build_dir = BUILD_DIR
        self.preserve_result = None

    def tearDown(self):
        if not os.path.exists(BUILD_DIR):
            return
        if not self.preserve_result:
            shutil.rmtree(BUILD_DIR)
            return
        dirs = BUILD_DIR.split('/')
        dirs[-1] = f'_build_{self.preserve_result}'
        new_dir = '/'.join(dirs)
        if os.path.exists(new_dir):
            shutil.rmtree(new_dir)
        os.rename(BUILD_DIR, new_dir)

    def get_scad(self, NodeClass, *args, **kwargs):
        solid = NodeClass(*args, **kwargs)
        solid.assemble()
        return scad_code(solid).strip()

    def load_solid(self, index, stl_level=0):
        self.solid = self.models[index]()
        self.solid.assemble()

        if not stl_level:
            return self.solid

        for _ in range(stl_level):
            try:
                self.solid.trigger_stl()
            except StlRenderStart as job:
                job.wait()

        # Re-assemble the same tree. An assembly keeps its rest render,
        # so the children are the same instances and each must forget
        # its memoized assembly too, or the leaves would answer from
        # memory instead of importing the STLs just built.
        _forget_assembly(self.solid)
        self.solid.assemble()

        return self.solid

    def assertCode(self, code):
        text, code = format_codes(scad_code(self.solid), code)

        expected = re.sub(r'\s+', ' ', code.strip())
        generated = re.sub(r'\s+', ' ', text.strip())

        if expected == generated:
            return

        print('EXPECTED:')
        print(code.strip())
        print('GOT:')
        print(text.strip())

        # Compare the full token sequences (not just as far as the
        # shorter one reaches): a strict-prefix generated used to pass
        # silently here, and a shorter expected used to raise a raw
        # IndexError instead of a clean assertion failure.
        self.assertEqual(generated.split(), expected.split())



def preserve(test):
    def new_test(self, *args):
        self.preserve_result = test.__qualname__
        test(self, *args)

    return new_test


def before_places(document):
    """`document` without its `places`, for a test that compares it with
    bytes published before a document said where its joints stand."""
    return {key: value for key, value in document.items() if key != 'places'}


def published_document(node):
    """The document a producer assembles for `node`, its declared
    defaults bound, minus the two keys a producer owns -- the model
    paths it resolves, and `pieces` -- with its tree under `root`.

    The sequence is `export_node`'s and the build's, called here
    directly so the document can be read without building an artifact.
    """
    from machinome.core.serializer import (compiled_machine,
                                            compiled_controls,
                                            document_body, drivers_table,
                                            instructions_table,
                                            part_places,
                                            serialize_node,
                                            symbolic_document)
    from machinome.simulation.enumeration import bind_declared_defaults

    bind_declared_defaults(node)
    machine, initial = compiled_machine(node)
    with symbolic_document(node, machine) as (declarations, instructions):
        root = serialize_node(node, lambda rigid: rigid.name,
                              graph_values=True)
        drivers = drivers_table(declarations)
        events = instructions_table(instructions)
        places = part_places(node)
    body = document_body(node, root, drivers, events, None, initial,
                         controls=compiled_controls(None, initial, machine),
                         machine=machine, places=places)
    body['root'] = root
    return body
