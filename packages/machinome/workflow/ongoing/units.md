# Units that mean something: `machinome.units`

Plan, provisional. Written 13 December 2026 from the workspace conversation
of that day, in which the pilot ordered the elimination of magic strings
and chose units as the first surface. Working record, not a promise:
nothing here is ratified, no ADR is accepted by it, and a baseline spec or
an accepted ADR outranks every sentence. It takes up section 6 of
`magic-strings.md` beside it.

**The goal, in the pilot's words of that day: "make a proper implementation
of unit", not "keep things as they are".** A unit has a size and the
framework honours it. Wrapping today's strings in objects that behave as
the strings do is not the work.

**Later that day, having seen the photographed panel, the pilot concluded
that `unit` is a label and that these are not magic strings.** What that
means for the rulings below has not been said: none is withdrawn and none
is confirmed by it. Where the label is documented is recorded under "The
finding".

What is the pilot's is listed under "What the pilot ruled". Everything else
— how the ruling is carried into the framework, the contents proposed for
each submodule, the counts — is this note's proposal and awaits him. A
description of how the framework behaves today is a finding, never a
ruling; an earlier version of this note recorded two of them as his and he
struck both.

Source lines are those of framework `main` at `82c77b4a`. Catalogue counts
were taken on 13 December 2026 over the workspace's `projects/` by text
search; they are upper bounds and include a few duplicated checkouts.

## The rule

**Each submodule of `machinome.units` is revised and decided by the pilot
before it is implemented, and the submodules are implemented one at a
turn.** Later the same day the pilot said that more than one turn may
perhaps be taken at a time; the review of each submodule stands either
way.

## What the pilot ruled

- A unit is an object, written `units.length.millimeter`,
  `units.angle.degree`: a module `machinome.units` whose submodules group
  the units by what they measure.
- **A unit has a size.** That is the whole goal.
- The time group is `units.time`.
- There is no public constructor of units. The set is closed and shipped
  by the framework.
- The strings that are not units are out of this plan (see "Out of this
  plan").
- A string stays supported, with a deprecation warning, beside the
  objects.
- **A string passed as a unit does nothing.** The default unit is used
  instead, and a warning tells the developer that these magic strings do
  not work and that proper units should be used. Existing projects must
  not break. He ruled this after first ruling that `'rad'` and
  `units.angle.radian` give the same result, and withdrew that one when
  its cost was shown: three relations of the weaving loom would have
  converted twice on the day the framework changed.
- **A readout whose unit was a string prints the string's own text**, so
  every readout stays as it is until its project migrates. Locked
  13 December 2026.
- **The warning is approved** as worded under "The warning" below, a
  `FutureWarning`, one per source line. 13 December 2026.
- **`.unit` reads back the string** when a string was written.
  13 December 2026.
- **A string is refused in the next version**, 0.11 or 1.0, after the one
  that brings the units. 13 December 2026.
- **`units.label.Label('whatever')` preserves the current functionality**:
  a label that is written on the control and is not used in calculations.
  Proposed by him on 13 December 2026 after concluding that `unit` is a
  label; see "The label".
- **The label's points and the warning's new wording are approved**, as
  written under "The label". 13 December 2026.
- **Real units still go ahead**, beside the label. 13 December 2026.
- **Implementation is ordered**, by an Opus subagent proposing and applying
  and the workspace conversation reviewing. 13 December 2026.
- `units.length` and `units.angle` are reviewed, by his word of
  13 December 2026.
- The work starts with `units.angle.degree` and `units.angle.radian`.
- He thinks several length units need support.

## The finding: a unit is declared and nothing honours it

`unit=` is taken by `Driver`, `State`, the port kinds, `Revolute`,
`Prismatic` and `Orbit`, and as `angle_unit`/`length_unit` by `Free`. It is
free text. The framework's numbers are millimetres and degrees whatever the
text says. Probed 13 December 2026 on `main`:

| Probe | Result |
| --- | --- |
| `Revolute(unit='rad')` driven to pi/2 | holds `1.5707963`, turns 1.57 degrees |
| a 90 degree driver `.drives()` a `RotationalPort(unit='rad')`, no ratio | accepted; the port reads `90.0`, labelled rad |
| `Prismatic(unit='inch')` driven to 1 | holds `1.0`, moves one millimetre |
| an `'inch'` driver `.drives()` a `'mm'` `Prismatic`, no ratio | accepted; the joint reads `1.0` |
| `'deg'` + `'degrees'` in one derived coordinate | refused as two units |
| `'mm'` + `'m'` in one derived coordinate | refused as two units |
| `Revolute(unit='radians')`, `RotationalPort(unit='mm')`, `Prismatic(unit='deg')` | accepted |

The only thing the text does is refuse: three places compare its spelling
(`motion/couplings.py:1665`, `motion/constraints.py:61`,
`motion/mechanical.py:101`), and the refusal tells the author to "convert
with a relation, whose ratio is the conversion".

**What the text is used for, in full.** Checked 13 December 2026:

- It is printed. A throwaway model with `Driver(unit='deg')`,
  `Driver(unit='digit')` and a driver with no unit was built, served and
  photographed: the viewer's driver panel shows `30.0000 deg`,
  `3.0000 digit` and a bare `0.5000`, and the accessible labels read
  "angle (deg)" and "digit (digit)". A state's value is followed by its
  word the same way, and a few refusals of a joint's range name it.
- It refuses, in the three places above.
- Nothing else. No number is computed from it anywhere in the framework or
  the viewer.

**Where it is documented.** In one sentence of the tutorial, for a driver
(`docs/tutorial/02-input.rst`): "its `unit` is what the readout shows".
Nowhere else. The agents' contract (`shop-skills/machinome-api/SKILL.md`)
gives `unit` in the signature of `Driver`, `State`, the ports and the
joints and never says what it does, while calling `range` "presentation
metadata" in the same paragraph. The manual's pages on joints, values and
relations read as if it were a real unit: a mate's coordinate is "a
length, in `'mm'` unless the freedom states a unit", a range is
"`range=(lo, hi)` in `unit`", a port is "a unit-tagged value slot". No page
says that nothing is converted.

**Where it came from.** `unit` arrived on 25 August 2026 with ADR-056
(`docs/adrs/NODE/ADR-056-…`): "Declarations carry default, range, and unit
— that metadata is what makes the app UI derivable". It was display
metadata for the generated panel. The same record leaves its meaning open
under "Unit-story unification": `unit` named the native unit while the
value beside it was in design units, so its spike's axis "honestly reads
`50 ustep` for 50 millimetres of travel"; the `State` docstring says the
opposite, that `unit` names the design unit. The refusal of two spellings
came with the motion layer on 9 September 2026 (`5e0e5a61`). No decision
ever gave a unit a size.

So the catalogue converts by hand:

- in relation ratios: `ratio=360` or `ratio=-360` 17 times, `ratio=1/360`
  twice, `ratio=pi/180` in either sign 5 times, `ratio=100` in either sign 4
  times;
- inside laws, as `angle = 360 * modulo(crank_turns, 1)` in the Curta;
- in values: the split-flap's flap thickness in thousandths of an inch,
  reBot's gear in diametral pitch, the clocks' chain and weight drop in
  inches (`INCH = 25.4 * MM` in their vendored `cq_warehouse`), Metamaquina's
  `inch` constant, Faze4's URDF origins in metres times 1000;
- and it spells one unit two ways: `'turn'` (the clocks, the Enigma, the
  hexapod) and `'rev'` (the Curta, the Leonardo sawmill); `'%'` (SO-ARM100,
  HACKberry) and `'percent'` (orcahand).

## What a unit does — proposed, awaiting the pilot

```python
from machinome import units

crank = Driver(default=0, range=(0, 1), unit=units.angle.turn)
turn  = Revolute(axis=(0, 0, 1))                 # degrees, as now
wrap  = RotationalPort(unit=units.angle.radian)

crank.drives(turn)        # one turn of the crank is 360 degrees of the joint
turn.drives(wrap)         # 90 degrees of the joint is pi/2 at the port

FLAP_THICKNESS = 30 * units.length.thou          # 0.762, in millimetres
```

- **A unit carries its size**: how many of the framework's own unit it is.
  The framework's own units stay the degree, the millimetre and the second,
  so `degree`, `millimeter` and `second` have size 1, `radian` 180/pi,
  `turn` 360, `inch` 25.4.
- **The numbers of a declaration are in its unit**: its default, its range,
  the value read back from it, its entry in `sim.state`, a target given to
  `move`. A driver in turns with `range=(0, 1)` travels one turn.
- **Where two declarations meet, the framework converts.**
  - A relation between two ends of one group converts between their units;
    `ratio=` is then the mechanical ratio alone. Between two groups (a screw:
    degrees to millimetres) the ratio is in the driven end's unit per the
    driving end's unit, as it is written today.
  - A derived coordinate whose terms are in different units of one group
    converts them to the first term's unit and is in that unit. It is no
    longer refused.
  - A range constraint and an inherited read convert likewise. Two
    different groups stay refused.
  - `law=` receives each source in its declared unit and returns each
    target in its declared unit. The law is the author's function and
    nothing is converted inside it; `machinome.math`'s trigonometry keeps
    taking degrees.
- **A joint takes any unit of its group and means it.**
  `Revolute(unit=units.angle.radian)` driven to pi/2 turns 90 degrees.
  With no unit a joint is in degrees or millimetres, as now.
- **`number * unit` is the number in the framework's unit**, and
  `number / unit` the framework's number expressed in the unit. This is
  what replaces the constants written into values.
- **A port kind checks the group**: a `RotationalPort` takes a unit of
  `units.angle`, a `TranslationalPort` one of `units.length`. `Driver`,
  `State`, `Port` and `SignalPort` take any unit.
- **The viewer needs nothing new.** Each conversion is a constant factor
  folded into the relation or the joint's operation the framework already
  publishes, and the published `unit` is the unit's symbol. To be confirmed
  when the change is designed; if it holds, no document version moves.
- A unit is frozen and equal only to itself. `machinome.units` loads its
  submodules, so `units.angle.degree` resolves after
  `from machinome import units`, and exports no name of its own.

**A string is not a unit.** Where a string is passed, the declaration is
in its default unit: degrees for a joint that turns and a
`RotationalPort`, millimetres for a joint that slides and a
`TranslationalPort`, none for a `Driver`, a `State`, a `Port` and a
`SignalPort`. That is what every string means in practice today, so no
project changes a number on the day the framework changes.

**A typed port with no unit is in the framework's unit** — proposed. A
`RotationalPort()` is in degrees and a `TranslationalPort()` in
millimetres, as a joint with no unit is. It is the same default a string
falls back to.

**The warning** — approved by the pilot. One per source line, shown to a maker
who runs `machinome build`, so a `FutureWarning` by the framework's
precedent (`node/phase.py:218`):

```
simulation/textile.py:43: FutureWarning: unit='rad' is a string, and a unit
string does nothing: this RotationalPort is in degrees, its default, as it
always was. To state radians and have them honoured, write
unit=units.angle.radian (from machinome import units). A real unit is
converted wherever it meets another one, so remove any ratio that converts
by hand in the same edit.

simulation/arm.py:12: FutureWarning: unit='deg' is a string, and a unit
string does nothing: this Revolute is in degrees, its default. Write
unit=units.angle.degree, or leave unit out.

simulation/curta.py:101: FutureWarning: unit='digit' is a string, and a unit
string does nothing: this Driver has no unit. machinome has no unit named
'digit'; see machinome.units for the units there are.
```

**So behaviour changes only where a project writes a real unit.** Moving
`'deg'` to `units.angle.degree` or `'mm'` to `units.length.millimeter` on a
joint or a typed port restates the default and changes nothing. Moving a
line to a unit that is not the default (`radian`, `turn`, `inch`) is the
project choosing to be converted, and a ratio that converted by hand goes
in the same edit; the warning says so.

**The spelling taught is the full one.** Of the 526 catalogue files that
state a unit, 126 already bind the name `angle` and 75 bind `length`, often
as the driver or parameter itself (`angle = Driver(default=0, unit='deg')`,
`length = Length(min=0)`), and 43 bind `time`, 38 of them the clock line.
A bare `from machinome.units import angle` would be shadowed there. The
name `units` is bound in six of the files, each as a class-body name
(Pascaline-module, the two Poleni checkouts, the V8 demo); those import the
module under another name or the unit itself
(`from machinome.units.angle import degree`).

## The label

`units.label.Label(text)` is what every unit string is today: text printed
after a number, with no size.

```python
from machinome import units

digit = Driver(default=0, range=(0, 9), unit=units.label.Label('digit'))
wrap  = RotationalPort(unit=units.label.Label('rad'))
```

It covers every existing case, because `unit='x'` and
`unit=units.label.Label('x')` are the same thing for all of the
catalogue's unit lines, `'deg'`, `'mm'` and `'rad'` included: the same text
on the readout, the same published document, and no number changed. The
words under "The words that are not units" become labels and keep their
readouts.

What follows from it, approved by the pilot:

- **Two labels are equal when their text is equal.** That keeps the three
  refusals exactly as they are (`'deg'` beside `'degrees'` in one derived
  coordinate stays refused, `'deg'` beside `'deg'` stays accepted) and lets
  a test compare `driver.unit` with a label.
- **A bare string is a label, spelled the deprecated way.** It warns and
  behaves as `Label` of the same text. This agrees with the rulings already
  made: the string's own text on the readout, `.unit` reading back the
  string, no project changing a number.
- **A label is never converted**, also where it meets a real unit.
- **An empty label is refused.** The two `unit=''` lines leave the argument
  out.
- **The joints' default stays the text it is**, `deg` or `mm`. The 586
  joint lines that restate it can drop the argument.

The warning, approved by the pilot in this wording. The first form is for a
string that names a real unit and waits for that unit to exist; the second
is for every other string:

```
simulation/textile.py:43: FutureWarning: unit='rad' is a string. Today it is
only a label: it is printed beside the number and nothing is converted.
Write unit=units.label.Label('rad') to keep exactly that, or
unit=units.angle.radian to state radians and have them converted wherever
they meet another unit. A string will be refused in the next version.

simulation/curta.py:101: FutureWarning: unit='digit' is a string. Write
unit=units.label.Label('digit') to keep it as the label it is. A string
will be refused in the next version.
```

## The turns

1. **`units.label`** — the label, the string as its deprecated spelling,
   and the second form of the warning. Framework change
   `write-a-unit-as-a-label`, opened 13 December 2026. No project changes a
   number, a readout or a test result. **Implemented** by
   `write-a-unit-as-a-label` on 13 December 2026: `units.label.Label`, the
   string warning in the second form at its author's line, the empty
   string in its own wording, a unit of another type refused, `Free`'s
   units `None` in its signature; the joints' and `Free`'s defaults stay
   the strings `'deg'` and `'mm'` until strings are refused. Still
   written as strings, and re-pinned by the change that refuses strings:
   the movie's fixture project (`machinome-movie/tests/fixtures/project`,
   pinned by revision and a line-numbered cue,
   `scripts/pin-fixture-project.mjs`) and the viewer's pose-admission
   fixture (`receipt.json` pins the SHA-256 of `model.py`).
   `spike/axis/axis_model.py` and the one file under `workflow/archive/`
   that writes a unit string are history and are left.
2. **`units.angle`**, `degree` and `radian` — real units, and the first form
   of the warning. Not opened. Under the approved label a joint's default
   is a label and a label is never converted, so a joint converts against a
   radian port only when it states `units.angle.degree` itself; that
   consequence and the points of "What a unit does" that concern real units
   go to the pilot before this turn opens.

## The submodules

The first one implemented also carries the shared part above.

### `units.angle` — reviewed; `degree` and `radian` first, by the pilot's order

| Unit | Symbol | Size, in degrees | Replaces | Catalogue | Status |
| --- | --- | --- | --- | --- | --- |
| `degree` | `deg` | 1 | `'deg'` | 1,033 lines | in the first turn |
| `radian` | `rad` | 180/pi | `'rad'` | 22 lines: Voron-2, Leonardo | in the first turn |
| `turn` | `turn` | 360 | `'turn'`, `'rev'` | 56 and 14 lines: the clocks, the Enigma, the hexapod; the Curta, Leonardo | not in the first turn; never put to the pilot by name |

Folding `'rev'` into `turn` changes what a person reads: the Curta's and
the sawmill's readouts would say `turn`.

On 13 December the pilot approved a recommendation that a joint refuse the
`radian` object. That recommendation assumed nothing converts; under his
ruling that a unit has a size, a joint in radians is truthful, and this
note proposes it above. The refusal is superseded unless he says otherwise.

**What changes scale.** Nothing, on the day `degree` and `radian` land:
every existing line is a string and a string falls back to the default.
Audited 13 December 2026, every radian declaration in the catalogue, for
the day its project moves the line to `units.angle.radian`:

| Where | Lines | How the port is fed | When the project writes `radian` |
| --- | --- | --- | --- |
| Voron-2 belts | 18 | `set_coordinate`, with a number the project computes as `degrees * pi / 180` | unchanged |
| Leonardo swivel crane | 1 | assigned in `simulate()` | unchanged |
| Leonardo sawmill haul rope | 1 | a `law=` returning radians | unchanged |
| Leonardo weaving loom | 2 | three relations with `ratio=pi/180` or `-pi/180` | the ratio becomes `1` or `-1` in the same edit |

The three relations: `automatic_weaving_loom/model.py:176`, from a joint;
`textile.py:105` and `cord_bench.py:45`, each from a `RotationalPort()`
with no unit, which converts only under the proposal that a typed port
with no unit is in degrees.

- Nothing in the catalogue is labelled radians and implemented in degrees.
  All 22 hold real radians, read by a molejo `Arc`.
- No joint in the catalogue states anything but `'deg'`. `Revolute(unit='rad')`
  exists only in one framework test.
- A number assigned to a port, or returned by a law, is in the port's unit
  and is never converted.
- Faze4's two `ratio=pi/180 * pitch_radius(28)` relations go from degrees to
  millimetres, a ratio between two groups, and are not touched.

For `turn`, the relations a project corrects when it writes the unit are
the 17 with `ratio=360` or `-360` and the two with `ratio=1/360`.

State the change meets:

- A unit enters at `Port.__init__`, the `Driver` and `State` fields, the
  joints' `__init__` and `Free`.
- The framework writes `'deg'` itself: the default of `Revolute` and
  `Orbit`, `Free`'s default `angle_unit`, and the mate-freedom fallback
  (`motion/mates.py:372`). These become the object.
- `.unit` is read back and compared with a string: 33 assertions in 13
  framework test files and about 16 in the catalogue.
- Three places publish the unit: `core/serializer.py:429`,
  `simulation/program.py:3242`, `simulation/clocked.py:2035`.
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
  published `unit`; the derived-coordinate refusal of two units is pinned by
  `tests/test_couplings.py` and the inherited one by
  `tests/test_ancestor_constraints.py`.

### `units.length` — reviewed

| Unit | Symbol | Size, in millimetres | Replaces | Catalogue |
| --- | --- | --- | --- | --- |
| `millimeter` | `mm` | 1 | `'mm'` | 4,103 lines |
| `meter` | `m` | 1000 | the `1000 *` on URDF values | Faze4 |
| `inch` | `in` | 25.4 | the `25.4 *` and `INCH` constants | the clocks, Metamaquina, reBot |
| `thou` | `thou` | 0.0254 | `/ 1000 * 25.4` | split-flap |

The pilot said several length units need support and, later, that length
is reviewed. Which units beyond `millimeter` exist was never put to him by
name; the three others above are this note's proposal. Every length unit
stated on a declaration in the catalogue is `'mm'`; the other three appear
only inside values.

### `units.time` — awaiting review

| Unit | Symbol | Size, in seconds | Replaces | Catalogue |
| --- | --- | --- | --- | --- |
| `second` | `s` | 1 | `'s'` | 2 lines, the clocks' `seconds` port; and the framework's own clock |

### `units.ratio` — awaiting review

| Unit | Symbol | Size | Replaces | Catalogue |
| --- | --- | --- | --- | --- |
| `percent` | `%` | 0.01 | `'%'`, `'percent'` | 8 and 10 lines: SO-ARM100, HACKberry; orcahand |

Folding `'percent'` into the symbol `%` changes orcahand's readouts. A
percent converts only against another unit of its group, and the group has
no second unit yet.

## The words that are not units

`'digit'`, `'step'`, `'cycle'`, `'play'`, `'flap'`, `'stage'`, `'ratio'` and
`''`: about 105 lines in 14 projects, every one on a `Driver` or a `State`
but one: `Robots/hexapod_spiderbot_model/simulation/spiderbot.py:135`
writes `wave = SignalPort(unit='')`, a port (found by the catalogue check
of `write-a-unit-as-a-label`, 13 December 2026).
Each of these words is a label. Written as a string it warns in the
second form, keeps its text on the readout, and is refused as a string in
the next version; its migration is `units.label.Label('digit')`, and the
two `unit=''` lines leave the argument out.

What each is, and what it counts:

| Word | Where | The number it follows |
| --- | --- | --- |
| `'digit'` | Curta, Pascaline-module | a decimal digit the operator sets, 0 to 9: a Curta setting slider, a Pascaline wheel's entry |
| `'step'` | the vibecoded Pascaline, calculators-reconstruction | how many tooth steps a wheel has advanced, a whole number held in a `State` |
| `'step'` | OpenFlexure | motor half-steps, on a driver whose range and readout are millimetres through `scale=` |
| `'cycle'` | Atlanticus | how many cutting cycles the machine has run, 0 to 896 |
| `'cycle'` | Locks, strandbeest, YouCanBuildBiPed | how far through one operating or gait cycle, 0 to 1 |
| `'play'` | Leonardo's models | a switch from 0 to 1 that lets the model's motion run |
| `'flap'` | split-flap | which flap is showing, 0 to the number of flaps |
| `'stage'` | Leonardo's sawmill | which stage of the exploded view, 0 to 11 |
| `'ratio'`, `''` | openarm, V8 engine, hexapod | a bare fraction from 0 to 1 |

Their only use is to be read by a person: the viewer prints the word after
the number on the control's readout and in its accessible label
(`3 digit`, "Units entry (digit)"), and beside a state's value. Nothing
computes with it, compares it or looks it up; no law, test or export reads
it. They are counts and fractions, which have no unit of measure.

## Open, held for the pilot

- The proposal under "What a unit does", point by point.
- The contents of each submodule, by the rule above, and the order of the
  turns after the first.
- For the real units: the points of "What a unit does", read against the
  approved label.

## Cost

| Where | Files | Lines |
| --- | --- | --- |
| project repositories | 526 in 55 projects | about 5,300 |
| framework tests | 90 | 1,070 |
| framework manual | 25 | 60 |
| the studio's two shop skills | 2 | 28 |
| framework source | 4 | 15 |
| mechanics, movie, viewer | 3 | 9 |

Each project is migrated in its own repository.
