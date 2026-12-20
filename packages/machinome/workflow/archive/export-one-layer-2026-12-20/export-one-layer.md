# Exporting one layer of a model

Plan, provisional. Written 20 December 2026 from the workspace conversation
of that day. Working record, not a promise: a baseline spec or an accepted
ADR outranks every sentence. The need, the tree rule and the ratification
are the pilot's and are quoted or attributed. The measurements and the
reading of them are this note's. It claims nothing about `machinome
develop`, `machinome snapshot`, the studio or the films.

## The project and the finding

`projects/engines-reconstruction`, the model `pobeda_car` (the GAZ M-20
Pobeda, the whole car). The pilot, on its place in the museum he is
building: "At the museum, the Pobeda is one machine. But it's too complex.
I want to make Pobeda a collection. Make simpler models of subsystems of
the car, focusing on the functionalities of things." He asked for an
architecture "to avoid redundancy".

Measured that day on the car's export in the museum's working tree:

- 4,201 leaves in the tree (4,043 with a mesh), 696 groups, 424 MB, 95
  drivers, 12 states, 142 layers, one app. (This note first said 130
  layers, a miscount corrected on the change's bench.)
- 492 of the 696 groups carry operations of their own, many of them
  following a driver (the sprung body's heave, trim and bank on each of the
  nine branches; the axle's roll).
- Every relation of the car, and every `commits`, is declared in the root's
  class body. An event reads only drivers and states, never a port, so the
  gearbox's events name the starter's drivers: a subsystem given a root of
  its own would need that programme rewritten, a second copy to keep in
  step.
- The viewer downloads every part of an export; the solver's share of a
  frame on the car is about 0.2 ms (the clock-with-inputs spike, 19
  December 2026). The cost a visitor meets is the download and the
  interface, not the computing.
- The car's app addresses the machine by layer key, driver name and
  coordinates, never by a path in the tree.

So one exhibit is the same model exported with only the parts of one layer:
the behaviour stays written once, and the document is small.

## The rule for the tree

The pilot: "The nodes would have to be removed, internal nodes that have no
children are removed, then internal nodes that have only one internal child
are shortened."

Tried on the brakes with twelve of the car's existing layers: 290 leaves
kept. The groups left with a group as their only child were the root over
`Chassis`, and `Front` > `Left` > `Upright` > `Knuckle` on both sides.
Keeping only the child's name would name both sides `Knuckle`; keeping only
the parent's would turn `Services` > `Induction` into `Services`. Agreed with
the pilot ("good"):

- a part stays when it is on the layer, by its own class or by a node above
  it;
- a group left with no part goes;
- a group whose only child is a group is joined to it, the names joined
  (`Left · Upright · Knuckle`), the operations composed in order (a node's
  own apply before its ancestors'), the layers of both kept;
- the root is always kept and takes the layer's label;
- a group with one part is left alone.

## The interface, ratified

Put to the pilot in prose and ratified by him on 20 December 2026
("ratified, proceed"):

1. `machinome export <model> --layer <key>`: the layer's key as declared.
   Only the parts on the layer are written, with their meshes; the tree is
   cut as above; every driver, state, relation, event and instruction of
   the model stays; every other layer that still has a part among those
   kept stays, on those parts. A key the model does not declare is refused,
   listing the keys it declares; a layer with no part is refused.
2. The document of such an export carries a top-level `layer`, the key. It
   is absent from a whole export, which stays the bytes it is today; the
   document version does not move.
3. A model's app reads it: `useLayers()` answers `exported`, the layer the
   export holds or `null` for the whole model, and the viewer's handle
   answers the same as `exported()`.

Left out, said to the pilot: no `--layer` on `machinome develop` or
`machinome snapshot`; a driver that moves nothing kept stays in the
document.

## What the project does with it

Six layers declared in the car, one per exhibit (Acceleration, Gears,
Steering, Braking, Traction, The experience), each exported as its own
document for the museum's Pobeda hall, with the car's one app showing the
exhibit's panel when `exported` names it. The list of exhibits is recorded
in `machinome.org/workflow/ongoing/engineering-museum.md`.
