# Units as objects: `machinome.units`

Plan, provisional. Written 13 December 2026 from the workspace conversation
of that day, in which the pilot ordered the elimination of magic strings
and chose units as the first surface. Working record, not a promise:
nothing here is ratified, no ADR is accepted by it, and a baseline spec or
an accepted ADR outranks every sentence. The direction, the spelling
`units.<group>.<name>`, the group name `time`, the rule below and the scope
are the pilot's. The contents proposed for each submodule, the counts and
the open decisions are this note's, and every one of them is still the
pilot's to decide. It takes up section 6 of `magic-strings.md` beside it.

Source lines are those of framework `main` at `82c77b4a`. Catalogue counts
were taken on 13 December 2026 over the workspace's `projects/` by a text
search for single-line `unit='…'` arguments; they are upper bounds and
include a few duplicated checkouts.

## The rule

**Each submodule of `machinome.units` is revised and decided by the pilot
before it is implemented, and the submodules are implemented one at a
turn.** Nothing in a submodule's section below is settled until the pilot
has reviewed that section, and no turn opens a second submodule.

## What the pilot settled

- A unit is an object, written `units.length.millimeter`,
  `units.angle.degree`: a module `machinome.units` whose submodules group
  the units by what they measure.
- The time group is `units.time`.
- There is no public constructor of units. The set is closed and shipped
  by the framework; a project does not mint one.
- The strings that are not units are out of this plan (see "Out of this
  plan").

## The finding

`unit=` is taken by `Driver`, `State`, the port kinds, `Revolute`,
`Prismatic` and `Orbit`, and as `angle_unit`/`length_unit` by `Free`. It is
free text, never validated and never converted; `scale=` is the only
conversion and it is a number.

It is not a pure label, because three places compare its spelling:

- the terms of a derived coordinate (`motion/couplings.py:1665`), so `'deg'`
  beside `'degrees'` is refused as two units (probed 27 September 2026,
  `magic-strings.md`);
- a range constraint against its joint (`motion/constraints.py:61`);
- an inherited read (`motion/mechanical.py:101`).

A joint with no unit takes its class's default spelling
(`motion/joints.py:363`, `'deg'` or `'mm'`), a mate freedom with none takes
`'deg'` (`motion/mates.py:372`), and the event-driven executor's clock
states `'s'` (`simulation/clocked.py:1698`). Everywhere else the string is
printed: in refusals, and by the viewer beside every readout, which never
interprets it. The document carries it verbatim
(`core/serializer.py:429`).

What the catalogue shows:

- one unit under two spellings, in different projects: `'turn'` (the clocks,
  the Enigma, the hexapod) and `'rev'` (the Curta, the Leonardo sawmill);
  `'%'` (SO-ARM100, HACKberry) and `'percent'` (orcahand);
- every joint restates its default: 401 `Revolute` in `'deg'`, 153
  `Prismatic` in `'mm'`, 32 `Orbit` in `'deg'`, and none in anything else.
  The joint moves in degrees or millimetres whatever it is told, so
  `Revolute(unit='rad')` is accepted and false;
- about 3,600 of the `'mm'` are on a `TranslationalPort`, whose type already
  says it is a length;
- the radian ports are honest: each is a flexible part whose own code
  computes and reads radians (Voron-2 belts, Leonardo ropes), so nothing
  needs a conversion.

No project has recorded a failure caused by a unit string. This is
maintainer work ordered by the pilot, and each turn still names the
catalogue lines it changes.

## The shape

```python
from machinome import units

lift  = Driver(default=0.0, range=(0.0, 12.0), unit=units.length.millimeter)
wrap  = RotationalPort(unit=units.angle.radian)
crank = Driver(default=0, range=(0, 1), unit=units.angle.turn)
```

- A unit is frozen and equal only to itself, as a `Layer` is. It carries
  its symbol, the text printed and published, and the group it belongs to.
- The published symbols are today's spellings, so the document and every
  viewer label are unchanged and no document version moves.
- A unit has no size. It does not know that a turn is 360 degrees; a
  relation's ratio stays the conversion.
- A `RotationalPort` takes only a unit of `units.angle` and a
  `TranslationalPort` only one of `units.length`, refused at the
  declaration. The catalogue already complies. `Driver`, `State`, `Port` and
  `SignalPort` take any unit.
- `machinome.units` loads its submodules so that `units.angle.degree`
  resolves after `from machinome import units`, and exports no name of its
  own: each unit has one import path.

**The spelling taught is the full one.** Of the 526 catalogue files that
state a unit, 126 already bind the name `angle` and 75 bind `length`, often
as the driver or parameter itself (`angle = Driver(default=0, unit='deg')`,
`length = Length(min=0)`), and 43 bind `time`, 38 of them the clock line.
A bare `from machinome.units import angle` would be shadowed there. The
name `units` is bound in six of the files, each as a class-body name
(Pascaline-module, the two Poleni checkouts, the V8 demo); those import the
module under another name or the unit itself
(`from machinome.units.angle import degree`).

Because the submodules arrive one at a turn, `unit=` accepts a string
beside the objects for as long as the plan runs.

## The submodules

Each awaits the pilot's review. The first one implemented also carries the
shared part of the shape above.

### `units.length` — awaiting review

| Unit | Symbol | Replaces | Catalogue |
| --- | --- | --- | --- |
| `millimeter` | `mm` | `'mm'` | 4,103 lines |

### `units.angle` — awaiting review

| Unit | Symbol | Replaces | Catalogue |
| --- | --- | --- | --- |
| `degree` | `deg` | `'deg'` | 1,033 lines |
| `radian` | `rad` | `'rad'` | 22 lines: Voron-2, Leonardo |
| `turn` | `turn` | `'turn'`, `'rev'` | 56 and 14 lines: the clocks, the Enigma, the hexapod; the Curta, Leonardo |

Folding `'rev'` into `turn` changes what a person reads: the Curta's and
the sawmill's readouts would say `turn`.

### `units.time` — awaiting review

| Unit | Symbol | Replaces | Catalogue |
| --- | --- | --- | --- |
| `second` | `s` | `'s'` | 2 lines, the clocks' `seconds` port; and the framework's own clock |

### `units.ratio` — awaiting review

| Unit | Symbol | Replaces | Catalogue |
| --- | --- | --- | --- |
| `percent` | `%` | `'%'`, `'percent'` | 8 and 10 lines: SO-ARM100, HACKberry; orcahand |

Folding `'percent'` into the symbol `%` changes orcahand's readouts.

## Out of this plan

The strings that are not units stay as they are written, and nothing here
decides what becomes of them: `'digit'`, `'flap'`, `'stage'`, `'step'`,
`'cycle'`, `'play'`, `'ratio'` and `''`, about 105 lines in 14 projects,
every one on a `Driver` or a `State`. They name what a bare number counts,
or mark a position from 0 to 1 along a scripted motion; the framework only
prints them.

One of them is a finding in its project, not a substitution: the
OpenFlexure motors state `unit='step'` with `scale=MM_PER_STEP_XY` and a
range in millimetres, where `unit` is documented as the design unit.

## Open decisions, held for the pilot

- The contents of each submodule, by the rule above.
- The order of the turns.
- The joints. Either `Revolute`, `Prismatic` and `Orbit` stop taking
  `unit`, since all 586 catalogue declarations restate the default, or they
  keep it and refuse any unit but their own. `Free`'s `angle_unit` and
  `length_unit` follow the same choice. It touches the `angle` and `length`
  turns.
- Whether a string is finally refused. It cannot be while the strings under
  "Out of this plan" stand.

## Cost

| Where | Files | Lines |
| --- | --- | --- |
| project repositories | 526 in 55 projects | about 5,300 |
| framework tests | 90 | 1,070 |
| framework manual | 25 | 60 |
| the studio's two shop skills | 2 | 28 |
| framework source | 4 | 15 |
| mechanics, movie, viewer | 3 | 9 |

The rewrite is mechanical, one pattern per row of a submodule's table plus
the import line. Each project is migrated in its own repository.
