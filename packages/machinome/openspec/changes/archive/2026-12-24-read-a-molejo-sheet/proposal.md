## Why

`projects/diligente`, the reconstruction of a slave ship of 1838, has twelve
sails, and a sail there has only stiff geometry: it cannot be hauled up to its
yard, let fall, or go slack, so none of the ropes that do those things has
anything to act on. A sail is cloth held at its corners by ropes that already
follow the machine. The project tried three other ways and recorded why each
fails (its change `build-the-ship`, `design.md`): a sweep of a flat profile
cannot belly both ways; many narrow strips part at their edges; and a
`FigureNode` bends by angles, takes its skin from a file, and is left out of
the spatial tests, so a rope could pass through a sail and nothing would say
so.

The pilot ratified the missing piece in molejo on 24 December 2026: a
`Sheet`, rows of points and a thickness, any coordinate of which may be a
parameter. molejo 0.3.0 has it on a local branch, unpublished. This change
lets a flexible leaf be one.

## What Changes

- `MolejoNode.render()` may return a molejo `Sheet` where it returns a
  `Shape`. Nothing in the adapter's code asks which: a sheet has the same
  parameters, document, mesh and exact solid as a shape.
- `machinome-node-molejo` accepts molejo 0.3 beside 0.2, and so does the
  viewer's widget.
- Machinome's own interfaces, the document version and the viewer's API do
  not change. A document with a sheet needs a viewer bundled with molejo 0.3;
  an older one says it cannot draw that part and draws the rest.

## Capabilities

### Modified Capabilities

- `flexible-parts`: the molejo adapter's render contract admits a sheet.
- `kernel-extras`: the range of molejo the node package accepts.

## Impact

`packages/machinome-node-molejo` (range, README, docstring),
`packages/machinome-viewer` (the widget's range, a test), the manual's
flexible-parts page, the public contract in the studio's `machinome-api`
skill, both locks' record of the ranges, changelog.
