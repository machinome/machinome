/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

import { build } from 'esbuild';
import { readFile } from 'node:fs/promises';

const pkg = JSON.parse(await readFile('package.json', 'utf8'));

// The banner is the notice every downstream copy of the bundle carries --
// in git, on PyPI, and in each `machinome export` directory a maker publishes.
// It names this bundle's licence, the licence of every package of the
// Machinome repository, and points at its source, and it retains the notices
// of the bundled dependencies: MIT's for three.js and jokenizer, Apache-2.0's
// attribution notice for molejo.
const banner = `/*!
 * machinome-viewer.js - the browser viewer for machinome models
 * machinome-viewer ${pkg.version} - viewer API ${pkg.machinomeViewerApi}
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 * Source: https://github.com/machinome/machinome
 *
 * Bundles three.js - Copyright 2010-2023 three.js authors
 *   MIT License - https://github.com/mrdoob/three.js/blob/dev/LICENSE
 * Bundles jokenizer - Copyright (c) 2018 Umut Özel
 *   MIT License - https://github.com/umutozel/jokenizer/blob/master/LICENSE
 * Bundles molejo - Copyright (C) 2026 Luis Henrique Cassis Fagundes
 *   Apache License 2.0 - https://github.com/LibreSolid/molejo/blob/main/LICENSE
 */`;

await build({
  entryPoints: ['src/widget.ts'],
  bundle: true,
  minify: true,
  format: 'iife',
  globalName: 'MachinomeViewer',
  outfile: 'dist/machinome-viewer.js',
  define: {
    __VIEWER_API_VERSION__: JSON.stringify(pkg.machinomeViewerApi),
    __DOCUMENT_VERSIONS__: JSON.stringify(pkg.machinomeDocumentVersions),
  },
  banner: { js: banner },
  logLevel: 'info',
});
