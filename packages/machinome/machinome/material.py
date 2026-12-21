# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""What a part is made of, and how it is drawn.

A :class:`Material` is the mass of a part; a :class:`SurfaceMaterial` is a
coating on it, a different kind; :class:`Color` is a surface with only a
colour. A node class declares one of each, under whatever names its
project gives them::

    from machinome.material import Material, SurfaceMaterial, Color

    STEEL = Material('steel', density_kg_m3=7850, base_color='#8a8d8f',
                     metallic=1, roughness=0.4)
    GLASS = Material('glass', base_color='#eef3f2', transmission_weight=1)
    PAINT = SurfaceMaterial('body paint', base_color='#5288a4', roughness=0.3)

    class Pane(Solid2Node):
        material = GLASS

    class Wing(Solid2Node):
        material = STEEL
        surface = PAINT

A part shows its surface over its material: what passes through is the
product of what each lets through, the material's colour shows through
the surface by what the surface lets through and the material itself does
not, and the finish is the surface's.

The four look parameters are the base inputs of Blender's Principled BSDF,
by its names, meanings, ranges and defaults (Blender's
``source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc``):

``base_color``
    The colour, written ``'#rrggbb'`` in sRGB as Blender writes a colour
    in hex. With transmission it is also the tint of the light passing
    through, so clear glass is near white. Blender's default, the linear
    grey 0.8, is ``'#e7e7e7'``.
``metallic``
    From 0 (a dielectric) to 1 (a metal). Default 0.
``roughness``
    From 0 (a mirror) to 1 (fully diffuse). Default 0.5.
``transmission_weight``
    From 0 (opaque) to 1 (lets all light through). Default 0.

A :class:`SurfaceMaterial` also takes five inputs of the Principled BSDF's
coat and sheen, by their names, meanings, ranges and defaults in Blender
4.0 (the same source; Blender 4.0.2's fresh node reads Coat Roughness
0.029999999329447746, written 0.03). They are the finish of the part the
surface covers, as its metallic and roughness are; a :class:`Material`
does not take them:

``coat_weight``
    A clear glossy layer over the surface, the lacquer over a car's
    paint, from 0 (none) to 1. Default 0.
``coat_roughness``
    The coat's roughness, from 0 to 1. Default 0.03.
``sheen_weight``
    A soft rim of light at grazing angles, as on cloth, from 0 (none) to
    1. Default 0.
``sheen_roughness``
    The sheen's roughness, from 0 to 1. Default 0.5.
``sheen_tint``
    The sheen's colour, written ``'#rrggbb'`` in sRGB. Default
    ``'#ffffff'``, Blender's linear white.
"""
from dataclasses import dataclass
import math
import re
import sys
import warnings
import weakref

from machinome.expression_graph import GraphValue, symbolic
from machinome.math import _register_chooser, when

__all__ = ['Material', 'SurfaceMaterial', 'Color']

_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')

#: Blender's Principled BSDF defaults, written as this module writes them.
_BASE_COLOR = '#e7e7e7'
_METALLIC = 0.0
_ROUGHNESS = 0.5
_TRANSMISSION = 0.0

#: Blender 4.0's Principled BSDF defaults for a surface's coat and sheen.
_COAT_WEIGHT = 0.0
_COAT_ROUGHNESS = 0.03
_SHEEN_WEIGHT = 0.0
_SHEEN_ROUGHNESS = 0.5
_SHEEN_TINT = '#ffffff'

#: The finish of a plain colour, as every colour has been drawn.
_COLOR_METALLIC = 0.1
_COLOR_ROUGHNESS = 0.6


def _name(owner, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{owner}: material name must be nonempty text, '
                         f'not {value!r}')
    return value


def _positive(owner, value):
    # The rule of `machinome.production.material.positive`, kept here so
    # this module never imports production.
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value <= 0):
        raise ValueError(f'{owner}.density_kg_m3 must be finite and '
                         f'positive, not {value!r}')
    return value


def _colour(owner, value):
    if not isinstance(value, str) or _HEX.fullmatch(value) is None:
        raise ValueError(f'{owner} must be a six-digit #RRGGBB colour, '
                         f'not {value!r}')
    return value.lower()


def _factor(owner, value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not 0 <= value <= 1):
        raise ValueError(f'{owner} must be a number from 0 to 1, '
                         f'not {value!r}')
    return float(value)


def _set_look(made, kind, base_color, metallic, roughness,
              transmission_weight):
    object.__setattr__(made, 'base_color',
                       _colour(f'{kind}.base_color', base_color))
    object.__setattr__(made, 'metallic',
                       _factor(f'{kind}.metallic', metallic))
    object.__setattr__(made, 'roughness',
                       _factor(f'{kind}.roughness', roughness))
    object.__setattr__(made, 'transmission_weight',
                       _factor(f'{kind}.transmission_weight',
                               transmission_weight))


def _set_layers(made, coat_weight, coat_roughness, sheen_weight,
                sheen_roughness, sheen_tint):
    for parameter, value in (('coat_weight', coat_weight),
                             ('coat_roughness', coat_roughness),
                             ('sheen_weight', sheen_weight),
                             ('sheen_roughness', sheen_roughness)):
        object.__setattr__(made, parameter,
                           _factor(f'SurfaceMaterial.{parameter}', value))
    object.__setattr__(made, 'sheen_tint',
                       _colour('SurfaceMaterial.sheen_tint', sheen_tint))


@dataclass(frozen=True)
class Material:
    """The mass of a part: what it is made of.

    ``Material(name, *, density_kg_m3=None, base_color='#e7e7e7',
    metallic=0.0, roughness=0.5, transmission_weight=0.0)``.

    ``name`` is non-empty text and ``density_kg_m3`` is ``None`` or a
    finite positive number, as production has read them since 0.8.0. The
    four look parameters describe the bare material, by the names,
    meanings, ranges and defaults of Blender's Principled BSDF (see the
    module). A part declares its material in its class body, under any
    name: ``material = GLASS``. Glass is
    ``Material('glass', base_color='#eef3f2', transmission_weight=1)``.

    Every parameter is checked here, and a value outside its form is
    refused with ``ValueError``. A colour is kept in lower case. Two
    materials are equal when every parameter is.
    """

    name: str
    density_kg_m3: float | None = None
    base_color: str = _BASE_COLOR
    metallic: float = _METALLIC
    roughness: float = _ROUGHNESS
    transmission_weight: float = _TRANSMISSION

    def __init__(self, name, *, density_kg_m3=None, base_color=_BASE_COLOR,
                 metallic=_METALLIC, roughness=_ROUGHNESS,
                 transmission_weight=_TRANSMISSION):
        object.__setattr__(self, 'name', _name('Material', name))
        if density_kg_m3 is not None:
            _positive('Material', density_kg_m3)
        object.__setattr__(self, 'density_kg_m3', density_kg_m3)
        _set_look(self, 'Material', base_color, metallic, roughness,
                  transmission_weight)


@dataclass(frozen=True)
class SurfaceMaterial:
    """A coating on a part: paint, plating, a film. A different kind from
    a :class:`Material`, with no density.

    ``SurfaceMaterial(name, *, base_color='#e7e7e7', metallic=0.0,
    roughness=0.5, transmission_weight=0.0, coat_weight=0.0,
    coat_roughness=0.03, sheen_weight=0.0, sheen_roughness=0.5,
    sheen_tint='#ffffff')``, the parameters those of Blender's Principled
    BSDF (see the module). A part declares its surface in its class body
    under any name, or as its ``color``: ``surface = PAINT``. A surface
    lets ``transmission_weight`` of the material beneath show through it:
    a window film is ``SurfaceMaterial('film', base_color='#20242a',
    transmission_weight=0.3)``. A lacquered paint has a coat:
    ``SurfaceMaterial('lacquered paint', base_color='#5288a4',
    metallic=0.15, roughness=0.27, coat_weight=0.5)``; a cloth has a
    sheen: ``SurfaceMaterial('cloth', base_color='#e1caa4',
    roughness=0.88, sheen_weight=1)``.

    Every parameter is checked here, and a value outside its form is
    refused with ``ValueError``. A colour is kept in lower case. Two
    surfaces are equal when they are of one class and every parameter is.
    """

    name: str
    base_color: str = _BASE_COLOR
    metallic: float = _METALLIC
    roughness: float = _ROUGHNESS
    transmission_weight: float = _TRANSMISSION
    coat_weight: float = _COAT_WEIGHT
    coat_roughness: float = _COAT_ROUGHNESS
    sheen_weight: float = _SHEEN_WEIGHT
    sheen_roughness: float = _SHEEN_ROUGHNESS
    sheen_tint: str = _SHEEN_TINT

    def __init__(self, name, *, base_color=_BASE_COLOR, metallic=_METALLIC,
                 roughness=_ROUGHNESS, transmission_weight=_TRANSMISSION,
                 coat_weight=_COAT_WEIGHT, coat_roughness=_COAT_ROUGHNESS,
                 sheen_weight=_SHEEN_WEIGHT,
                 sheen_roughness=_SHEEN_ROUGHNESS, sheen_tint=_SHEEN_TINT):
        object.__setattr__(self, 'name', _name('SurfaceMaterial', name))
        _set_look(self, 'SurfaceMaterial', base_color, metallic, roughness,
                  transmission_weight)
        _set_layers(self, coat_weight, coat_roughness, sheen_weight,
                    sheen_roughness, sheen_tint)


@dataclass(frozen=True)
class Color(SurfaceMaterial):
    """A surface with only a colour: ``Color('#5288a4')``.

    Its name and its base colour are the colour, in lower case; it is
    drawn as every colour has been, at metallic 0.1 and roughness 0.6,
    lets nothing through, and has no coat and no sheen. A part's
    ``color`` takes one, and
    ``machinome.math.when`` chooses between two by state.
    """

    def __init__(self, hex_code, /):
        if not isinstance(hex_code, str) or _HEX.fullmatch(hex_code) is None:
            raise ValueError(f'Color must be given a six-digit #RRGGBB '
                             f'colour, not {hex_code!r}')
        hex_code = hex_code.lower()
        object.__setattr__(self, 'name', hex_code)
        object.__setattr__(self, 'base_color', hex_code)
        object.__setattr__(self, 'metallic', _COLOR_METALLIC)
        object.__setattr__(self, 'roughness', _COLOR_ROUGHNESS)
        object.__setattr__(self, 'transmission_weight', 0.0)
        _set_layers(self, _COAT_WEIGHT, _COAT_ROUGHNESS, _SHEEN_WEIGHT,
                    _SHEEN_ROUGHNESS, _SHEEN_TINT)


##############################################
# A look chosen by state


@dataclass(frozen=True, eq=False)
class _SurfaceChoice:
    """`when` over two surfaces under a symbolic condition: what a node's
    `color` accepts, chosen at each pose."""
    condition: object
    something: object
    otherwise: object


def _materials(something, otherwise):
    """Whether `when` is choosing between two materials of one kind: two
    `Material`s, or two surfaces (a surface already chosen by state
    included)."""
    surfaces = (SurfaceMaterial, _SurfaceChoice)
    return ((isinstance(something, Material)
             and isinstance(otherwise, Material))
            or (isinstance(something, surfaces)
                and isinstance(otherwise, surfaces)))


def _choose_materials(condition, something, otherwise):
    if isinstance(something, Material):
        raise TypeError(
            f"when(condition, {something!r}, {otherwise!r}): a part's "
            f"Material does not change with its state; choose its surface "
            f"by state under `color`")
    if isinstance(something, _SurfaceChoice) \
            or isinstance(otherwise, _SurfaceChoice):
        raise TypeError(
            'when(condition, ...): a surface chosen by state cannot be '
            'chosen again by another state; choose between two fixed '
            'surfaces')
    return _SurfaceChoice(symbolic(condition), something, otherwise)


_register_chooser(_materials, _choose_materials)


##############################################
# Colour strings, deprecated

#: The lines and getters a colour string was written at, warned once
#: each whatever the warning filters say: `(filename, line)`.
_warned_places = set()

#: The class bodies a colour string was written in, warned once each.
_warned_bodies = weakref.WeakSet()

#: `Color(string)`, made once per string.
_strings = {}


def _from_string(value, where):
    """`Color(value)` for a colour string, refused with `ValueError`
    naming `where` when it is malformed."""
    made = _strings.get(value)
    if made is None:
        try:
            made = Color(value)
        except ValueError as error:
            raise ValueError(f'{where}: {error}') from None
        _strings[value] = made
    return made


def _deprecation(where, *values):
    written = ' and '.join(f'Color({value!r})' for value in values)
    return (f'{where}: a colour written as a string is deprecated and '
            f'will be removed; write {written} from machinome.material')


def _framework(frame):
    """Whether `frame` runs in one of the framework's own modules."""
    name = frame.f_globals.get('__name__', '')
    return name == 'machinome' or name.startswith('machinome.')


def _warn_at(frame, message):
    """Warn `message` once at `frame`'s line, unless the line is the
    framework's or was warned already."""
    if frame is None or _framework(frame):
        return
    place = (frame.f_code.co_filename, frame.f_lineno)
    if place in _warned_places:
        return
    _warned_places.add(place)
    _warn(message, place, frame.f_globals.get('__name__'))


def _warn(message, place, module):
    """Warn `message` at `place`, `(filename, line)`, as a warning raised
    there by `module` is: the module names it for the filters. This
    module keeps its own memory of places, so no registry is kept."""
    warnings.warn_explicit(message, FutureWarning, place[0], place[1],
                           module=module or None)


def _warn_class_body(holder, namespace, where, value):
    """Warn once for the class body `holder` that wrote a colour string,
    at the class statement being executed: the first frame that is not
    building it (a metaclass `__new__` holds its namespace)."""
    if holder in _warned_bodies:
        return
    _warned_bodies.add(holder)
    frame = sys._getframe(1)
    while frame is not None and any(item is namespace
                                    for item in frame.f_locals.values()):
        frame = frame.f_back
    _warn_at(frame, _deprecation(where, value))


def _warn_assignment(node, value):
    """Warn once at the line assigning the string `value` to a node's
    `color`."""
    frame = sys._getframe(1)
    while frame is not None and frame.f_code.co_name == '__setattr__':
        frame = frame.f_back
    _warn_at(frame, _deprecation(f'{type(node).__name__}.color', value))


def _warn_when(something, otherwise):
    """Warn once at the line calling `machinome.math.when` over two colour
    strings; a call made by the framework itself (`color_when`) gives no
    warning of its own."""
    strings = [value for value in (something, otherwise)
               if isinstance(value, str)]
    if not strings:
        return
    frame = sys._getframe(1)
    while frame is not None and frame.f_code is not when.__code__:
        frame = frame.f_back
    if frame is None:
        return
    _warn_at(frame.f_back, _deprecation(
        f'when(condition, {something!r}, {otherwise!r})', *strings))


def _warn_getter(cls, value):
    """Warn once for the getter of a computed `color` that returned the
    string `value`, at its definition: a property's getter, not the
    framework's."""
    for klass in cls.__mro__:
        if 'color' in vars(klass):
            getter = vars(klass)['color']
            break
    else:
        return
    function = getattr(getter, 'fget', None) or getattr(getter, 'func', None)
    code = getattr(function, '__code__', None)
    if code is None:
        return
    module = getattr(function, '__module__', '') or ''
    if module == 'machinome' or module.startswith('machinome.'):
        return
    place = (code.co_filename, code.co_firstlineno)
    if place in _warned_places:
        return
    _warned_places.add(place)
    _warn(_deprecation(f'{klass.__name__}.color', value), place, module)


##############################################
# The look a part shows


@dataclass(frozen=True)
class _Look:
    """What a part shows: Blender's four base inputs, and the coat and the
    sheen of the surface that covers it. `written` is the colour string
    the look was declared with, published as written."""
    base_color: str
    metallic: float
    roughness: float
    transmission_weight: float
    written: str | None = None
    coat_weight: float = _COAT_WEIGHT
    coat_roughness: float = _COAT_ROUGHNESS
    sheen_weight: float = _SHEEN_WEIGHT
    sheen_roughness: float = _SHEEN_ROUGHNESS
    sheen_tint: str = _SHEEN_TINT

    @property
    def plain_finish(self):
        """Whether its finish is a plain colour's, its coat and its sheen
        set aside: what a description, which draws neither, asks."""
        return (self.metallic == _COLOR_METALLIC
                and self.roughness == _COLOR_ROUGHNESS
                and self.transmission_weight == 0)

    @property
    def plain(self):
        """Whether this is a plain colour, drawn as every colour has been:
        a plain colour's finish with neither a coat nor a sheen."""
        return (self.plain_finish and self.coat_weight == 0
                and self.sheen_weight == 0)


@dataclass(frozen=True)
class _LookChoice:
    """A look chosen by state: `on` where the condition is not zero."""
    condition: object
    on: _Look
    off: _Look


def _to_linear(channel):
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_srgb(linear):
    c = (12.92 * linear if linear <= 0.0031308
         else 1.055 * linear ** (1 / 2.4) - 0.055)
    return min(255, max(0, round(c * 255)))


def _mixed(over, under, through, under_through):
    """The colour of `over` lying on `under`, each counted by what it
    shows: `over` by what it does not let through, `1 - through`, and
    `under` by what `over` lets through of what `under` itself does not,
    `through * (1 - under_through)`; the two weights divided by their sum.
    Over an opaque `under` that is `(1 - through)` of `over` and `through`
    of `under`; a clear `under` (glass) has no colour to show, so a film on
    it keeps the film's. Where `over` lets everything through the colour
    is `under`'s. Mixed in linear light by the sRGB curve of IEC
    61966-2-1, as three.js reads a hex colour, and written back as the
    nearest `#rrggbb`."""
    covering = 1 - through
    beneath = through * (1 - under_through)
    if covering == 0:
        return under
    if beneath == 0:
        return over
    total = covering + beneath
    channels = (_to_srgb((covering * _to_linear(int(over[i:i + 2], 16))
                          + beneath * _to_linear(int(under[i:i + 2], 16)))
                         / total)
                for i in (1, 3, 5))
    return '#' + ''.join(f'{channel:02x}' for channel in channels)


def _layers(surface):
    """A surface's coat and sheen, the finish of what it covers."""
    return {'coat_weight': surface.coat_weight,
            'coat_roughness': surface.coat_roughness,
            'sheen_weight': surface.sheen_weight,
            'sheen_roughness': surface.sheen_roughness,
            'sheen_tint': surface.sheen_tint}


def _look_over(surface, material, written=None):
    """The look of `surface` over `material`, either of them None. The
    coat and the sheen are the surface's whenever there is one; a material
    alone has none."""
    if surface is None:
        return _Look(material.base_color, material.metallic,
                     material.roughness, material.transmission_weight)
    if material is None:
        return _Look(surface.base_color, surface.metallic,
                     surface.roughness, surface.transmission_weight, written,
                     **_layers(surface))
    through = surface.transmission_weight
    return _Look(_mixed(surface.base_color, material.base_color, through,
                        material.transmission_weight),
                 surface.metallic, surface.roughness,
                 through * material.transmission_weight,
                 written if through == 0 else None, **_layers(surface))


def _refuse_held(node):
    """Refuse a material or a surface held on the instance under any name
    but `color`: a material is declared in the class body. A value that is
    the node's own `color` (a node type keeping an assigned colour in a
    record of its own) is its colour, not a second one."""
    for attribute, value in vars(node).items():
        if attribute != 'color' and isinstance(
                value, (Material, SurfaceMaterial)):
            if value is getattr(node, 'color', None):
                continue
            raise TypeError(
                f'{node.name} ({type(node).__name__}) holds '
                f'{attribute} = {value!r} on the instance; a material is '
                f'declared in its class body, as `{attribute} = ...` there')


def _declared_elsewhere(cls):
    """Whether `cls` declares its surface under a name other than
    `color`: then `color` is None, or a framework node type's own default
    the declared surface replaces."""
    # Read with a default: a node double of the suite is no node class.
    declared = getattr(cls, '_declared_surface', None)
    return declared is not None and getattr(cls, 'color', None) is not declared


def _check_assigned(node, value):
    """Refuse what a node's `color` must not be assigned: a `Material`, or
    any colour beside a surface its class declares under another name."""
    cls = type(node)
    if isinstance(value, Material):
        raise TypeError(
            f'{cls.__name__}.color = {value!r}: that is a Material; '
            f"`color` names the part's surface (a SurfaceMaterial such as "
            f"Color('#…')): declare the material in the class body under "
            f'another name, as `material = ...`')
    if _declared_elsewhere(cls):
        raise TypeError(
            f'{node.name} ({cls.__name__}): color = {value!r} is assigned '
            f'beside the surface {cls.__name__} declares, '
            f'{cls._declared_surface!r}: a node has one surface; declare '
            f'it as `color = ...` to assign another')


_UNREAD = object()


def _surface_of(node, colour):
    """The surface `colour`, a node's `color`, means: None, a surface, a
    `_SurfaceChoice`, a colour choice, or a string meaning `Color`."""
    if colour is None or isinstance(colour, (SurfaceMaterial,
                                             _SurfaceChoice)):
        return colour
    if isinstance(colour, str):
        _from_string(colour, f'{type(node).__name__}.color')
        # Read off the class, whatever the instance holds: a cached
        # getter has already left its string on the instance.
        _warn_getter(type(node), colour)
        return colour
    choices = sys.modules.get('machinome.color')
    if choices is not None and isinstance(colour, choices._ColorChoice):
        return colour
    if isinstance(colour, Material):
        raise TypeError(
            f'{type(node).__name__}.color is a Material; `color` names the '
            f"part's surface (a SurfaceMaterial such as Color('#…')): "
            f'declare the material under another name, as `material = ...`')
    raise TypeError(
        f'{type(node).__name__}.color is {colour!r}; a part\'s `color` is a '
        f"SurfaceMaterial such as Color('#…'), a choice of two made by "
        f'when, or None')


def _side(surface, material):
    """One side of a choice, a surface or a colour string, over the
    material."""
    if isinstance(surface, str):
        return _look_over(_strings.get(surface) or _from_string(
            surface, 'color'), material, surface)
    return _look_over(surface, material)


def _look(node, colour=_UNREAD):
    """The look `node` shows by its own declarations, or None: its class's
    material beneath its surface (design Decision 5 of the OpenSpec change
    `make-a-part-of-a-material`). `colour` is `node.color` when the caller
    has already read it."""
    _refuse_held(node)
    cls = type(node)
    material = getattr(cls, '_declared_material', None)
    if _declared_elsewhere(cls):
        surface = cls._declared_surface
    else:
        surface = _surface_of(node, node.color if colour is _UNREAD
                              else colour)
    if surface is None:
        return None if material is None else _look_over(None, material)
    if isinstance(surface, str):
        return _look_over(_strings[surface], material, surface)
    if isinstance(surface, SurfaceMaterial):
        return _look_over(surface, material)
    if isinstance(surface, _SurfaceChoice):
        return _LookChoice(surface.condition,
                           _side(surface.something, material),
                           _side(surface.otherwise, material))
    return _LookChoice(surface.condition, _side(surface.on, material),
                       _side(surface.off, material))


def _published_side(look):
    """A look's published form: the string of a plain colour, or the look
    object, its four keys and, from version 17, the coat's two at a coat
    weight above 0 and the sheen's three at a sheen weight above 0. A layer
    at weight 0 draws nothing, so nothing of it is published."""
    if look.plain:
        return look.written if look.written is not None else look.base_color
    published = {'base_color': look.base_color, 'metallic': look.metallic,
                 'roughness': look.roughness,
                 'transmission_weight': look.transmission_weight}
    if look.coat_weight > 0:
        published['coat_weight'] = look.coat_weight
        published['coat_roughness'] = look.coat_roughness
    if look.sheen_weight > 0:
        published['sheen_weight'] = look.sheen_weight
        published['sheen_roughness'] = look.sheen_roughness
        published['sheen_tint'] = look.sheen_tint
    return published


def _published(look, graph_values):
    """A look's published form under a node's `color` key: None, a
    `#rrggbb` string for a plain colour (a string as written), the look
    object, or `{when, on, off}` with either side one of the two."""
    if look is None:
        return None
    if isinstance(look, _LookChoice):
        condition = (look.condition if graph_values
                     else str(GraphValue(look.condition)))
        return {'when': condition, 'on': _published_side(look.on),
                'off': _published_side(look.off)}
    return _published_side(look)


def _alpha(transmission):
    """The opacity the browser viewer draws, `1 - 0.9 * transmission`,
    rounded to twelve places so that a value of the table reads as
    written (0.1, not 0.09999999999999998); 1 itself when nothing
    passes, as every colour has been written."""
    if transmission == 0:
        return 1
    return round(1 - 0.9 * transmission, 12)


def _channels(hex_code):
    return tuple(int(hex_code[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _described_colour(look):
    """The colour of a look in a description, `(rgb, alpha)`: its base
    colour and what passes through as alpha. Metalness, roughness, a coat
    and a sheen have no counterpart there, so a choice is of two plain
    colours by their finish alone."""
    if not isinstance(look, _LookChoice):
        return (_channels(look.written or look.base_color),
                _alpha(look.transmission_weight))
    on, off = look.on, look.off
    if on.plain_finish and off.plain_finish:
        # The text a choice of two colours has always written.
        from machinome.color import _ColorChoice
        return (_ColorChoice(look.condition, on.written or on.base_color,
                             off.written or off.base_color).rgb(), 1)
    condition = GraphValue(look.condition)

    def chosen(something, otherwise):
        return (something if something == otherwise
                else when(condition, something, otherwise))
    rgb = tuple(chosen(a, b) for a, b in zip(_channels(on.base_color),
                                             _channels(off.base_color)))
    return rgb, chosen(_alpha(on.transmission_weight),
                       _alpha(off.transmission_weight))
