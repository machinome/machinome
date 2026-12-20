/*
 * Machinome - A framework for mechanical CAD projects
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The one-layer export's own app: the picture above a line naming the layer
// the document holds, or `whole` for a whole export. Nothing is drawn by
// the app.

import { Viewport, useLayers } from '@machinome/viewer/app';
import './app.css';

export default function ExportApp() {
  const { exported } = useLayers();
  return (
    <div className="export-app">
      <Viewport className="export-app-picture" />
      <div className="export-app-label">{exported?.label ?? 'whole'}</div>
    </div>
  );
}
