# ADR-208: A Conditional Is the Language's Own `?:`, and Only Its Chosen Side Counts

**Status:** Accepted (at the review of the implementation on 20 December
2026 by the orchestrating agent of the materials campaign, under the
pilot's order of the campaign; an agent's review, not a human reading of
the finished text. The interface was ruled by the pilot on 19 December
2026; every other decision below was made by agents under that delegated
review, as "Review" says)
**Date:** 2026-12-20
**Change:** [`choose-by-a-condition`](../../../openspec/changes/archive/2026-12-20-choose-by-a-condition/), with the viewer's companion [`read-a-conditional`](../../../../machinome-viewer/openspec/changes/archive/2026-12-20-read-a-conditional/)
**Related to:**
- [ADR-022: Cross-runtime degree-trig parity](ADR-022-cross-runtime-degree-trig-parity-for-t-expressions.md) — every runtime computes a published expression alike; the conditional joins the vocabulary the corpus must cover
- [ADR-076: Mechanism laws as compositions over expression math](ADR-076-mechanism-laws-as-compositions-over-expression-math.md) — a law is written in `machinome.math`, where `when` is added
- [ADR-080: A shared subexpression is named once](../EXPORT/ADR-080-a-shared-subexpression-is-named-once.md) — a side's subexpression is shared through `bindings` like any other
- [ADR-111: A conformance corpus is the contract between the two runtimes](../EXPORT/ADR-111-a-conformance-corpus-is-the-contract-between-the-two-runtimes.md) — the running and clocked corpora carry the conditional
- [ADR-170: The core's symbolic value is its own type](ADR-170-the-core-s-symbolic-value-is-its-own-type.md) — the new node kind of `GraphValue`, and the truth refusal that now names `when`
- [ADR-197: A state color is presentation on the existing body](../EXPORT/ADR-197-a-state-color-is-presentation-on-the-existing-body.md) — the colour choice `when` makes, and `color_when` deprecated

## Context and Problem Statement

The Pobeda car (`pobeda-car-1955` in the catalogue's
`engines-reconstruction` repository), the originating project of the
materials campaign, states every numeric branch by multiplying by a
comparison inside a `Bound`: its front bench is held where it stands until
the lever is lifted, `x + (-TRAVEL - x) * (h >= 1)`; its gear selector's
limits apply in one gate only, `-24 * (g <= 0)`; its hand-brake lever is
`held * (t < 1)`. Its lamps choose their colour by state with
`color_when`. The marble machine and the Vandercook press of the catalogue
use the same idiom. A product with a comparison is not a branch: the side
not wanted is still computed and still counts, so a side that is not a
number makes the result not a number. The campaign's third cycle chooses a
part's material by state and needs one generic way to choose.

The pilot ruled on 19 December 2026: "let's use when then. color_when
becomes deprecated, warns and wraps when." Its form: "no on off named
paremeters, just ordered parameters, like a ? : in javascript. when
condition, something, otherwise." Its kind: "we just get the type of the
second and third parameters (that need to be the same or compatible)". He
accepted, as proposed to him, that it is imported from `machinome.math`.

## Decision Drivers

- One function, as ruled, with nothing a developer writes beyond it.
- One published form that the framework, the browser viewer and OpenSCAD
  each read and evaluate alike, choosing one side.
- No document that does not use the conditional changes its version or a
  byte; `color_when`'s models publish what they published.
- An engine that cannot honour a conditional refuses it by name when the
  machine is built, never integrates it wrongly.

## Considered Options

1. **OpenSCAD's own `(C ? A : B)`, `C` always a comparison** (chosen)
2. A call `when(c, a, b)` listed among the emitted builtins
3. Compiling the choice to the multiplication by a comparison
4. The domain-limited functions giving not-a-number in plain Python (the
   design's Decision 6, struck by the review of the proposal)
5. Planning a jump inside a side of a conditional
6. Reading, for a block's order, only the side chosen on each piece
7. Refusing a non-finite plain-number condition, as `color_when` does

## Decision Outcome

**The function.** `machinome.math.when(condition, something, otherwise,
/)`, the three parameters positional only, in `__all__`, not in
`SYMBOLIC_BUILTINS` (the conditional is not a call). A condition is true
when it is not zero, so a NaN or an infinity chooses `something`. A
`bool` or a real number decides at once and the chosen argument is
returned itself; a symbolic condition returns a new `GraphValue` over a
node of kind `when`, and its truth is never asked. A declared parameter or
formula is refused as a condition with `TypeError`, in the words its
comparison already uses.

**The kinds**, taken from `something` and `otherwise` and checked before
the condition: two numbers (not `bool`) or symbolic scalars, mixed; two
declared quantities or formulas, or one and a plain number, of equal
dimensions or either unchecked, the rule of a sum (`DimensionError`
otherwise), chosen by a plain condition only; two six-digit `#RRGGBB`
strings, giving the chosen string or, under a symbolic condition,
`color._ColorChoice`, `color_when`'s own object. Anything else, a `bool`,
a sequence, `None` or two kinds, is refused with `TypeError`; a colour
chosen by state cannot be chosen again. The kinds beyond scalars and
declarations are found in a private ordered table that a module registers
into when it is imported; `machinome.color` is imported the first time a
string is met, so `machinome.math` costs nothing more at import, and the
materials cycle can register its kinds without `machinome.math` naming
them.

**The published form.** `(C ? A : B)`, fully parenthesized, read by the
framework's parser at the lowest precedence, right-associative. `C` is
the condition's node when it is a comparison and `(c != 0)` otherwise, or
the name of a `bindings` entry holding the comparison where it is shared.
OpenSCAD evaluates it natively; the viewer's parser already read it.
JavaScript reads not-a-number as false where OpenSCAD and Python read it
as true; a comparison is read alike by all three, so the normalization
makes the truth identical. The colour kind is not published this way: a
symbolic colour choice stays `{when, on, off}`, byte for byte.

**The evaluators.** Python's evaluation of a graph holding a `when` node
walks it again, when the plain walk fails, holding a failure instead of a
value at each node whose operation raises; a `when` node takes its chosen
child's value or failure, and the root raises the failure it holds. A
graph with no conditional takes today's code. The running engine's path
evaluator does the same, including standing values computed once per
piece. The viewer's walk was already lazy; its flat pass covers no
conditional and never throws; its path evaluator refuses a ternary and
falls back to the walk. OpenSCAD is native.

**The engines.** The condition, a comparison, is a jump of the law like
any other: located inside the tick or the request, recorded as a
crossing, and read at each piece's midpoint; on each piece the law takes
the side its branch chooses. A conditional over two affine sides is
classified affine, over a kinked side kinked; a kink level that cannot be
evaluated at a point cuts nothing there. A running law, a `Follow`
envelope or a clocked bound with a jump inside a side, a nested
conditional's condition included, is refused with `UnsupportedLaw` when
the machine is built, naming the relation or bound, its declarer, the
coordinate and the jump. A running machine's declared range bound is
evaluated at a point and its stop searched, so it admits a jump inside a
side as it admits any jump; a clocked event level keeps its rule of one
jump node, which a conditional exceeds. A commit law is evaluated at a
point and is not refused.

**The version.** A document that publishes a conditional anywhere (an
operation, a flexible parameter, a colour condition, a `bindings` entry, a
program, a clocked machine) declares 15, before the colour gate and the
execution ladder; the execution kind stays its payload's. A `when` with a
plain condition publishes only the value it chose, so every other
document keeps its version and its bytes.

**`color_when`** keeps its signature and its checks, warns with a
`FutureWarning` at its caller's line, and returns what `when(condition,
on, off)` returns. It was never released. **`SymbolicTruthError`**'s
message names `machinome.math.when(condition, something, otherwise)`
first among its remedies.

**The corpora.** The parity fixture gains a conditional tree beside the
existing ones (451 cases to 531, none moved); the running corpus a law
whose side not chosen takes the root of a negative and a range bound with
a conditional; the clocked corpus the seat bench written with `when`. Each
generator refuses to write without a conditional in a planned law or
bound.

### Why not the others

- **A call** would break every `.scad` carrying one (OpenSCAD has no such
  function), and the viewer's parser evaluates call arguments eagerly.
- **The multiplication** is what the need is to leave: the side not chosen
  counts, and its not-a-number spreads.
- **Decision 6** would have made `sqrt`, `asin`, `acos`, `floor` and `ceil`
  return not-a-number in plain Python where they raise today, for every
  model, silently; no project needs it (none of the car's lines, the marble
  machine's or the press's has a side that leaves its domain), and a
  division by zero in plain Python would still raise. Struck by the review
  of the proposal on 20 December 2026.
- **A jump inside a side** would have to be located on every piece even
  where its side is not chosen, and a level that is not a number there
  refuses the tick; honouring it needs each jump's liveness per piece in
  the partition, the self-read walk, the block selection, the clocked
  solve and their four mirrors in the viewer. No line of the car, the
  marble machine or the press has one; built when a project needs it.
- **Per-piece reads for a block's order**: the viewer's mirror of the fold
  reads a ternary as the union of its children, and a framework fold
  choosing the side would accept and order blocks the viewer refuses. The
  union is built in both; no project orders a block by a selection.
- **Refusing a non-finite condition** in Python alone would make the
  numeric face disagree with OpenSCAD, which cannot refuse; "not zero" is
  the rule every runtime computes alike once the condition is a
  comparison. `color_when` keeps its own refusal.

## What Was Measured

- **Planted faults.** Fourteen faults were planted one at a time against
  the new tests at the review of the first part of the implementation:
  eight were caught and six survived (the conditional's classification,
  the kink level that cannot be evaluated in a side, the standing snapshot
  of a piece holding a failure, each of the two places the path evaluator
  holds a failure taken alone, and the version of a document whose only
  conditional is a `bindings` entry). The follow-up gave each of the six a
  test that fails with its fault planted; all fourteen are caught.
- **The version check's cost**, on the catalogue's two largest documents:
  3 ms on the Pobeda car (2696 `bindings`) and 2 ms on the Vandercook press
  (11814).
- **OpenSCAD 2021.01** echoed, for the parity tree's cases over `$t`, the
  lamp's marker and four sides not chosen that cannot be computed (a root
  of a negative, a division by zero, an arcsine of more than one, a root
  shared through `let`), at five values of `$t`, the framework's values to
  1e-9 relative.
- **The catalogue.** The nine model roots of the catalogue whose source
  reaches a `color_when` call (the Pobeda car, two engines of one
  repository and six printing presses) publish document bodies with the
  same SHA-256 before and after the change, all version 14, and warn with
  a `FutureWarning` at the projects' own twelve calling lines; the
  Pobeda's body has the version, the 24 colour objects and the 2696
  `bindings` of its built document. A third repository's four calling
  files could not be loaded on the bench, for a reason unrelated to the
  change (its build123d lacks the sheet-metal operations).

## Consequences

- **Plain numbers.** Python computes both arguments before `when`
  receives them, as for any function, so `when(x > 0, sqrt(x), 0)` raises
  for a negative number `x`. The framework runs a model's own code on
  numbers when it poses a model at its drivers' values and when it builds
  a simulation at its starting state: a side that cannot be computed there
  refuses the model, chosen or not. A side that can be computed and gives
  not-a-number or an infinity does no harm when not chosen. In the steps
  of a running or clocked simulation, in the viewer and in OpenSCAD only
  the chosen side counts.
- A NaN or infinite condition chooses `something`, where `color_when`
  refused it.
- In a running law, a `Follow` envelope or a clocked bound a side that
  itself jumps is refused when the machine is built.
- A block of laws that read each other is ordered by what the condition
  and both sides read, whichever is chosen.
- `when` chooses between values, not which parts exist or their shape.
- The viewer's path evaluator falls back to its walk for a ternary: correct,
  and slower; not measured on a project, since none yet bounds with `when`.
- A raw text holding `?` now parses as a conditional, and the viewer
  refuses one in a document that declares less than 15. The proposal found
  none in 200 built documents of the catalogue, and the review none in the
  first 400 found under the projects' build directories.

## Review

The pilot ruled the function, its three positional parameters, its module,
the rule taking its kind from its second and third arguments, and the
deprecation of `color_when`. The published form, the condition rule,
version 15, the engines' rules and limits, the union of reads and the
corpora were decided by agents: an Opus agent proposed them, and the
orchestrating agent reviewed the proposal (striking Decision 6) and each
part of the implementation (correcting Decision 7 as built). He was told in
words that Python computes both sides when `when` is called with plain
numbers, and that this reaches a model posed at its drivers' values and a
simulation built at its starting state. This record was written after the implementation's review, at the
reviewer's decision; he has not reviewed it.

## References

- Change records: [proposal](../../../openspec/changes/archive/2026-12-20-choose-by-a-condition/proposal.md),
  [design](../../../openspec/changes/archive/2026-12-20-choose-by-a-condition/design.md),
  [evidence](../../../openspec/changes/archive/2026-12-20-choose-by-a-condition/evidence.md)
- Tests: `tests/test_when.py`, `tests/test_when_engines.py`,
  `tests/test_when_openscad.py`, `tests/expression_project/conditional.py`,
  `tests/when_project/`
