## ADDED Requirements

### Requirement: The manual states the app's hooks for every kind of model

The viewer's pages of the manual SHALL state, as user guidance, every name
the helper `@machinome/viewer/app` exports and, for each hook, what it
answers, when it re-renders the app and on which kind of model it refuses,
with the refusal's sentence: that the clocked machine's hook answers the
committed bank and whether a transition is being drawn, and not the layers;
that `useLayers()` answers the layers and the shown one on every model; that
`usePose()` answers a posed model's driver values and limits none to its
range; and that `usePlayer()` plays a posed model's instructions, stops one,
and lets a new play stop the one before. For `usePlayer()` it SHALL state
that a play's promise resolves to `'stopped'` when this player stopped it —
its stop, a later play, the component going away — and to `'ended'`
otherwise, a landing and a take-over from outside not told apart; that the
name it answers as playing is the instruction this call of the hook started
and that is still playing, `null` between two plays of a sequence, a play
started elsewhere not reported; and that the player belongs to the component
that called the hook, so an app calls it once and passes it down. The how-to
on a model's app SHALL say which hooks serve a posed, a clocked and a running
model, and the how-to on layers SHALL read and show them through
`useLayers()`.

#### Scenario: A maker writing an arm's app

- **WHEN** a maker writing the app of a posed model looks up the helper in the
  viewer's reference
- **THEN** the reference states `usePose()` and `usePlayer()`, what each
  answers, and that each refuses a model that is not posed, quoting the
  sentence

#### Scenario: A maker writing a sequence of moves

- **WHEN** a maker writing an app that plays moves in turn looks up
  `usePlayer()` in the viewer's reference
- **THEN** the reference says that an awaited play resolves to `'stopped'`
  when the player stopped it and to `'ended'` otherwise, and that what it
  answers as playing is `null` between two plays

#### Scenario: A maker writing layer buttons

- **WHEN** a maker follows the how-to on layers for a posed model
- **THEN** it reads the layers and the shown one with `useLayers()` and marks
  the shown button by comparing the layer with the one shown
