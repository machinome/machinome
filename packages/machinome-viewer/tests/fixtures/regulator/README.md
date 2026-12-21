# The pendulum regulator, as a fixture of the one form

`viewer.json` is the framework's own test machine
`tests/machine_project/pendulum.py:Regulator`, exported **verbatim** from
branch `unified-model` at `61410bdf` — 4,216 bytes, md5
`fda446fee78f1f564715e8479f2c7826`, a **version 17** document: two
drivers (`engaged`, `gravity`), one **state** (`count`), six bindings, two
pieces, and a `machine` object carrying **one committing relation, no
bounds and one motor** (`rates`), its clock `"time"`.

Nothing here edited the document and nothing here regenerates it. It was
produced, from `packages/machinome`, with

```
PYTHONPATH="$PWD" machinome export \
    tests/machine_project/pendulum.py:Regulator -o <dir> --no-widget
```

and the file `machinome export` wrote — `manifest.json` — is what sits here
under the name `viewer.json`, byte for byte. The rename is the only thing
done to it, as it is for every other fixture in this repository.

## The machine

The motor `gravity.drives(wheel.turn, rate=1)`, on from the moment the
machine is loaded, turns the escape wheel one unit a second; its travel is
published as the binding `_b5`, over the motor's memory and the clock
`time`. The bob swings by `12.0 * sin(360.0 * _b5 / 2.0)`. One committing
relation counts the wheel's releases, its level `floor((_b5 + 0.5) / 1.0)`
and its law `count + engaged`: a release every second, the first at half a
second. `engaged` is a declared driver defaulting to 1, so a disengaged
escapement counts nothing.
