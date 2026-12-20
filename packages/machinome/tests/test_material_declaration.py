# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A node declares its material and its surface by their type, and a colour
written as a string is deprecated.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository): its panes take one
colour string, `GLASS`, chosen per instance in `Panel.__init__`, and its
body writes about 870 colour strings in class bodies (OpenSpec change
`make-a-part-of-a-material`, design Decisions 4 and 6).
"""
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path
from unittest import TestCase

from solid2 import cube

from machinome.core.serializer import serialize_node
from machinome.expression_graph import symbol
from machinome.material import Color, Material, SurfaceMaterial
from machinome.math import when
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node

from .test_material import SCRATCH, scratch_module

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent

STEEL = Material('steel', metallic=1, roughness=0.4, base_color='#8a8d8f')
GLASS = Material('glass', base_color='#eef3f2', transmission_weight=1)
PAINT = SurfaceMaterial('paint', base_color='#5288a4', roughness=0.3)
CHROME = SurfaceMaterial('chrome', base_color='#e1e5de', metallic=1,
                         roughness=0.05)


class Box(Solid2Node):
    def render(self):
        return cube([1, 1, 1])


def published(node):
    """The node's published `color`."""
    return serialize_node(node, lambda leaf: leaf.name)['color']


def deprecations(caught):
    return [(Path(w.filename).name, w.lineno, str(w.message))
            for w in caught if w.category is FutureWarning]


class DeclarationTest(TestCase):
    """The one material and the one surface attribute lookup finds."""

    def test_a_material_in_the_body(self):
        class Pane(Box):
            material = GLASS
        self.assertIs(Pane._declared_material, GLASS)
        self.assertIsNone(Pane._declared_surface)

    def test_in_a_bases_body(self):
        class Pane(Box):
            glazing = GLASS

        class Windscreen(Pane):
            pass
        self.assertIs(Windscreen._declared_material, GLASS)

    def test_in_a_plain_mixin(self):
        class Chromed:
            finish = CHROME

        class Handle(Chromed, Box):
            pass
        self.assertIs(Handle._declared_surface, CHROME)
        self.assertIsNone(Handle._declared_material)

    def test_a_subclass_replaces_under_the_same_name(self):
        class Panel(Box):
            material = STEEL

        class Pane(Panel):
            material = GLASS
        self.assertIs(Panel._declared_material, STEEL)
        self.assertIs(Pane._declared_material, GLASS)

    def test_none_or_anything_else_removes_it(self):
        class Panel(Box):
            material = STEEL
            surface = PAINT

        class Plain(Panel):
            material = None
            surface = 'not a surface'
        self.assertIsNone(Plain._declared_material)
        self.assertIsNone(Plain._declared_surface)

    def test_one_constant_on_many_classes(self):
        class Front(Box):
            material = GLASS

        class Rear(AssemblyNode):
            material = GLASS
        self.assertIs(Front._declared_material, GLASS)
        self.assertIs(Rear._declared_material, GLASS)

    def test_a_surface_under_color(self):
        class Knob(Box):
            material = STEEL
            color = CHROME
        self.assertIs(Knob._declared_surface, CHROME)
        self.assertIs(Knob._declared_material, STEEL)

    def test_a_material_held_in_another_value_is_no_declaration(self):
        class Rack(Box):
            choices = (GLASS, STEEL)
            table = {'glass': GLASS}
        self.assertIsNone(Rack._declared_material)

    def test_the_node_base_reads_none(self):
        from machinome.node.base import AbstractBaseNode
        self.assertIsNone(AbstractBaseNode._declared_material)
        self.assertIsNone(AbstractBaseNode._declared_surface)

    def test_a_material_changes_no_identity(self):
        def leaf(declared):
            class Leaf(Box):
                if declared:
                    material = GLASS
                    surface = PAINT
            return Leaf()
        plain, glazed = leaf(False), leaf(True)
        self.assertEqual(type(plain).__qualname__, type(glazed).__qualname__)
        self.assertEqual(plain.uniq_id, glazed.uniq_id)
        self.assertEqual(plain.local_stl, glazed.local_stl)


class RefusalTest(TestCase):
    """Two of one kind, a Material under color, and a colour beside a
    surface, refused when the class is defined."""

    def test_two_materials(self):
        class Panel(Box):
            material = STEEL
        with self.assertRaises(TypeError) as caught:
            class Pane(Panel):
                glass = GLASS
        text = str(caught.exception)
        self.assertIn('Pane has two materials', text)
        self.assertIn('Pane.glass', text)
        self.assertIn('Panel.material', text)
        self.assertIn('a node has one Material', text)
        self.assertIn("assign the new one to 'material'", text)

    def test_two_surfaces(self):
        with self.assertRaises(TypeError) as caught:
            class Knob(Box):
                color = CHROME
                surface = PAINT
        text = str(caught.exception)
        self.assertIn('Knob has two surfaces', text)
        self.assertIn('Knob.color', text)
        self.assertIn('Knob.surface', text)

    def test_two_surfaces_one_from_a_mixin(self):
        class Chromed:
            finish = CHROME
        with self.assertRaisesRegex(TypeError, 'two surfaces'):
            class Handle(Chromed, Box):
                surface = PAINT

    def test_a_material_under_color(self):
        with self.assertRaises(TypeError) as caught:
            class Pane(Box):
                color = GLASS
        text = str(caught.exception)
        self.assertIn('Pane.color is a Material', text)
        self.assertIn('declare the material under another name', text)

    def test_a_colour_string_beside_a_surface(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)

            class Wing(Box):
                color = '#5288a4'
        with self.assertRaises(TypeError) as caught:
            class Painted(Wing):
                surface = PAINT
        text = str(caught.exception)
        self.assertIn('Painted.surface', text)
        self.assertIn('Wing.color', text)
        self.assertIn('one surface', text)

    def test_a_colour_property_beside_a_surface(self):
        with self.assertRaises(TypeError) as caught:
            class Lit(Box):
                surface = PAINT

                @property
                def color(self):
                    return Color('#ff0000')
        self.assertIn('Lit.color', str(caught.exception))
        self.assertIn('Lit.surface', str(caught.exception))

    def test_a_colour_object_beside_a_surface_under_another_name(self):
        with self.assertRaisesRegex(TypeError, 'two surfaces'):
            class Lit(Box):
                surface = PAINT
                color = Color('#ff0000')

    def test_the_declared_surface_itself_under_color_is_one_surface(self):
        class Wing(Box):
            surface = PAINT
            color = PAINT
        self.assertIs(Wing._declared_surface, PAINT)

    def test_two_equal_surfaces_are_still_two(self):
        # One object under two names is one declaration; two objects are
        # two, though every parameter is equal.
        with self.assertRaisesRegex(TypeError, 'two surfaces'):
            class Wing(Box):
                surface = SurfaceMaterial('paint', base_color='#5288a4')
                finish = SurfaceMaterial('paint', base_color='#5288a4')

    def test_color_none_beside_a_surface(self):
        class Wing(Box):
            color = None
            surface = PAINT
        self.assertIs(Wing._declared_surface, PAINT)

    def test_a_colour_assigned_beside_a_declared_surface(self):
        class Wing(Box):
            surface = PAINT

            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.color = Color('#ff0000')
        with self.assertRaises(TypeError) as caught:
            Wing()
        self.assertIn('Wing', str(caught.exception))
        self.assertIn('surface', str(caught.exception))

    def test_none_assigned_beside_a_declared_surface(self):
        class Wing(Box):
            surface = PAINT

            def __init__(self, **kwargs):
                self.color = None
                super().__init__(**kwargs)
        self.assertIsNone(Wing().color)

    def test_a_material_assigned_to_color(self):
        node = Box()
        with self.assertRaises(TypeError) as caught:
            node.color = GLASS
        self.assertIn('is a Material', str(caught.exception))
        self.assertNotIn('color', vars(node))

    def test_a_material_on_an_instance(self):
        class Pane(Box):
            def __init__(self, **kwargs):
                self.glazing = GLASS
                super().__init__(**kwargs)
        node = Pane()
        with self.assertRaises(TypeError) as caught:
            published(node)
        text = str(caught.exception)
        self.assertIn('glazing', text)
        self.assertIn('declared in its class body', text)
        with self.assertRaisesRegex(TypeError, 'glazing'):
            node._colorize(object())

    def test_a_surface_on_an_instance(self):
        node = Box()
        node.finish = PAINT
        with self.assertRaisesRegex(TypeError, 'finish'):
            published(node)

    def test_a_computed_material_under_color(self):
        class Pane(Box):
            @property
            def color(self):
                return GLASS
        with self.assertRaisesRegex(TypeError, 'Pane.color is a Material'):
            published(Pane())
        with self.assertRaisesRegex(TypeError, 'Pane.color is a Material'):
            Pane()._colorize(cube([1, 1, 1]))

    def test_anything_else_under_color(self):
        class Tinted(Box):
            @property
            def color(self):
                return (0.1, 0.2, 0.3)
        with self.assertRaisesRegex(TypeError, r'Tinted.color is \(0.1'):
            published(Tinted())

    def test_a_surface_assigned_under_color_is_accepted(self):
        node = Box()
        node.color = PAINT
        self.assertIs(node.color, PAINT)
        node.color = when(symbol('a') > 0, PAINT, CHROME)


class StepTest(TestCase):
    """A STEP part's colour from its file is a default a surface replaces,
    and it does not warn."""

    def test_a_step_part_takes_a_surface(self):
        from .step_project.parts import ColouredPart

        class Painted(ColouredPart):
            # Resolved against this module's directory.
            step_source = 'step_project/two_products.step'
            surface = PAINT
        self.assertIs(Painted._declared_surface, PAINT)
        node = Painted()
        self.assertEqual(published(node)['base_color'], PAINT.base_color)

    def test_a_step_parts_own_colour_does_not_warn(self):
        from .step_project.parts import ColouredPart
        node = ColouredPart()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            colour = published(node)
            node._colorize(object())
        self.assertIsInstance(colour, str)
        self.assertEqual(deprecations(caught), [])

    def test_a_colour_assigned_to_a_step_part(self):
        # The STEP node keeps an assigned colour in a record of its own;
        # that record is the node's `color`, not a material held on the
        # instance.
        from .step_project.parts import ColouredPart
        node = ColouredPart()
        node.color = Color('#FF0000')
        self.assertEqual(published(node), '#ff0000')
        node._colorize(cube([1, 1, 1]))


class ColourStringTest(TestCase):
    """A colour string warns once at each place it is written."""

    MESSAGE = ("a colour written as a string is deprecated and will be "
               "removed; write Color('{}') from machinome.material")

    def scratch(self, source):
        header = ('from solid2 import cube\n'
                  'from machinome.node.solid2 import Solid2Node\n'
                  'from machinome.node.assembly import AssemblyNode\n'
                  'from machinome.math import when\n')
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            module, path = scratch_module(header + source)
        return module, path, caught, 4

    def test_fifty_panels_through_one_line(self):
        module, path, caught, at = self.scratch(
            'class Panel(Solid2Node):\n'
            '    def __init__(self, color, **kwargs):\n'
            '        self.color = color\n'
            '        super().__init__(**kwargs)\n'
            '    def render(self):\n'
            '        return cube([1, 1, 1])\n'
            'panels = [Panel("#5c7b89") for _ in range(50)]\n')
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 3))
        self.assertIn(self.MESSAGE.format('#5c7b89'), found[0][2])
        with warnings.catch_warnings(record=True) as again:
            warnings.simplefilter('always')
            module.Panel('#5c7b89')
        self.assertEqual(deprecations(again), [])

    def test_a_class_body(self):
        module, path, caught, at = self.scratch(
            'class Glass(Solid2Node):\n'
            '    color = "#5b6770"\n'
            '    def render(self):\n'
            '        return cube([1, 1, 1])\n'
            'class Tinted(Glass):\n'
            '    pass\n'
            'built = [Glass() for _ in range(3)] + [Tinted()]\n')
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 1))
        self.assertIn('Glass.color', found[0][2])
        self.assertIn(self.MESSAGE.format('#5b6770'), found[0][2])
        with warnings.catch_warnings(record=True) as later:
            warnings.simplefilter('always')
            self.assertEqual(published(module.Glass()), '#5b6770')
        self.assertEqual(deprecations(later), [])

    def test_a_plain_mixins_body(self):
        _, path, caught, at = self.scratch(
            'class Grey:\n'
            '    color = "#5b6770"\n'
            'class First(Grey, Solid2Node):\n'
            '    pass\n'
            'class Second(Grey, Solid2Node):\n'
            '    pass\n')
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 3))

    def test_a_decorated_class(self):
        _, path, caught, at = self.scratch(
            'import functools\n'
            'def keep(cls):\n'
            '    return cls\n'
            '@keep\n'
            'class Glass(Solid2Node):\n'
            '    color = "#5b6770"\n')
        self.assertEqual([found[:2] for found in deprecations(caught)],
                         [(path.name, at + 5)])

    def test_when_over_two_strings(self):
        module, path, caught, at = self.scratch(
            'def chosen(c):\n'
            '    return when(c, "#ffe684", "#b4b1a4")\n'
            'first = [chosen(c) for c in (0, 1, 0)]\n')
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 2))
        self.assertIn("Color('#ffe684')", found[0][2])
        self.assertIn("Color('#b4b1a4')", found[0][2])
        self.assertEqual(module.first, ['#b4b1a4', '#ffe684', '#b4b1a4'])

    def test_when_over_two_strings_symbolic(self):
        _, path, caught, at = self.scratch(
            'from machinome.expression_graph import symbol\n'
            'choice = when(symbol("live") > 0.5, "#ffe684", "#b4b1a4")\n')
        self.assertEqual([found[:2] for found in deprecations(caught)],
                         [(path.name, at + 2)])

    def test_a_getter(self):
        module, path, caught, at = self.scratch(
            'class Lit(Solid2Node):\n'
            '    lit = 0\n'
            '    @property\n'
            '    def color(self):\n'
            '        return "#ff4b22" if self.lit else "#682e2a"\n'
            '    def render(self):\n'
            '        return cube([1, 1, 1])\n')
        self.assertEqual(deprecations(caught), [])
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            for lit in (0, 1, 0):
                node = module.Lit()
                node.lit = lit
                published(node)
                node._colorize(object())
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 3))
        self.assertIn('Lit.color', found[0][2])

    def test_a_cached_getter(self):
        module, path, caught, at = self.scratch(
            'from functools import cached_property\n'
            'class Lit(Solid2Node):\n'
            '    @cached_property\n'
            '    def color(self):\n'
            '        return "#ff4b22"\n'
            '    def render(self):\n'
            '        return cube([1, 1, 1])\n')
        self.assertEqual(deprecations(caught), [])
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            for _ in range(2):
                node = module.Lit()
                self.assertEqual(published(node), '#ff4b22')
        found = deprecations(caught)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0][:2], (path.name, at + 3))
        self.assertIn('Lit.color', found[0][2])

    def test_one_line_that_assigns_what_when_chose(self):
        module, path, caught, at = self.scratch(
            'class Glass(Solid2Node):\n'
            '    def render(self):\n'
            '        return cube([1, 1, 1])\n'
            'glass = Glass()\n'
            'for c in (0, 1):\n'
            '    glass.color = when(c, "#ffe684", "#b4b1a4")\n')
        self.assertEqual([found[:2] for found in deprecations(caught)],
                         [(path.name, at + 6)])

    def test_a_malformed_string_is_refused_where_it_is_written(self):
        with self.assertRaisesRegex(ValueError, "'#5c7b8940'"):
            class Pane(Box):
                color = '#5c7b8940'
        node = Box()
        with self.assertRaisesRegex(ValueError, "'red'"):
            node.color = 'red'
        self.assertNotIn('color', vars(node))

        class Lit(Box):
            @property
            def color(self):
                return '#12345'
        with self.assertRaisesRegex(ValueError, "'#12345'"):
            published(Lit())
        with self.assertRaisesRegex(ValueError, "'#12345'"):
            Lit()._colorize(object())
        with self.assertRaisesRegex(ValueError, "'#12'"):
            when(True, '#12', '#ffffff')

    def test_a_malformed_string_in_a_mixin(self):
        class Grey:
            color = 'grey'
        with self.assertRaisesRegex(ValueError, "'grey'"):
            class Part(Grey, Box):
                pass

    def test_color_when_gives_exactly_its_own(self):
        from machinome.color import color_when
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            color_when(True, on='#ffe684', off='#b4b1a4')
            color_when(symbol('a') > 0, on='#ffe684', off='#b4b1a4')
        self.assertEqual(
            [str(w.message) for w in caught if w.category is FutureWarning],
            ['color_when is deprecated and will be removed; write '
             'when(condition, on, off) from machinome.math'] * 2)

    def test_a_markings_colour_does_not_warn(self):
        from .markings_project.dial import Dial
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')

            class Dark(Dial):
                color = Color('#222831')
            node = Dark()
            colour = published(node)
        self.assertEqual(deprecations(caught), [])
        self.assertEqual(colour, '#222831')
        self.assertEqual(Dark.digits.color, '#FFFFFF')

    def test_a_string_publishes_as_written(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)

            class Loud(Box):
                color = '#FF4B22'
        self.assertEqual(published(Loud()), '#FF4B22')


class LazyImportTest(TestCase):
    """A model that uses no material and writes no colour string does not
    import `machinome.material`."""

    def test_the_module_is_imported_on_a_material_or_a_string(self):
        program = (
            'import sys\n'
            'from machinome.node.assembly import AssemblyNode\n'
            'from machinome.node.solid2 import Solid2Node\n'
            'class Plain(Solid2Node):\n'
            '    pass\n'
            'class Held(AssemblyNode):\n'
            '    part = Plain()\n'
            'held = Held()\n'
            'from solid2 import cube\n'
            'from machinome.core.serializer import serialize_node\n'
            'serialize_node(held, lambda leaf: leaf.name)\n'
            'held.part._colorize(cube([1, 1, 1]))\n'
            'print("machinome.material" in sys.modules)\n'
            'import warnings\n'
            'warnings.simplefilter("ignore")\n'
            'class Coloured(Solid2Node):\n'
            '    color = "#ffffff"\n'
            'print("machinome.material" in sys.modules)\n')
        # A node needs its source file, so the program is one.
        SCRATCH.mkdir(exist_ok=True)
        path = Path(tempfile.mkdtemp(prefix='lazy-', dir=SCRATCH)) / 'lazy.py'
        path.write_text(program)
        done = subprocess.run([sys.executable, str(path)],
                              capture_output=True, text=True, cwd=PACKAGE)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        output = done.stdout.split('\n')
        self.assertEqual(output[:2], ['False', 'True'])
