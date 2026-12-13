# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A unit that is only a label: text printed beside a number.

A label has no size. The framework prints it after the number on a
readout, publishes it beside the number in a document, and compares two
of them by their text where they must agree; it never uses one in a
calculation, so nothing is converted because of it. A ratio or a law is
what converts::

    from machinome import units

    digit = Driver(default=0, range=(0, 9), unit=units.label.Label('digit'))

A module whose class body already binds the name ``units`` imports the
class from here instead: ``from machinome.units.label import Label``.

A string where a declaration takes a unit is the same label spelled the
deprecated way. It behaves as the ``Label`` of the same text and reads
back as the string, and its declaration warns once, at the author's own
line, with a ``FutureWarning``; a string will be refused in the next
version. Until then a label is equal to a string of the same text and
hashes as it does, so no comparison or lookup can tell the two spellings
apart. That equality belongs to the deprecated spelling, and goes with
it.

This module imports nothing of machinome: it is on the import path of
every module that declares a unit, the motion layer's included.
"""

import sys
import warnings
from dataclasses import dataclass

__all__ = ('Label',)


@dataclass(frozen=True, eq=False)
class Label:
    """A unit that is only text: ``Label('digit')``.

    ``text`` is a non-empty string, read back as ``.text``. A label
    prints as its text, is equal to a label of the same text, and never
    changes once made. To show no unit, leave ``unit`` out: an empty
    label is refused.
    """

    text: str

    def __post_init__(self):
        if not isinstance(self.text, str) or not self.text:
            hint = (' To show no unit, leave unit out.'
                    if isinstance(self.text, str) else '')
            raise TypeError(f'Label text must be a non-empty string, not '
                            f'{self.text!r}.{hint}')

    def __eq__(self, other):
        if isinstance(other, Label):
            return self.text == other.text
        if isinstance(other, str):
            return self.text == other
        return NotImplemented

    def __hash__(self):
        return hash(self.text)

    def __str__(self):
        return self.text

    def __format__(self, spec):
        return format(self.text, spec)

    def __repr__(self):
        return f'Label({self.text!r})'


def _declared(owner, keyword, value, default=None):
    """Check one unit a declaration was given, where it is made.

    `owner` is the declaration being made -- a driver, a state, a port,
    a joint -- and `value` what was written as `keyword`. `None` and a
    `Label` pass. A string passes as the deprecated spelling of the label
    of the same text, and warns at the statement that made the
    declaration; `default` is the unit a joint falls back to, which the
    warning for an empty string names. Anything else is refused.
    Nothing is stored or returned: the declaration keeps what was
    written, so `.unit` reads back a string as that string.

    The statement that made the declaration is the first frame outside
    the declaration's own construction, which is every frame whose local
    `self` is `owner`: the subclass `__init__` chain of a joint, a
    project's subclass of one included, and a dataclass's generated
    `__init__` and its `__post_init__`. When that statement is in the
    framework's own modules -- the coordinate a joint builds for itself,
    the joint a mate installs, a node package's declaration -- nothing is
    warned. Two limits follow and are accepted: a declaration a
    standard-library call constructs (`dataclasses.replace`) is named at
    that library's line, and a project module placed inside the
    `machinome` namespace counts as the framework.
    """
    if value is None or isinstance(value, Label):
        return
    kind = type(owner).__name__
    if not isinstance(value, str):
        raise TypeError(
            f"{kind}: {keyword}={value!r} is not a label. Write "
            f"{keyword}=units.label.Label('...') with the text to print, "
            f"or leave {keyword} out.")
    frame = sys._getframe(1)
    level = 2
    while frame is not None and _constructs(frame, owner):
        frame = frame.f_back
        level += 1
    if frame is None or _framework(frame):
        return
    warnings.warn(_deprecated(kind, keyword, value, default), FutureWarning,
                  stacklevel=level)


def _constructs(frame, owner):
    """Whether `frame` is a method of the declaration `owner` itself.

    `co_varnames` is read first: `f_locals` is built on every read, and
    only a frame with a local `self` pays for it."""
    return ('self' in frame.f_code.co_varnames
            and frame.f_locals.get('self') is owner)


def _framework(frame):
    """Whether `frame` runs in one of the framework's own modules."""
    name = frame.f_globals.get('__name__', '')
    return name == 'machinome' or name.startswith('machinome.')


def _deprecated(kind, keyword, value, default):
    """The warning a string unit gives."""
    if value:
        return (f'{keyword}={value!r} is a string. Write '
                f'{keyword}=units.label.Label({value!r}) to keep it as the '
                f'label it is. A string will be refused in the next version.')
    if default is None:
        return (f"{keyword}='' is an empty string. Leave {keyword} out to "
                f"show no unit. A string will be refused in the next "
                f"version.")
    return (f"{keyword}='' is an empty string. Leave {keyword} out to show "
            f"{default!r}, the default of a {kind}, or write "
            f"{keyword}=units.label.Label('...'). A string will be refused "
            f"in the next version.")


def _published(unit):
    """`unit` as a document carries it: a label's text, a string as it
    is, `None` as it is."""
    if isinstance(unit, Label):
        return unit.text
    return unit
