# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Every word the simulation no longer has, refused with what to write.

The one place the removed words are spelled. Each is refused where it is
written -- a member of a simulation, a declaration in a class body, a
model reading the time, a name read from `machinome.simulation`, the
import of a module that is no longer there -- with `TypeError`, as a
refused member always is; a model the simulation cannot take is refused
with `MachineError` where the simulation is built. Every message names
what was written and what to write instead.

Every machine is simulated the same way: an input changes by a signal
over a duration of machine time, a run lets that time pass, and a part
that goes at a rate is a motor of the model. What the words below asked
for is written that way.

This module imports nothing when it is imported, so `machinome.simulation`
can install its import hook (`install`) at no cost; the error class of a
refused model is imported when a model is refused.
"""

import sys


##############################################
# A command's options and a directive's

def export_pacing(option):
    """`machinome export --fps` or `--frames`, refused where the command
    reads its options."""
    return (f'machinome export {option} is refused: it paced a timeline, '
            f'and there is none. The viewer runs the machine from the '
            f'moment it is loaded; an instant is `machinome snapshot '
            f'--time SECONDS`, a page\'s `?t=SECONDS` or the directive\'s '
            f'`:t: SECONDS`. Drop {option}.')



##############################################
# A simulation's members

#: The members of a simulation read as values that are no longer there,
#: each with what to write instead.
_READINGS = {
    'tick': 'there is no step to count. Read sim.time, the instant in '
            'seconds.',
    'dt': 'there is no step, and positions are exact at any instant. Read '
          'sim.time.',
    'trajectory': 'nothing is recorded step by step. Read sim.state at the '
                  'instants you need with sim.every(period, fn).',
    'commands': 'what each signal did is the signals of what '
                'sim.run(seconds) returns.',
    'program': 'the machine is identified by sim.identity.',
    'crossings': 'the events the machine found are sim.commits.',
    'clocked': 'every machine is simulated the same way, and there is '
               'nothing to ask.',
    'running': 'every machine is simulated the same way, and there is '
               'nothing to ask.',
}


def _words(**given):
    return ''.join(f', {word}={value!r}' for word, value in given.items()
                   if value is not None)


def _move(input_id, by=None, to=None, duration=None):
    written = f'sim.move({input_id!r}{_words(by=by, to=to, duration=duration)})'
    if input_id == 'time':
        seconds = 'seconds' if by is None else repr(by)
        raise TypeError(
            f'{written} is not a word of this simulation: the clock is not '
            f'moved, time passes. Write sim.run({seconds}).')
    seconds = 'seconds' if duration is None else repr(duration)
    raise TypeError(
        f'{written} is not a word of this simulation: an input changes by '
        f'a signal over a duration of machine time, and a run lets that '
        f'time pass. Write sim.signal({input_id!r}'
        f'{_words(by=by, to=to, duration=duration)}) then '
        f'sim.run({seconds}).')


def _trigger(name):
    raise TypeError(
        f'sim.trigger({name!r}) is not a word of this simulation: an '
        f'instruction is a named signal, sent over its declared duration. '
        f'Write sim.signal({name!r}), then sim.run(...) to let its time '
        f'pass.')


def _rate(input_id, rate):
    raise TypeError(
        f'sim.rate({input_id!r}, {rate!r}) is not a word of this '
        f'simulation: a part that goes at a rate is stated in the model, '
        f'<on>.drives(<part>, rate=...), and moves while a signal holds its '
        f'source on.')


#: The members of a simulation called as methods that are no longer
#: there: each a callable refusing what it is called with.
_CALLS = {'move': _move, 'trigger': _trigger, 'rate': _rate}


def simulation_member(name):
    """What a simulation's removed member `name` is: refused at once
    where it is read as a value, a callable refusing its words where it
    is called, and None where `name` was never a member."""
    instead = _READINGS.get(name)
    if instead is not None:
        raise TypeError(
            f'sim.{name} is not a word of this simulation: {instead}')
    return _CALLS.get(name)


def instant_member(instant, name):
    """The removed member `name` of `sim.at(instant)`, or None."""
    if name != 'trigger':
        return None

    def trigger(instruction):
        raise TypeError(
            f'sim.at({instant!r}).trigger({instruction!r}) is not a word of '
            f'this simulation: an instruction is a named signal. Write '
            f'sim.at({instant!r}).signal({instruction!r}).')

    return trigger


def step_given(model, dt):
    """`Sim(model, dt)` or `Sim(model, dt=...)`."""
    return TypeError(
        f'Sim({model}, dt={dt!r}) gives a step, and a simulation takes '
        f'none: positions are exact at any instant. Write Sim(model), let '
        f'time pass with sim.run(seconds), and check along the way with '
        f'sim.every(period, fn).')


def scenario_step(scenario, given):
    """`dt = ...` on a `ScenarioTest`, or `simulation(dt=...)`."""
    return TypeError(
        f'{scenario} gives a step ({given}), and a simulation takes none: '
        f'positions are exact at any instant. Drop dt; let time pass with '
        f'sim.run(seconds), and check along the way with '
        f'sim.every(period, fn).')


def named_signal_words(name, words):
    """`to=`, `by=` or `duration=` given to a signal naming an
    instruction."""
    return TypeError(
        f"signal('{name}', {', '.join(words)}) gives words of its own to the "
        f"instruction '{name}', which states its own targets and its "
        f"duration: write sim.signal('{name}').")


def sweep_without_end(steps):
    """`@testing_steps(n)` with no `end=`."""
    return TypeError(
        f'@testing_steps({steps!r}) states no end: a machine\'s clock never '
        f'loops, so nothing else gives a sweep its end. Write '
        f'@testing_steps({steps!r}, end=seconds).')


##############################################
# The time a model declared and read

def time_declared(loop=None, **words):
    """`time = Time(loop=...)`, or `Time()` with any words."""
    stated = ', '.join(([f'loop={loop!r}'] if loop is not None else [])
                       + [f'{word}={value!r}'
                          for word, value in words.items()])
    return TypeError(
        f'time = Time({stated}) is not a word of machinome: a machine does '
        f'not loop, and a model reads no time. A part that moved with time '
        f'is a motor, on = Driver(default=1) and on.drives(<part>, '
        f'rate=...); what repeats is a law of the part the motor turns; a '
        f'sequence with an end is an Instruction.')


def time_running():
    """`time = Time.running()`."""
    return TypeError(
        'time = Time.running() is not a word of machinome: delete it. '
        'Every machine is simulated the same way: a part that goes at a '
        'rate is a motor, on.drives(<part>, rate=...), and a law that '
        'remembers is a State written by commits.')


def time_elapsed():
    """`time = Time.elapsed()`."""
    return TypeError(
        'time = Time.elapsed() is not a word of machinome: delete it. '
        'Every machine has the clock, and a model reads no time: a part '
        'that moves with time is moved by a signal and a rate=, '
        'on = Driver(default=1) and on.drives(<part>, rate=...).')


def time_read(model):
    """`self.time`, read in a model."""
    return TypeError(
        f'{model} reads self.time, and a model reads no time: a part that '
        f'moves with time is moved by a signal and a rate=. Declare '
        f'on = Driver(default=1) and state on.drives(<part>, rate=<units a '
        f'second>); a test reads the clock as sim.time.')


##############################################
# Declarations the simulation no longer takes

class Follow:
    """Refused: a part pushed by two surfaces is stated as what the
    machine remembers."""

    def __init__(self, *arguments, **words):
        raise TypeError(
            'Follow(lower, upper) is not a word of machinome: a part pushed '
            'by two surfaces is stated as what the machine remembers, a '
            'State written by committing relations, and a drives whose law '
            'reads it, as the Curta\'s positioning ball is.')


_PROFILE_INSTEAD = ('a contact of two profiles is stated as a rule of the '
                    'machine\'s position, as the Curta\'s lever is held off '
                    'its rest, or as a Bound on the part that meets the '
                    'other')


class ConvexProfile:
    """Refused: profile contact is not part of machinome."""

    def __init__(self, *arguments, **words):
        raise TypeError(
            f'ConvexProfile(...) is not a word of machinome: '
            f'{_PROFILE_INSTEAD}.')


def profile_overlap(*arguments, **words):
    """Refused: profile contact is not part of machinome."""
    raise TypeError(
        f'profile_overlap(...) is not a word of machinome: '
        f'{_PROFILE_INSTEAD}.')


##############################################
# Models the simulation cannot take

def _machine_error(message):
    from .solving import MachineError

    return MachineError(message)


def reading_itself(relation, declarer, driven):
    """A position law reading the coordinate it drives."""
    return _machine_error(
        f'{relation}, stated by {declarer}: it reads {driven}, the '
        f'coordinate it drives, and a position law is evaluated where the '
        f'machine stands, never integrated: a law that reads its own driven '
        f'end has nothing to read. State what the machine remembers as a '
        f'State written by commits, and drive {driven} from it.')


def cycle(relations, declarer):
    """Relations whose dependencies form a cycle."""
    return _machine_error(
        f'{" and ".join(relations)}, stated by {declarer}, form a cycle: '
        f'each reads what another of them drives, and a position law is '
        f'evaluated where the machine stands, never integrated, so nothing '
        f'gives the cycle a value to start from. State what the machine '
        f'remembers as a State written by commits, and drive the parts '
        f'from it.')


##############################################
# Names and a module `machinome.simulation` no longer has

_RENAMED = ('from machinome.simulation import MachineError, '
            'MachineSnapshot')

#: Each name `machinome.simulation` no longer exports, and what to write
#: instead.
REMOVED_EXPORTS = {
    'RampProgram': 'an input is moved by a signal: declare an Instruction, '
                   'or call sim.signal(input, to=..., duration=...)',
    'RunConflict': 'a signal replaces the one on its way, and what each '
                   'signal did is the status of its entry in the signals '
                   'of what sim.run(seconds) returns',
    'UnsupportedLaw': 'a model the simulation cannot take raises '
                      'MachineError, imported from machinome.simulation',
    'TooManyCrossings': 'too many events in one run raise MachineError, '
                        'imported from machinome.simulation',
    'Crossing': 'the events a run found are the commits of what '
                'sim.run(seconds) returns',
    'Stop': 'the stops a run met are the stops of what sim.run(seconds) '
            'returns',
    'ClockedError': f'every machine is simulated the same way: {_RENAMED}',
    'ClockedSnapshot': f'every machine is simulated the same way: '
                       f'{_RENAMED}',
}


def removed_export(package, name):
    """The refusal of `package.name`, or None where `name` was never
    exported."""
    instead = REMOVED_EXPORTS.get(name)
    if instead is None:
        return None
    return TypeError(f'{package}.{name} is not a name of machinome: '
                     f'{instead}.')


#: Each module that is no longer there, and what to write instead.
REMOVED_MODULES = {
    'machinome.simulation.clocked': (
        'every machine is simulated the same way, and the simulation has '
        f'no module of its own to import: {_RENAMED}'),
}


class _RemovedModules:
    """The import hook that refuses a module of `REMOVED_MODULES` by
    name, saying what to write. It answers no other import: every other
    name is left to the finders before it."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        instead = REMOVED_MODULES.get(name)
        if instead is None:
            return None
        raise TypeError(f'import {name}: {name} is not a module of '
                        f'machinome: {instead}.')


def install():
    """Put the hook at the end of `sys.meta_path`, once: it is asked only
    for a module no other finder found."""
    if not any(isinstance(finder, _RemovedModules)
               for finder in sys.meta_path):
        sys.meta_path.append(_RemovedModules())
