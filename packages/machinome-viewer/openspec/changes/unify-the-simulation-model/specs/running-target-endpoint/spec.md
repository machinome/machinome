## ADDED Requirements

### Requirement: A signal sent to an absolute target lands exactly at it

A signal sent with `to` SHALL carry its input straight from where the input
stands when the signal is sent to the converted native target over the
signal's duration, and from the signal's end instant on the input SHALL
stand exactly at that target, even when the start plus the travel rounds to
a different binary64 value. A run of the signal's duration after it is sent
SHALL arrive exactly at that end instant. Every coordinate a bound reads
that the input determines SHALL be evaluated from the input standing at its
target, so reaching an inclusive declared bound exactly SHALL complete the
signal without a halt and without a stop being reported. A signal a stop
halts short of its target SHALL stand where the stop halted it, with status
`blocked` and its admitted travel, and SHALL NOT be carried to its target
afterwards. A signal sent with `by` SHALL be measured from where its input
stands when it is sent.

#### Scenario: Curta-derived one-ULP upper endpoint

- **WHEN** a feed standing at `-4.942499999999999`, which a direct driven
  carriage with upper bound `3.9075` follows, is sent a signal to `3.9075`
  and the machine runs for the signal's duration
- **THEN** the signal's entry is `completed`, feed and carriage equal
  `3.9075`, and no stop is reported

#### Scenario: An exact first endpoint changes the next subtraction

- **WHEN** a signal to `-4.9425` is followed, after it arrives, by a signal
  to `3.9075`
- **THEN** each input stands exactly at its own target when its signal
  arrives, even if the first endpoint changes the second signal's rounded
  travel and the final bound decision

#### Scenario: A genuine outward signal is halted

- **WHEN** the same feed is sent a signal to a target strictly beyond the
  carriage's upper bound and the machine runs for its duration
- **THEN** the stop halts the feed where the carriage meets the bound, the
  signal's entry is `blocked` with the travel admitted until then, the
  clock goes on, and no bank outside the bound is committed

### Requirement: A snapshot restores an input exactly where a signal left it

A machine's snapshot SHALL carry its bank, the clock included, and SHALL
NOT carry the signals on their way. Restoring a snapshot taken after a
signal arrived SHALL put the input exactly at the signal's target, with the
complete bank that stood then. Restoring, or resetting, while a signal is on
its way SHALL end that signal where its input stands, with status
`cancelled`, and SHALL replace the bank with the snapshot's. A snapshot of
another machine's identity, or a malformed one, SHALL be refused before
anything is replaced, changing nothing. No new host operation is introduced.

#### Scenario: Restore after a signal arrived

- **WHEN** a snapshot is taken after a signal to an absolute target arrived,
  the machine is moved elsewhere, and the snapshot is restored
- **THEN** the input stands exactly at the signal's target and the whole
  bank equals the bank at the snapshot

#### Scenario: Restore while a signal is on its way

- **WHEN** a snapshot is restored while a signal is carrying an input
- **THEN** that signal's entry is `cancelled`, the bank is the snapshot's,
  and the input moves no further until a new signal is sent

#### Scenario: A malformed snapshot refuses atomically

- **WHEN** a snapshot carries a value of the wrong type or a non-finite
  number
- **THEN** restore refuses it and the bank, the clock and every signal on
  its way are unchanged

## REMOVED Requirements

### Requirement: An unobstructed absolute running request lands at its exact native target

**Reason**: The request by absolute target it described, and the runtime
that admitted it, are removed; an input is moved by a signal, carried straight to
its target over the signal's duration.

**Migration**: `machine().signal(input, {to, duration})`; the behaviour is
"A signal sent to an absolute target lands exactly at it".

### Requirement: Absolute targets remain exact through snapshot replay

**Reason**: The active command it reconstructed through a snapshot is
removed; a snapshot carries the bank and not the signals on their way.

**Migration**: "A snapshot restores an input exactly where a signal left
it".
