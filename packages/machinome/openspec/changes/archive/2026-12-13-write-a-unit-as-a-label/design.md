## Context

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/write-a-unit-as-a-label`,
branch `write-a-unit-as-a-label`, cut from `7735d592` ("workflow: units — the
label and its warning approved, real units go ahead, the turns"), two
planning commits on framework main after `47977b74`. `<pkg>` is
`<bench>/packages/machinome`. `<scratch>` is the applier's session
scratchpad; nothing it writes goes in the bench. Line numbers below are the
base's.

### The order and the rulings

Maintainer work ordered by the pilot on 13 December 2026: "I want to
eliminate magic strings", then, having seen the photographed driver panel,
"unit is a label", then "let's preserve the current functionality with
units.label.Label('whatever')". The record of the rulings is
`<pkg>/workflow/ongoing/units.md`; this change is its turn 1 ("The turns").
What binds here, from "What the pilot ruled" and "The label":

- a package `machinome.units` grouped by submodule; this change makes only
  `machinome.units.label`;
- `units.label.Label('whatever')`, a label written on the control and not
  used in calculations, preserving the current functionality;
- two labels are equal when their text is equal;
- a bare string is a label spelled the deprecated way: it warns and behaves
  as `Label` of the same text; it stays supported in this version and is
  refused in the next (0.11 or 1.0);
- `.unit` reads back the string when a string was written; a readout whose
  unit was a string prints the string's own text;
- a label is never converted; an empty label is refused; the joints'
  default stays the text it is, `deg` or `mm`; existing projects must not
  break;
- the warning is a `FutureWarning`, one per source line, in the approved
  second form (`unit='digit' is a string. Write
  unit=units.label.Label('digit') to keep it as the label it is. A string
  will be refused in the next version.`). The first form, which names
  `units.angle.radian`, belongs to turn 2 and is not shipped here.

"What a unit does" in units.md is about real units and is not this change.

### What the text does today (read at `7735d592`)

- **It enters** at `Port.__init__` (`motion/ports.py:236`, stored at
  `:241`), the `Driver` and `State` dataclass fields
  (`simulation/driver.py:75`, `simulation/state.py:71`, each with a
  `__post_init__`), `Joint.__init__` (`motion/joints.py:359`, `self.unit =
  self.default_unit if unit is None else unit` at `:363`), reached from
  `_MateFreedom.__init__` (`:929`), `Revolute.__init__` (`:963`) and
  `Orbit.__init__` (`:1090`) by chains of different depth, and
  `Free.__init__` (`:1286`), whose signature defaults are the strings
  `angle_unit='deg', length_unit='mm'`.
- **The framework builds coordinates from it**: a joint's port
  (`joints.py:385`), `Free`'s six (`:1309`, `:1311`), a mate's coordinate
  with the fallback `getattr(freedom, 'unit', None) or 'deg'`
  (`motion/mates.py:372-373`), the joint a mate installs on its child from
  its freedom (`mates.py:1002-1005`), a derived coordinate's port from its
  terms (`motion/couplings.py:1545-1547`). Outside the core, the FreeCAD
  node package builds `RotationalPort(unit='deg')`
  (`machinome-node-freecad/.../adapter.py:42`) and a `Revolute(...,
  unit='deg')` (`:271`) for an imported joint.
- **It is compared** in three places, by `!=`: `_shared_domain`
  (`couplings.py:1663-1671`, the refusal "states the unit '<a>' and ...
  states '<b>' ... Convert with a relation, whose ratio is the
  conversion."), `Constraint.check_declared_on` (`motion/constraints.py:61`)
  and the bound-read check (`motion/mechanical.py:101`).
- **It is published** in three places: `drivers_table`
  (`core/serializer.py:429`, which `states_table` delegates to),
  `Program._published_coordinates` (`simulation/program.py:3242`, the value
  read by `_declared_coordinates` at `:3953`), and the clocked bounds
  (`simulation/clocked.py:2035`). Every document is written by `json.dumps`
  with no `default=` hook (`core/builder.py:711`, `:829`), so an object
  that is not a string would make a build fail.
- **It is printed** with `{unit or 'units'}` in range refusals and stop
  reports (`joints.py:732`, `:775`, `couplings.py:2909`, `:2952`,
  `constraints.py:133`, `clocked.py:1575`) and in a running program's
  identity listing (`program.py:2939`), which is hashed.
- The clock's own `unit = 's'` is a class attribute of `_ClockInput`
  (`clocked.py:1698`), not a declaration.
- The viewer requires a published `unit` to be a string or `null`
  (`machinome-viewer/.../clocked/document.ts:437`, `:700`) and prints `''`
  as a trailing space and an accessible label ending `()`
  (`viewer.ts:4359-4438`).

Nothing computes with it anywhere.

### The counts, re-counted on the base

By `rg -c "\b(angle_|length_)?unit\s*=\s*['\"]"` (a unit written as a
string literal, either quote):

| Where | Files | Lines |
| --- | --- | --- |
| core source `machinome/` | 4 | 13: `joints.py` 8 (six docstring lines, `Free`'s docstring, `Free`'s signature), `mates.py` 2 (a refusal's example), `node/flexible.py` 2 (docstring), `clocked.py` 1 (the clock's class attribute) |
| core tests `tests/` | 90 | 1,045 |
| `docs/` | 25 | 58, of which 13 in five ADRs, 1 in `releases/release-0.6.md`, 1 in a released changelog section: the manual proper is 43 lines in 18 files |
| the studio's two shop skills | 2 | 27: `machinome-api` 22, `machinome` 5 |
| mechanics, movie, viewer | 3 | 9: `machinome-mechanics/tests/test_motion.py` 2, `machinome-movie/tests/fixtures/project/models/counter.py` 4, `machinome-viewer/tests/fixtures/pose-admission/model.py` 3 |
| node packages | 2 | 3: `machinome-node-freecad/.../adapter.py` 2 (code), `machinome-node-molejo/.../molejo.py` 1 (docstring) |
| project scaffold `machinome/manager/templates` | 0 | 0 |

Tests reading `.unit`, `.angle_unit` or `.length_unit`: 43 lines in 16
files. Test files that bind `units` as a class attribute and write a unit
string: 10 (`test_clocked_identity.py`, `test_clocked_document.py`,
`test_clocked_sim.py`, `test_clocked_refusals.py`,
`test_declarative_render.py`, `test_controls.py`, `test_clocked_time.py`,
`test_couplings.py`, `running_project/machine.py`,
`clocked_project/counter.py`; with `clocked_project/pawl.py` and
`declarative_project/engine.py` binding it without a unit string). In the
manual, `docs/tutorial/counter/c09_clocked.py` and `readme.py` bind it.

### The catalogue check

Run on 13 December 2026 over `/home/asa/devel/machinome/projects` (`*.py`,
virtual environments, `node_modules`, build directories and `.git`
excluded), for a framework declaration kind (`Driver`, `State`, `Port`, the
three port kinds, `Revolute`, `Prismatic`, `Orbit`, `Free`) whose `unit=`,
`angle_unit=` or `length_unit=` is anything but a string literal or `None`:
one match, `3D-Printers/Voron-2/simulation/transmissions.py:18`, a false
positive (`node.unit==10` inside a lambda). No project passes a unit of
another type. No project subclasses a declaration kind. `unit=''` is
written twice, both in `Robots/hexapod_spiderbot_model/simulation/
spiderbot.py`: `wave = SignalPort(unit='')` (`:135`) and `wave =
Driver(default=0.0, range=(0.0, 1.0), unit='')` (`:283)`. units.md says
every word that is not a unit is on a `Driver` or a `State`; the first of
these is on a `SignalPort`.

`Free(` appears at seven call sites, none passing `None` to either unit:
`Free()` four times, `Free(at=...)` once, `Free(angle_unit='deg',
length_unit='mm')` once, and one unrelated OCC method. So the new meaning
of `Free(angle_unit=None)` (Decision 5) reaches no project.

No project's `pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini`,
`conftest.py` or Python source turns warnings into errors
(`filterwarnings`, `simplefilter('error')`, `-W error`, `PYTHONWARNINGS`),
and the framework's own test runner and CLI set no warning filter, so a
`FutureWarning` fails no project's tests.

## Goals / Non-Goals

**Goals:**

- `machinome.units.label.Label`, and every declaration that takes a unit
  taking it.
- A string keeps working as the same label, reads back as the string, and
  warns at its author's line in the approved wording; the framework never
  warns about itself.
- For every declaration written with a string or with no unit, nothing
  observable changes but the warning: read-backs, document bytes, refusals
  and their texts, readouts. Two exceptions are deliberate: the
  mate-freedom refusal's example drops `unit=` (Decision 11), and
  `Free(angle_unit=None)` or `Free(length_unit=None)` now reads back the
  default (Decision 5).
- The framework stops writing and teaching the string.

**Non-Goals:**

- Real units, sizes, conversion, `number * unit`, a group check on a port
  kind, the first form of the warning.
- Refusing a string; migrating any catalogue project.
- Any viewer source change, document format or version change; renaming
  `unit=`; changing the clock's `'s'`.
- Rewriting the baseline specs' scenarios that spell `unit='deg'`: a string
  is still accepted, so each stays true; the version that refuses strings
  rewrites them.

## Decisions

### 1. The package and its one module

`machinome/units/__init__.py` holds a docstring (the submodules group units
by what they are; a project writes `from machinome import units` and the
full spelling) and one statement, `from machinome.units import label`, so
the submodule loads with the package and nothing else is bound. Its
`__all__` is empty. `machinome/units/label.py` holds `Label`, its
`__all__` is `('Label',)`, and it imports only the standard library
(`dataclasses`, `sys`, `warnings`), as `machinome/layers.py` and
`machinome/app.py` import nothing of machinome: it is on the import path of
every module that declares a unit, the motion layer's included.

The core distribution ships it with no packaging edit:
`[tool.setuptools.packages.find] include = ["machinome", "machinome.*"]`
(`pyproject.toml:205-206`) finds any package with an `__init__.py`, and
`MANIFEST.in` lists no Python package. A test reads the built wheel's file
list (or `importlib.resources.files('machinome.units')`) to prove it.

The "one import path per name" rule (`openspec/specs/ports/spec.md`,
"exactly one import path for each name") holds: `Label` has one address,
`machinome.units.label`; `machinome.units.Label` is an `AttributeError`.

Considered: **`machinome.units` exporting `Label`** (`units.Label`).
Refused: the pilot's grouping is by submodule, and a second path per name
is what the ports rule forbids. **No package, a module
`machinome.units_label`.** Refused: turn 2 adds `units.angle` beside it.

### 2. What a `Label` is

A frozen dataclass in `machinome.layers.Layer`'s style,
`@dataclass(frozen=True, eq=False) class Label: text: str`, with:

- `__post_init__` refusing a `text` that is not a non-empty `str` with
  `TypeError`, by `Layer`'s precedent for a non-empty string (`TypeError`,
  `layers.py:40-43`): `Label text must be a non-empty string, not ''. To
  show no unit, leave unit out.` for the empty string, `... not 3` for the
  rest;
- `__eq__` true for a `Label` or a `str` of the same text, `NotImplemented`
  for anything else, and `__hash__` returning `hash(self.text)`. Python
  tries the reflected `Label.__eq__` when `str.__eq__` returns
  `NotImplemented`, so `'deg' == Label('deg')` and `'deg' != Label('deg')`
  both come out right with the label on either side;
- `__str__` returning the text, so an f-string and `{unit or 'units'}`
  print the text (a label is never empty, so it is truthy);
- `__repr__` returning `Label('deg')`, as `Layer`'s is `Layer('key',
  label=...)`.

A frozen dataclass copies and pickles as itself (its fields are set through
`object.__setattr__` on unpickling), so a declaration holding a label
survives `copy.deepcopy` and pickling; a test pins both.

Why a label equals a string: the rulings say `.unit` reads back the string
when a string was written, and that equality by text "lets a test compare
`driver.unit` with a label". For a driver written `unit='deg'`, `.unit` is
the string `'deg'`, so the comparison the ruling names is a string against
a label. It also makes the three comparison sites right with no edit
(Decision 6).

The equality with a string has an end. It holds because a bare string is
the deprecated spelling of a label, and it is not a permanent property of
`Label`: the version that refuses strings removes it, together with the
string defaults (Decision 5), and from then on a label equals only a label.

Considered:

- **`Label` a subclass of `str`.** Everything would work unchanged, JSON
  included. Refused: `isinstance(unit, str)` would be true of a label, so
  the next version could not refuse a string by type without special
  cases; a label would carry every string method and concatenate silently;
  and `json.dumps` would publish it implicitly, which is the opposite of
  Decision 7. A label is text the framework prints, not a string a project
  computes with.
- **Equality only between labels, the three sites normalising.** Refused:
  `type(root).digit.unit == units.label.Label('digit')` would be false for a
  string-written driver, contradicting the ruling quoted above.
- **`ValueError` for the empty text.** Refused for the framework's own
  precedent: `Layer('')` and `App('')` are `TypeError`.

### 3. One check, where each declaration is made

A private function in `machinome/units/label.py`,
`_declared(owner, keyword, value, default=None)`, called once per unit
keyword from `Port.__init__`, `Joint.__init__`, `Free.__init__` (twice) and
the `__post_init__` of `Driver` and `State`. It returns nothing and changes
nothing: the declaration stores `value` exactly as written, so `.unit`
reads back the string or the label (ruling). It:

- returns at once for `None` and for a `Label`;
- for a `str`, issues the warning of Decision 4, the empty string in its
  own wording (Decision 8), unless the declaration is the framework's own
  (Decision 4);
- for anything else raises `TypeError`: `<Kind>: unit=3 is not a label.
  Write unit=units.label.Label('...') with the text to print, or leave unit
  out.`, `<Kind>` being `type(owner).__name__` and `unit` the keyword
  (Decision 9).

`default` is the default a joint or `Free` falls back to, named in the
empty-string wording.

Considered: **converting a string to a `Label` when it is stored.** Refused:
`.unit` must read back the string. **A check at each publication or
comparison site instead.** Refused: the warning would point at the
framework, and a wrong type would surface late, at a build.

### 4. Which line the warning names, and why the framework never warns

The warning must name the statement that makes the declaration, for every
kind, and no construction the framework makes may warn. Fixed `stacklevel`s
cannot do the first: the frames between the author and the check differ by
kind (`Revolute` → `_MateFreedom.__init__` → `Joint.__init__`; `Orbit` →
`Joint.__init__`; `Prismatic` → `_MateFreedom.__init__` → `Joint.__init__`;
`Driver` → the dataclass's generated `__init__` → `__post_init__`).

The rule, in `_declared`: walk the stack outward from the declaration's own
method, skipping every frame whose local `self` is the object being
declared (`owner`). Those frames are the declaration's own construction:
the subclass `__init__` chain of a joint, and the dataclass's generated
`__init__`, whose first argument is named `self` because no field is
(Python 3.12's `dataclasses` names it `__dataclass_self__` only when a
field is called `self`, `dataclasses.py:1071`), and whose globals are the
class's module's. The first frame beyond them is the
statement that made the declaration.

- If that frame's module (`frame.f_globals['__name__']`) is `machinome` or
  starts with `machinome.`, the framework made the declaration and nothing
  is warned. That covers a joint's port (made in `Joint.__init__`, whose
  `self` is the joint, not the port), `Free`'s six ports, a mate's
  coordinate and the joint a mate installs (made in `machinome.motion.
  mates`), a derived coordinate's port (`machinome.motion.couplings`), and
  a node package's declarations (`machinome.node.freecad.adapter`).
- Otherwise the warning is issued with the `stacklevel` that names that
  frame, so `warnings` attributes it to the author's file and line and
  Python's default filter for `FutureWarning` (action `default`, once per
  module, line and text) shows it once however often the line runs. The
  framework's precedent for a warning a maker must see is `FutureWarning`
  (`node/phase.py:218`), because Python hides `DeprecationWarning` outside
  `__main__` and test runners.

A joint written in a class body, at a declaration site (`Arbor(turn=
Revolute(..., unit='deg'))`) or as a mate's freedom (`hinge.on(pin,
Revolute(range=..., unit='deg'))`) is constructed by the author's
statement, so each warns there once; the joint the mate later installs from
it is the framework's and is silent. A declaration a project builds in its
own helper function is named at the helper's line, which is the statement
that made it. The catalogue has no subclass of a declaration kind (the
catalogue check); if one appears, its own `__init__` frames have `self` set
to the declaration and are skipped, so the warning names the line that
constructs it. Both are tested (Decision 13, item 4).

The walk runs for every construction given a string, not once per
author's line: every joint builds its coordinate port with a string, its
default included, and so do `Free` (six ports), a mate's coordinate and a
derived coordinate's port, on every construction; the framework's own
constructions are exactly those the walk ends by silencing. Each walk is a
few frames. It reads a frame's `f_code.co_varnames` first and touches
`f_locals` only for a frame that has a local `self`, since `f_locals` is a
snapshot built on each read on 3.11 and 3.12 and a proxy on 3.13 (reading
`self` is correct on all three; `requires-python` is `>=3.11`). The cost is
measured before and after (Decision 13).

Two limits are known and accepted:

- A declaration a project makes through a standard-library call that itself
  calls `__init__`, for example `dataclasses.replace(driver, ...)`, is
  named at the library's line, not the project's.
- A project that places its own modules inside the `machinome` namespace
  is treated as the framework, and its strings do not warn.

No catalogue project does either, and the framework itself never calls
`dataclasses.replace` on a declaration (checked in `simulation/driver.py`,
`simulation/state.py`, `node/qualified.py`, `node/declarative.py`, `motion/*.py` and
`simulation/enumeration.py`).

Considered:

- **`warnings.warn(..., skip_file_prefixes=...)`.** Python 3.12 and later
  only, and the dataclass's generated `__init__` has the file name
  `<string>`, which no prefix of the framework's names.
- **A context manager around each framework construction.** Five sites in
  the core and one in a node package would each have to remember it, and a
  site that forgot would warn a maker about the framework's own line.
- **The framework converting a string to a `Label` before building its own
  coordinate.** `joint.coordinate.unit` would read back a label where it
  reads back the string today; equal, but a different object in every
  assertion message that prints it, against the preservation invariant.

### 5. The defaults stay strings in this version

- `Joint.default_unit` stays `'deg'` on `Revolute` and `Orbit` and `'mm'`
  on `Prismatic` (`joints.py:961`, `:1001`, `:1088`). The default is
  applied after `_declared` has seen the argument, so it is never mistaken
  for an author's string.
- `Free(at=(0, 0, 0), angle_unit=None, length_unit=None)`: `None` stands
  for `'deg'` and `'mm'`, which `Free.__init__` then stores, so
  `pose.angle_unit` still reads `'deg'`. A parameter default `'deg'` and an
  author's `'deg'` are the same interned object and cannot be told apart,
  so the signature must change for `Free(angle_unit='deg')` to warn while
  `Free()` does not. The `joints` delta restates the requirement with the
  new signature.
- This changes what `Free(angle_unit=None)` means. Today it builds three
  rotational coordinates with no unit and reads back `None` (and
  `length_unit=None` likewise for the three translational ones); with the
  new signature `None` stands for `'deg'` (or `'mm'`), as
  `Revolute(unit=None)` already stands for its default. It is a narrow
  break, listed in the proposal; no catalogue project passes `None` to
  `Free` (the catalogue check), and a test pins the new reading.
- The mate-freedom fallback `or 'deg'` (`mates.py:372`) and the clock's
  `unit = 's'` stay.

So what a default reads back is unchanged: `freedom.unit == 'deg'`
(asserted by catalogue tests) and `isinstance(joint.unit, str)` still
hold. The framework writes no `Label` of its own in this version. The next
version, which refuses strings, is where a default becomes a `Label` (and
`.unit` of a defaulted joint reads back `Label('deg')`), and where a
label's equality with a string of the same text is removed with the string
defaults (Decision 2); the ADR records both.

Considered: **the defaults as `Label`s now.** Equal by Decision 2, but
`repr`, `type` and `isinstance(..., str)` of every defaulted joint's unit
would change in this version for every project, which is exactly what the
preservation invariant forbids.

### 6. The three comparisons need no edit, and are proven

`couplings._shared_domain`, `constraints.py:61` and `mechanical.py:101`
compare with `!=`, which Decision 2 makes a comparison of texts whichever
side is a string. The refusal texts format the unit with `'{unit}'`, which
prints a label's text. So the three sites are not edited; tests prove each
with a label on either side, with the same refusal text a string gives.
`_shared_domain` keeps the last stated term's object as the derived
coordinate's unit, a string or a label of the same text; it is published
and printed as text either way.

The refusal messages stay as they are, "Convert with a relation, whose
ratio is the conversion" included: the preservation invariant covers their
text. The single exception in this change is the mate-freedom refusal,
which is not about a unit and whose example drops `unit=` (Decision 11). The real-units change revisits that sentence, since there a derived
coordinate converts.

### 7. Publishing a label publishes its text

A private `_published(unit)` in `machinome/units/label.py` returns `None`
for `None`, the text of a label, and a string as it is. It is called at the
three publication sites: `drivers_table` for `'unit'` (so `states_table`
too), `_declared_coordinates` (`program.py:3953`, so
`_published_coordinates` and `_checked_input` read text) and the clocked
bound's `'unit'` (`clocked.py:2035`). So a published `unit` is a string or
`null`, the viewer's check is met, and for a string-written model the
bytes are what they were. The identity listing (`program.py:2939`) and
every message format the unit through an f-string, which prints the text,
so a running program's identity is unchanged too.

Considered: **a `default=` hook on `json.dumps`.** The documents are dumped
in several places (`builder.py:711`, `:829`, `export.py:293`), and a hook
would hide the one conversion in the encoder of every one of them.
**`str(unit)` at each site.** Works, but `_published` is the one name the
real-units change will revisit.

### 8. An empty string

`unit=''` stays a string, keeps working and publishes `''`, as the two
catalogue lines need; `Label('')` is refused (ruling). Its warning cannot
be the approved form, which would tell the author to write the refused
`Label('')`. Drafted here, not seen by the pilot:

- for a `Driver`, a `State` or a port, whose default is no unit:

      simulation/spiderbot.py:283: FutureWarning: unit='' is an empty
      string. Leave unit out to show no unit. A string will be refused in
      the next version.

- for a joint or `Free`, whose default is a unit (no catalogue line):

      simulation/arm.py:12: FutureWarning: unit='' is an empty string.
      Leave unit out to show 'deg', the default of a Revolute, or write
      unit=units.label.Label('...'). A string will be refused in the next
      version.

Following the first, a project's published `unit` becomes `null` instead of
`''`: the viewer then drops a trailing space after the readout and the
`()` from its accessible label. That is the project's migration, not this
change.

### 9. A unit of any other type is refused where it is written

Today `unit=` accepts anything and a non-string surfaces, if ever, as a
`json.dumps` failure at a build. It is refused at the declaration with
`TypeError` (Decision 3), the framework's kind for a wrong declaration
argument (`Free()`'s refusal, `joints.py:1289`; `Layer`). No framework
caller passes another type, and the catalogue check found no project that
does, so nothing that works today breaks. A test asserts the refusal for
each declaration kind.

### 10. One warning per string, per line

"One per source line" is read as Python's own deduplication: a line that
runs many times shows its warning once. A line that writes two strings
shows two warnings, each naming its keyword: `Free(angle_unit='deg',
length_unit='mm')` gives `angle_unit='deg' is a string. Write
angle_unit=units.label.Label('deg') ...` and the same for `length_unit`,
the approved form with the keyword the author wrote. Folding both into one
message would be a third wording the pilot has not seen.

### 11. The framework stops writing and teaching the string

- **Source.** The docstrings in `joints.py` and `node/flexible.py` and the
  molejo node's docstring write `Label`s or drop a joint's default; the
  FreeCAD adapter writes `RotationalPort(unit=Label('deg'))` and drops
  `unit='deg'` from the `Revolute` it builds, which is its default. One
  refusal text changes: the mate-freedom refusal (`mates.py:607-609`) shows
  `Revolute(range=(lo, hi))` and `Prismatic(axis=(x, y, z), range=(lo,
  hi))` without `unit=`, which restated the defaults. It is not a refusal
  about a unit and no test pins its text; leaving it would have the
  framework's own message teach the deprecated spelling. Every other
  refusal keeps its text.
- **Tests.** The framework's tests write `Label`s, or drop a joint's `unit`
  where it restates the default (`'deg'` on `Revolute` and `Orbit`, `'mm'`
  on `Prismatic`, `Free`'s two). Tests that exercise the string on purpose
  keep it and assert its warning. In the ten test modules that bind `units`
  as a class attribute, `from machinome.units.label import Label` is the
  import, since a class body that binds `units` cannot read the module
  through that name on its later lines. The mechanics and movie tests and
  the viewer's fixture are moved the same way. Requirement: the whole core
  suite runs with no unit-string `FutureWarning` outside tests that assert
  it.
- **The manual.** Every page and example module that writes a unit or
  describes one: `tutorial/02-input.rst` (the first unit a reader meets:
  "its unit is what the readout shows" becomes the label, printed and
  never converted, and the import), the tutorial's counter modules,
  `start/first-machine.rst`, `concepts/values.rst` ("a unit-tagged value
  slot"), `concepts/joints.rst` (the signatures, "the coordinate on the
  palm is a length, in 'mm' unless the freedom states a unit", "range=(lo,
  hi) in unit"), `concepts/relations.rst` (a derived coordinate takes its
  label from its terms; two different labels are refused; nothing is
  converted), `concepts/clocked.rst`, `concepts/rest-and-motion.rst`,
  `concepts/running.rst`, the how-tos that write a unit
  (`fusion`, `flexible-parts`, `give-a-model-its-app`,
  `freecad-assemblies`, `mechanism-formulas/slider_crank.py`), and
  `reference/api.rst`, which gains a section on `Label` beside `Layer` and
  `App`. Following `skills/write-the-manual`: the change is folded into
  the page that owns the subject, the examples use the public contract,
  and the tutorial modules stay built by `tests/test_tutorial_counter.py`.
  `tutorial/counter/c09_clocked.py` binds `units` in its class body, so it
  is where the manual shows `from machinome.units.label import Label`.
  ADRs, release notes and the released sections of the changelog are
  history and keep their spelling. `project/upgrading.rst` is organised by
  released version and is not edited: the move is recorded in the
  changelog's `Unreleased` section and named by the warning itself, and
  the next release's upgrading section carries it. `project/status.rst` is
  not edited, as by the last three changes (its released-status test is
  red on the base for "current source").
- **The shop skills.** `machinome-api/SKILL.md` documents `unit=` as a
  label on every signature that takes one, `units.label.Label` and its
  import, the deprecated string and its warning, the empty-string case,
  the refusal of another type, and `Free`'s `None` defaults; its examples
  and `machinome/SKILL.md`'s write `Label`s or drop a joint's default.
- **Records.** One `Unreleased` bullet each in `HISTORY.rst` and
  `docs/project/changelog.rst`. In `workflow/ongoing/units.md`, turn 1 is
  marked implemented with the change's name and date, and the
  `SignalPort(unit='')` correction to "The words that are not units" is
  recorded; the plan stays in `ongoing/` for turn 2.

### 12. The spec deltas

A new capability, `units`, holds what this change makes true; turns 2 and
later add to it. Of the baseline specs, only `joints`' `Free` requirement
states something this change makes false (its signature), and it is
restated. `ports` already calls the unit "a `unit` label", `joints` says
"`unit` SHALL be the label the coordinate carries", and `export` publishes
`unit` "verbatim", which `units` makes precise for a label (its text). The
`mates` statement that a mate's coordinate is `'deg'` or `'mm'` when it
states none holds. The scenarios across `joints`, `mates`, `ports`,
`simulation`, `couplings`, `declarative-nodes` and `export` that spell
`unit='deg'` describe behaviour this version keeps, so they are not
rewritten here.

### 13. The proof

Red first, each test run before any source edit and failing for its own
reason:

1. The package: `machinome.units.label.Label` resolves; `machinome.units`
   loads `label` and exports no other name (`AttributeError` for `Label`);
   `label` imports no machinome module (a fresh-interpreter probe,
   `tests/import_probe.py`); the wheel ships both files.
2. `Label`: equality and hash with labels and strings, the string on
   either side (`'deg' == Label('deg')`, `Label('deg') == 'deg'`, and both
   `!=`), a `set` and a `dict` holding both spellings as one entry, `str`,
   `repr`, frozen, copy, deepcopy, pickle, `TypeError` for `''`, `None`,
   `3`.
3. Each declaration kind accepts a `Label`, reads it back, its coordinates
   carry it, and no warning is issued; the defaults read back as strings
   with no warning, `Free(angle_unit=None, length_unit=None)` reading back
   `'deg'` and `'mm'` with its coordinates carrying them; a unit of another
   type is refused naming the kind.
4. The warning, per declaration kind (a `Driver`, a `State`, `Port`, each
   port kind, `Revolute`, `Prismatic`, `Orbit`, a joint at a declaration
   site, a `Revolute` and a `Prismatic` mate freedom, `Free`'s two
   keywords): exactly one `FutureWarning` per string, its `filename` the
   test module and its `lineno` the declaration's line, the exact approved
   text, and none from the framework's constructions; a declaration a
   project helper function builds from a string argument, named at the
   helper's line; a project subclass of `Revolute` with its own `__init__`,
   named at the line that constructs it; a line run twice under the
   default filters shows one; the two empty-string wordings.
5. Comparisons: a derived coordinate over `Label('deg')` and `'degrees'`
   refused with the string case's exact text; `'deg'` with `Label('deg')`
   accepted; the inherited constraint and the bound read likewise.
6. Publication and readouts: a label publishes its text in the `drivers`
   and `states` tables, `program.coordinates` and `clocked.bounds`; a range
   refusal and a stop report print the same text for a label and a string;
   a running program's identity is the same for both.
7. The preservation invariant: one test module declares a posed root with
   drivers, ports and joints, a running root whose bank holds joint
   coordinates (a `Revolute`, a `Prismatic`, an `Orbit`, a `Free`, a mate),
   and a clocked root with states and a bounded joint, each twice, once
   with strings and once with `Label`s of the same texts, and asserts each
   pair of documents byte-identical. Beside it, a scratch script (not
   committed, since a document is derived from code) serializes the
   string-written roots at the base and after the change and records both
   SHA-256 digests per document in `evidence.md`; they must be equal.

Then: the whole core suite on the bench's venv at the base and after,
compared test by test; the after-run with `-W
"error:unit=:FutureWarning" -W "error:angle_unit=:FutureWarning" -W
"error:length_unit=:FutureWarning"`, so a unit string left in a test not
asserting it fails (a test that asserts the warning installs its own
filter); the mechanics, movie, viewer, FreeCAD-node and studio suites the
edits touch; `tests/test_docs_structure.py`,
`tests/test_tutorial_counter.py` and the strict manual build; a search for
unit string literals over the manual, the docstrings and the two skills
(the `user-documentation` scenario); flake8 compared with the base; and the
catalogue check repeated.

The cost of the frame rule, before and after: the wall time of importing
`tests/running_project/machine.py`, the most declaration-heavy module under
`tests/`, in a fresh interpreter (the median of several runs), recorded in
`evidence.md`; and the existing tests of the `cli-startup-cost` and
`source-closure-cost` capabilities green.

The base load of the catalogue has already been taken by the orchestrator
(the workspace conversation) with
`/home/asa/devel/machinome/scripts/load-projects --bench <pkg> --python
<bench>/.venv/bin/python`, `--bench` naming the package directory, not the
worktree root. At the stop before archiving, the orchestrator runs it again
after the change, compares the outcome row by row, and photographs the
viewer's driver panel of a model that writes a label and one that writes a
string; the applier records both comparisons in `evidence.md`. Beside the
preservation test of item 7, this is the before/after obligation for the
catalogue: each model's outcome the same, the only new output the
`FutureWarning`s of its unit-string lines.

### 14. After implementation

One ADR in `docs/adrs/NODE/`, the next free number at that time (the
highest on the base is 204): a unit is a label, `units.label.Label`, the
string its deprecated spelling; the check at the declaration and the
frame rule, with its two known limits (Decision 4); defaults staying
strings until strings are refused; a label's equality with a string of the
same text, which holds only while a string is the deprecated spelling and
is removed with the string defaults by the version that refuses strings;
publication as text. `docs/architecture.md`: the ports paragraph ("carrying domain,
unit, direction", line 850), the driver paragraph (line 1294) and the
drivers table paragraph (line 2962) say the unit is a label, published as
its text. ADR-056 gains a dated note under "Unit-story unification" that
the unit is a label (this change) and that sizes are turn 2's.

## Risks / Trade-offs

- [The frame rule misattributes a warning, or silences an author's
  string] → One test per declaration kind checks file and line, and the
  framework's constructions are counted silent; the catalogue holds no
  subclass of a declaration kind.
- [A label reaches a publication path not listed in Decision 7, and a
  build fails in `json.dumps`] → The label-written roots of the
  preservation test cover all three document kinds; a search for `.unit`
  under `machinome/` found no other path at the base (the studio, the
  movie and the viewer's Python read documents, not declarations).
- [`machinome develop` and the studio import a project anew on each source
  generation, a fresh module, so its warnings show again after each edit]
  → Accepted: it is what Python does for a re-imported module, and it is
  the project's own line each time.
- [A catalogue test that counts every `FutureWarning` during a build now
  sees more] → Python's default filters and the build are unchanged; the
  caller's `load-projects` run compares outcomes row by row.
- [Ten framework test modules and one tutorial module bind `units` in a
  class body] → They import `Label` from its module (Decision 11).
- [Adding an import to a tutorial module shifts a `:lines:` range] →
  `tutorial/06-fit.rst` and `07-scenario.rst` include by line range; their
  modules write no unit, so none should move; the strict manual build and
  `test_tutorial_counter.py` check it.
- [Import cost: `machinome.motion.ports` now imports `machinome.units` and
  `machinome.units.label`] → Both are standard-library only;
  `tests/test_joints.py` and `tests/test_couplings.py` pin costs relative to
  `ports`, and `tests/test_motion_package.py` pins only `machinome.motion`,
  which imports neither.
- [`Free`'s signature changes from `'deg'`/`'mm'` to `None`] → What it
  reads back does not, except for an explicit `None`, which now reads back
  the default (Decision 5) and which no catalogue project writes; the API
  reference and the skill show the new signature.
- [The frame rule costs time on every construction given a string, the
  framework's own included] → It reads `co_varnames` before `f_locals`, and
  the import time of a declaration-heavy module and the start-up-cost
  tests are compared before and after (Decision 13).

## Migration Plan

None for projects in this change: every project keeps working, and sees
one `FutureWarning` per unit-string line until it is migrated, each in its
own repository, by writing `Label`s or dropping a joint's default.
Rollback is reverting the change; nothing on disk depends on it, and no
document changes.

## Open Questions

For the pilot:

- The two empty-string wordings in Decision 8.
- That `Free` with both units as strings on one line shows two warnings
  (Decision 10).
- That the mate-freedom refusal's example drops `unit=` (Decision 11), the
  one refusal text this change edits.

The three were reported to the pilot on 13 December 2026, before the
planning commit, as proceeding as proposed unless he says otherwise.

## Review before the planning commit

The pilot ordered the implementation on 13 December 2026 ("approve the
warning and the proposals. real units still go ahead. If you have
everything, implement using the opus subagent discipline"): an Opus
subagent proposes and applies, the repository agent (the orchestrator)
reviews. The orchestrator read the proposal, the design, the three spec
deltas and the tasks. Its rulings, made under that delegation and not by
the pilot's own reading:

1. The scope is turn 1 of `units.md` alone, the label. Real units wait for
   the pilot's rulings on how a real unit meets a label and a default.
2. The design stands: the package and its one module, the label equal by
   text, one check where each declaration is made, the frame rule for the
   author's line, defaults staying strings, publication as text, the
   refusal of another type.
3. A label equal to a string of the same text is accepted as part of the
   deprecated spelling, on the condition the record states its end: the
   version that refuses strings removes it.
4. The first draft's last requirement claimed every observable "unchanged
   from before this capability" and carried a scenario about the project
   catalogue. A baseline spec states durable behaviour, so it was rewritten
   as the indistinguishability of a string and its label, and the
   before-and-after obligations were kept in the proof and the evidence.
5. `Free(angle_unit=None)` changing meaning, and the one refusal text that
   changes, are named as the two narrow departures instead of being covered
   by a claim that nothing changes.
6. The cost of the frame rule was misstated as paid once per author line.
   It is paid on every construction given a string, the framework's own
   included, and is measured before and after.
7. The orchestrator checked the catalogue itself: no project turns warnings
   into errors, none writes `Free(angle_unit=None)`, and the framework never
   rebuilds a declaration through `dataclasses.replace`.
8. The applier stops once, before archiving and before the implementation
   commit. The orchestrator runs the catalogue load and photographs the
   driver panel at that stop; the base load is already taken.
