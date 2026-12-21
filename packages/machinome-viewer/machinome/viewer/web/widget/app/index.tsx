/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// `@machinome/viewer/app`: the helper a model's own app imports (OpenSpec
// `show-a-models-own-app`, design Decision 7; `give-an-app-hooks-for-any-
// model`). Seven names:
//
//   <Viewport/>    places the model's picture where the app renders it;
//   useViewer()    the mount's handle, whole;
//   useLayers()    on any model, the layers the document declares, the one
//                  shown, the one a one-layer export holds (`exported`),
//                  and the handle's `show`;
//   useMachine()   the clocked machine's committed bank and whether a
//                  transition is being drawn, re-rendering after every
//                  change, whoever made it;
//   usePlay()      plays a clocked machine's declared instruction, as the
//                  panel's button does;
//   usePose()      a posed model's driver values, re-rendering after every
//                  change, whoever made it;
//   usePlayer()    plays a posed model's declared instructions, and stops
//                  the one it plays.
//
// The viewer's own bundle carries none of this: React is the convention of
// the helper, bundled into each app by `app-build.mjs`.

import {
  useCallback, useContext, useEffect, useLayoutEffect, useRef, useState,
  useSyncExternalStore,
} from 'react';
import type { CSSProperties, JSX } from 'react';
import type { ClockedRequest, Layer, ViewerHandle } from '../src/viewer';
import type { TriggerHandle } from '../src/drivers';
import { AppRefusal, HostContext } from './host';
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

/** What `useMachine()` answers: the committed bank, frozen, and whether a
 * drawn transition is running. While one runs, the bank already stands at
 * its end. */
export interface MachineReading {
  bank: Readonly<Record<string, number>>;
  drawing: boolean;
}

export type { Layer };

const NOT_CLOCKED = 'this model is not a clocked machine; ';
const NOT_POSED = 'this model is not posed; ';

/** A model is posed when it carries no machine. */
function posed(viewer: ViewerHandle): boolean {
  return viewer.machine() === null;
}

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
    // A republish that took the machine away: the hook refuses on its
    // next render; the store keeps answering.
    if (machine === null) {
      return Object.freeze({ bank: Object.freeze({}), drawing: false });
    }
    return Object.freeze({
      bank: Object.freeze({ ...machine.state() }),
      drawing: machine.drawing(),
    });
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
  if (a.drawing !== b.drawing) return false;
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

/** The clocked machine's committed bank and whether a transition is being
 * drawn. The component re-renders after every change of either, whoever
 * made it -- the app, the panel of another page, a host script, the clock
 * -- and the reading it gets is the same object until one arrives. Refuses
 * the app on a model that is not a clocked machine. */
export function useMachine(): MachineReading {
  const host = useHost();
  if (host.viewer.machine() === null) {
    throw new AppRefusal(`${NOT_CLOCKED}useMachine() reads a clocked `
                         + 'machine\'s bank');
  }
  const store = storeOf(machineStores, host,
                        (viewer) => new MachineStore(viewer));
  return useSyncExternalStore(store.subscribe, store.getSnapshot);
}

/** A function that plays a declared instruction, as the panel's button
 * does: one request, its transition drawn over the declared duration. It
 * answers the request; a refusal is thrown as the machine's own error, for
 * the app to say where it wants. Refuses the app on a model that is not a
 * clocked machine. */
export function usePlay(): (name: string) => ClockedRequest {
  const viewer = useViewer();
  if (viewer.machine() === null) {
    throw new AppRefusal(`${NOT_CLOCKED}usePlay() plays a clocked `
                         + 'machine\'s instructions');
  }
  return useCallback((name: string): ClockedRequest => {
    const machine = viewer.machine();
    if (machine === null) {
      throw new AppRefusal(`${NOT_CLOCKED}usePlay() plays a clocked `
                           + 'machine\'s instructions');
    }
    throw new AppRefusal(`usePlay() plays trigger('${name}'), a request the `
                         + 'machine no longer answers');
  }, [viewer]);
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

/** What `usePose()` answers: every declared driver's value, by its id. */
export type Pose = Readonly<Record<string, number>>;

class PoseStore extends ReadingStore<Pose> {
  protected read(previous: Pose | null): Pose {
    const now: Record<string, number> = {};
    for (const id of Object.keys(this.viewer.drivers())) {
      now[id] = this.viewer.driver(id);
    }
    if (previous !== null && samePose(previous, now)) return previous;
    return Object.freeze(now);
  }

  protected listen(changed: () => void): () => void {
    // A republish reconciles the drivers and announces no driver change;
    // only the assembly notification that follows it says so.
    const drivers: () => void = this.viewer.onDriverChange(changed);
    const assembly = this.viewer.onAssemblyChange(changed);
    return () => { drivers(); assembly(); };
  }
}

function samePose(a: Pose, b: Pose): boolean {
  const keys = Object.keys(a);
  if (keys.length !== Object.keys(b).length) return false;
  return keys.every((key) => key in b && Object.is(a[key], b[key]));
}

const poseStores = new WeakMap<AppHost, PoseStore>();

/** A posed model's driver values, in native units, frozen. The component
 * re-renders after every change of a value, whoever made it -- its own
 * `setDriver`, a played instruction, a host script, a republish -- and gets
 * the same reading until one arrives. No value is limited to its range.
 * Refuses the app on a model that is not posed. */
export function usePose(): Pose {
  const host = useHost();
  if (!posed(host.viewer)) {
    throw new AppRefusal(`${NOT_POSED}usePose() reads a posed model's `
                         + 'drivers');
  }
  const store = storeOf(poseStores, host, (viewer) => new PoseStore(viewer));
  return useSyncExternalStore(store.subscribe, store.getSnapshot);
}

/** What `usePlayer()` answers. */
export interface Player {
  /**
   * The instruction this call of the hook started and that is still playing, or null.
   * Null between two plays of a sequence. A play started elsewhere (the handle's
   * `trigger`, another component's `usePlayer()`, a script on the page) is not reported.
   */
  readonly playing: string | null;
  /**
   * Play a declared instruction through the handle's `trigger`, stopping the one this
   * player started before. Resolves 'stopped' when this player stopped the play (its
   * `stop()`, a later `play`, the component going away), and 'ended' otherwise: the play
   * landed, or its drivers were taken over from outside, which are not told apart.
   * A refused instruction throws the handle's own error and changes nothing. After
   * the component went away it starts nothing and resolves 'stopped'.
   */
  play(name: string): Promise<'ended' | 'stopped'>;
  /** Stop the instruction this player is playing, where its drivers stand. */
  stop(): void;
}

/** A play this player started, and whether this player stopped it. */
interface Started {
  handle: TriggerHandle;
  stopped: boolean;
}

const NOT_PLAYER = `${NOT_POSED}usePlayer() plays a posed model's instructions`;

/** Plays a posed model's declared instructions, one at a time, and stops
 * the one playing. The player is this component's: it knows only the plays
 * it started, so an app calls it once and passes it down. The play is
 * cancelled when the component goes away. Refuses the app on a model that
 * is not posed. */
export function usePlayer(): Player {
  const viewer = useViewer();
  if (!posed(viewer)) throw new AppRefusal(NOT_PLAYER);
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
        started.handle.cancel();
      }
    };
  }, []);

  const play = useCallback((name: string): Promise<'ended' | 'stopped'> => {
    // After the component went away nothing would cancel a play: start
    // none, and answer as a play the unmount cancelled does.
    if (!present.current) return Promise.resolve('stopped');
    if (!posed(viewer)) throw new AppRefusal(NOT_PLAYER);
    // A refused name throws the handle's own error here, before anything
    // that plays is stopped.
    const handle: TriggerHandle = viewer.trigger(name);
    const started: Started = { handle, stopped: false };
    const previous = current.current;
    current.current = started;
    if (previous !== null) {
      previous.stopped = true;
      previous.handle.cancel();
    }
    setPlaying(name);
    return handle.done.then((): 'ended' | 'stopped' => {
      if (current.current === started) {
        current.current = null;
        setPlaying(null);
      }
      return started.stopped ? 'stopped' : 'ended';
    });
  }, [viewer]);

  const stop = useCallback((): void => {
    const started = current.current;
    if (started === null) return;
    current.current = null;
    started.stopped = true;
    started.handle.cancel();
    setPlaying(null);
  }, []);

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
