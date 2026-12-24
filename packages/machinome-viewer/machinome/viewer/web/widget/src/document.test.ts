/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The schema v2 consumer gate, INVERTED (ADR-056 stage 3b, design D8).
//
// The export delta's manifest contract says a consumer SHALL either
// evaluate driver-referencing expressions or fail loudly on a non-empty
// `drivers` table rather than render a wrong pose. Stage 3a took the
// second branch: this viewer evaluated `$t` and nothing else, so it
// refused every non-empty table. It now takes the first -- a document
// with drivers loads and renders at the pose its table's defaults
// imply, so these tests changed meaning with the capability.
//
// What stays refused is a MALFORMED document: one whose expressions
// name a qualified id its own table does not declare. There is no value
// to bind for it, and rendering it anyway would show a wrong machine
// rather than an error. The producer guarantees this cannot happen
// (every referenced id appears in the table); the gate is what makes a
// broken producer loud instead of silent.

import { REMOVED_BLOCKS } from './refusals';
import { describe, expect, it } from 'vitest';
import {
  assertRenderable, mountRetained, RENDERED_VERSIONS,
} from './viewer';
import { expressionMetrics, prepare, releaseExpressions } from './expressions';
import {
  Manifest, ManifestFlexible, ManifestNode, RawOperation,
} from './types';
import markedFixture from '../../../../../tests/fixtures/marked/manifest.json';

const node = (name: string, operations: RawOperation[],
              children?: ManifestNode[]): ManifestNode => ({
  name, type: 'AssemblyNode', color: null, operations, children,
});

// The valve spring of `tests/flexible_project/spring.py`, as the
// producer publishes it: the spec verbatim and one expression per
// parameter.
const SPRING_SPEC = {
  molejo: '0.1',
  profile: { type: 'circle', radius: 2.0 },
  path: [{ type: 'helix', radius: 14.0, turns: 6.5,
           height: { param: 'height' } }],
  loop: false,
  tessellation: { path: 240, profile: 16 },
};

const spring = (overrides: Partial<ManifestFlexible> = {}): ManifestNode => ({
  name: 'spring', type: 'LeafNode', color: null, operations: [],
  flexible: {
    tech: 'molejo', spec: SPRING_SPEC,
    params: { height: '(46.8 - valvetrain.lift)' },
    ...overrides,
  },
});

const lift = {
  default: 0.0, range: [0.0, 12.0], unit: 'mm',
  dtype: 'float', scale: null,
};

// Every document below is of the one form, its machine declaring no
// relation: what each test names is the tree, the tables or the markings.
const document = (overrides: Partial<Manifest> = {}): Manifest => ({
  format: 'machinome-export',
  version: 18,
  drivers: {},
  states: {},
  instructions: {},
  machine: {
    identity: 'a-document', clock: 'time', own: '_own', commits: [],
    bounds: [], limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
    rates: [], plays: [],
  },
  root: node('root', []),
  ...overrides,
} as Manifest);

const motor = {
  default: 8000, range: [0, 8000], unit: 'ustep',
  dtype: 'int', scale: 0.0125,
};

// The one form (OpenSpec `unify-the-simulation-model`, "The viewer reads
// only the one document form"): version 18 alone, with its `machine` block,
// and every other version refused by name, saying to export the model again.
const MACHINE = {
  identity: 'one-form', clock: 'time', own: '_own', commits: [], bounds: [],
  limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
  rates: [], plays: [],
};

const oneForm = (overrides: Record<string, unknown> = {}): Manifest => ({
  format: 'machinome-export',
  version: 18,
  drivers: { crank: { default: 0, range: null, unit: 'deg', dtype: null, scale: null } },
  states: {},
  instructions: {},
  machine: MACHINE,
  root: node('root', [['r', 'crank', [0, 0, 1]]]),
  ...overrides,
} as unknown as Manifest);

describe('assertRenderable reads only the one form', () => {
  it('reads a version 18 document with its machine block', () => {
    const { machine } = assertRenderable(oneForm(), '/m.json');
    expect(machine?.identity).toBe('one-form');
  });

  it.each([17, 16, 8, 2, 1])(
    'refuses a document of version %i, naming it and 18 and saying to export again',
    (version) => {
      const refused = (): unknown => assertRenderable(
        oneForm({ version }), '/m.json');
      expect(refused).toThrow(new RegExp(`version ${version}\\b`));
      expect(refused).toThrow(/\b18\b/);
      expect(refused).toThrow(/export the model again/);
      expect(refused).toThrow(/m\.json/);
    });

  it('refuses a version beyond the one it reads, naming it and 18', () => {
    const refused = (): unknown => assertRenderable(
      oneForm({ version: 19 }), '/m.json');
    expect(refused).toThrow(/version 19\b/);
    expect(refused).toThrow(/\b18\b/);
  });

  it('refuses a version 18 document carrying no machine block', () => {
    const refused = (): unknown => assertRenderable(
      oneForm({ machine: undefined }), '/m.json');
    expect(refused).toThrow(/carries no machine/);
  });

  it.each(REMOVED_BLOCKS)(
    'refuses a version 18 document carrying `%s`, naming it', (key) => {
      const refused = (): unknown => assertRenderable(
        oneForm({ [key]: key === 'animation' ? { fps: 30, frames: 360 } : {} }),
        '/m.json');
      expect(refused).toThrow(new RegExp(`\`${key}\``));
      expect(refused).toThrow(/m\.json/);
    });

  it('refuses an expression naming `$t`, naming it and the expression', () => {
    const refused = (): unknown => assertRenderable(oneForm({
      root: node('root', [['r', '(crank + (360.0 * $t))', [0, 0, 1]]]),
    }), '/m.json');
    expect(refused).toThrow(/\$t/);
    expect(refused).toThrow(/\(crank \+ \(360\.0 \* \$t\)\)/);
    expect(refused).toThrow(/export the model again/);
  });

  it('refuses `$t` in a binding entry and a flexible parameter alike', () => {
    expect(() => assertRenderable(oneForm({
      bindings: [{ name: '_b0', expression: '(2.0 * $t)' }],
      root: node('root', [['r', '_b0', [0, 0, 1]]]),
    }), '/m.json')).toThrow(/\$t/);
    expect(() => assertRenderable(oneForm({
      root: node('engine', [], [
        spring({ params: { height: '(46.8 - (12.0 * $t))' } })]),
    }), '/m.json')).toThrow(/\$t/);
  });
});

describe('assertRenderable', () => {
  it('accepts Machinome and legacy solid-node document formats', () => {
    expect(() => assertRenderable(document(), '/m.json')).not.toThrow();
    expect(() => assertRenderable(
      document({ format: 'solid-node-export' }), '/legacy.json',
    )).not.toThrow();
  });

  it('refuses an unrelated document format', () => {
    expect(() => assertRenderable(
      document({ format: 'other-export' }), '/other.json',
    )).toThrow(/other-export/);
  });

  it('accepts an empty driver table', () => {
    expect(() =>
      assertRenderable(document({ drivers: {} }), '/m.json'),
    ).not.toThrow();
  });

  it('accepts a non-empty table whose ids its expressions declare', () => {
    // Stage 3a refused exactly this document. It now renders.
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      root: node('root', [], [
        node('x_axis', [], [
          node('carriage', [['t', ['(x_axis.motor * 0.0125)', '0', '0']]]),
        ]),
      ]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).not.toThrow();
  });

  it('refuses an expression naming an id the table does not declare', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      root: node('root', [], [
        node('z_axis', [['r', '(z_axis.motor * 0.1125)', [0, 0, 1]]]),
      ]),
    });

    expect(() => assertRenderable(manifest, '/m.json'))
      .toThrow(/z_axis\.motor/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  it('refuses a driver expression under an empty table too', () => {
    const manifest = document({
      drivers: {},
      root: node('root', [['t', ['(x_axis.motor * 0.0125)', '0', '0']]]),
    });

    expect(() => assertRenderable(manifest, '/m.json'))
      .toThrow(/x_axis\.motor/);
  });

  it('names the undeclared id even beside a legal one', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      root: node('root', [['t', [
        '((x_axis.motor * 0.0125) + (y_axis.motor * 0.0125))', '0', '0',
      ]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json'))
      .toThrow(/y_axis\.motor/);
  });
});

// Schema v3 (the flexible node shape). The producer emits the LOWEST
// version its content needs, so this viewer accepts the whole range it
// can render and refuses anything outside it -- the same posture it
// takes toward a `tech` it cannot evaluate, and for the same reason:
// a schema this build cannot read is not a document to guess at.
describe('assertRenderable on a flexible document', () => {
  it('accepts a document carrying a flexible node', () => {
    const manifest = document({
      drivers: { 'valvetrain.lift': lift },
      root: node('engine', [], [node('valvetrain', [], [spring()])]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).not.toThrow();
  });

  it('refuses a technology it cannot evaluate, naming node and tech', () => {
    const manifest = document({
      drivers: { 'valvetrain.lift': lift },
      root: node('engine', [], [spring({ tech: 'wibble' })]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/spring/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/wibble/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/molejo/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  // A `tech` this viewer evaluates, carrying a spec its bundled evaluator
  // cannot read -- what a document written for an older molejo is. The
  // document is refused whole, like an unevaluable technology, rather
  // than loading a tree that throws on a later frame.
  it('refuses a spec its evaluator cannot read, naming node and reason', () => {
    const manifest = document({
      drivers: { 'valvetrain.lift': lift },
      root: node('engine', [], [
        spring({ spec: { ...SPRING_SPEC, molejo: 1 } }),
      ]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/spring/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/spec\.molejo/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  it('refuses a version it does not render, naming it and the ones it does', () => {
    // OpenSpec `run-in-the-worker`: version 5 is now RENDERED (see the
    // `assertRenderable on a document carrying a program` suite below),
    // so the version this test names moved to 6. OpenSpec
    // `execute-the-self-read`: version 6 is now rendered too, so it
    // moved again to 7. OpenSpec `execute-the-selection`: version 7 --
    // a program carrying a BLOCK -- is rendered too, so it moves to 8:
    // the next one still refused, and the same sentence a version 5
    // document got from every viewer released so far. OpenSpec
    // `execute-the-commit`: version 8 -- a root that declares a State --
    // is rendered too, so it moves to 9. OpenSpec
    // `execute-running-play`: version 9 carries PLAY, so it moves to 10.
    // `execute-running-time-drives`: version 10 is executed; 11 is refused.
    // `read-a-conditional`: version 15 is read, so the refused one is 16.
    // `draw-a-part-in-its-material`: version 16 is read; 17 is refused.
    // `unify-the-simulation-model`: version 17, the one form, is read;
    // 18 is refused. `draw-a-coat-and-a-sheen`: the one form's looks may
    // carry a coat and a sheen, and 18 is still the refused one.
    // `draw-a-figure`: version 18, which may carry figures, is read; 19 is
    // refused.
    const manifest = document({
      version: 19 as unknown as Manifest['version'],
      root: node('root', []),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/\b19\b/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/version 18\b/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  it('holds a `params` expression to the same drivers table', () => {
    // `params` is an expression like any other, so an id its own table
    // does not declare is the same malformed document as an operation's
    // -- there is no value to bind, and evaluating it anyway would show
    // a wrong SHAPE instead of a wrong pose.
    const manifest = document({
      drivers: {},
      root: node('engine', [], [spring()]),
    });

    expect(() => assertRenderable(manifest, '/m.json'))
      .toThrow(/valvetrain\.lift/);
  });

});

// OpenSpec `read-expression-bindings` (design D7). Version 4's `bindings`
// table is validated at load, beside every refusal already here: a
// malformed table is refused naming the entry, a dangling reference is
// refused naming it (whether reached from an operation, a flexible
// `params` entry, or another binding's own expression), and a name that
// IS a binding is never reported as an undeclared driver -- the
// grasshopper document's exact shape, an empty `drivers` table whose
// every operation names an entry.
describe('assertRenderable on a document carrying bindings', () => {
  it('accepts a document carrying a table', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [{ name: '_b0', expression: '(360.0 * x_axis.motor)' }],
      root: node('root', [['r', '_b0', [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).not.toThrow();
  });

  it('is a binding name, not an undeclared driver -- the grasshopper document\'s own shape', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [
        { name: '_b0', expression: '(x_axis.motor * 43200.0)' },
        { name: '_b1', expression: 'floor(_b0)' },
      ],
      root: node('escapement', [['r', '_b1', [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).not.toThrow();
  });

  it('refuses an operation naming an entry the table does not carry', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [{ name: '_b0', expression: 'x_axis.motor' }],
      root: node('root', [['r', '_b99', [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/_b99/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  it('reaches assertRenderable, rather than raising bare, for a malformed table', () => {
    // The 1.1 shape-and-validation cases, reached through the loader
    // this time: `bindingTable` throws, and `assertRenderable` -- which
    // calls it before walking a single expression -- does not catch or
    // reword it.
    const manifest = document({
      bindings: [
        { name: '_b0', expression: 'x_axis.motor' },
        { name: '_b0', expression: '(2.0 * x_axis.motor)' },
      ],
      root: node('root', []),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/_b0/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/m\.json/);
  });

  it('refuses an undeclared driver id named from an ENTRY\'s own expression', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [{ name: '_b0', expression: '(y_axis.motor * 2.0)' }],
      root: node('root', [['r', '_b0', [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/y_axis\.motor/);
  });

  it('refuses a flexible leaf\'s `params` naming a dangling entry', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [{ name: '_b0', expression: 'x_axis.motor' }],
      root: node('engine', [], [spring({ params: { height: '_b99' } })]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/_b99/);
  });

  it('resolves a chain of entries reached from an operation', () => {
    const manifest = document({
      drivers: { 'x_axis.motor': motor },
      bindings: [
        { name: '_b0', expression: '(x_axis.motor * 2.0)' },
        { name: '_b1', expression: '(_b0 + x_axis.motor)' },
      ],
      root: node('root', [['r', '_b1', [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).not.toThrow();
  });
});

// D10: an expression form the shared evaluation cannot support -- an
// inline function, which nothing the producer emits carries -- is
// refused when the document is LOADED, beside the refusals above.
// `assertRenderable` already walks every operation's and every
// flexible node's `params` expression through `freeVariables` before
// anything is rendered, so once that walk reads the shared DAG this
// refusal happens here, with no change to viewer.ts.
describe('assertRenderable refuses an inline function (D10)', () => {
  it('names the form and quotes the expression, for an operation', () => {
    const expression = '(x => x + 1)';
    const manifest = document({
      root: node('root', [['r', expression, [0, 0, 1]]]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/Func/);
    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/x => x \+ 1/);
  });

  it('names the form and quotes the expression, for a flexible `params` entry', () => {
    const manifest = document({
      drivers: {},
      root: node('engine', [], [
        spring({ params: { height: '(x => x + 1)' } }),
      ]),
    });

    expect(() => assertRenderable(manifest, '/m.json')).toThrow(/Func/);
  });

  it('truncates a very long refused expression rather than quoting it whole', () => {
    const expression = `(x => ${'1 + '.repeat(100)}1)`;
    const manifest = document({
      root: node('root', [['r', expression, [0, 0, 1]]]),
    });

    let message = '';
    try {
      assertRenderable(manifest, '/m.json');
    } catch (error) {
      message = error instanceof Error ? error.message : String(error);
    }
    expect(message.length).toBeLessThan(expression.length);
  });
});

// A refused mount must leave no hold on the shared table (D8): the
// spec's "disposing of the last viewer on the page leaves none of it"
// has to hold for a page whose viewer refused a document too, or a
// `machinome develop` session that republishes a broken document and then
// a good one leaks a hold forever -- no handle, no dispose(), and
// nothing ever brings the mount count back to zero. `mountRetained`
// (viewer.ts) is the fix: it retains the shared table ONLY once its
// `action` -- `mount()`'s initial document load, `loadDocument` ->
// `assertRenderable`, exactly the D10 refusal surface -- has already
// succeeded. `mount()` itself needs a DOM/WebGL environment this
// package's suite does not set up, so this exercises the extracted,
// directly-testable piece that carries the actual fix.
describe('mountRetained holds the shared table only for a mount that succeeded (D8)', () => {
  it('a refused action never retains, so one later successful mount/dispose cycle alone empties the table', async () => {
    const refusal = new Error('refused: undeclared driver');

    await expect(mountRetained(async () => {
      throw refusal;
    })).rejects.toThrow(refusal);

    // If the refused attempt above HAD retained (the bug), this single
    // balanced retain/release from a genuinely successful mount would
    // leave the earlier, dangling hold still standing, and the table
    // would NOT come back to empty.
    await mountRetained(async () => {
      prepare('(9100001 + 1)');
    });
    releaseExpressions();

    expect(expressionMetrics().nodes).toBe(0);
  });

  it('retains once the action succeeds, so its own dispose (a matching release) does empty the table', async () => {
    await mountRetained(async () => {
      prepare('(9200002 + 2)');
    });
    expect(expressionMetrics().nodes).toBeGreaterThan(0);

    releaseExpressions(); // the handle's dispose(), in the real mount()

    expect(expressionMetrics().nodes).toBe(0);
  });
});

// OpenSpec `draw-what-a-part-carries`, design D6: a `markings` list this
// viewer cannot read is refused BY NAME -- the document, the node and
// the marking -- before anything is rendered, on the surface an
// unreadable bindings table, an inexecutable program and an unresolvable
// controls table already stand on. Half-reading is the failure mode: a
// viewer that reads nine digits and silently drops the tenth shows a
// FALSE register.
describe('assertRenderable on a document carrying markings', () => {
  const marked = (markings: unknown, overrides: Partial<ManifestNode> = {}) => {
    const part = {
      ...node('dial', []), model: 'dial.stl', mtime: 1, ...overrides,
    } as ManifestNode & { markings?: unknown };
    part.markings = markings;
    return document({ root: node('root', [], [part as ManifestNode]) });
  };

  const digits = { name: 'digits', model: 'dial.marking-digits.stl',
                   color: '#FFFFFF', mtime: 2 };

  // The framework's marked bench is published at version 2 and no script
  // here regenerates it: its tree and drivers are read into the one form.
  const markedBench = (): Manifest => document({
    drivers: (markedFixture as unknown as Manifest).drivers,
    root: (markedFixture as unknown as Manifest).root,
  });

  it('accepts the marked bench the framework publishes', () => {
    expect(() => assertRenderable(markedBench(), '/marked.json')).not.toThrow();
  });

  it('accepts a marking whose optional mtime is absent', () => {
    const { name, model, color } = digits;
    expect(() => assertRenderable(marked([{ name, model, color }]), '/m.json'))
      .not.toThrow();
  });

  it('refuses a markings value that is not a list, naming document and node', () => {
    expect(() => assertRenderable(marked({ digits }), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*markings.*list/s);
  });

  it('refuses an entry that is not an object, naming where it is', () => {
    expect(() => assertRenderable(marked(['digits']), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*0.*object/s);
  });

  it('refuses a marking whose name is not a non-empty string', () => {
    expect(() => assertRenderable(
      marked([{ ...digits, name: '' }]), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*name/s);
    expect(() => assertRenderable(
      marked([{ ...digits, name: 7 }]), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*name/s);
  });

  it('refuses a marking that names no artifact, naming node and marking', () => {
    expect(() => assertRenderable(
      marked([{ ...digits, model: '' }]), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*"digits".*artifact/s);
    expect(() => assertRenderable(
      marked([{ ...digits, model: undefined }]), '/m.json'))
      .toThrow(/\/m\.json.*"dial".*"digits".*artifact/s);
  });

  it('refuses a colour that is not six hexadecimal digits', () => {
    for (const colour of ['white', '#FFF', '#GGGGGG', '#FFFFFFF', null, 16777215]) {
      expect(() => assertRenderable(
        marked([{ ...digits, color: colour }]), '/m.json'))
        .toThrow(/\/m\.json.*"dial".*"digits".*colour/s);
    }
  });

  it('refuses two markings of one node sharing a name', () => {
    expect(() => assertRenderable(marked([
      digits, { ...digits, model: 'other.stl' },
    ]), '/m.json')).toThrow(/\/m\.json.*"dial".*"digits".*twice/s);
  });

  it('refuses a markings list on a node that carries children', () => {
    expect(() => assertRenderable(
      marked([digits], { model: undefined, children: [node('pin', [])] }),
      '/m.json')).toThrow(/\/m\.json.*"dial".*rigid/s);
  });

  it('refuses a markings list on a flexible node', () => {
    const flexible = { ...spring(), model: undefined } as ManifestNode
      & { markings?: unknown };
    flexible.markings = [digits];
    expect(() => assertRenderable(
      document({ drivers: { 'valvetrain.lift': lift },
                 root: node('root', [], [flexible as ManifestNode]) }),
      '/m.json')).toThrow(/\/m\.json.*"spring".*rigid/s);
  });

  it('refuses the markings before the tree is walked for driver ids', () => {
    // Wrong in BOTH ways: the markings refusal is the one that fires,
    // because a marking is read where the node is visited and the
    // undeclared-driver report is assembled only after the whole walk.
    const bad = marked([{ ...digits, color: 'white' }],
                       { operations: [['r', 'nowhere.at.all', [0, 0, 1]]] });
    expect(() => assertRenderable(bad, '/m.json')).toThrow(/colour/);
  });

  it('validates a document with no markings key exactly as it did', () => {
    // The stripped twin of the committed fixture: the same document,
    // one `del` away, reaching exactly the validation it reached before
    // this viewer could read a markings list.
    const twin = markedBench();
    const strip = (one: ManifestNode) => {
      delete (one as { markings?: unknown }).markings;
      (one.children ?? []).forEach(strip);
    };
    strip(twin.root);
    expect(() => assertRenderable(twin, '/twin.json')).not.toThrow();
    expect(JSON.stringify(assertRenderable(twin, '/twin.json')))
      .toEqual(JSON.stringify(
        assertRenderable(markedBench(), '/marked.json')));
  });
});
