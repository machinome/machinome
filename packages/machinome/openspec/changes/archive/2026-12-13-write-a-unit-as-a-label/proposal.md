## Why

`unit=` on `Driver`, `State`, the port kinds, `Revolute`, `Prismatic` and
`Orbit`, and `angle_unit=`/`length_unit=` on `Free`, is free text: the
framework prints it beside a number and compares its spelling in three
places, and converts nothing. On 13 December 2026 the pilot ordered magic
strings eliminated, concluded from the photographed driver panel
(`30.0000 deg`, `3.0000 digit`) that a unit is a label, and ordered that
the label get a type, `units.label.Label('whatever')`, while everything that
works today keeps working. The evidence and the rulings are in
`workflow/ongoing/units.md` ("What the pilot ruled", "The finding", "The
label", "The turns"; turn 1).

This is maintainer work ordered by the pilot, not a project finding. The
catalogue it must not break states about 5,300 unit lines in 526 files of
55 projects (units.md, "Cost"); ADR-056 introduced the unit as metadata for
the generated panel.

## What Changes

- A new package `machinome.units`, grouped by submodule, and its first
  submodule `machinome.units.label` with `Label(text)`: a non-empty text
  printed beside a number and never used in a calculation. Two labels are
  equal when their text is equal, and, while a string is the deprecated
  spelling of a label, a label equals a string of the same text; the
  version that refuses strings removes that equality. `machinome.units`
  loads its submodules and exports no name of its
  own.
- Every declaration that takes a unit takes a `Label`: `unit=` on `Driver`,
  `State`, `Port`, `RotationalPort`, `TranslationalPort`, `SignalPort`,
  `Revolute`, `Prismatic`, `Orbit`, a mate's freedom, and `angle_unit=` and
  `length_unit=` on `Free`.
- A string there is the label spelled the deprecated way: it behaves as
  `Label` of the same text, `.unit` reads back the string, and a
  `FutureWarning` in the approved wording names the author's own line, once
  per line. A string is not refused in this version.
- `unit=''` keeps working and warns in its own wording (to leave `unit`
  out); `Label('')` is refused.
- **BREAKING, narrowly:** a unit that is neither `None`, a string nor a
  `Label` is refused where the declaration is made, with `TypeError`.
  Today it is accepted; no catalogue project and no framework caller passes
  one (design.md, "The catalogue check").
- `Free(angle_unit=None, length_unit=None)` in the signature, reading back
  `'deg'` and `'mm'` as before, so a default is never mistaken for an
  author's string.
- **BREAKING, narrowly:** `Free(angle_unit=None)` (or `length_unit=None`)
  changes meaning. Today it builds coordinates with no unit and reads back
  `None`; it now stands for the default and reads back `'deg'` (or
  `'mm'`), as `Revolute(unit=None)` does. No catalogue project passes
  `None` to `Free` (design.md, "The catalogue check").
- The three spelling comparisons and every publication of a unit treat a
  string and a `Label` of the same text as one label: the refusals keep
  their text, the documents keep their bytes, the viewer prints the same.
  The one refusal text that changes is the mate-freedom refusal, whose
  example drops `unit=` (design.md Decision 11).
  No document version moves and no viewer file changes.
- The framework stops writing and teaching the string: docstrings, the
  mate refusal's example, the manual's pages and examples, the studio's two
  shop skills, the framework's own tests, and the unit strings in the
  FreeCAD and molejo node packages, the mechanics and movie tests and the
  viewer's test fixture.
- Records: a changelog `Unreleased` bullet, one ADR and the architecture
  synthesis after implementation, and turn 1 of `units.md` marked done.

Out of this change: real units (`units.angle`, `units.length`,
`units.time`, `units.ratio`), any size or conversion, `number * unit`, a
port kind checking a group, and the first form of the approved warning,
which names a real unit; refusing a string; migrating any catalogue
project; any viewer source, document format or document version change;
renaming `unit=`.

## Capabilities

### New Capabilities

- `units`: the `machinome.units` package and its `label` submodule, what a
  label is, which declarations take one, the string as its deprecated
  spelling and the warning, how labels compare and publish, and that a
  string and the label of the same text are indistinguishable but for the
  warning and what `.unit` reads back.

### Modified Capabilities

- `joints`: "A free joint owns six coordinates and floats a body" states
  `Free(at=(0, 0, 0), angle_unit=None, length_unit=None)`, its two units
  labels which, left out or given as `None`, read back `'deg'` and `'mm'`.
- `user-documentation`: an added requirement that every page describing a
  unit says it is a label, printed and never converted, and that the
  manual's examples write labels.

## Impact

- New: `machinome/units/__init__.py`, `machinome/units/label.py`.
- Changed: `machinome/motion/ports.py`, `machinome/motion/joints.py`,
  `machinome/motion/mates.py` (one refusal's example),
  `machinome/simulation/driver.py`, `machinome/simulation/state.py`,
  `machinome/core/serializer.py`, `machinome/simulation/program.py`,
  `machinome/simulation/clocked.py`, docstrings in `machinome/node/
  flexible.py`. Unchanged and proven unchanged: `motion/couplings.py`,
  `motion/constraints.py`, `motion/mechanical.py` (design.md Decision 6).
- Sibling packages: `machinome-node-freecad` (`adapter.py`),
  `machinome-node-molejo` (a docstring), `machinome-mechanics`,
  `machinome-movie` and `machinome-viewer` (tests and fixtures only), and
  `machinome-studio`'s `shop-skills/machinome-api/SKILL.md` and
  `shop-skills/machinome/SKILL.md`.
- Tests: new red-first tests; about 1,045 unit-string lines in 90 test
  files move to `Label` or drop a joint's default.
- Manual: 43 lines in 18 pages and example modules, the API reference, the
  changelog; ADRs, release notes and earlier changelog entries are history
  and are not edited.
- Every catalogue project keeps working and sees one `FutureWarning` per
  unit-string line until it is migrated in its own repository.
- No dependency, lock, document format, document version or viewer API
  change; no reserved name is added to a node class.
