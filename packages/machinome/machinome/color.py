# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Select a body's declared color from the state that poses it."""
from dataclasses import dataclass
import math
from numbers import Real
import re
import warnings

from machinome.expression_graph import GraphValue, symbolic
from machinome.math import _register_chooser, when

_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')


@dataclass(frozen=True, eq=False)
class _ColorChoice:
    condition: object
    on: str
    off: str

    def rgb(self):
        """The same selection in the existing scalar presentation language."""
        enabled = GraphValue(self.condition) != 0
        return tuple(int(self.off[i:i + 2], 16) / 255
                     + enabled * ((int(self.on[i:i + 2], 16)
                                   - int(self.off[i:i + 2], 16)) / 255)
                     for i in (1, 3, 5))


def _colours(something, otherwise):
    """Whether `machinome.math.when` is choosing between colours: two
    `#RRGGBB` strings or a choice already made by state, each string
    checked whatever the condition is."""
    if not all(isinstance(value, (str, _ColorChoice))
               for value in (something, otherwise)):
        return False
    for name, value in (('something', something), ('otherwise', otherwise)):
        if isinstance(value, str) and _HEX.fullmatch(value) is None:
            raise ValueError(f'when {name} must be a six-digit #RRGGBB '
                             f'colour, not {value!r}')
    # A colour string is deprecated (OpenSpec change
    # `make-a-part-of-a-material`): warned once at the line calling `when`,
    # and not at all when the caller is the framework's own `color_when`,
    # whose own warning its callers keep.
    if isinstance(something, str) or isinstance(otherwise, str):
        from machinome import material
        material._warn_when(something, otherwise)
    return True


def _choose_colours(condition, something, otherwise):
    """Two colours under a symbolic condition: the choice a node's `color`
    accepts and the document publishes as `{when, on, off}`, its condition
    as written."""
    if isinstance(something, _ColorChoice) \
            or isinstance(otherwise, _ColorChoice):
        raise TypeError(
            'when(condition, ...): a colour chosen by state cannot be chosen '
            'again by another state; choose between two fixed #RRGGBB '
            'colours')
    return _ColorChoice(symbolic(condition), something, otherwise)


# The colour kind of `machinome.math.when`, registered as this module is
# imported, which `when` does on the first string it meets.
_register_chooser(_colours, _choose_colours)


def color_when(condition, *, on, off):
    """Deprecated: write ``when(condition, on, off)`` from
    ``machinome.math``, which this calls and returns.

    Warns once per calling line with a ``FutureWarning``, then checks its
    arguments as it always has: both colors are required and validated
    even when one is not selected, a non-finite numeric condition is
    refused, and a condition that is neither a bool, a real nor a symbolic
    scalar is refused. A finite numeric zero selects ``off``; every other
    finite bool or real selects ``on``; a symbolic scalar returns the
    two-color choice a node's ``color`` accepts. Conditional live
    publication requires document 14 and a reader supporting it (API 30).
    """
    warnings.warn('color_when is deprecated and will be removed; write '
                  'when(condition, on, off) from machinome.math',
                  FutureWarning, stacklevel=2)
    for name, value in (('on', on), ('off', off)):
        if not isinstance(value, str) or _HEX.fullmatch(value) is None:
            raise ValueError(f'color_when {name} must be a six-digit #RRGGBB string')
    if isinstance(condition, Real):
        if condition != condition or condition == math.inf or condition == -math.inf:
            raise ValueError('color_when condition must be finite')
    elif symbolic(condition) is None:
        raise TypeError('color_when condition must be a finite bool/real or symbolic scalar')
    return when(condition, on, off)
