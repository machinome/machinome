/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The published entry point deliberately keeps the auto-mount contract. Hosts
// that need an imperative viewer import viewer.ts instead, whose module load is
// side-effect free.

import { mount, mountAt } from './viewer';
import { mountInspectorWith } from './inspector';
import { mountNavigator } from './navigator';
import { layoutChoice } from './layout';
import { exportPageInstant } from './options';
import { API_VERSION } from './version';

export { mount } from './viewer';
export { API_VERSION } from './version';
export { mountNavigator } from './navigator';
export type { NavigatorHandle, NavigatorOptions } from './navigator';
export { mountInspector } from './inspector';
export type { InspectorHandle, InspectorOptions } from './inspector';
export { mountDevelopment } from './develop';
export type { DevelopmentHandle, DevelopmentOptions } from './develop';
export const apiVersion = API_VERSION;

function autoMount(): void {
  const params = new URLSearchParams(window.location.search);
  // The instant the page states, `?t=` in elapsed seconds, the machine run
  // from rest to it before the first picture; `?autoplay=` and a `?t=`
  // that is no instant are refused on the page, nothing loaded.
  let instant: number | Error;
  try { instant = exportPageInstant(params); }
  catch (error) { instant = error instanceof Error ? error : new Error(String(error)); }
  document.querySelectorAll<HTMLElement>('[data-machinome-widget]').forEach(
    (element) => {
      const sourceUrl = element.dataset.machinomeWidget;
      if (!sourceUrl) {
        return;
      }
      if (instant instanceof Error) {
        element.textContent = `machinome-viewer: ${instant.message}`;
        return;
      }
      const at = instant;
      // The layout a container asks for (design D8): no attribute and no
      // query string mounts the plain viewer, unchanged from every page
      // written before this capability existed.
      const choice = layoutChoice(element.dataset, params);
      if (typeof choice.layout === 'object') {
        element.textContent = `machinome-viewer: unknown layout "${choice.layout.unknown}"`;
        return;
      }
      const mountHere: typeof mount = (target, url, options) =>
        mountAt(target, url, options ?? {}, at);
      const mounted = choice.layout === 'inspector'
        ? mountInspectorWith(mountHere, mountNavigator, element, sourceUrl,
                             { sidebar: choice.sidebar })
        : mountHere(element, sourceUrl, {});
      mounted.catch((error) => {
        element.textContent = `machinome-viewer: ${error.message}`;
        console.error(error);
      });
    },
  );
}

if (typeof document !== 'undefined') {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoMount);
  } else {
    autoMount();
  }
}
