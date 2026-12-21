# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""`machinome.material`: a part's material, its surface and a colour.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository), whose glass, brightwork,
paint and rubber are four colour strings told apart only by hue (OpenSpec
change `make-a-part-of-a-material`, design Decisions 1, 2 and 7).
"""
import dataclasses
import importlib.util
import math
import sys
import tempfile
import uuid
import warnings
from pathlib import Path
from unittest import TestCase

from machinome.expression_graph import symbol

HERE = Path(__file__).resolve().parent
#: Scratch modules a warning can name, in an ignored directory.
SCRATCH = HERE / '_build_material_scratch'


def material():
    import machinome.material
    return machinome.material


class ClassesTest(TestCase):
    """The three classes, their parameters and Blender's defaults."""

    def test_blenders_defaults(self):
        # Blender's Principled BSDF declares Base Color (0.8, 0.8, 0.8, 1.0)
        # in linear light, Metallic 0.0, Roughness 0.5 and Transmission
        # Weight 0.0, each a factor from 0 to 1
        # (source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc
        # on Blender's main branch). Blender writes a colour in hex as sRGB:
        # linear 0.8 is sRGB 0.9063, 231 of 255, '#e7e7e7'.
        m = material()
        for made in (m.Material('polymer'), m.SurfaceMaterial('primer')):
            with self.subTest(made=type(made).__name__):
                self.assertEqual(made.base_color, '#e7e7e7')
                self.assertEqual(made.metallic, 0.0)
                self.assertEqual(made.roughness, 0.5)
                self.assertEqual(made.transmission_weight, 0.0)
        self.assertIsNone(m.Material('polymer').density_kg_m3)
        self.assertFalse(hasattr(m.SurfaceMaterial('primer'), 'density_kg_m3'))

    def test_the_hex_default_is_blenders_linear_grey(self):
        # The sRGB curve of IEC 61966-2-1, which Blender's hex field and
        # three.js apply.
        encoded = 1.055 * 0.8 ** (1 / 2.4) - 0.055
        self.assertEqual(round(encoded * 255), 0xe7)
        self.assertEqual(material().Material('x').base_color, '#e7e7e7')

    def test_glass(self):
        glass = material().Material('glass', base_color='#EEF3F2',
                                    transmission_weight=1)
        self.assertEqual(glass.base_color, '#eef3f2')
        self.assertEqual(glass.transmission_weight, 1.0)
        self.assertIsInstance(glass.transmission_weight, float)

    def test_the_fields_and_their_order(self):
        m = material()
        self.assertEqual([f.name for f in dataclasses.fields(m.Material)],
                         ['name', 'density_kg_m3', 'base_color', 'metallic',
                          'roughness', 'transmission_weight'])
        self.assertEqual(
            [f.name for f in dataclasses.fields(m.SurfaceMaterial)],
            ['name', 'base_color', 'metallic', 'roughness',
             'transmission_weight', 'coat_weight', 'coat_roughness',
             'sheen_weight', 'sheen_roughness', 'sheen_tint'])

    def test_name_and_density_keep_their_meaning(self):
        m = material()
        made = m.Material('MDF', density_kg_m3=700)
        self.assertEqual((made.name, made.density_kg_m3), ('MDF', 700))
        self.assertIsInstance(made.density_kg_m3, int)

    def test_numbers_are_stored_as_floats(self):
        made = material().SurfaceMaterial('chrome', metallic=1, roughness=0)
        self.assertIsInstance(made.metallic, float)
        self.assertIsInstance(made.roughness, float)

    def test_the_parameters_after_the_name_are_keywords(self):
        m = material()
        with self.assertRaises(TypeError):
            m.Material('a', 1000)
        with self.assertRaises(TypeError):
            m.SurfaceMaterial('a', '#ffffff')

    def test_frozen(self):
        made = material().Material('a')
        with self.assertRaises(dataclasses.FrozenInstanceError):
            made.metallic = 1.0

    def test_the_module_exports_the_three_classes_only(self):
        m = material()
        self.assertEqual(sorted(m.__all__),
                         ['Color', 'Material', 'SurfaceMaterial'])
        public = {name for name, value in vars(m).items()
                  if not name.startswith('_')
                  and getattr(value, '__module__', None) == m.__name__}
        self.assertEqual(public, {'Color', 'Material', 'SurfaceMaterial'})


class RefusalTest(TestCase):
    """Every parameter is checked where the object is made."""

    def test_a_name_that_is_not_nonempty_text(self):
        m = material()
        for kind in (m.Material, m.SurfaceMaterial):
            for bad in ('', '   ', 5, None):
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError) as caught:
                        kind(bad)
                    text = str(caught.exception)
                    self.assertIn(kind.__name__, text)
                    self.assertIn('material name must be nonempty text', text)
                    self.assertIn(repr(bad), text)

    def test_a_density_that_is_not_finite_and_positive(self):
        m = material()
        for bad in (0, -1, math.nan, math.inf, True, '5'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as caught:
                    m.Material('a', density_kg_m3=bad)
                text = str(caught.exception)
                self.assertIn('Material', text)
                self.assertIn('density_kg_m3 must be finite and positive', text)
                self.assertIn(repr(bad), text)

    def test_a_malformed_colour(self):
        m = material()
        for kind in (m.Material, m.SurfaceMaterial):
            for bad in ('#5c7b8940', 'red', '#123', '5c7b89', '#5c7b8z',
                        5, None):
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError) as caught:
                        kind('a', base_color=bad)
                    text = str(caught.exception)
                    self.assertIn(f'{kind.__name__}.base_color', text)
                    self.assertIn(repr(bad), text)

    def test_a_colour_is_refused_where_it_is_made(self):
        for bad in ('red', '#5c7b8940', '#fff', 0xffffff):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as caught:
                    material().Color(bad)
                self.assertIn(repr(bad), str(caught.exception))
                self.assertIn('Color', str(caught.exception))

    def test_a_number_out_of_its_range(self):
        m = material()
        for kind in (m.Material, m.SurfaceMaterial):
            for parameter in ('metallic', 'roughness', 'transmission_weight'):
                for bad in (2, -0.1, 1.0000001, math.nan, math.inf, True,
                            False, '0.5', None):
                    with self.subTest(kind=kind.__name__, parameter=parameter,
                                      bad=bad):
                        with self.assertRaises(ValueError) as caught:
                            kind('a', **{parameter: bad})
                        text = str(caught.exception)
                        self.assertIn(f'{kind.__name__}.{parameter}', text)
                        self.assertIn(repr(bad), text)

    def test_the_ends_of_the_range_are_accepted(self):
        m = material()
        for parameter in ('metallic', 'roughness', 'transmission_weight'):
            for good in (0, 1, 0.0, 1.0):
                with self.subTest(parameter=parameter, good=good):
                    self.assertEqual(
                        getattr(m.SurfaceMaterial('a', **{parameter: good}),
                                parameter), float(good))


class ColorTest(TestCase):
    """`Color(hex)` is a surface with only a base colour."""

    def test_a_colour_is_a_surface(self):
        m = material()
        paint = m.Color('#5288a4')
        self.assertIsInstance(paint, m.SurfaceMaterial)
        self.assertNotIsInstance(paint, m.Material)
        self.assertEqual((paint.name, paint.base_color, paint.metallic,
                          paint.roughness, paint.transmission_weight),
                         ('#5288a4', '#5288a4', 0.1, 0.6, 0.0))

    def test_it_is_not_a_surface_made_with_the_same_values(self):
        m = material()
        same = m.SurfaceMaterial('#5288a4', base_color='#5288a4',
                                 metallic=0.1, roughness=0.6)
        self.assertNotEqual(m.Color('#5288a4'), same)
        self.assertNotEqual(same, m.Color('#5288a4'))

    def test_case_does_not_matter(self):
        m = material()
        self.assertEqual(m.Color('#FFFFFF'), m.Color('#ffffff'))
        self.assertEqual(hash(m.Color('#FFFFFF')), hash(m.Color('#ffffff')))
        self.assertEqual(m.Color('#ABCDEF').name, '#abcdef')

    def test_its_parameter_is_positional_only(self):
        with self.assertRaises(TypeError):
            material().Color(hex_code='#ffffff')


class EqualityTest(TestCase):
    """Equal when of one class with every parameter equal."""

    def test_two_materials_that_differ_only_in_look(self):
        m = material()
        self.assertNotEqual(m.Material('steel'), m.Material('steel', metallic=1))
        self.assertNotEqual(m.Material('a'), m.Material('a', base_color='#ff0000'))

    def test_equal_materials_hash_alike(self):
        m = material()
        first = m.Material('steel', density_kg_m3=7850, metallic=1)
        second = m.Material('steel', density_kg_m3=7850, metallic=1.0)
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(len({first, second}), 1)

    def test_a_material_is_never_a_surface(self):
        m = material()
        self.assertNotEqual(m.Material('a'), m.SurfaceMaterial('a'))
        self.assertFalse(issubclass(m.Material, m.SurfaceMaterial))
        self.assertFalse(issubclass(m.SurfaceMaterial, m.Material))
        self.assertTrue(issubclass(m.Color, m.SurfaceMaterial))

    def test_the_repr_shows_every_field(self):
        text = repr(material().Material('glass', transmission_weight=1))
        for field in ('name', 'density_kg_m3', 'base_color', 'metallic',
                      'roughness', 'transmission_weight'):
            self.assertIn(field, text)


#: The five parameters of a surface's coat and sheen, with Blender 4.0's
#: defaults as a fresh Principled BSDF reads them in Blender 4.0.2 (OpenSpec
#: change `read-a-blend-parts-surface`, `evidence/defaults.json`): Coat
#: Roughness 0.029999999329447746, written 0.03; Sheen Roughness 0.5; Sheen
#: Tint linear white.
LAYERS = {'coat_weight': 0.0, 'coat_roughness': 0.03, 'sheen_weight': 0.0,
          'sheen_roughness': 0.5, 'sheen_tint': '#ffffff'}
LAYER_NUMBERS = ('coat_weight', 'coat_roughness', 'sheen_weight',
                 'sheen_roughness')


class CoatAndSheenTest(TestCase):
    """A surface's coat and sheen: five parameters by Blender 4.0's names,
    ranges and defaults, which a `Material` does not take (OpenSpec change
    `read-a-blend-parts-surface`, design Decision 5)."""

    def test_blenders_defaults(self):
        surface = material().SurfaceMaterial('primer')
        for name, value in LAYERS.items():
            with self.subTest(parameter=name):
                self.assertEqual(getattr(surface, name), value)
                self.assertIsInstance(getattr(surface, name), type(value))

    def test_a_lacquered_paint(self):
        paint = material().SurfaceMaterial(
            'lacquered paint', base_color='#5288a4', metallic=0.15,
            roughness=0.27, coat_weight=0.5)
        self.assertEqual(paint.coat_weight, 0.5)
        self.assertEqual(paint.coat_roughness, 0.03)
        self.assertEqual(paint.sheen_weight, 0.0)

    def test_each_is_kept_and_numbers_are_floats(self):
        made = material().SurfaceMaterial(
            'velvet', coat_weight=1, coat_roughness=0, sheen_weight=1,
            sheen_roughness=0.25, sheen_tint='#A0B0C0')
        self.assertEqual(
            {name: getattr(made, name) for name in LAYERS},
            {'coat_weight': 1.0, 'coat_roughness': 0.0, 'sheen_weight': 1.0,
             'sheen_roughness': 0.25, 'sheen_tint': '#a0b0c0'})
        for name in LAYER_NUMBERS:
            with self.subTest(parameter=name):
                self.assertIsInstance(getattr(made, name), float)

    def test_a_number_out_of_its_range(self):
        m = material()
        for parameter in LAYER_NUMBERS:
            for bad in (1.5, -0.1, 1.0000001, math.nan, math.inf, True,
                        False, '0.5', None):
                with self.subTest(parameter=parameter, bad=bad):
                    with self.assertRaises(ValueError) as caught:
                        m.SurfaceMaterial('a', **{parameter: bad})
                    text = str(caught.exception)
                    self.assertIn(f'SurfaceMaterial.{parameter}', text)
                    self.assertIn(repr(bad), text)

    def test_the_ends_of_the_range_are_accepted(self):
        m = material()
        for parameter in LAYER_NUMBERS:
            for good in (0, 1, 0.0, 1.0):
                with self.subTest(parameter=parameter, good=good):
                    self.assertEqual(
                        getattr(m.SurfaceMaterial('a', **{parameter: good}),
                                parameter), float(good))

    def test_a_malformed_tint(self):
        for bad in ('white', '#fff', '#ffffff80', 'ffffff', '#fffffz', 5,
                    None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as caught:
                    material().SurfaceMaterial('cloth', sheen_tint=bad)
                text = str(caught.exception)
                self.assertIn('SurfaceMaterial.sheen_tint', text)
                self.assertIn(repr(bad), text)

    def test_the_tint_is_kept_in_lower_case(self):
        m = material()
        self.assertEqual(m.SurfaceMaterial('a', sheen_tint='#ABCDEF')
                         .sheen_tint, '#abcdef')
        self.assertEqual(m.SurfaceMaterial('a', sheen_tint='#ABCDEF'),
                         m.SurfaceMaterial('a', sheen_tint='#abcdef'))

    def test_a_colour_has_the_defaults(self):
        paint = material().Color('#5288a4')
        self.assertEqual({name: getattr(paint, name) for name in LAYERS},
                         LAYERS)

    def test_a_material_has_no_coat_and_no_sheen(self):
        m = material()
        for name, value in LAYERS.items():
            with self.subTest(parameter=name):
                with self.assertRaises(TypeError):
                    m.Material('steel', **{name: value})
                self.assertFalse(hasattr(m.Material('steel'), name))

    def test_two_surfaces_that_differ_only_in_a_layer(self):
        m = material()
        plain = m.SurfaceMaterial('paint')
        for name, value in (('coat_weight', 0.5), ('coat_roughness', 0.2),
                            ('sheen_weight', 1), ('sheen_roughness', 0.3),
                            ('sheen_tint', '#ff0000')):
            with self.subTest(parameter=name):
                self.assertNotEqual(plain,
                                    m.SurfaceMaterial('paint', **{name: value}))

    def test_equal_surfaces_hash_alike(self):
        m = material()
        first = m.SurfaceMaterial('paint', coat_weight=0.5, sheen_weight=1,
                                  sheen_tint='#ABCDEF')
        second = m.SurfaceMaterial('paint', coat_weight=0.5,
                                   sheen_weight=1.0, sheen_tint='#abcdef')
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(len({first, second}), 1)

    def test_the_repr_shows_every_layer(self):
        text = repr(material().SurfaceMaterial('paint', coat_weight=0.5))
        for name in LAYERS:
            self.assertIn(name, text)


def scratch_module(source):
    """Import `source` as a fresh module from its own file, so a warning
    can name its file and line; return the module and the file."""
    SCRATCH.mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='scratch-', dir=SCRATCH))
    name = f'scratch_{uuid.uuid4().hex}'
    path = directory / f'{name}.py'
    path.write_text(source)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module, path


class OldPathTest(TestCase):
    """`machinome.production.material.Material` warns once at each line
    that reads it, and is the same class."""

    MESSAGE = ('machinome.production.material is deprecated and will be '
               'removed; import Material from machinome.material')

    def test_the_importing_line_is_named(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            module, path = scratch_module(
                'x = 1\n'
                'from machinome.production.material import Material\n'
                'made = Material("polymer", density_kg_m3=1000)\n')
        found = [w for w in caught if w.category is FutureWarning]
        self.assertEqual(len(found), 1, [str(w.message) for w in caught])
        self.assertEqual(Path(found[0].filename), path)
        self.assertEqual(found[0].lineno, 2)
        self.assertEqual(str(found[0].message), self.MESSAGE)
        self.assertIsInstance(module.made, material().Material)

    def test_one_warning_for_a_line_read_twice(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            scratch_module(
                'import machinome.production.material as old\n'
                'found = [old.Material for _ in range(2)]\n')
        found = [w for w in caught if w.category is FutureWarning]
        self.assertEqual([(w.lineno, str(w.message)) for w in found],
                         [(2, self.MESSAGE)])

    def test_two_lines_warn_twice(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            scratch_module(
                'import machinome.production.material as old\n'
                'first = old.Material\n'
                'second = old.Material\n')
        self.assertEqual([w.lineno for w in caught
                          if w.category is FutureWarning], [2, 3])

    def test_the_same_class(self):
        import machinome.production.material as old
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            self.assertIs(old.Material, material().Material)

    def test_other_names(self):
        import machinome.production.material as old
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            self.assertTrue(callable(old.positive))
            with self.assertRaises(AttributeError):
                old.Surface  # noqa: B018
        self.assertEqual(caught, [])

    def test_the_framework_reads_the_new_path(self):
        import re
        old = re.compile(r'from (machinome\.production\.material|\.material) '
                         r'import [^\n]*\bMaterial\b|production\.material\.Material')
        root = HERE.parent / 'machinome'
        readers = sorted(str(path.relative_to(root))
                         for path in root.rglob('*.py')
                         if old.search(path.read_text()))
        self.assertEqual(readers, [])


class WhenTest(TestCase):
    """`when` over two materials of one kind."""

    def kinds(self):
        m = material()
        return (m, m.Material('steel', metallic=1), m.Material('glass', transmission_weight=1),
                m.Color('#ff4b22'),
                m.SurfaceMaterial('clear', transmission_weight=1))

    def test_a_plain_condition_returns_the_chosen_object(self):
        from machinome.math import when
        m, steel, glass, lit, clear = self.kinds()
        for condition, chosen in ((True, 0), (1.0, 0), (0, 1), (False, 1)):
            with self.subTest(condition=condition):
                self.assertIs(when(condition, lit, clear), (lit, clear)[chosen])
                self.assertIs(when(condition, steel, glass), (steel, glass)[chosen])

    def test_two_surfaces_under_a_symbolic_condition(self):
        from machinome.math import when
        m, _, _, lit, clear = self.kinds()
        condition = symbol('switch') > 0.5
        chosen = when(condition, lit, clear)
        self.assertIsInstance(chosen, m._SurfaceChoice)
        self.assertIs(chosen.something, lit)
        self.assertIs(chosen.otherwise, clear)
        from machinome.expression_graph import GraphValue
        self.assertEqual(str(GraphValue(chosen.condition)), '(switch > 0.5)')

    def test_two_colours_under_a_symbolic_condition(self):
        from machinome.math import when
        m = material()
        chosen = when(symbol('live') > 0.5, m.Color('#ffe684'), m.Color('#b4b1a4'))
        self.assertIsInstance(chosen, m._SurfaceChoice)

    def test_a_material_does_not_change_with_state(self):
        from machinome.math import when
        _, steel, glass, _, _ = self.kinds()
        with self.assertRaises(TypeError) as caught:
            when(symbol('lever') > 0.5, glass, steel)
        self.assertIn("a part's Material does not change with its state",
                      str(caught.exception))
        self.assertIn('color', str(caught.exception))

    def test_two_kinds_are_refused_whatever_the_condition(self):
        from machinome.color import _ColorChoice  # noqa: F401
        from machinome.math import when
        m, steel, glass, lit, clear = self.kinds()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            choice = when(symbol('a') > 0, '#ffffff', '#000000')
        for something, otherwise in ((glass, lit), (lit, glass),
                                     (steel, clear), ('#ffffff', lit),
                                     (lit, '#ffffff'), (choice, lit),
                                     (lit, choice), (glass, 1.0),
                                     (lit, None)):
            for condition in (True, False, 0.0, symbol('c') > 0):
                with self.subTest(values=(something, otherwise),
                                  condition=condition):
                    with warnings.catch_warnings(), \
                            self.assertRaises(TypeError) as caught:
                        warnings.simplefilter('ignore', FutureWarning)
                        when(condition, something, otherwise)
                    self.assertIn(
                        "two materials of one kind (two Materials, or two "
                        "SurfaceMaterials such as Color('#…'))",
                        str(caught.exception))

    def test_a_surface_chosen_by_state_cannot_be_chosen_again(self):
        from machinome.math import when
        m, _, _, lit, clear = self.kinds()
        choice = when(symbol('a') > 0, lit, clear)
        self.assertIs(when(True, choice, clear), choice)
        self.assertIs(when(False, choice, clear), clear)
        with self.assertRaisesRegex(TypeError, 'chosen by state'):
            when(symbol('b') > 0, choice, clear)
        with self.assertRaisesRegex(TypeError, 'chosen by state'):
            when(symbol('b') > 0, lit, choice)

    def test_machinome_math_never_imports_them(self):
        import subprocess
        program = (
            'import sys\n'
            'import machinome.math as m\n'
            'm.when(True, 1.0, 2.0)\n'
            'print("machinome.material" in sys.modules)\n'
            'import machinome.material\n'
            'print(m.when(False, machinome.material.Color("#ffffff"),'
            ' machinome.material.Color("#000000")).name)\n')
        output = subprocess.run([sys.executable, '-c', program],
                                capture_output=True, text=True, check=True,
                                cwd=HERE.parent).stdout.split('\n')
        self.assertEqual(output[:2], ['False', '#000000'])
