# The Curta-shaped calculator, as a fixture of the one form

`viewer.json` is the framework's own test machine
`tests/machine_project/calculator.py:Calculator`, exported **verbatim**
from branch `unified-model` at `61410bdf` — 15,170 bytes, md5
`03d21c50dba0ef21c81431d1f590a557`, a **version 17** document: five
drivers (`crank`, `feed`, `operand`, `ring`, `setting`), five
**states** (`halved`, `w0.digit` … `w3.digit`), 39 bindings, two
pieces, and a `machine` object carrying **six committing relations and
three bounds**.

It declares TWO INSTRUCTIONS:

```json
"instructions": {"Set four": {"targets": {"operand": 4}, "duration": 0.5},
                 "Stroke": {"by": {"crank": 360.0}, "duration": 2.0}}
```

`'Stroke'` is the Curta's own `'Turn crank'` on a fixture that also
carries three bounds, and `'Set four'` is its absolute twin — the
`targets=` form.

Nothing here edited the document and nothing here regenerates it. It was
produced, from `packages/machinome`, with

```
PYTHONPATH="$PWD" machinome export \
    tests/machine_project/calculator.py:Calculator -o <dir> --no-widget
```

and the file `machinome export` wrote — `manifest.json` — is what sits here
under the name `viewer.json`, byte for byte. The rename is the only thing
done to it, as it is for every other fixture in this repository.

## The machine

Four `Wheel`s of one class, each carrying a `Dial` solid, a `Dial` crank
and a `Slide` knob. A stroke of the crank adds the `operand` across four
digits with the carry inside the law; a clearing relation per wheel
returns its digit to zero as the `ring` sweeps past its rack; the
selector is wired to the knob through a `TranslationalPort`; an
anti-reversal ratchet bounds the crank dial from below at the last seated
tooth; and an off-rest FREEZE bounds the knob's travel on both sides
while the crank is off rest.

Those three bounds are why this is the acceptance fixture: a page that
only turned dials would prove the event solve and nothing of the clip.

## The identity is NOT the corpus's

`machine.identity` here is
`734241757059058f2c9d1d14988838f40f8ee390b8dcadba9f3b8609bfebaa77`,
while the same class in the widget's corpus publishes
`38962dd8c09844cfcca0e8c1c5815fe764a45e86a2ac5750c8b1fee44203d3b4`. Every
other field of the two `machine` objects — `clock`, `own`, the six
`commits`, the three `bounds`, `limits`, `rates`, `plays` — is
**identical**. The identity's first line names the root by its module
path, and the two producers import the same class under two module paths:
the corpus generator as a package module, and `machinome export
<path>:Calculator` as whatever its loader names the file. So the same
machine, exported two ways, gets two identities, and a snapshot taken
against one is refused against the other.
