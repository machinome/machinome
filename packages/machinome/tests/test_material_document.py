# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""What a part shows, and the document that publishes it.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository), whose interior is seen
only by hiding its glazing (OpenSpec change `make-a-part-of-a-material`,
design Decisions 5 and 8). `tests/materials_project/` is the probe's scene
written as a model.
"""
import hashlib
import json
import os
import shutil
import warnings
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from solid2 import cube

from machinome.core.serializer import serialize_node
from machinome.material import Color, Material, SurfaceMaterial
from machinome.math import when
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver
from machinome.simulation.enumeration import bind_declared_defaults

from .materials_project import model as cabin
from .test_state_color import document
from .test_when import NAMES as COLOR_NAMES, neutral

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
VIEWER_FIXTURES = PACKAGE.parent / 'machinome-viewer/tests/fixtures'


def to_linear(channel):
    """One sRGB channel of 0 to 255 in linear light (IEC 61966-2-1)."""
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(linear):
    c = 12.92 * linear if linear <= 0.0031308 \
        else 1.055 * linear ** (1 / 2.4) - 0.055
    return min(255, max(0, round(c * 255)))


def mixed(over, under, through, under_through=0.0):
    """`over`'s colour lying on `under`'s, mixed in linear light: `over`
    weighs what it does not let through and `under` what `over` lets
    through of what `under` itself does not, over their sum. Written
    independently of the framework's code."""
    covering, beneath = 1 - through, through * (1 - under_through)
    channels = []
    for i in (1, 3, 5):
        a, b = int(over[i:i + 2], 16), int(under[i:i + 2], 16)
        channels.append(to_srgb((covering * to_linear(a)
                                 + beneath * to_linear(b))
                                / (covering + beneath)))
    return '#' + ''.join(f'{c:02x}' for c in channels)


def look(base_color, metallic, roughness, transmission_weight):
    return {'base_color': base_color, 'metallic': metallic,
            'roughness': roughness, 'transmission_weight': transmission_weight}


def entries(published):
    """Every node entry of a published tree, by its path of names."""
    found = {}

    def visit(entry, path):
        found[path] = entry
        for child in entry.get('children', ()):
            visit(child, f'{path}/{child["name"]}')
    visit(published, published['name'])
    return found


def cabin_document(cls=cabin.Cabin):
    node = cls()
    bind_declared_defaults(node)
    return document(node)


GLASS_LOOK = look('#eef3f2', 0.0, 0.5, 1.0)
PAINT_LOOK = look('#5288a4', 0.0, 0.3, 0.0)


class LookTableTest(TestCase):
    """Every row of the look table, on the scratch model."""

    @classmethod
    def setUpClass(cls):
        cls.document = cabin_document()
        cls.parts = entries(cls.document['root'])

    def colour(self, path):
        return self.parts[f'Cabin/{path}']['color']

    def test_neither(self):
        self.assertIsNone(self.colour('bare'))
        self.assertIsNone(self.document['root']['color'])
        self.assertIsNone(self.colour('lamp'))

    def test_material_only(self):
        self.assertEqual(self.colour('front'), GLASS_LOOK)
        self.assertEqual(self.colour('rear'), GLASS_LOOK)

    def test_surface_only(self):
        self.assertEqual(self.colour('trim'), PAINT_LOOK)

    def test_paint_over_steel_looks_like_the_paint(self):
        self.assertEqual(self.colour('floor'), PAINT_LOOK)
        self.assertEqual(self.colour('seat'), PAINT_LOOK)

    def test_chrome_over_steel(self):
        self.assertEqual(self.colour('knob'), look('#e1e5de', 1.0, 0.05, 0.0))

    def test_window_film_over_glass(self):
        # Clear glass has no colour of its own to show through the film:
        # the pane is the film's colour, letting 0.3 through.
        self.assertEqual(self.colour('filmed'),
                         look('#20242a', 0.0, 0.5, 0.3))

    def test_an_assemblys_look_reaches_an_undeclared_part_not_a_glazed_one(self):
        # The undeclared part publishes nothing and so takes the assembly's
        # look in every reader; the glazed one publishes its glass.
        self.assertIsNone(self.colour('trim/panel'))
        self.assertEqual(self.colour('trim/glass'), GLASS_LOOK)

    def test_a_legacy_string(self):
        self.assertEqual(self.colour('legacy'), '#5b6770')

    def test_the_lens(self):
        lens = self.colour('lamp/lens')
        self.assertEqual(set(lens), {'when', 'on', 'off'})
        self.assertEqual(lens['on'], '#ffe684')
        # CLEAR lets everything through: the glass's colour shows whole.
        self.assertEqual(lens['off'], look('#eef3f2', 0.0, 0.5, 1.0))

    def test_the_document_is_version_16_and_posed(self):
        self.assertEqual(self.document['version'], 16)
        self.assertNotIn('program', self.document)
        self.assertNotIn('clocked', self.document)
        json.dumps(self.document)


class Box(Solid2Node):
    def render(self):
        return cube([1, 1, 1])


def own(node):
    return serialize_node(node, lambda leaf: leaf.name)['color']


class MoreRowsTest(TestCase):

    def test_a_colour_on_glass_is_the_colour_opaque(self):
        class Tinted(Box):
            material = cabin.GLASS
            color = Color('#5C7B89')
        self.assertEqual(own(Tinted()), '#5c7b89')

    def test_paint_over_steel_stays_a_colour(self):
        class Wing(Box):
            material = cabin.STEEL
            color = Color('#5288a4')
        self.assertEqual(own(Wing()), '#5288a4')

    def test_a_string_over_a_material_is_published_as_written(self):
        class Wing(Box):
            material = cabin.GLASS
        wing = Wing()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            wing.color = '#5288A4'
        self.assertEqual(own(wing), '#5288A4')

    def test_a_surface_that_lets_everything_through_shows_the_material(self):
        class Clear(Box):
            material = cabin.STEEL
            surface = cabin.CLEAR
        self.assertEqual(own(Clear()), look('#8a8d8f', 0.0, 0.5, 0.0))

    def test_a_surface_that_lets_light_through_alone(self):
        class Filmed(Box):
            surface = cabin.FILM
        self.assertEqual(own(Filmed()), look('#20242a', 0.0, 0.5, 0.3))

    def test_transmissions_multiply(self):
        half = Material('half', base_color='#808080', transmission_weight=0.5)

        class Filmed(Box):
            material = half
            surface = cabin.FILM
        self.assertEqual(own(Filmed())['transmission_weight'], 0.3 * 0.5)

    def test_a_film_over_steel_shows_the_steel_through(self):
        class Filmed(Box):
            material = cabin.STEEL
            surface = cabin.FILM
        expected = mixed('#20242a', '#8a8d8f', 0.3)
        self.assertNotIn(expected, ('#20242a', '#8a8d8f'))
        self.assertEqual(own(Filmed()), look(expected, 0.0, 0.5, 0.0))

    def test_a_film_over_a_half_clear_material(self):
        # The material shows by what the film lets through, 0.3, of what
        # the material itself does not, 0.5: weights 0.7 and 0.15 over
        # their sum.
        half = Material('half', base_color='#c04020', transmission_weight=0.5)

        class Filmed(Box):
            material = half
            surface = cabin.FILM
        expected = mixed('#20242a', '#c04020', 0.3, 0.5)
        self.assertNotIn(expected, ('#20242a', '#c04020',
                                    mixed('#20242a', '#c04020', 0.3)))
        self.assertEqual(own(Filmed()), look(expected, 0.0, 0.5, 0.3 * 0.5))

    def test_a_clear_surface_over_clear_glass_is_the_glass(self):
        class Clear(Box):
            material = cabin.GLASS
            surface = cabin.CLEAR
        self.assertEqual(own(Clear()), look('#eef3f2', 0.0, 0.5, 1.0))

    def test_a_plain_colours_finish_that_lets_light_through_is_a_look(self):
        class Part(Box):
            color = SurfaceMaterial('veil', base_color='#123456',
                                    metallic=0.1, roughness=0.6,
                                    transmission_weight=0.5)
        self.assertEqual(own(Part()), look('#123456', 0.1, 0.6, 0.5))

    def test_a_plain_colours_metallic_at_another_roughness_is_a_look(self):
        class Part(Box):
            color = SurfaceMaterial('satin', base_color='#123456',
                                    metallic=0.1, roughness=0.3)
        self.assertEqual(own(Part()), look('#123456', 0.1, 0.3, 0.0))

    def test_a_choice_of_two_strings_is_published_as_written(self):
        from machinome.color import color_when
        from machinome.expression_graph import symbol
        part = Box()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            part.color = color_when(symbol('lit') > 0.5, on='#FFE684',
                                    off='#B4B1A4')
        published = own(part)
        self.assertEqual((published['on'], published['off']),
                         ('#FFE684', '#B4B1A4'))

    def test_a_material_alone_that_equals_a_plain_colour_is_the_string(self):
        plain = Material('plain', base_color='#123456', metallic=0.1,
                         roughness=0.6)

        class Part(Box):
            material = plain
        self.assertEqual(own(Part()), '#123456')

    def test_a_surface_that_equals_a_plain_colour_is_the_string(self):
        class Part(Box):
            color = SurfaceMaterial('plain', base_color='#ABCDEF',
                                    metallic=0.1, roughness=0.6)
        self.assertEqual(own(Part()), '#abcdef')

    def test_the_four_keys_and_their_numbers(self):
        class Part(Box):
            material = Material('m', base_color='#010203', metallic=1,
                                roughness=0, transmission_weight=0.25)
        published = own(Part())
        self.assertEqual(list(published), ['base_color', 'metallic',
                                           'roughness', 'transmission_weight'])
        self.assertEqual(json.dumps(published),
                         '{"base_color": "#010203", "metallic": 1.0, '
                         '"roughness": 0.0, "transmission_weight": 0.25}')


class Lens(Solid2Node):
    material = cabin.GLASS

    def render(self):
        return cube([1, 1, 1])


class ColourGlass(Solid2Node):
    def render(self):
        return cube([1, 1, 1])


class TwoColours(AssemblyNode):
    """A lamp whose colour is chosen between two Colors, and nothing else."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    glass = ColourGlass()

    def simulate(self):
        self.glass.color = when(self.switch > 0.5, Color('#FFE684'),
                                Color('#b4b1a4'))


class TwoStrings(TwoColours):
    def simulate(self):
        from machinome.color import color_when
        self.glass.color = color_when(self.switch > 0.5, on='#ffe684',
                                      off='#b4b1a4')


class ClearLens(AssemblyNode):
    """A choice with a look-object side, and no other look."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    glass = ColourGlass()

    def simulate(self):
        self.glass.color = when(self.switch > 0.5, Color('#ffe684'),
                                cabin.CLEAR)


class LitLens(AssemblyNode):
    """A choice whose first side alone is a look object."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    glass = ColourGlass()

    def simulate(self):
        self.glass.color = when(self.switch > 0.5, cabin.CLEAR,
                                Color('#b4b1a4'))


class OnePane(AssemblyNode):
    """One look object, chosen by nothing, and nothing else."""
    glass = Lens()


class SharedCondition(AssemblyNode):
    """A colour chosen by a formula a placement also reads."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    glass = ColourGlass()

    def simulate(self):
        from machinome.math import cos, sin
        travel = (sin(self.switch * 3 + 1) * cos(self.switch * 2 + 7)
                  + sin(self.switch * 5) * 4)
        self.glass.color = when(travel > 0.5, Color('#ffe684'),
                                Color('#b4b1a4'))
        self.glass.translate([travel, 0, 0])


class SlidingCabin(cabin.Cabin):
    """The cabin with a conditional placement beside its looks."""

    def simulate(self):
        self.seat.translate([when(self.switch > 0.5, 10, 0), 0, 0])


class SlidingTwoColours(TwoColours):
    def simulate(self):
        super().simulate()
        self.glass.translate([when(self.switch > 0.5, 10, 0), 0, 0])


class VersionTest(TestCase):
    """Version 16 for a look, above 15 and 14; every other document keeps
    its version."""

    def published(self, cls):
        node = cls()
        bind_declared_defaults(node)
        return document(node)

    def test_each_execution_kind(self):
        for cls, payload in ((cabin.Cabin, None),
                             (cabin.RunningCabin, 'program'),
                             (cabin.ClockedCabin, 'clocked')):
            with self.subTest(root=cls.__name__):
                published = self.published(cls)
                self.assertEqual(published['version'], 16)
                self.assertEqual('program' in published, payload == 'program')
                self.assertEqual('clocked' in published, payload == 'clocked')

    def test_a_look_beside_a_conditional(self):
        self.assertEqual(self.published(SlidingTwoColours)['version'], 15)
        self.assertEqual(self.published(SlidingCabin)['version'], 16)

    def test_two_colours_alone_are_version_14_with_color_whens_bytes(self):
        written = self.published(TwoColours)
        deprecated = self.published(TwoStrings)
        self.assertEqual(written['version'], 14)
        self.assertEqual(deprecated['version'], 14)
        for key in ('root', 'bindings', 'drivers'):
            with self.subTest(key=key):
                if key == 'root':
                    self.assertEqual(json.dumps(written[key]['children']),
                                     json.dumps(deprecated[key]['children']))
                else:
                    self.assertEqual(json.dumps(written.get(key)),
                                     json.dumps(deprecated.get(key)))
        glass = written['root']['children'][0]['color']
        self.assertEqual((glass['on'], glass['off']), ('#ffe684', '#b4b1a4'))

    def test_a_choice_with_a_look_side_alone_is_16(self):
        published = self.published(ClearLens)
        glass = published['root']['children'][0]['color']
        self.assertEqual(glass['off'], look('#ffffff', 0.0, 0.5, 1.0))
        self.assertEqual(published['version'], 16)

    def test_a_choice_whose_first_side_alone_is_a_look_is_16(self):
        published = self.published(LitLens)
        glass = published['root']['children'][0]['color']
        self.assertEqual(glass['on'], look('#ffffff', 0.0, 0.5, 1.0))
        self.assertEqual(glass['off'], '#b4b1a4')
        self.assertEqual(published['version'], 16)

    def test_one_look_chosen_by_nothing_is_16(self):
        published = self.published(OnePane)
        self.assertEqual(published['root']['children'][0]['color'],
                         GLASS_LOOK)
        self.assertEqual(published['version'], 16)

    def test_a_colours_condition_shares_the_documents_bindings(self):
        # The condition is published through the binding table the
        # placements use, not as a text of its own.
        published = self.published(SharedCondition)
        names = {entry['name'] for entry in published['bindings']}
        condition = published['root']['children'][0]['color']['when']
        self.assertTrue(names)
        self.assertRegex(condition, r'^\(_b\d+ > 0\.5\)$')
        self.assertIn(condition[1:condition.index(' ')], names)

    def test_a_numeric_snapshot_publishes_the_chosen_look(self):
        node = cabin.Cabin()
        bind_declared_defaults(node)
        lens = node.lamp.lens
        seen = []
        for value in (0, 1, 0):
            node.set_state(switch=value)
            published = entries(serialize_node(node, lambda leaf: leaf.name))
            seen.append(published['Cabin/lamp/lens']['color'])
            self.assertIs(node.lamp.lens, lens)
        self.assertEqual(seen, [GLASS_LOOK, '#ffe684', GLASS_LOOK])

    def test_the_bindings_pass_reads_a_look_object_as_no_expression(self):
        from machinome.core.serializer import _collect_slots, _tree_expressions
        root = {'name': 'r', 'color': GLASS_LOOK, 'operations': [],
                'children': [{'name': 'c', 'operations': [],
                              'color': {'when': 'x', 'on': '#ffffff',
                                        'off': GLASS_LOOK}}]}
        slots = []
        _collect_slots(root, slots)
        self.assertEqual([slot.get() for slot in slots], ['x'])
        found = []
        _tree_expressions(root, found)
        self.assertEqual(found, ['x'])


#: The SHA-256 of each producer fixture's manifest, `mtime` and `source`
#: neutralised, recorded on the base of the OpenSpec change
#: `read-a-blend-parts-surface` before any source changed (its
#: `evidence/fixtures-base.json`, task 2.1): a document with no coat and no
#: sheen keeps its bytes.
RECORDED = {
    'state-color/posed':
        'dc61b17192fbe923acbbe53a5ac5c28b7a3e5031b0641c1b1f430dd2fe659d51',
    'state-color/powered':
        'e8f68c20429b0a74ad805c4680701f9a6ba064b126cf05ddf13d2af1452c972f',
    'state-color/clocked':
        '61f049b0cf0138ada38b88fdb621d2d86a9807f38ef2f9d094f4fcd13d0098bd',
    'state-color/running':
        '48a606f9152ced0e381e289e07f324c8f5351130df2c6ea0f0e28fd11775f1f3',
    'state-color/invalid-clocked':
        '6a5a851f19af8f9c2dd1fbb1f3875192a7163cf2bca663ec5ea508ca66409097',
    'state-color/relation-property':
        '78480e1b852c17ff5ed5176415ac56610ab52f13591793b79a520136fcb3cec8',
    'state-color/clocked-state':
        '925a95b1ae6bda5d6ef79190df72de9c0f1cf8aaea96bfd594fbd96b2a2eb59d',
    'state-color/publication-safe':
        '4534bfe92b1e4eb59287f49a5372e2f7dd0417413de2b2d9674f632e8de79b14',
    'state-color/publication-unsafe':
        '72821cbf4084562b38ac2fce28108a5cd8d5ffbe1024bc27f23bd79c787764f9',
    'conditional/bench':
        '2799a09148f7b96b5237f1a18a87374dd55b2fd404f81aadfc5be55f0f70e43f',
    'conditional/lamp':
        'dc0742ae97d9fab18e18608991f241d1f9a97e9d422a5fd825110fc06e179133',
    'materials/posed':
        'd0a22fb4d62172179a08e061a485bd059a26abf4e35021a96c3f7d51028eda26',
    'materials/running':
        'dbb4d6014b1252cfabda50f544d378855c29b1f5dbce06251b16281036cebaf0',
    'materials/clocked':
        'e86bd3d9b862eabeb0646cf2b954168c5b67893fc85bc7e2765a8ddbc52f5cdd',
}


class FixtureIdentityTest(TestCase):
    """The colour, conditional and materials fixtures, which publish no
    coat and no sheen, keep their bytes: those committed before this
    change and recorded on its base, `mtime` and `source` aside, which
    record the machine and the checkout."""

    @classmethod
    def setUpClass(cls):
        from machinome.core import builder

        cls.directory = PACKAGE / 'tests/_build_materials_identity'
        shutil.rmtree(cls.directory, ignore_errors=True)
        cls.directory.mkdir(parents=True)
        cls.environment = patch.dict(
            os.environ, SOLID_BUILD_DIR=str(cls.directory / '_solid_build'))
        cls.anchor = patch.object(builder, '_anchor', None)
        cls.environment.start()
        cls.anchor.start()

    @classmethod
    def tearDownClass(cls):
        cls.anchor.stop()
        cls.environment.stop()

    def check(self, fixtures, classes, version):
        from machinome.core.export import export_node

        receipt = json.loads((VIEWER_FIXTURES / fixtures / 'receipt.json')
                             .read_text())
        for name, factory in classes.items():
            with self.subTest(fixture=f'{fixtures}/{name}'):
                folder = self.directory / fixtures / name
                node = factory()
                bind_declared_defaults(node)
                result = export_node(node, str(folder), widget=False)
                self.assertEqual(result['version'], version)
                published = neutral((folder / 'manifest.json').read_bytes())
                self.assertEqual(
                    published,
                    neutral((VIEWER_FIXTURES / fixtures / name
                             / 'manifest.json').read_bytes()))
                self.assertEqual(
                    hashlib.sha256(published.encode()).hexdigest(),
                    RECORDED[f'{fixtures}/{name}'])
                self.assertEqual(
                    {str(path.relative_to(folder)):
                     hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in sorted((folder / 'models').rglob('*.stl'))},
                    receipt['documents'][name]['models'])

    def test_the_colour_fixtures(self):
        from .color_project.model import (
            ClockedStateColor, Clocked, InvalidClocked, Posed, Powered,
            PropertyPosed, PublicationChoice, Running)
        self.check('state-color', dict(zip(COLOR_NAMES, (
            Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
            ClockedStateColor, lambda: PublicationChoice(unsafe=False),
            lambda: PublicationChoice(unsafe=True)))), 14)

    def test_the_conditional_fixtures(self):
        from .when_project.model import Bench, Lamp
        self.check('conditional', {'bench': Bench, 'lamp': Lamp}, 15)

    def test_the_materials_fixtures(self):
        self.check('materials', {'posed': cabin.Cabin,
                                 'running': cabin.RunningCabin,
                                 'clocked': cabin.ClockedCabin}, 16)


##############################################
# A surface's coat and sheen (OpenSpec change `read-a-blend-parts-surface`,
# design Decisions 5, 6 and 8). The showroom is imported where it is used,
# so the module is collected on a source that cannot make it.

#: The look keys of version 17, in the order they are published.
LAYERED_KEYS = ['base_color', 'metallic', 'roughness', 'transmission_weight',
                'coat_weight', 'coat_roughness', 'sheen_weight',
                'sheen_roughness', 'sheen_tint']


def showroom():
    from .coat_project import model
    return model


def coated(base_color, metallic, roughness, transmission_weight,
           coat_weight, coat_roughness):
    return {**look(base_color, metallic, roughness, transmission_weight),
            'coat_weight': coat_weight, 'coat_roughness': coat_roughness}


def sheened(base_color, metallic, roughness, transmission_weight,
            sheen_weight, sheen_roughness, sheen_tint):
    return {**look(base_color, metallic, roughness, transmission_weight),
            'sheen_weight': sheen_weight, 'sheen_roughness': sheen_roughness,
            'sheen_tint': sheen_tint}


LACQUER_LOOK = coated('#5288a4', 0.15, 0.27, 0.0, 0.5, 0.03)
MATT_LOOK = look('#5288a4', 0.15, 0.27, 0.0)
VELVET_LOOK = sheened('#e1caa4', 0.0, 0.88, 0.0, 1.0, 0.5, '#ffffff')
FELT_LOOK = look('#e1caa4', 0.0, 0.88, 0.0)


def published(cls):
    node = cls()
    bind_declared_defaults(node)
    return document(node)


class CoatAndSheenTableTest(TestCase):
    """Each part of the showroom, as its document publishes it."""

    @classmethod
    def setUpClass(cls):
        cls.document = published(showroom().Showroom)
        cls.parts = entries(cls.document['root'])

    def colour(self, path):
        return self.parts[f'Showroom/{path}']['color']

    def test_a_lacquered_panel_and_its_twin(self):
        self.assertEqual(self.colour('lacquered'), LACQUER_LOOK)
        self.assertEqual(self.colour('matt'), MATT_LOOK)

    def test_the_cars_other_coated_materials(self):
        self.assertEqual(self.colour('enamel'),
                         coated('#be221b', 0.08, 0.25, 0.0, 0.5, 0.03))
        self.assertEqual(self.colour('bare_enamel'),
                         look('#be221b', 0.08, 0.25, 0.0))
        self.assertEqual(self.colour('ivory'),
                         coated('#e9ce92', 0.0, 0.32, 0.0, 0.18, 0.03))
        self.assertEqual(self.colour('bare_ivory'),
                         look('#e9ce92', 0.0, 0.32, 0.0))

    def test_a_cloth_with_a_sheen_and_its_twin(self):
        self.assertEqual(self.colour('velvet'), VELVET_LOOK)
        self.assertEqual(self.colour('felt'), FELT_LOOK)

    def test_a_coat_and_a_sheen_together(self):
        satin = self.colour('satin')
        self.assertEqual(list(satin), LAYERED_KEYS)
        self.assertEqual(satin, {
            **look('#7c4f35', 0.0, 0.62, 0.0), 'coat_weight': 0.3,
            'coat_roughness': 0.1, 'sheen_weight': 0.6,
            'sheen_roughness': 0.3, 'sheen_tint': '#ffd8b0'})

    def test_a_coated_glass(self):
        self.assertEqual(self.colour('glass'),
                         coated('#a3c4cc', 0.0, 0.09, 0.91, 0.5, 0.03))

    def test_a_plain_colour(self):
        self.assertEqual(self.colour('plain'), '#869093')

    def test_an_assemblys_lacquer_reaches_an_undeclared_part(self):
        self.assertEqual(self.colour('bonnet'), LACQUER_LOOK)
        self.assertIsNone(self.colour('bonnet/panel'))

    def test_the_lamp_chooses_a_coat_and_a_sheen(self):
        shade, cushion = self.colour('lamp/shade'), self.colour('lamp/cushion')
        self.assertEqual((shade['on'], shade['off']), (LACQUER_LOOK, MATT_LOOK))
        self.assertEqual((cushion['on'], cushion['off']),
                         (VELVET_LOOK, FELT_LOOK))
        self.assertEqual(shade['when'], cushion['when'])

    def test_the_keys_and_their_order(self):
        for path, keys in (('lacquered', LAYERED_KEYS[:6]),
                           ('velvet', LAYERED_KEYS[:4] + LAYERED_KEYS[6:]),
                           ('satin', LAYERED_KEYS),
                           ('matt', LAYERED_KEYS[:4])):
            with self.subTest(part=path):
                self.assertEqual(list(self.colour(path)), keys)

    def test_the_document_is_version_17_and_posed(self):
        self.assertEqual(self.document['version'], 17)
        self.assertNotIn('program', self.document)
        self.assertNotIn('clocked', self.document)
        json.dumps(self.document)


class CoatAndSheenRowsTest(TestCase):
    """A coat and a sheen over and under a material, and the keys a weight
    of 0 leaves out."""

    def test_a_lacquer_over_steel_keeps_its_coat(self):
        class Wing(Box):
            material = cabin.STEEL
            surface = showroom().LACQUER
        self.assertEqual(own(Wing()), LACQUER_LOOK)

    def test_a_material_alone_has_no_coat_and_no_sheen(self):
        class Pane(Box):
            material = cabin.GLASS
        self.assertEqual(list(own(Pane())), LAYERED_KEYS[:4])

    def test_a_coated_film_over_steel_keeps_its_coat_and_lets_nothing_through(self):
        film = SurfaceMaterial('lacquered film', base_color='#20242a',
                               transmission_weight=0.3, coat_weight=0.4,
                               coat_roughness=0.2)

        class Filmed(Box):
            material = cabin.STEEL
            surface = film
        self.assertEqual(own(Filmed()), coated(
            mixed('#20242a', '#8a8d8f', 0.3), 0.0, 0.5, 0.0, 0.4, 0.2))

    def test_a_sheen_over_glass_lets_through_the_product(self):
        veil = SurfaceMaterial('veil', base_color='#e1caa4', roughness=0.9,
                               transmission_weight=0.5, sheen_weight=0.7)

        class Curtain(Box):
            material = cabin.GLASS
            surface = veil
        self.assertEqual(own(Curtain()), sheened(
            '#e1caa4', 0.0, 0.9, 0.5, 0.7, 0.5, '#ffffff'))

    def test_a_coat_on_a_plain_colours_finish_is_not_the_string(self):
        class Part(Box):
            color = SurfaceMaterial('lacquered', base_color='#123456',
                                    metallic=0.1, roughness=0.6,
                                    coat_weight=0.5)
        self.assertEqual(own(Part()),
                         coated('#123456', 0.1, 0.6, 0.0, 0.5, 0.03))

    def test_a_sheen_on_a_plain_colours_finish_is_not_the_string(self):
        class Part(Box):
            color = SurfaceMaterial('sheened', base_color='#123456',
                                    metallic=0.1, roughness=0.6,
                                    sheen_weight=0.5)
        self.assertEqual(own(Part()),
                         sheened('#123456', 0.1, 0.6, 0.0, 0.5, 0.5, '#ffffff'))

    def test_a_roughness_without_a_coat_publishes_four_keys(self):
        class Part(Box):
            color = SurfaceMaterial('paint', base_color='#5288a4',
                                    roughness=0.3, coat_roughness=0.2,
                                    sheen_roughness=0.1,
                                    sheen_tint='#ff0000')
        self.assertEqual(own(Part()), look('#5288a4', 0.0, 0.3, 0.0))

    def test_a_plain_colours_finish_with_layers_at_0_is_the_string(self):
        class Part(Box):
            color = SurfaceMaterial('plain', base_color='#ABCDEF',
                                    metallic=0.1, roughness=0.6,
                                    coat_roughness=0.2, sheen_tint='#ff0000')
        self.assertEqual(own(Part()), '#abcdef')


class Lacquered(Solid2Node):
    def render(self):
        return cube([1, 1, 1])


class CoatVersionTest(TestCase):
    """Version 17 for a coat or a sheen, above 16, 15 and 14; every other
    document as before."""

    def chosen(self, on, off):
        class Chooser(AssemblyNode):
            switch = Driver(default=0.0, range=(0.0, 1.0))
            panel = Lacquered()

            def simulate(self):
                self.panel.color = when(self.switch > 0.5, on, off)
        return published(Chooser)

    def alone(self, surface, sliding=False):
        class Part(Lacquered):
            color = surface

        class Root(AssemblyNode):
            switch = Driver(default=0.0, range=(0.0, 1.0))
            panel = Part()

            def simulate(self):
                if sliding:
                    self.panel.translate([when(self.switch > 0.5, 10, 0), 0, 0])
        return published(Root)

    def test_each_execution_kind(self):
        model = showroom()
        for cls, payload in ((model.Showroom, None),
                             (model.RunningShowroom, 'program'),
                             (model.ClockedShowroom, 'clocked')):
            with self.subTest(root=cls.__name__):
                document_ = published(cls)
                self.assertEqual(document_['version'], 17)
                self.assertEqual('program' in document_, payload == 'program')
                self.assertEqual('clocked' in document_, payload == 'clocked')

    def test_a_coat_alone_and_a_sheen_alone(self):
        model = showroom()
        for surface in (model.LACQUER, model.VELVET, model.SATIN):
            with self.subTest(surface=surface.name):
                self.assertEqual(self.alone(surface)['version'], 17)

    def test_a_coat_beside_a_conditional(self):
        sliding = self.alone(showroom().LACQUER, sliding=True)
        self.assertEqual(sliding['version'], 17)
        self.assertEqual(self.alone(showroom().MATT, sliding=True)['version'],
                         16)

    def test_a_choice_with_one_coated_side(self):
        model = showroom()
        for on, off in ((model.LACQUER, model.MATT),
                        (model.MATT, model.LACQUER),
                        (model.FELT, model.VELVET),
                        (Color('#ffe684'), model.LACQUER)):
            with self.subTest(on=on.name, off=off.name):
                self.assertEqual(self.chosen(on, off)['version'], 17)

    def test_a_look_without_a_coat_or_a_sheen_is_16(self):
        model = showroom()
        self.assertEqual(self.alone(model.MATT)['version'], 16)
        self.assertEqual(self.chosen(model.MATT, model.FELT)['version'], 16)

    def test_a_roughness_without_a_coat_is_not_17(self):
        paint = SurfaceMaterial('paint', base_color='#5288a4', roughness=0.3,
                                coat_roughness=0.2)
        self.assertEqual(self.alone(paint)['version'], 16)
        plain = SurfaceMaterial('plain', base_color='#123456', metallic=0.1,
                                roughness=0.6, coat_roughness=0.2,
                                sheen_roughness=0.1)
        self.assertLess(self.alone(plain)['version'], 16)

    def test_the_gate_reads_the_document(self):
        from machinome.core.serializer import document_version
        layered = {**MATT_LOOK, 'coat_weight': 0.5, 'coat_roughness': 0.03}
        sheen = {**MATT_LOOK, 'sheen_weight': 1.0, 'sheen_roughness': 0.5,
                 'sheen_tint': '#ffffff'}
        for color in (layered, sheen,
                      {'when': 'x', 'on': layered, 'off': '#ffffff'},
                      {'when': 'x', 'on': MATT_LOOK, 'off': sheen}):
            with self.subTest(color=color):
                root = {'name': 'r', 'operations': [],
                        'children': [{'name': 'c', 'operations': [],
                                      'color': color}]}
                self.assertEqual(document_version(root), 17)
        for color in (MATT_LOOK, {'when': 'x', 'on': MATT_LOOK,
                                  'off': '#ffffff'}):
            with self.subTest(color=color):
                root = {'name': 'r', 'operations': [], 'color': color}
                self.assertEqual(document_version(root), 16)

    def test_a_numeric_snapshot_publishes_the_chosen_layer(self):
        node = showroom().Showroom()
        bind_declared_defaults(node)
        seen = []
        for value in (0, 1, 0):
            node.set_state(switch=value)
            parts = entries(serialize_node(node, lambda leaf: leaf.name))
            seen.append((parts['Showroom/lamp/shade']['color'],
                         parts['Showroom/lamp/cushion']['color']))
        self.assertEqual(seen, [(MATT_LOOK, FELT_LOOK),
                                (LACQUER_LOOK, VELVET_LOOK),
                                (MATT_LOOK, FELT_LOOK)])
