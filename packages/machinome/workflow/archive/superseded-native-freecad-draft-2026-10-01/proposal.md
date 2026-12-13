## Why

Dum-E's native FreeCAD assembly already owns its grounded occurrences, fixed and revolute connections, connector frames and mechanical limits. The pilot needs to simulate that machine without maintaining a second mechanical definition; a native limits-only edit must change running admission even when geometry is unchanged.

The originating evidence and the pilot's 2026-10-01 interface ratification are recorded in `workflow/ongoing/dume-native-freecad.md`. The source is MakersAsylumIndia/Dum-E at `1b317d2dc80165d0112c9444739476593fba3e48`; static file inspection is evidence of authored data, not proof of native resolution or pose parity.

## What Changes

- Add the ratified `machinome.freecad.FreeCADAssemblyNode` with class attribute `freecad_source`, and `FreeCADJoint("Joint001")` selecting an existing native coordinate by internal Name.
- Resolve the FCStd assembly and its linked documents through a recorded FreeCAD runtime and native recomputation. Compile a grounded tree of fixed and revolute joints into the existing placement, coordinate and running-admission machinery.
- Import every assembly occurrence and connection, preserving identity and the downstream carrying hierarchy. Retain the resolved saved coordinates of revolutes that have no operating input.
- Let existing `Driver.drives(...)`, `Time.running()` and `Sim` bind selected native coordinates without project-authored axes, frames or mechanical ranges. Honor each enabled native bound; disabled zero-valued bounds impose no limit.
- Track assembly and linked-file content so semantics-only edits invalidate a fresh build. Refuse missing selectors, unresolved native data, unsupported joints and unsupported graphs with useful diagnostics.
- Prove the change on synthetic native fixtures and independently through Dum-E's public API: 150° completes with 0–180° native limits and blocks at 120° after changing only the native maximum.

## Capabilities

### New Capabilities

- `native-freecad-assembly`: Native FreeCAD grounded fixed/revolute assembly resolution, imported-coordinate references, source freshness and running behavior without duplicated project mechanics.

### Modified Capabilities

None. Existing STEP import, declared joints, mates, running admission and export requirements remain in force; the new importer consumes those mechanisms.

## Impact

The framework gains a concern-specific public module and a lazy native-resolution boundary, with narrowly scoped integration in declaration-reference resolution and node realization. FreeCAD is an optional system runtime at point of use, not an unconditional framework import or a replacement CAD backend for existing models. The implementation must establish the runtime/deployment boundary experimentally before claiming compatibility.

The framework manual and architecture need the tested usage and runtime limits. The studio-owned public contract needs a separate repository update before its agents advertise the capability. The independently owned Dum-E wrapper/simulation repository supplies empirical evidence; upstream CAD stays in its pinned submodule and is not copied into framework fixtures. No viewer engine, document-format change, publication, integration or push is part of this proposal.
