/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// An app of a motor: the picture above a bar holding where a blade stands
// and the motor's switch, each with how often it was rendered.

import { useRef } from 'react';
import { Viewport, useMachine, usePlace } from '@machinome/viewer/app';
import './app.css';

function Blade() {
  const turn = usePlace('b0.turn');
  const renders = useRef(0);
  renders.current += 1;
  return <output className="spinner-app-blade" data-renders={renders.current}>{turn}</output>;
}

function Switch() {
  const { on } = useMachine().bank;
  const renders = useRef(0);
  renders.current += 1;
  return <output className="spinner-app-switch" data-renders={renders.current}>{on}</output>;
}

export default function SpinnerApp() {
  return (
    <div className="spinner-app">
      <Viewport className="spinner-app-picture" />
      <div className="spinner-app-bar"><Blade /> <Switch /></div>
    </div>
  );
}
