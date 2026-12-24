## Context

A pair goes through three steps: the verdict kept for it, in this run or an
earlier one; the face boxes, which decide most pairs empty in milliseconds; and
the kernel's boolean, which is where the hours are. A boolean already uses
several threads, one and a half processors on average for a screw in its nut,
so asking several pairs at once gains: eight threads of one turn, on a computer
of 16 processors already busy, take 22.1 s one after another, 11.6 s on two
processes and 6.7 s on four.

## Decisions

**Clean processes, never forked ones.** A process forked after the kernel has
compared a pair waits for ever on threads it did not inherit (measured here; the
same stop `machinome/core/processes.py` records for builds), and an earlier test
of the same run may have compared one. The processes start through that module.

**The command keeps everything but the boolean.** It looks each pair up,
settles what the face boxes settle and keeps the verdicts; a process is given
two files, two placements and two names, and answers emptiness and volume. A
file that is no longer the one the command read is not compared there: the
command compares that pair itself, on the shapes it holds. So it does with a
shape that was read from no file.

*Not taken:* handing whole pairs to the processes. Each would load every part
of the machine to settle pairs that cost less than the loading.

**The largest pairs first**, by the size of their files, so that a long one does
not start when the others have finished.

**A process that ends is an error, by the names of the pair it was comparing.**
The usual cause is memory, and the message says that fewer jobs need less. The
standard pools either wait for ever then or cannot be stopped in the middle of
a boolean, so the processes are kept by a small loop of our own, which ends them
when the run is interrupted.

**No default taken from the computer and no environment variable.** The number
is the maker's: each process holds the parts it compares.

**A pair that cannot be compared is named with the rest.** The Sergipe mill has
one, two heaps of bagasse for which the kernel's empty answer is contradicted;
raised at once, it hid every overlap the maker had asked to see.

**Every overlap is named only under the option.** Going through every pair is
what makes a failing run long, and the maker who gives the option asked for
the whole list.

## Risks

- One pair is as long as it was: a run is never shorter than its longest pair.
- On meshes a pair is often settled in less time than a process takes to
  answer, and jobs then gain nothing.
