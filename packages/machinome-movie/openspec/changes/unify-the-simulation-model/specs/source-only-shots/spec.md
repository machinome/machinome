## REMOVED Requirements

### Requirement: A code shot may show source without a competing model view

**Reason**: `layout: source-only` was a field of a YAML episode's code shot,
drawn in the shipped set `source-only`. The YAML form of a film is removed
(ruling 3 of 21 December 2026), and the set with it.

**Migration**: A movie shows source alone by placing only its `source`
element in a shot's set, the shipped `frame` (its `stage`) or a set the
project declares, with the same typing and emphasis.

### Requirement: The opt-in leaves all default layouts unchanged

**Reason**: It held the other shots of a YAML episode to the sets `paper`
and `paper-split`. The YAML form of a film is removed (ruling 3 of
21 December 2026).

**Migration**: None: in a movie every shot names its own set and places its
own elements.

### Requirement: A source-only declaration cannot hide an incompatible cue

**Reason**: It refused `layout: source-only` outside format 0.4, without
`code`, or beside a YAML shot's annotations, highlights or pictures. The
YAML form of a film is removed (ruling 3 of 21 December 2026).

**Migration**: None: a movie's shot draws only the elements it places, and
a cue on an element it does not place is refused (`movie-document`,
"Elements act on cue").

### Requirement: Source-only pictures remain visible, fitted and reproducible

**Reason**: Its proofs were those of the `source-only` set of a YAML
episode. The YAML form of a film is removed (ruling 3 of 21 December 2026).

**Migration**: A movie's source panel is proved visible and fitted in its
slot as every source panel is (`narrated-source-scenes`, "Source on screen
is authentic"), and its frames are reproducible (`movie-document`, "A frame
is a pure function of the resolved document and video time").

### Requirement: Each side of a join keeps its own shot layout

**Reason**: It described joins into and out of a YAML episode's
`source-only` shot. The YAML form of a film is removed (ruling 3 of
21 December 2026).

**Migration**: None: each shot of a movie is drawn in its own set through
every join (`shot-transitions`).
