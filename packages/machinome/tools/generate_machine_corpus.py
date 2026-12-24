# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Regenerate the simulation's cross-runtime conformance corpus.

`generate_running_corpus.py`'s pattern, one discipline over: a version 8
document is executed by the framework's own executor and, from
cycle 5, by the browser viewer, and nothing but a corpus can say they
agree.

So this writes `tests/machine-corpus.json` from the framework's OWN
executor. Every expected value in it is a value the executor
PRODUCED -- never one recomputed a second way -- which is what makes a
disagreement mean the other runtime drifted. The framework replays it
(`tests/test_machine_corpus.py`); the viewer commits a copy and replays
it against the browser.

A script is a sequence of SIGNALS sent and RUNS that let time pass, with
snapshots, restores and resets between them; a run is recorded as
everything it returns.

**Agreement is EXACT, bit for bit.** That is the one substantive
difference from the running corpus, which compares floats within the
run's own `1e-9`. The executor has no such window: there is no
`dt`, so nothing is an increment; every event is SOLVED by division,
never searched; and two relations are ONE event exactly when their
landings are the SAME float. A consumer agreeing only within a tolerance
would merge events this framework keeps apart and split events it joins,
which is precisely what the discipline exists to be right about. The file
therefore carries `"tolerance": {"float": 0.0}` as a field of its own
rather than a convention of its reader.

The claim RESTS on operations that are exact or identically rounded in
both runtimes: IEEE `+`, `-`, `*`, `/` and `sqrt`, which the standard
requires correctly rounded; the truncated remainder, which is exact, and
the floored remainder composed from it, whose correction is one addition;
`floor`, `ceil`, `abs`, `sign`, `min`, `max` and the comparisons, which
select rather than round; and the LANDING WALK, which is a bisection in
the ordinal space of a double's own bits and which a second runtime must
reproduce as a bit walk rather than by stepping a small quantity. A
TRANSCENDENTAL and a POWER are OUTSIDE the claim -- neither is correctly
rounded -- so `uncovered_features`' companion `inexact_operations`
REFUSES a machine carrying one in a published commit law, event level,
constraint level or chain.

`uncovered_features` REFUSES to write a corpus that misses any feature
the export capability lists, so the corpus's width is a property of this
tool rather than of whoever last edited the machine list -- and the
framework's suite tests both refusals directly, so the width is visible
without running this at all.

Run from the framework worktree root:

    PYTHONPATH="$PWD" python tools/generate_machine_corpus.py [OUTPUT]
"""

import json
import math
import os
import sys

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FIXTURE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, 'tests', 'machine-corpus.json')

sys.path.insert(0, ROOT)

from machinome.core.expressions import parse  # noqa: E402
from machinome.core.serializer import (  # noqa: E402
    compiled_machine, document_body, drivers_table, instructions_table,
    part_places, serialize_node, symbolic_document,
)
from machinome.expression_graph import GraphValue, postorder  # noqa: E402
from machinome.motion.ports import CLOCK_NAME, get_coordinate  # noqa: E402
from machinome.simulation import Sim  # noqa: E402
from machinome.simulation.enumeration import (  # noqa: E402
    bind_declared_defaults,
)
from machinome.simulation.solving import qualified_coordinates  # noqa: E402

#: Where the corpus machines live. Each is a class of one of these
#: modules, addressed by class name.
MODULES = ('calculator', 'clearing', 'counter', 'decorative', 'degree_two',
           'freeze', 'gate', 'joint', 'landing_order', 'lock', 'endpoint',
           'outside', 'pawl', 'pendulum', 'register', 'repeated', 'teeth',
           'ties', 'units', 'motors', 'plays', 'stops', 'on_the_spot',
           'crest', 'placed', 'remainders')

#: The keys of a published document the executor is answerable for,
#: copied verbatim, and `root`, the tree, copied without what a producer
#: and the filesystem decide (`TREE_OMITTED`): a runtime reads off its
#: pose expressions which inputs a part's position reads, and refuses a
#: signal of zero duration on one. `pieces` is left out: the meshes are
#: what the geometry tests cover.
DOCUMENT_KEYS = ('format', 'version', 'drivers', 'states', 'instructions',
                 'bindings', 'machine', 'places')

#: What a tree's node entry carries that is not the machine's: the
#: model's artifact path, which the producer resolves, and its mtime,
#: which the checkout decides.
TREE_OMITTED = ('model', 'mtime')

COMPARISONS = ('<', '<=', '>', '>=', '==', '!=')

#: The calls the exactness claim does NOT cover: neither a transcendental
#: nor a power is correctly rounded by IEEE, so libm and V8 need not
#: agree in the last bit. `sqrt` is admitted -- the standard requires it
#: correctly rounded.
INEXACT_CALLS = ('sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2')

#: Every feature the corpus must exercise, as the export capability lists
#: them. A corpus missing one is refused rather than written.
REQUIRED = (
    'floor', 'ceil', 'sign', 'a comparison',
    'a commit law taking a remainder of a negative operand',
    'a multi-source commit law',
    'a commit writing several targets',
    'an integer state rounded once',
    'an integer state whose law lands exactly halfway',
    'a scaled state',
    'a rising step that fires',
    'a falling step that fires nothing',
    'a kinked event level',
    'two relations landing on one float',
    'two surfaces one representable value apart',
    'two relations writing one state at one landing',
    'an event level that reads the state it commits',
    'one state written by two relations on two inputs',
    'a signal halted at a numeric bound',
    'a signal halted at a bound stated as an expression',
    'a bound reading another coordinate',
    'a bound reading its own coordinate',
    'a bound pair both of whose sides read the own coordinate',
    'a constraint level partitioned at its own jump surfaces',
    'a kinked constraint level',
    'a signal halted at zero travel',
    'a declared range nothing binds',
    'a bank standing outside a bound and moving back inside it',
    'an end-of-run judgement refusing a run',
    'a chain composed through an intermediate port',
    'a snapshot', 'a restore', 'a reset',
    'an instruction signalled BY a travel',
    'an instruction signalled TO a target',
    'a banked clock',
    'an event located on the clock',
    'a run refused for running backwards',
    'a run on the clock no bound halts',
    'a run refused for exceeding the event maximum',
    'a strict surface reached exactly',
    'a stop from a coordinate at zero',
    'a conditional in a planned law or bound',
    'two signals moving together',
    'an event landed in the clock',
    'a halt of one of two signals',
    'a signal replaced on its way',
    'an event one representable value past where its run resumed',
    'two events in landing order against their solved fractions',
    'a refused signal',
    'a zero-duration signal admitted',
    'a zero-duration signal refused',
    'a run of zero seconds',
    'a level of degree two',
    'a level of degree three refused when signalled',
    'a motor nothing reads',
    'a motor an event reads',
    'a rate gliding through zero',
    'a position and a rate on one relation',
    'a motor standing still again where it stopped',
    'a motor standing still beside one that turns',
    'a motor an event stops',
    'a chain of plays',
    'a signal halted through a chain of plays',
    'a signal halted at a stop on a repeated part',
    'a stop a rounding short of where its signal is sent',
    'a stop a rounding short of the instant two signals end',
    'a bound flat up to a kink solved past it',
    'two signals moving a bound flat up to a kink solved past it',
    'an input another stop would carry past its own bound',
    'an input another stop would leave short of its own as the run ends',
    'a signal another stop would leave short of its target as the run ends',
    'a level two signals move exceeded where another stop halts them',
    'two signals of zero duration each stopped by a bound of its own',
    'a limit on the spot read past at its jump',
    'two signals moving a limit on the spot read past at its jump',
    'a stop beyond a limit on the spot read past at its jump',
    'an event landed in the clock at the place of one landed in an input',
)


#: One entry per machine: its class name and the script applied to it,
#: step by step -- a signal sent, a run of some seconds, a snapshot, a
#: restore or a reset. Every step is recorded, refusals included.
CORPUS = (
    # Enigma I: a non-reconstructable inclusive endpoint is authoritative.
    {'name': 'EndpointRelease', 'script': [
        {'signal': {'name': 'press', 'to': 0.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'press', 'to': 1.0571271006818843}},
        {'run': 1.0},
        {'signal': {'name': 'press', 'to': 1.0571271006818843}},
        {'run': 1.0},
        {'signal': {'name': 'press', 'to': 0.0}}, {'run': 1.0},
    ]},
    # Cycle 1's counter: three strokes with a carry, a FALLING step that
    # fires nothing, a snapshot, a restore, a reset, a signal of zero
    # duration carrying the crank across more surfaces than one relation
    # fires in a row with no time passing between, refused, a signal
    # naming a state, refused, and a signal of zero duration on a crank no
    # part is placed from, whose three strokes a run of zero seconds
    # fires.
    {'name': 'Counter', 'script': [
        {'signal': {'name': 'crank', 'by': 3700.0}}, {'run': 1.0},
        {'snapshot': 'a'},
        {'signal': {'name': 'crank', 'by': -800.0}}, {'run': 1.0},
        {'restore': 'a'},
        {'signal': {'name': 'crank', 'to': 4000.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'crank', 'by': 400000.0, 'duration': 0}},
        {'run': 1.0},
        {'signal': {'name': 'units', 'to': 3}},
        {'signal': {'name': 'crank', 'by': 1080.0, 'duration': 0}},
        {'run': 0.0},
    ]},
    # A KINKED event level, cut at its own breakpoint.
    {'name': 'KinkedCounter', 'script': [
        {'signal': {'name': 'crank', 'by': -400.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1500.0}}, {'run': 1.0},
    ]},
    # The Curta's own shape in three wheels: a multi-source, multi-target
    # stroke over a NEGATIVE operand, and a clearing sweep whose event
    # level reads the digit it writes.
    {'name': 'Register', 'script': [
        {'signal': {'name': 'operand', 'to': 4}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1100.0}}, {'run': 1.0},
        {'signal': {'name': 'ring', 'by': 500.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'operand', 'to': -1}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
    ]},
    {'name': 'Clearer', 'script': [
        {'signal': {'name': 'ring', 'by': 60.0}}, {'run': 1.0},
        {'signal': {'name': 'ring', 'by': -60.0}}, {'run': 1.0},
    ]},
    # The anti-reversal pawl: a bound reading its OWN coordinate, whose
    # level is partitioned at its own `floor` surfaces.
    {'name': 'Pawl', 'script': [
        {'signal': {'name': 'crank', 'by': 1100.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': -30.0}}, {'run': 1.0},
    ]},
    # A plain NUMERIC range on a lift that simply stops at 9 mm -- and,
    # with the crank signalled beside it, halts the lift's signal and not
    # the crank's.
    {'name': 'Stroke', 'script': [
        {'signal': {'name': 'lift', 'by': 12.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'lift', 'by': 20.0}},
        {'signal': {'name': 'crank', 'by': 360.0}},
        {'run': 1.0},
    ]},
    # A SCALED driver reaching the same numeric bound.
    {'name': 'ScaledStroke', 'script': [
        {'signal': {'name': 'lift', 'by': 30.0}}, {'run': 1.0},
    ]},
    # The note's interlock sketch, AS WRITTEN: a bound over another
    # coordinate that stops the CRANK at phase 1.
    {'name': 'Lock', 'script': [
        {'signal': {'name': 'selector', 'by': 3.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
    ]},
    # The same, with a KINKED constraint level.
    {'name': 'Kinked', 'script': [
        {'signal': {'name': 'selector', 'by': 9.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 90.0}}, {'run': 1.0},
    ]},
    # The correction, and ADR-126's acceptance fixture: a FREEZE, both
    # bounds reading the own coordinate, admitting ZERO travel off rest.
    {'name': 'Freeze', 'script': [
        {'signal': {'name': 'selector', 'by': 3.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 200.0}}, {'run': 1.0},
        {'signal': {'name': 'selector', 'by': 3.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 160.0}}, {'run': 1.0},
        {'signal': {'name': 'selector', 'by': 3.0}}, {'run': 1.0},
    ]},
    # A bound reading a STATE the same run writes: the bound is read
    # ONCE, over the bank as it stands when the run begins.
    {'name': 'Gate', 'script': [
        {'signal': {'name': 'crank', 'by': 1000.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 800.0}}, {'run': 1.0},
    ]},
    # The other half: the commit SHUTS the gate, so the end-of-run
    # judgement refuses the whole run.
    {'name': 'Shut', 'script': [
        {'signal': {'name': 'crank', 'by': 1000.0}}, {'run': 1.0},
    ]},
    # Two relations landing on ONE float, and the same pair written the
    # other way round.
    {'name': 'SamePair', 'script': [
        {'signal': {'name': 'crank', 'by': 200.0}}, {'run': 1.0},
    ]},
    {'name': 'SwappedPair', 'script': [
        {'signal': {'name': 'crank', 'by': 200.0}}, {'run': 1.0},
    ]},
    # Two surfaces ONE representable value apart, taken as two events.
    {'name': 'UlpPair', 'script': [
        {'signal': {'name': 'crank', 'by': 200.0}}, {'run': 1.0},
    ]},
    # A strict and a non-strict comparison on one surface, driven
    # THROUGH it and -- after a reset -- ONTO it. A signal that arrives
    # exactly on a STRICT surface fires NOTHING: its landing is the
    # first value beyond the target, which this run's path does not
    # contain. The next signal begins on that surface and fires it, one
    # representable value along. The non-strict twin lands ON the
    # threshold and fires in the FIRST run.
    {'name': 'Strict', 'script': [
        {'signal': {'name': 'crank', 'to': 150.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 50.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'crank', 'to': 100.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1.0}}, {'run': 1.0},
    ]},
    {'name': 'NonStrict', 'script': [
        {'signal': {'name': 'crank', 'to': 100.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1.0}}, {'run': 1.0},
    ]},
    # ELAPSED x MEMORY: a banked clock, an event located on it, a run
    # refused for running BACKWARDS, and a run of zero seconds.
    {'name': 'Regulator', 'script': [
        {'run': 5.0},
        {'snapshot': 'b'},
        {'run': -1.0},
        {'run': 0.0},
        {'restore': 'b'},
    ]},
    # A clock nothing halts, beside a DRIVER whose signal is halted.
    {'name': 'Lift', 'script': [
        {'run': 4.0},
        {'signal': {'name': 'lift', 'by': 12.0}}, {'run': 1.0},
    ]},
    # A relation whose only moving source is the clock.
    {'name': 'ClockAlone', 'script': [
        {'run': 3.0},
    ]},
    # A declared range NOTHING binds, and one placed where the rest
    # value is not.
    {'name': 'Decorative', 'script': [
        {'signal': {'name': 'crank', 'by': 800.0}}, {'run': 1.0},
    ]},
    {'name': 'Untouchable', 'script': [
        {'signal': {'name': 'crank', 'by': 800.0}}, {'run': 1.0},
    ]},
    # A SCALED state, and an integer state rounded ONCE at the commit.
    {'name': 'Scaled', 'script': [
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
    ]},
    {'name': 'Rounded', 'script': [
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
    ]},
    {'name': 'JumpsOnly', 'script': [
        {'signal': {'name': 'crank', 'by': 4000.0}}, {'run': 1.0},
    ]},
    # A bank standing OUTSIDE a bound, moving back inside it -- and,
    # first, pushed FURTHER out from a coordinate standing at exactly
    # zero, which admits zero travel and reports its stop exactly as
    # the high-bound mirror `Outside` does.
    {'name': 'Standing', 'script': [
        {'signal': {'name': 'feed', 'by': -1.0}}, {'run': 1.0},
        {'signal': {'name': 'feed', 'by': 5.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 400.0}}, {'run': 1.0},
    ]},
    # A `ceil` event and a `sign` event, which no fixture of cycles 1 to
    # 3 states.
    {'name': 'Ceiling', 'script': [
        {'signal': {'name': 'crank', 'by': 500.0}}, {'run': 1.0},
    ]},
    {'name': 'Signed', 'script': [
        {'signal': {'name': 'shuttle', 'by': 10.0}}, {'run': 1.0},
    ]},
    # Two relations writing ONE state at ONE landing: the run is refused
    # and commits nothing.
    {'name': 'Conflict', 'script': [
        {'signal': {'name': 'crank', 'by': 200.0}}, {'run': 1.0},
    ]},
    # The Curta-shaped machine: four wheels of one class, two writers per
    # digit, a selector wired through an intermediate PORT, a ratchet, a
    # freeze, and a law that lands an integer state on an EXACT HALF.
    {'name': 'Calculator', 'script': [
        {'signal': {'name': 'operand', 'to': 4}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 1100.0}}, {'run': 1.0},
        {'signal': {'name': 'setting', 'by': 1.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': -30.0}}, {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 10.0}}, {'run': 1.0},
        {'signal': {'name': 'setting', 'by': 2.0}}, {'run': 1.0},
        {'signal': {'name': 'ring', 'by': 500.0}}, {'run': 1.0},
        {'signal': {'name': 'feed', 'by': 350.0}}, {'run': 1.0},
        {'snapshot': 'c'},
        {'signal': {'name': 'feed', 'by': 200.0}}, {'run': 1.0},
        {'restore': 'c'},
        {'reset': True},
        # An INSTRUCTION signalled by name, in each of its two forms, and
        # -- from the same bank -- the relative one's signal sent BY
        # HAND, so the fixture pins that the two are the same signal and
        # not merely that both were accepted. `Stroke` crosses the
        # stroke event at 360, so its run carries commits and not merely
        # a bank.
        {'signal': {'name': 'Set four'}}, {'run': 0.5},
        {'snapshot': 'd'},
        {'signal': {'name': 'Stroke'}}, {'run': 2.0},
        {'restore': 'd'},
        {'signal': {'name': 'crank', 'by': 360.0, 'duration': 2.0}},
        {'run': 2.0},
    ]},
    # The Pobeda car's front bench, its catch written with `when`
    # (`tests/when_project`, OpenSpec change `choose-by-a-condition`):
    # held where it stands while the lever is down, stopped at either end
    # of its travel once it is lifted, and held again.
    {'name': 'Bench', 'script': [
        {'signal': {'name': 'lift', 'to': 1.0}}, {'run': 1.0},
        {'signal': {'name': 'slide', 'by': 30.0}}, {'run': 1.0},
        {'signal': {'name': 'slide', 'to': -30.0}}, {'run': 1.0},
        {'signal': {'name': 'slide', 'to': 4.0}}, {'run': 1.0},
        {'signal': {'name': 'lift', 'to': 0.0}}, {'run': 1.0},
        {'signal': {'name': 'slide', 'by': 5.0}}, {'run': 1.0},
        {'signal': {'name': 'slide', 'by': -3.0}}, {'run': 1.0},
    ]},
    # Two inputs and the clock: two signals moving together, events
    # landed in the one moving name a level reads or in the clock, a
    # tooth and a beat at one instant taken as two events, a signal
    # replaced on its way, and a run of zero seconds.
    {'name': 'Joint', 'script': [
        {'signal': {'name': 'crank', 'to': 720.0, 'duration': 2.0}},
        {'signal': {'name': 'lever', 'to': 100.0, 'duration': 2.0}},
        {'run': 2.0},
        {'signal': {'name': 'crank', 'by': 72.0, 'duration': 2.0}},
        {'run': 0.5},
        {'signal': {'name': 'crank', 'to': 720.0, 'duration': 0.5}},
        {'run': 1.0},
        {'run': 0.0},
    ]},
    # The first correction: a crossing one representable value past
    # where the run resumed fires; and a signal of zero duration on a
    # crank a dial is placed from, refused.
    {'name': 'Teeth', 'script': [
        {'signal': {'name': 'crank', 'to': 251.99999999999997}},
        {'run': 1.0},
        {'signal': {'name': 'crank', 'to': 254.99999999999997}},
        {'run': 1.0},
        {'signal': {'name': 'crank', 'by': 90.0, 'duration': 0}},
    ]},
    # The second: two landings in the opposite order to their solved
    # fractions both fire, in landing order.
    {'name': 'LandingOrder', 'script': [
        {'signal': {'name': 'crank', 'to': 14.0}}, {'run': 1.0},
    ]},
    # Levels of degree two: an event on `a * time`, and a bound on a
    # slide placed at `a * b / 10` halting both signals together.
    {'name': 'Bilinear', 'script': [
        {'signal': {'name': 'a', 'to': 5.0}}, {'run': 1.0},
    ]},
    {'name': 'Product', 'script': [
        {'signal': {'name': 'a', 'to': 30.0}},
        {'signal': {'name': 'b', 'to': 30.0}},
        {'run': 1.0},
    ]},
    # A level of degree three refused when the signal that would make it
    # so is sent; the signal already on its way runs on.
    {'name': 'Cubic', 'script': [
        {'signal': {'name': 'a', 'to': 2.0, 'duration': 2.0}},
        {'signal': {'name': 'b', 'to': 2.0, 'duration': 2.0}},
        {'run': 2.0},
    ]},
    # A motor nothing reads: switched on in zero time, run, switched off
    # over half a second, its rate gliding down; a snapshot taken and
    # restored mid-way carries what the rate had carried.
    {'name': 'SwitchMotor', 'script': [
        {'signal': {'name': 'current', 'to': 1.0, 'duration': 0}},
        {'run': 0.0},
        {'run': 2.5},
        {'signal': {'name': 'current', 'to': 0.0, 'duration': 0.5}},
        {'run': 0.25},
        {'snapshot': 'e'},
        {'run': 1.0},
        {'restore': 'e'},
        {'run': 1.0},
    ]},
    # A motor an event reads: switched on over a second, its whole turns
    # counted, the first while its rate glides.
    {'name': 'FastMotor', 'script': [
        {'signal': {'name': 'enabled', 'to': 1.0}}, {'run': 1.0},
        {'run': 8.0},
    ]},
    # A rate gliding through zero: the throttle carried from 1 to -1 with
    # the key on, the crankshaft turning back, its turns counted either
    # way.
    {'name': 'ReversibleEngine', 'script': [
        {'signal': {'name': 'key', 'to': 1.0, 'duration': 0}},
        {'run': 1.0},
        {'signal': {'name': 'throttle', 'to': -1.0, 'duration': 2.0}},
        {'run': 2.0},
        {'run': 1.0},
    ]},
    # A position and a rate on one relation: the crank at its angle plus
    # what the motor has carried, the angle signalled while it runs.
    {'name': 'MarbleCrank', 'script': [
        {'signal': {'name': 'running', 'to': 1.0, 'duration': 0}},
        {'run': 4.0},
        {'signal': {'name': 'angle', 'by': 200.0, 'duration': 2.0}},
        {'run': 2.0},
    ]},
    # A motor that stands still until its wheel is given a speed, turns,
    # is slowed to nothing and stands still again: time passes, and what
    # the machine holds of the wheel stays to the last digit.
    {'name': 'Flywheel', 'script': [
        {'run': 1.75},
        {'signal': {'name': 'speed', 'to': 77.7, 'duration': 0.375}},
        {'run': 0.25}, {'run': 1.875},
        {'signal': {'name': 'speed', 'to': 0.0, 'duration': 0.75}},
        {'run': 0.625}, {'run': 0.625},
        {'run': 0.125}, {'run': 7.25},
        {'signal': {'name': 'speed', 'to': -12.9, 'duration': 0.375}},
        {'run': 1.125},
    ]},
    # Two motors, each standing still while the other turns, and a pinion
    # that follows one of them.
    {'name': 'TwoMotors', 'script': [
        {'signal': {'name': 'winding', 'to': 1.0, 'duration': 0.375}},
        {'run': 0.75}, {'run': 1.25},
        {'signal': {'name': 'cooling', 'to': 1.0, 'duration': 0.375}},
        {'run': 0.75},
        {'signal': {'name': 'winding', 'to': 0.0, 'duration': 0.375}},
        {'run': 0.75}, {'run': 1.25},
        {'signal': {'name': 'cooling', 'to': 0.0, 'duration': 0.375}},
        {'run': 0.75}, {'run': 1.25},
    ]},
    # A motor an event starts and an event it makes itself stops, inside
    # the runs that cover them: a press of the pedal, one whole turn, the
    # shaft standing, and a second press.
    {'name': 'OneTurnClutch', 'script': [
        {'run': 0.5},
        {'signal': {'name': 'pedal', 'to': 1.0, 'duration': 0.25}},
        {'run': 0.375}, {'run': 0.5}, {'run': 0.5}, {'run': 2.0},
        {'signal': {'name': 'pedal', 'to': 0.0, 'duration': 0.25}},
        {'run': 0.75},
        {'signal': {'name': 'pedal', 'to': 1.0, 'duration': 0.25}},
        {'run': 3.0}, {'run': 0.875},
    ]},
    # The soroban: beads repeated in columns held in a list, under names
    # no expression can read; a signal halted at a stop on a repeated
    # bead, named by its part's path, while the other completes.
    {'name': 'Soroban', 'script': [
        {'signal': {'name': 'earth_2', 'to': 2.5}},
        {'signal': {'name': 'earth_9', 'to': 4.0}},
        {'run': 1.0},
    ]},
    # A chain of two plays with a stop on the second follower: the input
    # halted through both clearances, released back into them, halted at
    # the other side, and a signal on its way across a snapshot.
    {'name': 'BoundedTrain', 'script': [
        {'signal': {'name': 'x', 'to': 100.0}}, {'run': 1.0},
        {'signal': {'name': 'x', 'to': 25.0}}, {'run': 1.0},
        {'signal': {'name': 'x', 'to': -100.0}}, {'run': 1.0},
        {'signal': {'name': 'x', 'by': 30.0, 'duration': 2.0}},
        {'run': 1.0},
        {'snapshot': 'f'},
        {'run': 1.0},
        {'restore': 'f'},
        {'reset': True},
        {'signal': {'name': 'x', 'to': 15.0}}, {'run': 1.0},
    ]},
    # A lever whose bound is the last number short of its target, the
    # travel to one being the travel to the other as a rounded fraction:
    # stopped at the bound; and beside a plate whose stop breaks its path,
    # stopped at the run's end, past which no name is carried.
    {'name': 'LiftedLever', 'script': [
        {'signal': {'name': 'height', 'to': 3.9075}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'lift', 'by': 39.2, 'duration': 1.3}},
        {'signal': {'name': 'height', 'to': 3.9075, 'duration': 1.3}},
        {'run': 1.3},
    ]},
    # Two such bounds on one input, one unit in the last place apart, the
    # farther declared first: the nearer stops it.
    {'name': 'PairedLevers', 'script': [
        {'signal': {'name': 'height', 'to': 3.9075}}, {'run': 1.0},
    ]},
    # A bound flat at its limit up to a kink, which is solved a rounding
    # past where the bound begins to rise: the ring is stopped there, each
    # way, and not where it starts.
    {'name': 'Seated', 'script': [
        {'signal': {'name': 'ring', 'to': 5.0}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'ring', 'to': -5.0}}, {'run': 1.0},
    ]},
    # The same bound moved by two signals together, landed in the clock:
    # two of a sign, two against each other, and a path that ends at the
    # first number past the kink, sent from an instant whose last place is
    # finer than the end's, so that the stop is an instant before the end.
    {'name': 'SeatedByTwo', 'script': [
        {'signal': {'name': 'ring', 'to': 2.0}},
        {'signal': {'name': 'sleeve', 'to': 1.0}},
        {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'ring', 'to': -4.0}},
        {'signal': {'name': 'sleeve', 'to': 1.0}},
        {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'ring', 'to': 0.418,
                    'duration': 0.5000000000000003}},
        {'signal': {'name': 'sleeve', 'to': 0.392,
                    'duration': 0.5000000000000003}},
        {'run': 0.5000000000000003},
        {'signal': {'name': 'ring', 'to': 0.445, 'duration': 1.25}},
        {'signal': {'name': 'sleeve', 'to': 1.5050000000000001,
                    'duration': 1.25}},
        {'run': 1.25},
    ]},
    # The same landing with no flat stretch: a slide at the sum of two
    # inputs, its bound the last number short of the sum of their targets.
    {'name': 'SummedSlide', 'script': [
        {'run': 1.2},
        {'signal': {'name': 'ring', 'to': 4.5534, 'duration': 2.5}},
        {'signal': {'name': 'sleeve', 'to': 2.7118, 'duration': 2.5}},
        {'run': 2.5},
    ]},
    # Two inputs stopped at one instant, each by a bound of its own: half
    # way, and where the way to each bound is the whole of its path as a
    # rounded fraction. The fraction of the path one stop is carries the
    # other input a rounding past its bound, where it does not stand.
    {'name': 'HalfwayLevers', 'script': [
        {'signal': {'name': 'ring', 'to': 6.7}},
        {'signal': {'name': 'sleeve', 'to': 8.2}},
        {'run': 1.0},
    ]},
    {'name': 'TwinLevers', 'script': [
        {'signal': {'name': 'ring', 'to': 3.9075}},
        {'signal': {'name': 'sleeve', 'to': 3.9075}},
        {'run': 1.0},
    ]},
    # From an instant whose clock rounds to the run's end where the first
    # stop is: the other input stands at its own bound and not a rounding
    # short of it, with no time left to reach it; and one with no bound at
    # its target.
    {'name': 'LateLevers', 'script': [
        {'run': 2.5},
        {'signal': {'name': 'ring', 'to': 3.4, 'duration': 1.5}},
        {'signal': {'name': 'sleeve', 'to': 3.1, 'duration': 1.5}},
        {'run': 1.5},
    ]},
    {'name': 'LeverAndFree', 'script': [
        {'run': 2.5},
        {'signal': {'name': 'ring', 'to': 3.4, 'duration': 1.5}},
        {'signal': {'name': 'sleeve', 'to': 3.1, 'duration': 1.5}},
        {'run': 1.5},
    ]},
    # A stop landed in an input and one landed in the clock at one
    # instant: the ring to a bound of its own, and the two together to one
    # on their sum, on how far the ring leads, and on how far the sleeve
    # does, resting against the ring from the start; and a slide beside
    # another that two other inputs move.
    {'name': 'SummedLevers', 'script': [
        {'signal': {'name': 'ring', 'to': 7.6}},
        {'signal': {'name': 'sleeve', 'to': 5.4}},
        {'run': 1.0},
    ]},
    {'name': 'LeadingLevers', 'script': [
        {'signal': {'name': 'ring', 'to': 7.8}},
        {'signal': {'name': 'sleeve', 'to': 2.6}},
        {'run': 1.0},
    ]},
    {'name': 'RestingLevers', 'script': [
        {'signal': {'name': 'ring', 'to': 1.1}},
        {'signal': {'name': 'sleeve', 'to': 1.1}},
        {'run': 1.0},
    ]},
    {'name': 'LiftBesideTwo', 'script': [
        {'run': 0.7},
        {'signal': {'name': 'lift', 'to': 8.1, 'duration': 2.5}},
        {'signal': {'name': 'ring', 'to': 1.2, 'duration': 2.5}},
        {'signal': {'name': 'sleeve', 'to': 4.5, 'duration': 2.5}},
        {'run': 2.5},
    ]},
    # Two signals of zero duration on inputs that place no part, each
    # closing the range of a slide of its own: no time passes between
    # their stops, so each goes to its own, or to its target.
    {'name': 'Latches', 'script': [
        {'signal': {'name': 'left', 'to': 5.0, 'duration': 0}},
        {'signal': {'name': 'right', 'to': 2.5, 'duration': 0}},
        {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'left', 'to': 1.0, 'duration': 0}},
        {'signal': {'name': 'right', 'to': 5.0, 'duration': 0}},
        {'run': 1.0},
    ]},
    # A limit that comes to stand exactly where the part is, at a jump
    # solved a rounding to one side of where it is: read there past its
    # limit, the part is past it at no number the choice takes, and every
    # signal goes where it is sent. Out over the jump; out and back over
    # it; and from the last number short of it, where a run ended.
    {'name': 'OnTheSpot', 'script': [
        {'signal': {'name': 'choice', 'to': 1.27}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'choice', 'to': 2.9}}, {'run': 1.0},
        {'signal': {'name': 'choice', 'to': 0.3}}, {'run': 1.0},
        {'reset': True},
        {'signal': {'name': 'choice', 'to': 2.0, 'duration': 2.0}},
        {'run': 0.9999999999999999},
        {'run': 1.0},
    ]},
    # The same limit moved by two signals together: at the sum of the two,
    # and opened by their product, a level of degree two.
    {'name': 'LimitedByTwo', 'script': [
        {'signal': {'name': 'choice', 'to': 1.1}},
        {'signal': {'name': 'second', 'to': 0.6}},
        {'run': 1.0},
    ]},
    {'name': 'LimitedByProduct', 'script': [
        {'signal': {'name': 'choice', 'to': 1.9}},
        {'signal': {'name': 'second', 'to': 8.0}},
        {'run': 1.0},
    ]},
    # The same limit with a gate further on, a thousandth of the choice's
    # way long: the one on the spot stops nothing and the gate stops the
    # signal.
    {'name': 'Gated', 'script': [
        {'signal': {'name': 'choice', 'to': 2.37}}, {'run': 1.0},
    ]},
    # A lever that lets a nut fall and a nut already down, two events at
    # one place: the first landed in the lever and the second in the clock,
    # the lever no further back than the first left it.
    {'name': 'HalfNut', 'script': [
        {'signal': {'name': 'lever', 'to': 0.3, 'duration': 0.85}},
        {'run': 0.85},
        {'reset': True},
        {'signal': {'name': 'lever', 'to': 1.0, 'duration': 1.55}},
        {'run': 1.55},
    ]},
    # Events reading where a part stands: a carriage two inputs move
    # together, one whose law changes with a state, a gear after a motor's
    # part and the follower of a play.
    {'name': 'Carriage', 'script': [
        {'signal': {'name': 'screw', 'to': 20.0, 'duration': 4.0}},
        {'run': 1.0},
        {'signal': {'name': 'hand', 'to': 70.0, 'duration': 2.0}},
        {'run': 4.0},
    ]},
    {'name': 'Geared', 'script': [
        {'signal': {'name': 'lever', 'to': 1.0, 'duration': 0}},
        {'run': 0.1},
        {'signal': {'name': 'screw', 'to': 10.0, 'duration': 1.0}},
        {'run': 1.0},
    ]},
    {'name': 'GearTrain', 'script': [
        {'signal': {'name': 'current', 'to': 1.0}}, {'run': 9.0},
    ]},
    {'name': 'Backlash', 'script': [
        {'signal': {'name': 'crank', 'to': 30.0, 'duration': 1.0}},
        {'run': 1.0},
        {'signal': {'name': 'crank', 'to': 10.0, 'duration': 1.0}},
        {'run': 1.0},
        {'signal': {'name': 'crank', 'to': 60.0, 'duration': 1.0}},
        {'run': 1.0},
    ]},
    # Parts placed by the remainder of a crank turned back past zero.
    {'name': 'TurnedBack', 'script': [
        {'signal': {'name': 'crank', 'to': -20.0, 'duration': 1.0}},
        {'run': 0.3}, {'run': 0.7},
        {'signal': {'name': 'current', 'to': 1.0, 'duration': 0.5}},
        {'signal': {'name': 'pitch', 'to': -4.0, 'duration': 1.0}},
        {'signal': {'name': 'crank', 'to': -407.3, 'duration': 1.0}},
        {'run': 1.0},
        {'signal': {'name': 'crank', 'to': 725.0, 'duration': 2.0}},
        {'run': 2.5},
    ]},
)

#: Corpus machines kept outside `tests/machine_project/`, by class name and
#: module: the seat bench is the conditional's own scratch model.
ELSEWHERE = {'Bench': 'tests.when_project.model'}


def machine_class(name):
    """One corpus machine by class name, from `tests/machine_project/`."""
    from importlib import import_module

    if name in ELSEWHERE:
        return getattr(import_module(ELSEWHERE[name]), name)
    for module in MODULES:
        found = getattr(import_module(f'tests.machine_project.{module}'),
                        name, None)
        if found is not None:
            return found
    raise SystemExit(f'no fixture of the corpus declares {name!r}')


def document_of(name):
    """The machine-bearing keys of the document `name` publishes."""
    node = machine_class(name)()
    bind_declared_defaults(node)
    machine, bank = compiled_machine(node)
    with symbolic_document(node, machine) as (declarations, instructions):
        root = serialize_node(node, lambda rigid: rigid.name,
                              graph_values=True)
        drivers = drivers_table(declarations)
        events = instructions_table(instructions)
        places = part_places(node)
    body = document_body(node, root, drivers, events, None, bank,
                         machine=machine, places=places)
    document = {key: body[key] for key in DOCUMENT_KEYS if key in body}
    document['root'] = tree_of(root)
    return document


def tree_of(entry):
    """A published tree's node entry and its children's, without
    `TREE_OMITTED`."""
    found = {key: value for key, value in entry.items()
             if key not in TREE_OMITTED and key != 'children'}
    if 'children' in entry:
        found['children'] = [tree_of(child) for child in entry['children']]
    return found


def run_machine(entry):
    """One machine's whole script, step by step, recording EVERY step --
    the ones the machine refused included."""
    node = machine_class(entry['name'])()
    bind_declared_defaults(node)
    sim = Sim(node)
    snapshots = {}
    found = []
    for step in entry['script']:
        record = apply_step(sim, step, snapshots)
        record['places'] = standing(sim)
        found.append(record)
    return found


def standing(sim):
    """Where the simulation holds each part after the step, by the name
    the document's own `places` gives it: what a second runtime must read
    there, over the bank recorded beside it."""
    return {part: float(get_coordinate(node, name).value)
            for part, (node, name)
            in qualified_coordinates(sim.node).items()
            if get_coordinate(node, name)._value is not None}


def apply_step(sim, step, snapshots):
    """One script step, as the fixture records it.

    A SIGNAL is recorded as the bank after it, which is the bank before
    it: a signal moves nothing. A signal naming an instruction is sent
    as the instruction states it, so the fixture pins what a BUTTON does
    in the run that follows. A RUN is recorded as everything it returns
    -- its two instants, its commits, its stops and where each signal got
    to -- and the bank after it.

    Every bank recorded is the whole bank, the engine's memory included
    (`banked`).

    A step the machine REFUSED is recorded as the refusal's KIND and the
    qualified names its message must name, with the bank AFTER it --
    which is the bank before it, a refused signal or run committing
    nothing. The message TEXT is deliberately not pinned: prose is edited
    for clarity and a fixture that pinned it would make every such edit a
    regeneration, while the KIND and the NAMES are the contract a second
    runtime must reproduce.
    """
    if 'signal' in step or 'run' in step:
        before = dict(sim.state)
        if 'signal' in step:
            words = dict(step['signal'])
            name = words.pop('name')

            def made():
                return sim.signal(name, **words)
        else:
            def made():
                return sim.run(step['run'])

        try:
            result = made()
        except Exception as failure:
            named = sorted(name for name in before
                           if name in str(failure))
            named.extend(sorted(
                coordinate for coordinate in _coordinates(failure)
                if coordinate not in named))
            return {'bank': banked(sim),
                    'refused': {'kind': type(failure).__name__,
                                'names': named}}
        if 'signal' in step:
            return {'bank': banked(sim)}
        return {
            'bank': banked(sim),
            'origin': result.origin,
            'end': result.end,
            # Every input with a signal on its way is read at each event
            # and each stop, in the native units the bank holds.
            'commits': [{'relations': list(one.relations),
                         'time': one.time,
                         'signals': dict(one.signals),
                         'targets': dict(one.targets)}
                        for one in result.commits],
            'stops': [{'coordinate': one.coordinate, 'side': one.side,
                       'bound': one.bound, 'value': one.value,
                       'time': one.time, 'signals': dict(one.signals)}
                      for one in result.stops],
            'signals': [{'input': one.input, 'admitted': one.admitted,
                         'status': one.status}
                        for one in result.signals],
        }
    if 'snapshot' in step:
        snapshots[step['snapshot']] = sim.snapshot()
    elif 'restore' in step:
        sim.restore(snapshots[step['restore']])
    elif 'reset' in step:
        sim.reset()
    else:
        raise SystemExit(f'unknown script step {step!r}')
    return {'bank': banked(sim)}


def banked(sim):
    """The whole bank a snapshot carries, by id in sorted order: every
    driver, every state and the clock, and the memory the engine keeps
    for its motors and its plays, which `sim.state` does not list and a
    replay needs to pose a motor's part or a play's follower."""
    return dict(sorted(sim.snapshot().values.items()))


def _coordinates(failure):
    """The quoted qualified names a refusal's message carries."""
    import re

    return [found for found in re.findall(r"'([A-Za-z_][\w.]*)'",
                                          str(failure))]


##############################################
# Reading a published document back


def free_names(expression, bindings):
    """Every free name `expression` reads, through the document's own
    ordered `bindings` table."""
    found, pending, seen = set(), [expression], set()
    while pending:
        text = str(pending.pop())
        if text in seen:
            continue
        seen.add(text)
        for item in postorder([parse(text)]):
            if item.kind != 'name':
                continue
            if item.text in bindings:
                pending.append(bindings[item.text])
            else:
                found.add(item.text)
    return found


def calls(expression, bindings):
    """Every function `expression` calls and every operator it applies,
    through the document's own ordered `bindings` table."""
    found, pending, seen = set(), [expression], set()
    while pending:
        text = str(pending.pop())
        if text in seen:
            continue
        seen.add(text)
        for item in postorder([parse(text)]):
            if item.kind == 'call':
                found.add(item.op)
            elif item.kind == 'binop':
                found.add(item.op)
            elif item.kind == 'name' and item.text in bindings:
                pending.append(bindings[item.text])
    return found


def _conditional(expression, bindings):
    """Whether `expression` holds the conditional `(C ? A : B)`, through
    the document's own ordered `bindings` table."""
    if isinstance(expression, (int, float)):
        return False
    pending, seen = [expression], set()
    while pending:
        text = str(pending.pop())
        if text in seen:
            continue
        seen.add(text)
        for item in postorder([parse(text)]):
            if item.kind == 'when':
                return True
            if item.kind == 'name' and item.text in bindings:
                pending.append(bindings[item.text])
    return False


def _table(document):
    return {entry['name']: entry['expression']
            for entry in document.get('bindings', ())}


def _machine_expressions(document):
    """Every expression the published `machine` object carries, by where
    it stands: the commit laws and event levels, and the constraint
    chains, bounds and jump plans."""
    block = document.get('machine') or {}
    found = []
    for commit in block.get('commits', ()):
        found.append(('an event level', commit['at']['level']))
        for expression in commit['law']:
            found.append(('a commit law', expression))
    for bound in block.get('bounds', ()):
        found.append(('a chain', bound['value']))
        if not isinstance(bound['bound'], (int, float)):
            found.append(('a bound', bound['bound']))
        plan = bound['plan']
        if plan is None:
            continue
        found.append(('a constraint level', plan['skeleton']))
        for jump in plan['jumps']:
            found.append(('a constraint level', jump['level']))
    return found


def _initial(document):
    """The bank the machine RESTS at, derived from the document exactly
    as a consumer derives it: every declared driver and every declared
    state at its declared default, with the clock at zero where there is
    one. The bank holds nothing else, which is why the document
    publishes no table of it."""
    bank = {identifier: entry['default']
            for identifier, entry in document['drivers'].items()}
    bank.update({identifier: entry['default']
                 for identifier, entry in document['states'].items()})
    clock = (document.get('machine') or {}).get('clock')
    if clock is not None:
        bank[clock] = 0.0
    return bank


def _evaluated(expression, values):
    if isinstance(expression, (int, float)):
        return float(expression)
    return GraphValue(parse(str(expression))).evaluate(values)


def _level(bound, bank, bindings, own):
    """One compiled constraint's LEVEL over `bank`, formed the way a
    consumer forms it: the chain, the bound with the coordinate's own
    value held under the published own-name, and the subtraction `side`
    names."""
    values = dict(bank)
    for name, expression in bindings.items():
        try:
            values[name] = _evaluated(expression, values)
        except (ValueError, KeyError, ZeroDivisionError):
            continue
    chain = _evaluated(bound['value'], values)
    values[own] = chain
    held = _evaluated(bound['bound'], values)
    return chain - held if bound['side'] == 'high' else held - chain


##############################################
# The two refusals


def non_finite_records(machines):
    """Every `(machine, step, where)` a machine RECORDS that is not a
    finite number.

    A commit that computes an infinity or a NaN refuses the request and
    banks nothing (`executor.py`'s `_not_a_value`, and the export
    requirement's rule for a consumer), so no recorded bank, commit or
    admitted travel can carry one. Asserted here rather than assumed:
    `json.dump` would write such a value as the non-standard token
    `Infinity` or `NaN`, which a strict JSON reader in a second runtime
    refuses to parse at all -- the fixture would fail as a FILE, with
    nothing to say why (follow-up of 2026-09-17 to ADR-128).
    """
    found = []

    def walk(value, machine, step, where):
        if isinstance(value, bool):
            return
        if isinstance(value, (int, float)):
            if not math.isfinite(value):
                found.append((machine, step, where))
        elif isinstance(value, dict):
            for key, entry in value.items():
                walk(entry, machine, step, f'{where}.{key}')
        elif isinstance(value, (list, tuple)):
            for index, entry in enumerate(value):
                walk(entry, machine, step, f'{where}[{index}]')

    for entry in machines:
        for step, recorded in enumerate(entry['requests']):
            walk(recorded, entry['name'], step, 'the step')
    return found


def inexact_operations(machines):
    """Every `(machine, where, operation)` a machine publishes that the
    EXACTNESS claim does not cover.

    A transcendental and a power are not correctly rounded by IEEE, so
    two runtimes' libraries need not agree in the last bit. The claim
    therefore covers no machine that uses one in a published COMMIT LAW,
    EVENT LEVEL, CONSTRAINT LEVEL or CHAIN, and this REFUSES one rather
    than leaving the limitation to be remembered. A machine that needed
    one would need a tolerance declared for ITSELF, beside the file's
    own, and not a window the whole fixture relaxes into.

    `sqrt` is admitted: IEEE requires it correctly rounded. A POSE is not
    examined -- `pendulum`'s `sin` is in the geometry, which the corpus
    does not record at all.
    """
    found = []
    for entry in machines:
        document = entry['document']
        bindings = _table(document)
        for where, expression in _machine_expressions(document):
            for operation in sorted(calls(expression, bindings)):
                if operation in INEXACT_CALLS or operation == '^':
                    found.append((entry['name'], where, operation))
    return found


def uncovered_features(machines):
    """Every feature of `REQUIRED` no machine in `machines` exercises.

    Mirrors `generate_running_corpus.uncovered_features`: the inventory
    is stated here rather than inferred, so adding a machine cannot
    narrow the corpus by accident and removing one cannot narrow it at
    all -- this refuses to write instead.
    """
    seen = set()
    for entry in machines:
        document = entry['document']
        block = document['machine']
        bindings = _table(document)
        states = document['states']
        bank_ids = set(document['drivers']) | set(states)
        own = block['own']
        # Every machine banks its clock, under the one name; a level
        # over a motor's part reads it through the motor's position.
        clock = CLOCK_NAME
        if any(clock in step['bank'] for step in entry['requests']):
            seen.add('a banked clock')
            bank_ids.add(clock)

        if any(where in ('a bound', 'a constraint level')
               and _conditional(expression, bindings)
               for where, expression in _machine_expressions(document)):
            seen.add('a conditional in a planned law or bound')

        writers = {}
        for commit in block['commits']:
            primitive = commit['at']['primitive']
            seen.add('a comparison' if primitive in COMPARISONS
                     else primitive)
            if len(commit['sources']) > 1:
                seen.add('a multi-source commit law')
            if len(commit['targets']) > 1:
                seen.add('a commit writing several targets')
            if 'kinked' in commit['shapes'].values():
                seen.add('a kinked event level')
            if clock is not None and clock in commit['shapes']:
                seen.add('an event located on the clock')
            reads = free_names(commit['at']['level'], bindings)
            if reads & set(commit['targets']):
                seen.add('an event level that reads the state it commits')
            for target in commit['targets']:
                writers.setdefault(target, []).append(
                    frozenset(commit['shapes']))
        for entries in writers.values():
            if len(entries) > 1 and not set.intersection(
                    *(set(one) for one in entries)):
                seen.add('one state written by two relations on two inputs')

        sides = {}
        for bound in block['bounds']:
            if not bound['shapes']:
                seen.add('a declared range nothing binds')
            for shape in bound['shapes'].values():
                if shape['level'] == 'kinked' or 'kinked' in shape['jumps']:
                    seen.add('a kinked constraint level')
            if isinstance(bound['bound'], (int, float)):
                continue
            names = free_names(bound['bound'], bindings)
            if own in names:
                seen.add('a bound reading its own coordinate')
                sides.setdefault(bound['coordinate'], set()).add(
                    bound['side'])
            if names & bank_ids:
                seen.add('a bound reading another coordinate')
        if any(len(found) == 2 for found in sides.values()):
            seen.add('a bound pair both of whose sides read the own '
                     'coordinate')

        by_side = {(bound['coordinate'], bound['side']): bound
                   for bound in block['bounds']}
        by_description = {commit['description']: (index, commit)
                          for index, commit
                          in enumerate(block['commits'])}
        on_the_clock = {commit['description'] for commit in block['commits']
                        if clock in commit['shapes']}
        laws = [expression for where, expression
                in _machine_expressions(document) if where == 'a commit law']
        remainders = any('%' in calls(expression, bindings)
                         for expression in laws)
        halves = _lands_on_a_half(block, states, bindings)
        if _through_a_port(entry) and block['bounds']:
            seen.add('a chain composed through an intermediate port')
        cubic = any(len(commit['shapes']) > 2
                    for commit in block['commits'])

        # The memory the engine keeps, read off the recorded banks: every
        # id the document declares no driver, state or clock for. A motor
        # or a play is exercised where it changes.
        motors, plays = _memory_of(entry)
        declared = set(document['drivers']) | set(states) | {CLOCK_NAME}
        memory = sorted({key for step in entry['requests']
                         for key in step['bank']} - declared)
        remembered = len({tuple(step['bank'].get(key) for key in memory)
                          for step in entry['requests']}) > 1
        read_parts = {source for commit in block['commits']
                      for source in commit['sources']}
        rated = set()
        for target, reads, positioned in motors:
            rated.update(reads)
            if remembered and target not in read_parts:
                seen.add('a motor nothing reads')
            if remembered and positioned:
                seen.add('a position and a rate on one relation')
        motor_readers = {commit['description'] for commit in block['commits']
                         if set(commit['sources'])
                         & {target for target, _reads, _p in motors}}
        followers = {follower for _source, follower in plays}
        chained = {follower for source, follower in plays
                   if source in followers}
        if remembered and chained:
            seen.add('a chain of plays')

        banks = [_initial(document)]
        targets = {}
        sudden = set()
        outside = False
        for script_step, step in zip(entry['script'], entry['requests']):
            before = banks[-1]
            banks.append(step['bank'])
            refused = step.get('refused')
            sent = script_step.get('signal')
            if sent is not None:
                zero = sent.get('duration') == 0
                if refused is None:
                    targets.update(_sent_to(sent, before, document))
                    if zero:
                        seen.add('a zero-duration signal admitted')
                        sudden.add(sent['name'])
                    else:
                        sudden.discard(sent['name'])
                    declared = document['instructions'].get(sent['name'])
                    if declared is not None:
                        seen.add('an instruction signalled BY a travel'
                                 if 'by' in declared else
                                 'an instruction signalled TO a target')
                elif refused['kind'] == 'ValueError':
                    seen.add('a zero-duration signal refused' if zero
                             else 'a refused signal')
                elif refused['kind'] == 'MachineError' and cubic:
                    seen.add('a level of degree three refused when '
                             'signalled')
                continue
            if 'run' not in script_step:
                continue
            if refused is not None:
                seen.add({
                    'MachineError':
                        'two relations writing one state at one landing',
                    'JointRangeError':
                        'an end-of-run judgement refusing a run',
                    'ValueError': 'a run refused for running backwards',
                    'TooManyEvents':
                        'a run refused for exceeding the event maximum',
                }.get(refused['kind'], refused['kind']))
                continue
            if script_step['run'] == 0:
                seen.add('a run of zero seconds')
            outcomes = step['signals']
            going = [one for one in outcomes if one['status'] != 'cancelled']
            if len(going) > 1:
                seen.add('two signals moving together')
            if any(one['status'] == 'cancelled' for one in outcomes):
                seen.add('a signal replaced on its way')
            blocked = [one for one in going if one['status'] == 'blocked']
            if blocked and len(blocked) < len(going):
                seen.add('a halt of one of two signals')
            for one in blocked:
                if one['admitted'] == 0.0:
                    seen.add('a signal halted at zero travel')
                    if before.get(one['input']) == 0.0:
                        # Closure 1(b): the low side of a bound stops a
                        # coordinate standing at exactly zero, where the
                        # ulp of the value itself is a denormal.
                        seen.add('a stop from a coordinate at zero')
            moving = {one['input'] for one in going}
            if clock is not None and step['end'] > step['origin']:
                moving.add(clock)
            for one in going:
                if (one['input'] in rated
                        and before.get(one['input'], 0.0)
                        * step['bank'][one['input']] < 0):
                    seen.add('a rate gliding through zero')
            seen.update(_standing_still(block['rates'], before, step))
            for stop in step['stops']:
                if stop['coordinate'] in chained and stop['signals']:
                    seen.add('a signal halted through a chain of plays')
                if not all(segment.isidentifier() for segment
                           in stop['coordinate'].split('.')):
                    # A bead of a `.repeat()` or a list-held column: the
                    # stop is named by the part's path of linked names.
                    seen.add('a signal halted at a stop on a repeated part')
                bound = by_side[(stop['coordinate'], stop['side'])]
                several = len(stop['signals']) > 1
                if _short_of_the_end(stop, before, step, targets):
                    seen.add('a stop a rounding short of the instant two '
                             'signals end' if several else
                             'a stop a rounding short of where its signal '
                             'is sent')
                if _flat_up_to_a_kink(bound, stop, before, targets,
                                      bindings, own):
                    seen.add('two signals moving a bound flat up to a kink '
                             'solved past it' if several else
                             'a bound flat up to a kink solved past it')
            seen.update(_halted_at_one_instant(
                step, before, targets, sudden, block['bounds'], bindings,
                own))
            for bound in block['bounds']:
                seen.update(_on_the_spot(step, before, targets, bound,
                                         bindings, own))
            commits = step['commits']
            if any(one['relations'][0] in motor_readers for one in commits):
                seen.add('a motor an event reads')
            for one in commits:
                index, commit = by_description.get(
                    one['relations'][0], (None, None))
                if commit is None:
                    continue
                read = free_names(commit['at']['level'], bindings) & moving
                if len(read) > 1:
                    seen.add('an event landed in the clock')
                    if _degree_of(commit['at']['level'], bindings,
                                  read) == 2:
                        seen.add('a level of degree two')
                for name, value in one['signals'].items():
                    origin = before.get(name)
                    if origin is None or value != math.nextafter(
                            origin, math.copysign(math.inf, value - origin)):
                        continue
                    if commit['at']['primitive'] in COMPARISONS:
                        # Closure 1(a): a STRICT surface the previous run
                        # ended exactly on, fired by this one at the first
                        # representable value past it.
                        seen.add('a strict surface reached exactly')
                    elif commit['at']['primitive'] == 'floor':
                        seen.add('an event one representable value past '
                                 'where its run resumed')
            for first, second in zip(commits, commits[1:]):
                if (math.nextafter(first['time'], math.inf)
                        >= second['time']
                        and not on_the_clock.intersection(first['relations'])
                        and on_the_clock.issuperset(second['relations'])):
                    seen.add('an event landed in the clock at the place of '
                             'one landed in an input')
                if (len(first['signals']) == 1
                        and first['signals'].keys() == second['signals'].keys()
                        and len(first['relations']) == 1
                        and len(second['relations']) == 1):
                    (name, low), = first['signals'].items()
                    high = second['signals'][name]
                    early = by_description.get(first['relations'][0])
                    late = by_description.get(second['relations'][0])
                    if (early and late and early[0] > late[0]
                            and math.nextafter(low, high) == high):
                        seen.add('two events in landing order against '
                                 'their solved fractions')
            if commits:
                seen.add('a rising step that fires')
                if remainders and any(value < 0 for value
                                      in step['bank'].values()):
                    seen.add('a commit law taking a remainder of a '
                             'negative operand')
                for one in commits:
                    if len(one['relations']) > 1:
                        seen.add('two relations landing on one float')
                    for target, value in one['targets'].items():
                        if states[target]['dtype'] == 'int':
                            seen.add('an integer state rounded once')
                        if states[target]['scale'] is not None:
                            seen.add('a scaled state')
                        if target in halves:
                            seen.add('an integer state whose law lands '
                                     'exactly halfway')
                for name in {name for one in commits for name in one['signals']}:
                    values = sorted(one['signals'][name] for one in commits
                                    if name in one['signals'])
                    if any(math.nextafter(low, math.inf) == high
                           for low, high in zip(values, values[1:])):
                        seen.add('two surfaces one representable value '
                                 'apart')
            elif any(one['admitted'] < 0 for one in going):
                seen.add('a falling step that fires nothing')
            if step['stops']:
                for stop in step['stops']:
                    bound = by_side[(stop['coordinate'], stop['side'])]
                    if isinstance(bound['bound'], (int, float)):
                        seen.add('a signal halted at a numeric bound')
                    else:
                        seen.add('a signal halted at a bound stated as an '
                                 'expression')
                    if bound['plan'] is not None:
                        seen.add('a constraint level partitioned at its '
                                 'own jump surfaces')
                    read = set(stop['signals'])
                    degrees = (_degree_of(bound['value'], bindings, read),
                               _degree_of(bound['bound'], bindings, read))
                    if (len(read) > 1 and None not in degrees
                            and max(degrees) == 2):
                        seen.add('a level of degree two')
            elif clock is not None and step['end'] > step['origin']:
                seen.add('a run on the clock no bound halts')

        for bound in block['bounds']:
            levels = []
            for bank in banks:
                try:
                    levels.append(_level(bound, bank, bindings, own))
                except (ValueError, KeyError, ZeroDivisionError):
                    levels.append(None)
            for index, level in enumerate(levels):
                if level is None or level <= 0:
                    continue
                if any(later is not None and later <= 0
                       for later in levels[index + 1:]):
                    outside = True
        if outside:
            seen.add('a bank standing outside a bound and moving back '
                     'inside it')

        for step in entry['script']:
            for key, feature in (('snapshot', 'a snapshot'),
                                 ('restore', 'a restore'),
                                 ('reset', 'a reset')):
                if key in step:
                    seen.add(feature)
    return [feature for feature in REQUIRED if feature not in seen]


def _standing_still(rates, before, step):
    """What this run records of a motor that stands still while time
    passes, its rate nothing and what it has carried unchanged: one that
    has turned before, and one beside another that turns; and of one that
    turned and stands where the run ends, an event of the run having
    written what its rate reads. The first bank is the document's and holds
    no memory, so a motor is read as standing from the second."""
    if step['end'] <= step['origin']:
        return
    bank = step['bank']
    still = [rate['memory'] for rate in rates
             if before.get(rate['memory']['rate']) == 0.0
             and before[rate['memory']['carried']]
             == bank[rate['memory']['carried']]
             and bank[rate['memory']['rate']] == 0.0]
    if any(before[memory['carried']] != 0.0 for memory in still):
        yield 'a motor standing still again where it stopped'
    if still and any(bank[rate['memory']['rate']] != 0.0 for rate in rates):
        yield 'a motor standing still beside one that turns'
    written = {state for one in step['commits'] for state in one['targets']}
    if any(written & set(rate['sources'])
           and bank[rate['memory']['rate']] == 0.0
           and bank[rate['memory']['carried']]
           != before.get(rate['memory']['carried'], 0.0) for rate in rates):
        yield 'a motor an event stops'


def _sent_to(sent, before, document):
    """Where a signal on an unscaled input is sent, by its input; nothing
    for an instruction or a scaled input, whose signal is stated in other
    units than the bank's."""
    name = sent['name']
    driver = document['drivers'].get(name)
    if driver is None or driver['scale'] is not None:
        return {}
    return {name: sent['to'] if 'to' in sent else before[name] + sent['by']}


def _short_of_the_end(stop, before, step, targets):
    """Whether `stop` is short of the end of its path by less than a
    fraction of the path can say: of its signal's target, landed in the
    one input it halts, or of the run's end, landed in the clock."""
    if len(stop['signals']) > 1:
        start, landed, end = step['origin'], stop['time'], step['end']
    else:
        (name, landed), = stop['signals'].items()
        start, end = before[name], targets.get(name)
    return (end is not None and landed != end != start
            and (landed - start) / (end - start) == 1.0)


def _halted_at_one_instant(step, before, targets, sudden, bounds, bindings,
                           own):
    """What this run records that an engine halting every input at the
    fraction of the path its first stop is would answer otherwise: an
    input that fraction carries past its own bound, or leaves short of it
    or of its target with the clock at the run's end, or signals of zero
    duration, which nothing separates; and a level two inputs move, above
    its limit with each of them there."""
    ways = {name: targets[name] - before[name]
            for name in (one['input'] for one in step['signals'])
            if targets.get(name, before.get(name)) != before.get(name)}
    single = {name: landed for stop in step['stops']
              if len(stop['signals']) == 1
              for name, landed in stop['signals'].items() if name in ways}
    if not single or len(ways) < 2:
        return
    first = min(single, key=lambda name: (single[name] - before[name])
                / ways[name])
    fraction = (single[first] - before[first]) / ways[first]
    carried = {name: before[name] + way * fraction
               for name, way in ways.items()}
    carried[first] = single[first]
    if ways.keys() <= sudden:
        if len(single) > 1:
            yield ('two signals of zero duration each stopped by a bound of '
                   'its own')
        return
    ends = (fraction != 1.0 and step['origin'] + (
        step['end'] - step['origin']) * fraction == step['end'])
    for one in step['signals']:
        name = one['input']
        if name not in ways:
            continue
        way = math.copysign(1.0, ways[name])
        if name in single:
            if fraction == 1.0 and name != first or (
                    way * (carried[name] - single[name]) > 0.0):
                yield 'an input another stop would carry past its own bound'
            elif ends and way * (carried[name] - single[name]) < 0.0:
                yield ('an input another stop would leave short of its own '
                       'as the run ends')
        elif (ends and one['status'] == 'completed'
              and carried[name] != targets[name]):
            yield ('a signal another stop would leave short of its target '
                   'as the run ends')
    for bound in bounds:
        read = [name for name, way in ways.items() if _level(
            bound, {**before, name: targets[name]}, bindings, own)
            != _level(bound, before, bindings, own)]
        if len(read) > 1 and _level(bound, {**before, **carried}, bindings,
                                    own) > 0.0:
            yield ('a level two signals move exceeded where another stop '
                   'halts them')


def _flat_up_to_a_kink(bound, stop, before, targets, bindings, own):
    """Whether the level `stop` was met on stands at its limit up to the
    first kink of the path to where the halted inputs were sent, and
    reads above it AT that kink, solved as a fraction of the path: a
    rounding past where the bound begins to rise."""
    from machinome.simulation.solving import _KinkCuts

    halted = stop['signals']
    if any(bound['shapes'][name]['level'] != 'kinked' or name not in targets
           for name in halted):
        return False

    def at(fraction):
        return dict(before, **{
            name: before[name] + (targets[name] - before[name]) * fraction
            for name in halted})

    cuts = _KinkCuts(_inlined(bound['bound'], bindings)).between(at, 0.0, 1.0)
    if not cuts:
        return False
    start, halfway, kink = (_level(bound, at(fraction), bindings, own)
                            for fraction in (0.0, cuts[0] / 2.0, cuts[0]))
    return start == halfway == 0.0 < kink


def _on_the_spot(step, before, targets, bound, bindings, own):
    """What this run records of a limit that comes to stand where the
    part is: whether, on the way from where the inputs of `bound` stood to
    where they were sent, a piece between two jumps of its level reads it
    above its limit where the piece begins or ends, that end solved as a
    fraction of the path, and the run goes on past it."""
    from machinome.simulation.solving import _is_jump, _plan_of

    if bound['plan'] is None:
        return
    ways = {}
    for one in step['signals']:
        name = one['input']
        if (name in free_names(bound['value'], bindings)
                | free_names(bound['bound'], bindings)
                and targets.get(name, before[name]) != before[name]):
            ways[name] = targets[name] - before[name]
    if not ways:
        return
    value, limit = f"({bound['value']})", f"({bound['bound']})"
    level = _inlined(f'{value} - {limit}' if bound['side'] == 'high'
                     else f'{limit} - {value}', bindings)
    start = {**before, own: GraphValue(_inlined(value, bindings)).evaluate(
        before)}
    if GraphValue(level).evaluate(start) > 0.0:
        return
    steps = {name: ways.get(name, 0.0) for name in start}
    plan = _plan_of(level, [node for node in postorder([level])
                            if _is_jump(node)])
    cuts = plan.cuts(start, steps, bound['coordinate'], bound['coordinate'])
    name = next(iter(ways))
    gone = (step['bank'][name] - before[name]) / ways[name]
    for left, right in zip(cuts, cuts[1:]):
        branches = plan._branches(start, steps, (left + right) / 2.0,
                                  len(plan.jumps), None, None)
        for end in (left, right):
            if (0.0 < end < 1.0 and gone - end > 1e-9
                    and plan._substituted(start, steps, end, branches) > 0.0):
                yield ('a stop beyond a limit on the spot read past at its '
                       'jump' if step['stops'] else
                       'two signals moving a limit on the spot read past at '
                       'its jump' if len(ways) > 1 else
                       'a limit on the spot read past at its jump')


def _degree_of(expression, bindings, moving):
    """The structural degree of `expression`, every binding it reads
    inlined, in the names of `moving`: 0 for a number."""
    from machinome.simulation.executor import _degree

    if isinstance(expression, (int, float)):
        return 0
    return _degree(_inlined(expression, bindings), set(moving))


def _inlined(expression, bindings):
    """`expression` as the engine's own graph, every binding it reads
    inlined: the parsed text rebuilt node by node, whether or not it reads
    a binding, so what reads the graph reads every node of it."""
    from machinome.expression_graph import ExpressionNode

    inlined = {}

    def rebuilt(item):
        if item.kind == 'name' and item.text in bindings:
            if item.text not in inlined:
                inlined[item.text] = graph(bindings[item.text])
            return inlined[item.text]
        return ExpressionNode(item.kind, item.op,
                              tuple(rebuilt(child) for child in item.children),
                              item.text)

    def graph(text):
        return rebuilt(parse(str(text)))

    return graph(expression)


def _lands_on_a_half(block, states, bindings):
    """The integer states whose commit law is a DIVISION BY TWO, which is
    how a law lands exactly halfway between two whole native units.

    Read off the published document as a consumer reads it, and not from
    the machine: the value a half-to-even rounding produces is what the
    corpus RECORDS, and this says which machine states the question.
    """
    found = set()
    for commit in block['commits']:
        for target, expression in zip(commit['targets'], commit['law']):
            if states.get(target, {}).get('dtype') != 'int':
                continue
            root = parse(str(expression))
            if (root.kind == 'binop' and root.op == '/'
                    and root.children[1].kind == 'num'
                    and float(root.children[1].text) == 2.0):
                found.add(target)
    return found


def _memory_of(entry):
    """The motors and the plays this machine's document publishes:
    `[(part, inputs its rate reads, whether it states a position)]` and
    `[(source, follower)]`, by qualified id."""
    block = entry['document']['machine']
    motors = [(rate['coordinate'],
               frozenset(rate['sources']) - {rate['coordinate']},
               rate['position'] is not None)
              for rate in block['rates']]
    plays = [(play['source'], play['follower']) for play in block['plays']]
    return motors, plays


def _through_a_port(entry):
    """Whether this machine's chains are composed through an intermediate
    PORT.

    A port composed THROUGH leaves no trace in the document -- which is
    the requirement, and the reason this asks the fixture's own class
    rather than the published bytes.
    """
    from machinome.motion.ports import declared_ports

    klass = machine_class(entry['name'])
    return bool(declared_ports(klass))


def build():
    documents = {}
    found = []
    for entry in CORPUS:
        name = entry['name']
        if name not in documents:
            documents[name] = document_of(name)
        found.append({
            'name': name,
            'document': documents[name],
            'script': entry['script'],
            'requests': run_machine(entry),
        })
    inexact = inexact_operations(found)
    if inexact:
        named = ', '.join(f'{machine} carries {operation!r} in {where}'
                          for machine, where, operation in inexact)
        raise SystemExit(
            f'the corpus claims EXACT agreement and {named}, which IEEE '
            f'does not require to be correctly rounded, so two runtimes '
            f'need not agree in the last bit; state that machine with a '
            f'tolerance of its own, or keep it out of the corpus')
    banked = non_finite_records(found)
    if banked:
        named = ', '.join(f'{machine} records a non-finite value at '
                          f'{where} of step {step}'
                          for machine, step, where in banked)
        raise SystemExit(
            f'a machine can stand at no infinity and no NaN, and '
            f'{named}: a commit computing one refuses its request and '
            f'banks nothing, and a fixture carrying one is not even JSON '
            f'a second runtime can parse')
    missing = uncovered_features(found)
    if missing:
        raise SystemExit(
            f'the corpus exercises neither {", nor ".join(missing)}, so it '
            f'would pin an executor narrower than the one this '
            f'framework can run; add a machine to CORPUS that does')
    return {
        'generated_by': 'tools/generate_machine_corpus.py',
        'corpus': 'tests/machine_project/',
        'tolerance': {'float': 0.0},
        'machines': found,
    }


def main():
    fixture = build()
    path = os.path.abspath(FIXTURE)
    with open(path, 'w') as handle:
        json.dump(fixture, handle, indent=2)
        handle.write('\n')
    steps = sum(len(entry['requests']) for entry in fixture['machines'])
    names = sorted({entry['name'] for entry in fixture['machines']})
    print(f'{path}: {len(fixture["machines"])} scenarios over '
          f'{len(names)} machines ({", ".join(names)}), {steps} steps, '
          f'{os.path.getsize(path)} bytes')


if __name__ == '__main__':
    main()
