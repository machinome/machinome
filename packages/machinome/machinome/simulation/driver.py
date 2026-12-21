# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Driver declarations.

A driver is a declared input of a machine: geometry stays a pure
function of the snapshot a simulation poses (ADR-056's one guardrail).
That makes the split below the load-bearing decision of this module.
The DECLARATION is frozen class metadata -- default, range, unit, an
optional integer dtype, an optional scale in design units per native
unit -- readable off the class exactly as declared_ports reads a
mechanism's connection points, so a UI or a report can enumerate a
machine's inputs without constructing it. The STATE is built per
simulation, so two simulations over nodes of the same class cannot
observe each other and there is nothing to reset between runs. The
spike conflated the two and had to reset() its way out
(spike/FINDINGS.md seam 2); this does not repeat that.

The dependency runs one way only, and still does: this module imports
the node layer's `DriverDeclaration` marker (so the node layer can
recognize a declaration well enough to qualify it and deliver a state
entry to it), while `machinome.node` imports nothing from here -- a
node that declares no driver never pulls the simulation layer in.
"""

from dataclasses import dataclass

from machinome.node.qualified import DriverDeclaration, declared_drivers_of
from machinome.units.label import _declared


@dataclass(frozen=True)
class Driver(DriverDeclaration):
    """A driver declaration, made as a class attribute on an assembly.

    Frozen on purpose: an attribute that could be assigned here would
    be state shared by every node of the class and every simulation
    over it. `scale` is design units per native unit -- millimetres per
    microstep, say -- and is what lets an instruction state a target in
    the units a maker thinks in while the state stays native.

    `range` is expressed in DESIGN units, like an instruction target
    and unlike `default`, whatever `scale` says: it is the travel a
    maker means, and a presenter converts it through `scale` exactly
    once, the way `native` converts a target. It is presentation
    metadata and nothing anywhere clamps to it -- a machine driven past
    its declared travel is a crash, which is a thing a simulation must
    be able to show rather than silently prevent.

    `unit` is a label, `units.label.Label('digit')`: text the readout
    prints beside the value and the document publishes, never used in a
    calculation, so nothing is converted because of it. Left out, the
    driver shows no unit; a string is the deprecated spelling of the same
    label and warns (`machinome.units.label`).

    It subclasses the node layer's `DriverDeclaration` marker, and the
    dependency still runs one way: the node layer has to RECOGNIZE a
    declaration to qualify it and deliver a state entry to it, while
    what a driver means -- native units, integer rounding -- stays
    here. `machinome.node` imports nothing from this package.

    The read surface comes with the marker: `DriverDeclaration` is a
    descriptor, so a declaration made as `x = Driver(...)` is read
    `self.x` off the node that declares it, and the declaration itself
    off the class. That is node-layer business -- it hands back what
    the node-layer snapshot holds -- and it leaves the fields below
    untouched: the name a declaration is bound under is kept in a
    private non-field slot, so two identical declarations on different
    attributes still compare equal.
    """

    default: object
    range: tuple = None
    unit: object = None
    dtype: type = None
    scale: float = None

    def __post_init__(self):
        _declared(self, 'unit', self.unit)
        if self.dtype not in (None, int, float):
            raise TypeError(
                f'driver dtype must be int, float or None, not {self.dtype!r}')
        if self.dtype is int and not isinstance(self.default, int):
            raise TypeError(
                f'an integer driver counts whole native units, so its '
                f'default must be an int, not {self.default!r}')

    def native(self, target):
        """`target`, expressed in design units, as native driver state.

        The rounding happens ONCE, here, at the moment a design-unit
        target becomes machine state.
        """
        value = target if self.scale is None else target / self.scale
        return round(value) if self.dtype is int else value


def declared_drivers(node_class):
    """Every driver declared on `node_class`, by name.

    Reads the class dictionaries directly, so nothing is instantiated:
    a consumer can enumerate a machine's inputs from the class alone.
    Walked base-first so a subclass redeclaring an inherited driver
    wins -- the same discovery declared_ports performs, deliberately,
    because the two declarations answer the same kind of question.

    Single-class only, and that is its limit: a machine's drivers live
    across its whole tree, and enumerating THOSE is
    `simulation.enumeration.qualified_drivers`, which walks the linked
    tree and keys by qualified id.
    """
    return declared_drivers_of(node_class)
