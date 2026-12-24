/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What the helper's public module (`index.tsx`) and its start (`start.tsx`)
// share, and an app does not import: the host the viewer hands an app, the
// context carrying it, the refusal a hook throws, and the error boundary
// around the app (OpenSpec `show-a-models-own-app`, design Decision 7).

import { Component, createContext } from 'react';
import type { ReactNode } from 'react';
import type { ViewerHandle } from '../src/viewer';

/** What the viewer's `start(host)` is given (design Decision 2). */
export interface AppHost {
  contract: 1;
  element: HTMLElement;
  viewport: HTMLElement;
  viewer: ViewerHandle;
  refuse(reason: string): void;
  /** End where they stand the signals of the call that answered `answer`
   * still on their way (the player's stop). */
  end(answer: Promise<unknown>): void;
  /** Call `listener` after each frame or operation in which a part can
   * have moved, until the answer is called (`usePlace`). */
  follow(listener: () => void): () => void;
}

export const HostContext = createContext<AppHost | null>(null);

/** The removed hooks of `@machinome/viewer/app`: the reason an app that
 * calls one is not shown. Spelled here and not in the viewer's table of
 * refusals (`src/refusals.ts`): an app's bundle reads no file of the
 * viewer outside `app/`. */
export const APP_REFUSALS = {
  usePose: 'usePose() is no longer a hook of @machinome/viewer/app: read the '
    + "machine's bank with useMachine(), whose bank holds every driver's value",
  usePlay: 'usePlay() is no longer a hook of @machinome/viewer/app: play an '
    + 'instruction with usePlayer(), whose play(name) sends it as a named signal',
};

/** A refusal the helper states itself, passed to the viewer verbatim. */
export class AppRefusal extends Error {}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

interface BoundaryProps {
  host: AppHost;
  children: ReactNode;
}

/** The error boundary around the app: an error thrown while it renders
 * refuses the app with its message, and the viewer shows the model with
 * the refusal in the app's place (design Decision 8). */
export class Boundary extends Component<BoundaryProps, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true };
  }

  componentDidCatch(error: unknown): void {
    this.props.host.refuse(error instanceof AppRefusal
      ? error.message : `it failed as it rendered: ${messageOf(error)}`);
  }

  render(): ReactNode {
    return this.state.failed ? null : this.props.children;
  }
}
