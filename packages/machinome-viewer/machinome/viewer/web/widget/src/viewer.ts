/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import {
  frameBounds, scriptedView, upDirectionChanged, ViewerView,
} from './camera';
import {
  AssemblyChangeNotifier, AssemblyListener, AssemblyNavigation,
  AssemblyNavigationState, Layer,
} from './assembly';
import {
  assertFrameLoop, assertOnDemandDocument,
  resolveBaseUrl, resolveOptions,
  showsPartControls, showsRunControls,
} from './options';
import {
  BreadcrumbSegment, displayValue, formatDisplay,
} from './controls';
import { DriverListener, DriverStore } from './drivers';
import { assertSpeed, ladderFor } from './playback';
import { formatOutcome } from './runControls';
import type { NudgePlan, OutcomeReport } from './runControls';
import { EvalScope, freeVariables, TIME_ID } from './evaluator';
import {
  validationProfileInspector, prepare, releaseExpressions, retainExpressions,
  structureOf, withDocumentLoad,
} from './expressions';
import type { DocumentSettlement, NodeId } from './expressions';
import { BindingTable, bindingTable, EMPTY_BINDINGS } from './bindings';
import { bankScope, posed } from './runtime/pose';
import { CLOCK, readMachine } from './runtime/document';
import { MACHINE_REFUSALS, VIEWER_REFUSALS, REMOVED_BLOCKS } from './refusals';
import type { MachineDocument, LoadedMachine } from './runtime/document';
import { clockAdvance } from './runtime/clock';
import { runtimeOf } from './runtime/machine';
import type {
  MachineRuntime, MachineRequest, MachineSnapshot, Outcome as RunOutcome, Run,
  SignalsAndRuns, SignalWords, Stop,
} from './runtime/machine';
import {
  panelControlLayer, panelFollowing, DEFAULT_NUDGE, dragOutcome,
  formatPanelOutcome, gestureSeconds, JOG_SECONDS, jogSignal, nudgeSignal,
  slideSignal, valueSignal,
} from './panelControls';
import type {
  PanelControlLayer, PanelInputControl, PanelInstructionControl,
  PanelOutcome, FollowedInput, Following,
} from './panelControls';
import { evaluatesTech, knownTechnologies, specRefusal } from './flexible';
import { operationsMatrix } from './operations';
import { AssemblyNode, AssemblyPath, LayerScope, WidgetTree } from './tree';
import {
  Manifest, ManifestDriver, ManifestInstruction, ManifestLayer, ManifestNode,
} from './types';
import {
  chooseMode, intersectPlane, MIN_RADIUS, normalize3, readControls,
  controlCoordinates,
  sub3, sweepAngle, TurnPlanner, visibleUpTo, worldLine, slidePosition,
} from './partControls';
import type {
  LoadedControl, Ray, SweepMode, Vec3, WorldLine,
} from './partControls';
import { API_VERSION, DOCUMENT_VERSIONS } from './version';
import {
  boundsOnScreen, projectToViewport, searchPoint, worldBounds,
} from './screen';
import type { CanvasBounds, Point, ScreenRect } from './screen';
import { drawOrderSort, highlightRequest, MaterialPresentation } from './presentation';
import { makeSurroundings } from './surroundings';
import { cameraReading, sameReading } from './picture';
import { assertLook, isChoice } from './color';
import type {
  HighlightOptions, HighlightRequest, OthersMode,
} from './presentation';
import {
  createFullscreenController, fullscreenRootFor,
} from './fullscreen';
import type { FullscreenController } from './fullscreen';
import { MachineChangeNotifier } from './machineChange';
import type { MachineChangeListener } from './machineChange';
import { readPlaces } from './places';
import type { Places } from './places';
import { mountApp, sameApp } from './app';
import type { ShownApp } from './app';
import type { ManifestApp } from './types';

export type AnimationMode = 'inline' | 'toggle' | 'none' | 'external';
// Whether the widget presents the driver chrome itself. A host building
// its own instrument panel on the driving API asks for 'none' and keeps
// every method below (ADR-056 stage 3c, design D9).
export type DriverControlsMode = 'inline' | 'none';
// Whether the widget makes the parts a document's `controls` table
// names touchable (OpenSpec `drive-the-run-by-touch`, design D14).
// INDEPENDENT of `driverControls`, because a host that builds its own
// instrument panel still wants the dial pressable. What it gates is the
// cursor, the highlight, the title and the pick; `controls()` answers
// and the run API is whole either way.
export type PartControlsMode = 'inline' | 'none';
/** A view as the viewer reads it back: detached copies (OpenSpec
 * `move-up-and-field-of-view`, design D1, D5). `up` is the adopted up
 * direction as it was supplied; `fov` the vertical field of view in
 * degrees. A mount's `view` option restores camera and target only. */
export interface View {
  camera: THREE.Vector3;
  target: THREE.Vector3;
  up: THREE.Vector3;
  fov: number;
}
export type { AssemblyNode, AssemblyPath } from './tree';
export type { AssemblyChange, AssemblyListener, AssemblyNavigationState, Layer } from './assembly';
export type { HighlightOptions, OthersMode };
export type VectorInput = THREE.Vector3 | readonly [number, number, number];
export interface ViewInput {
  camera: VectorInput;
  target: VectorInput;
  /** `setView` only: the up direction to adopt; omitted keeps it. */
  up?: VectorInput;
  /** `setView` only: the vertical field of view in degrees, strictly
   * between 0 and 180, to adopt; omitted keeps it. */
  fov?: number;
}

export interface ViewerOptions {
  /** On-demand capture: no background render loop. Accepts an externally
   * posed document without instructions or a machine (API 29),
   * never a running program. */
  renderMode?: 'continuous' | 'on-demand';
  baseUrl?: string;
  animation?: AnimationMode;
  driverControls?: DriverControlsMode;
  partControls?: PartControlsMode;
  time?: number;
  /** Playback speed as a multiple of real time, for a document whose
   * `animation.loop` says what a turn is; default 1. */
  speed?: number;
  autoplay?: boolean;
  view?: ViewInput;
  up?: VectorInput;
  fov?: number;
  className?: string;
  role?: string;
  ariaLabel?: string;
  /** The run's own options, for a document carrying a program
   * (OpenSpec `run-in-the-worker`). The step size is settable ONCE,
   * here, and never afterwards. */
  run?: {
    dt?: number;
    record?: number | null;
    autostart?: boolean;
    /** What the on-screen nudge and jog controls ASK FOR (OpenSpec
     * `drive-the-run-on-screen`): a relative travel over a duration,
     * and a rate in design units per simulated second. They configure
     * the request, never a coordinate. */
    nudge?: { amount?: number; seconds?: number };
    jog?: { rate?: number };
  };
}

/** What a page's signal answers for each input it moved: where the
 * signal got to, as a run lists it, and `stops`, every stop that halted
 * that input in the run that blocked it, each as that run reports it; an
 * empty list for a signal that completed or was cancelled. */
export interface Outcome extends RunOutcome {
  stops: Stop[];
}

/** The machine of every document, as a page drives it: its bank and the
 * session verbs, its inputs moved by SIGNALS, and its time, which runs
 * from the moment the document is loaded. */
export interface MachineHandle extends MachineRuntime {
  /** Send a signal: `name`, an input, carried `to` a value or `by` a
   * travel over `duration` seconds of the machine's time (one where none
   * is given), or, naming an instruction, the signals it states. Refused
   * by name when sent, changing nothing. Answers a promise of one entry per
   * input the signal moved, resolved when it has ended on every one:
   * `completed`, `blocked` by a stop, or `cancelled` -- replaced, or ended
   * by a restore or a reset; a blocked entry lists the stops that halted
   * its input. */
  signal(name: string, words?: SignalWords): Promise<Outcome[]>;
  /** Stop the machine's time where it stands: signals on their way wait. */
  stop(): void;
  /** Let the machine's time run again from where it stands. */
  run(): void;
  /** On a stopped machine, let `seconds` pass at once, as one run, posed
   * and drawn once; answers the run's record. Refused while time runs. */
  run(seconds: number): Run;
  /** Where the part that joint moves stands now, in the joint's own unit,
   * degrees or millimetres: `name` is the joint as the model names it from
   * its root, such as `carriage.travel`, whatever places the part -- a law,
   * a gear after a motor, a play, a mate. Refused for any other name,
   * naming the joints near it. */
  place(name: string): number;
  /** Refused, naming `signal(input, {to or by, duration})`
   * (`refusals.ts`, as are the six below). */
  move(input: string, request?: unknown): never;
  /** Refused, naming `signal(name)`. */
  trigger(name: string): never;
  /** Refused, naming `run(seconds)`. */
  step(): never;
  /** Refused, naming a motor written with `rate=` and a signal. */
  rate(input: string, rate: number): never;
  /** Refused: nothing replaces it. */
  clockPlaying(): never;
  /** Refused, naming `run()` and `stop()`. */
  setClockPlaying(playing: boolean): never;
  /** Refused: the bank at each frame is the motion. */
  drawing(): never;
}

export type { MachineRequest, MachineSnapshot, Run, SignalWords };

/** One declared control, as a host reads it (OpenSpec
 * `drive-the-run-by-touch`, design D15): its declaration carried
 * through, where its part stands on screen right now, and a point at
 * which a press actually reaches it right now.
 *
 * Positions are in VIEWPORT CSS pixels -- the frame every `DOMRect`
 * around them uses, and the frame a test's `page.mouse.click(x, y)`
 * takes -- so a host or a test acts on them without converting. */
export interface PartControlView {
  /** The table's key: the control's qualified display name. */
  name: string;
  kind: 'button' | 'turn' | 'slide';
  part: string[];
  /** A button's instruction. */
  instruction?: string;
  /** A turn's input. */
  input?: string;
  /** A turn's published ratio. */
  perUnit?: number;
  joint: string[];
  coordinate: string;
  axis: readonly number[];
  origin: readonly number[];
  operationSpan?: readonly [number, number];
  /** Reachable drag handle, or the part itself for one freedom. */
  gesturePoint: Point | null;
  /** The part's on-screen bounds, or null when the part is not visible
   * or is wholly off screen. */
  rect: ScreenRect | null;
  /** A point a press reaches this control at right now, or null when
   * none does. Found the way a press finds it -- by raycasting under
   * the same nearest-visible-hit rule -- because the centre of a dial's
   * bounding rectangle is its axle, which may be a hole. */
  point: Point | null;
}

/** Where an assembly path stands on screen, for the pose and camera the
 * host last set (OpenSpec `track-a-part-on-screen`, design D1-D3): the
 * rectangle enclosing its visible geometry and a point at which its
 * surface is the nearest visible one, in the frame `controls()` uses. */
export interface PartOnScreen {
  /** The projected world-aligned box of the path's visible meshes. It
   * encloses the part, may be larger than its silhouette, and is not
   * clipped to the canvas. */
  rect: ScreenRect;
  /** A point inside the canvas and `rect` whose nearest visible surface
   * belongs to the path, or null when no probe of the bounded search
   * finds one. */
  point: Point | null;
}

export interface ViewerHandle {
  dispose(): void;
  view(): View;
  /** Adopt and render a camera/target, and optionally an up direction
   * and a field of view, without reloading or changing machine state. */
  setView(view: ViewInput): void;
  reload(): Promise<void>;
  artifactChanged(path: string): Promise<void>;
  manifestChanged(): Promise<void>;
  assembly(): AssemblyNode;
  setRoot(path: AssemblyPath | null): void;
  setVisible(path: AssemblyPath, visible: boolean): void;
  /** The navigation state: the focused root, the explicitly hidden
   * paths and the shown layer, as a serializable snapshot the handle does
   * not later modify (design D1). Needs no tree and so never throws. */
  navigation(): AssemblyNavigationState;
  /** The layers the document declares, in its order, each a frozen
   * `{key, label}`; `[]` for a document that declares none. The same
   * array and objects until a document whose layers differ is installed
   * (OpenSpec `show-only-a-layer`, design Decision 2). */
  layers(): readonly Layer[];
  /** The layer the document declares under `key`. An unknown key throws,
   * naming it and the keys the document declares. */
  layer(key: string): Layer;
  /** The layer the document holds, when it is a one-layer export: the very
   * object `layers()` holds under the document's top-level `layer`, so an
   * app compares it by identity as it does the shown layer. `null` for a
   * whole document. Needs no tree and so never throws (OpenSpec
   * `export-one-layer`, design Decision 2). */
  exported(): Layer | null;
  /** Show only the parts on `layer`, or the whole machine for `null`. A
   * part the layer leaves out is absent: not drawn, not pressed, not
   * framed. The focused root and the hidden paths are not touched, and
   * the camera does not move. A string or an unknown key is refused by
   * name, changing nothing; every accepted call notifies
   * `onAssemblyChange` once. */
  show(layer: Layer | null): void;
  /** Subscribe to every accepted operation that publishes a tree or
   * moves the focused root or the visibility state -- a host call, the
   * widget's own breadcrumb, or a targeted update -- and returns a
   * function that cancels the subscription. The notification means the
   * state last read may be stale; it observes and must not be used to
   * drive the viewer from inside itself (design D4-D6, ADR-049). */
  onAssemblyChange(listener: AssemblyListener): () => void;
  /** Refused, naming `machine().run(seconds)` and the export page's
   * `?t=` (`refusals.ts`). */
  setTime(time: number): never;
  /** The speed: a positive multiple of real time, by which every
   * frame's wall seconds are multiplied into the machine's. */
  speed(): number;
  /** Set the speed; zero is refused naming `machine().stop()`, a negative
   * or non-finite value by its value. */
  setSpeed(speed: number): void;
  // The declared tables. Values are NATIVE driver units and ids are
  // verbatim from the document; `range` never clamps.
  drivers(): Record<string, ManifestDriver>;
  /** Refused, naming `machine().state()[id]`. */
  driver(id: string): never;
  /** Refused, naming `machine().signal(id, {to: value})`. */
  setDriver(id: string, value: number): never;
  /** Refused, naming `onMachineChange(listener)`. */
  onDriverChange(listener: DriverListener): never;
  instructions(): Record<string, ManifestInstruction>;
  /** Refused, naming `machine().signal(name)`. */
  trigger(name: string): never;
  /** Refused, naming `machine()`, which every machine has. */
  run(): never;
  /** The machine of the loaded document; `null` only while no document
   * is loaded. */
  machine(): MachineHandle | null;
  /** Subscribe to the machine's changes (OpenSpec
   * `show-a-models-own-app`, design Decision 6): the listener is called
   * with no argument, once, after every accepted operation that changes
   * the committed bank or starts or ends a drawn transition, whoever made
   * it -- the panel, a host's `machine()` call, the clock's transport, a
   * dragged slider, a drawing's last frame or its landing, a load or a
   * republish -- and never for a refused request. It means that what was
   * last read may be stale; it observes and must not drive the viewer
   * from inside itself (ADR-049). The subscription belongs to the mount,
   * so it survives a republish that replaces the machine. A document with
   * no machine never notifies. Returns the function that cancels
   * it. */
  onMachineChange(listener: MachineChangeListener): () => void;
  /** The controls the loaded document declares (design D15), with each
   * part's current on-screen rectangle and a point a press reaches it
   * at. `[]` for a document that declares none, and the FULL listing
   * even when the affordance is suppressed: what a presentation choice
   * gates is the pixels and the pointer, never the interface. */
  controls(): PartControlView[];
  /** Where any assembly path -- a part or a subassembly, `[]` for the
   * whole model -- stands on screen right now, whether or not the
   * document declares controls; null when none of its geometry is
   * visible or all of it is off the canvas. An unknown or ambiguous
   * path throws naming it. Reads the last state a host call left, and
   * draws, changes and notifies nothing (OpenSpec
   * `track-a-part-on-screen`, design D2-D7). */
  partOnScreen(path: AssemblyPath): PartOnScreen | null;
  /** Where a point in the scene's world coordinates lands on screen, in
   * the same viewport CSS pixels, or null at or behind the camera. A
   * point in front of the camera off the canvas answers a position
   * outside it. Draws, changes and notifies nothing (design D5, D6). */
  project(world: readonly [number, number, number]): Point | null;
  /** Tint every part under the named paths and keep, dim or ghost every
   * other part; draw that, and return the function that puts every
   * material back exactly and draws again. One highlight stands at a
   * time; a stale or repeated restore does nothing. Visibility, focus
   * and the navigation state are untouched, and nothing is notified
   * (OpenSpec `highlight-a-part`, design D1-D7). */
  highlight(paths: readonly AssemblyPath[], options?: HighlightOptions): () => void;
  apiVersion: number;
}

/** Runs `action`, then retains the shared expression table (D8) --
 * ONLY once `action` has already succeeded, never before. `action` is
 * `mount()`'s initial document load (`loadDocument` -> `assertRenderable`,
 * the D10 refusal surface: an unreadable document version, an
 * unevaluable flexible technology, an undeclared driver id, or an
 * unsupported expression form). Retaining first and releasing only in
 * `dispose()` would hold the table forever for a refused document --
 * no handle, so no dispose() ever runs to release it, and a `solid
 * develop` session that republishes a broken document and then a good
 * one leaks a hold the good document's own eventual dispose() cannot
 * clear either, since it is one mount, one retain. Retaining only
 * after success keeps the pairing obvious: every retain call sees the
 * handle it belongs to actually get built.
 *
 * Exported (rather than inlined in `mount()`) for its own test:
 * `mount()` needs a DOM/WebGL environment this package's suite does
 * not set up. */
export async function mountRetained<T>(action: () => Promise<T>): Promise<T> {
  const result = await action();
  retainExpressions();
  return result;
}

export async function mount(
  target: HTMLElement | string,
  sourceUrl: string,
  options: ViewerOptions = {},
): Promise<ViewerHandle> {
  return mountAt(target, sourceUrl, options, 0);
}

/** `mount`, the machine run from rest for `instant` seconds of its time,
 * with the signals on by default and nothing sent, before the first
 * picture is drawn: the export page's `?t=` (`widget.ts`). Not re-exported
 * from `widget.ts`: a page states an instant by the export page's query. */
export async function mountAt(
  target: HTMLElement | string,
  sourceUrl: string,
  options: ViewerOptions,
  instant: number,
): Promise<ViewerHandle> {
  const container = resolveContainer(target);
  const resolved = resolveOptions(options);
  const baseUrl = resolveBaseUrl(sourceUrl, resolved.baseUrl ?? undefined);
  // Full-screen viewing (OpenSpec `go-fullscreen`, design D1). The root is
  // the whole composed layout when `inspector.ts` registered one for this
  // container, or the container itself for a plain mount; the corner
  // button is anchored on the container either way (design D2). The
  // controller decides for itself whether full screen is available
  // (design D5) -- every call site below treats it uniformly.
  const fullscreenRoot = fullscreenRootFor(container);
  const fullscreen: FullscreenController = createFullscreenController(
    fullscreenRoot, container, resolved.renderMode);
  // The `.run-transport` and inline-styled `.animation-controls` bars this
  // mount currently has, kept so a rebuild of one chrome does not lose
  // track of what the other last built (design D2). Only an inline,
  // STYLED animation bar counts -- a toggled or externally driven one is
  // not "permanent" (design D2).
  let animationBarElement: HTMLElement | undefined;
  let runTransportElement: HTMLElement | undefined;
  // A model's own app (OpenSpec `show-a-models-own-app`). `appRecord` is
  // the loaded document's record; `viewport` is the PICTURE -- the canvas
  // and its corner control -- created only once an app is to be shown, so
  // a document naming no app keeps today's DOM; `shownApp` is the app this
  // mount runs, or its refusal (design Decisions 1, 4 and 9).
  let appRecord: ManifestApp | null = null;
  let viewport: HTMLElement | undefined;
  let shownApp: ShownApp | null = null;
  let appHandle: ViewerHandle | undefined;
  /** Whether this mount shows the document's app in place of its panels:
   * the document names one, the chrome is presented, and the frame loop
   * runs -- every on-demand mount already suppresses the chrome (design
   * Decision 1). A refusal record counts: its notice stands in the app's
   * place and no panel is built (Decision 8). */
  const showsApp = (): boolean => appRecord !== null
    && resolved.driverControls === 'inline'
    && resolved.renderMode === 'continuous';
  function placeFullscreenControl(): void {
    fullscreen.place({
      runTransport: runTransportElement,
      animationBar: animationBarElement,
      // In the picture's corner wherever an app placed it (design
      // Decision 4).
      corner: viewport,
    });
  }
  // One lighting for every part drawn in a colour: the surroundings made
  // below, as the scene's environment, and the sun (OpenSpec
  // `light-every-part-from-its-surroundings`).
  const scene = new THREE.Scene();
  const sun = new THREE.DirectionalLight(0xffffff, 1.5);
  sun.position.set(1, -1, 2);
  scene.add(sun);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  // Parts of one appearance share a material, so three.js's own opaque
  // sort, which reads `material.id`, would group them and change which of
  // two coincident surfaces shows. The viewer's sort reads each mesh's
  // place instead: the order the shipped per-part materials were made in
  // (OpenSpec `share-one-material-per-appearance`, design Decision 3).
  renderer.setOpaqueSort(drawOrderSort);
  // The surroundings, made here, synchronously, before anything is drawn
  // or loaded, so that the first picture of every way the viewer draws is
  // lit by them. three.js applies them to every `MeshStandardMaterial`
  // without a map of its own; no material is touched, and the background
  // stays null, so the canvas stays transparent where no part is
  // (`light-every-part-from-its-surroundings`, design Decisions 3 and 4).
  let surroundings = makeSurroundings(renderer);
  scene.environment = surroundings.texture;
  /** Releases the surroundings: before `renderer.dispose()`, which does
   * not release a target it was handed (design Decision 5). */
  const releaseSurroundings = (): void => {
    scene.environment = null;
    surroundings.dispose();
  };
  renderer.setPixelRatio(window.devicePixelRatio);
  container.style.position = 'relative';
  renderer.domElement.style.display = 'block';
  if (resolved.className !== null) {
    renderer.domElement.className = resolved.className;
  }
  if (resolved.role !== null) {
    renderer.domElement.setAttribute('role', resolved.role);
  }
  if (resolved.ariaLabel !== null) {
    renderer.domElement.setAttribute('aria-label', resolved.ariaLabel);
  }
  container.appendChild(renderer.domElement);

  const camera = new THREE.PerspectiveCamera(resolved.fov, 1, 0.1, 10000);
  // The up direction the viewer has adopted, as it was supplied: the
  // mount option until a host's `setView` supplies another, and what
  // every later framing keeps (OpenSpec `move-up-and-field-of-view`,
  // design D2). The field of view's state is `camera.fov` itself.
  let adoptedUp = resolved.up.clone();
  camera.up.copy(adoptedUp);
  let controls = new OrbitControls(camera, renderer.domElement);
  controls.rotateSpeed = 0.5;
  // The up direction the CURRENT orbit controls were built with: they
  // fix their orbit axis at construction, so a new direction needs new
  // controls (design D4).
  let orbitUp = adoptedUp.clone();
  // The part surface's view of the orbit: stable across a rebuild, so a
  // gesture that suspends orbiting suspends whichever controls exist.
  const orbit = {
    get enabled(): boolean { return controls.enabled; },
    set enabled(value: boolean) { controls.enabled = value; },
  };
  const rebuildOrbit = (): void => {
    const previous = controls;
    const next = new OrbitControls(camera, renderer.domElement);
    next.rotateSpeed = previous.rotateSpeed;
    next.enabled = previous.enabled;
    next.target.copy(previous.target);
    previous.dispose();
    controls = next;
    orbitUp = adoptedUp.clone();
  };

  let tree: WidgetTree | undefined;
  const pendingTrees = new Set<WidgetTree>();
  // The loaded document's bindings table (OpenSpec `read-expression-bindings`,
  // design D6): `EMPTY_BINDINGS` until the first successful load, and
  // installed into this field before the `tree.update(scope())` that
  // follows a (re)load -- the same place and order `drivers.reconcile(...)`
  // already runs before that update -- so no node can read a value
  // memoized against a table it no longer carries.
  let bindingsTable: BindingTable = EMPTY_BINDINGS;
  // The instant `$t` reads: a document of the one form reads none.
  const time = 0;
  let speed = resolved.speed;
  let disposed = false;
  const assemblyNavigation = new AssemblyNavigation();
  // The layers the installed document declares, frozen, replaced only
  // when a document whose list differs is installed (OpenSpec
  // `show-only-a-layer`, design Decision 2).
  let documentLayers: readonly Layer[] = Object.freeze([]);
  const installLayers = (declared: readonly ManifestLayer[] | undefined): void => {
    const next = declared ?? [];
    const same = next.length === documentLayers.length
      && next.every((one, index) => one.key === documentLayers[index].key
                    && one.label === documentLayers[index].label);
    if (!same) {
      documentLayers = Object.freeze(next.map(
        (one) => Object.freeze({ key: one.key, label: one.label })));
    }
  };
  // The layer the installed document holds, one of `documentLayers`'
  // own objects, or null for a whole document (OpenSpec
  // `export-one-layer`, design Decision 2). Set after `installLayers`.
  let documentExported: Layer | null = null;
  const installExported = (key: string | undefined): void => {
    documentExported = key === undefined
      ? null : documentLayers.find((one) => one.key === key) ?? null;
  };
  const layerScope = (declared: readonly ManifestLayer[] | undefined): LayerScope =>
    ({ order: (declared ?? []).map((one) => one.key), inherited: new Set() });
  // The public channel a host and this package's own future navigator
  // both read (design D4, ADR-049): no private path into the store,
  // mirroring drivers.ts's onDriverChange (`:709-714`). Notified once,
  // at the end of each operation that can move the state -- never from
  // inside AssemblyNavigation itself, which runs mid-update.
  const assemblyChanges = new AssemblyChangeNotifier();
  const requireLayer = (key: string): Layer => {
    const found = documentLayers.find((one) => one.key === key);
    if (found === undefined) {
      const names = documentLayers.map((one) => one.key);
      throw new Error(
        `Unknown layer '${key}': this document declares `
        + (names.length === 0 ? 'no layer' : `the layers ${names.join(', ')}`));
    }
    return found;
  };
  const notifyAssemblyChange = (): void => {
    if (!tree) {
      return;
    }
    assemblyChanges.notify({
      assembly: tree.assembly(),
      navigation: assemblyNavigation.state(),
    });
  };
  // One driver state for this mount, reconciled (not replaced) when the
  // document is republished, so a host's listeners and its current pose
  // survive a live rebuild.
  const drivers = new DriverStore();
  // The machine of a version 8 document (OpenSpec
  // `execute-the-commit`). A document carrying none never builds one,
  // and every version 1 to 7 mount is untouched by all of this. The
  // executor is SYNCHRONOUS and on this thread: a request is one
  // gesture, one solve, one pose (design §3).
  let loadedMachine: LoadedMachine | null = null;
  let machine: (MachineRuntime & SignalsAndRuns) | undefined;
  // The machine's change notification, on the MOUNT, so a subscription
  // survives a republish that replaces the machine (OpenSpec
  // `show-a-models-own-app`, design Decision 6). An operation that can
  // change the committed bank or start or end a drawing runs inside
  // `machineOperation`; what it changed is MARKED where it happens (the
  // pose hook, a drawing set or cleared); and the one notification is
  // sent when the OUTERMOST operation returns, so a gesture that lands a
  // drawing and makes a request -- one accepted operation -- notifies
  // once, after its bank is committed and its panel written, and a
  // refused request, which marks nothing, notifies nobody.
  const machineChanges = new MachineChangeNotifier();
  let machineDepth = 0;
  let machineChanged = false;
  // The same for the app this mount hosts, told also of a frame in which
  // only a motor moved its parts (`usePlace`), of which a page that reads
  // the bank is told nothing.
  const placeChanges = new MachineChangeNotifier();
  let placesMoved = false;
  // Each machine's own places, by the last document installed over it, so
  // a handle a page kept reads what it stands by.
  const placesOf = new WeakMap<object, Places>();
  const markMachineChanged = (): void => { machineChanged = true; };
  function machineOperation<T>(action: () => T): T {
    machineDepth += 1;
    try {
      return action();
    } finally {
      machineDepth -= 1;
      if (machineDepth === 0) {
        const [told, followed] = [machineChanged, placesMoved];
        machineChanged = false;
        placesMoved = false;
        if (told && !disposed) machineChanges.notify();
        if (followed && !disposed) placeChanges.notify();
      }
    }
  }
  /** A load or a republish built, rebuilt or kept the machine: notified
   * at once, after it is installed (design Decision 6). */
  const notifyMachineInstalled = (): void => {
    machineChanged = false;
    placesMoved = false;
    if (!disposed) machineChanges.notify();
    if (!disposed) placeChanges.notify();
  };
  let panelChrome: PanelChrome | undefined;
  const panelNudge: Record<string, number> = {};
  let panelOutcomes: Record<string, PanelOutcome | null> = {};
  // The machine's TIME runs from the moment it is loaded, every frame
  // running it by the frame's wall seconds times the speed (`runFrame`);
  // a run a frame makes that the machine refuses stops it and is reported
  // across the panel (`clockRefusal`) rather than made again sixty times a
  // second. `framing` is true while a frame's run poses: the tree is
  // updated where it reads what moved, and the frame loop draws.
  // `clockWidth` is the width of the widest elapsed reading shown so far.
  let timeRuns = true;
  let framing = false;
  // Whether the mount has answered its handle: no frame runs the machine
  // before, so a page that stops it as soon as it has the handle gets it at
  // rest at time zero.
  let handed = false;
  // The answers owed to the page for the signals on their way, one per
  // input: the signal's group (one promise per call of `signal`), its place
  // in the group, where its input stood when it was sent and the input's
  // scale, so a replaced signal is answered with the travel it made.
  interface OwedGroup {
    inputs: readonly string[];
    entries: (Outcome | null)[];
    resolve: (list: Outcome[]) => void;
  }
  interface Owed {
    group: OwedGroup;
    index: number;
    origin: number;
    scale: number | null;
  }
  const owed = new Map<string, Owed>();
  // The group each promise a signal answered belongs to, so the viewer can
  // end that call's signals where they stand (`endSignal`).
  const groups = new WeakMap<Promise<Outcome[]>, OwedGroup>();
  const answerOwed = (input: string, status: Outcome['status'],
                      admitted: number, stops: Stop[] = []): void => {
    const one = owed.get(input);
    if (one === undefined) return;
    owed.delete(input);
    one.group.entries[one.index] = { input, status, admitted, stops };
    if (one.group.entries.every((entry) => entry !== null)) {
      one.group.resolve(one.group.entries as Outcome[]);
    }
  };
  /** End the answer owed on each of `inputs` `cancelled`, with the travel
   * its input made from where it stood when sent to where it stands in
   * `standing`. */
  const cancelOwed = (inputs: Iterable<string>,
                      standing: Record<string, number>): void => {
    for (const input of [...inputs]) {
      const one = owed.get(input);
      if (one === undefined) continue;
      const travel = standing[input] - one.origin;
      answerOwed(input, 'cancelled',
                 one.scale === null ? travel : travel * one.scale);
    }
  };
  /** What a run says of the signals owed an answer: an ended one answered
   * with its status and travel, a blocked one with every stop of the run
   * that halted its input -- a stop names the inputs it halted in its
   * `signals` --, each the page's own copy. A `cancelled` entry is a
   * replaced signal, which was answered when it was replaced. */
  const settleOwed = (ran: Run): void => {
    for (const entry of ran.signals) {
      if (entry.status === 'completed') {
        answerOwed(entry.input, entry.status, entry.admitted);
      } else if (entry.status === 'blocked') {
        const stops = ran.stops
          .filter((stop) => Object.prototype.hasOwnProperty.call(
            stop.signals, entry.input))
          .map((stop) => ({ ...stop, signals: { ...stop.signals } }));
        answerOwed(entry.input, entry.status, entry.admitted, stops);
      }
    }
  };
  /** Send a signal to `started`: the one door of the handle, the panel and
   * the parts, so a signal sent on screen and one a page sends are the same
   * to the machine. Refused when sent, by name, changing nothing; otherwise
   * answers the promise of one entry per input it moved, resolved when every
   * one has ended. */
  const sendSignal = (started: MachineRuntime & SignalsAndRuns, name: string,
                      words?: SignalWords): Promise<Outcome[]> => {
    const declared = loadedMachine?.instructions[name];
    const inputs = declared === undefined ? [name]
      : Object.keys((declared.by ?? declared.targets) as Record<string, number>);
    const standing = started.snapshot().bank;
    // Refused when sent, changing nothing.
    started.signal(name, words);
    // A signal on an input replaces the one on its way, which is answered
    // `cancelled` now with the travel it made.
    cancelOwed(inputs, standing);
    let resolve: (list: Outcome[]) => void = () => undefined;
    const answered = new Promise<Outcome[]>((done) => { resolve = done; });
    const group: OwedGroup = { inputs, entries: inputs.map(() => null), resolve };
    groups.set(answered, group);
    inputs.forEach((input, index) => {
      owed.set(input, {
        group, index, origin: standing[input],
        scale: loadedMachine?.drivers[input]?.scale ?? null,
      });
    });
    return answered;
  };
  /** End where they stand, `cancelled`, the signals of the call that
   * answered `answer` still on their way: a player's stop and a released
   * jog. A signal another call has replaced since is that call's, and is
   * left alone. The viewer's own operation, no member of the page's
   * handle. */
  const endSignal = (answer: Promise<Outcome[]>): void => machineOperation(() => {
    const started = machine;
    const group = groups.get(answer);
    if (started === undefined || group === undefined) return;
    const mine = group.inputs.filter((input) => owed.get(input)?.group === group);
    if (mine.length === 0) return;
    const standing = started.snapshot().bank;
    started.end(mine);
    cancelOwed(mine, standing);
  });

  /** What a signal's entries say at the control that sent it: one status
   * for the gesture -- blocked if any input was, cancelled if any was ended
   * otherwise, completed when all arrived -- and every entry, in the input's
   * own unit. */
  const reportOf = (entries: readonly Outcome[]): PanelOutcome => {
    const status = entries.some((one) => one.status === 'blocked') ? 'blocked'
      : entries.some((one) => one.status === 'cancelled') ? 'cancelled'
        : 'completed';
    const first = entries[0];
    return {
      status,
      admitted: first === undefined ? null : first.admitted,
      unit: first === undefined ? null
        : loadedMachine?.drivers[first.input]?.unit ?? null,
      message: null,
      stops: entries.flatMap((one) => one.stops),
      entries: entries.map((one) => ({
        ...one, unit: loadedMachine?.drivers[one.input]?.unit ?? null,
      })),
    };
  };

  /** The last signal each control sent, by its key. */
  const latest = new Map<string, Promise<Outcome[]>>();

  /** A restore and a reset, whoever asked: every signal on its way ends
   * `cancelled` where its input stood, a held jog lets go, and the panel
   * reads the new bank. */
  const restoreMachine = (started: MachineRuntime & SignalsAndRuns,
                          state: MachineSnapshot): void => machineOperation(() => {
    const standing = started.snapshot().bank;
    started.restore(state);
    jogs.clear();
    cancelOwed(owed.keys(), standing);
    rebuildPanelChrome();
  });
  const resetMachine = (started: MachineRuntime & SignalsAndRuns): void =>
    machineOperation(() => {
      const standing = started.snapshot().bank;
      started.reset();
      jogs.clear();
      cancelOwed(owed.keys(), standing);
      rebuildPanelChrome();
    });

  /** Write what became of a gesture's signal where it was made: at the
   * panel's control `key` (an input or an instruction) and, for a part,
   * beside the pointer `at`. */
  const reportGesture = (key: string, report: PanelOutcome,
                         at: Point | null): void => {
    panelOutcomes[key] = report;
    panelChrome?.report(key, report);
    if (at !== null) partLabel.show(report, at);
  };

  /** Send a gesture's signal through the one door and report it where it
   * was made: `active` at once, then what its entries say (`reported`), or
   * the machine's refusal. Answers the promise, or null when it was
   * refused or no machine stands. */
  const gestureSignal = (key: string, name: string,
                         words: SignalWords | undefined,
                         at: Point | null = null,
                         reported: (entries: readonly Outcome[]) => PanelOutcome = reportOf,
  ): Promise<Outcome[]> | null => {
    const started = machine;
    if (started === undefined) return null;
    const unit = loadedMachine?.drivers[key]?.unit ?? null;
    let answer: Promise<Outcome[]>;
    try {
      answer = machineOperation(() => sendSignal(started, name, words));
    } catch (error) {
      reportGesture(key, {
        status: 'refused', admitted: null, unit, stops: [],
        message: error instanceof Error ? error.message : String(error),
      }, at);
      return null;
    }
    latest.set(key, answer);
    reportGesture(key, {
      status: 'active', admitted: null, unit, message: null, stops: [],
    }, at);
    // Only the last signal a control sent speaks there: one it replaced
    // itself, a jog's next stretch, says nothing over it.
    void answer.then((entries) => {
      if (latest.get(key) === answer) reportGesture(key, reported(entries), at);
    });
    return answer;
  };

  /** A part's gesture, as the part surface asks for it: the signal's
   * report once it has ended, or null when it was refused. */
  const partSignal = (key: string, name: string, words: SignalWords | undefined,
                      at: Point): Promise<OutcomeReport | null> | null => {
    const answer = gestureSignal(key, name, words, at);
    return answer === null ? null : answer.then(reportOf);
  };
  let clockRefusal: string | null = null;
  // Whether the machine's time was stopped by a run it refused, rather
  // than by the page: the panel's restore and reset let it run again.
  let refusalStopped = false;
  // The panel's snapshot, kept for its restore.
  let panelSnapshot: MachineSnapshot | null = null;
  // The jogs held on the panel, by input: the promise of the signal on its
  // way, the direction, and, on an input with no range, the instant of the
  // machine's time at which the panel sends the next stretch.
  const jogs = new Map<string, { answer: Promise<Outcome[]> | null;
                                 direction: number; next: number | null }>();
  // The sliders a hand holds on the panel, by input: where the input stood,
  // in design units, when the hand took the thumb, so the drag reports its
  // whole travel.
  const drags = new Map<string, number>();
  // The instructions whose signals are on their way, by name, so their
  // buttons indicate until they end.
  const busy = new Map<string, Promise<Outcome[]>>();

  // The PART controls (OpenSpec `drive-the-run-by-touch`). Everything
  // here is empty and inert for a document that declares none, which is
  // every document published before this viewer could read one.
  //
  // `partMeshes` is rebuilt at the three places a mesh can be replaced
  // -- `replaceTree`, `manifestChanged` and `artifactChanged` -- rather
  // than stamped onto meshes at construction, because a `userData`
  // field survives into `artifactChanged`'s freshly loaded replacement
  // only if every construction site remembers to set it (design D4).
  let loadedControls: LoadedControl[] = [];
  // The one owner of every material's departure from its declared look
  // -- the hover lift and the host's highlight are its two overlays --
  // and the standing highlight's request, kept so it can be re-resolved
  // onto the meshes an update puts in place (OpenSpec `highlight-a-part`,
  // design D3, D4 and D7; ADR-076).
  const presentation = new MaterialPresentation();
  let standingHighlight: { token: object; request: HighlightRequest } | null = null;
  let partMeshes = new Map<THREE.Mesh, LoadedControl[]>();
  let partOf = new Map<string, THREE.Mesh[]>();
  const raycaster = new THREE.Raycaster();

  // What the last draw drew, in the continuous mode (OpenSpec
  // `draw-only-when-the-picture-changes`, design Decision 2): the tree
  // shown, the mount's picture revision and the camera's 32 numbers.
  // Null until the first draw, and again when a draw is forced (a
  // restored graphics context, a page shown again).
  let drawn: { tree: WidgetTree | undefined; revision: number;
               camera: number[] } | null = null;
  // The ONE draw (design Decision 2, point 7, `draw()` there): every
  // place that drew draws through it, unconditionally. In the continuous
  // mode it also records what it drew; on demand it records nothing
  // (Decision 7).
  const continuous = resolved.renderMode === 'continuous';
  const drawPicture = (): void => {
    renderer.render(scene, camera);
    if (continuous) {
      drawn = { tree, revision: presentation.picture.value(),
                camera: cameraReading(camera) };
    }
  };

  // The machine's BANK poses the geometry: the whole bank, the memory a
  // motor keeps included, which a motor's part is placed by.
  const scope = (): EvalScope => {
    const poseBindings = bindingsTable;
    if (machine !== undefined) {
      return bankScope(machine.snapshot().bank, time, bindingsTable);
    }
    return { time, drivers: drivers.scope(), get bindings() { return poseBindings.roots(); } };
  };

  const setSpeed = (next: number) => {
    speed = assertSpeed(next);
    panelChrome?.speed(speed);
  };

  // -------------------------------------------------------------------
  // The PART controls (OpenSpec `drive-the-run-by-touch`, design
  // D4-D15). Everything here is three.js and the DOM: the pick, the
  // highlight's materials, the gesture's world line and where a part
  // stands on screen. Every DECISION is in `partControls.ts`, and the
  // gesture's own DOM behaviour is in `partSurfaceWith` below, which
  // this hands its collaborators to -- the seam `inspector.test.ts`
  // already uses for `mount`, because jsdom can give no WebGL context
  // and an untestable decision is a decision nobody checks.

  /** Whether this mount PRESENTS the affordance: the cursor, the
   * highlight, the title and the pick. `controls()` answers and the run
   * API is whole either way (design D14). */
  const presentsPartControls = (): boolean =>
    showsPartControls(resolved.partControls, loadedControls.length > 0);

  /** The transient report beside the pointer (design D9). */
  const partLabel = outcomeLabelIn(container);

  /** The ray through a client point, in plain tuples. */
  const rayAt = (x: number, y: number): Ray => {
    const bounds = renderer.domElement.getBoundingClientRect();
    raycaster.setFromCamera(new THREE.Vector2(
      ((x - bounds.left) / bounds.width) * 2 - 1,
      -((y - bounds.top) / bounds.height) * 2 + 1,
    ), camera);
    const { origin, direction } = raycaster.ray;
    return {
      origin: [origin.x, origin.y, origin.z],
      direction: [direction.x, direction.y, direction.z],
    };
  };

  /** Where a world point lands, in viewport CSS pixels. */
  const toClient = (world: Vec3): Point => {
    const bounds = renderer.domElement.getBoundingClientRect();
    const projected = new THREE.Vector3(world[0], world[1], world[2])
      .project(camera);
    return {
      x: bounds.left + ((projected.x + 1) / 2) * bounds.width,
      y: bounds.top + ((1 - projected.y) / 2) * bounds.height,
    };
  };

  /** The canvas's client rectangle: the frame every screen position
   * this viewer reports is offset by. */
  const canvasBounds = (): CanvasBounds =>
    renderer.domElement.getBoundingClientRect();

  /** The nearest VISIBLE mesh under a client point, or null (design D5
   * of `drive-the-run-by-touch`; D4 of `track-a-part-on-screen`).
   *
   * The cast is against the whole tree, not against control meshes
   * only, and the NEAREST hit decides: a part standing in front of a
   * control is in front of it, and a dial under a closed lid is not
   * pressed through the lid. three.js's raycaster does not consult
   * `visible` at all in this version, so that filter is ours. It needs
   * no declared control: `partOnScreen` asks it for any path. */
  const nearestVisibleMesh = (
    x: number, y: number,
    seeThrough: (mesh: THREE.Mesh) => boolean = () => false,
  ): THREE.Mesh | null => {
    if (tree === undefined) {
      return null;
    }
    rayAt(x, y);
    for (const hit of raycaster.intersectObject(scene, true)) {
      if (!(hit.object instanceof THREE.Mesh)
          || !visibleUpTo(hit.object, scene)
          || seeThrough(hit.object)) {
        continue;
      }
      return hit.object;
    }
    return null;
  };

  /** The controls naming the nearest visible mesh -- or null. A
   * document declaring no control answers at once, so the hover poll
   * costs nothing there. */
  const pickAt = (x: number, y: number): readonly LoadedControl[] | null => {
    if (tree === undefined || partMeshes.size === 0) {
      return null;
    }
    const mesh = nearestVisibleMesh(x, y);
    return mesh === null ? null : partMeshes.get(mesh) ?? null;
  };

  /** Lift the emissive colour of every mesh of every hovered part, and
   * answer the function that puts it back.
   *
   * A node with no declared colour renders through
   * `MeshNormalMaterial`, which HAS no `emissive`: it gets the cursor
   * and the title and no lift, which is said out loud rather than
   * worked around (design D7). The lift is an overlay on the one owner
   * of a material's look, so it and a host's highlight put each other
   * back exactly in any order (OpenSpec `highlight-a-part`, ADR-076). */
  const liftParts = (naming: readonly LoadedControl[]): (() => void) => {
    presentation.setHover(naming.flatMap((control) => partOf.get(control.name) ?? []));
    return () => { presentation.setHover([]); };
  };

  /** The world line the control turns about, from the JOINT node's own
   * world matrix (ADR-112 §3, design D6). */
  const lineOf = (control: LoadedControl): WorldLine | null => {
    if (tree === undefined) {
      return null;
    }
    scene.updateMatrixWorld(true);
    const joint = tree.requirePath(control.joint);
    const matrix = control.operationSpan === undefined
      ? joint.group.matrixWorld
      : (joint.group.parent?.matrixWorld.clone() ?? new THREE.Matrix4())
        .multiply(operationsMatrix(joint.operations.slice(control.operationSpan[1]), scope()));
    return worldLine(matrix.elements,
                     control.axis, control.origin);
  };

  /** How THIS gesture will measure its sweep, decided once from the
   * pointerdown ray and fixed for the gesture (design D10): orbiting is
   * suspended, so the camera cannot move and the measurement cannot
   * change meaning half-way through. The reader carries its own
   * previous reading, so the surface only accumulates what it returns.
   */
  const sweepReaderFor = (control: LoadedControl,
                          x: number, y: number): SweepReader | null => {
    if (lineOf(control) === null) return null;
    let from: Point = { x, y };
    let warned = false;
    return {
      read(nextX: number, nextY: number): number {
        const before = from;
        from = { x: nextX, y: nextY };
        const line = lineOf(control);
        if (line === null) return 0;
        // Measure BOTH pointer positions in the current committed frame.
        // Ancestor motion alone never adds pointer travel or rotates an
        // outer joint's line by a selected body's inner motion.
        const previous = rayAt(before.x, before.y);
        const next = rayAt(nextX, nextY);
        if (control.kind === 'slide') {
          const a = slidePosition(previous, line);
          const b = slidePosition(next, line);
          if (a === null || b === null) {
            if (!warned) partLabel.show({ status: 'refused', admitted: 0,
              unit: null, message: 'Rotate the view to drag along this rail.' }, from);
            warned = true;
            return 0;
          }
          warned = false;
          return b - a;
        }
        const choice = chooseMode(previous, line,
          [camera.position.x, camera.position.y, camera.position.z]);
        if (choice.mode === 'plane') {
          const met = intersectPlane(next, line);
          if (met === null || choice.reference === null) return 0;
          const radius = sub3(met, line.origin);
          if (Math.hypot(...radius) <= MIN_RADIUS) return 0;
          return sweepAngle(choice.reference, normalize3(radius), line.axis);
        }
        return turnedBy(before, from, toClient(line.origin)) * choice.screenSign;
      },
    };
  };

  /** The gesture's own DOM behaviour, given the collaborators above. */
  const partSurface = partSurfaceWith({
    container,
    canvas: renderer.domElement,
    orbit,
    pick: pickAt,
    highlight: liftParts,
    reader: sweepReaderFor,
    point: (control) => {
      const rect = partRect(control);
      return rect === null ? null : partPoint(control, rect);
    },
    direction: (control) => {
      const line = lineOf(control);
      if (line === null) return null;
      const a = toClient(line.origin);
      const b = toClient([line.origin[0] + line.axis[0],
        line.origin[1] + line.axis[1], line.origin[2] + line.axis[2]]);
      return { x: b.x - a.x, y: b.y - a.y };
    },
    // A turn's quantum is the input's nudge amount on the panel, over the
    // pace the model's own instruction states for that input.
    nudge: (id: string) => {
      const amount = panelNudge[id] ?? DEFAULT_NUDGE;
      return { amount, seconds: gestureSeconds(
        id, amount, loadedMachine?.instructions ?? {}) };
    },
    // A press sends the part's instruction as its named signal, and a turn
    // sends signals on its input, through the door every signal takes.
    trigger: (name: string, at: Point) => partSignal(name, name, undefined, at),
    move: (input: string, by: number, seconds: number, at: Point) =>
      partSignal(input, input, { by, duration: seconds }, at),
  });

  /** Rebuild the mesh -> control map from the tree, at each of the
   * three places a mesh can be replaced (design D4). `tree.ts` is not
   * touched at all: `requirePath` already returns the part's subtree
   * and refuses an unknown path by name. */
  const rebuildPartControls = (): void => {
    partSurface.clear();
    partMeshes = new Map();
    partOf = new Map();
    if (tree !== undefined) {
      for (const control of loadedControls) {
        const meshes: THREE.Mesh[] = [];
        tree.requirePath(control.part).group.traverse((object) => {
          if (object instanceof THREE.Mesh) {
            meshes.push(object);
          }
        });
        partOf.set(control.name, meshes);
        for (const mesh of meshes) {
          const naming = partMeshes.get(mesh);
          if (naming === undefined || naming[0].part.length < control.part.length) {
            partMeshes.set(mesh, [control]);
          } else if (naming[0].part.length === control.part.length) {
            naming.push(control);
          }
        }
      }
    }
    partSurface.refresh(loadedControls, presentsPartControls());
  };

  /** The part's on-screen bounds, in viewport CSS pixels, or null when
   * it is not visible or is wholly off screen (design D15). The rule is
   * `screen.ts`'s, shared with `partOnScreen`. */
  const partRect = (control: LoadedControl): ScreenRect | null => {
    const meshes = (partOf.get(control.name) ?? [])
      .filter((mesh) => visibleUpTo(mesh, scene));
    if (meshes.length === 0) {
      return null;
    }
    return boundsOnScreen(worldBounds(meshes), camera, canvasBounds());
  };

  /** A point at which a press actually REACHES this control right now,
   * found the way a press finds it (design D15): the rect's centre
   * first -- which on a real dial may be the axle's hole -- and then a
   * bounded grid inside the rect, under the same nearest-visible-hit
   * rule. `null` says honestly that nothing does. */
  const partPoint = (control: LoadedControl,
                     rect: ScreenRect): Point | null =>
    searchPoint(rect, canvasBounds(), (point) =>
      pickAt(point.x, point.y)?.includes(control) ?? false);

  /** Every mesh under an assembly path: its own model, its
   * descendants', a flexible part's mesh and its decals -- read at call
   * time, so the mesh-replacement points need no bookkeeping (design
   * D2 of `track-a-part-on-screen`). */
  const meshesUnder = (path: AssemblyPath): THREE.Mesh[] => {
    if (tree === undefined) {
      throw new Error('Viewer assembly is unavailable');
    }
    const meshes: THREE.Mesh[] = [];
    tree.requirePath(path).group.traverse((object) => {
      if (object instanceof THREE.Mesh) {
        meshes.push(object);
      }
    });
    return meshes;
  };

  /** Where an assembly path stands on screen (design D2-D7). Reads the
   * last state a host call left: it brings the matrices up to date
   * itself and draws nothing. */
  const partOnScreen = (path: AssemblyPath): PartOnScreen | null => {
    if (disposed) {
      throw new Error('partOnScreen cannot use a disposed viewer');
    }
    if (!Array.isArray(path) || !path.every((name) => typeof name === 'string')) {
      throw new Error('partOnScreen needs an assembly path, an array of names');
    }
    const meshes = meshesUnder(path);
    scene.updateMatrixWorld(true);
    camera.updateMatrixWorld();
    const canvas = canvasBounds();
    const rect = boundsOnScreen(
      worldBounds(meshes.filter((mesh) => visibleUpTo(mesh, scene))),
      camera, canvas);
    if (rect === null) {
      return null;
    }
    const own = new Set(meshes);
    // A ghost is drawn to be seen through, so the search sees through
    // it too (OpenSpec `highlight-a-part`, design D5); what a press or a
    // hover reaches is `pickAt`'s, unfiltered.
    const point = searchPoint(rect, canvas, ({ x, y }) => {
      const mesh = nearestVisibleMesh(x, y, (one) => presentation.isGhosted(one));
      return mesh !== null && own.has(mesh);
    });
    return { rect, point };
  };

  /** Where a world point lands on screen (design D5-D7): the camera's
   * answer alone, so the scene is not brought up to date for it. */
  const project = (world: readonly [number, number, number]): Point | null => {
    if (disposed) {
      throw new Error('project cannot use a disposed viewer');
    }
    if (!Array.isArray(world) || world.length !== 3
        || !world.every((value) => typeof value === 'number' && Number.isFinite(value))) {
      throw new Error('project needs three finite world coordinates');
    }
    camera.updateMatrixWorld();
    return projectToViewport(world, camera, canvasBounds());
  };

  /** Resolve the standing highlight onto the meshes the tree holds now
   * and hand it to the owner (design D2, D7). A path the tree no longer
   * has is dropped; when none remains the highlight lapses. */
  const presentHighlight = (): void => {
    const standing = standingHighlight;
    if (standing === null || tree === undefined) {
      presentation.setHighlight(null);
      return;
    }
    const current = tree;
    const paths = standing.request.paths.filter((path) => current.hasPath(path));
    if (paths.length === 0) {
      standingHighlight = null;
      presentation.setHighlight(null);
      return;
    }
    const lit = new Set(paths.flatMap(meshesUnder));
    const others: THREE.Mesh[] = [];
    current.group.traverse((object) => {
      if (object instanceof THREE.Mesh && !lit.has(object)) {
        others.push(object);
      }
    });
    standingHighlight = { token: standing.token,
      request: { ...standing.request, paths } };
    presentation.setHighlight({ lit: [...lit], others,
      color: standing.request.color, mode: standing.request.others });
  };

  /** Highlight (design D1, D4, D6): everything is checked before
   * anything changes. */
  const highlight = (paths: readonly AssemblyPath[],
                     options?: HighlightOptions): (() => void) => {
    if (disposed) {
      throw new Error('highlight cannot use a disposed viewer');
    }
    const request = highlightRequest(paths, options);
    if (tree === undefined) {
      throw new Error('Viewer assembly is unavailable');
    }
    for (const path of request.paths) {
      tree.requirePath(path);
    }
    if (standingHighlight !== null) {
      throw new Error('highlight is already applied; call the function the '
        + 'previous highlight returned before highlighting again');
    }
    const token = {};
    standingHighlight = { token, request };
    presentHighlight();
    drawPicture();
    return () => {
      if (disposed || standingHighlight?.token !== token) {
        return;
      }
      standingHighlight = null;
      presentation.setHighlight(null);
      drawPicture();
    };
  };

  const partControlViews = (): PartControlView[] => {
    scene.updateMatrixWorld(true);
    return loadedControls.map((control) => {
      const rect = partRect(control);
      const point = rect === null ? null : partPoint(control, rect);
      const freedoms = loadedControls.filter(one => one.kind !== 'button'
        && one.part.join('\0') === control.part.join('\0'));
      const view: PartControlView = {
        name: control.name,
        kind: control.kind,
        part: [...control.part],
        joint: [...control.joint],
        coordinate: control.coordinate,
        axis: [...control.axis],
        origin: [...control.origin],
        ...(control.operationSpan ? { operationSpan: [...control.operationSpan] as [number, number] } : {}),
        gesturePoint: control.kind === 'button' ? null : freedoms.length > 1
          ? partSurface.gesturePoint(control) : point,
        rect,
        point,
      };
      if (control.instruction !== null) {
        view.instruction = control.instruction;
      }
      if (control.input !== null) {
        view.input = control.input;
      }
      if (control.perUnit !== null) {
        view.perUnit = control.perUnit;
      }
      return view;
    });
  };

  const applyFrame = (view: ViewerView | null) => {
    scene.updateMatrixWorld(true);
    // The ADOPTED up and field of view, so refocusing, an update and a
    // reload keep what a host set (design D2).
    const framed = frameBounds(visibleBounds(scene), camera.fov, view, adoptedUp);
    if (!framed) {
      return;
    }
    camera.position.copy(framed.position);
    camera.up.copy(framed.up);
    camera.near = framed.near;
    camera.far = framed.far;
    camera.updateProjectionMatrix();
    controls.target.copy(framed.target);
    controls.update();
  };

  const captureView = (): View => ({
    camera: camera.position.clone(),
    target: controls.target.clone(),
    up: adoptedUp.clone(),
    fov: camera.fov,
  });

  /** The machine of a version 8 document, built once per load.
   *
   * The `pose` hook is what makes a request ATOMIC on this side: the
   * machine calls it with the bank it is ABOUT to commit, so a tree that
   * refuses the new bank leaves the machine's own bank standing
   * (ADR-125's atomicity, design §7). For a request the viewer will DRAW
   * the hook JUDGES that bank instead of posing it (`judging`, OpenSpec
   * `draw-a-press-from-its-first-frame`, design D1): the same refusals,
   * and nothing shown -- the drawing shows the transition from where the
   * scene stands. */
  const startMachine = (loaded: LoadedMachine | null) => {
    loadedMachine = loaded;
    panelOutcomes = {};
    panelSnapshot = null;
    // A jog held on the old machine lets go: its signal goes with it.
    jogs.clear();
    // The signals of the machine replaced are over.
    if (machine !== undefined) cancelOwed(owed.keys(), machine.snapshot().bank);
    // A machine's time runs from the moment it is loaded, on a mount whose
    // frames run it.
    timeRuns = continuous;
    clockRefusal = null;
    refusalStopped = false;
    if (loaded === null) {
      machine = undefined;
      return;
    }
    machine = runtimeOf(loaded, {
      pose: (next, moved) => {
        // One pose per accepted request, through the existing change
        // set: only the nodes the moved ids reach are re-evaluated. The
        // runtime says which moved, a motor that turns among them and one
        // that stands still not. A frame in which nothing moved is over
        // here, with no question to any part.
        if (framing && moved.length === 0) return;
        // What a page reads moved: a bank value other than the clock (the
        // memory a motor keeps is not the page's).
        const shown = moved.some((id) => id !== CLOCK && loaded.order.includes(id));
        const changes = posed(moved);
        // A frame poses only where the tree reads what moved.
        if (!framing || (tree?.reads(changes) ?? false)) {
          tree?.update(bankScope(next, time, bindingsTable), changes);
        }
        if (moved.length > 0) placesMoved = true;
        if (shown) {
          markMachineChanged();
          // The panel's handles and readouts follow the bank, field by
          // field: the bank at each frame is the motion a maker watches.
          panelChrome?.follow(panelFollowing(loaded, next, moved));
        }
        // A frame's pose is drawn by the frame loop, which draws a picture
        // that changed.
        if (framing) return;
        // A run made by a call -- `run(seconds)`, a restore, a reset --
        // that changed the pose reaches the screen before it returns.
        drawPicture();
      },
    });
  };

  /** ONE run per rendered frame while the machine's time runs: the wall
   * seconds since the last frame times the speed, capped as
   * `clockAdvance` caps it, so every event inside the frame is located
   * exactly and in order and a stall loses wall time rather than firing a
   * burst. A run the machine refuses stops time and is reported across
   * the panel, rather than made again once a frame. */
  const runFrame = (elapsedWallSeconds: number) => {
    const started = machine;
    if (started === undefined || !timeRuns || !handed) return;
    const by = clockAdvance(elapsedWallSeconds, speed);
    if (by === 0) return;
    keepJogging(started, by);
    framing = true;
    try {
      settleOwed(started.run(by));
      if (clockRefusal !== null) {
        // Time passed without a refusal: the report across the panel goes.
        clockRefusal = null;
        rebuildPanelChrome();
      }
    } catch (error) {
      timeRuns = false;
      refusalStopped = true;
      clockRefusal = error instanceof Error ? error.message : String(error);
      rebuildPanelChrome();
    } finally {
      framing = false;
    }
  };

  // -------------------------------------------------------------------
  // The panel of one machine (OpenSpec `unify-the-simulation-model`,
  // design Decision 6; page item 4, ruled on 21 December 2026). Every
  // gesture is a signal through the door a page's `machine().signal`
  // takes, reported where it was made.

  /** The design-unit value an input stands at now. */
  const standsAt = (id: string): number => {
    const declared = loadedMachine?.drivers[id];
    const value = machine?.state()[id] ?? declared?.default ?? 0;
    return declared === undefined ? value : displayValue(value, declared);
  };

  /** Begin a jog on `id` in `direction`: one signal toward the end of its
   * range at the nudge's pace, or, on an input with no range, the first
   * stretch of that pace, the frames sending the next for as long as it is
   * held (`keepJogging`). */
  const startJog = (id: string, direction: number): void => {
    stopJog(id);
    const declared = loadedMachine?.drivers[id];
    if (declared === undefined) return;
    const words = jogSignal(id, declared, standsAt(id), direction,
                            panelNudge[id] ?? DEFAULT_NUDGE,
                            loadedMachine?.instructions ?? {});
    const jog = { answer: null as Promise<Outcome[]> | null, direction,
                  next: null as number | null };
    jogs.set(id, jog);
    if (words === null) return;
    jog.answer = gestureSignal(id, id, words);
    if ('by' in words && machine !== undefined) {
      jog.next = machine.state()[CLOCK] + words.duration;
    }
  };

  /** Keep each held jog on an input with no range going: before a frame
   * whose run would carry its signal to its end, the next stretch is sent
   * from where the input stands, long enough for the frame, replacing it. */
  const keepJogging = (started: MachineRuntime & SignalsAndRuns,
                       by: number): void => {
    if (jogs.size === 0) return;
    const now = started.state()[CLOCK];
    for (const [id, jog] of jogs) {
      if (jog.next === null || now + by < jog.next) continue;
      const declared = loadedMachine?.drivers[id];
      if (declared === undefined) continue;
      const words = jogSignal(id, declared, standsAt(id), jog.direction,
                              panelNudge[id] ?? DEFAULT_NUDGE,
                              loadedMachine?.instructions ?? {});
      if (words === null || !('by' in words)) continue;
      const stretch = (JOG_SECONDS + by) / JOG_SECONDS;
      const sent = { by: words.by * stretch, duration: words.duration * stretch };
      jog.answer = gestureSignal(id, id, sent);
      jog.next = now + sent.duration;
    }
  };

  /** Let go of the jog on `id`, if one is held: its signal ends where the
   * input stands, `cancelled`. */
  const stopJog = (id: string): void => {
    const jog = jogs.get(id);
    if (jog === undefined) return;
    jogs.delete(id);
    if (jog.answer !== null) endSignal(jog.answer);
  };

  /** A restore or a reset from the panel: the time a refused run stopped
   * runs again, and the report across the panel goes. */
  const resumeAfterRefusal = (): void => {
    clockRefusal = null;
    if (refusalStopped) {
      refusalStopped = false;
      timeRuns = continuous;
    }
  };

  function rebuildPanelChrome(preserveScroll = true): void {
    // The panel is its own scrollport: a rebuild keeps the place the maker
    // was operating, and a deliberate focus change starts at the top.
    const scrollTop = preserveScroll
      ? panelChrome?.element.scrollTop ?? 0
      : 0;
    panelChrome?.remove();
    panelChrome = undefined;
    // No hand holds a thumb of a panel that is gone.
    drags.clear();
    // A model's own app stands in the panel's place (OpenSpec
    // `show-a-models-own-app`, design Decision 5).
    if (showsApp() || machine === undefined || loadedMachine === null
        || !showsRunControls(resolved.driverControls, true)) {
      placeFullscreenControl();
      return;
    }
    const layer = panelControlLayer({
      machine: loadedMachine,
      values: machine.state(),
      focus: assemblyNavigation.root(),
      rootLabel: tree?.name ?? 'root',
      unscoped: documentExported !== null,
      nudge: panelNudge,
      outcomes: panelOutcomes,
      speed,
      refusal: clockRefusal,
    });
    panelChrome = buildPanelChrome(container, layer, {
      commit(id: string, to: number) {
        gestureSignal(id, id, valueSignal(id, to, standsAt(id),
                                          loadedMachine?.instructions ?? {}));
      },
      nudge(id: string, by: number) {
        gestureSignal(id, id, nudgeSignal(id, by,
                                          loadedMachine?.instructions ?? {}));
      },
      setNudge(id: string, amount: number) {
        panelNudge[id] = amount;
      },
      jog: startJog,
      release: stopJog,
      hold(id: string) {
        drags.set(id, standsAt(id));
      },
      letGo(id: string) {
        drags.delete(id);
        // Released, the thumb shows where the input stands, though nothing
        // moves it again.
        if (machine !== undefined && loadedMachine !== null) {
          panelChrome?.follow(panelFollowing(loadedMachine, machine.state(), [id]));
        }
      },
      slid(id: string, slider: HTMLInputElement, took: number | null) {
        // Each move of the hand: one signal to where the thumb is, over the
        // time the hand took in the machine's seconds, replacing the one
        // before it; reported as the travel of the whole drag.
        if (loadedMachine?.drivers[id] === undefined) return;
        const to = Number(slider.value);
        if (!Number.isFinite(to)) return;
        const stands = standsAt(id);
        const from = drags.get(id) ?? stands;
        gestureSignal(id, id, slideSignal(id, to, stands, took, speed,
                                          loadedMachine?.instructions ?? {}),
                      null, (entries) => dragOutcome(reportOf(entries), from, stands));
      },
      play(name: string) {
        const answer = gestureSignal(name, name, undefined);
        if (answer === null) return;
        busy.set(name, answer);
        panelChrome?.indicate(name, true);
        void answer.then(() => {
          if (busy.get(name) !== answer) return;
          busy.delete(name);
          panelChrome?.indicate(name, false);
        });
      },
      snapshot() {
        if (machine !== undefined) panelSnapshot = machine.snapshot();
        rebuildPanelChrome();
      },
      restore() {
        const started = machine;
        if (started === undefined || panelSnapshot === null) return;
        restoreMachine(started, panelSnapshot);
        resumeAfterRefusal();
        rebuildPanelChrome();
      },
      reset() {
        const started = machine;
        if (started === undefined) return;
        resetMachine(started);
        resumeAfterRefusal();
        rebuildPanelChrome();
      },
      setSpeed,
      focus: focusOn,
    }, panelSnapshot !== null);
    for (const name of busy.keys()) panelChrome.indicate(name, true);
    panelChrome.element.scrollTop = scrollTop;
    placeFullscreenControl();
  }

  // -------------------------------------------------------------------
  // A model's own app (OpenSpec `show-a-models-own-app`, design Decisions
  // 1, 4, 5, 9 and 10).

  /** The PICTURE, made once an app is to be shown: a `div` filling the
   * container, the canvas moved into it and placed absolutely at its top
   * left (so a canvas sized in pixels never holds its place open when the
   * place shrinks), the observer moved from the container to it, and the
   * corner control anchored on it (design Decision 4). Never made for a
   * document that names no app. */
  const ensureViewport = (): HTMLElement => {
    if (viewport !== undefined) return viewport;
    const place = document.createElement('div');
    place.className = 'machinome-viewport';
    place.style.cssText = VIEWPORT_STYLE;
    const canvas = renderer.domElement;
    if (canvas.parentElement === container) container.insertBefore(place, canvas);
    else container.prepend(place);
    canvas.style.position = 'absolute';
    canvas.style.left = '0';
    canvas.style.top = '0';
    place.append(canvas);
    viewport = place;
    observer.unobserve(container);
    observer.observe(place);
    placeFullscreenControl();
    resize();
    drawn = null;
    return place;
  };

  /** Install the incoming document's record, taking away a running app
   * the record no longer names (design Decision 9). Called before the
   * panels are rebuilt, so a removed app's place is free for the panel and
   * an added app's panel is never built. */
  const releaseStaleApp = (incoming: ManifestApp | null): void => {
    appRecord = incoming;
    if (shownApp === null) return;
    const wanted = showsApp() ? appRecord : null;
    if (wanted !== null && sameApp(shownApp.record, wanted)) return;
    // The picture is put back filling the container, so it stands
    // between the two apps.
    shownApp.dispose();
    shownApp = null;
    drawn = null;
  };

  /** Start the app the loaded document names, unless the running one is
   * that app; awaited, so a handle a host receives is a handle on a page
   * that shows the app or names why not (design Decision 2). A failure
   * never rejects: the model is mounted. */
  const startWantedApp = async (): Promise<void> => {
    if (disposed || appHandle === undefined || shownApp !== null) return;
    const wanted = showsApp() ? appRecord : null;
    if (wanted === null) return;
    const place = ensureViewport();
    const next = mountApp({
      record: wanted, baseUrl, container, viewport: place, viewer: appHandle,
      moved: () => { drawn = null; },
      end: endSignal,
      follow: (listener) => placeChanges.subscribe(listener),
    });
    shownApp = next;
    await next.ready;
  };

  const replaceTree = async (view: ViewerView | null) => {
    const { document, table, machine: loaded, places,
            controls: declared, settlement } = await loadDocument(sourceUrl);
    // Every exit before the installation abandons the validated document
    // (OpenSpec `keep-a-live-model-parsed`, design Decision 1, point 3);
    // after `installed()` the `finally` does nothing.
    try {
      assertCaptureDocument(document);
      if (disposed) return;
      // Prepare all geometry before replacing any of the last good document's
      // driver, binding or runtime state. A failed required asset changes none.
      const next = new WidgetTree(document.root, baseUrl, null, table, undefined, presentation,
                                  layerScope(document.layers));
      pendingTrees.add(next);
      // Whether a machine stood before this load: a load that builds,
      // rebuilds or removes one notifies (`show-a-models-own-app`, design
      // Decision 6).
      let hadMachine = false;
      try {
        await next.loaded;
        if (!disposed) {
          drivers.reconcile(document.drivers ?? {}, document.instructions ?? {});
          bindingsTable = table;
          hadMachine = machine !== undefined;
          startMachine(loaded);
          placesOf.set(machine!, places);
          if (!disposed) next.update(scope());
        }
      } catch (error) { next.dispose(); throw error; }
      finally { pendingTrees.delete(next); }
      if (disposed) {
        next.dispose();
        return;
      }
      settlement.installed();
      if (tree) {
        // Every overlaid mesh points back at its plain material before the
        // tree's meshes are released (OpenSpec `highlight-a-part`, design
        // D7; `share-one-material-per-appearance`, design Decision 4).
        presentation.forget();
        scene.remove(tree.group);
        tree.dispose();
      }
      tree = next;
      scene.add(tree.group);
      installLayers(document.layers);
      installExported(document.layer);
      assemblyNavigation.reconcile(tree, documentLayers);
      applyFrame(view);
      // One of the three places a mesh can be replaced (design D4).
      loadedControls = declared;
      rebuildPartControls();
      presentHighlight();

      releaseStaleApp(document.app ?? null);
      refreshControls(document);
      // Mount calls this before the handle exists, so no listener can be
      // subscribed yet and this notifies nobody by construction -- not a
      // flag, a property of the ordering (design D5). reload() reaches
      // this with the handle already returned, and notifies whoever is
      // subscribed.
      notifyAssemblyChange();
      // The same holds for the machine's notification: a reload that
      // built, rebuilt or removed the machine says so once, after it is
      // installed (`show-a-models-own-app`, design Decision 6). The app
      // is started by the caller, once the handle exists
      // (`startWantedApp`).
      if (hadMachine || machine !== undefined) notifyMachineInstalled();
    } finally { settlement.abandoned(); }
  };

  // A machine is accepted on demand (the on-demand mount's OpenSpec change,
  // design D1): its requests pose and draw through the machine's own
  // hook, with no frame between.
  function assertCaptureDocument(document: Manifest): void {
    assertOnDemandDocument(resolved.renderMode, document);
  }

  const refreshControls = (_document: Manifest) => {
    // After the navigation has reconciled, so the panel reflects a focus
    // the update may have reset (design D10).
    placeFullscreenControl();
    rebuildPanelChrome();
  };

  // The ONE place focus moves, whether the host called `setRoot` or the
  // maker clicked the breadcrumb (design D8). Navigation, camera and
  // chrome move together, so the widget and the host can never disagree
  // about what is focused.
  const focusOn = (path: AssemblyPath | null) => {
    if (!tree) {
      throw new Error('Viewer assembly is unavailable');
    }
    assemblyNavigation.setRoot(tree, path);
    applyFrame(null);
    placeFullscreenControl();
    rebuildPanelChrome(false);
    drawPicture();
    // Whether a host called setRoot or the maker clicked the
    // breadcrumb, this is the one place that moved -- so this is the
    // one place that notifies. `setRoot` throws from `requirePath`
    // above for an unknown path, before any of this runs.
    notifyAssemblyChange();
  };

  // The initial load: retains the shared expression table (D8)
  // ONLY once it has succeeded (mountRetained above), so a refused
  // document -- an unreadable version, an unevaluable tech, an
  // undeclared driver id, or D10's unsupported-form refusal, all
  // raised inside replaceTree's loadDocument/assertRenderable --
  // never leaves a hold behind: no handle is ever produced for such
  // a mount, so no dispose() would ever exist to release it.
  //
  // A restored graphics context, in either mode: the surroundings died
  // with the old context, so they are released and made again, after
  // three.js's own listener, registered in the renderer's constructor,
  // has made the renderer whole; and a continuous viewer draws the next
  // frame. Registered before the initial load and removed by both
  // disposal paths (`light-every-part-from-its-surroundings`, design
  // Decision 5; `draw-only-when-the-picture-changes`, Decision 2).
  const onContextRestored = (): void => {
    surroundings.dispose();
    surroundings = makeSurroundings(renderer);
    scene.environment = surroundings.texture;
    if (continuous) drawn = null;
  };
  renderer.domElement.addEventListener('webglcontextrestored', onContextRestored);
  // The instant a page states is reached by one run from rest, posed where
  // the tree reads what moved and drawn by the first frame, which draws
  // because nothing has been.
  const runToInstant = (): void => {
    const started = machine;
    if (instant === 0 || started === undefined) return;
    framing = true;
    try { machineOperation(() => { started.run(instant); }); }
    finally { framing = false; }
  };
  try {
    await mountRetained(async () => {
      await replaceTree(resolved.view);
      runToInstant();
    });
  }
  catch (error) {
    renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
    partSurface.dispose();
    fullscreen.dispose();
    controls.dispose();
    releaseSurroundings();
    renderer.dispose();
    throw error;
  }

  const resize = () => {
    if (disposed) {
      return;
    }
    // The picture's own size once an app placed it (OpenSpec
    // `show-a-models-own-app`, design Decision 4); the container's
    // otherwise, as before.
    const sized = viewport ?? container;
    const width = sized.clientWidth;
    const height = sized.clientHeight;
    renderer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  resize();
  // `setSize` sets the canvas's size, which clears it when the size
  // changes and which a browser may do at an equal size too; no
  // comparison could see that. In the continuous mode every resize the
  // observer makes is therefore drawn in its own callback, whatever the
  // size, before the frame is painted
  // (OpenSpec `draw-only-when-the-picture-changes`, design Decisions 2
  // and 3). The resize at mount above precedes the first loop frame,
  // which draws because nothing has been. On demand the observer resizes
  // and draws nothing, as before (Decision 7).
  const observer = new ResizeObserver(continuous
    ? () => { resize(); if (!disposed) drawPicture(); }
    : resize);
  observer.observe(container);

  // Whether a gesture on a part is engaged (design Decision 5): while it
  // is, every frame is drawn, the frame it ends in included. A frame a
  // signal or a motor moved is drawn because its pose changed the picture.
  const moving = (): boolean => partSurface.engaged();
  // Whether the picture can have changed since the last draw (design
  // Decision 2, points 1 to 4): never drawn or forced, another tree shown,
  // the revision moved, or the camera moved, compared by value.
  const changed = (): boolean => drawn === null || drawn.tree !== tree
    || drawn.revision !== presentation.picture.value()
    || !sameReading(drawn.camera, cameraReading(camera));
  // A page shown again draws the next frame (design Decision 2, point 1),
  // as a restored graphics context does (above). Continuous mode only.
  const onVisibilityChange = (): void => {
    if (!document.hidden) drawn = null;
  };

  let lastTimestamp: number | undefined;
  if (continuous) {
    document.addEventListener('visibilitychange', onVisibilityChange);
  }
  // The loop runs on every animation frame and draws only when the
  // picture can have changed, or while something moves (OpenSpec
  // `draw-only-when-the-picture-changes`, design Decision 3). `wasMoving`
  // is read before the frame's work, so the frame a motion stops in is
  // drawn.
  if (resolved.renderMode === 'continuous') renderer.setAnimationLoop((timestamp: number) => {
    const elapsed = lastTimestamp === undefined
      ? 0 : (timestamp - lastTimestamp) / 1000;
    lastTimestamp = timestamp;
    const wasMoving = moving();
    // At most ONE hover cast per animation frame, and none at all
    // while a gesture is engaged or for a document that declares no
    // control (design D5).
    partSurface.pollHover();
    // ONE run of the machine per frame, for the wall seconds since the
    // last one times the speed, posing through the machine's own hook: one
    // operation of the machine's, so a frame that moved the bank notifies
    // once (OpenSpec `show-a-models-own-app`, design Decision 6).
    machineOperation(() => { runFrame(elapsed); });
    if (wasMoving || moving() || changed()) drawPicture();
  });

  // Built before the app starts, which is given it (OpenSpec
  // `show-a-models-own-app`, design Decision 2).
  const handle: ViewerHandle = {
    apiVersion: API_VERSION,
    dispose() {
      if (disposed) {
        return;
      }
      disposed = true;
      // First (task `go-fullscreen` 2.3, design D9): leaves full screen
      // before anything else about the mount is torn down, so a disposed
      // mount is never left full screen and empty.
      fullscreen.dispose();
      // Then the model's app, while everything it reads still answers:
      // its disposer runs its own clean-up, its stylesheet and its element
      // go, and a script still loading is abandoned
      // (`show-a-models-own-app`, design Decision 10).
      shownApp?.dispose();
      shownApp = null;
      viewport?.remove();
      // Every subscription to the machine's changes is dropped before
      // anything else is released, and nobody is notified of the disposal
      // (`show-a-models-own-app`, design Decisions 6 and 10).
      machineChanges.dispose();
      placeChanges.dispose();
      renderer.setAnimationLoop(null);
      renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
      if (continuous) {
        document.removeEventListener('visibilitychange', onVisibilityChange);
      }
      jogs.clear();
      observer.disconnect();
      controls.dispose();
      // Releases every subscription; disposal itself notifies nobody
      // (design D5, mirroring drivers.dispose()).
      assemblyChanges.dispose();
      panelChrome?.remove();
      panelChrome = undefined;
      // The pointer surface, the highlight and the transient label all
      // go with the mount (design D13).
      partSurface.dispose();
      partLabel.remove();
      // The meshes are released with the trees next, whatever they point
      // at, so nothing is pointed back (design Decision 4).
      standingHighlight = null;
      presentation.drop();
      partMeshes = new Map();
      partOf = new Map();
      loadedControls = [];
      for (const pending of pendingTrees) pending.dispose();
      tree?.dispose();
      // Empty by now; disposes anything still held.
      presentation.dispose();
      releaseSurroundings();
      renderer.dispose();
      container.replaceChildren();
      // Releases this mount's hold on the shared expression table
      // (D8): emptied once the last mounted viewer on the page is gone.
      releaseExpressions();
    },
    view: captureView,
    setView(view: ViewInput) {
      if (disposed) throw new Error('setView cannot use a disposed viewer');
      // Everything is checked before anything changes (design D3).
      const next = scriptedView(view);
      if (next.fov !== undefined) {
        camera.fov = next.fov;
        camera.updateProjectionMatrix();
      }
      if (next.up !== undefined) {
        adoptedUp = next.up;
        camera.up.copy(adoptedUp);
        if (upDirectionChanged(orbitUp, adoptedUp)) {
          rebuildOrbit();
        }
      }
      applyFrame({ camera: next.camera, target: next.target });
      drawPicture();
    },
    async reload() {
      await replaceTree(captureView());
      // The app is kept, replaced, removed or added as for a republish
      // (`show-a-models-own-app`, design Decision 9).
      await startWantedApp();
    },
    async artifactChanged(path: string) {
      partSurface.clear();
      presentation.forget();
      await tree?.artifactChanged(path, baseUrl);
      if (tree) {
        assemblyNavigation.reconcile(tree, documentLayers);
      }
      // The third place a mesh can be replaced: the controls are the
      // same, the meshes carrying them are not (design D4).
      rebuildPartControls();
      presentHighlight();
      drawPicture();
      notifyAssemblyChange();
    },
    async manifestChanged() {
      const { document, table, machine: incomingMachine, places,
              controls: declared, settlement } = await loadDocument(sourceUrl);
      // Every exit before the installation abandons the validated document
      // (OpenSpec `keep-a-live-model-parsed`, design Decision 1, point 3);
      // after `installed()` the `finally` does nothing.
      try {
        assertCaptureDocument(document);
        // Installed before the update that follows (design D6): a
        // republish carrying a different table invalidates the free set
        // of every node that reads it differently, whether or not that
        // node's own operations changed.
        // Prepare assets and admit the incoming presentation before clearing
        // any standing overlays. Read its candidate bank after the awaits,
        // with the incoming table, without mutating the standing runtime.
        const keepMachine = incomingMachine !== null && machine !== undefined
          && loadedMachine?.identity === incomingMachine.identity;
        const candidateScope = (): EvalScope =>
          bankScope(keepMachine ? machine!.snapshot().bank
            : incomingMachine.initial, time, table);
        await tree?.reconcile(document.root, baseUrl, null, table, candidateScope, () => {
          partSurface.clear();
          presentation.forget();
        }, layerScope(document.layers));
        if (disposed) return;
        drivers.reconcile(document.drivers ?? {}, document.instructions ?? {});
        bindingsTable = table;
        const hadMachine = machine !== undefined;
        if (keepMachine) loadedMachine = incomingMachine;
        else startMachine(incomingMachine);
        placesOf.set(machine!, places);
        settlement.installed();
        // Before the panels: a removed app frees its place for the panel,
        // and an added one keeps the panel from being built (design
        // Decision 9).
        releaseStaleApp(document.app ?? null);
        installLayers(document.layers);
        installExported(document.layer);
        if (tree) {
          const rootChanged = assemblyNavigation.reconcile(tree, documentLayers);
          tree.update(scope());
          refreshControls(document);
          if (rootChanged) {
            applyFrame(null);
          }
        }
        loadedControls = declared;
        rebuildPartControls();
        presentHighlight();
        drawPicture();
        notifyAssemblyChange();
        // A republish that built, rebuilt, kept or removed the machine
        // notifies once, after it is installed (`show-a-models-own-app`,
        // design Decision 6).
        if (hadMachine || machine !== undefined) notifyMachineInstalled();
        // A record that changed was taken away before the panels were
        // rebuilt; the app it now names starts here, the picture standing
        // in the meantime (design Decision 9).
        await startWantedApp();
      } finally { settlement.abandoned(); }
    },
    assembly() {
      if (!tree) {
        throw new Error('Viewer assembly is unavailable');
      }
      return tree.assembly();
    },
    navigation: () => assemblyNavigation.state(),
    layers: () => documentLayers,
    layer: (key: string) => requireLayer(key),
    exported: () => documentExported,
    show(layer: Layer | null) {
      if (!tree) {
        throw new Error('Viewer assembly is unavailable');
      }
      let declared: Layer | null = null;
      if (layer !== null) {
        if (typeof layer !== 'object') {
          throw new Error(
            'show() takes a layer from layers() or layer(key), or null; it '
            + `was given ${typeof layer === 'string'
              ? `the string '${layer}'` : String(layer)}`);
        }
        // Matched by key, not by identity: a layer an app kept from
        // before a republish still works while the document declares it.
        declared = requireLayer(String((layer as { key?: unknown }).key));
      }
      assemblyNavigation.setLayer(tree, declared);
      drawPicture();
      notifyAssemblyChange();
    },
    onAssemblyChange: (listener: AssemblyListener) =>
      assemblyChanges.subscribe(listener),
    setRoot(path: AssemblyPath | null) {
      focusOn(path);
    },
    setVisible(path: AssemblyPath, visible: boolean) {
      if (!tree) {
        throw new Error('Viewer assembly is unavailable');
      }
      assemblyNavigation.setVisible(tree, path, visible);
      drawPicture();
      notifyAssemblyChange();
    },
    setTime: VIEWER_REFUSALS.setTime,
    speed: () => speed,
    setSpeed,
    drivers: () => drivers.drivers(),
    driver: VIEWER_REFUSALS.driver,
    setDriver: VIEWER_REFUSALS.setDriver,
    onDriverChange: VIEWER_REFUSALS.onDriverChange,
    instructions: () => drivers.instructions(),
    trigger: VIEWER_REFUSALS.trigger,
    run: VIEWER_REFUSALS.run,
    onMachineChange: (listener: MachineChangeListener) =>
      machineChanges.subscribe(listener),
    controls: partControlViews,
    partOnScreen,
    project,
    highlight,
    machine(): MachineHandle | null {
      const started = machine;
      if (started === undefined) return null;
      // The pure library WRAPPED (design §7): two page verbs and no
      // more, over the same object a host already drives. The runtime's
      // signals and runs are not this handle's: a page's signal answers
      // a promise and its run is refused while time runs, which the
      // handle of one machine gives them.
      const { signal: _signal, run: _run, end: _end, ...requests } = started;
      const run = (seconds?: number): Run | void => {
        if (seconds === undefined) {
          assertFrameLoop(resolved.renderMode, 'machine().run()',
            'Let time pass on demand with machine().run(seconds).');
          clockRefusal = null;
          timeRuns = true;
          return;
        }
        if (timeRuns) {
          throw new Error(
            `machine().run(${String(seconds)}) lets seconds pass at once on a ` +
            "stopped machine, and this machine's time is running: call " +
            'machine().stop() first.');
        }
        return machineOperation(() => {
          const ran = structuredClone(started.run(seconds));
          settleOwed(ran);
          return ran;
        });
      };
      return {
        ...requests,
        signal: (name: string, words?: SignalWords): Promise<Outcome[]> =>
          sendSignal(started, name, words),
        stop: () => { timeRuns = false; },
        run: run as MachineHandle['run'],
        place: (name: string) =>
          placesOf.get(started)!.at(name, started.snapshot().bank),
        // The panel reads the bank they leave, whoever called them. Each
        // verb is one operation of the machine's, notified once at
        // its end (OpenSpec `show-a-models-own-app`, design Decision 6).
        // A restore and a reset end every signal on its way, `cancelled`.
        restore: (state) => restoreMachine(started, state),
        reset: () => {
          clockRefusal = null;
          resetMachine(started);
        },
        ...MACHINE_REFUSALS,
      };
    },
  };
  // The model's own app, started with the handle and awaited: the host
  // receives a handle on a page that shows the app or names why not, and
  // an app's failure never rejects the mount (`show-a-models-own-app`,
  // design Decision 2).
  appHandle = handle;
  await startWantedApp();
  handed = true;
  return handle;
}

/** The picture's place while a model's app may hold it (OpenSpec
 * `show-a-models-own-app`, design Decision 4): it fills whatever it is put
 * in, and never holds that place open. */
const VIEWPORT_STYLE = 'position:relative;overflow:hidden;width:100%;'
  + 'height:100%;min-width:0;min-height:0;';

const EMPTY: ReadonlySet<string> = new Set();

// ---------------------------------------------------------------------
// The part gesture's own constants and record (OpenSpec
// `drive-the-run-by-touch`, design D7-D9, D13, D15).

/** CSS pixels of travel a press is allowed. The same order as a native
 * click's slop, and small enough that a dial's quantum -- 36 degrees of
 * sweep -- is never reached inside it (design D8). */
const PRESS_SLOP = 4;

/** How long a transient outcome label stays before it is taken away. */
const OUTCOME_LINGER = 4000;

const PART_OUTCOME_STYLE =
  'position:absolute;pointer-events:none;z-index:2;'
  + 'padding:2px 6px;border-radius:3px;max-width:24em;'
  + 'background:rgba(30,33,38,0.85);color:#fff;'
  + 'font:12px system-ui,sans-serif;';

export type { Point, ScreenRect } from './screen';
/** A part's on-screen bounds; the same shape as `ScreenRect`. */
export type PartRect = ScreenRect;

/** The transient outcome label beside a pointer (design D9).
 *
 * Its own factory so jsdom can test its text and its lifetime without a
 * WebGL context: the element is created on first use, moved and
 * rewritten by each report, and taken away after `linger` milliseconds
 * or when the mount is disposed. */
export function outcomeLabelIn(container: HTMLElement,
                               linger = OUTCOME_LINGER): {
  show(report: OutcomeReport | null, at: Point): void;
  remove(): void;
} {
  let element: HTMLElement | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const remove = (): void => {
    if (timer !== undefined) {
      clearTimeout(timer);
      timer = undefined;
    }
    element?.remove();
    element = undefined;
  };
  return {
    show(report: OutcomeReport | null, at: Point) {
      if (element === undefined) {
        element = document.createElement('div');
        element.className = 'part-outcome';
        // A report a screen reader is told about once, where it was
        // made -- the same `formatOutcome` words the panel writes.
        element.setAttribute('role', 'status');
        element.style.cssText = PART_OUTCOME_STYLE;
        container.append(element);
      }
      const bounds = container.getBoundingClientRect();
      element.style.left = `${Math.round(at.x - bounds.left + 12)}px`;
      element.style.top = `${Math.round(at.y - bounds.top + 12)}px`;
      element.textContent = formatOutcome(report);
      if (timer !== undefined) {
        clearTimeout(timer);
      }
      timer = setTimeout(remove, linger);
    },
    remove,
  };
}

/** How a gesture reads its sweep. The reader carries its own previous
 * reading, so the surface only accumulates what it returns -- which is
 * what makes the sweep UNWRAPPED across more than half a turn. */
export interface SweepReader {
  /** The signed degrees this pointer position adds to the sweep. */
  read(x: number, y: number): number;
}

/** What the part surface needs from the mount it belongs to: the
 * three.js, the run and the DOM elements. Every one of them is a
 * collaborator a test substitutes, which is the seam `inspector.ts`
 * already uses -- `mount()` builds a `THREE.WebGLRenderer`, so jsdom
 * can never call it. */
export interface PartSurfaceHost {
  container: HTMLElement;
  canvas: HTMLElement;
  /** OrbitControls, or anything carrying its `enabled` flag. */
  orbit: { enabled: boolean };
  /** The controls naming the nearest VISIBLE mesh at a client point. */
  pick(x: number, y: number): readonly LoadedControl[] | null;
  /** A presently reachable point on the part, including occlusion. */
  point?(control: LoadedControl): Point | null;
  direction?(control: LoadedControl): Point | null;
  /** Lift the affordance on these controls; the returned function puts
   * it back. */
  highlight(controls: readonly LoadedControl[]): () => void;
  /** How this gesture measures its sweep, or null when there is no
   * geometry to measure with. */
  reader(control: LoadedControl, x: number, y: number): SweepReader | null;
  /** What one quantum of this input asks for. */
  nudge(input: string): NudgePlan;
  /** Submit the declared instruction; null when there is no run. */
  trigger(name: string, at: Point): Promise<OutcomeReport | null> | null;
  /** Ask the input to move; null when there is no run. */
  move(input: string, by: number, seconds: number,
       at: Point): Promise<OutcomeReport | null> | null;
}

export interface PartSurface {
  /** A new set of controls, and whether the affordance is presented at
   * all -- called at each of the three places a mesh can be replaced. */
  refresh(controls: readonly LoadedControl[], present: boolean): void;
  /** Settle at most one hover cast; the caller's animation loop is the
   * throttle. */
  pollHover(): void;
  engaged(): boolean;
  gesturePoint(control: LoadedControl): Point | null;
  /** Clear the cursor, the title and the highlight. */
  clear(): void;
  dispose(): void;
}

/** One engagement on a touchable part, from `pointerdown` to whichever
 * of the five sides ends it. */
interface Gesture {
  pointerId: number;
  /** Where it came down, in client pixels: the press threshold. */
  downX: number;
  downY: number;
  /** Where the pointer stands now: the label's place, and the point a
   * quantum issued on retire is reported at. */
  at: Point;
  /** True once the pointer has travelled past `PRESS_SLOP`, and then
   * true for the rest of the gesture. */
  dragging: boolean;
  button: LoadedControl | null;
  turn: LoadedControl | null;
  /** The turn's input id, hoisted so the pump needs no null dance. */
  turnId: string | null;
  /** The duration each quantum asks for, captured at pointerdown. */
  seconds: number;
  planner: TurnPlanner | null;
  reader: SweepReader | null;
}

/** The press, the turn, the hover affordance and the five release
 * paths (design D5, D7, D8, D12, D13), given the host's collaborators.
 *
 * Nothing here writes a coordinate, poses a part or measures anything:
 * the measurement is the host's reader and every decision is the
 * planner's. What this owns is the DOM -- listeners, the cursor, the
 * title, the capture and the camera's suspension.
 */
export function partSurfaceWith(host: PartSurfaceHost): PartSurface {
  let declared: readonly LoadedControl[] = [];
  let presented = false;
  let listeners: (() => void) | null = null;
  let hovered: readonly LoadedControl[] | null = null;
  let restore: (() => void) | null = null;
  let hoverAt: Point | null = null;
  let hoverDue = false;
  let gesture: Gesture | null = null;
  let selected: readonly LoadedControl[] = [];
  const handles = new Map<string, HTMLButtonElement>();

  const clearHandles = (): void => {
    handles.forEach(element => element.remove());
    handles.clear();
    selected = [];
  };
  const positionHandles = (): void => {
    const bounds = host.container.getBoundingClientRect();
    let index = 0;
    for (const control of selected) {
      const element = handles.get(control.name);
      if (!element) continue;
      const at = host.point?.(control) ?? null;
      element.hidden = at === null;
      if (at !== null) {
        const x = at.x - bounds.left + (index - (selected.length - 1) / 2) * 42;
        const y = at.y - bounds.top - 28;
        element.style.left = `${x - 18}px`;
        element.style.top = `${y - 18}px`;
        if (control.kind === 'slide') {
          const direction = host.direction?.(control);
          if (direction) element.style.transform =
            `rotate(${Math.atan2(direction.y, direction.x)}rad)`;
        }
      }
      index += 1;
    }
  };
  const selectHandles = (naming: readonly LoadedControl[]): void => {
    const freedoms = naming.filter(one => one.kind !== 'button');
    if (freedoms.length < 2) {
      if (!freedoms.some(one => selected.includes(one))) clearHandles();
      return;
    }
    if (freedoms.every(one => handles.has(one.name))) return;
    clearHandles();
    selected = freedoms;
    for (const control of freedoms) {
      const element = document.createElement('button');
      element.type = 'button';
      element.className = 'part-gesture-handle';
      element.dataset.control = control.name;
      element.setAttribute('aria-label', control.name);
      element.title = control.name;
      element.textContent = control.kind === 'slide' ? '↔' : '↻';
      element.style.cssText = 'position:absolute;z-index:3;width:36px;height:36px;'
        + 'border:1px solid #91b7dc;border-radius:50%;background:#163b55;color:white;'
        + 'font:24px system-ui;cursor:grab;touch-action:none;padding:0;';
      host.container.append(element);
      handles.set(control.name, element);
    }
    positionHandles();
  };

  const clearHighlight = (): void => {
    restore?.();
    restore = null;
  };

  const clear = (): void => {
    clearHighlight();
    hovered = null;
    host.canvas.style.cursor = '';
    host.canvas.removeAttribute('title');
  };

  const applyHover = (naming: readonly LoadedControl[] | null): void => {
    const same = hovered !== null && naming !== null
      && hovered.length === naming.length
      && hovered.every((control, index) => naming[index] === control);
    if (same) {
      return;
    }
    clearHighlight();
    hovered = naming;
    if (naming === null) {
      host.canvas.style.cursor = '';
      host.canvas.removeAttribute('title');
      return;
    }
    host.canvas.style.cursor = 'pointer';
    // The display names of EVERY control naming this part: a dial that
    // is both pressed and turned says so.
    host.canvas.setAttribute('title',
                             naming.map((one) => one.name).join(' · '));
    restore = host.highlight(naming);
    selectHandles(naming);
  };

  /** Issue the next quantum, if the planner says there is one -- and
   * ask again when it retires, which is how a fast drag catches up.
   *
   * At most ONE is ever in flight, because `Run.claim` throws when an
   * input already has an active command: "an input has one owner at a
   * time". */
  const pump = (current: Gesture): void => {
    if (current.planner === null || current.turnId === null) {
      return;
    }
    const asked = current.planner.next();
    if (asked === null) {
      return;
    }
    const settling = host.move(current.turnId, asked.by, current.seconds,
                               { ...current.at });
    if (settling === null) {
      // No run to ask: nothing was issued, so nothing is outstanding.
      current.planner.retire('refused');
      return;
    }
    void settling.then((report) => {
      // A gesture that has already ended keeps neither its planner nor
      // its right to ask again: the movement is left to retire and
      // report on its own, and nothing follows it.
      if (gesture !== current || current.planner === null) {
        return;
      }
      current.planner.retire(
        report === null || report.status === 'completed'
          ? 'completed'
          : report.status as 'blocked' | 'refused' | 'cancelled');
      pump(current);
    });
  };

  /** Every side a gesture can end on (design D13). Each restores the
   * camera, releases the capture and clears the affordance. */
  const endGesture = (keepHandles = false): void => {
    const current = gesture;
    gesture = null;
    host.orbit.enabled = true;
    if (current !== null) {
      try {
        (host.canvas as Element & {
          releasePointerCapture(id: number): void;
        }).releasePointerCapture(current.pointerId);
      } catch {
        // Already released, or never captured: nothing to undo.
      }
    }
    clear();
    if (!keepHandles) clearHandles();
  };

  const onPointerDown = (event: PointerEvent): void => {
    if (!presented || gesture !== null || event.button !== 0) {
      return;
    }
    const element = event.target instanceof Element
      ? event.target.closest<HTMLButtonElement>('.part-gesture-handle') : null;
    const chosen = selected.find(one => one.name === element?.dataset.control
      && handles.get(one.name) === element && !element.hidden
      && (!host.point || host.point(one) !== null));
    // Overlay chrome is not a transparent window onto the mechanism.
    if (event.target !== host.canvas && chosen === undefined) return;
    const naming = chosen === undefined ? host.pick(event.clientX, event.clientY) : [chosen];
    if (naming === null || naming.length === 0) {
      clearHandles();
      return;
    }
    // Capture phase on the CONTAINER, an ancestor of the canvas, so
    // this runs strictly before OrbitControls' own listener on the
    // canvas whatever registration order would otherwise decide.
    event.stopPropagation();
    event.preventDefault();
    host.orbit.enabled = false;
    try {
      (host.canvas as Element & {
        setPointerCapture(id: number): void;
      }).setPointerCapture(event.pointerId);
    } catch {
      // A browser that cannot capture still releases on pointerup.
    }
    const button = naming.find((one) => one.kind === 'button') ?? null;
    const freedoms = naming.filter(one => one.kind !== 'button');
    const turn = freedoms.length === 1 ? freedoms[0] : null;
    const turnId = turn?.input ?? null;
    const plan = turnId === null
      ? { amount: DEFAULT_NUDGE, seconds: 0 } : host.nudge(turnId);
    const reader = turn === null || turn.perUnit === null
      ? null : host.reader(turn, event.clientX, event.clientY);
    gesture = {
      pointerId: event.pointerId,
      downX: event.clientX,
      downY: event.clientY,
      at: { x: event.clientX, y: event.clientY },
      dragging: false,
      button,
      turn,
      turnId,
      seconds: plan.seconds,
      // The quantum is the input's CURRENT nudge amount times the
      // published ratio: a maker who sets the nudge to 5 digits drags
      // in fives (design D11).
      planner: reader === null || turn?.perUnit == null
        ? null : new TurnPlanner(plan.amount, turn.perUnit),
      reader,
    };
    applyHover(naming);
  };

  const onPointerMove = (event: PointerEvent): void => {
    if (gesture === null) {
      // A selected handle is overlay chrome, not a window through to
      // another part. A scene raycast at its screen point can hit the
      // crank behind a clearing-ring handle and replace both handles
      // before the following pointerdown. Only a current, visible owned
      // handle keeps the selection; every other move resumes the usual
      // nearest-visible-part hover.
      const element = event.target instanceof Element
        ? event.target.closest<HTMLButtonElement>('.part-gesture-handle') : null;
      if (element !== null && !element.hidden
          && handles.get(element.dataset.control ?? '') === element) {
        hoverAt = null;
        hoverDue = false;
        return;
      }
      hoverAt = { x: event.clientX, y: event.clientY };
      hoverDue = true;
      return;
    }
    if (event.pointerId !== gesture.pointerId) {
      return;
    }
    const current = gesture;
    current.at = { x: event.clientX, y: event.clientY };
    if (!current.dragging
        && Math.hypot(event.clientX - current.downX,
                      event.clientY - current.downY) > PRESS_SLOP) {
      // A press until here, a drag for the rest of the gesture.
      current.dragging = true;
    }
    if (current.planner !== null && current.reader !== null) {
      current.planner.advance(current.reader.read(event.clientX,
                                                  event.clientY));
    }
    if (current.dragging) {
      pump(current);
    }
  };

  const onPointerUp = (event: PointerEvent): void => {
    if (gesture === null || event.pointerId !== gesture.pointerId) {
      return;
    }
    const current = gesture;
    const instruction = current.button?.instruction ?? null;
    // A press on a part carrying only a turn does nothing and reports
    // nothing: there is no instruction to submit, and inventing one
    // would move the machine in a way nobody declared (design D8).
    if (!current.dragging && instruction !== null) {
      host.trigger(instruction, { x: event.clientX, y: event.clientY });
    }
    endGesture(true);
  };

  const onRelease = (event: PointerEvent): void => {
    if (gesture !== null && event.pointerId === gesture.pointerId) {
      endGesture();
    }
  };

  const onBlur = (): void => { endGesture(); };
  const onVisibility = (): void => {
    if (document.hidden) {
      endGesture();
    }
  };

  /** Install the pointer surface -- or take it away again. Nothing of
   * it exists for a document that declares no control, or for a host
   * that suppressed the affordance (design D2, D14). */
  const install = (wanted: boolean): void => {
    if (wanted === (listeners !== null)) {
      return;
    }
    if (!wanted) {
      endGesture();
      listeners?.();
      listeners = null;
      return;
    }
    host.container.addEventListener('pointerdown', onPointerDown, true);
    host.container.addEventListener('pointermove', onPointerMove);
    host.container.addEventListener('pointerup', onPointerUp);
    host.canvas.addEventListener('pointercancel', onRelease);
    host.canvas.addEventListener('lostpointercapture', onRelease);
    window.addEventListener('blur', onBlur);
    document.addEventListener('visibilitychange', onVisibility);
    listeners = () => {
      host.container.removeEventListener('pointerdown', onPointerDown, true);
      host.container.removeEventListener('pointermove', onPointerMove);
      host.container.removeEventListener('pointerup', onPointerUp);
      host.canvas.removeEventListener('pointercancel', onRelease);
      host.canvas.removeEventListener('lostpointercapture', onRelease);
      window.removeEventListener('blur', onBlur);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  };

  return {
    refresh(controls: readonly LoadedControl[], present: boolean) {
      endGesture();
      declared = controls;
      presented = present && declared.length > 0;
      clear();
      install(presented);
    },
    pollHover() {
      positionHandles();
      const touched = gesture?.turn ?? gesture?.button;
      if (touched && host.point && host.point(touched) === null) endGesture();
      if (!hoverDue) {
        return;
      }
      hoverDue = false;
      if (gesture !== null || !presented || hoverAt === null) {
        return;
      }
      applyHover(host.pick(hoverAt.x, hoverAt.y));
    },
    engaged: () => gesture !== null,
    gesturePoint(control) {
      const element = handles.get(control.name);
      if (!element || element.hidden || !host.point?.(control)) return null;
      const rect = element.getBoundingClientRect();
      return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
    },
    clear: () => endGesture(),
    dispose() {
      endGesture();
      install(false);
      declared = [];
      presented = false;
    },
  };
}

/** How far a point turned about a pivot, between two client positions,
 * in degrees and in a y-up frame -- which is the CSS frame with `dy`
 * negated. Wrapped into (-180, 180], because a single move is never
 * meant to be half a turn. */
export function turnedBy(from: Point, to: Point, pivot: Point): number {
  const angle = (point: Point): number =>
    Math.atan2(-(point.y - pivot.y), point.x - pivot.x) * (180 / Math.PI);
  let delta = angle(to) - angle(from);
  while (delta > 180) delta -= 360;
  while (delta <= -180) delta += 360;
  return delta;
}



function visibleBounds(root: THREE.Object3D): THREE.Box3 {
  const meshes: THREE.Mesh[] = [];
  root.updateWorldMatrix(true, true);
  const visit = (object: THREE.Object3D) => {
    if (!object.visible) {
      return;
    }
    if (object instanceof THREE.Mesh) {
      meshes.push(object);
    }
    object.children.forEach(visit);
  };
  visit(root);
  return worldBounds(meshes);
}

// Every schema version this viewer renders. The producer emits the
// LOWEST version its content needs -- a document holding no flexible
// node is byte-identical to the version 2 it always was -- so this set
// is exactly what the producer can emit and this build can read.
// OpenSpec `read-expression-bindings`: version 4 (a document carrying a
// shared-subexpression `bindings` table) joins it. OpenSpec
// `run-in-the-worker`: version 5 (a document carrying a compiled
// mechanical `program`) joins it too; `execute-the-self-read` added
// version 6 (a law that reads the coordinate it drives); and
// `execute-the-selection` adds version 7 (a program some of whose law
// edges form a BLOCK, ordered per piece of a tick from the published
// edges rather than run in the published listing); and
// `execute-the-commit` adds version 8 (a root that declares a `State`,
// whose document carries a `states` table and a compiled machine
// instead of a `program`). Version 9 adds running PLAY; version
// 10 adds independently admitted retained time drives. Later versions
// are still refused by name and by list.
//
// Exported so `version.test.ts` can pin it against the ONE declaration
// the bundle and `bundle.py` both read (`machinomeDocumentVersions` in
// package.json): the number this viewer reports and the versions it
// refuses by must not be able to drift apart.
export const RENDERED_VERSIONS: readonly number[] = DOCUMENT_VERSIONS;
const DOCUMENT_FORMAT = 'machinome-export';
const LEGACY_DOCUMENT_FORMAT = 'solid-node-export';

// The document schema this viewer evaluates. Version 2 added the
// `drivers` table, and since ADR-056 stage 3b this viewer EVALUATES
// driver-referencing expressions rather than refusing them: a non-empty
// table is now a document to render at its declared defaults and drive,
// not one to turn away. Version 3 added the `flexible` node shape, whose
// geometry this viewer evaluates from the embedded spec. Version 4 added
// the `bindings` table (`bindings.ts`, ADR-044): a name a document's
// expressions resolve through it before it is ever judged a driver id
// (design D1, D7).
//
// What is still refused is a document that contradicts itself: an
// expression naming a qualified id neither its own drivers table nor its
// bindings table declares has no value to bind, and rendering it anyway
// would show a wrong machine instead of an error. The producer
// guarantees every referenced id appears in one of the two; this is what
// makes a broken producer loud. A `params` expression, and an entry's own
// expression, are expressions like any other and are held to the same
// tables -- what a `params` expression would get wrong is the SHAPE
// rather than the pose. Beside it stand two refusals of the same kind: a
// schema version this build cannot read, and a flexible technology it
// cannot evaluate; the table itself is validated first, by `bindingTable`
// (D7), so a table this viewer cannot resolve is refused before a single
// expression is walked.
export interface LoadedDocument {
  table: BindingTable;
  /** The compiled machine every document of the one form carries. */
  machine: LoadedMachine;
  /** Where each joint of the tree stands, for a page that asks. */
  places: Places;
  /** The controls a version 5 document's parts carry, parsed and
   * checked, in the document's own key order (OpenSpec
   * `drive-the-run-by-touch`, design D1). `[]` for a document with no
   * key, which is every document published before this viewer could
   * read one. */
  controls: LoadedControl[];
  /** Called by the viewer once the validated document is installed or
   * abandoned; the first call wins (OpenSpec `keep-a-live-model-parsed`,
   * design Decision 1, point 3). */
  settlement: DocumentSettlement;
}

/** `#RRGGBB`, and nothing else. The producer REQUIRES a colour on a
 * marking (machinome design D6: "a decal with no colour is invisible,
 * which means the declaration did nothing"), so a shorthand, a name or a
 * number is a producer bug rather than a value to guess at. */
const HEX_COLOR = /^#[0-9a-fA-F]{6}$/;

/** Refuse a figure this viewer cannot read, by name (OpenSpec
 * `draw-a-figure`, design Decision 7): the bones of every node under
 * `node`, and every `skin`, which stands only on a part directly under a
 * node with bones, as the part's one shape. A bone names the one it is
 * attached to by its place in the list, always an earlier one, so the
 * motions are found in one pass down it.
 *
 * What a turn reads is judged with every other expression of the document,
 * and whether a file is of these bones when it arrives. */
export function assertFigures(node: ManifestNode, sourceUrl: string, inFigure = false): void {
  const { bones, skin } = node as { bones?: unknown; skin?: unknown };
  const refuse = (reason: string): never => {
    throw new Error(
      `${sourceUrl} carries the node "${node.name}", whose ${reason}. `
      + 'Refusing the document rather than drawing a body bent as the '
      + 'document never said.',
    );
  };
  if (bones !== undefined) {
    if (!Array.isArray(bones)) refuse('"bones" is not a list');
    const seen = new Set<string>();
    (bones as unknown[]).forEach((entry, index) => {
      if (typeof entry !== 'object' || entry === null || Array.isArray(entry)) {
        refuse(`bone at index ${index} is not an object`);
      }
      const { name, head, parent, turns } = entry as Record<string, unknown>;
      if (typeof name !== 'string' || name === '') {
        refuse(`bone at index ${index} declares no name`);
      }
      if (seen.has(name as string)) refuse(`bones declare the name "${name}" twice`);
      seen.add(name as string);
      if (!isPoint(head)) {
        refuse(`bone "${name}" has the head ${JSON.stringify(head)}, which is not three finite numbers`);
      }
      if (parent !== undefined
          && !(Number.isInteger(parent) && (parent as number) >= 0 && (parent as number) < index)) {
        refuse(`bone "${name}" has the parent ${JSON.stringify(parent)}, which is not the place of an `
               + 'earlier bone of the list');
      }
      if (turns !== undefined && !Array.isArray(turns)) {
        refuse(`bone "${name}" has turns that are not a list`);
      }
      ((turns ?? []) as unknown[]).forEach((turn, at) => {
        if (!Array.isArray(turn) || turn.length !== 3 || turn[0] !== 'r'
            || typeof turn[1] !== 'string' || !isPoint(turn[2])) {
          refuse(`bone "${name}" has the turn ${at}, ${JSON.stringify(turn)}, which is not a rotation `
                 + 'about three finite numbers');
        }
      });
    });
  }
  if (skin !== undefined) {
    if (!inFigure) refuse('"skin" is not directly under a figure');
    for (const other of ['model', 'flexible', 'markings', 'children'] as const) {
      if (node[other] !== undefined) refuse(`"skin" stands beside a "${other}"`);
    }
    const file = (skin as { model?: unknown } | null)?.model;
    if (typeof file !== 'string' || file === '') refuse('"skin" names no file');
  }
  (node.children ?? []).forEach((child) => assertFigures(child, sourceUrl, bones !== undefined));
}

function isPoint(value: unknown): boolean {
  return Array.isArray(value) && value.length === 3 && value.every(Number.isFinite);
}

/** Refuse a `markings` list this viewer cannot read, by name (OpenSpec
 * `draw-what-a-part-carries`, design D6).
 *
 * Why refuse rather than ignore: the framework blesses a consumer that
 * ignores `markings` entirely -- it renders today's picture, which is a
 * TRUTHFUL picture. This viewer does not ignore them, and one that read
 * nine digits and silently dropped the tenth would show a FALSE
 * register. Half-reading is the failure mode; refusing names the
 * producer bug where it can be fixed.
 *
 * `mtime` is the one optional field, accepted absent exactly as a
 * node's own optional `mtime` is. */
export function assertMarkings(node: ManifestNode, sourceUrl: string): void {
  const markings = (node as { markings?: unknown }).markings;
  if (markings === undefined) {
    return;
  }
  const refuse = (reason: string): never => {
    throw new Error(
      `${sourceUrl} carries the node "${node.name}", whose ${reason}. ` +
      'Refusing the document rather than drawing part of what the part ' +
      'carries: a marking read in part is a false answer printed on a ' +
      'machine.',
    );
  };
  if (!Array.isArray(markings)) {
    refuse('"markings" is not a list');
  }
  // A marking is a region of a PART's surface: the producer cannot emit
  // one on a node carrying children or a flexible spec, and drawing a
  // decal on either would put it somewhere the document never said.
  if ((markings as unknown[]).length > 0
      && (node.children !== undefined || node.flexible !== undefined)) {
    refuse('markings sit on a node that is not rigid (it carries '
           + `${node.flexible !== undefined ? 'a flexible spec' : 'children'})`);
  }
  const seen = new Set<string>();
  (markings as unknown[]).forEach((entry, index) => {
    if (typeof entry !== 'object' || entry === null || Array.isArray(entry)) {
      refuse(`marking at index ${index} is not an object`);
    }
    const marking = entry as Record<string, unknown>;
    if (typeof marking.name !== 'string' || marking.name === '') {
      refuse(`marking at index ${index} declares no name`);
    }
    const name = marking.name as string;
    if (seen.has(name)) {
      refuse(`markings declare the name "${name}" twice`);
    }
    seen.add(name);
    if (typeof marking.model !== 'string' || marking.model === '') {
      refuse(`marking "${name}" names no artifact`);
    }
    if (typeof marking.color !== 'string' || !HEX_COLOR.test(marking.color)) {
      refuse(`marking "${name}" declares the colour `
             + `${JSON.stringify(marking.color)}, which is not a six-digit `
             + '#RRGGBB');
    }
    if (marking.mtime !== undefined && typeof marking.mtime !== 'number') {
      refuse(`marking "${name}" declares an mtime that is not a number`);
    }
  });
}

/** A path an app record may name: relative to the document's base, with
 * no `..` segment, no leading `/` or `\`, no backslash and no scheme. */
const APP_SCHEME = /^[A-Za-z][A-Za-z0-9+.-]*:/;
function appPathProblem(value: unknown): string | null {
  if (typeof value !== 'string' || value === '') return 'is not a file name';
  if (value.startsWith('/')) return 'is rooted at "/"';
  if (value.includes('\\')) return 'carries a backslash';
  if (APP_SCHEME.test(value)) return 'carries a scheme';
  if (value.split('/').some((segment) => segment === '..')) {
    return 'climbs out of the document\'s directory with ".."';
  }
  return null;
}

/** Refuse an `app` record this viewer cannot read, by name (OpenSpec
 * `show-a-models-own-app`, design Decision 3), as a malformed `markings`
 * list is refused: it is a producer error, not a model to show half of.
 *
 * The record is an object carrying exactly one of `script` (with an
 * optional `stylesheet`) and `refusal`, and nothing else. A record with a
 * key this viewer does not know is refused too: an app this viewer read in
 * part would be shown as if it were the one its author published. */
export function assertApp(document: Manifest, sourceUrl: string): void {
  const record = (document as { app?: unknown }).app;
  if (record === undefined) return;
  const refuse = (reason: string): never => {
    throw new Error(
      `${sourceUrl}: the document's \`app\` record ${reason}. Refusing the `
      + 'document rather than showing a model\'s app this viewer cannot read.');
  };
  if (typeof record !== 'object' || record === null || Array.isArray(record)) {
    refuse('is not an object');
  }
  const fields = record as Record<string, unknown>;
  const unknown = Object.keys(fields)
    .filter((key) => !['script', 'stylesheet', 'refusal'].includes(key));
  if (unknown.length > 0) {
    refuse(`carries ${unknown.map((key) => `"${key}"`).join(', ')}, which `
           + 'this viewer does not read (it reads "script", "stylesheet" and '
           + '"refusal")');
  }
  const script = 'script' in fields;
  const refusal = 'refusal' in fields;
  if (script === refusal) {
    refuse(script ? 'names both a script and a refusal'
                  : 'names neither a script nor a refusal');
  }
  if (refusal) {
    if (typeof fields.refusal !== 'string' || fields.refusal.trim() === '') {
      refuse('records a refusal that is not a sentence');
    }
    if ('stylesheet' in fields) refuse('names a stylesheet beside a refusal');
    return;
  }
  const scriptProblem = appPathProblem(fields.script);
  if (scriptProblem !== null) {
    refuse(`names the script ${JSON.stringify(fields.script)}, which `
           + scriptProblem);
  }
  if ('stylesheet' in fields) {
    const sheetProblem = appPathProblem(fields.stylesheet);
    if (sheetProblem !== null) {
      refuse(`names the stylesheet ${JSON.stringify(fields.stylesheet)}, which `
             + sheetProblem);
    }
  }
}

/** The document load (OpenSpec `keep-a-live-model-parsed`, design
 * Decision 1): a refused document requests a reclamation as it is
 * refused, and a validated one carries the `settlement` its viewer calls
 * once it has installed or abandoned it. */
/** The document's `layers` and each node's own keys, validated (OpenSpec
 * `show-only-a-layer`, design Decision 1). The list, when present, is a
 * list of `{key, label}` with non-empty string key and label and no key
 * twice; a node's `layers`, when present, is a list of distinct strings,
 * each a key of that list. Anything else is a producer error and refuses
 * the document by name, as a malformed `markings` list does: a viewer that
 * read half of the layers would show part of a machine as the whole of one
 * layer. Answers the list, `[]` for a document that declares none. */
export function assertLayers(document: Manifest, sourceUrl: string): ManifestLayer[] {
  const refuse = (reason: string): never => {
    throw new Error(`${sourceUrl}: ${reason}. Refusing the document rather `
                    + 'than showing part of a machine as one of its layers.');
  };
  const declared = (document as { layers?: unknown }).layers;
  const keys = new Set<string>();
  if (declared !== undefined) {
    if (!Array.isArray(declared)) {
      refuse('the document\'s "layers" is not a list');
    }
    (declared as unknown[]).forEach((entry, index) => {
      if (typeof entry !== 'object' || entry === null || Array.isArray(entry)) {
        refuse(`the document\'s "layers" entry at index ${index} is not an object`);
      }
      const layer = entry as Record<string, unknown>;
      if (typeof layer.key !== 'string' || layer.key === '') {
        refuse(`the document\'s "layers" entry at index ${index} declares no key`);
      }
      const key = layer.key as string;
      if (typeof layer.label !== 'string' || layer.label === '') {
        refuse(`the document\'s layer "${key}" declares no label`);
      }
      if (keys.has(key)) {
        refuse(`the document\'s "layers" names the key "${key}" twice`);
      }
      keys.add(key);
    });
  }
  // The layer a one-layer export holds (OpenSpec `export-one-layer`,
  // design Decision 1): a key of the list, as a node's keys are.
  const exportedLayer = (document as { layer?: unknown }).layer;
  if (exportedLayer !== undefined) {
    if (typeof exportedLayer !== 'string' || exportedLayer === '') {
      refuse('the document\'s "layer" is not a key '
             + `(${JSON.stringify(exportedLayer)})`);
    }
    if (!keys.has(exportedLayer as string)) {
      refuse(`the document\'s "layer" names "${exportedLayer}", which the `
             + 'document\'s "layers" does not list');
    }
  }
  const visit = (node: ManifestNode, path: string): void => {
    const own = (node as { layers?: unknown }).layers;
    if (own !== undefined) {
      if (!Array.isArray(own)) {
        refuse(`node "${path}": "layers" is not a list of keys`);
      }
      const seen = new Set<string>();
      (own as unknown[]).forEach((key) => {
        if (typeof key !== 'string') {
          refuse(`node "${path}": "layers" holds an entry that is not a string`);
        }
        if (seen.has(key as string)) {
          refuse(`node "${path}": "layers" names "${key}" twice`);
        }
        seen.add(key as string);
        if (!keys.has(key as string)) {
          refuse(`node "${path}" names the layer "${key}", which the `
                 + 'document\'s "layers" does not list');
        }
      });
    }
    for (const child of node.children ?? []) {
      visit(child, `${path}/${child.name}`);
    }
  };
  visit(document.root, document.root.name);
  return (declared ?? []) as ManifestLayer[];
}

export function assertRenderable(document: Manifest,
                                 sourceUrl: string): LoadedDocument {
  const { value, settlement } = withDocumentLoad(
    () => assertRenderableScoped(document, sourceUrl));
  return { ...value, settlement };
}

/** Fetching and parsing finish before this complete synchronous validation.
 * Its binding roots and negative inspection facts never cross an await. */
function assertRenderableScoped(document: Manifest,
                                sourceUrl: string): Omit<LoadedDocument, 'settlement'> {
  if (document.format !== DOCUMENT_FORMAT
      && document.format !== LEGACY_DOCUMENT_FORMAT) {
    throw new Error(
      `${sourceUrl} declares document format ${JSON.stringify(document.format)}, ` +
      `which this viewer does not render; expected ${DOCUMENT_FORMAT} ` +
      `(or legacy ${LEGACY_DOCUMENT_FORMAT}).`,
    );
  }
  // One form, one version (OpenSpec `unify-the-simulation-model`, design
  // Decision 7): every older version is refused by name, saying to export
  // the model again, and so is one this build does not know yet.
  if (!RENDERED_VERSIONS.includes(document.version)) {
    const older = typeof document.version === 'number'
      && document.version < Math.min(...RENDERED_VERSIONS);
    throw new Error(
      `${sourceUrl} declares document version ${document.version}, which ` +
      `this viewer does not render; it renders version ` +
      `${RENDERED_VERSIONS.join(', ')}, the one form every machine is ` +
      'published in' + (older
        ? '; export the model again with a current machinome to read it here.'
        : '. The document is written to a schema this build cannot read: '
          + 'refusing it rather than rendering part of a machine it does not '
          + 'understand.'),
    );
  }
  for (const key of REMOVED_BLOCKS) {
    if ((document as unknown as Record<string, unknown>)[key] !== undefined) {
      throw new Error(
        `${sourceUrl} declares document version ${document.version} and ` +
        `carries a \`${key}\` object, which no document of the one form ` +
        'publishes: its machine is its `machine` block, and its time runs ' +
        'from the moment it is loaded. The document is malformed: refusing ' +
        'it rather than reading what its version does not declare.');
    }
  }
  if ((document as MachineDocument).machine === undefined) {
    throw new Error(
      `${sourceUrl} declares document version ${document.version} and ` +
      'carries no machine: every document of the one form carries its ' +
      '`machine` block. The document is malformed: refusing it rather than ' +
      'rendering a machine nothing runs.');
  }
  // The model's app record, read and checked with the document whatever
  // the mount presents (`show-a-models-own-app`, design Decisions 1 and
  // 3): a host that suppresses the chrome gets no app, and the same
  // refusal of a malformed record.
  assertApp(document, sourceUrl);
  // Every figure's shape, before the machine is read: which part each input
  // places is found from the turns of its bones too.
  assertFigures(document.root, sourceUrl);

  // Built and validated FIRST (D7): a malformed table -- a bad shape, a
  // duplicate name, a forward-only violation, a name colliding with a
  // declared driver id, or an entry whose own expression this evaluation
  // cannot support -- is refused here, before any operation or `params`
  // expression is walked. `bindingTable` throws bare; nothing here
  // catches or rewords it.
  const table = bindingTable(document, sourceUrl);

  // Every document of the one form carries its machine, whatever its
  // model declares: loaded and refused field by field here, before the
  // tree's expressions are walked, so a machine this viewer cannot execute
  // is refused before a single pose is evaluated.
  const machine = readMachine(document as MachineDocument, sourceUrl, table);
  // The `controls` table, read and checked HERE (design D1): after the
  // machine its entries reference, and before the tree walk, so a table
  // this viewer cannot resolve is refused before a single thing is
  // rendered. Each control's coordinate is published with its unit and
  // domain. A document with no key gets `[]`.
  const controls = readControls(
    document, sourceUrl, controlCoordinates(document, sourceUrl),
    machine.initial);

  // The identifiers an expression may name: the declared drivers and the
  // MACHINE's declared states, its clock and its memory. A bound's branch
  // placeholders are legal only inside that bound's own plan and are
  // deliberately not admitted here.
  const declared = new Set([
    ...Object.keys(document.drivers ?? {}),
    ...machine.declaredNames,
  ]);
  const missing = new Set<string>();

  // A name a document's expressions read, closed over the table (D5): a
  // binding name resolves away to what it transitively reads -- $t, a
  // declared driver id, or (a dangling reference) itself, unchanged --
  // BEFORE it is judged against the declared drivers. That is what makes
  // a binding name never reported as an undeclared driver, and what
  // still catches a name that is genuinely neither.
  // `$t`, the timeline's fraction, is published by no document of the one
  // form: a motor's part reads the machine's clock as `time`.
  const refuseTimeline = (expression: string): never => {
    const shown = expression.length > 80 ? `${expression.slice(0, 80)}…` : expression;
    throw new Error(
      `${sourceUrl} has the expression "${shown}", which reads ${TIME_ID}, ` +
      'the fraction of a timeline no document of the one form publishes; a ' +
      'part a motor turns reads the machine\'s clock as `time`. The document ' +
      'is malformed: export the model again with a current machinome.');
  };
  let inspect: ReturnType<typeof validationProfileInspector> | undefined;
  const undeclared = (expression: string): string[] => {
    inspect ??= validationProfileInspector(table.roots());
    const profileCall = inspect(prepare(expression));
    if (profileCall) {
      throw new Error(`${sourceUrl} uses profileOverlap outside a numeric Bound.`);
    }
    const names = [...table.closure(freeVariables(expression))];
    if (names.includes(TIME_ID)) refuseTimeline(expression);
    return names.filter((name) => !declared.has(name));
  };
  const note = (expression: string) => {
    undeclared(expression).forEach((name) => missing.add(name));
  };

  assertLayers(document, sourceUrl);
  const visit = (node: ManifestNode) => {
    // Read FIRST for this node (OpenSpec `draw-what-a-part-carries`,
    // design D6): a `markings` list this viewer cannot read is refused
    // before anything is rendered, on the surface the bindings table,
    // the machine and the controls table already stand on. A node with
    // no key reaches exactly the validation it reached before.
    assertMarkings(node, sourceUrl);
    // A look object below version 16, or a malformed one, is refused here,
    // before anything is rendered; only a choice carries a condition
    // (OpenSpec `draw-a-part-in-its-material`, design Decision 5).
    assertLook(node.color, document.version, `${sourceUrl} node ${node.name}`);
    if (isChoice(node.color)) note(node.color.when);
    for (const operation of node.operations) {
      const expressions = operation[0] === 'r'
        ? [operation[1]] : operation[1];
      for (const expression of expressions) {
        note(expression);
      }
    }
    for (const { name, turns } of node.bones ?? []) {
      for (const [, angle] of turns ?? []) {
        const names = undeclared(angle);
        if (names.length > 0) {
          throw new Error(
            `${sourceUrl} carries the node "${node.name}", whose bone "${name}" turns by an ` +
            `expression naming undeclared drivers (${names.sort().join(', ')}). The document is ` +
            'malformed: refusing it rather than rendering a wrong pose.',
          );
        }
      }
    }
    if (node.flexible) {
      if (!evaluatesTech(node.flexible.tech)) {
        throw new Error(
          `${sourceUrl} carries the flexible node "${node.name}", whose ` +
          `technology "${node.flexible.tech}" this viewer cannot ` +
          `evaluate; it evaluates: ${knownTechnologies()}. Refusing the ` +
          'document rather than rendering a wrong shape.',
        );
      }
      const refusal = specRefusal(node.flexible.spec);
      if (refusal !== null) {
        throw new Error(
          `${sourceUrl} carries the flexible node "${node.name}", whose ` +
          `spec this viewer's ${node.flexible.tech} cannot read: ` +
          `${refusal}. Refusing the document rather than rendering a ` +
          'wrong shape.',
        );
      }
      Object.values(node.flexible.params).forEach(note);
    }
    (node.children ?? []).forEach(visit);
  };
  visit(document.root);
  const places = readPlaces(document, sourceUrl, table);
  places.expressions().forEach(note);

  // Entries the document never references are validated too (D7): an
  // entry naming an undeclared driver is a malformed table by the
  // producer's own rule, and checking it costs one closure lookup per
  // entry.
  //
  // Two sorts of name more are legal HERE than in an operation: a bound's
  // BRANCH PLACEHOLDER, which has a value only while the plan that mints
  // it is being solved, and the RESERVED OWN-NAME a bound reads its own
  // coordinate under (ADR-128 §7). A document's binding table carries the
  // subexpressions its bounds share, so an entry reading either is an
  // ordinary entry. This viewer never evaluates the table forward: a
  // binding resolves through the shared DAG WHERE IT IS READ, so an entry
  // nothing reads is never evaluated. What stays refused is either reached
  // from an OPERATION, which no pose scope binds.
  const insidePlan = new Set([
    ...declared, ...machine.placeholders.keys(), machine.own,
  ]);
  (document.bindings ?? []).forEach((entry) => {
    for (const name of table.closure(freeVariables(entry.expression))) {
      if (name === TIME_ID) refuseTimeline(entry.expression);
      if (!insidePlan.has(name)) missing.add(name);
    }
  });

  if (missing.size > 0) {
    const known = [...declared].sort().join(', ') || 'none';
    throw new Error(
      `${sourceUrl} has expressions naming undeclared drivers ` +
      `(${[...missing].sort().join(', ')}); its drivers table declares: ` +
      `${known}. The document is malformed: refusing it rather than ` +
      'rendering a wrong pose.',
    );
  }

  return { table, machine, places, controls };
}

async function loadDocument(
  sourceUrl: string,
): Promise<{ document: Manifest } & LoadedDocument> {
  let response: Response;
  try {
    response = await fetch(sourceUrl);
  } catch (error) {
    throw new Error(`Failed to load ${sourceUrl}: ${String(error)}`);
  }
  if (!response.ok) {
    throw new Error(`Failed to load ${sourceUrl}: ${response.status}`);
  }
  let document: Manifest;
  try {
    document = await response.json() as Manifest;
  } catch (error) {
    throw new Error(`Failed to parse ${sourceUrl}: ${String(error)}`);
  }
  const { settlement, ...loaded } = assertRenderable(document, sourceUrl);
  return { document, ...loaded, settlement };
}

function resolveContainer(target: HTMLElement | string): HTMLElement {
  if (typeof target !== 'string') {
    return target;
  }
  const element = document.querySelector<HTMLElement>(target);
  if (!element) {
    throw new Error(`machinome-viewer: no element matches "${target}"`);
  }
  return element;
}

// ---------------------------------------------------------------------
// The panel's DOM (OpenSpec `execute-the-commit`, design §13;
// `unify-the-simulation-model`, design Decision 6). Everything here
// RENDERS a `PanelControlLayer` and calls back through the mount's
// actions; it decides nothing itself: what a gesture sends is decided in
// `panelControls.ts`.
//
// An input is a HANDLE: where it declares a range, a slider that shows
// where it stands; a passive readout of its design-unit value which, when
// activated, becomes an editor whose committed value is one signal; a
// nudge in each direction with its editable amount; and a jog in each
// direction, held. A state is a follow-only READOUT. An instruction is a
// BUTTON. Below them the speed ladder and the snapshot, restore and reset
// of the bank, and a refused run reported across the panel. There is no
// clock, transport, play, pause, step or elapsed time.

const PANEL_STYLE =
  'position:absolute;left:0;top:0;display:flex;flex-direction:column;' +
  'box-sizing:border-box;width:clamp(260px,30%,420px);max-width:100%;' +
  'max-height:100%;overflow:auto;gap:6px;padding:8px 10px;' +
  'background:rgba(30,33,38,0.65);color:#fff;' +
  'font:13px system-ui,sans-serif;';

const BUTTON_STYLE =
  'background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.25);' +
  'color:inherit;cursor:pointer;border-radius:4px;padding:2px 8px;' +
  'font:inherit;';

// The panel's breadcrumb over the focused layer; `prefix` names its
// classes.
function buildBreadcrumb(
  trail: BreadcrumbSegment[],
  children: string[],
  focus: (path: AssemblyPath | null) => void,
  prefix: string,
): HTMLElement {
  const nav = document.createElement('nav');
  nav.className = `${prefix}-breadcrumb`;
  nav.setAttribute('aria-label', 'Assembly focus');
  nav.style.cssText =
    'display:flex;flex-wrap:wrap;align-items:center;gap:4px;';

  trail.forEach((segment, index) => {
    if (index > 0) {
      nav.append(separator('/'));
    }
    nav.append(buildBreadcrumbStep(segment, focus, prefix));
  });

  const focused = trail[trail.length - 1].path;
  children.forEach((name) => {
    const marker = separator('|');
    marker.className = `${prefix}-descend-separator`;
    nav.append(marker);
    const button = document.createElement('button');
    button.className = `${prefix}-descend`;
    button.textContent = `${name} ▸`;
    button.setAttribute('aria-label', `Focus ${name}`);
    button.style.cssText = BUTTON_STYLE;
    button.addEventListener('click', () => {
      focus([...focused, name]);
    });
    nav.append(button);
  });

  return nav;
}

function buildBreadcrumbStep(
  segment: BreadcrumbSegment,
  focus: (path: AssemblyPath | null) => void,
  prefix: string,
): HTMLElement {
  const button = document.createElement('button');
  button.className = `${prefix}-breadcrumb-step`;
  button.textContent = segment.label;
  button.setAttribute('aria-label', `Focus ${segment.label}`);
  button.style.cssText = BUTTON_STYLE;
  if (segment.current) {
    button.setAttribute('aria-current', 'true');
    button.disabled = true;
    button.style.cssText += 'opacity:0.75;cursor:default;';
    return button;
  }
  button.addEventListener('click', () => {
    // The document root is `null` to the focus API, not an empty path.
    focus(segment.path.length === 0 ? null : segment.path);
  });
  return button;
}

function separator(mark: string): HTMLElement {
  const span = document.createElement('span');
  span.textContent = mark;
  span.setAttribute('aria-hidden', 'true');
  span.style.cssText = 'opacity:0.5;';
  return span;
}

function fillSpeedControl(select: HTMLSelectElement, speed: number): void {
  select.replaceChildren();
  for (const value of ladderFor(speed)) {
    const option = document.createElement('option');
    option.value = String(value);
    option.textContent = `\u00d7${value}`;
    select.append(option);
  }
  select.value = String(speed);
}

const RUN_FIELD_STYLE =
  'width:3.6em;font:inherit;background:rgba(255,255,255,0.08);'
  + 'border:1px solid rgba(255,255,255,0.25);border-radius:3px;'
  + 'color:inherit;padding:1px 3px;';

const RUN_LEGEND_STYLE = 'opacity:0.6;font-size:11px;';

const RUN_OUTCOME_STYLE =
  'opacity:0.85;font-size:11px;min-height:13px;max-width:32em;';


interface PanelChromeActions {
  /** A value committed in an input's editor, in design units. */
  commit(id: string, to: number): void;
  /** A nudge `by` the signed amount, in design units. */
  nudge(id: string, by: number): void;
  setNudge(id: string, amount: number): void;
  /** A jog held in `direction`, and let go. */
  jog(id: string, direction: number): void;
  release(id: string): void;
  /** A hand takes a slider's thumb, and lets it go. */
  hold(id: string): void;
  letGo(id: string): void;
  /** A slider's thumb moved, `took` the wall seconds since the hand's last
   * move of it, or null where there is none to measure. */
  slid(id: string, slider: HTMLInputElement, took: number | null): void;
  /** A declared instruction pressed. */
  play(name: string): void;
  snapshot(): void;
  restore(): void;
  reset(): void;
  setSpeed(speed: number): void;
  focus(path: AssemblyPath | null): void;
}

interface PanelChrome {
  /** The panel's scrollport, retained across data-driven rebuilds. */
  element: HTMLElement;
  /** Rewrite the fields the bank moved, and nothing else: the panel is not
   * rebuilt per frame. */
  follow(following: Following): void;
  /** Mark an instruction's button busy while its signals are on their way. */
  indicate(name: string, busy: boolean): void;
  /** Write a control's outcome line, by input id or instruction name. */
  report(key: string, outcome: PanelOutcome | null): void;
  /** Show the speed a host set. */
  speed(speed: number): void;
  remove(): void;
}

/** What one field of the panel does when the bank moves it. */
type FieldWriter = (moved: FollowedInput) => void;

function buildPanelRow(control: PanelInputControl,
                         actions: PanelChromeActions,
                         fields: Map<string, FieldWriter>,
                         reports: Map<string, (text: string) => void>,
                         releasers: Set<() => void>): HTMLElement {
  const row = document.createElement('div');
  row.className = 'panel-input';
  row.dataset.input = control.id;
  row.style.cssText = 'display:flex;align-items:center;gap:8px;'
    + 'flex-wrap:wrap;';

  const name = document.createElement('span');
  name.textContent = control.label;
  name.style.cssText = 'min-width:5em;';
  row.append(name);

  let slider: HTMLInputElement | null = null;
  // Whether a hand holds the thumb: while it does the thumb is the hand's,
  // and the frames do not write it.
  let held = false;
  if (control.slider !== null) {
    // `range` is PRESENTATION and never a clamp: the thumb is pinned at an
    // end while the readout stays truthful.
    slider = document.createElement('input');
    slider.type = 'range';
    slider.className = 'panel-slider';
    slider.dataset.input = control.id;
    slider.min = String(control.slider.min);
    slider.max = String(control.slider.max);
    slider.step = control.slider.step === null
      ? 'any' : String(control.slider.step);
    slider.value = String(control.slider.position);
    slider.style.cssText = 'flex:1;margin:0;min-width:120px;';
    slider.setAttribute('aria-label', `${control.label} slider`);
    const thumb = slider;
    // When the hand last moved the thumb, in wall milliseconds; null before
    // its first move since it took hold, and while no hand holds it.
    let lastMove: number | null = null;
    // Let go -- and the `change` that ends a key's move too -- the thumb
    // shows where the input stands.
    const letGo = (): void => {
      held = false;
      lastMove = null;
      actions.letGo(control.id);
    };
    thumb.addEventListener('pointerdown', () => {
      held = true;
      lastMove = null;
      actions.hold(control.id);
    });
    thumb.addEventListener('pointerup', letGo);
    thumb.addEventListener('pointercancel', letGo);
    thumb.addEventListener('change', letGo);
    thumb.addEventListener('blur', letGo);
    thumb.addEventListener('input', () => {
      const now = performance.now();
      const took = held && lastMove !== null ? (now - lastMove) / 1000 : null;
      lastMove = held ? now : null;
      actions.slid(control.id, thumb, took);
    });
    row.append(thumb);
  }

  // A readout that holds still while its value moves: the number and the
  // unit are separate elements, tabular figures in a reserved width (ten:
  // sign, four integer digits, point, four decimals). Activated, it becomes
  // a text editor with no spinner arrows; Enter or leaving it commits a
  // finite number as one signal, Escape or anything else leaves the input.
  const readout = document.createElement('span');
  readout.className = 'panel-readout-box';
  const figure = document.createElement('span');
  figure.className = 'panel-value';
  figure.dataset.input = control.id;
  figure.tabIndex = 0;
  figure.setAttribute('role', 'button');
  figure.setAttribute('aria-label', control.unit === null
    ? `Edit ${control.label} exact value`
    : `Edit ${control.label} exact value (${control.unit})`);
  figure.style.cssText = 'display:inline-block;min-width:10ch;text-align:right;'
    + 'font-variant-numeric:tabular-nums;cursor:text;';
  figure.textContent = control.readout;
  const editor = document.createElement('input');
  editor.className = 'panel-value-editor';
  editor.dataset.input = control.id;
  editor.type = 'text';
  editor.inputMode = 'decimal';
  editor.style.cssText = 'display:none;box-sizing:border-box;width:10ch;'
    + 'text-align:right;font:inherit;font-variant-numeric:tabular-nums;'
    + 'background:transparent;color:inherit;border:0;padding:0;';
  editor.setAttribute('aria-label', control.unit === null
    ? `${control.label} exact value`
    : `${control.label} exact value (${control.unit})`);
  const unit = document.createElement('span');
  unit.textContent = control.unit === null ? '' : ` ${control.unit}`;
  readout.append(figure, editor, unit);
  const pinned = (isPinned: boolean): void => {
    readout.style.color = isPinned ? '#ffd166' : 'inherit';
    readout.title = isPinned ? 'outside the declared range' : '';
  };
  pinned(control.pinned);
  row.append(readout);

  let cancelEdit = false;
  const beginEdit = (): void => {
    editor.value = figure.textContent ?? '';
    figure.style.display = 'none';
    editor.style.display = 'inline-block';
    editor.focus();
    editor.select();
  };
  const finishEdit = (): void => {
    const text = editor.value.trim();
    const asked = text === '' ? Number.NaN : Number(text);
    editor.style.display = 'none';
    figure.style.display = 'inline-block';
    if (!cancelEdit && Number.isFinite(asked)) actions.commit(control.id, asked);
    cancelEdit = false;
  };
  let editing = false;
  figure.addEventListener('click', () => { editing = true; beginEdit(); });
  figure.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      editing = true;
      beginEdit();
    }
  });
  editor.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter' && event.key !== 'Escape') return;
    event.preventDefault();
    cancelEdit = event.key === 'Escape';
    if (editing) { editing = false; finishEdit(); }
  });
  editor.addEventListener('blur', () => {
    if (editing) { editing = false; finishEdit(); }
  });

  // The amount box is read when a nudge is pressed, so a maker who types an
  // amount and presses gets that amount; editing it moves nothing.
  const amount = document.createElement('input');
  amount.type = 'number';
  amount.className = 'panel-nudge';
  amount.dataset.input = control.id;
  amount.value = formatDisplay(control.nudge);
  amount.style.cssText = RUN_FIELD_STYLE;
  amount.setAttribute('aria-label', `${control.label} nudge amount`);
  amount.addEventListener('change', () => {
    const asked = Number(amount.value);
    if (Number.isFinite(asked) && amount.value !== '') {
      actions.setNudge(control.id, asked);
    }
  });
  const currentAmount = (): number => {
    const typed = Number(amount.value);
    return Number.isFinite(typed) && amount.value !== '' ? typed : control.nudge;
  };

  for (const sign of [-1, 1]) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = sign < 0 ? 'panel-minus' : 'panel-plus';
    button.dataset.input = control.id;
    button.textContent = sign < 0 ? '-' : '+';
    button.setAttribute('aria-label', `Nudge ${control.label} ${sign < 0 ? 'down' : 'up'}`);
    button.style.cssText = 'font:inherit;min-width:2em;';
    button.addEventListener('click', () => {
      actions.nudge(control.id, sign * currentAmount());
    });
    row.append(button);
  }
  row.append(amount);

  // A jog, held: pressed, it sends a signal toward the end of the range at
  // the nudge's pace; let go -- or the pointer cancelled, its capture lost,
  // the window's focus or the page gone -- the signal ends where the input
  // stands. A jog left engaged is the failure that damages trust.
  for (const sign of [-1, 1]) {
    const way = sign < 0 ? 'down' : 'up';
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'panel-jog';
    button.dataset.input = control.id;
    button.dataset.direction = sign < 0 ? '-' : '+';
    button.textContent = sign < 0 ? '◂' : '▸';
    button.setAttribute('aria-label', `Jog ${control.label} ${way}`);
    button.title = `Hold to move ${control.label} ${way} at the nudge's pace`;
    button.style.cssText = BUTTON_STYLE;
    let held = false;
    const release = (): void => {
      if (!held) return;
      held = false;
      button.style.cssText = BUTTON_STYLE;
      actions.release(control.id);
    };
    releasers.add(release);
    button.addEventListener('pointerdown', (event: PointerEvent) => {
      event.preventDefault();
      if (held) return;
      held = true;
      button.style.cssText = BUTTON_STYLE + 'background:rgba(127,209,255,0.35);';
      try {
        button.setPointerCapture(event.pointerId);
      } catch {
        // A browser that cannot capture still releases on pointerup.
      }
      actions.jog(control.id, sign);
    });
    button.addEventListener('pointerup', release);
    button.addEventListener('pointercancel', release);
    button.addEventListener('lostpointercapture', release);
    row.append(button);
  }

  const outcome = document.createElement('div');
  outcome.className = 'panel-outcome';
  outcome.dataset.input = control.id;
  outcome.style.cssText = `${RUN_OUTCOME_STYLE}flex-basis:100%;`;
  outcome.textContent = formatPanelOutcome(control.outcome);
  row.append(outcome);
  reports.set(control.id, (text) => {
    if (outcome.textContent !== text) outcome.textContent = text;
  });
  fields.set(control.id, (moved) => {
    figure.textContent = moved.readout;
    // A field a maker is editing keeps what the maker typed.
    if (!editing) editor.value = moved.readout;
    if (slider !== null && moved.slider !== null) {
      if (!held) slider.value = String(moved.slider.position);
      pinned(moved.slider.position !== moved.display);
    }
  });
  return row;
}

/** One declared instruction: a button that sends it as a named signal,
 * indicating while its signals are on their way, and the outcome of the
 * last press reported where it was made. */
function buildPanelInstruction(
  entry: PanelInstructionControl,
  actions: PanelChromeActions,
  indicators: Map<string, (busy: boolean) => void>,
  reports: Map<string, (text: string) => void>,
): HTMLElement {
  const cell = document.createElement('div');
  cell.className = 'panel-instruction-control';
  cell.dataset.instruction = entry.name;
  cell.style.cssText = 'display:flex;flex-direction:column;gap:2px;';

  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'panel-instruction';
  button.dataset.instruction = entry.name;
  button.textContent = entry.label;
  button.setAttribute('aria-label', `Play ${entry.label}`);
  button.style.cssText = BUTTON_STYLE;
  button.addEventListener('click', () => { actions.play(entry.name); });

  const outcome = document.createElement('div');
  outcome.className = 'panel-outcome';
  outcome.dataset.instruction = entry.name;
  outcome.setAttribute('aria-live', 'polite');
  outcome.style.cssText = RUN_OUTCOME_STYLE;
  const write = (report: string, refused: boolean): void => {
    outcome.textContent = report;
    outcome.style.color = refused ? '#ffd166' : '';
  };
  write(formatPanelOutcome(entry.outcome), entry.outcome?.status === 'refused');
  outcome.title = entry.outcome?.message ?? '';
  reports.set(entry.name, (text) => { write(text, text.startsWith('refused')); });

  indicators.set(entry.name, (busy) => {
    if (busy) {
      button.setAttribute('aria-busy', 'true');
      button.style.cssText = BUTTON_STYLE
        + 'background:rgba(127,209,255,0.35);';
    } else {
      button.removeAttribute('aria-busy');
      button.style.cssText = BUTTON_STYLE;
    }
  });

  cell.append(button, outcome);
  return cell;
}

function buildPanelChrome(
  container: HTMLElement,
  layer: PanelControlLayer,
  actions: PanelChromeActions,
  restorable: boolean,
): PanelChrome {
  const fields = new Map<string, FieldWriter>();
  const readings = new Map<string, (text: string) => void>();
  const indicators = new Map<string, (busy: boolean) => void>();
  const reports = new Map<string, (text: string) => void>();
  const releasers = new Set<() => void>();

  const panel = document.createElement('div');
  panel.className = 'panel-controls';
  panel.style.cssText = PANEL_STYLE;
  panel.append(buildBreadcrumb(layer.breadcrumb, layer.children,
                               actions.focus, 'panel'));

  layer.inputs.forEach((control) => {
    panel.append(buildPanelRow(control, actions, fields, reports, releasers));
  });

  layer.readouts.forEach((entry) => {
    const row = document.createElement('div');
    row.className = 'panel-readout';
    row.dataset.readout = entry.id;
    row.style.cssText = 'display:flex;align-items:center;gap:8px;';
    const name = document.createElement('span');
    name.textContent = entry.label;
    name.style.cssText = 'min-width:5em;';
    const value = document.createElement('span');
    value.className = 'panel-readout-value';
    value.dataset.readout = entry.id;
    value.textContent = entry.readout;
    value.style.cssText = 'font-variant-numeric:tabular-nums;';
    readings.set(entry.id, (text) => { value.textContent = text; });
    row.append(name, value);
    if (entry.unit !== null) {
      const unit = document.createElement('span');
      unit.textContent = entry.unit;
      unit.style.cssText = RUN_LEGEND_STYLE;
      row.append(unit);
    }
    panel.append(row);
  });

  if (layer.instructions.length > 0) {
    const row = document.createElement('div');
    row.className = 'panel-instructions';
    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;';
    layer.instructions.forEach((entry) => {
      row.append(buildPanelInstruction(entry, actions, indicators, reports));
    });
    panel.append(row);
  }

  // The speed ladder, on every machine: how fast the machine's time runs,
  // as a multiple of real time. Nothing here stops time.
  const session = document.createElement('div');
  session.className = 'panel-session';
  session.style.cssText = 'display:flex;gap:6px;align-items:center;flex-wrap:wrap;';
  const speed = document.createElement('select');
  speed.className = 'panel-speed';
  speed.setAttribute('aria-label', 'Speed');
  speed.title = 'How fast the machine\'s time runs, as a multiple of real '
    + 'time. Every event inside a frame still fires exactly and in order.';
  speed.style.cssText =
    'background:none;border:1px solid rgba(255,255,255,0.4);' +
    'border-radius:3px;color:inherit;font:inherit;padding:1px 4px;';
  fillSpeedControl(speed, layer.speed.speed);
  speed.addEventListener('change', () => { actions.setSpeed(Number(speed.value)); });

  const sessionButton = (className: string, text: string, title: string,
                         act: () => void): HTMLButtonElement => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = className;
    button.textContent = text;
    button.title = title;
    button.style.cssText = 'font:inherit;';
    button.addEventListener('click', act);
    return button;
  };
  const restore = sessionButton('panel-restore', 'Restore',
    'Put the machine back at the bank the snapshot took', () => actions.restore());
  restore.disabled = !restorable;
  session.append(
    speed,
    sessionButton('panel-snapshot', 'Snapshot', 'Take the machine\'s bank',
                  () => actions.snapshot()),
    restore,
    sessionButton('panel-reset', 'Reset', 'Put the machine back at its defaults',
                  () => actions.reset()),
  );
  panel.append(session);

  // A run the machine refused, across the panel rather than at a control:
  // no gesture of a maker's made it. The machine's time stopped on it.
  const refusal = document.createElement('div');
  refusal.className = 'panel-refusal';
  refusal.setAttribute('role', 'status');
  refusal.hidden = layer.refusal === null;
  refusal.textContent = layer.refusal === null ? '' : `stopped: ${layer.refusal}`;
  refusal.style.cssText = 'color:#ffd166;font-size:12px;max-width:40em;';
  panel.append(refusal);

  // The window losing focus and the page ceasing to be shown let go of
  // every jog held, once for the whole panel.
  const releaseAll = (): void => { releasers.forEach((release) => release()); };
  const onVisibility = (): void => { if (document.hidden) releaseAll(); };
  window.addEventListener('blur', releaseAll);
  document.addEventListener('visibilitychange', onVisibility);

  container.append(panel);
  return {
    element: panel,
    follow(following: Following) {
      for (const moved of following.inputs) fields.get(moved.id)?.(moved);
      for (const moved of following.readouts) {
        readings.get(moved.id)?.(moved.readout);
      }
    },
    indicate(name: string, busy: boolean) {
      indicators.get(name)?.(busy);
    },
    report(key: string, outcome: PanelOutcome | null) {
      reports.get(key)?.(formatPanelOutcome(outcome));
    },
    speed(next: number) {
      if (speed.value !== String(next)) fillSpeedControl(speed, next);
    },
    remove: () => {
      releaseAll();
      window.removeEventListener('blur', releaseAll);
      document.removeEventListener('visibilitychange', onVisibility);
      panel.remove();
    },
  };
}

function label(text: string): HTMLElement {
  const span = document.createElement('span');
  span.textContent = text;
  span.style.cssText = RUN_LEGEND_STYLE;
  return span;
}
