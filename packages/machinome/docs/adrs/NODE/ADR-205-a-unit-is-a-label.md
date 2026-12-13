# ADR-205: A Unit Is a Label, `units.label.Label`, and a String Is Its Deprecated Spelling

**Status:** Accepted (extracted after implementation; the label, its
equality and its warning approved by the pilot on 13 December 2026, the
remaining decisions ratified by the repository agent under the pilot's
delegation of that day, not by the pilot's own reading)
**Date:** 2026-12-13
**Change:** [`write-a-unit-as-a-label`](../../../openspec/changes/archive/2026-12-13-write-a-unit-as-a-label/)
**Related to:**
- [ADR-056: Signals, drivers, ports and stepped simulation](ADR-056-signals-drivers-ports-and-stepped-simulation.md) — introduced `unit` as metadata for the generated panel; its "Unit-story unification" note points here
- [ADR-201: A layer is defined once](ADR-201-a-layer-is-defined-once-and-declared-on-node-classes-as-layers.md) — the frozen-dataclass value with one address that `Label` follows
- [ADR-203: A model's app is an `App` object](../BUILD/ADR-203-a-model-s-app-is-an-app-object-found-by-its-type.md) — a module importing nothing of machinome, its form checked where it is made

## Context

`unit=` on `Driver`, `State`, the port kinds, `Revolute`, `Prismatic` and
`Orbit`, and `angle_unit=`/`length_unit=` on `Free`, was free text. The
framework printed it beside a number, published it in the documents,
compared its spelling in three places (a derived coordinate's terms, an
inherited constraint, a bound's read) and converted nothing. On
13 December 2026 the pilot ordered magic strings eliminated, concluded
from the photographed driver panel that a unit is a label, and ordered
that the label get a type, `units.label.Label('whatever')`, preserving
everything that works today (`workflow/ongoing/units.md`, "What the pilot
ruled", "The label", turn 1). The catalogue writes about 5,300 unit lines;
none may break.

## Considered Options

For the type:

1. **A frozen dataclass `Label(text)` in `machinome.units.label`, equal
   to a label of the same text and, while strings are accepted, to a
   string of the same text, hashing as that text** (chosen)
2. `Label` a subclass of `str`: nothing to change anywhere, but a string
   could never be refused by type later, a label would carry every string
   method, and `json.dumps` would publish it implicitly
3. Equality between labels only, the three comparison sites normalising:
   `driver.unit == Label('digit')` false for a string-written driver,
   against the ruling that a test may compare the two

For where a string is noticed:

1. **One check where each declaration is made, `_declared`, called from
   `Port.__init__`, `Joint.__init__`, `Free.__init__` and the
   `__post_init__` of `Driver` and `State`** (chosen)
2. A check at each publication or comparison site: the warning would
   name the framework and a wrong type would surface late, in a build

For which line the warning names:

1. **The first frame outside the declaration's own construction — every
   frame whose local `self` is the declaration — and no warning when that
   frame is in a `machinome` module** (chosen)
2. Fixed `stacklevel`s: the frames between author and check differ by
   kind (`Revolute` → `_MateFreedom.__init__` → `Joint.__init__`; a
   dataclass's generated `__init__` → `__post_init__`)
3. `warnings.warn(skip_file_prefixes=...)`: Python 3.12 only, and the
   dataclass's generated `__init__` has the file name `<string>`
4. A context manager around each framework construction, which every
   site would have to remember

For the defaults:

1. **They stay the strings `'deg'` and `'mm'` in this version; `Free`'s
   signature takes `None` for them** (chosen)
2. Labels now: `repr`, `type` and `isinstance(..., str)` of every
   defaulted joint's unit would change for every project in a version
   that promises nothing changes

## Decision

- `machinome.units` is a package grouped by submodule. It loads
  `machinome.units.label` and exports no name of its own, so
  `units.label.Label` is the one address and `machinome.units.Label` is an
  `AttributeError`. `machinome.units.label` imports only the standard
  library: it is on the import path of every module that declares a unit.
- `Label(text)` is a frozen dataclass; `text` is a non-empty `str`, and
  anything else, `''` included, is `TypeError` where the label is made.
  It prints as its text and its `repr` is `Label('<text>')`. Two labels of
  the same text are equal. While a string is the deprecated spelling, a
  label also equals a string of the same text from either side and
  hashes as it; the version that refuses strings removes that equality
  together with the string defaults.
- Every declaration that takes a unit takes a `Label`, a string or
  `None`, stores what was written, and reads it back unchanged. A unit of
  any other type is refused with `TypeError` naming the kind, the keyword
  and the value.
- A string warns once per line, with `FutureWarning`, in the approved
  second form (`unit='digit' is a string. Write
  unit=units.label.Label('digit') to keep it as the label it is. A string
  will be refused in the next version.`), and an empty string in its own
  wording, saying to leave the unit out. The warning names the first frame
  outside the declaration's own construction; a construction in a
  `machinome` module — a joint's port, `Free`'s six, a mate's coordinate
  and installed joint, a derived coordinate's port, a node package's
  declaration — does not warn. Two limits are accepted: a declaration a
  standard-library call constructs (`dataclasses.replace`) is named at that
  library's line, and a project module placed in the `machinome`
  namespace counts as the framework. The walk reads `co_varnames` before
  `f_locals`.
- The joints' defaults stay `'deg'` on `Revolute` and `Orbit` and `'mm'`
  on `Prismatic`, applied after the check. `Free(at=(0, 0, 0),
  angle_unit=None, length_unit=None)` stores `'deg'` and `'mm'` for
  `None`; an explicit `None` therefore reads back the default, as
  `Revolute(unit=None)` already did.
- The three comparisons are unchanged: they compare with `!=`, which the
  label's equality makes a comparison of texts, and their refusals print
  a label's text where a string printed itself.
- Publication goes through `_published(unit)`: a label's text, a string
  as it is, `None` as `null`, at the `drivers` and `states` tables, a
  running program's declared coordinates and a clocked bound. A string
  model and the same model written with labels publish byte-identical
  documents, refuse the same declarations with the same texts, and
  digest to the same program identity.

## Consequences

- Every catalogue project keeps working, and sees one `FutureWarning` per
  unit-string line until it is migrated in its own repository; no
  document, document version or viewer file changes.
- `Free(angle_unit=None)` and `Free(length_unit=None)` change meaning (no
  catalogue project writes either), and a unit that is neither a string, a
  label nor `None` is refused where before it failed, if ever, in
  `json.dumps`.
- The framework's own source, tests, manual and shop skills write labels,
  or drop a joint's default; the one refusal text changed is the
  mate-freedom refusal's example, which no longer restates the defaults.
- The check is paid on every construction given a string, the
  framework's own included; the import time of the most
  declaration-heavy test module was measured before and after
  (`evidence.md`).
- Turn 2 (`units.angle`, real units) meets a label that is never
  converted and defaults that are strings; the version that refuses
  strings makes the defaults labels and removes a label's equality with a
  string.
