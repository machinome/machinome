## 1. Establish the cycle

- [ ] 1.1 The maintainer ratifies the proposal, or changes it: design Decisions 1-9 and the four Open Questions. Record the outcome in `proposal.md`. Nothing below starts before this.
- [ ] 1.2 Validate the change (`openspec validate export-gltf --strict`, from `packages/machinome`).

## 2. Prove the work red on the base

- [ ] 2.1 Create the fixture `tests/gltf_project/` with the machines of the design's test plan.
- [ ] 2.2 On the base, export the fixture's machines without the flag and record the manifest's digest, modification times zeroed, and the list of files, for F10.
- [ ] 2.3 Create `tests/test_export_gltf.py` with F1-F10. Run it on the base: every case red for its own reason except F10's pin, green. Record the output in `evidence.md`.

## 3. The writer

- [ ] 3.1 `machinome/core/export_gltf.py`: the triangles of a model and the GLB container. F1 green.
- [ ] 3.2 Nodes, shared geometry and meshes, in metres and Y-up in vertices and transforms. F2 green, and F4 at the first sample.
- [ ] 3.3 Materials and markings. F3 green.
- [ ] 3.4 The sampler and the `cycle` clip, the node returned to symbolic time in a `finally`. F4, F5 and F6 green.

## 4. The export and the command

- [ ] 4.1 `machinome/core/export.py`: `ExportGltfRefused`, and `gltf` on `export_node` and `_write_export`; the refusals before the output directory is created; the file written after the inventory is validated and before the manifest. F7 and F8 green.
- [ ] 4.2 `machinome/manager/export.py`: `--gltf`, its help saying that only the `$t` timeline is recorded, and the refusal caught with the others.
- [ ] 4.3 F9 and F10 green.

## 5. Prove it whole

- [ ] 5.1 Apply one at a time, restoring after each, and see the named case go red: the transforms left unconverted (F4), the operations composed in reverse (F4), the quaternion sign left alone (F5), one mesh per piece whatever the look (F3), the hex taken as linear (F3), the samples not cut to the layer (F8).
- [ ] 5.2 Run the Khronos glTF validator on every fixture's GLB: no error. Record its version and report.
- [ ] 5.3 Import a fixture and the validating machine into Blender and three.js; compare against the viewer at the same instants, and look at the markings (Open Question 4). Record what was seen.
- [ ] 5.4 Record the size of the validating machine's GLB and the time `--gltf` adds.
- [ ] 5.5 `make lint` and `make test PKG=machinome`.

## 6. The manual and the record

- [ ] 6.1 `docs/reference/cli.rst`: `--gltf`. A how-to page `docs/howto/export-gltf.rst` with its `.. needs::` header, in the how-to index. `make docs`.
- [ ] 6.2 `HISTORY.rst`, "Unreleased".
- [ ] 6.3 `docs/architecture.md`, the export section; ADR-211 moved to Accepted if the implementation confirms it.
- [ ] 6.4 Under the Studio's own process, the option in `machinome/studio/shop-skills/machinome-api/SKILL.md`.
- [ ] 6.5 Sync the deltas into `openspec/specs/`, archive the change and validate.
