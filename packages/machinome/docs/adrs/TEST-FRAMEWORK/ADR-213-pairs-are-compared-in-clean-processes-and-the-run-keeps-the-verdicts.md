# ADR-213: Pairs Are Compared in Clean Processes, and the Run Keeps the Verdicts

**Status:** Accepted
**Date:** 2026-12-24
**Extends:**
- [ADR-040: Topmost-Rigid Assembly Integrity](./ADR-040-topmost-rigid-assembly-integrity.md)
- [ADR-156: A Decided Verdict Outlives the Run](./ADR-156-a-decided-verdict-outlives-the-run.md)

**Change:** `compare-several-pairs-at-once`

## Context

`assertNoSolidInterference` compares one candidate pair after another. On the
1К62 lathe a screw in its nut takes from eight to nearly forty minutes on the
B-rep engine, and its first run takes hours. The lathe and the Pobeda car each
went around it with a script built on this framework's private functions.
`machinome test --jobs N` compares up to `N` pairs at the same time.

## Decision

- **The processes start clean**, through `machinome.core.processes`. A process
  forked after the kernel has compared a pair waits for ever on threads it did
  not inherit, and an earlier test of the same run may have compared one.
- **The run keeps everything but the boolean.** It asks the memo and the
  verdict store, settles what the face boxes settle, and keeps each answer as
  it arrives. A process is given two files as the run observed them, two
  placements and two names, and answers the raw verdict. A file that is no
  longer the one observed is declined, and the run compares that pair itself.
- **The processes are the framework's own small loop** (`_pair_workers`). A
  `ProcessPoolExecutor` cannot be stopped in the middle of a boolean that takes
  most of an hour, and a `multiprocessing.Pool` waits for ever for a process
  the system ended for its memory. Here a process that ends is an error by the
  names of its two parts, and none outlives the run: the run stops them, and on
  Linux the system does when the run itself is killed.
- **With a number of jobs every pair is settled** and the failure names all
  that share a place, then those that could not be compared. Without one the
  assertion stops at the first of either, as before.
- **The number is always the maker's.** Each process holds the parts it
  compares, so the framework takes no default from the count of processors.

## Alternatives

- *Handing whole pairs to the processes*, tier and all: each would load every
  part of the machine to settle pairs that cost less than the loading.
- *Threads*: the kernel already uses several within one boolean, and its Python
  binding holds the interpreter's lock through it.

## Consequences

- A run is never shorter than its longest pair.
- It gains where comparing is what takes the time. Wang Zhen's chain pump (841
  solids, 600 booleans) takes 124 s one pair at a time on the B-rep engine, 74 s
  with two jobs and 46 s with four, on a busy computer of 16 processors; each
  process grew to about 450 MB. On the mesh engine the same machine takes 3.7 s
  without jobs and 4.6 s with four.
