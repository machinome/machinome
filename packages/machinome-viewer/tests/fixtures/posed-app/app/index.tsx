/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// An app of a machine with no state: the picture above a bar holding the
// dial's angle, a button playing the declared instruction `Turn`, disabled
// while it plays, and a button per layer and one for the whole machine,
// the shown one pressed.

import { Viewport, useLayers, useMachine, usePlayer } from '@machinome/viewer/app';
import './app.css';

export default function PosedApp() {
  const { angle } = useMachine().bank;
  const { playing, play } = usePlayer();
  const { layers, shown, show } = useLayers();
  return (
    <div className="posed-app">
      <Viewport className="posed-app-picture" />
      <div className="posed-app-bar">
        <button type="button" className="posed-app-turn" disabled={playing !== null}
                onClick={() => { void play('Turn'); }}>Turn</button>
        <span className="posed-app-angle">{angle}</span>
        <button type="button" className="posed-app-layer" data-layer=""
                aria-pressed={shown === null} onClick={() => show(null)}>Whole machine</button>
        {layers.map((layer) => (
          <button key={layer.key} type="button" className="posed-app-layer"
                  data-layer={layer.key} aria-pressed={shown === layer}
                  onClick={() => show(layer)}>{layer.label}</button>
        ))}
      </div>
    </div>
  );
}
