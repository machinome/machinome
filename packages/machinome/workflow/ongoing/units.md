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

Later the same day the pilot said that more than one turn may perhaps be
taken at a time. That is a possibility he raised, not a change he made; the
review of each submodule stands either way.

## What the pilot settled

- A unit is an object, written `units.length.millimeter`,
  `units.angle.degree`: a module `machinome.units` whose submodules group
  the units by what they measure.
- The time group is `units.time`.
- There is no public constructor of units. The set is closed and shipped
  by the framework; a project does not mint one.
- The strings that are not units are out of this plan (see "Out of this
  plan").
- A string stays supported, with a deprecation warning, beside the
  objects.
- `units.angle.degree` and `units.angle.radian` exist, as locked in the
  `units.angle` section below.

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
- Whether a unit has a size is undecided (see "Open decisions"). Today
  nothing converts: a relation's ratio is the only conversion.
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

A string that has a unit object is still accepted and warns, naming the
object. A string that has none yet, or is out of this plan, is accepted
silently.

## The submodules

Each awaits the pilot's review. The first one implemented also carries the
shared part of the shape above.

### `units.length` — awaiting review

| Unit | Symbol | Replaces | Catalogue |
| --- | --- | --- | --- |
| `millimeter` | `mm` | `'mm'` | 4,103 lines |

Millimetres are fixed by the framework, as degrees are: a `Length` is a
number of millimetres and takes no unit, a `Prismatic` translates by its
value in millimetres, and the DXF export states millimetres. The string
changes no number. Probed 13 December 2026:

| Probe | Result |
| --- | --- |
| `Prismatic(unit='inch')` driven to 1 | holds `1.0`, moves one millimetre |
| an `'inch'` driver `.drives()` a `'mm'` `Prismatic`, no ratio | accepted; the joint reads `1.0` |
| the same with `ratio=25.4` | the joint reads `25.4` |
| `'mm'` + `'m'` in one derived coordinate | refused as two units |

Every length unit stated in the catalogue is `'mm'`. Other units appear
only as constants inside values: the split-flap's flap thickness in
thousandths of an inch, reBot's gear in diametral pitch, the clocks' chain
and drop in inches (`INCH = 25.4 * MM` in their vendored `cq_warehouse`),
Metamaquina's `inch` constant, Faze4's URDF origins in metres times 1000.

On 13 December 2026 the pilot said he thinks several length units need
support. Undecided, and it turns on one question, held under "Open
decisions": whether a unit has a size.

### `units.angle` — `degree` and `radian` locked, `turn` awaiting review

| Unit | Symbol | Replaces | Catalogue | Status |
| --- | --- | --- | --- | --- |
| `degree` | `deg` | `'deg'` | 1,033 lines | locked 13 December 2026 |
| `radian` | `rad` | `'rad'` | 22 lines: Voron-2, Leonardo | locked 13 December 2026 |
| `turn` | `turn` | `'turn'`, `'rev'` | 56 and 14 lines: the clocks, the Enigma, the hexapod; the Curta, Leonardo | awaiting review |

Folding `'rev'` into `turn` changes what a person reads: the Curta's and
the sawmill's readouts would say `turn`.

**What the pilot locked.** `units.angle.radian` exists. A port takes it,
which is where the catalogue uses it truthfully. A joint refuses the
`radian` object, because a joint turns in degrees. The string `'rad'` on a
joint keeps today's behaviour and only warns.

The pilot did not decide that `radian` is a label. That it converts nothing
is what the probes below found of the string today. An earlier version of
this note recorded it as his ruling, and he corrected that the same day.
Whether a radian converts is part of the open question of a unit's size.

**Neither string changes a number.** Probed 13 December 2026 on `main`:

| Probe | Result |
| --- | --- |
| a 90 degree driver `.drives()` a `RotationalPort(unit='rad')`, no ratio | accepted; the port reads `90.0`, labelled rad |
| `Revolute(unit='rad')` driven to pi/2 | holds `1.5707963`, turns 1.57 degrees |
| `'deg'` + `'degrees'` in one derived coordinate | refused as two units |
| `'deg'` + a port with no unit | accepted |
| `Revolute(unit='radians')`, `RotationalPort(unit='mm')`, `Prismatic(unit='deg')` | accepted |

**State the change meets.**

- A unit enters at `Port.__init__`, the `Driver` and `State` fields, the
  joints' `__init__` and `Free`.
- The framework writes `'deg'` itself: the default of `Revolute` and
  `Orbit`, `Free`'s default `angle_unit`, and the mate-freedom fallback
  (`motion/mates.py:372`). These become the object.
- `.unit` is read back and compared with a string: 33 assertions in 13
  framework test files and about 16 in the catalogue.
- Three places publish the unit: `core/serializer.py:429`,
  `simulation/program.py:3242`, `simulation/clocked.py:2035`. They publish
  the symbol.
- The framework's precedent for a warning a maker must see is
  `FutureWarning` (`node/phase.py:218`), because Python hides
  `DeprecationWarning` outside `__main__` and test runners.
- 948 `'deg'` and `'rad'` lines in 332 files of 55 projects would warn, once
  a line: the Enigma up to 106, the Curta 93, the clocks 85. In the
  framework: 756 lines in 67 test files, 41 in the manual, 16 in the
  studio's two skills, 10 in source.
- `openspec/specs/mates/spec.md` spells `unit='deg'` in about fifteen
  requirement and scenario lines and names `'deg'` or `'mm'` as the unit a
  mate's coordinate takes when it states none; `export/spec.md` defines the
  published `unit`.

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
- Whether a unit has a size. Without one, a second length unit is a label
  that no catalogue declaration uses. With one (`inch` is 25.4
  millimetres), `30 * units.length.thou` can replace the conversion
  constants the catalogue writes into values, and a driver stated in inches
  could drive a millimetre joint without a hand-written ratio. The same
  question stands for `radian`: with a size, a radian port could convert
  against a degree joint, and a joint could take radians truthfully, which
  would revisit the lock that a joint refuses them.
- The joints, beyond the lock that a joint refuses the `radian` object.
  Either `Revolute`, `Prismatic` and `Orbit` stop taking `unit`, since all
  586 catalogue declarations restate the default, or they keep it and refuse
  any unit but their own. `Free`'s `angle_unit` and `length_unit` follow the
  same choice.
- What `.unit` reads back when a string was written: the object the string
  stands for, or the string.
- The warning's category.
- When a string is finally refused. It cannot be while the strings under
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
