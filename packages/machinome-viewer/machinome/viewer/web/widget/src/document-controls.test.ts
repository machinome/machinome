/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The controls table at load, on the framework's own exports of the one
// form (version 18): `tests/fixtures/direct-motion/`, written by the
// framework's `tools/generate_control_fixtures.py`. A table the viewer
// cannot resolve is refused before anything is rendered; a machine that
// declares no `State` carries controls as any other does.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { assertRenderable } from './viewer';
import type { Manifest } from './types';

const FIXTURES = ['columns', 'selector', 'crank', 'tilted', 'register', 'linkage'];

function fixture(name: string): Manifest & Record<string, any> {
  const url = new URL(
    `../../../../../tests/fixtures/direct-motion/${name}/manifest.json`,
    import.meta.url);
  return JSON.parse(readFileSync(url, 'utf8'));
}

/** The `crank` export with one control replaced. */
function crankWith(name: string, changed: Record<string, unknown>): Manifest {
  const document = fixture('crank');
  document.controls[name] = { ...document.controls[name], ...changed };
  return document;
}

/** The `crank` export as its twin with no `State` publishes it: the same
 * drivers, instructions, tree and controls, an empty `states` table and no
 * relation. */
function stateless(): Manifest & Record<string, any> {
  const document = fixture('crank');
  document.states = {};
  document.machine = { ...document.machine, commits: [] };
  return document;
}

describe('assertRenderable on a document carrying controls', () => {
  it.each(FIXTURES)('reads the framework\'s %s export, in its own key order', (name) => {
    const document = fixture(name);
    expect(document.version).toBe(18);
    const { controls } = assertRenderable(document, `/${name}.json`);
    expect(controls.map((one) => one.name)).toEqual(Object.keys(document.controls));
  });

  it('reads parts moved by a curved law, by two inputs, by a state and by a motor', () => {
    // The framework measures `per_unit` at rest and publishes it: a law
    // that curves makes the pointer lead or lag the part, no more.
    const { controls } = assertRenderable(fixture('linkage'), '/linkage.json');
    expect(controls.map((one) => [one.name, one.kind, one.input])).toEqual([
      ['move table', 'slide', 'coarse'], ['press latch', 'button', null],
      ['press wheel', 'button', null], ['turn lever', 'turn', 'handle'],
    ]);
    // Two millimetres a step, and a quarter of a millimetre to each step.
    expect(controls[0].perUnit).toBe(8);
    expect(controls[3].perUnit).toBeCloseTo(20 * Math.PI / 3, 5);
  });

  it.each([
    ['at another ratio', 'turn lever', { per_unit: 20 }],
    ['at its ratio a step', 'move table', { per_unit: 2 }],
    ['by another input', 'move table', { input: 'handle' }],
    ['over an operation nothing moves', 'press latch', { operation_span: [1, 2] }],
    ['along another axis', 'move table', { axis: [0, 1, 0] }],
  ])('refuses a placement moved %s', (_what, name, changed) => {
    const document = fixture('linkage');
    document.controls[name] = { ...document.controls[name], ...changed };
    expect(() => assertRenderable(document, '/linkage.json'))
      .toThrow(new RegExp(`"${name}".*operation span`));
  });

  it('reads a button, a turn and a slide on a machine that declares no State', () => {
    const document = stateless();
    expect(document.states).toEqual({});
    const { controls } = assertRenderable(document, '/crank.json');
    expect(controls.map((one) => [one.name, one.kind])).toEqual([
      ['lift crank', 'slide'], ['rotate crank', 'turn'], ['turn crank', 'button'],
    ]);
    expect(controls[1].perUnit).toBe(360);
    expect(controls[1].origin).toEqual([0, 12, 0]);
    expect(controls[2].instruction).toBe('One revolution');
  });

  it('hands back [] for a document carrying no controls key', () => {
    const document = fixture('crank');
    delete document.controls;
    expect(assertRenderable(document, '/m.json').controls).toEqual([]);
  });

  it('refuses a part its own tree does not contain, naming it', () => {
    expect(() => assertRenderable(
      crankWith('rotate crank', { part: ['crank', 'knob'] }), '/m.json'))
      .toThrow(/Unknown assembly path: crank\/knob/);
  });

  it('refuses an instruction the document does not declare, naming what it does', () => {
    expect(() => assertRenderable(
      crankWith('turn crank', { instruction: 'Two revolutions' }), '/m.json'))
      .toThrow(/Two revolutions.*One revolution/s);
  });

  it('refuses a ratio of zero, saying the gesture has no quantum', () => {
    expect(() => assertRenderable(
      crankWith('rotate crank', { per_unit: 0 }), '/m.json')).toThrow(/quantum/);
  });

  it('refuses a span its input does not pose at the published ratio', () => {
    expect(() => assertRenderable(
      crankWith('rotate crank', { per_unit: 36 }), '/m.json'))
      .toThrow(/rotate crank.*crank\.turn.*rotation/s);
    expect(() => assertRenderable(
      crankWith('rotate crank', { input: 'elevation', per_unit: 8 }), '/m.json'))
      .toThrow(/rotate crank/);
  });

  it('reads a part whose law jumps a whole turn where the machine rests', () => {
    // `(-rotation) % 1` of a turn, as the framework publishes it: at rest it
    // stands at zero, and the least turn forward puts it just under 360. The
    // other way it moves by the published ratio, which is what is asked.
    const document = crankWith('rotate crank', { per_unit: -360 });
    const joint = document.root.children!.find((one) => one.name === 'crank')!;
    const turned = '((-rotation * 360) % 360)';
    joint.operations[1][1] = `(${turned} + (360 * (${turned} < 0)))`;
    const { controls } = assertRenderable(document, '/m.json');
    expect(controls.find((one) => one.name === 'rotate crank')!.perUnit)
      .toBe(-360);
    const wrong = structuredClone(document) as Manifest & Record<string, any>;
    wrong.controls['rotate crank'].per_unit = 360;
    expect(() => assertRenderable(wrong, '/m.json'))
      .toThrow(/not the complete placement of "crank\.turn"/);
  });

  it('refuses the table before the tree is walked for driver ids', () => {
    // A document that is wrong in BOTH ways: the controls refusal is the
    // one that fires, because the table is read before the walk.
    const document = crankWith('rotate crank', { per_unit: 0 });
    (document.root as { operations: unknown[] }).operations = [
      ['r', 'nowhere_at_all', [0, 0, 1]]];
    expect(() => assertRenderable(document, '/m.json')).toThrow(/quantum/);
  });
});
