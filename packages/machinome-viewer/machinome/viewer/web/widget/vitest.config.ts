/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The viewer's API version is declared once, in package.json, and
// injected at build time by build.mjs. The suite must be given the same
// value from the same place, so a test can never agree with a bundle
// that was built from a different number.

import { readFileSync } from 'node:fs';
import { configDefaults, defineConfig } from 'vitest/config';
import { WAITING } from './waiting';

const pkg = JSON.parse(
  readFileSync(new URL('./package.json', import.meta.url), 'utf8'),
);

export default defineConfig({
  define: {
    __VIEWER_API_VERSION__: JSON.stringify(pkg.machinomeViewerApi ?? null),
    __DOCUMENT_VERSIONS__: JSON.stringify(
      pkg.machinomeDocumentVersions ?? null),
  },
  // The helper a model's app imports (`app/`, OpenSpec
  // `show-a-models-own-app`) is React written with the automatic runtime,
  // as `app-build.mjs` bundles it; the viewer's own sources carry no JSX.
  esbuild: { jsx: 'automatic' },
  // The one list of test files waiting for a later task (`waiting.ts`).
  test: {
    exclude: [...configDefaults.exclude, ...WAITING.map((one) => one.file)],
  },
});
