## Context

The framework's `choose-by-a-condition` design is the authority for the function, its published form `(C ? A : B)` with `C` always a comparison, version 15, the corpora and the scratch model (`packages/machinome/tests/when_project/`). Read on the bench at `48df50d7`:

- `src/expressions.ts`: jokenizer parses `?:`; `build` interns a `ternary` node (403-410); `compute` evaluates only the chosen child (895-897); `freeNames`, `structureOf` and `inspectProfile` know the kind. The flat pass covers no ternary and its comment states nothing it covers throws (942-1005). `PathValue` refuses a ternary with `UnsupportedPathNode` (2236-2237, 2271-2274); `run/jumps.ts` (473, 1511, 1539) and `run/run.ts` (883) catch it and evaluate through `evaluateExpression`, the walk. `run/jumps.ts` 391 and `run/trajectory.ts` 92 already admit a ternary among the kinds of their closed-form checks. Law values are checked finite (`run/program.ts` 49-57).
- Version handling: `package.json` declares API 32 and versions 1 to 14; `viewer.ts` tests `document.version === 14` twice (2886, 2911) and classifies a program by `version >= 5 && version < 14` (4006); `capture.py`'s `carries_clocked` and `carries_program` test `version == 14` (76, 105). `color.ts` refuses a colour choice below 14.
- JavaScript reads not-a-number as false, OpenSCAD and Python as true; every runtime reads a comparison with it alike. The producer publishes only comparisons as conditions, so the ternary's JavaScript truth never meets a bare number.

## Goals / Non-Goals

**Goals.** Read version 15 with the same payload rule as 14; refuse a conditional a document does not declare; prove, through the producer's fixtures and corpora and the shipped bundle, that every evaluator of the viewer honours the conditional.

**Non-goals.** Teaching `PathValue` the ternary (the fallback is correct; it is measured when a project's bounds are written with `when`); a new colour form; any handle, option or type change; normalizing the truth of a bare number in the ternary (the producer never publishes one).

## Decisions

### 1. From version 14 on, the payload says the kind

`viewer.ts`'s two `version === 14` become `version >= 14`, and the program test becomes `(version >= 5 && version < 14) || program !== undefined`; `capture.py` likewise. Version 8's rule (clocked by number) and the floors below 14 are untouched. Considered: listing 15 beside 14 (each later content gate would repeat the edit; every gate from 14 on adds content to every kind).

### 2. A conditional below 15 is refused

Where the document's expressions are walked before rendering (`assertRenderable`'s pass through `freeVariables`), a document whose `version` is below 15 and one of whose expressions (operations, flexible parameters, colour conditions, `bindings`, program and clocked expressions) builds a `ternary` node is refused, naming the version and the expression, truncated. The test is on the interned node kind, not on the text, so a `?` cannot be miscounted. Why refuse: the version is the producer's statement of what a reader needs; a reader that accepted the syntax without it would make the gate mean nothing, and the colour gate refuses the same way.

### 3. API 33, versions 1 to 15

`package.json` moves both; `version.test.ts`, `tests/test_documentation.py` and the framework's `docs/conf.py` (`source_viewer_api`, `source_document_versions`, written by the framework change) follow.

### 4. The evaluators stay as they are, and the fixtures pin them

No evaluator's source changes. The regenerated `parity-fixture.json` carries the framework's conditional tree (both sides, nested, a condition that is not a comparison published as `!= 0`, a side's subexpression in `bindings`); `running-corpus.json` and `clocked-corpus.json` carry the conditional law, bound and the seat bench. `src/conditional.test.ts` adds what a producer value cannot pin (the framework design, Decision 9): a side not chosen that divides by zero or takes the square root of a negative, directly and through `bindings`, through `evalExpr` and through a pose of a table large enough for the flat pass (`FLAT_PASS.minimumBindings` lowered as the existing flat-pass tests do), and a nested conditional in a side and in a condition.

### 5. Browser proof on standard exports

`tests/fixtures/conditional/` holds the framework scratch model's `Bench` and `Lamp` exported by `export_node(widget=False)`, with a receipt as `tests/fixtures/state-color/` has, produced by a script beside the framework's model. `tests/test_conditional_document.py` checks the receipt, the version (15) and the kind by payload, then mounts each in the shipped bundle: the bench slid with the lever down and lifted, stops and positions compared with the receipt's producer values; the lamp switched off, on, off, its `assembly().color` and a pixel of the glass compared with the two colours. Timings, if any are taken, are software rendering.

## Risks / Trade-offs

- [The path evaluator's fallback is slower for a ternary] → correct results; a project whose many bounds use `when` is measured when it moves, not here.
- [JavaScript's truth of not-a-number differs] → the producer never publishes a bare number as a condition; the parity fixture's non-comparison case pins the published `!= 0`.
- [Every later content gate meets the `>= 14` rule] → that is its purpose; a gate that changed execution would be a new decision.

## Tests that go red

`src/version.test.ts` (32, versions to 14), `src/parity-fixture.test.ts` (451 cases), the running and clocked corpus replays (new machines), `tests/test_documentation.py` (API 32 pins), and, before Decisions 1 and 2, the new tests for their stated reasons.
