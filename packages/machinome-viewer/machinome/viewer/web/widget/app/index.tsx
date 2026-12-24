/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// `@machinome/viewer/app`: the helper a model's own app imports (OpenSpec
// `show-a-models-own-app`, design Decision 7; `give-an-app-hooks-for-any-
// model`; `unify-the-simulation-model`, design Decision 5). Every hook works
// on every machine:
//
//   <Viewport/>    places the model's picture where the app renders it;
//   useViewer()    the mount's handle, whole;
//   useLayers()    the layers the document declares, the one shown, the
//                  one a one-layer export holds (`exported`), and the
//                  handle's `show`;
//   useMachine()   the machine's bank, re-rendering after every change of
//                  it the page is told of, whoever made it;
//   usePlace(name) where a part stands, by the name the model gives its
//                  joint, re-rendering in every frame the part moves in, a
//                  motor's alone included;
//   usePlayer()    plays a declared instruction as a named signal, and
//                  stops the one it plays where its inputs stand.
//
// `usePose()` and `usePlay()` are exported only to refuse an app that
// calls them, naming what to write.
//
// The viewer's own bundle carries none of this: React is the convention of
// the helper, bundled into each app by `app-build.mjs`.

import {
  useCallback, useContext, useEffect, useLayoutEffect, useRef, useState,
  useSyncExternalStore,
} from 'react';
import type { CSSProperties, JSX } from 'react';
import type { Layer, Outcome, ViewerHandle } from '../src/viewer';
import { APP_REFUSALS, AppRefusal, HostContext } from './host';
import type { AppHost } from './host';

function useHost(): AppHost {
  const host = useContext(HostContext);
  if (host === null) {
    throw new Error('@machinome/viewer/app is used outside a model\'s app '
                    + 'the viewer started');
  }
  return host;
}

/** The mount's handle, whole: every member a host page has. */
export function useViewer(): ViewerHandle {
  return useHost().viewer;
}

/** Where a part stands, in its joint's own unit, degrees or millimetres:
 * `name` is the joint as the model names it from its root, such as
 * `carriage.travel`. The component re-renders whenever that number changes,
 * whatever moved the part, a motor alone included, and in no frame that
 * leaves it where it stood. A name that is no joint of the machine refuses
 * the app, naming the ones near it, as `machine().place(name)` does. */
export function usePlace(name: string): number {
  const { viewer, follow } = useHost();
  // An app is shown only over a loaded document, which has its machine.
  const read = useCallback(() => viewer.machine()!.place(name), [viewer, name]);
  return useSyncExternalStore(follow, read);
}

/** What `useMachine()` answers: the machine's bank as `state()` answers
 * it, frozen, the clock `time` among its values. */
export interface MachineReading {
  bank: Readonly<Record<string, number>>;
}

export type { Layer };

/** One store per host: one subscription to the handle's
 * `onMachineChange`, and one cached reading, replaced exactly when a
 * notification arrives, so its identity changes exactly then. */
class MachineStore {
  private reading: MachineReading | null = null;
  private readonly callbacks = new Set<() => void>();
  private cancel: (() => void) | null = null;

  constructor(private readonly viewer: ViewerHandle) {}

  private read(): MachineReading {
    const machine = this.viewer.machine();
    // While no document is loaded there is no bank to read.
    const bank = machine === null ? {} : machine.state();
    return Object.freeze({ bank: Object.freeze({ ...bank }) });
  }

  getSnapshot = (): MachineReading => {
    if (this.reading === null) this.reading = this.read();
    return this.reading;
  };

  subscribe = (callback: () => void): (() => void) => {
    this.callbacks.add(callback);
    if (this.cancel === null) {
      this.cancel = this.viewer.onMachineChange(() => {
        this.reading = this.read();
        for (const one of [...this.callbacks]) one();
      });
      // A change made between the first render and this subscription
      // reached nobody: read again, and say so if it differs.
      const now = this.read();
      if (this.reading === null || !sameReading(this.reading, now)) {
        this.reading = now;
        callback();
      }
    }
    return () => {
      this.callbacks.delete(callback);
      if (this.callbacks.size === 0 && this.cancel !== null) {
        this.cancel();
        this.cancel = null;
      }
    };
  };
}

function sameReading(a: MachineReading, b: MachineReading): boolean {
  const keys = Object.keys(a.bank);
  if (keys.length !== Object.keys(b.bank).length) return false;
  return keys.every((key) => Object.is(a.bank[key], b.bank[key]));
}

/** The host's store in `stores`, made at its first use. */
function storeOf<S>(stores: WeakMap<AppHost, S>, host: AppHost,
                    make: (viewer: ViewerHandle) => S): S {
  let store = stores.get(host);
  if (store === undefined) {
    store = make(host.viewer);
    stores.set(host, store);
  }
  return store;
}

const machineStores = new WeakMap<AppHost, MachineStore>();

/** The machine's bank. The component re-renders after every change of it
 * the page is told of, whoever made it -- the app, the panel, a host
 * script, a frame in which a signal or an event moved it -- and the reading
 * it gets is the same object until one arrives: a frame in which only the
 * clock moved gives none. */
export function useMachine(): MachineReading {
  const host = useHost();
  const store = storeOf(machineStores, host,
                        (viewer) => new MachineStore(viewer));
  return useSyncExternalStore(store.subscribe, store.getSnapshot);
}

/** No longer a hook: refuses the app, naming `usePlayer()`. */
export function usePlay(): never {
  throw new AppRefusal(APP_REFUSALS.usePlay);
}

/** One store per host for a reading kept until what it holds changes: a
 * notification marks it stale, and the next read answers the same reading
 * when nothing in it differs, so a component is re-rendered only for a
 * change it can see. */
abstract class ReadingStore<T> {
  private reading: T | null = null;
  private stale = true;
  private readonly callbacks = new Set<() => void>();
  private cancel: (() => void) | null = null;

  constructor(protected readonly viewer: ViewerHandle) {}

  /** The reading now: `previous` itself when nothing it holds changed. */
  protected abstract read(previous: T | null): T;

  /** Call `changed` on every notification that may move the reading;
   * answer the unsubscription. */
  protected abstract listen(changed: () => void): () => void;

  getSnapshot = (): T => {
    if (this.stale || this.reading === null) {
      this.reading = this.read(this.reading);
      this.stale = false;
    }
    return this.reading;
  };

  subscribe = (callback: () => void): (() => void) => {
    this.callbacks.add(callback);
    if (this.cancel === null) {
      this.cancel = this.listen(() => {
        this.stale = true;
        for (const one of [...this.callbacks]) one();
      });
      // A change made between the first render and this subscription
      // reached nobody: read again, and say so if it differs.
      const before = this.reading;
      this.stale = true;
      if (this.getSnapshot() !== before) callback();
    }
    return () => {
      this.callbacks.delete(callback);
      if (this.callbacks.size === 0 && this.cancel !== null) {
        this.cancel();
        this.cancel = null;
        this.stale = true;
      }
    };
  };
}

/** What `useLayers()` answers. */
export interface LayersReading {
  /** The layers the document declares, as the handle's `layers()` answers them. */
  readonly layers: readonly Layer[];
  /** The layer shown, as the object `layers` holds, or null for the whole machine. */
  readonly shown: Layer | null;
  /** The layer the document holds when it is a one-layer export, as the
   * object `layers` holds, or null for a whole document. */
  readonly exported: Layer | null;
  /** The handle's `show`: one of `layers`, or null for the whole machine. */
  show(layer: Layer | null): void;
}

class LayersStore extends ReadingStore<LayersReading> {
  // One function for every reading the store answers.
  private readonly show = (layer: Layer | null): void => {
    this.viewer.show(layer);
  };

  protected read(previous: LayersReading | null): LayersReading {
    const layers = this.viewer.layers();
    // The handle reports the shown layer as a copy; the app is answered
    // the list's own object, so it compares layers by identity.
    const key = this.viewer.navigation().layer?.key;
    const shown = key === undefined
      ? null : layers.find((one) => one.key === key) ?? null;
    const exported = this.viewer.exported();
    if (previous !== null && previous.layers === layers
        && previous.shown === shown && previous.exported === exported) {
      return previous;
    }
    return Object.freeze({ layers, shown, exported, show: this.show });
  }

  protected listen(changed: () => void): () => void {
    return this.viewer.onAssemblyChange(changed);
  }
}

const layersStores = new WeakMap<AppHost, LayersStore>();

/** The layers the document declares, the one shown, and the handle's
 * `show`, on any model. The component re-renders when the list or the
 * shown layer changes, whoever changed it -- the app, the inspector, a host
 * script, a republish -- and gets the same reading until then. */
export function useLayers(): LayersReading {
  const host = useHost();
  const store = storeOf(layersStores, host,
                        (viewer) => new LayersStore(viewer));
  return useSyncExternalStore(store.subscribe, store.getSnapshot);
}

/** No longer a hook: refuses the app, naming `useMachine()`. */
export function usePose(): never {
  throw new AppRefusal(APP_REFUSALS.usePose);
}

/** What `usePlayer()` answers. */
export interface Player {
  /**
   * The instruction this call of the hook started and that is still playing, or null.
   * Null between two plays of a sequence. A play started elsewhere (the handle's
   * `signal`, another component's `usePlayer()`, a script on the page) is not reported.
   */
  readonly playing: string | null;
  /**
   * Play a declared instruction as a named signal, through the handle's `signal`,
   * stopping the one this player started before. Resolves 'stopped' when this player
   * stopped the play (its `stop()`, a later `play`, the component going away), and
   * 'ended' otherwise: every signal the play sent completed, was halted by a stop, or
   * was replaced from outside, which are not told apart. A refused instruction throws
   * the handle's own error and changes nothing. After the component went away it
   * sends nothing and resolves 'stopped'.
   */
  play(name: string): Promise<'ended' | 'stopped'>;
  /** Stop the instruction this player is playing: its signals end where their
   * inputs stand, `cancelled`. */
  stop(): void;
}

/** A play this player started, and whether this player stopped it. */
interface Started {
  answer: Promise<Outcome[]>;
  stopped: boolean;
}

/** Plays the machine's declared instructions, one at a time, and stops the
 * one playing. The player is this component's: it knows only the plays it
 * started, so an app calls it once and passes it down. The play is stopped
 * when the component goes away. */
export function usePlayer(): Player {
  const host = useHost();
  const viewer = host.viewer;
  const [playing, setPlaying] = useState<string | null>(null);
  const current = useRef<Started | null>(null);
  // Whether the component is still on the page: cleared by the effect's
  // cleanup and set again when the effect runs, so a development
  // double-invocation leaves it true. It starts true so that a child's
  // effect, which runs before this one, can already play.
  const present = useRef(true);

  useEffect(() => {
    present.current = true;
    return () => {
      present.current = false;
      const started = current.current;
      current.current = null;
      if (started !== null) {
        started.stopped = true;
        host.end(started.answer);
      }
    };
  }, [host]);

  const play = useCallback((name: string): Promise<'ended' | 'stopped'> => {
    // After the component went away nothing would stop a play: send none,
    // and answer as a play the unmount stopped does.
    if (!present.current) return Promise.resolve('stopped');
    const machine = viewer.machine();
    if (machine === null) {
      throw new Error(`usePlayer() cannot play '${name}': no document is loaded`);
    }
    // A refused name throws the handle's own error here, before anything
    // that plays is stopped.
    const answer = machine.signal(name);
    const started: Started = { answer, stopped: false };
    const previous = current.current;
    current.current = started;
    if (previous !== null) {
      // What the new play carries it has replaced already; the rest of the
      // previous play ends where it stands.
      previous.stopped = true;
      host.end(previous.answer);
    }
    setPlaying(name);
    return answer.then((): 'ended' | 'stopped' => {
      if (current.current === started) {
        current.current = null;
        setPlaying(null);
      }
      return started.stopped ? 'stopped' : 'ended';
    });
  }, [viewer, host]);

  const stop = useCallback((): void => {
    const started = current.current;
    if (started === null) return;
    current.current = null;
    started.stopped = true;
    host.end(started.answer);
    setPlaying(null);
  }, [host]);

  return { playing, play, stop };
}

export interface ViewportProps {
  className?: string;
  style?: CSSProperties;
}

/** The model's picture, where the app renders this: a `div` the app sizes,
 * into which the picture is moved; the picture follows its size. One per
 * app: a second takes the picture from the first. */
export function Viewport({ className, style }: ViewportProps): JSX.Element {
  const host = useHost();
  const place = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (place.current !== null) place.current.append(host.viewport);
  }, [host]);
  return <div ref={place} className={className} style={style} />;
}
