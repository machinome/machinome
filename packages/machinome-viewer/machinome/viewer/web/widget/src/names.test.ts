/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// No name in the viewer says what sort of machine something is (OpenSpec
// `unify-the-simulation-model`, design Decision 12; the framework's design,
// section 21). The widget's source and tests, its app helper, and the
// package's Python and tests are read for the identifiers that said
// otherwise, in the text of every file but a JSON document and in the path
// of every file and directory, and each one found fails, by file and line.
// The words are spelled in one place besides this file: the table of
// refusals (`src/refusals.ts`, its test, and the app helper's own
// `app/host.tsx`, which an app's bundle reads in place of it). A file on
// the waiting list (`waiting.ts`) is read when its task takes it off.

import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { WAITING } from '../waiting';

const WIDGET = resolve(__dirname, '..');
const PACKAGE = resolve(WIDGET, '../../../..');

/** The identifiers that say what sort of machine something is. */
const IDENTIFIERS = new RegExp([
  'clock' + 'ed', 'Clock' + 'ed', 'CLOCK' + 'ED', 'un' + 'timed', 'UN' + 'TIMED',
  'mecha' + 'nistic', 'event_' + 'driven', 'event-' + 'driven', 'running_' + 'root',
  'Run' + 'Binder', 'Time\\.run' + 'ning', 'Time\\.ela' + 'psed', 'Time\\(lo' + 'op',
].join('|'));

/** The trees read, from the package's root. */
const TREES = [
  'machinome/viewer/web/widget/src',
  'machinome/viewer/web/widget/app',
  'machinome/viewer/web',
  'tests',
];

/** The table of refusals, which spells the words, and this file. */
const SPELLED = new Set([
  'machinome/viewer/web/widget/src/refusals.ts',
  'machinome/viewer/web/widget/src/refusals.test.ts',
  'machinome/viewer/web/widget/app/host.tsx',
  'machinome/viewer/web/widget/src/names.test.ts',
]);

/** The files on the waiting list, and the Python twin of the one task
 * 4.11 names with it. */
const WAITING_FILES = new Set([
  ...WAITING.map((one) => `machinome/viewer/web/widget/${one.file}`),
  'tests/test_follow_the_slider.py',
]);

const UNREAD = /\.(json|stl|step|stp|3mf|png|jpg|glb|gz|zip|pyc|lock|svg|woff2?)$/;

function walked(): string[] {
  const found = new Set<string>();
  const visit = (directory: string, top: boolean) => {
    for (const name of readdirSync(directory)) {
      if (name.startsWith('.') || name === 'node_modules' || name === '__pycache__'
          || name === 'dist' || (top && name === 'widget' && directory.endsWith('web'))) {
        continue;
      }
      const path = join(directory, name);
      found.add(relative(PACKAGE, path));
      if (statSync(path).isDirectory()) visit(path, false);
    }
  };
  for (const tree of TREES) visit(resolve(PACKAGE, tree), true);
  return [...found].sort();
}

function offences(): string[] {
  const found: string[] = [];
  for (const path of walked()) {
    if (SPELLED.has(path) || WAITING_FILES.has(path)) continue;
    if (IDENTIFIERS.test(path)) found.push(`${path}: the path`);
    const full = resolve(PACKAGE, path);
    if (statSync(full).isDirectory() || UNREAD.test(path)) continue;
    readFileSync(full, 'utf8').split('\n').forEach((line, index) => {
      if (IDENTIFIERS.test(line)) found.push(`${path}:${index + 1}: ${line.trim()}`);
    });
  }
  return found;
}

describe('no name says what sort of machine something is', () => {
  it('finds none in the widget, its app helper or the package\'s Python', () => {
    expect(offences()).toEqual([]);
  });

  it('reads what it says it reads', () => {
    const read = walked();
    expect(read).toContain('machinome/viewer/web/widget/src/viewer.ts');
    expect(read).toContain('machinome/viewer/web/capture.py');
    expect(read).toContain('tests/test_capture.py');
    expect(read).toContain('machinome/viewer/web/widget/app/index.tsx');
  });
});
