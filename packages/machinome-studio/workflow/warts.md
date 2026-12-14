# Studio warts

Open findings only, grouped by the project or change that produced them,
in the shape of the framework's `packages/machinome/workflow/warts.md`.
Nothing here is ratified.

# enigma-i, through the framework change `declare-a-models-app` (22 November 2026)

- **The Studio does not rebuild on an edit to a model's app.** A model's
  root may declare its own app (`app = 'app/index.tsx'`), a React
  application in the project's source that the viewer shows in place of its
  panel; `machinome build` bundles it beside `viewer.json`, so the Studio's
  page shows it with no Studio change. But `ModelWatcher.on_any_event`
  (`machinome/studio/watcher.py` 205) skips every path whose suffix is not
  `.py`, so an edit to `app/index.tsx`, a component or its stylesheet
  starts no build, and the Studio's page shows the edited app only at the
  next Python edit. `machinome develop` follows those files itself (the
  framework's design Decision 5a); the Studio would need its watcher to
  admit the app's files, for instance the `inputs` the build's bundle read,
  or the `.tsx`, `.ts`, `.jsx`, `.js` and `.css` files under the declared
  file's directory. Found while designing the framework's OpenSpec change
  `declare-a-models-app` (its design, Decision 9); the watcher is
  unchanged. Untriaged.

# The change `give-a-claude-role-its-prompt` (23 November 2026)

- **A Claude readiness test fails intermittently.**
  `tests/test_orchestrator.py`,
  `test_first_delivery_reports_last_pending_status_on_readiness_timeout`,
  gives the backend 0.05 s to see the tool server ready and expects the
  timeout to report "last status: pending". Run alone on the unchanged main
  `777631e6` it failed 6 of 16 times: the fake CLI is a new Python process,
  and when it has not written its first frame within the 0.05 s the
  backend reports another status. The test passes in the whole suite most
  of the time, so a red run reads as a regression that is not one.
  Untriaged.

# calculators-reconstruction, through the model apps queue (14 December 2026)

- **A repository of several projects is one entry with no model.**
  `Calculators/calculators-reconstruction` is one Git repository holding
  three projects, `abacus/`, `pascaline/` and `poleni-1709/`, each with its
  own `pyproject.toml` and models; its root has none. The hub stops its
  walk at a repository root (`preparation.py`, `holds_project`) and reads
  the models from the root's `pyproject.toml`, so it lists the repository
  as one project with no model, and none of the three can be opened. The
  pilot looked for the Pascaline's new app in the Studio and found the
  Pascaline of an older repository, `Vibecoded-demos/pascaline`, which the
  hub does list. Untriaged. The pilot chose, the same day, to give that
  repository a `pyproject.toml` at its root naming its five models by
  their paths from the root (its commit `599765e`), and the hub lists it
  as a folder of them. It cost the project two things the hub's rule
  forced: one machine's imports of its own package made relative, and a
  model renamed because its name was a folder at the root. The Code area
  opens on no file for the model whose folder name is not an identifier
  (`poleni-1709`, `_model_source`).
