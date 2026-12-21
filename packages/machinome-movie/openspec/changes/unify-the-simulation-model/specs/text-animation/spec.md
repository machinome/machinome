## MODIFIED Requirements

### Requirement: A title's words appear as the narration speaks them

A title's `show` SHALL be able to reveal its words one by one as its
chapter's narration speaks them. The spoken passage SHALL be the title's
text or an explicit phrase with the same words, word for word, and it MUST
be spoken exactly once in the chapter's narration. Each word SHALL appear at
the instant the cached narration starts to say it and stay until the
title's `show` ends. Words not yet shown MUST keep their place, so the text
never reflows as words arrive. Timing MUST come from the recorded speech,
never from an estimated reading speed.

#### Scenario: Propose, inspect, correct
- **WHEN** a title "Propose. Inspect. Correct." is revealed with spoken
  timing
- **THEN** "Propose." appears on the first frame at or after the narrator
  starts saying it, "Inspect." and "Correct." join it as they are said, and
  all three stay in place until the `show` ends.

#### Scenario: A spoken alias
- **WHEN** the displayed word is "Machinome" and production speaks it as
  "machine-ohm"
- **THEN** the word appears when "machine-ohm" begins.

#### Scenario: A title spoken in a later shot of its chapter
- **WHEN** a title of *Cut and Advance* reveals "One wheel, two jobs" as spoken,
  in the second shot of its chapter
- **THEN** each word appears at its measured onset in the chapter's take,
  counted from that shot's start.

### Requirement: Spoken timing is refused when the words cannot be matched

`check`, `speech`, `preview` and `render` MUST refuse a spoken reveal,
naming the chapter, the shot and the title's `show`, when its phrase is not
in the chapter's narration or is there more than once; when the phrase's
words differ from the title's; when a displayed word cannot be spoken
(punctuation only); when the phrase is not in the chapter's recorded speech
exactly once; when the recorded timing is malformed or its words do not
follow in order; when a word is spoken a frame or more before the `show`
begins; and when a word would appear on no global output frame before the
`show` ends.

#### Scenario: Words the narrator does not say
- **WHEN** a title "Pause. Inspect. Test." is to appear as spoken, while the
  chapter's narration says "Pause it. Look inside. Test a connection."
- **THEN** `check` refuses, naming the phrase the narration does not
  contain, and the author chooses an even reveal or none.

#### Scenario: An ambiguous phrase
- **WHEN** the phrase is "the", said several times in the chapter
- **THEN** the reveal is refused as ambiguous before any frame is drawn.

#### Scenario: Speech regenerated
- **WHEN** a new take moves "Correct." past the `show`'s end
- **THEN** `speech` reports the refusal after caching the take, and `check`,
  `preview` and `render` refuse until the cue or the narration is revised.

### Requirement: Words can appear at an even pace

The author SHALL be able to reveal a title's words across a span at the
start of its `show`, with a named easing from the campaign vocabulary,
`linear` when none is named. The first word SHALL appear with the title,
each word SHALL take an equal share of the eased span, and every word SHALL
be shown once the span is over. A span longer than the `show`, and a word
that would appear on no frame, MUST be refused.

#### Scenario: Pause, inspect, test
- **WHEN** a title "Pause. Inspect. Test." shown from 6.899 s is revealed
  evenly over 2.4 seconds
- **THEN** "Pause." shows at 6.899 s, "Inspect." joins at 7.699 s and "Test." at
  8.499 s, and all three stay to the `show`'s end.

### Requirement: Measured timing never buys speech

Measured timing (spoken reveals and source emphasis) SHALL be read only from
the speech that the `speech` command has already cached for that chapter,
the same take the film's narration is mixed from. `check`, `preview` and
`render`, including a silent render, MUST NOT generate or purchase speech;
when a needed take is missing or its narration has changed, they MUST
refuse, naming the chapter and asking for the `speech` command to be run
first. A silent render MUST use the same measured timing as the narrated
film and MUST NOT substitute another timing. Movies without measured timing
MUST need no speech for `check`, `preview` or a silent render.

#### Scenario: Checked before speech exists
- **WHEN** a new movie with a spoken reveal is checked before `speech` has run
- **THEN** `check` refuses with "run the speech command first" and nothing is
  requested from the speech provider.

#### Scenario: A silent look
- **WHEN** a movie whose speech is cached is rendered with `--silent`
- **THEN** its words appear at the same frames as in the narrated render.

#### Scenario: A silent look without speech
- **WHEN** the same movie is rendered with `--silent` before `speech` has run
- **THEN** the render refuses rather than revealing the words at other instants.

### Requirement: A title with a line beneath it, fading in and out over the model

The author SHALL be able to show a title: text with an optional line beneath
it, shown for a timed interval, which MAY fade in at its start and out at its
end over a stated duration with a named easing (`smooth` when none is named).
A title SHALL be a `title` element the chapter declares, placed by a shot in
a slot of its set and shown by a `show` action; the set decides where the
slot is and how the title looks in it. The model beneath MUST keep its pose,
motion, camera and visibility exactly as the shot declares. The first frame
of a fade-in MUST show no title, and a title that has faded out MUST stay
out. Two titles of one shot MUST NOT overlap in time, fades MUST fit within
the title's interval, and a title whose text leaves the frame MUST be
refused at the frame where it does, naming the shot and time. Preview MUST
compare a fading title as authored, fully drawn and absent at the same model
and video instant; model motion between frames MUST NOT stand in for
evidence that the fade reached the pixels.

#### Scenario: The title arrives after the first sentence
- **WHEN** a shot of the turning wheel shows the title "REVOLUTIONS" from
  2.941 s with a one-second fade-in
- **THEN** the wheel keeps turning beneath it, the title is absent at 2.941 s, grows
  in over the next second, and stays until the cut.

#### Scenario: Title and line
- **WHEN** a shot shows the title "Leonardo's hydraulic sawmill" with the line
  "Digital reconstruction of a later museum interpretation" beneath it
- **THEN** both appear, fade and leave together, over the pulling-out camera.

#### Scenario: A title in the template's headline
- **WHEN** a shot of *Cut and Advance* places the title "CUT AND ADVANCE" in
  `LeonardoSplit`'s `headline` and shows it with a fade-in
- **THEN** it fades in inside the box `LeonardoSplit` draws for `headline`, in
  the type the set gives that slot, above the source panel and the view.

### Requirement: Source words light up as the narrator says them

A source panel SHALL be able to light chosen tokens of the shown excerpt as
the narrator says chosen words of a stated phrase: each token lights at the
instant its spoken word begins, the lit tokens accumulate, and all clear
together a stated hold after the phrase ends. The phrase MUST be spoken
exactly once in the chapter, each spoken word MUST occur exactly once in the
phrase, the words MUST follow the order in which they are spoken, and each
token MUST already be typed on screen when its word is spoken.

A token SHALL be an identifier or a dotted path of identifiers, bounded by
anything other than an ASCII letter, digit or underscore, a dot being a
boundary; it MAY differ from its spoken word; and it MUST occur exactly once
in the whole excerpt, on any line, or, when the emphasis names a `line`,
exactly once on that line. The source text MUST NOT change; only its tokens
are marked. Marking MUST preserve every source character and safe HTML
escaping.

#### Scenario: The waterwheel drives the crankshaft
- **WHEN** a source panel showing export-pinned `model.py` line 415 lights
  `waterwheel`, `drives` and `crankshaft` on "Here, the waterwheel drives the
  crankshaft." with a 0.9-second hold
- **THEN** `waterwheel` lights as it is said, `drives` and `crankshaft` join it as
  they are said, and all three clear together 0.9 seconds after "crankshaft." ends.

#### Scenario: A dotted token on another line
- **WHEN** a movie document's emphasis pairs the spoken "the driving pawl" with
  the token `feed.pawl.turn`, which occurs once in the excerpt, on its third
  line, typed before the phrase is spoken
- **THEN** `feed.pawl.turn` lights on that line when "driving" is spoken,
  though the emphasis names no line.

#### Scenario: A token that repeats
- **WHEN** a movie document's emphasis lights `spin`, which occurs on two lines
  of the excerpt, without naming a `line`
- **THEN** it is refused naming the token and the excerpt; naming the line on
  which it occurs once lights it there.

#### Scenario: Lit before it is typed
- **WHEN** typing reaches line 415 only after "waterwheel" is spoken
- **THEN** the emphasis is refused, naming the word and the time.

### Requirement: Animated text is reproducible and proven in preview

A frame with revealed words, a fading title or lit source words MUST depend
only on its video time, the resolved document and the cached speech; seeking
away and back, or resuming a render, SHALL yield identical pixels. `preview`
MUST show each reveal at its start, midpoint and end with the number of
words the rule gives, each title fade reaching the pixels (nothing at a
fade-in's first frame, part of the title halfway), and each lit source word
at its onset with the right text, and MUST refuse any frame where the drawn
words differ from the rule.

#### Scenario: Revisit a half-revealed instant
- **WHEN** preview poses an instant with two of three words shown, poses another
  instant, and returns
- **THEN** the same two words and the model pixels match the first capture.

## REMOVED Requirements

### Requirement: Older episodes are handled explicitly

**Reason**: It kept YAML episodes of formats 0.2 and 0.3 without the fields
of format 0.4, drew their overlays in the paper sets' position slots, and
closed the fields of a 0.4 overlay, code field and typing cue. The YAML form
of a film is removed (ruling 3 of 21 December 2026); a movie document's
fields are closed by its schema (`movie-document`, "The document is checked
against its schema first").

**Migration**: A YAML episode is rewritten as a Python movie; its overlays
become `title` elements shown on cue in slots of a set, its code a `source`
element.

## RENAMED Requirements

- FROM: `### Requirement: An overlay's words appear as the narration speaks them`
- TO: `### Requirement: A title's words appear as the narration speaks them`
