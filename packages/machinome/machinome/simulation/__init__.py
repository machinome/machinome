# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Simulation: drivers, states, instructions, signals and runs.

A machine that is not periodic -- a printer executing instructions, a
car with independent steering and throttle -- cannot be written as a
function of ADR-008's single looping scalar. This package is the layer
that produces the driver snapshots the node layer already knows how to
bind: state advances here, in exactly one place, and geometry stays a
pure function of the snapshot.

The dependency runs one way. machinome.node never imports this
package; a project declares Drivers as class attributes and the
simulation discovers them off the class -- across the whole linked
tree, by qualified id (`enumeration.qualified_drivers`) -- so a node
without drivers carries no simulation import anywhere.

The exports below are resolved on first access rather than at import,
for the same reason `machinome/node/__init__.py` resolves its backend
exports that way. Importing a submodule runs this file first, so the
eager re-export list this replaces meant that
`from machinome.simulation.enumeration import tree_declares_drivers`
-- what the serializer does on every publication, and the loader on
every node load -- ran `.scenario`, which imports `machinome.test`,
and through it, at the time, the B-rep layer and `cadquery`. A project
that runs no scenario paid for the whole B-rep stack to publish a
document.

Deferral is safe here for the same reason it is safe there: nothing
dispatches on a registry built by these imports, so none of them is
load-bearing for a side effect. And it does not make the test
framework optional -- naming `ScenarioTest` imports it exactly as
before.
"""

from importlib import import_module
from importlib.util import find_spec


# Each deferred export and the submodule that defines it. This is the
# whole public surface of the package; `__all__` is derived from it so
# the two cannot drift apart.
_EXPORTS = {
    'Driver': 'driver',
    'Play': 'play',
    'Follow': 'follow',
    # A state is a driver the machine writes (OpenSpec change
    # ``declare-the-state``). Lazy like every export here: a project
    # that names no `State` imports neither the declaration nor the
    # engine.
    'State': 'state',
    'declared_states': 'state',
    'qualified_states': 'enumeration',
    'qualified_drivers': 'enumeration',
    'qualified_instructions': 'enumeration',
    'Instruction': 'instruction',
    # The three control kinds: which part a person presses, which part
    # a person turns, and which part a person slides. Lazy like every
    # export here -- a model that declares no control never imports the
    # module, and a model that does names them in its class body, which
    # is the first access.
    'Button': 'control',
    'Slide': 'control',
    'Turn': 'control',
    'ScenarioTest': 'scenario',
    'Sim': 'sim',
}

__all__ = list(_EXPORTS)


#: Each name this package no longer exports, and what to write instead:
#: reading one raises `TypeError` saying so, never a bare
#: `AttributeError`.
_REMOVED = {
    'RampProgram': 'an input is moved by a signal: declare an '
                   'Instruction, or call sim.signal(input, to=..., '
                   'duration=...)',
    'RunConflict': 'a signal replaces the one on its way, and what each '
                   'signal did is the status of its entry in the signals '
                   'of what sim.run(seconds) returns',
    'UnsupportedLaw': 'a model the simulation cannot take raises '
                      'ClockedError, imported from '
                      'machinome.simulation.clocked',
    'TooManyCrossings': 'too many events in one run raise ClockedError, '
                        'imported from machinome.simulation.clocked',
    'Crossing': 'the events a run found are the commits of what '
                'sim.run(seconds) returns',
    'Stop': 'the stops a run met are the stops of what sim.run(seconds) '
            'returns',
}


def _load(module_name, requested):
    """Import `.module_name`, blaming `requested` if it cannot be.

    A failed deferred import must not reach the caller as a missing
    attribute: `hasattr` and every other lookup that treats an accessor
    as a probe would turn a broken install into "no such name". The
    original error is re-raised -- same class, same `name`, same
    traceback -- with the requested export spliced into its message, so
    the report says both what is broken and what asked for it.
    """
    try:
        return import_module(f'.{module_name}', __name__)
    except ImportError as failure:
        blame = (f'{failure} (raised resolving {__name__}.{requested} '
                 f'from .{module_name})')
        # Both, deliberately: `ImportError.__str__` reports `msg` when it
        # is set and falls back to `args` otherwise, so setting only one
        # leaves the other stale for anything that reads it directly.
        failure.msg = blame
        failure.args = (blame, *failure.args[1:])
        raise


def _submodule(name):
    """The submodule called `name`, or None when there is no such file.

    Only an absent submodule may become an `AttributeError`; one that
    exists and fails to import is a broken install and reports itself.
    """
    if name.startswith('__') and name.endswith('__'):
        return None
    try:
        if find_spec(f'{__name__}.{name}') is None:
            return None
    except (ImportError, ValueError):
        return None
    return _load(name, name)


def __getattr__(name):
    if name in _REMOVED:
        raise TypeError(
            f'{__name__}.{name} is not a name of machinome: '
            f'{_REMOVED[name]}.')
    module_name = _EXPORTS.get(name)
    if module_name is None:
        # The eager re-exports used to bind every submodule as a side
        # effect of the import machinery, so a consumer could read
        # `machinome.simulation.sim` after importing only the package.
        module = _submodule(name)
        if module is None:
            raise AttributeError(
                f'module {__name__!r} has no attribute {name!r}')
        globals()[name] = module
        return module

    value = getattr(_load(module_name, name), name)
    # Cached before returning, so a later access is a plain dict lookup
    # and a submodule that reads a lazy name off this package during its
    # own import cannot re-enter this accessor forever.
    globals()[name] = value
    return value


def __dir__():
    return sorted({*globals(), *__all__})
