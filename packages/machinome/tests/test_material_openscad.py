# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""OpenSCAD draws a look's colour and what passes through, and nothing
else.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository), whose glass is drawn
opaque (OpenSpec change `make-a-part-of-a-material`, design Decision 9).
The alpha is `1 - 0.9 * transmission`, the opacity the browser viewer
draws. The picture test is skipped, and reported as skipped, where
`openscad` is not installed or cannot write a picture.
"""
import os
import re
import shutil
import subprocess
import warnings
from pathlib import Path
from unittest import TestCase, skipIf

from solid2 import cube

from machinome.expression_graph import symbol
from machinome.material import Color
from machinome.math import when
from machinome.node.openscad.writer import scad_text
from machinome.node.solid2 import Solid2Node

from .materials_project import model as cabin

OPENSCAD = shutil.which('openscad')
BUILD = Path(__file__).resolve().parent / '_build_material_openscad'

#: The SCAD text the framework wrote before this change for the colour
#: fixture's glass (`color = '#e5dfce'`), for '#5C7B89' assigned as a
#: string, and for `color_when(switch > 0.5, on='#ff4b22', off='#682e2a')`,
#: each over `cube([1, 1, 1])`; recorded on the bench at e9edff39.
BEFORE = {
    'class': 'color(alpha = 1, c = [0.8980392156862745, 0.8745098039215686, '
             '0.807843137254902]) {\n\tcube(size = [1, 1, 1]);\n}\n',
    'string': 'color(alpha = 1, c = [0.3607843137254902, 0.4823529411764706, '
              '0.5372549019607843]) {\n\tcube(size = [1, 1, 1]);\n}\n',
    'choice': 'color(alpha = 1, c = [(0.40784313725490196 + (((switch > 0.5) '
              '!= 0) * 0.592156862745098)), (0.1803921568627451 + (((switch '
              '> 0.5) != 0) * 0.11372549019607843)), (0.16470588235294117 + '
              '(((switch > 0.5) != 0) * -0.03137254901960784))]) {\n\tcube('
              'size = [1, 1, 1]);\n}\n',
}


class ChosenLens(Solid2Node):
    """The scratch model's lens, its surface assigned rather than
    computed."""
    material = cabin.GLASS

    def render(self):
        return cube([1, 1, 1])


def text(node):
    return scad_text(node._colorize(cube([1, 1, 1])))


def colour_call(scad):
    match = re.match(r'color\(alpha = (.*?), c = \[(.*)\]\) \{', scad)
    assert match, scad
    return match.group(1), match.group(2)


def channels(hex_code):
    return [int(hex_code[i:i + 2], 16) / 255 for i in (1, 3, 5)]


class ScadTextTest(TestCase):

    def test_a_pane_of_glass(self):
        alpha, rgb = colour_call(text(cabin.Pane()))
        self.assertEqual(alpha, '0.1')
        self.assertEqual(rgb, ', '.join(repr(c) for c in channels('#eef3f2')))

    def test_a_film_over_glass(self):
        alpha, rgb = colour_call(text(cabin.FilmPane()))
        self.assertEqual(alpha, '0.73')
        self.assertEqual(rgb, ', '.join(repr(c) for c in channels('#20242a')))

    def test_a_film_over_steel(self):
        from .test_material_document import mixed

        class Filmed(cabin.FilmPane):
            material = cabin.STEEL
        alpha, rgb = colour_call(text(Filmed()))
        self.assertEqual(alpha, '1')
        self.assertEqual(rgb, ', '.join(
            repr(c) for c in channels(mixed('#20242a', '#8a8d8f', 0.3))))

    def test_an_opaque_look_and_no_finish(self):
        for node, hex_code in ((cabin.Knob(), '#e1e5de'),
                               (cabin.Seat(), '#5288a4')):
            with self.subTest(node=type(node).__name__):
                scad = text(node)
                alpha, rgb = colour_call(scad)
                self.assertEqual(alpha, '1')
                self.assertEqual(rgb, ', '.join(repr(c) for c in channels(hex_code)))
                self.assertNotIn('metal', scad)
                self.assertNotIn('rough', scad)

    def test_a_coloured_parts_text_is_unchanged(self):
        from .color_project.model import Glass
        self.assertEqual(text(Glass()), BEFORE['class'])
        glass = Glass()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            glass.color = '#5C7B89'
        self.assertEqual(text(glass), BEFORE['string'])
        glass.color = Color('#5C7B89')
        self.assertEqual(text(glass), BEFORE['string'])

    def test_a_choice_of_two_colours_is_unchanged(self):
        from machinome.color import color_when
        from .color_project.model import Glass
        glass = Glass()
        glass.color = when(symbol('switch') > 0.5, Color('#ff4b22'),
                           Color('#682e2a'))
        self.assertEqual(text(glass), BEFORE['choice'])
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            glass.color = color_when(symbol('switch') > 0.5, on='#ff4b22',
                                     off='#682e2a')
        self.assertEqual(text(glass), BEFORE['choice'])

    def test_a_chosen_look_writes_each_channel_and_the_alpha(self):
        lens = ChosenLens()
        lens.color = when(symbol('switch') > 0.5, cabin.LIT, cabin.CLEAR)
        presentation = lens._colorize(cube([1, 1, 1]))
        scad = scad_text(presentation)
        self.assertIn('?', scad)
        for value, rgb, alpha in ((0, channels('#eef3f2'), 0.1),
                                  (1, channels('#ffe684'), 1.0)):
            with self.subTest(switch=value):
                self.assertEqual([channel.evaluate({'switch': value})
                                  for channel in presentation.rgb], rgb)
                self.assertEqual(presentation.alpha.evaluate({'switch': value}),
                                 alpha)


def without_layers(surface):
    """`surface` with its coat and sheen taken off."""
    from machinome.material import SurfaceMaterial
    return SurfaceMaterial(surface.name, base_color=surface.base_color,
                           metallic=surface.metallic,
                           roughness=surface.roughness,
                           transmission_weight=surface.transmission_weight)


class CoatAndSheenTest(TestCase):
    """OpenSCAD draws neither a coat nor a sheen: the text of a look with
    them is the text of the same look without them (OpenSpec change
    `read-a-blend-parts-surface`, design Decision 5). The showroom is
    imported where it is used."""

    def surfaces(self):
        from machinome.material import SurfaceMaterial
        from .coat_project import model
        return {
            'lacquer': model.LACQUER, 'velvet': model.VELVET,
            'satin': model.SATIN, 'coated glass': model.COATED_GLASS,
            'lacquered colour': SurfaceMaterial(
                'lacquered colour', base_color='#ff4b22', metallic=0.1,
                roughness=0.6, coat_weight=0.5, sheen_weight=0.3),
        }

    def test_a_coated_or_sheened_look(self):
        for name, surface in self.surfaces().items():
            with self.subTest(surface=name):
                layered, bare = ChosenLens(), ChosenLens()
                layered.color = surface
                bare.color = without_layers(surface)
                self.assertEqual(text(layered), text(bare))

    def test_over_a_material(self):
        from .coat_project import model

        class Lacquered(cabin.Seat):
            surface = model.LACQUER

        class Matt(cabin.Seat):
            surface = model.MATT
        self.assertEqual(text(Lacquered()), text(Matt()))

    def test_a_choice_between_two_coated_colours(self):
        """A coat and a sheen on a plain colour's finish leave it a plain
        colour for OpenSCAD: the choice writes what a choice between the
        two colours wrote before this change."""
        from machinome.material import SurfaceMaterial
        from .color_project.model import Glass

        def lacquered(hex_code):
            return SurfaceMaterial(hex_code, base_color=hex_code,
                                   metallic=0.1, roughness=0.6,
                                   coat_weight=0.5, sheen_weight=1)
        glass = Glass()
        glass.color = when(symbol('switch') > 0.5, lacquered('#ff4b22'),
                           lacquered('#682e2a'))
        self.assertEqual(text(glass), BEFORE['choice'])

    def test_a_choice_between_two_coated_looks(self):
        from .coat_project import model
        layered, bare = ChosenLens(), ChosenLens()
        layered.color = when(symbol('switch') > 0.5, model.LACQUER,
                             model.SATIN)
        bare.color = when(symbol('switch') > 0.5, model.MATT,
                          without_layers(model.SATIN))
        self.assertEqual(text(layered), text(bare))
        self.assertIn('?', text(layered))


@skipIf(OPENSCAD is None, 'openscad is not installed')
class PreviewTest(TestCase):
    """OpenSCAD's preview draws the block's colour through a pane."""

    def picture(self, name, source):
        BUILD.mkdir(exist_ok=True)
        scad = BUILD / f'{name}.scad'
        png = BUILD / f'{name}.png'
        scad.write_text(source)
        png.unlink(missing_ok=True)
        command = [OPENSCAD, '--preview', '--imgsize=200,200',
                   '--camera=0,0,0,90,0,0,120', '--projection=o',
                   '--colorscheme=Tomorrow', '-o', str(png), str(scad)]
        # Headless, as the snapshot renderer does: a virtual display.
        if not os.environ.get('DISPLAY') and shutil.which('xvfb-run'):
            command = [shutil.which('xvfb-run'), '-a'] + command
        done = subprocess.run(command, capture_output=True, text=True,
                              timeout=120)
        if done.returncode != 0 or not png.exists() \
                or png.stat().st_size == 0:
            self.skipTest(f'openscad could not write a picture: '
                          f'{done.stderr.strip()[-300:]}')
        return png

    def centre(self, png):
        from PIL import Image
        image = Image.open(png).convert('RGB')
        return image.getpixel((image.width // 2, image.height // 2))

    def test_the_block_shows_through_the_pane(self):
        from .color_project.model import Glass
        block = Glass()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            block.color = '#ff0000'
        behind = scad_text(block._colorize(cube([20, 20, 20], center=True)))
        pane = scad_text(cabin.Pane()._colorize(
            cube([60, 2, 60], center=True)))
        front = 'translate([0, -30, 0]) ' + pane
        glass_only = self.centre(self.picture('pane', front))
        seen = self.centre(self.picture('pane-before-block', behind + front))
        block_only = self.centre(self.picture('block', behind))
        # The block's red reaches the eye through the pane: more red than
        # the pane over the background, less than the bare block.
        self.assertGreater(seen[0] - seen[1], glass_only[0] - glass_only[1])
        self.assertGreater(block_only[0] - block_only[1], 0)
