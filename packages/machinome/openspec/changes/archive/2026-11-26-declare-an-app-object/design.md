## Context

A model's app is declared today by a reserved class-body name. Three places know the name:

- `machinome/node/declarative.py`: `NodeMeta.__new__` calls `_validate_app(name, namespace['app'])` when the body assigns `app` (1081-1082). `_validate_app` (1156-1174) and `APP_SUFFIXES` (1153) check the form and raise `TypeError` with `"<Class>.app is <value>. On a node class `app` names the model's app: …; the name is reserved"`.
- `machinome/core/app.py`: `declaring_class(klass, 'app')` (58-64) walks the method resolution order for the first class whose own body holds `app`. `declared_app(root)` (67-78) joins that value to the directory of that class's file and returns the absolute path, or None when it is absent or not a string. `_declared(root)` (81-83) and `widgetless_refusal` (171-179) quote `<RootClass>.app = '<value>'` and `<RootClass> declares app = '<value>'`. `WATCHED_SUFFIXES` (38) is built from the declarative module's `APP_SUFFIXES` (32).
- The callers read only `declared_app(...) is not None` and the publication functions: `core/builder.py` 771-777 (`publish_app`, with `WATCHED_SUFFIXES` at 1032), `core/export.py` 170-209 (`widgetless_refusal`, `checked_entry`, `bundler`, `bundle`), `manager/export.py` 91 (`widgetless_refusal`).

The precedent for a declaration object is `machinome/layers.py`. It is a frozen dataclass with `eq=False`, imports nothing of machinome, and is recognised by `isinstance` in `declarative.py` (import at 41, `_layers_written` 1183-1195, `_collect_layers` 1198-1228). Its result is kept on the class as `_declared_layers` (default `()` in `node/base.py` 523), which is not a `Declaration`, so it never reaches `identity_values`.

The framework declares `requires-python = ">=3.11"` (root `pyproject.toml` 10) and the 3.11 classifier (`packages/machinome/pyproject.toml` 21). CI runs 3.12 only (`.github/workflows/python-app.yml`).

## Goals / Non-Goals

**Goals:**

- `app = App('app/index.tsx')` is the one way to give a model an app, and the attribute name means nothing to the framework.
- A node has at most one app, and what it has is the answer ordinary Python attribute lookup gives.
- Everything that is publication (existence, containment, the viewer, the bundle, the record, the refusal records, `develop`'s following, the export) stays where it is and behaves as it does.

**Non-Goals:**

- `layers`, `controls` and any other reserved class-body name.
- Any compatibility with, deprecation of, or refusal of the string form.
- An app on an instance, an app added to a class after its statement, `pathlib.Path` arguments, or any second field on `App`.

## Decisions

### 1. The module and the class

New module `packages/machinome/machinome/app.py`, beside `layers.py` and `parameters.py`. It imports only the standard library (`dataclasses`, `inspect`, `os`). `inspect` is already imported by `dataclasses`, so the module adds nothing to an import. It holds `APP_SUFFIXES = ('.tsx', '.ts', '.jsx', '.js')`, moved from `declarative.py`, and:

```python
@dataclass(frozen=True, eq=False)
class App:
    path: str
    owner: type = field(default=None, init=False)
    attribute: str = field(default=None, init=False)
```

- `App(path)`: `path` is the declared string, kept as written.
- `owner` and `attribute`: the class and the attribute name of the class body that declared it, None until then (Decision 3).
- `entry`: a property, the absolute path of the entry file (Decision 3).
- `declared_on(klass)`: the declaration as a refusal quotes it, `f'{klass.__name__}.{self.attribute} = {self!r}'`, for example `Enigma.app = App('app/index.tsx')`.
- `__repr__` gives `App('app/index.tsx')`, which is `f'App({self.path!r})'`. The bookkeeping fields are left out, so the repr reads as the line that was written.

It is frozen, as `Layer` is: after construction nothing changes it except `__set_name__`'s one recording, which goes through `object.__setattr__`. Assigning `path` raises `dataclasses.FrozenInstanceError`. Equality and hash are identity (`eq=False`), as `Layer`'s are. Two `App('app/index.tsx')` objects are two declarations, and Decision 6 depends on telling them apart.

None of its attribute names is one the class-body scanners probe by duck typing. Decision 10 lists those probes.

The module's docstring says what `layers.py`'s says for itself. It imports nothing because it is on the import path of every project module that declares an app and of `machinome/node/declarative.py`, which recognises an `App` by `isinstance`.

### 2. The form is checked when the `App` is made

`App.__post_init__` accepts `path` when it is a `str`, non-empty, without a leading `/`, without `\`, without a drive (`value[1] == ':'`), and ending in one of `APP_SUFFIXES`. This is exactly today's `_validate_app` test. Otherwise it raises:

```
TypeError: App(<value!r>) names no app: an App names a TypeScript or JavaScript file, ending in .tsx, .ts, .jsx or .js, by a path relative to the file of the class that declares it, such as App('app/index.tsx')
```

The check runs wherever the `App` is made, inside a class body or not. A consequence of settled decision 4: when the `App` is constructed, the class does not exist yet and neither does the attribute, so the sentence names only the value. The traceback's line is where it was written. The baseline scenario "naming the class, `app` and the files an app may be" is restated as "naming the value and the files an app may be".

Existence and containment are still judged at publication (`core/app.py` `checked_entry`), for today's reason: a class is imported in places that publish nothing.

### 3. Where it was declared: `__set_name__`, recorded once and never raising

`App.__set_name__(owner, attribute)` records `owner` and `attribute` the first time it is called and does nothing after that. It never raises.

Every refusal about where an `App` stands is raised by `NodeMeta` (Decisions 5 and 6), not by `__set_name__`. The reason is that the framework supports Python 3.11. There, an exception raised inside `__set_name__` reaches the class statement wrapped in a `RuntimeError` ("Error calling __set_name__ on 'App' instance …"); 3.12 stopped wrapping it. A refusal raised there would be a `TypeError` on CI and a `RuntimeError` on a 3.11 install. Raised by `NodeMeta.__new__`, it is a `TypeError` on both. It is also the same type as every other class-body refusal in `declarative.py`.

`App.entry` is `os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(inspect.getfile(self.owner))), self.path))`. That is today's computation in `declared_app`, with `owner` in place of `declaring_class(...)`. It is computed when asked, at publication, as today.

An `App` never placed in a class body has `owner` and `attribute` None. Asked for `entry`, it raises `RuntimeError(f"{self!r} is declared in no class body, so its path is relative to no file")`. The framework never asks it, because Decision 6 refuses any class that would reach one.

### 4. A node class finds its app by type

`NodeMeta.__new__`, after `cls._declared_layers = _collect_layers(cls, name)` (1083), sets `cls._declared_app = _collect_app(cls, name)`. This replaces the `'app' in namespace` check at 1081-1082. `_collect_app`:

1. Builds what the class sees: for each class of `cls.__mro__`, in order, each `(attribute, value)` of its own `__dict__` whose attribute is not yet seen. This is ordinary attribute lookup on the class, without the metaclass. It keeps the `App` values with `isinstance(value, App)`, each with the class `K` whose `__dict__` holds it. The framework's own record `_declared_app` is skipped by name: every node class that has an app holds that `App` a second time under it, in its own `__dict__`, so a walk that did not skip it would find two apps on every subclass of a class with one, `_specialize`'s subclasses included. It is the one name the walk knows, and it is the framework's, not a maker's.
2. Refuses any of them that does not belong where it stands (Decision 6).
3. Refuses two or more (Decision 5).
4. Returns the one `App`, or None.

`node/base.py` gets `_declared_app = None` beside `_declared_layers = ()`, with a comment saying what it holds. `NodeMeta` sets it on every node class anyway, so the default is the documented reading for the base.

`'app'` is no longer named anywhere in `declarative.py`. `ui = App(...)` and `app = App(...)` are the same declaration.

The cost is one walk over the class dictionaries of the MRO per node class created. `_declares_marking` and `_declares_frame` already make the same walk on every class (1244-1248, 1346-1350).

### 5. One app across inheritance: count what the class sees

The apps a class has are those of Decision 4 step 1, one per attribute name after shadowing. So:

- **Two in one body under two names** (`app = App(…)` and `ui = App(…)`): two, refused.
- **A subclass adds an `App` under another name while a base's is still visible**: two, refused. A mixin's counts the same as a node base's.
- **A subclass assigns an `App` to the name its base used**: the base's is shadowed, one, accepted. It replaces the base's, and the base keeps its own.
- **A subclass inherits and writes nothing**: one, the base's, relative to the base's file, because `owner` is the base (the existing inheritance test, D2's `InheritedApp`).
- **A subclass rebinds the base's attribute to a non-`App`** (`app = None`): the base's is shadowed and the subclass has no app. This is plain attribute shadowing and nothing special-cases it. It is not a feature, and no document or manual page offers it. The test D5e pins it so that an implementation that walks every class's `__dict__` for `App`s instead of what the class sees is caught.

The refusal, a `TypeError` raised from `NodeMeta.__new__`, names the class being created and the first two apps found, in MRO order (the class's own first), each quoted under its declaring class:

```
<Class> has two apps, <A.declared_on(A.owner)> and <B.declared_on(B.owner)>: a node has one App; to replace an inherited app, assign the new one to the name it is inherited under
```

for example `Sub has two apps, Sub.ui = App('ui/index.tsx') and Base.app = App('app/index.tsx'): …`.

**One name written twice in one body** (`app = App('a.tsx')` and then `app = App('b.tsx')`) is ordinary rebinding: the class has the second, which is one app, and nothing refuses it. The namespace refuses a marking, a frame or a mate written twice (`_DeclaringNamespace.__setitem__` 808-845) because each of those is one of many and the first would be silently lost from the set; an app is one, and the body ends with one. `_DeclaringNamespace` is not changed. (Review, 26 November 2026: the proposal's refusal of this case was struck. No project needs it, and it would have put a check for one more type on every class-body assignment.)

### 6. One `App` object, one declaration

`__set_name__` records the first placement. Step 2 of Decision 4 then refuses every `App` the class sees at `(K, attribute)` whose recorded `(owner, attribute)` is not `(K, attribute)`:

- placed earlier in another class's body (`class B(A): app = A.app`), or under another name in the same body (`app = ui = App(…)`, where `__set_name__` runs for `app` first, in namespace order):
  ```
  <K>.<attribute> is the App of <owner.declared_on(owner)>: an App belongs to the one class body and name that wrote it, so write a new App(<path!r>) there
  ```
- never placed (`owner` None), which happens when an `App` is assigned to a class after its statement and a node class is then derived from it:
  ```
  <K>.<attribute> = App(<path!r>) was assigned outside a class body: an App is declared in the body of the class it belongs to
  ```

The class the `App` was assigned to after its statement is not refused at that moment, because nothing runs then. Its `_declared_app` was fixed when its statement ran, so the late `App` is not its app. This is consistent with the rule that an app is declared in a class body. Nothing more is built for it.

An `App` that is shadowed, and so not seen, is not checked by the subclass. If its class is a node class, it was checked when that class was created.

The one place the framework creates a node class from code, `_specialize` (`declarative.py` 161-201), builds a subclass whose namespace holds only the site joints and three dunders. The subclass therefore sees its base's `App` in the base's `__dict__`, where `owner` is the base, and passes. No other `type(cls)(…)` or `NodeMeta(…)` call exists in `packages/*/machinome/`.

### 7. Mixins

`__set_name__` runs for any class, so an `App` in a plain mixin knows its mixin and is relative to the mixin's file. `_collect_app` walks the whole MRO as `_collect_layers` does (1214-1228), so a node class inherits a mixin's app. The treatment differs from layers only where the declaration differs. Layers add up across the MRO, while an app is one, found by lookup (Decision 5). A layers value needs its form checked when it is inherited from a mixin, while an `App`'s form was checked when it was made, so nothing is re-checked. The refusals of Decisions 5 and 6 quote a mixin's declaration under the mixin's own name (`AppMixin.app = App('app/index.tsx')`), so the sentence points at the file to edit, as the layers refusal names the mixin.

### 8. What stays in `machinome/core/app.py`, and what it reads

Unchanged in behaviour: `AppRefused`, `AppPublication`, `WATCHED_SUFFIXES` (now `machinome.app.APP_SUFFIXES + ('.css',)`, imported from `machinome.app`), `_inside`, `checked_entry`, `bundler`, `bundle`, `publish_app`, `_existing_directory`, `widgetless_refusal`.

Changed:

- `declaring_class` is removed. `App.owner` answers it.
- `declared_app(root)` returns `type(root)._declared_app`: the root's `App` or None. Only the root is read, never its children, as today. The name is kept, so every caller's `declared_app(...) is not None` still reads true exactly when the root has an app.
- `_declared(root)` is `declared_app(root).declared_on(type(root))`. The root's class is named, not the declaring class, as today (an inherited app is quoted as `InheritedApp.app = App('app/index.tsx')`).
- `checked_entry` and `publish_app` take the entry from `declared_app(root).entry` instead of the path `declared_app` returned.
- `widgetless_refusal(root)`: `f"machinome export --no-widget does not carry a model's app, and {type(root).__name__} declares {app.attribute} = {app!r}; export it with its widget"`.
- The module docstring describes the `App` declaration and points at `machinome.app` for the form.

The callers' code does not change, as read: `core/builder.py` imports `WATCHED_SUFFIXES, declared_app, publish_app` (27) and tests `declared_app(self.node) is not None` (771); `core/export.py` imports `AppRefused, bundle, bundler, checked_entry, declared_app, widgetless_refusal` (34-35) and tests `declared_app(node) is not None` (175); `manager/export.py` calls `widgetless_refusal(node)` (91). Their docstrings and comments name "an app" and the change `declare-a-models-app`, and quote no string form, so they stay as they are.

`machinome/core/app.py` imports `machinome.app` and no longer imports `machinome.node.declarative`.

### 9. The sentences

Every sentence that quoted the declaration now quotes it as written, under the root's class. The tails are unchanged:

| Where | Before | After |
| --- | --- | --- |
| `checked_entry`, missing | `Missing.app = 'app/absent.tsx' names <abs>, which does not exist` | `Missing.app = App('app/absent.tsx') names <abs>, which does not exist` |
| `checked_entry`, outside | `Outside.app = '../../outside-app.tsx' names <real>, which is outside the project at <root>; an app's files are the project's own` | `Outside.app = App('../../outside-app.tsx') names …` (tail unchanged) |
| `bundler`, `bundle` | `CalculatorApp.app = 'app/index.tsx' cannot be bundled: <sentence>` | `CalculatorApp.app = App('app/index.tsx') cannot be bundled: <sentence>` |
| `widgetless_refusal` | `… and CalculatorApp declares app = 'app/index.tsx'; export it with its widget` | `… and CalculatorApp declares app = App('app/index.tsx'); export it with its widget` |
| the form | `Enigma.app is 42. On a node class `app` names …; the name is reserved` | `App(42) names no app: …` (Decision 2) |

An app declared under another name is quoted under that name: `Renamed.ui = App('absent.tsx') names …`. The `model-app` requirement on refusals now says the sentence names the attribute.

The viewer prints whatever sentence the record carries, after *This model's app is not shown:*. Nothing in the viewer parses it (`packages/machinome-viewer/machinome/viewer/web/widget/src/app.test.ts` 259 and 427 use sentences of their own).

### 10. Nothing else that scans a class body is disturbed

Every place in `packages/` that iterates a class's namespace was found by grepping for `vars(klass)`, `vars(cls)`, `vars(base)`, `vars(node_class)`, `__dict__.items()`, `dir(klass)` and `getmembers`, and read:

- By `isinstance` on their own types, so they never match an `App`: `declared_parameters` (`parameters.py` 668-676, `Declaration`), `declared_children` (`declarative.py` 1450-1463), drivers and states (`node/qualified.py` 332-358), joints (`motion/joints.py` 1598-1606), derived coordinates (`motion/couplings.py` 2553-2561), production declarations (`production/profile.py` 327-331), FreeCAD joints (`machinome-node-freecad/.../adapter.py` 27-31).
- By duck typing, so `App` must not carry these names, and it does not: `marking_kind`, `frame_kind`, `mate_kind`, `control_kind` (all read off `type(value)`), `_names_in_body` and `_name` (`_DeclaringNamespace.__setitem__`), `domain`/`scale`/`out`, `coordinate` and `coordinates` (`_is_port_declaration`, `_coordinate_of`, `_coordinates_of` in `declarative.py` 73-112, `declared_ports` in `motion/ports.py` 538-552).
- By identity of one known value: `motion/mechanical.py` 89, `motion/mates.py` 385/824/910, `ChildDeclaration.__set_name__` (`declarative.py` 400-402, mates only).
- The movie package's scans (`machinome-movie/machinome/movie/*.py`) read `Movie`/`Stage`/`Take` classes, never node classes. `node/base.py` 1322 walks an instance's `__dict__`, where a class-level `App` does not appear. `manager/test.py` 403-426 looks for methods by name.

The identity of a node is its declared parameter values (`identity_values`, `declarative.py` 1505-1510), and `_declared_app` is not a `Declaration`, so an app changes no part's identity or currency. Currency digests are of source files (`currency.py`), with no class-attribute input. Editing a class body to the new form is one ordinary edit to that file. Nothing in `packages/machinome/machinome/` pickles or deep-copies a node or a class (`grep pickle|deepcopy`: none).

`machinome vet` judges an import by its place in the universe (`machinome/vet/universe.toml`). `machinome` is a contract member and `machinome.app` is in no `deny` entry, so `from machinome.app import App` in a project is contract. `machinome.studio.app`, which the `vet` spec names, is a different module.

### 11. The string form means nothing

`_validate_app`, its call and `APP_SUFFIXES` leave `declarative.py`, and `declaring_class` leaves `core/app.py`. After the change, no source file of the framework names `'app'` as a class-body name. `app = 'app/index.tsx'` and `app = 42` are ordinary class attributes: accepted, read by no code, and publishing no app. Nothing refuses them or warns about them, as the pilot ruled ("there is no need for supporting the magic 'app' field"). The originating projects, written that way today, publish no app until their makers rewrite the line. That is the project refactor the proposal names, and the change gives it no shim.

The collision of an `App`'s attribute name with a parameter, a child or an attribute every node carries (`name`, `src`, …) is not policed. The framework reads the app off `_declared_app`, never as an attribute of the instance, so such a collision hides nothing the framework reads.

### 12. Tests, red first

The fixture changes first, then the tests, then the source in two steps, so that each red is observed through the path that fails.

**Fixture.** `tests/app_project/calculator_app.py`, `missing.py`, `broken.py` and `outside.py` import `App` from `machinome.app` and declare `app = App('<their path>')`. The `__init__.py` docstring and its module docstrings say `App(...)`. New `tests/app_project/derived/replaced.py`: `class ReplacedApp(CalculatorApp)` with `app = App('panel/index.tsx')`, whose entry is `derived/panel/index.tsx` (it need not exist). New `tests/app_project/derived/mixin.py`: a plain `class AppMixin` with `app = App('app/index.tsx')`, whose entry is `derived/app/index.tsx`. `tests/layers_project/machine.py` `Layered` declares `app = App('app/index.tsx')` with the import. Every new file carries the package's licence header.

**Tests** in `tests/test_model_app.py` (the existing IDs kept; new ones added):

- D1 `App(v)` for `42`, `'/abs/x.tsx'`, `'x.py'`, `''`, `'C:/x.tsx'`, `'app\\x.tsx'`, outside any class, raises Decision 2's `TypeError` with its exact sentence. The accepted forms `'app/index.tsx'`, `'panel.ts'`, `'../ui/main.jsx'`, `'app.js'` give `.path` equal to the value and `repr` `App('<value>')`. Assigning `.path` raises `FrozenInstanceError`. `App('a.tsx') != App('a.tsx')`.
- D2 `declared_app(CalculatorApp())` is `CalculatorApp.app` and its `entry` is `tests/app_project/app/index.tsx`. For `InheritedApp()` (in `derived/`) it is the same `App` with the same entry. For `Calculator()` it is None. Only the root's is read (the existing `Holder`/`AppDial` test, its `AppDial` declaring `app = App('dial/index.tsx')`).
- D3 a node class in the test module declaring `ui = App('app/index.tsx')`: `declared_app` is that `App`, `.attribute == 'ui'`, `.owner` is the class, and the entry is beside the test module.
- D4 the string form means nothing: `class Plain(AssemblyNode): app = 'app/index.tsx'` and `app = 42` are both accepted, `Plain.app` is the value, and `declared_app(Plain())` is None.
- D5 one app: (a) `app` and `ui` Apps in one body are refused with Decision 5's sentence; (b) a subclass of `CalculatorApp` adding `ui = App('ui/index.tsx')` is refused naming `Sub.ui = …` and `CalculatorApp.app = …`; (c) `ReplacedApp`'s app is its own, its entry is `derived/panel/index.tsx`, and `CalculatorApp`'s is unchanged; (d) a subclass of `ReplacedApp` that writes nothing, and a class `_specialize` makes of `CalculatorApp`, each have their base's `App` and are accepted (the framework's record `_declared_app` is not counted as a second app); (e) a subclass writing `app = None` has `declared_app` None.
- D6 one App, one declaration: `class B(CalculatorApp): app = CalculatorApp.app` is refused; `app = ui = App('app/index.tsx')` is refused naming `….ui` and `….app`; an `App` assigned to a plain class after its statement, then inherited by a node class, is refused with the "outside a class body" sentence; an unplaced `App` has `owner` None and its `entry` raises Decision 3's `RuntimeError`.
- D7 a node class in the test module inheriting `AppMixin` has the mixin's `App`, its entry `derived/app/index.tsx`, not beside the test module. The same class also declaring `ui = App(…)` is refused naming `AppMixin.app = App('app/index.tsx')`.
- D8 `import machinome.app` in a fresh interpreter (the probe `tests/test_node_root.py` uses for `machinome.parameters`, 591-599) loads no `machinome` module but `machinome` and `machinome.app`.
- D9 `CalculatorApp`'s declared parameters, children, ports, joints, markings and frames are those of `Calculator`. It is a guard: an `App` in a body adds no declaration of any other kind.
- R1-R4 the build's refusal records carry Decision 9's sentences. R5 `checked_entry` of a test-module class declaring `ui = App('absent.tsx')` raises `AppRefused` naming `<Class>.ui = App('absent.tsx')` and the absolute path. R6 `checked_entry` of `class Later(Missing)`, defined in the test module, names `Later.app = App('app/absent.tsx')` and `tests/app_project/app/absent.tsx`: the root's class, the declaring file. R7 `widgetless_refusal` of a test-module class declaring `ui = App('absent.tsx')` names `Renamed declares ui = App('absent.tsx')`, the attribute that holds the app (added in review, 26 November 2026). R5, R6 and R7 build nothing.
- E3 `machinome export --no-widget` of `CalculatorApp` exits 1 with Decision 9's sentence, and `export_node` raises it.
- X2's Python half edits the text `"    app = App('app/index.tsx')\n"` of the copied `calculator_app.py`, the line the fixture now carries.
- P1-P4, W1-W5, E1, E2, E4, X1 are unchanged in what they assert. They run through the fixture, so they prove that a build, a watching builder, `develop`'s page and an export read an `App`.

**Red, observed in three steps,** each recorded in `evidence.md`:

1. On the base with only the fixture and the tests changed: every test importing `machinome.app` or a fixture module fails with `ModuleNotFoundError: No module named 'machinome.app'`. The base has no `App`.
2. With `machinome/app.py` alone added (Decision 1-3), `declarative.py` and `core/app.py` unchanged: D1, D6's unplaced-`entry` half and D8 turn green. These must be red, each for its reason:
   - D2, R1-R4, P1-P3, W1-W3, W5, E1-E3, X1, X2 and D5c fail at the fixture's class statement with the old `TypeError` (`CalculatorApp.app is App('app/index.tsx'). … the name is reserved`). The reserved name refuses the object.
   - D3 fails: `declared_app` returns None, because `ui` is not looked up.
   - D4 fails: `app = 42` is refused, and `declared_app(Plain())` is a path.
   - D5a, D5b, D6 (placement) and D7 fail. Nothing refuses two Apps or a reused one, and a mixin's `App` is not a string, so `declared_app` returns None.
   - R5 and R6 fail: no `App` is read.
   - P4, W4 and E4 stay green.
3. With Decisions 4-8 applied: all green.

**The tests bite.** Apply each mutation alone, restore a byte-equal copy after each, and run the named tests:

| Mutation | Red |
| --- | --- |
| the form check removed from `App.__post_init__` | D1 |
| `entry` resolved against `type(root)`'s file instead of `owner`'s | R6 (applied in `core/app.py`'s `checked_entry`: `App.entry` knows only its owner; review, 26 November 2026) |
| `_collect_app` looks only at the attribute `app` | D3, R5 |
| `_collect_app` counts every `App` in every `__dict__` of the MRO instead of what the class sees | D5c, D5e |
| `_collect_app` counts only the class's own body | D5b, D7's second half |
| the ownership check (Decision 6) removed | D6 |
| `_collect_app` no longer skips `_declared_app` | D2 (`InheritedApp`), D5d |
| `_declared` quoting the owner's class instead of the root's | R6 |

A mutation that turns nothing red is reported, not worked around.

**Validation.** Each file runs alone, from `packages/machinome`, on the bench's venv: `/home/asa/devel/machinome/machinome/WTs/declare-an-app-object/.venv/bin/python -m pytest <file> -rs`. The files are `tests/test_model_app.py`, `tests/test_layers.py`, `tests/test_viewer_seam.py`, `tests/test_declarative_nodes.py`, `tests/test_controls.py`, `tests/test_markings.py`, `tests/test_frames.py`, `tests/test_mates.py`, `tests/test_node_root.py`, `tests/test_docs_structure.py`, `tests/test_manual_extras.py`, `tests/test_sphinx_ext.py`, `tests/test_vet_universe.py` and `tests/test_vet_assertions.py`. From `packages/machinome-viewer`, also on the bench's venv, run `tests/test_documentation.py` and, alone, test b4 of `tests/test_model_app.py`. Never two CAD runs in parallel (the bench is on virtiofs), never port 9010, never `npm ci`, `npm install` or `scripts/check-dist`. The removal is counted by grep, with zero hits outside `openspec/changes/archive/`, `docs/adrs/` and `workflow/`:

- `_validate_app`, `declaring_class` under `packages/machinome/machinome/`, and `APP_SUFFIXES` under `packages/machinome/machinome/node/`;
- `the name is reserved` together with `app` under `packages/machinome/machinome/`;
- `app = '` and `app = "` under `packages/`.

### 13. The manual, the changelog and the API contract

Under the workspace's `skills/write-the-manual/SKILL.md`:

- `docs/howto/give-a-model-its-app.rst`, "Declare the app":
  - The code block gains `from machinome.app import App` and declares `app = App('app/index.tsx')`.
  - The paragraph after the tree (53-61) says that `App` names a `.tsx`, `.ts`, `.jsx` or `.js` file and refuses any other path where it is written; that the class finds its `App` under any attribute name; that a node has one, and a second is refused while a subclass replaces an inherited one by assigning to the same name; and that a subclass inherits its base's, still relative to the declaring file. It drops "The name is reserved on a node class". The rest of the page is unchanged.
- `docs/reference/api.rst`:
  - An "Apps" section after "Layers" (48-55): `.. autoclass:: machinome.app.App`, with prose in the shape of the Layers section (the import, `machinome` re-exporting nothing, the form refused by value, one per node, the how-to).
  - The `.. attribute:: app` entry under `AbstractBaseNode` (280-285) is removed, because there is no such attribute.
- `HISTORY.rst` "Unreleased": the existing app bullet ("**A model can carry its own app.**", root `HISTORY.rst` 14-30, which `packages/machinome/HISTORY.rst` links to) is rewritten in place. The feature has not been released, so no second bullet is added. Its first sentence becomes: a node class declares its model's app with `App('app/index.tsx')` from `machinome.app`, a TypeScript or JavaScript file relative to the file that declares it, under any attribute name, one per node; only the published root's is read. The words "``app`` is a reserved class-body name" are removed. The rest of the bullet stays.
- `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`, "**An app**" (1394-1424):
  - The code block becomes the import and `app = App('app/index.tsx')`.
  - The next sentences say that the value is an `App` whose path is a `.tsx`, `.ts`, `.jsx` or `.js` file relative to the declaring file; that any other path is refused where the `App` is made; that the class finds it under any name, one per node; and that a plain string declares nothing.
  - "`app` being a reserved name on a node class" goes. The rest stays.
  - This is the public contract the runtime agents read. It is changed in the Studio's package, in this cycle, as the archived change did (its task 6.3, under ADR-193).

### Sibling packages

`packages/machinome-viewer/openspec/specs/` and `packages/machinome-studio/openspec/specs/` were searched for `app = `, `.app`, `declares an app`, `root declares` and `reserved`. The viewer's `model-app` and `layers` specs describe the document's `app` record and a model's app as the viewer shows it, never the Python declaration. The Studio's specs do not mention a model's app at all. So neither package gets a delta, and no viewer or Studio behaviour changes.

### The viewer's hand-written sentence

`packages/machinome-viewer/tests/test_model_app.py` 254-275 (test b4) writes a refusal record by hand, `"CalculatorApp.app = 'app/index.tsx' names a file that does not exist"`, and asserts the notice shows it. The viewer prints any string, so the test would pass unchanged. It is restated as `"CalculatorApp.app = App('app/index.tsx') names a file that does not exist"` in both places (the record and the expected notice), so that the removal can be counted with zero hits and no file shows a reader the old declaration. The test asserts what it asserted. It runs in a browser against the built bundle: it is run alone, from `packages/machinome-viewer` on the bench's venv, and a skip is reported with its reason. (Review, 26 November 2026: the proposal left this string, which contradicted its own count of `app = '` under `packages/`.)

### Files that only mention the word

Read, and unchanged:

- `tests/test_manual_extras.py` (156) and `tests/test_sphinx_ext.py` (82): `app` is a `SphinxTestApp`.
- `packages/machinome-studio/tests/test_model_watcher.py`: `app` is the Studio's FastAPI application.
- `packages/machinome-viewer/tests/test_app_bundle.py`, `tests/test_documentation.py` and `tests/fixtures/calculator-app/README.md`: they name `app/index.tsx` as a file given to the web viewer's `bundle_app`, never a declaration. `test_documentation.py` asserts the how-to's `<Viewport` and `useMachine()`, which stay.
- `packages/machinome-studio/workflow/warts.md` 10: an open finding about the Studio's watcher, quoting the declaration as it was when found. Under the working record's rule, evidence is not quietly edited, and the finding does not depend on the declaration's form.
- `docs/reference/cli.rst` 346 and 383, `docs/howto/share-an-export.rst` 22: "a root that declares its own app", no form.

## Risks / Trade-offs

- [The form refusal no longer names the class] → the traceback's line is the declaration, and the sentence names the value. The class does not exist when the `App` is made, so this follows from checking at construction (settled decision 4).
- [The originating projects publish no app until rewritten, and nothing says why] → ruled: no support for the string form. The proposal names the three lines to change. The project refactor follows this change.
- [A placement error is reported by the next node class, not at the line that reused the `App`, when the reuse is in a plain class] → a plain class runs no framework code. The node class that inherits it is refused, naming both places.
- [A wrapped exception on Python 3.11] → avoided: `__set_name__` never raises (Decision 3).

## Decision record

This change revises ADR-198 ("A model's app is declared on its root and bundled by the viewer beside every document"). It reverses ADR-198's chosen declaration, "A reserved class-body name `app = '<path>'`", which rejected option 2, "A value object, `app = App('app/index.tsx')`: refused, a class for one string with no second field the Enigma needs". It also replaces the "Neutral: `app` is now a reserved name on a node class" consequence and the `_validate_app`/`declaring_class` mechanism of its "The declaration" paragraph. Its seam, build, export and limit paragraphs stand. It touches ADR-199 only in the quoted head of its sentences (`<Class>.app = '<path>' …` becomes `<Class>.<attribute> = App('<path>') …`).

After the implementation confirms it, one ADR under `docs/adrs/BUILD/`, the next free number (ADR-203 as of the base), records:

- a model's app is an `App` from `machinome.app`, a module importing nothing of machinome;
- its form is checked when it is made, and it learns its declaration through `__set_name__`, which never raises, for Python 3.11;
- a node class finds it by type under any name and has the one ordinary attribute lookup finds, a second refused, a same-name subclass assignment replacing it;
- an `App` belongs to the one body and name that wrote it;
- the string form means nothing;
- publication stays in `core/app.py`.

ADR-198 gets a dated pointer saying that "The declaration" and option 2's rejection are superseded by it. ADR-199 gets one for its sentence head. Both get their index lines in `docs/adrs/README.md`. Nothing is written before the implementation.

## Open Questions

None. The pilot settled the import, the field form, one `App` per node, the removal of the string form and the division of logic. The details above are decisions taken against the code, for review.
