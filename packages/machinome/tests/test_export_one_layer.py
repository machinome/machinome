# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Exporting one layer of a model (OpenSpec change `export-one-layer`,
capability `export`, design Decision 12).

The originating project is `projects/engines-reconstruction`: its car's
braking layer is to be exported alone, as an exhibit. The fixture is
`tests/layer_export_project/`, a small car with a `State` whose braking parts sit
at the bottom of chains of groups that each hold one group, and a small
running rig whose controls the cut must carry.

E1-E6 the command and its refusals; C1-C6 the cut tree, and C5 the property
a reviewer can attack: every kept part keeps, at every input, the world
matrix the whole export gives it; D1-D6 the rest of the document; W1 a
whole export is the one the base wrote; X1 and X2 the page, in a real
browser.

Exports build in a temporary copy of the fixture project, never in the
committed tree. `world_difference`, `compare_exports` and `main` at the end
of the C5 section run the property on any two export directories and a
written path correspondence:

    python -m tests.test_export_one_layer WHOLE CUT CORRESPONDENCE.json

where the correspondence is a JSON list of `[whole path, cut path]` pairs of
name lists, root name left out.
"""

import argparse
import atexit
import copy
import hashlib
import http.server
import importlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import threading
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from unittest import TestCase, mock, skipIf, skipUnless

from machinome.layers import Layer

from .test_expression_bindings import _evaluate

TESTS = Path(__file__).resolve().parent
FIXTURE = TESTS / 'layer_export_project'

#: The SHA-256 of `car.py:Car`'s whole `manifest.json` as the base
#: `378eda83` wrote it, each `"mtime": <seconds>` written `"mtime": 0`: a
#: source file's modification time is a property of the checkout, not of the
#: document. Recorded before any source change, in `evidence.md`.
#: Taken again when every document became the one form, version 17
#: with its `machine` object and no `animation`, and at version 18, which
#: changed the number alone.
WHOLE_SHA256 = (
    '9225f5cfd53f56071563fd2e739d73a6e030925181b512c38e1a6a6f23bfa121')

#: The sorted files under that export's `models/`, as the base wrote them.
WHOLE_MODELS = [
    'models/layer_export_project/car-Bumper-4abb51afe704.stl',
    'models/layer_export_project/car-Drum-1d506926a257.stl',
    'models/layer_export_project/car-Glass-82c268188cd6.stl',
    'models/layer_export_project/car-Hose-5ffdfd6dc15c.stl',
    'models/layer_export_project/car-MarkedDrum-1ba4d80b6b2b.marking-mark.stl',
    'models/layer_export_project/car-MarkedDrum-1ba4d80b6b2b.stl',
    'models/layer_export_project/car-PedalArm-7aebf10e9627.stl',
    'models/layer_export_project/car-Pipe-3725dbfedcd5.stl',
    'models/layer_export_project/car-Shell-a733285486d5.stl',
    'models/layer_export_project/car-Shoe-c7b74ef28d7f.stl',
    'models/layer_export_project/car-Spoiler-8e500998ea39.marking-badge.stl',
    'models/layer_export_project/car-Spoiler-8e500998ea39.stl',
    'models/layer_export_project/car-Tyre-48102cae8af2.stl',
]

JOINED_LEFT = 'left · upright · knuckle · brake'
JOINED_RIGHT = 'right · upright · knuckle · brake'

#: `machinome.viewer.web.capture.Capture.launch`'s arguments.
CHROMIUM_ARGS = ['--use-gl=angle', '--use-angle=swiftshader',
                 '--enable-unsafe-swiftshader']

#: How long a page may take to draw.
BOUND = 90.0

needs_openscad = skipUnless(
    shutil.which('openscad'),
    "the fixture's parts are Solid2Node leaves, rendered by OpenSCAD, and "
    'no openscad is on the PATH')


def _toolchain_refusal():
    """Why the web viewer cannot bundle an app here, or None."""
    try:
        from machinome.viewer.web.app import refusal
    except ImportError as error:
        return f'the web viewer is not importable ({error})'
    return refusal()


TOOLCHAIN = _toolchain_refusal()
needs_toolchain = skipIf(
    TOOLCHAIN is not None,
    f"bundling an app needs the web viewer's toolchain: {TOOLCHAIN}")


def _playwright_refusal():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return 'playwright is not installed'
    try:
        with sync_playwright() as playwright:
            if not os.path.exists(playwright.chromium.executable_path):
                return "playwright's Chromium is not installed"
    except Exception as error:  # pragma: no cover - environment
        return f'Chromium cannot be found ({error})'
    return None


# -- the exports, built once per process --------------------------------------


class Workshop:
    """One temporary copy of the fixture project, `<base>/proj/
    layer_export_project/`, and the exports made from it. A build is cached
    in the project's own build directory, so later exports of a model cost
    the currency checks only."""

    def __init__(self):
        self.base = Path(os.path.realpath(
            tempfile.mkdtemp(prefix='layer-export-')))
        atexit.register(shutil.rmtree, self.base, ignore_errors=True)
        self.project = self.base / 'proj'
        shutil.copytree(FIXTURE, self.project / 'layer_export_project',
                        ignore=shutil.ignore_patterns('__pycache__'))
        (self.project / 'pyproject.toml').write_text(
            '[tool.machinome]\n'
            'model = "layer_export_project.car:Car"\n')
        self.build_dir = self.project / '_build'
        self.count = 0
        self.made = {}

    @contextmanager
    def building(self):
        present = 'SOLID_BUILD_DIR' in os.environ
        previous = os.environ.get('SOLID_BUILD_DIR')
        os.environ['SOLID_BUILD_DIR'] = str(self.build_dir)
        try:
            yield
        finally:
            if present:
                os.environ['SOLID_BUILD_DIR'] = previous
            else:
                os.environ.pop('SOLID_BUILD_DIR', None)

    def fresh(self):
        """A directory no export has written to yet."""
        self.count += 1
        return self.base / f'export-{self.count}'

    def export(self, module, name, layer=None, widget=False):
        """Export `module:name`, with `layer` when given, into a fresh
        directory. Answers `(manifest read back from disk, directory)`; a
        refusal is raised, and the directory is not created."""
        from machinome.core.export import export_node
        from machinome.core.loader import load_node

        output = self.fresh()
        arguments = {} if layer is None else {'layer': layer}
        with self.building():
            node = load_node(
                f'{self.project}/layer_export_project/{module}.py:{name}')
            export_node(node, str(output), widget=widget, **arguments)
        return json.loads((output / 'manifest.json').read_text()), output

    def once(self, module, name, layer=None, widget=False):
        key = (module, name, layer, widget)
        if key not in self.made:
            self.made[key] = self.export(module, name, layer, widget)
        return self.made[key]


_WORKSHOP = []


def workshop():
    if not _WORKSHOP:
        _WORKSHOP.append(Workshop())
    return _WORKSHOP[0]


def whole_car():
    return workshop().once('car', 'Car')


def cut_car():
    return workshop().once('car', 'Car', layer='brakes')


def whole_rig():
    return workshop().once('running', 'Rig')


def cut_rig():
    return workshop().once('running', 'Rig', layer='grip')


def one_layer():
    """The pure functions of the cut, loaded when a test calls them."""
    return importlib.import_module('machinome.core.one_layer')


# -- reading a document -------------------------------------------------------


def at(root, path):
    """The entry of `root` at the root-relative name path `path`."""
    entry = root
    for name in path:
        entry = next(child for child in entry['children']
                     if child['name'] == name)
    return entry


def is_part(entry):
    return 'model' in entry or 'flexible' in entry


def part_paths(root, path=()):
    """Every part's root-relative path, in document order."""
    if is_part(root):
        return [path]
    found = []
    for child in root.get('children', ()):
        found.extend(part_paths(child, path + (child['name'],)))
    return found


def on_layer(root, path, key):
    """Whether the part at `path` is on the layer `key`: its own entry
    names it, or an entry above it does (the `layers` capability's
    membership rule)."""
    entry = root
    if key in entry.get('layers', ()):
        return True
    for name in path:
        entry = at(entry, (name,))
        if key in entry.get('layers', ()):
            return True
    return False


def shape(entry):
    """`(name, [children's shapes])`."""
    return (entry['name'], [shape(child) for child in entry.get('children', ())])


def sha256(path):
    return hashlib.sha256(re.sub(
        rb'"mtime": [0-9.e+-]+', b'"mtime": 0',
        Path(path).read_bytes())).hexdigest()


def models_under(directory):
    root = Path(directory)
    return sorted(str(path.relative_to(root))
                  for path in (root / 'models').rglob('*') if path.is_file())


def named_files(manifest):
    """Every file under `models/` the document names, in any field."""
    found = set()

    def walk(entry):
        if 'model' in entry:
            found.add(entry['model'])
        for marking in entry.get('markings', ()):
            found.add(marking['model'])
        for child in entry.get('children', ()):
            walk(child)

    walk(manifest['root'])
    for piece in manifest.get('pieces', ()):
        found.update(piece['models'])
    return found


#: The braking parts of `Car`, whole path and cut path, written out by hand:
#: the correspondence C5 and C6 hold the cut to.
CAR_PARTS = [
    (('chassis', 'front', 'left', 'upright', 'knuckle', 'brake', 'drum'),
     ('front', JOINED_LEFT, 'drum')),
    (('chassis', 'front', 'left', 'upright', 'knuckle', 'brake', 'shoe'),
     ('front', JOINED_LEFT, 'shoe')),
    (('chassis', 'front', 'right', 'upright', 'knuckle', 'brake', 'drum'),
     ('front', JOINED_RIGHT, 'drum')),
    (('chassis', 'front', 'right', 'upright', 'knuckle', 'brake', 'shoe'),
     ('front', JOINED_RIGHT, 'shoe')),
    (('chassis', 'pedal_box', 'pedal_arm'), ('pedal_box', 'pedal_arm')),
    (('chassis', 'services', 'pipe'), ('services', 'pipe')),
]


# -- E: the command and its refusals ------------------------------------------


def refusal_class(case):
    from machinome.core import export
    case.assertTrue(hasattr(export, 'ExportLayerRefused'),
                    'machinome.core.export has no ExportLayerRefused')
    return export.ExportLayerRefused


class CommandTest(TestCase):

    def parsed(self, *arguments):
        from machinome.manager.export import Export
        parser = argparse.ArgumentParser()
        Export().add_arguments(parser)
        args = parser.parse_args(list(arguments))
        args.path = 'anywhere'
        return args

    def handle(self, *arguments):
        from machinome.manager import export as command
        args = self.parsed(*arguments)
        selection = mock.Mock(reference='anywhere:Car')
        with mock.patch.object(command, 'select_model',
                               return_value=selection), \
                mock.patch.object(command, 'load_node',
                                  return_value=object()), \
                mock.patch.object(command, 'widgetless_refusal',
                                  return_value=None), \
                mock.patch.object(command, 'export_node') as export_node:
            command.Export().handle(args)
        return export_node

    def test_e1_the_command_passes_the_layer_to_the_export(self):
        export_node = self.handle('--no-widget', '--layer', 'brakes')
        export_node.assert_called_once()
        self.assertEqual(export_node.call_args.kwargs.get('layer'), 'brakes')

    def test_e1_without_the_option_the_export_is_asked_for_no_layer(self):
        export_node = self.handle('--no-widget')
        export_node.assert_called_once()
        self.assertIsNone(export_node.call_args.kwargs.get('layer'))

    def test_e1_the_option_is_documented_by_its_key(self):
        from machinome.manager.export import Export
        parser = argparse.ArgumentParser()
        Export().add_arguments(parser)
        option = next((action for action in parser._actions
                       if '--layer' in action.option_strings), None)
        self.assertIsNotNone(option, 'the command has no --layer option')
        self.assertEqual(option.metavar, 'KEY')
        self.assertIsNone(option.default)

    def test_e1_a_refusal_is_written_as_an_error_with_status_one(self):
        from machinome.manager import export as command
        refused = refusal_class(self)
        args = self.parsed('--no-widget', '--layer', 'brakes')
        with mock.patch.object(command, 'select_model',
                               return_value=mock.Mock(reference='x')), \
                mock.patch.object(command, 'load_node',
                                  return_value=object()), \
                mock.patch.object(command, 'widgetless_refusal',
                                  return_value=None), \
                mock.patch.object(command, 'export_node',
                                  side_effect=refused('no such layer')), \
                mock.patch.object(sys, 'stderr') as stderr:
            with self.assertRaises(SystemExit) as exit_:
                command.Export().handle(args)
        self.assertEqual(exit_.exception.code, 1)
        written = ''.join(call.args[0] for call in stderr.write.call_args_list)
        self.assertEqual(written, 'Error: no such layer\n')


@needs_openscad
class RefusalTest(TestCase):

    def refused(self, module, name, layer, **arguments):
        refused = refusal_class(self)
        shop = workshop()
        target = shop.base / f'refused-{shop.count + 1}'
        from machinome.core.export import export_node
        from machinome.core.loader import load_node
        with shop.building():
            node = load_node(
                f'{shop.project}/layer_export_project/{module}.py:{name}')
            with self.assertRaises(refused) as caught:
                export_node(node, str(target), layer=layer, widget=False,
                            **arguments)
        self.assertFalse(target.exists(), 'nothing is written')
        return str(caught.exception)

    def test_e2_an_undeclared_key_is_refused_naming_the_declared_ones(self):
        self.assertEqual(
            self.refused('car', 'Car', 'brakez'),
            "Car declares no layer 'brakez'; it declares the layers "
            'trim, wheels, brakes, empty')

    def test_e3_a_model_declaring_no_layer_is_refused(self):
        self.assertEqual(
            self.refused('untagged', 'Car', 'brakes'),
            "Car declares no layer, so it has no layer 'brakes' to export")

    def test_e4_a_layer_holding_no_part_is_refused(self):
        self.assertEqual(
            self.refused('car', 'Car', 'empty'),
            "the layer 'empty' (Nothing) of Car holds no part, so its "
            'export would hold nothing')

    def test_e5_no_widget_is_allowed_and_writes_the_document_and_models(self):
        manifest, output = workshop().export('car', 'Car', layer='brakes',
                                             widget=False)
        self.assertEqual(sorted(os.listdir(output)),
                         ['manifest.json', 'models'])
        self.assertEqual(manifest['layer'], 'brakes')

    def test_e5_no_widget_still_refuses_a_root_with_an_app(self):
        from machinome.core.export import ExportAppRefused, export_node
        from machinome.core.loader import load_node
        shop = workshop()
        target = shop.base / 'refused-app'
        with shop.building():
            node = load_node(
                f'{shop.project}/layer_export_project/car.py:AppCar')
            with self.assertRaises(ExportAppRefused):
                export_node(node, str(target), layer='brakes', widget=False)
        self.assertFalse(target.exists())

    def test_e6_two_layers_of_one_key_are_refused_though_both_are_dropped(self):
        shop = workshop()
        target = shop.base / 'refused-conflict'
        from machinome.core.export import export_node
        from machinome.core.loader import load_node
        with shop.building():
            node = load_node(
                f'{shop.project}/layer_export_project/conflict.py:Car')
            with self.assertRaisesRegex(
                    ValueError, "two different layers share the key "
                                "'trim'"):
                export_node(node, str(target), layer='brakes', widget=False)
        self.assertFalse(target.exists())


# -- C: the cut tree ----------------------------------------------------------


@needs_openscad
class CutTest(TestCase):

    def setUp(self):
        self.whole, _ = whole_car()
        self.cut, _ = cut_car()

    def test_c1_the_cut_tree_is_the_expected_one(self):
        joined = lambda name: (name, [('drum', []), ('shoe', [])])
        self.assertEqual(shape(self.cut['root']), (
            'Braking', [
                ('front', [joined(JOINED_LEFT), joined(JOINED_RIGHT)]),
                ('pedal_box', [('pedal_arm', [])]),
                ('services', [('pipe', [])]),
            ]))

    def test_c2_joined_operations_are_the_inner_node_s_first(self):
        whole = self.whole['root']
        chain = ('chassis', 'front', 'left', 'upright', 'knuckle', 'brake')
        for side, name in (('left', JOINED_LEFT), ('right', JOINED_RIGHT)):
            path = ('chassis', 'front', side, 'upright', 'knuckle', 'brake')
            expected = []
            for depth in range(len(path), len(path) - 4, -1):
                expected.extend(at(whole, path[:depth])['operations'])
            joined = at(self.cut['root'], ('front', name))
            with self.subTest(side=side):
                self.assertEqual(joined['operations'], expected)
                self.assertEqual(len(expected), 5)
        # The root absorbed `chassis`: its operations, then the root's own
        # (none).
        self.assertEqual(
            self.cut['root']['operations'],
            at(whole, ('chassis',))['operations'] + whole['operations'])
        self.assertEqual(len(self.cut['root']['operations']), 2)

    def test_c3_the_joined_entry_keeps_the_inner_colour_time_type_and_layers(
            self):
        whole = self.whole['root']
        left_path = ('chassis', 'front', 'left', 'upright', 'knuckle', 'brake')
        right_path = ('chassis', 'front', 'right', 'upright', 'knuckle',
                      'brake')
        left = at(self.cut['root'], ('front', JOINED_LEFT))
        right = at(self.cut['root'], ('front', JOINED_RIGHT))
        # `left`'s brake declares no colour: its knuckle's is taken.
        self.assertIsNone(at(whole, left_path)['color'])
        self.assertEqual(left['color'], '#334455')
        self.assertEqual(left['color'],
                         at(whole, left_path[:-1])['color'])
        # `right`'s brake declares its own.
        self.assertEqual(right['color'], '#aa2222')
        for joined, path in ((left, left_path), (right, right_path)):
            chain = [at(whole, path[:depth])
                     for depth in range(len(path), len(path) - 4, -1)]
            self.assertEqual(joined['mtime'],
                             max(entry['mtime'] for entry in chain))
            self.assertEqual(joined['type'], chain[0]['type'])
            self.assertEqual(joined['layers'], ['brakes'])
        self.assertEqual(self.cut['root']['name'], 'Braking')

    def test_c3_joined_layers_are_the_outer_union_first(self):
        cutting = one_layer()
        a, b, c = (Layer(key, label=key.upper()) for key in 'abc')
        tree = group('R', [
            group('A', [group('B', [part('P')], layers=[b, c])],
                  layers=[a, b]),
            part('Q', layers=[c]),
        ])
        cut, _ = cutting.cut_tree(tree, 'c', 'Label')
        self.assertEqual([child['name'] for child in cut['children']],
                         ['A · B', 'Q'])
        self.assertEqual(cut['children'][0]['layers'], [a, b, c])
        self.assertEqual(cut['name'], 'Label')

    def test_c3_the_joined_colour_is_the_inner_one_unless_it_is_unset(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        for inner, outer, expected in (('#111111', '#222222', '#111111'),
                                       (None, '#222222', '#222222'),
                                       (None, None, None)):
            tree = group('R', [
                group('A', [group('B', [part('P')], color=inner)],
                      color=outer, layers=[key]),
                part('Q', layers=[key]),
            ])
            cut, _ = cutting.cut_tree(tree, 'k', 'K')
            with self.subTest(inner=inner, outer=outer):
                self.assertEqual(cut['children'][0]['color'], expected)

    def test_c3_the_joined_time_is_the_later_of_the_two(self):
        # An exported fixture's groups share one source time, so the export
        # cannot tell the larger from either; hand-written times can.
        cutting = one_layer()
        key = Layer('k', label='K')
        for inner, outer in ((1, 2), (2, 1)):
            tree = group('R', [
                group('A', [group('B', [part('P')], mtime=inner)],
                      mtime=outer, layers=[key]),
                part('Q', layers=[key]),
            ])
            cut, _ = cutting.cut_tree(tree, 'k', 'K')
            with self.subTest(inner=inner, outer=outer):
                self.assertEqual(cut['children'][0]['mtime'], 2)

    def test_c2_pure_a_root_with_operations_keeps_them_after_its_child_s(
            self):
        cutting = one_layer()
        key = Layer('k', label='K')
        inner = [['r', '30', [0, 0, 1]]]
        own = [['t', ['1', '0', '0']]]
        tree = group('R', [group('G', [part('P'), part('Q')], layers=[key],
                                 operations=inner)],
                     operations=own)
        cut, _ = cutting.cut_tree(tree, 'k', 'K')
        self.assertEqual(cut['operations'], inner + own)

    def test_c1_pure_a_root_that_is_a_part_is_named_by_the_label(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        alone = part('P', layers=[key])
        cut, paths = cutting.cut_tree(alone, 'k', 'K')
        self.assertEqual(cut['name'], 'K')
        self.assertEqual(cut['model'], 'models/P.stl')
        self.assertEqual(paths, {(): ()})
        self.assertEqual(alone['name'], 'P')

    def test_c4_a_group_with_one_part_or_two_groups_is_not_joined(self):
        names = [child['name'] for child in self.cut['root']['children']]
        self.assertEqual(names, ['front', 'pedal_box', 'services'])
        self.assertEqual(
            [child['name'] for child in
             at(self.cut['root'], ('services',))['children']], ['pipe'])

    def test_c4_pure_a_group_whose_only_child_is_a_part_is_left_alone(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        tree = group('R', [
            group('G', [part('P')], layers=[key]),
            group('H', [group('I', [part('S')]), group('J', [part('T')])],
                  layers=[key]),
        ])
        cut, _ = cutting.cut_tree(tree, 'k', 'K')
        self.assertEqual(shape(cut), ('K', [
            ('G', [('P', [])]),
            ('H', [('I', [('S', [])]), ('J', [('T', [])])]),
        ]))

    def test_c4_pure_the_root_absorbs_an_only_child_group_but_not_a_part(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        absorbed = group('R', [group('G', [part('P'), part('Q')],
                                     layers=[key])],
                         operations=[['t', ['1', '0', '0']]])
        cut, paths = cutting.cut_tree(absorbed, 'k', 'K')
        self.assertEqual(shape(cut), ('K', [('P', []), ('Q', [])]))
        self.assertEqual(paths[()], ())
        self.assertEqual(paths[('G',)], ())
        self.assertEqual(paths[('G', 'P')], ('P',))
        single = group('R', [part('P', layers=[key])])
        cut, _ = cutting.cut_tree(single, 'k', 'K')
        self.assertEqual(shape(cut), ('K', [('P', [])]))

    def test_c6_every_kept_part_keeps_its_membership_of_every_listed_layer(
            self):
        whole_root, cut_root = self.whole['root'], self.cut['root']
        keys = [layer['key'] for layer in self.cut['layers']]
        self.assertEqual(keys, ['wheels', 'brakes'])
        for whole_path, cut_path in CAR_PARTS:
            for key in keys:
                with self.subTest(part=whole_path[-1], layer=key):
                    self.assertEqual(on_layer(cut_root, cut_path, key),
                                     on_layer(whole_root, whole_path, key))
            self.assertTrue(on_layer(cut_root, cut_path, 'brakes'))

    def test_c6_the_kept_parts_are_exactly_the_whole_parts_on_the_layer(self):
        whole_root, cut_root = self.whole['root'], self.cut['root']
        on_brakes = {path for path in part_paths(whole_root)
                     if on_layer(whole_root, path, 'brakes')}
        self.assertEqual(on_brakes, {whole for whole, _ in CAR_PARTS})
        self.assertEqual(set(part_paths(cut_root)),
                         {cut for _, cut in CAR_PARTS})


# -- C5: the property ---------------------------------------------------------


def identity():
    return [[1.0 if row == column else 0.0 for column in range(4)]
            for row in range(4)]


def multiply(a, b):
    return [[sum(a[row][k] * b[k][column] for k in range(4))
             for column in range(4)] for row in range(4)]


def rotation(degrees, axis):
    length = math.sqrt(sum(float(x) ** 2 for x in axis))
    x, y, z = (float(component) / length for component in axis)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    t = 1.0 - c
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y, 0.0],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x, 0.0],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c, 0.0],
            [0.0, 0.0, 0.0, 1.0]]


def translation(vector):
    matrix = identity()
    for row, value in enumerate(vector):
        matrix[row][3] = value
    return matrix


def resolved_scope(manifest, assignment=None, states=None):
    """The scope a document's expressions are read in: `$t` at zero, every
    declared driver at its default and every state at its default, then
    `assignment` and `states` over them, then the document's own
    `bindings` resolved in order."""
    scope = {'$t': 0.0}
    for identifier, driver in manifest.get('drivers', {}).items():
        scope[identifier] = float(driver['default'])
    for identifier, state in manifest.get('states', {}).items():
        scope[identifier] = float(state['default'])
    scope.update({key: float(value)
                  for key, value in (assignment or {}).items()})
    scope.update({key: float(value)
                  for key, value in (states or {}).items()})
    # A version 8 document's bounds read their own coordinate under the free
    # name it publishes as `own`. No operation reads it, but the bindings
    # shared with the bounds do, and they are resolved in order with the
    # rest: the name stands at zero in both documents.
    own = (manifest.get('machine') or {}).get('own')
    if own is not None:
        scope[own] = 0.0
    for binding in manifest.get('bindings', ()):
        scope[binding['name']] = _evaluate(binding['expression'], scope)
    return scope


def node_matrix(entry, scope):
    """The node's own matrix as the viewer composes it: its operations
    applied in order, each on the left of the one before."""
    matrix = identity()
    for operation in entry['operations']:
        if operation[0] == 'r':
            step = rotation(_evaluate(operation[1], scope), operation[2])
        else:
            step = translation([_evaluate(text, scope)
                                for text in operation[1]])
        matrix = multiply(step, matrix)
    return matrix


def world_matrix(manifest, path, scope):
    """The world matrix of the node at the root-relative `path`: the root's
    own matrix, then each node under its parent's."""
    entry = manifest['root']
    world = node_matrix(entry, scope)
    for name in path:
        entry = at(entry, (name,))
        world = multiply(world, node_matrix(entry, scope))
    return world


def world_difference(whole, cut, correspondence, assignment=None,
                     states=None):
    """The largest element difference between the world matrix of each
    whole path and of its cut path, each document read in its own
    `bindings`; `{(whole path, cut path): largest difference}`."""
    whole_scope = resolved_scope(whole, assignment, states)
    cut_scope = resolved_scope(cut, assignment, states)
    differences = {}
    for whole_path, cut_path in correspondence:
        a = world_matrix(whole, tuple(whole_path), whole_scope)
        b = world_matrix(cut, tuple(cut_path), cut_scope)
        differences[(tuple(whole_path), tuple(cut_path))] = max(
            abs(a[row][column] - b[row][column])
            for row in range(4) for column in range(4))
    return differences


def compare_exports(whole_dir, cut_dir, correspondence, assignments=None,
                    states=None):
    """C5 on any pair of export directories: the largest difference over
    `correspondence` (a list of `[whole path, cut path]` name lists, root
    left out) at the declared defaults and at each of `assignments` (a list
    of `{driver id: value}`), with the states at their defaults and at each
    of `states` (a list of `{state id: value}`). Answers
    `(largest difference, {description: difference})`."""
    whole = json.loads((Path(whole_dir) / 'manifest.json').read_text())
    cut = json.loads((Path(cut_dir) / 'manifest.json').read_text())
    found = {}
    for assignment in [None] + list(assignments or []):
        for state in [None] + list(states or []):
            largest = max(world_difference(
                whole, cut, correspondence, assignment, state).values())
            found[f'drivers {assignment or "default"}, '
                  f'states {state or "default"}'] = largest
    return max(found.values()), found


def main(arguments=None):
    """`python -m tests.test_export_one_layer WHOLE CUT CORRESPONDENCE.json
    [--drivers JSON]... [--states JSON]...`"""
    parser = argparse.ArgumentParser(description=compare_exports.__doc__)
    parser.add_argument('whole')
    parser.add_argument('cut')
    parser.add_argument('correspondence',
                        help='JSON file: a list of [whole path, cut path]')
    parser.add_argument('--drivers', action='append', default=[],
                        help='a JSON object {driver id: value}; repeatable')
    parser.add_argument('--states', action='append', default=[],
                        help='a JSON object {state id: value}; repeatable')
    args = parser.parse_args(arguments)
    correspondence = json.loads(Path(args.correspondence).read_text())
    largest, found = compare_exports(
        args.whole, args.cut, correspondence,
        [json.loads(text) for text in args.drivers],
        [json.loads(text) for text in args.states])
    for description, difference in found.items():
        print(f'{difference:.3e}  {description}')
    print(f'largest difference: {largest:.3e} over {len(correspondence)} parts')
    return 0


if __name__ == '__main__':
    sys.exit(main())


#: Five input assignments: two ends of the ranges and two interior pairs
#: (the defaults are always included), the state at its default and at one
#: other value.
ASSIGNMENTS = [
    {'pedal': 0., 'steer': -30.}, {'pedal': 10., 'steer': 30.},
    {'pedal': 7.5, 'steer': -12.}, {'pedal': 1.25, 'steer': 20.},
]
STATES = [{'count': 3}]


@needs_openscad
class PropertyTest(TestCase):

    def test_c5_every_kept_part_keeps_its_world_matrix_at_every_input(self):
        whole, whole_dir = whole_car()
        cut, cut_dir = cut_car()
        largest, found = compare_exports(
            whole_dir, cut_dir, [[list(a), list(b)] for a, b in CAR_PARTS],
            ASSIGNMENTS, STATES)
        self.assertEqual(len(found), 10)
        self.assertLess(largest, 1e-9, found)
        # The world matrices are not all the identity: the comparison reads
        # something.
        scope = resolved_scope(whole, {'pedal': 10., 'steer': 30.})
        moved = world_matrix(whole, CAR_PARTS[0][0], scope)
        self.assertGreater(abs(moved[0][3]) + abs(moved[1][3])
                           + abs(moved[2][3]), 1.0)

    def test_c5_the_comparison_can_fail(self):
        whole, _ = whole_car()
        cut, _ = cut_car()
        spoiled = copy.deepcopy(cut)
        joined = at(spoiled['root'], ('front', JOINED_LEFT))
        joined['operations'] = list(reversed(joined['operations']))
        differences = world_difference(
            whole, spoiled, [[list(a), list(b)] for a, b in CAR_PARTS],
            {'pedal': 7.5, 'steer': -12.})
        self.assertGreater(max(differences.values()), 1e-3)
        # The parts the spoiled entry does not hold still agree.
        self.assertLess(
            differences[CAR_PARTS[4][0], CAR_PARTS[4][1]], 1e-9)

    def test_c5_the_command_line_runs_it_on_two_directories(self):
        _, whole_dir = whole_car()
        _, cut_dir = cut_car()
        correspondence = workshop().base / 'correspondence.json'
        correspondence.write_text(json.dumps(
            [[list(a), list(b)] for a, b in CAR_PARTS]))
        with mock.patch('builtins.print') as shown:
            self.assertEqual(main([str(whole_dir), str(cut_dir),
                                   str(correspondence),
                                   '--drivers', '{"pedal": 10, "steer": 30}',
                                   '--states', '{"count": 3}']), 0)
        self.assertIn('largest difference: ', shown.call_args.args[0])


# -- D: the rest of the document ----------------------------------------------


def expanded(value, bindings):
    """`value` with every reference to a binding replaced by its
    parenthesized expression, so two documents numbering their bindings
    differently can be compared."""
    table = {entry['name']: entry['expression'] for entry in bindings}

    def text(string):
        while True:
            replaced = re.sub(
                r'(?<![\w.$])_b\d+(?![\w])',
                lambda match: f'({table[match.group(0)]})', string)
            if replaced == string:
                return string
            string = replaced

    if isinstance(value, str):
        return text(value)
    if isinstance(value, list):
        return [expanded(item, bindings) for item in value]
    if isinstance(value, dict):
        return {key: expanded(item, bindings) for key, item in value.items()}
    return value


@needs_openscad
class DocumentTest(TestCase):

    def setUp(self):
        self.whole, self.whole_dir = whole_car()
        self.cut, self.cut_dir = cut_car()

    def test_d1_the_layer_is_named_before_the_root_and_only_in_a_cut(self):
        self.assertEqual(self.cut['layer'], 'brakes')
        keys = list(self.cut)
        self.assertEqual(keys.index('layer'), keys.index('root') - 1)
        self.assertLess(keys.index('machine'), keys.index('layer'))
        self.assertNotIn('layer', self.whole)

    def test_d2_the_layers_are_those_a_kept_entry_names_in_cut_order(self):
        self.assertEqual(self.cut['layers'], [
            {'key': 'wheels', 'label': 'Wheels'},
            {'key': 'brakes', 'label': 'Braking'}])
        self.assertEqual(
            [layer['key'] for layer in self.whole['layers']],
            ['trim', 'wheels', 'brakes', 'empty'])

    def test_d3_the_machine_is_whole(self):
        for key in ('drivers', 'states', 'instructions', 'animation', 'app'):
            with self.subTest(key=key):
                self.assertEqual(self.cut.get(key), self.whole.get(key))
        self.assertEqual(
            expanded(self.cut['machine'], self.cut['bindings']),
            expanded(self.whole['machine'], self.whole['bindings']))

    def test_d3_every_joint_of_the_machine_stands_somewhere_in_a_cut(self):
        whole, cut = whole_rig()[0], cut_rig()[0]
        self.assertTrue(whole['places'])
        self.assertEqual(list(cut['places']), list(whole['places']))
        self.assertEqual(expanded(cut['places'], cut.get('bindings', [])),
                         expanded(whole['places'], whole.get('bindings', [])))
        # A model whose parts have no joint has none, cut or whole.
        self.assertNotIn('places', self.whole)
        self.assertNotIn('places', self.cut)

    def test_d4_pieces_and_files_are_the_kept_parts_only(self):
        whole_root = self.whole['root']
        counts = {}
        for whole_path, _ in CAR_PARTS:
            piece = at(whole_root, whole_path)['piece']
            counts[piece] = counts.get(piece, 0) + 1
        expected = [dict(piece, count=counts[piece['id']])
                    for piece in self.whole['pieces']
                    if piece['id'] in counts]
        self.assertEqual(self.cut['pieces'], expected)
        self.assertGreater(len(self.whole['pieces']), len(expected))
        for _, cut_path in CAR_PARTS:
            self.assertIn(at(self.cut['root'], cut_path)['piece'],
                          [piece['id'] for piece in self.cut['pieces']])
        files = set(models_under(self.cut_dir))
        self.assertEqual(files, named_files(self.cut))
        self.assertLess(len(files), len(models_under(self.whole_dir)))
        self.assertTrue(any('MarkedDrum' in name and 'marking' in name
                            for name in files))
        self.assertFalse(any('Spoiler' in name for name in files))

    def test_d5_the_version_is_the_one_the_cut_content_needs(self):
        self.assertEqual(self.cut['version'], 18)
        self.assertEqual(self.whole['version'], 18)


@needs_openscad
class RunningTest(TestCase):

    def setUp(self):
        self.whole, _ = whole_rig()
        self.cut, _ = cut_rig()

    def test_d6_the_controls_follow_the_cut_tree(self):
        whole, cut = self.whole['controls'], self.cut['controls']
        self.assertEqual(sorted(whole),
                         ['slide carriage', 'swing', 'turn arm'])
        # The button's part is dropped; its instruction stays.
        self.assertEqual(sorted(cut), ['slide carriage', 'turn arm'])
        self.assertIn('Swing', self.cut['instructions'])
        # `arm` and `carriage` are the joints of kept controls: not joined.
        self.assertEqual(shape(self.cut['root']), ('Grip', [
            ('arm', [('hand', [('finger', []), ('palm', [])])]),
            ('carriage', [('sled', [('runner', []), ('stop', [])])]),
        ]))
        self.assertEqual(cut['turn arm']['part'], ['arm', 'hand', 'finger'])
        self.assertEqual(cut['turn arm']['joint'], ['arm'])
        self.assertNotIn('operation_span', cut['turn arm'])
        for field in ('part', 'joint', 'operation_span'):
            self.assertEqual(cut['slide carriage'][field],
                             whole['slide carriage'][field])
        self.assertIn('operation_span', whole['slide carriage'])
        for name, entry in cut.items():
            with self.subTest(control=name):
                joint = at(self.cut['root'], entry['joint'])
                at(self.cut['root'], entry['part'])
                if 'operation_span' in entry:
                    first, last = entry['operation_span']
                    self.assertLessEqual(last, len(joint['operations']))
                    whole_joint = at(self.whole['root'],
                                     whole[name]['joint'])
                    self.assertEqual(joint['operations'],
                                     whole_joint['operations'])

    def test_d6_a_joint_that_is_the_only_child_of_a_group_is_joined_inside(
            self):
        cutting = one_layer()
        key = Layer('k', label='K')
        tree = group('R', [
            group('A', [group('B', [part('p1'), part('p2')],
                              operations=[['t', ['1', '0', '0']]])],
                  operations=[['t', ['0', '2', '0']]], layers=[key]),
            part('X', layers=[key]),
        ])
        controls = {'c': {'kind': 'turn', 'part': ['A', 'B', 'p1'],
                          'input': 'i', 'per_unit': 1.0,
                          'joint': ['A', 'B'], 'coordinate': 'A.B.q',
                          'axis': [0., 0., 1.], 'origin': [0., 0., 0.],
                          'operation_span': [0, 1]}}
        joints = cutting.joint_groups(tree, 'k', controls)
        self.assertEqual(joints, {('A', 'B')})
        cut, paths = cutting.cut_tree(tree, 'k', 'K', joints)
        self.assertEqual(shape(cut), ('K', [
            ('A · B', [('p1', []), ('p2', [])]), ('X', [])]))
        self.assertEqual(paths[('A', 'B')], ('A · B',))
        rewritten = cutting.rewrite_controls(controls, paths)
        self.assertEqual(rewritten['c']['part'], ['A · B', 'p1'])
        self.assertEqual(rewritten['c']['joint'], ['A · B'])
        self.assertEqual(rewritten['c']['operation_span'], [0, 1])
        joined = cut['children'][0]
        self.assertEqual(joined['operations'],
                         [['t', ['1', '0', '0']], ['t', ['0', '2', '0']]])

    def test_d6_a_control_whose_part_is_dropped_keeps_no_joint(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        tree = group('R', [
            group('A', [group('B', [part('p1')]), part('D', layers=[])],
                  layers=[]),
            part('X'),
        ])
        # `p1` and `X` are on the layer; `D` is not.
        tree['children'][0]['children'][0]['layers'] = [key]
        tree['children'][1]['layers'] = [key]
        dropped = {'c': {'kind': 'button', 'part': ['A', 'D'],
                         'instruction': 'go', 'joint': ['A'],
                         'coordinate': 'A.q', 'axis': [0., 0., 1.],
                         'origin': [0., 0., 0.]}}
        kept = {'c': dict(dropped['c'], part=['A', 'B', 'p1'])}
        self.assertEqual(cutting.joint_groups(tree, 'k', dropped), set())
        self.assertEqual(cutting.joint_groups(tree, 'k', kept), {('A',)})
        cut, paths = cutting.cut_tree(tree, 'k', 'K', set())
        self.assertEqual(shape(cut), ('K', [('A · B', [('p1', [])]),
                                            ('X', [])]))
        self.assertEqual(cutting.rewrite_controls(dropped, paths), {})
        cut, _ = cutting.cut_tree(tree, 'k', 'K', {('A',)})
        self.assertEqual(shape(cut), ('K', [('A', [('B', [('p1', [])])]),
                                            ('X', [])]))


# -- W1: a whole export is the one the base wrote -----------------------------


@needs_openscad
class WholeTest(TestCase):

    def test_w1_the_whole_export_is_the_one_the_base_wrote(self):
        _, output = whole_car()
        self.assertEqual(sha256(output / 'manifest.json'), WHOLE_SHA256)
        self.assertEqual(models_under(output), WHOLE_MODELS)
        manifest = json.loads((output / 'manifest.json').read_text())
        self.assertNotIn('layer', manifest)
        self.assertNotIn('source', manifest)


# -- pure functions, on hand-written trees -----------------------------------


def part(name, layers=None, **extra):
    entry = {'name': name, 'type': 'LeafNode', 'color': None, 'mtime': 1,
             'operations': [], 'model': f'models/{name}.stl'}
    if layers is not None:
        entry['layers'] = layers
    entry.update(extra)
    return entry


def group(name, children, layers=None, **extra):
    entry = {'name': name, 'type': 'AssemblyNode', 'color': None, 'mtime': 1,
             'operations': []}
    if layers is not None:
        entry['layers'] = layers
    entry.update(extra)
    entry['children'] = children
    return entry


# -- X1, X2: the page in a real browser ---------------------------------------


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


@contextmanager
def serving(directory):
    server = http.server.ThreadingHTTPServer(
        ('127.0.0.1', 0), partial(_Quiet, directory=str(directory)))
    assert server.server_address[1] != 9010
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_address[1]}'
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


#: The export directory's own page does not keep the handle; this one
#: mounts the manifest through the viewer's bundle (which starts the model's
#: app) and keeps the handle, as `test_layers.py` does.
HARNESS_PAGE = """<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>one-layer harness</title>
    <style>
      html, body { margin: 0; height: 100%; background: #101418; }
      #host { width: 800px; height: 600px; }
    </style>
  </head>
  <body>
    <div id="host"></div>
    <script src="machinome-viewer.js"></script>
    <script>
      MachinomeViewer.mount(document.getElementById('host'), 'manifest.json',
                            {}).then((viewer) => { window.viewer = viewer; });
    </script>
  </body>
</html>
"""


@needs_openscad
class PageTest(TestCase):

    def setUp(self):
        refusal = _playwright_refusal()
        if refusal is not None:
            self.skipTest(refusal)
        self.errors = []

    @contextmanager
    def browsing(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=CHROMIUM_ARGS)
            try:
                page = browser.new_page(viewport={'width': 1000,
                                                  'height': 700})
                page.set_default_timeout(int(BOUND * 1000))
                page.on('pageerror',
                        lambda error: self.errors.append(str(error)))
                page.on('console', lambda message: self.errors.append(
                    message.text) if message.type == 'error' else None)
                yield page
            finally:
                browser.close()

    def exported(self, module, name, layer=None):
        from machinome.core.export import WidgetBundleMissing
        try:
            _, output = workshop().once(module, name, layer, widget=True)
        except WidgetBundleMissing as missing:
            self.skipTest(f'the viewer bundle is not available ({missing})')
        (output / 'harness.html').write_text(HARNESS_PAGE)
        return output

    @needs_toolchain
    def test_x1_the_exported_page_mounts_and_its_app_reads_the_layer(self):
        cut = self.exported('car', 'AppCar', layer='brakes')
        whole = self.exported('car', 'AppCar')
        left = ['front', JOINED_LEFT, 'drum']
        with serving(cut) as base, self.browsing() as page:
            page.goto(f'{base}/harness.html')
            page.wait_for_function('() => window.viewer !== undefined')
            page.wait_for_function(
                "() => document.querySelector('.export-app-label')"
                "?.textContent === 'Braking'")
            self.assertTrue(page.evaluate(
                "() => window.viewer.exported() === window.viewer"
                ".layer('brakes') && window.viewer.exported().label "
                "=== 'Braking'"))
            page.wait_for_function(
                '(path) => window.viewer.partOnScreen(path) !== null',
                arg=left)
        with serving(whole) as base, self.browsing() as page:
            page.goto(f'{base}/harness.html')
            page.wait_for_function('() => window.viewer !== undefined')
            page.wait_for_function(
                "() => document.querySelector('.export-app-label')"
                "?.textContent === 'whole'")
            self.assertIsNone(page.evaluate('() => window.viewer.exported()'))
        self.assertEqual(self.errors, [])

    def test_x2_a_running_one_layer_export_is_accepted_with_its_controls(self):
        output = self.exported('running', 'Rig', layer='grip')
        with serving(output) as base, self.browsing() as page:
            page.goto(f'{base}/harness.html')
            page.wait_for_function('() => window.viewer !== undefined')
            controls = page.evaluate("""() => window.viewer.controls().map(
              (control) => ({name: control.name, part: control.part,
                             joint: control.joint}))""")
            self.assertEqual(
                sorted(controls, key=lambda control: control['name']),
                [{'name': 'slide carriage',
                  'part': ['carriage', 'sled', 'runner'],
                  'joint': ['carriage']},
                 {'name': 'turn arm', 'part': ['arm', 'hand', 'finger'],
                  'joint': ['arm']}])
            self.assertTrue(page.evaluate(
                "() => window.viewer.exported().key === 'grip'"))
        self.assertEqual(self.errors, [])


class PureTest(TestCase):
    """The cut over dictionaries alone, and what it leaves out."""

    def test_a_part_off_the_layer_and_a_group_left_empty_go(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        other = Layer('o', label='O')
        tree = group('R', [
            group('A', [part('p', layers=[key]), part('q')]),
            group('B', [part('r', layers=[other])]),
            group('C', [group('D', [part('s')])], layers=[key]),
            {'name': 'partial', 'type': 'AssemblyNode', 'color': None,
             'mtime': 1, 'operations': []},
        ])
        cut, paths = cutting.cut_tree(tree, 'k', 'K')
        self.assertEqual(shape(cut), ('K', [
            ('A', [('p', [])]),
            ('C · D', [('s', [])]),
        ]))
        self.assertEqual(paths[('C', 'D')], ('C · D',))
        self.assertEqual(paths[('C', 'D', 's')], ('C · D', 's'))
        self.assertNotIn(('B',), paths)
        self.assertNotIn(('A', 'q'), paths)

    def test_the_kept_parts_are_those_on_the_layer_or_under_it(self):
        cutting = one_layer()
        key = Layer('k', label='K')
        tree = group('R', [group('A', [part('p'), part('q')], layers=[key]),
                           part('r')])
        self.assertEqual(cutting.kept_parts(tree, 'k'),
                         {('A', 'p'), ('A', 'q')})
