## Context

The adapter hands molejo's document on without reading it, and so does the
viewer (`flexible.ts` asks molejo to validate a spec and to evaluate it). Both
were written for a sweep and neither says so in code.

## Decisions

**No new node type.** A `SheetNode` would repeat `MolejoNode` word for word.
What is authored is molejo's object; which one is molejo's business, checked by
the `namespace` rule that already exists.

**A range that holds both minors.** molejo's rule is that a minor may change
the document, which is why the pin was to one minor. 0.3 changes no document
0.2 wrote and evaluates each to the same vertices, tested in molejo against its
frozen 0.2.1 evaluator, so `>=0.2,<0.4` is safe for every project that exists.
A pin to 0.3 alone cannot be installed before molejo 0.3 is published. The
locks therefore stay on 0.2, and a bench that wants a sheet installs molejo
from its local branch. **When molejo 0.3 is published the lower bounds move to
0.3 with the next release**, because a released viewer has to be able to draw
what the released node package lets a project author.

**The tests need molejo 0.3 and say so.** Where an installed molejo has no
`Sheet` they are skipped by name, in both languages, not failed.

## Risks

- A bundle built against molejo 0.2 shows a sheet as a part it cannot draw.
  That is the existing answer to a document newer than its evaluator, not a
  silent gap.
- The viewer shades flexible parts flat, so cloth shows its facets. The ship
  will show whether that matters; nothing is added for it here.
