/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Where a part stands, by the name the model gives it (OpenSpec
// `unify-the-simulation-model`, "A page reads where a part stands"). The
// document's `places` gives each joint coordinate of its tree the expression
// over the bank its part is drawn at, in the coordinate's own unit, or a
// number where nothing moves it. Read when a page asks, over the bank the
// machine stands at, and never by the drawing: the values are kept apart
// from the pass a frame's pose makes.

import type { BindingTable } from './bindings';
import { KeptValues, prepare, withExpressions } from './expressions';
import type { Manifest } from './types';

/** The most names a refusal offers. */
const OFFERED = 6;

export class Places {
  private readonly kept = new KeptValues();

  constructor(private readonly table: ReadonlyMap<string, string | number> | null,
              private readonly bindings: BindingTable,
              private readonly inputs: ReadonlySet<string>,
              private readonly states: ReadonlySet<string>) {}

  /** The expressions of the table, for the document's own check of the
   * names they read. */
  expressions(): string[] {
    return [...this.table?.values() ?? []]
      .filter((place): place is string => typeof place === 'string');
  }

  /** Where `name` stands in `bank`. */
  at(name: string, bank: Readonly<Record<string, number>>): number {
    const place = this.table?.get(name);
    if (place === undefined) throw new Error(this.refusal(name));
    if (typeof place === 'number') return place;
    return withExpressions(() => Number(this.kept.valueOf(
      prepare(place), bank, this.bindings.roots())));
  }

  private refusal(name: string): string {
    const called = `machine().place('${name}')`;
    for (const [kind, names] of [
      ['inputs', this.inputs], ['states', this.states]] as const) {
      if (names.has(name)) {
        return `${called} reads where a part stands, and '${name}' is one of `
          + `its ${kind}: read machine().state()['${name}'].`;
      }
    }
    if (this.table === null) {
      return `${called}: this document publishes no places: export the model `
        + 'again with a current machinome. A model in which no part has a '
        + 'joint publishes none either.';
    }
    return `${called}: this machine has no joint '${name}'; near it: `
      + `${this.near(name).map((one) => `'${one}'`).join(', ')}.`;
  }

  /** The names that begin with the most segments of `name`, and among
   * them the ones that end as it does first. */
  private near(name: string): string[] {
    const asked = String(name).split('.');
    const shared = (one: string): number => {
      const parts = one.split('.');
      let count = 0;
      while (count < asked.length && parts[count] === asked[count]) count += 1;
      return count;
    };
    const ends = (one: string): number =>
      Number(one.split('.').pop() === asked[asked.length - 1]);
    const names = [...this.table!.keys()].sort();
    const most = Math.max(...names.map(shared));
    return names.filter((one) => shared(one) === most)
      .sort((a, b) => ends(b) - ends(a)).slice(0, OFFERED);
  }
}

/** The document's `places`, checked as a table; the names its expressions
 * read are the caller's to check with every other expression's. A document
 * without the key is one whose parts have no joint, or one exported before
 * places were published, and only a page that asks for one is refused. */
export function readPlaces(document: Manifest, sourceUrl: string,
                           bindings: BindingTable): Places {
  const raw: unknown = document.places;
  let table: Map<string, string | number> | null = null;
  if (raw !== undefined) {
    if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) {
      throw new Error(
        `${sourceUrl} declares a "places" value that is not an object. The `
        + 'document is malformed: export the model again.');
    }
    table = new Map();
    for (const [name, place] of Object.entries(raw)) {
      if (typeof place !== 'string'
          && !(typeof place === 'number' && Number.isFinite(place))) {
        throw new Error(
          `${sourceUrl}'s places "${name}" is neither an expression nor a `
          + 'number. The document is malformed: export the model again.');
      }
      table.set(name, place);
    }
  }
  return new Places(table, bindings, new Set(Object.keys(document.drivers ?? {})),
                    new Set(Object.keys(
                      (document as { states?: object }).states ?? {})));
}
