# ADR-203: A Model's App Is an `App` Object, Found by Its Type

**Status:** Accepted
**Date:** 2026-11-26
**Change:** [`declare-an-app-object`](../../../openspec/changes/archive/2026-11-26-declare-an-app-object/)
**Amends:**
- [ADR-198: A model's app is declared on its root and bundled by the viewer beside every document](ADR-198-a-model-s-app-is-declared-on-its-root-and-bundled-by-the-viewer-beside-every-document.md): its chosen declaration (option 1's reserved name `app = '<path>'`), its rejection of option 2 (`App('app/index.tsx')`), its "The declaration" paragraph and its consequence that `app` is a reserved name are superseded by this record; its seam, build, export and limit paragraphs stand
- [ADR-199: An app that cannot be bundled is a recorded refusal, and an export refuses it](ADR-199-an-app-that-cannot-be-bundled-is-a-recorded-refusal-and-an-export-refuses-it.md): the head of its sentences, `<Class>.app = '<path>' …`, becomes `<Class>.<attribute> = App('<path>') …`; what is refused, and how, stands
**Related to:**
- [ADR-201: A layer is defined once and declared on node classes as `layers`](../NODE/ADR-201-a-layer-is-defined-once-and-declared-on-node-classes-as-layers.md): `machinome.layers`, the precedent for a declaration object in a module that imports nothing, recognised by `isinstance` and kept on the class beside the declarations
- [ADR-200: A watching builder republishes an edited app in place, and develop tells open pages when the document is published](ADR-200-a-watching-builder-republishes-an-edited-app-in-place-and-develop-tells-open-pages-when-the-document-is-published.md): unchanged; it reads the app's entry as before

## Context

ADR-198 declared a model's app by a reserved class-body name,
`app = 'app/index.tsx'`: `NodeMeta` checked the form whenever a body
assigned `app` (`node/declarative.py` `_validate_app`), and the publication
code found it by walking the method resolution order for the first class
whose own body held `app` (`core/app.py` `declaring_class`, `declared_app`).
The name `app` therefore meant something on every node class. The pilot
ruled on 26 November 2026 that a magic class-body name is the wrong shape,
starting with this one because it is unreleased: "instead, I want an App()
instance as a field. a node should have only one App. so it will declare
app = App('app/index.tsx'). Since this is unreleased, there is no need for
supporting the magic 'app' field." The pilot also settled the import,
`machinome.app`, and the division of logic: the declaration in
`machinome/app.py`, the publication kept apart in `machinome/core/app.py`.

The evidence is the three models that declare an app today: the Enigma I
(`projects/enigma-i`, `simulation/machine.py:Enigma`) and the Curta's two
models (`projects/Calculators/Curta-Type-I-3x`, `MechanisticCurta` and
`EventDrivenCurta`), each writing `app = 'app/index.tsx'` on its root class.

## Considered Options

1. **An `App` object from `machinome.app`, its form checked where it is
   made, learning its own declaration through `__set_name__`, found by
   `NodeMeta` by type under any attribute name, one per node** (chosen)
2. The reserved name kept, `app = '<path>'`: refused by the pilot's ruling
3. An `App` whose placement the metaclass records, walking the class body
   for `App` values and writing their owner and name onto them: not chosen,
   because the pilot settled that the `App` knows its own declaration; and
   an `App` in a plain mixin, which no metaclass sees, would know nothing
4. Refusing one name written twice in one class body (`app = App('a.tsx')`
   then `app = App('b.tsx')`): struck in review, 26 November 2026. The body
   ends with one app, no project needs the refusal, and it would have put a
   check for one more type on every class-body assignment

## Decision Outcome

**The object.** `machinome/app.py` imports only the standard library and
holds `APP_SUFFIXES = ('.tsx', '.ts', '.jsx', '.js')` and `App`, a frozen
dataclass with `eq=False`: `App(path)`, with `owner` and `attribute` None
until it is placed, the property `entry`, `declared_on(klass)` and a repr
that reads as the line written, `App('app/index.tsx')`. Import it as
`from machinome.app import App`; `machinome` reexports nothing.

**The form** is checked in `App.__post_init__`, wherever the `App` is made:
a non-empty string, a relative POSIX path (no leading `/`, no drive, no
`\`), ending in one of `APP_SUFFIXES`. Otherwise `TypeError: App(<value!r>)
names no app: an App names a TypeScript or JavaScript file, ending in .tsx,
.ts, .jsx or .js, by a path relative to the file of the class that declares
it, such as App('app/index.tsx')`. Existence and containment are still
judged at publication.

**Where it was declared.** `App.__set_name__(owner, attribute)` records the
first placement and does nothing after it, and never raises: on Python 3.11
an exception raised there reaches the class statement wrapped in a
`RuntimeError`, so every refusal about where an `App` stands is a
`TypeError` raised by `NodeMeta.__new__`. `App.entry` joins `path` to the
real directory of the file of `owner`, computed when asked; an `App` never
placed raises `RuntimeError` when asked.

**Found by type.** `NodeMeta.__new__` sets `cls._declared_app =
_collect_app(cls, name)` beside `_declared_layers` (`None` on the node
base). `_collect_app` walks what the class sees: for each class of its
method resolution order, each attribute of its own `__dict__` not already
seen, a plain mixin's included, keeping the `App` values with the class
that holds each. The framework's own record `_declared_app` is skipped by
name, since every class with an app holds that `App` a second time under
it. It then refuses an `App` seen anywhere but the class body and name that
first placed it (`<K>.<attribute> is the App of <owner's declaration>: …` or
`<K>.<attribute> = App(…) was assigned outside a class body: …`), refuses a
class that sees two (`<Class> has two apps, <first> and <second>: a node
has one App; …`), and returns the one or None. A subclass assigning an
`App` to its base's name replaces the base's; one rebinding the name to
anything else shadows it, by plain attribute lookup. `_DeclaringNamespace`
is unchanged.

**Publication stays in `core/app.py`.** `declaring_class` is gone;
`declared_app(root)` answers `type(root)._declared_app`; `checked_entry`
and `publish_app` read its `entry`; every sentence quotes the declaration
under the root's class and the attribute that holds it,
`Missing.app = App('app/absent.tsx') names …`, `Renamed.ui = App(…) …`,
`… and CalculatorApp declares app = App('app/index.tsx'); export it with
its widget`. `WATCHED_SUFFIXES` is `machinome.app.APP_SUFFIXES + ('.css',)`.
`core/app.py` no longer imports `machinome.node.declarative`.

**The string form means nothing.** `_validate_app` and the declarative
module's `APP_SUFFIXES` are gone. `app = 'app/index.tsx'` and `app = 42`
are ordinary class attributes, accepted and read by no code.

### Consequences

- Good: no attribute name is reserved for an app, and a node has at most
  one, the one ordinary attribute lookup on its class finds.
- Good: a model whose app bundles publishes the same `app` record as
  before; only the refusals' sentences change.
- Bad: the form refusal no longer names the class or the attribute, which
  do not exist when the `App` is made; the sentence names the value and the
  traceback the line.
- Bad: a project still writing the string publishes no app, and nothing
  says so; the three originating models are rewritten as project work.
- Neutral: the walk skips `_declared_app` by name, the one name it knows.
- Neutral: an `App` reused in a plain class is refused by the next node
  class that inherits it, naming both places, not at the line that reused it.

## References

- OpenSpec change `declare-an-app-object`: proposal, design (Decisions 1-11),
  the modified capabilities `model-app` and `user-documentation`, and its
  `evidence.md` (the three red steps, the mutation table and the review)
- `machinome/app.py`, `machinome/node/declarative.py` (`_collect_app`),
  `machinome/node/base.py` (`_declared_app`), `machinome/core/app.py`
- `tests/test_model_app.py` (D1-D9, R1-R7), the fixture `tests/app_project/`
  (`derived/replaced.py`, `derived/mixin.py`)
