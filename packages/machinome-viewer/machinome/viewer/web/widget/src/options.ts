/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

import { refuseAutoplayQuery, refuseMountOptions } from './refusals';
import * as THREE from 'three';
import type {
  ViewerOptions, DriverControlsMode, PartControlsMode, VectorInput,
} from './viewer';
import type { ViewerView } from './camera';
import { assertSpeed } from './playback';

export interface ResolvedViewerOptions {
  renderMode: 'continuous' | 'on-demand';
  baseUrl: string | null;
  driverControls: DriverControlsMode;
  /** Whether the parts a document's controls table names are touchable
   * (OpenSpec `drive-the-run-by-touch`, design D14). INDEPENDENT of
   * `driverControls`: the two gate different pixels. */
  partControls: PartControlsMode;
  speed: number;
  view: ViewerView | null;
  up: THREE.Vector3;
  fov: number;
  className: string | null;
  role: string | null;
  ariaLabel: string | null;
}

/** What an on-demand mount accepts of the DOCUMENT (OpenSpec
 * the on-demand mount's change, design D1). The options cannot answer it: they are
 * resolved before the document is loaded, so the mount asks this at the
 * load and at every republish.
 *
 * Without a frame loop, a running PROGRAM cannot advance (its ticks are
 * the loop's), and a posed document's instructions are driver ramps the
 * loop advances. A machine needs neither: each request poses and
 * draws before it returns, and its two verbs that draw over wall seconds
 * refuse themselves (`assertFrameLoop`). */
export function assertOnDemandDocument(
  renderMode: 'continuous' | 'on-demand',
  document: { program?: unknown; machine?: unknown;
              instructions?: Record<string, unknown> },
): void {
  if (renderMode !== 'on-demand') return;
  if ('program' in document) {
    throw new Error(
      'on-demand rendering cannot run a program: a running machine '
      + 'advances in ticks the frame loop drives; mount it with '
      + "renderMode 'continuous'");
  }
  // Every document of the one form carries its machine, which an
  // on-demand mount runs by `machine().run(seconds)`.
  if ('machine' in document) return;
  if (Object.keys(document.instructions ?? {}).length > 0) {
    throw new Error('on-demand rendering requires a posed document without instructions');
  }
}

/** Refuse, under on-demand rendering, a verb that draws over WALL
 * SECONDS -- a played instruction, a running clock -- which only the
 * frame loop advances and an on-demand viewer does not run (design D4).
 * Called before the verb changes anything. */
export function assertFrameLoop(
  renderMode: 'continuous' | 'on-demand',
  verb: string,
  advice: string,
): void {
  if (renderMode !== 'on-demand') return;
  throw new Error(
    `${verb} needs the frame loop, which a renderMode 'on-demand' viewer `
    + `does not run. ${advice}`);
}

/** The instant the export page's query states, in elapsed seconds: `?t=`,
 * the machine run from rest to it before the first picture, or zero where
 * the page states none. `?autoplay=` is refused, and so is a `?t=` that is
 * not a finite number of seconds at or after zero. */
export function exportPageInstant(search: URLSearchParams): number {
  const autoplay = search.get('autoplay');
  if (autoplay !== null) refuseAutoplayQuery(autoplay);
  const stated = search.get('t');
  if (stated === null) return 0;
  const instant = Number(stated);
  if (!Number.isFinite(instant) || instant < 0) {
    throw new Error(
      `?t=${stated} is not an instant: ?t= states the seconds the machine `
      + 'runs from rest, a finite number at or after zero.');
  }
  return instant;
}

export function resolveOptions(
  options: ViewerOptions = {},
): ResolvedViewerOptions {
  // The options that paced the timeline or the stepped run are refused
  // first, before anything is resolved or loaded.
  refuseMountOptions(options as Record<string, unknown>);
  const renderMode = options.renderMode ?? 'continuous';
  if (!['continuous', 'on-demand'].includes(renderMode)) throw new Error('Unknown renderMode');
  if (renderMode === 'on-demand' && (options.driverControls !== 'none'
      || options.partControls !== 'none')) {
    throw new Error('on-demand rendering requires no interactive controls: '
      + "driverControls 'none' and partControls 'none'");
  }
  return {
    renderMode,
    baseUrl: options.baseUrl ?? null,
    // Presented by default: a self-contained export is opened by a maker
    // with no host code behind it.
    driverControls: options.driverControls ?? 'inline',
    // Presented by default, like the panel: a maker who opens a
    // self-contained export of a machine its author declared controls
    // on should be able to touch it.
    partControls: options.partControls ?? 'inline',
    // Real time by default.
    speed: options.speed === undefined ? 1 : assertSpeed(options.speed),
    view: options.view ? {
      camera: resolveVector(options.view.camera),
      target: resolveVector(options.view.target),
    } : null,
    up: resolveVector(options.up, [0, 0, 1]),
    fov: Number.isFinite(options.fov) && options.fov! > 0 ? options.fov! : 50,
    className: options.className ?? null,
    role: options.role ?? null,
    ariaLabel: options.ariaLabel ?? null,
  };
}

function resolveVector(
  value: VectorInput | undefined,
  fallback?: readonly [number, number, number],
): THREE.Vector3 {
  const selected = value ?? fallback;
  if (!selected) {
    throw new Error('a viewer vector is required');
  }
  if (Array.isArray(selected)) {
    return new THREE.Vector3(selected[0], selected[1], selected[2]);
  }
  return (selected as THREE.Vector3).clone();
}

export function resolveBaseUrl(sourceUrl: string, baseUrl?: string): string {
  const root = baseUrl ?? sourceUrl.replace(/[?#].*$/, '').replace(/[^/]*$/, '');
  // A document naming no directory is beside its models, not at the server
  // root -- './' keeps the base joinable without rooting it at the host.
  if (!root) return './';
  return root.endsWith('/') ? root : `${root}/`;
}

/** Whether this mount presents the panel (OpenSpec
 * `drive-the-run-on-screen`): the host must want the chrome, and the
 * document must carry a machine for there to be any. What is gated is the
 * pixels, not the interface -- a host that suppresses them keeps the whole
 * machine API. */
export function showsRunControls(
  mode: DriverControlsMode,
  carriesProgram: boolean,
): boolean {
  return mode === 'inline' && carriesProgram;
}

/** Whether this mount presents the PART affordance (OpenSpec
 * `drive-the-run-by-touch`, design D14).
 *
 * The same shape as the two switches above, and deliberately its OWN
 * switch: a host that builds its own instrument panel still wants the
 * dial pressable, and the shop floor is exactly that host. What is
 * gated is the cursor, the highlight, the title and the pick -- never
 * the interface: `controls()` answers and the run API is whole either
 * way.
 */
export function showsPartControls(
  mode: PartControlsMode,
  declaresControls: boolean,
): boolean {
  return mode === 'inline' && declaresControls;
}
