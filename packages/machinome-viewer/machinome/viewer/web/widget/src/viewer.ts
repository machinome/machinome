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
  controlPlan, resolveBaseUrl, resolveOptions, showsDriverChrome,
  showsPartControls, showsRunControls,
} from './options';
import {
  BreadcrumbSegment, ControlLayer, controlLayer, DriverControl,
  driverControl, formatDisplay, formatReadout,
} from './controls';
import {
  DriverListener, DriverStore, TriggerHandle, toNative,
} from './drivers';
import {
  Animation, advance, assertSpeed, cycleSecondsFor, formatMachineTime,
  ladderFor, timelinePosition, timelineTime,
} from './playback';
import {
  DEFAULT_NUDGE, formatOutcome, runControlLayer, runInputControl,
  transportPlan,
} from './runControls';
import type {
  JogPlan, NudgePlan, OutcomeReport, RunControlLayer, RunControlsInput,
  RunInputControl, RunInstructionControl, TransportPlan,
} from './runControls';
import { republishPlan } from './run/republish';
import type { RunIdentity } from './run/republish';
import { EvalScope, freeVariables, TIME_ID } from './evaluator';
import {
  validationProfileInspector, prepare, releaseExpressions, retainExpressions,
  structureOf, withDocumentLoad,
} from './expressions';
import type { DocumentSettlement, NodeId } from './expressions';
import { BindingTable, bindingTable, EMPTY_BINDINGS } from './bindings';
import { loadProgram, uncomputedValues } from './run/program';
import type {
  LoadedProgram, ProgramCoordinate, RunDocument,
} from './run/program';
import { RunRuntime } from './run/runtime';
import type { CommittedFrame, Outcome } from './run/runtime';
import type { RunState } from './run/run';
import { clockedScope, posed, poseScope } from './run/pose';
import { loadClocked, ONE_FORM_VERSION } from './clocked/document';
import type { ClockedDocument, LoadedMachine } from './clocked/document';
import { clockAdvance } from './clocked/clock';
import { clockedMachine } from './clocked/machine';
import type {
  ClockedMachine, ClockedRequest, ClockedSnapshot, SignalsAndRuns,
} from './clocked/machine';
import { drawing, drawingClock } from './clocked/drawing';
import type { Drawing, DrawingClock, DrawnFrame } from './clocked/drawing';
import {
  clockedControlLayer, clockedFollowing, clockedInputControl, clockStepAmount,
  DEFAULT_CLOCK_STEP, formatClockedOutcome, gestureSeconds,
} from './clockedControls';
import type {
  ClockedControlLayer, ClockedInputControl, ClockedInstructionControl,
  ClockedOutcome, ClockTransportPlan, FollowedInput, Following,
} from './clockedControls';
import { evaluatesTech, knownTechnologies, specRefusal } from './flexible';
import {
  AssemblyNode, AssemblyPath, LayerScope, WidgetTree, operationsMatrix,
} from './tree';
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
   * posed document without instructions or a clocked machine (API 29),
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

/** What a host drives a running document with (design §7). `move`,
 * `rate` and `trigger` resolve when the command RETIRES, with its final
 * status and the travel it admitted -- the one thing the pilot's model
 * insists every request reports. */
export interface RunHandle {
  identity(): string;
  dt(): number;
  tick(): number;
  /** Elapsed simulation seconds, which never wrap. */
  elapsed(): number;
  state(): Record<string, number>;
  coordinates(): Record<string, ProgramCoordinate>;
  start(): void;
  pause(): void;
  running(): boolean;
  /** Integrate exactly `ticks` ticks, whether or not the run is started
   * -- which is what makes a headless or a scripted drive
   * deterministic. */
  step(ticks?: number): Promise<void>;
  move(input: string, request: { by?: number; to?: number;
                                 duration?: number }): Promise<Outcome[]>;
  rate(input: string, rate: number): Promise<Outcome[]>;
  trigger(name: string): Promise<Outcome[]>;
  cancel(input: string): void;
  reset(): Promise<void>;
  snapshot(): Promise<RunState>;
  restore(state: RunState): Promise<void>;
  onCommit(listener: (frame: CommittedFrame) => void): () => void;
  onOutcome(listener: (outcome: Outcome) => void): () => void;
  /** False when the page could not create the worker and the same
   * engine is running on the rendering thread instead. */
  runsInWorker: boolean;
}

/** What a host drives a CLOCKED document with (design §3, §12): the
 * bank, one request per gesture, and the session verbs. Synchronous:
 * a clocked request is one gesture, one solve, one pose, and the pose
 * is main-thread work in any case. The cadence verbs are refused by
 * name -- a clocked machine has none.
 *
 * Two verbs and no more are added to the pure library (OpenSpec
 * `run-the-clock`, design §7): the CLOCK's transport, which is a page
 * concern -- the frames are here, not in `machine.ts`. A host that wants
 * a single frame's worth calls `move(machine.clock()!, {by})`, which it
 * already can.
 *
 * They are NOT named `play`/`step`: `step()` is an existing member of
 * `ClockedMachine` that refuses by name -- a clocked machine has no tick
 * -- and reusing the word for the clock would make one handle answer two
 * meanings for it. */
export interface MachineHandle extends ClockedMachine {
  /** Whether the clock's transport is running. `false` for a machine
   * that declares no clock, and no guard is needed for that. */
  clockPlaying(): boolean;
  /** Start or stop the clock. Refused by name on a machine that
   * declares no clock: there is nothing to run. */
  setClockPlaying(playing: boolean): void;
  /** Whether a drawn transition is running now: true from the request
   * that starts it until its last frame or its landing (OpenSpec
   * `show-a-models-own-app`, design Decision 6). The bank `state()`
   * answers already stands at the transition's end. */
  drawing(): boolean;
}

export type { ClockedRequest, ClockedSnapshot };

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
  setTime(time: number): void;
  /** The playback speed, a multiple of real time (1 without a loop). */
  speed(): number;
  /** Set the playback speed; a non-positive or non-finite value is
   * refused. Accepted for a loop-less document, where it has no effect
   * on playback until a republish brings a loop. */
  setSpeed(speed: number): void;
  // The driving API (ADR-056 stage 3b). Values are NATIVE driver units
  // and ids are verbatim from the document; `range` never clamps.
  drivers(): Record<string, ManifestDriver>;
  driver(id: string): number;
  setDriver(id: string, value: number): void;
  onDriverChange(listener: DriverListener): () => void;
  instructions(): Record<string, ManifestInstruction>;
  trigger(name: string): TriggerHandle;
  /** The run of a document carrying a program, or `null` for one that
   * carries none -- which is every document of versions 1 to 4, so a
   * host asks one question and gets a truthful answer. */
  run(): RunHandle | null;
  /** The CLOCKED machine of a version 8 document, or `null` for one
   * that carries none. `run()` is null for a version 8 document and
   * this is null for every other: one question, one truthful answer
   * (OpenSpec `execute-the-commit`, design §4). */
  machine(): MachineHandle | null;
  /** Subscribe to the clocked machine's changes (OpenSpec
   * `show-a-models-own-app`, design Decision 6): the listener is called
   * with no argument, once, after every accepted operation that changes
   * the committed bank or starts or ends a drawn transition, whoever made
   * it -- the panel, a host's `machine()` call, the clock's transport, a
   * dragged slider, a drawing's last frame or its landing, a load or a
   * republish -- and never for a refused request. It means that what was
   * last read may be stale; it observes and must not drive the viewer
   * from inside itself (ADR-049). The subscription belongs to the mount,
   * so it survives a republish that replaces the machine. A document with
   * no clocked machine never notifies. Returns the function that cancels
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
  let time = resolved.time;
  let playing = false;
  let slider: HTMLInputElement | undefined;
  let controlElements: HTMLElement[] = [];
  let cycleSeconds = 1;
  // Real-time playback (OpenSpec `real-time-playback`): the document's
  // animation block as last loaded, the maker's or host's speed, and the
  // bar's speed control and machine-time readout when the block carries
  // a loop. `speed` survives a republish exactly as `time` does.
  let animation: Animation = { fps: 30, frames: 360 };
  let speed = resolved.speed;
  let speedControl: HTMLSelectElement | undefined;
  let readout: HTMLElement | undefined;
  let disposed = false;
  // The driver chrome, rebuilt whenever the focused layer or the
  // document changes and updated in place while values move.
  let driverChrome: DriverChrome | undefined;
  // True while a control of ours is writing a value, so the change we
  // hear back does not fight the input the maker is dragging.
  let drivingFromChrome = false;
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
  // The run of a version 5 document (OpenSpec `run-in-the-worker`). A
  // document carrying no program never builds one, and every version 1
  // to 4 mount is untouched by all of this.
  let runtime: RunRuntime | undefined;
  let loadedProgram: LoadedProgram | null = null;
  let bank: Record<string, number> = {};
  let elapsedSeconds = 0;
  // The CLOCKED machine of a version 8 document (OpenSpec
  // `execute-the-commit`). A document carrying none never builds one,
  // and every version 1 to 7 mount is untouched by all of this. The
  // executor is SYNCHRONOUS and on this thread: a request is one
  // gesture, one solve, one pose (design §3).
  let loadedMachine: LoadedMachine | null = null;
  let machine: (ClockedMachine & SignalsAndRuns) | undefined;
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
  const markMachineChanged = (): void => { machineChanged = true; };
  function machineOperation<T>(action: () => T): T {
    machineDepth += 1;
    try {
      return action();
    } finally {
      machineDepth -= 1;
      if (machineDepth === 0 && machineChanged) {
        machineChanged = false;
        if (!disposed) machineChanges.notify();
      }
    }
  }
  /** A load or a republish built, rebuilt or kept the machine: notified
   * at once, after it is installed (design Decision 6). */
  const notifyMachineInstalled = (): void => {
    machineChanged = false;
    if (!disposed) machineChanges.notify();
  };
  let clockedChrome: ClockedChrome | undefined;
  const clockedNudge: Record<string, number> = {};
  let clockedOutcomes: Record<string, ClockedOutcome | null> = {};
  // The CLOCK's transport (OpenSpec `run-the-clock`, design §5). While
  // playing, the render loop issues exactly ONE `move(clock, {by})` per
  // rendered frame; a refusal PAUSES and reports rather than repeating a
  // refused request sixty times a second. `clockWidth` is the width of
  // the widest elapsed reading shown so far, so the digits hold still.
  let clockPlaying = false;
  let clockStep = DEFAULT_CLOCK_STEP;
  let clockRefusal: string | null = null;
  let clockWidth = 0;
  // The DRAWING of one request (OpenSpec `play-the-instruction`, design
  // §3; `draw-every-request`, design D1). At most ONE runs at a time and
  // it is the only authority over the pose while it does: the machine
  // was solved once, at the gesture, and every frame here is a POSE of a
  // transition that has already happened. `drawnBank` is what the model
  // is SHOWING, which is what every scope must read while a drawing
  // runs -- the machine's own bank stands at the transition's end from
  // the instant of the request.
  //
  // `name` is an INDICATOR KEY and not the request: an instruction
  // BUTTON carries `aria-busy` because nothing else on it moves, while a
  // handle's gesture passes `null` and indicates by the thing the maker
  // is watching -- its own reading and thumb sweeping under `follow`.
  //
  // `clock` starts at the drawing's FIRST DRAWN FRAME (OpenSpec
  // `draw-a-press-from-its-first-frame`, design D3): the wall delta that
  // frame carries spans the press, and is not taken from the motion.
  let clockedDrawing: { name: string | null; drawn: Drawing;
                        clock: DrawingClock } | null = null;
  let drawnBank: Record<string, number> | null = null;
  // True only while a request the viewer will DRAW is being made
  // (`draw-a-press-from-its-first-frame`, design D1): the machine's pose
  // hook then JUDGES the request's final pose and shows none of it. Set
  // and cleared in a `try`/`finally` around that one request, so it is
  // false on every exit of every door.
  let judging = false;
  // The PRESS on a clocked slider, if one lasts (OpenSpec
  // `follow-the-slider-as-it-is-dragged`, design Decisions 1 to 7): at
  // most one. `released` is the slider whose press was let go since the
  // last animation frame, whose own `change` is then not a request
  // (design Decision 1). `following` is the pose hook's third mode, true
  // only while a followed position is asked: the tree is updated and
  // nothing is drawn, the frame loop drawing it (design Decisions 3 and
  // 6); `followed` is what that request posed.
  let press: SliderPress | null = null;
  let released: HTMLInputElement | null = null;
  let following = false;
  let followed: { bank: Record<string, number>; moved: string[] } | null = null;
  // The running chrome (OpenSpec `drive-the-run-on-screen`). What a
  // maker has typed into the amount and rate fields is a REQUEST
  // setting, not a coordinate: it survives a republish and moves
  // nothing by itself. `outcomes` is the last report of each control,
  // by input id or instruction name; `refusal` is the run's own message
  // for a tick it refused, shown across the panel until the next tick
  // commits.
  let runChrome: RunChrome | undefined;
  const nudgeSettings: Record<string, NudgePlan> = {};
  const jogSettings: Record<string, JogPlan> = {};
  let outcomes: Record<string, OutcomeReport | null> = {};
  // How many requests each control still has in flight. A control
  // indicates the run until its OWN commands retire, which is a
  // different question from what its last report said: pressing an
  // instruction whose input the previous press still owns is refused
  // at once, and the movement already running is untouched.
  let pending: Record<string, number> = {};
  let refusal: string | null = null;
  let republishNotice: string | null = null;
  // The widest elapsed reading shown so far: the readout widens once and
  // never narrows, so the digits hold still as the run grows.
  let elapsedWidth = 0;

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
  // (Decision 7). Named apart from `clockedRequest`'s own `draw`, the
  // flag saying whether a request is drawn.
  const continuous = resolved.renderMode === 'continuous';
  const drawPicture = (): void => {
    renderer.render(scene, camera);
    if (continuous) {
      drawn = { tree, revision: presentation.picture.value(),
                camera: cameraReading(camera) };
    }
  };

  // Under a run the BANK is what poses the geometry, and the program's
  // clock name binds to elapsed simulation seconds beside it. `$t` stays
  // 0 for a version 5 document, because no expression in one reads it.
  const scope = (): EvalScope => {
    const poseBindings = bindingsTable;
    // Under a CLOCKED root the BANK poses the geometry and `$t` SWEEPS:
    // a version 8 document publishes the ordinary `animation` object, so
    // a geometry that is a formula of `$t` animates while the bank
    // stands (design §10).
    if (machine !== undefined) {
      // While a drawing runs, the bank the model SHOWS is the drawing's
      // -- not the machine's, which stands at the transition's end. One
      // scope, so the timeline's own `$t` frames pose from the same
      // values the drawing does.
      return clockedScope(drawnBank ?? machine.state(), time,
                          bindingsTable);
    }
    return loadedProgram === null
      ? { time, drivers: drivers.scope(), get bindings() { return poseBindings.roots(); } }
      : poseScope(bank, loadedProgram.clock, elapsedSeconds, bindingsTable);
  };

  // One door for a driver value, whether the maker moved a slider or
  // the host called setDriver: identical store semantics, identical
  // re-evaluation, and a listener cannot tell the two apart.
  const driveTo = (id: string, value: number) => {
    drivers.setDriver(id, value);
    // The set is answered this frame: only the operations naming this
    // driver are re-evaluated, and the rest keep the matrices they
    // have.
    tree?.update(scope(), { time: false, drivers: drivers.tick() });
    drawPicture();
  };

  const setTime = (next: number) => {
    time = Math.min(Math.max(next, 0), 1);
    if (slider) {
      slider.value = String(timelinePosition(time, animation.frames));
    }
    if (readout && animation.loop !== undefined) {
      readout.textContent = formatMachineTime(time * animation.loop, animation.loop);
    }
    tree?.update(scope(), { time: true, drivers: EMPTY });
    drawPicture();
  };

  const setSpeed = (next: number) => {
    speed = assertSpeed(next);
    cycleSeconds = cycleSecondsFor(animation, speed);
    // Speed keeps its one meaning -- a multiple of real time -- and
    // under a run it changes how many TICKS a wall second earns, never
    // the step size (design D7).
    runtime?.setSpeed(speed);
    if (speedControl && speedControl.value !== String(speed)) {
      fillSpeedControl(speedControl, speed);
    }
    refreshTransport();
  };

  /** The transport bar, from where the run actually stands. Called on
   * every committed frame and after anything a control did. */
  const refreshTransport = () => {
    if (runChrome === undefined) {
      return;
    }
    const plan = transportPlan({
      running: runtime?.running() ?? false,
      speed,
      elapsedSeconds: runtime?.elapsedSeconds() ?? 0,
      tick: runtime?.tick() ?? 0,
      refusal,
      elapsedWidth,
    });
    elapsedWidth = Math.max(elapsedWidth, plan.elapsed.length);
    runChrome.transport(plan);
  };

  /** Issue one request and report its outcome AT THE CONTROL that made
   * it (design D7), whatever the run answers.
   *
   * `key` is the input id or the instruction name -- the control the
   * maker pressed. A request made here goes through the same handle a
   * host would call, so the two are indistinguishable to the run, to
   * its listeners and to a readback.
   */
  const request = (key: string, unit: string | null,
                   issue: () => Promise<Outcome[]>,
                   at?: { x: number; y: number }): Promise<OutcomeReport | null> => {
    // A request into a paused run would report nothing, forever, which
    // is indistinguishable from a broken button: pressing a control is
    // asking the machine to move (design D5).
    if (runtime !== undefined && !runtime.running()) {
      runtime.start();
    }
    const started: OutcomeReport = {
      status: 'active', admitted: null, unit, message: null,
    };
    pending[key] = (pending[key] ?? 0) + 1;
    outcomes[key] = started;
    runChrome?.outcome(key, started, true);
    // The SAME report, in a second place, when the request was made at
    // a point on the model rather than on a panel control (design D9).
    // One code path, two places, and `formatOutcome` is the existing
    // function, so a press that is blocked says exactly what a nudge
    // that is blocked says.
    if (at !== undefined) {
      partLabel.show(started, at);
    }
    refreshTransport();
    return issue().then(
      (settled) => { outcomes[key] = summarise(settled, unit); },
      (error: unknown) => {
        // A request the run DECLINED -- a second command on an input
        // another one already owns, an unknown instruction, a duration
        // that is not a whole number of ticks. Reported in place, so a
        // manual control never appears to have taken over an input it
        // did not.
        outcomes[key] = {
          status: 'refused', admitted: null, unit,
          message: error instanceof Error ? error.message : String(error),
        };
      },
    ).then(() => {
      pending[key] = Math.max((pending[key] ?? 1) - 1, 0);
      runChrome?.outcome(key, outcomes[key], pending[key] > 0);
      if (at !== undefined) {
        partLabel.show(outcomes[key], at);
      }
      refreshTransport();
      // What it became, for the gesture's planner: a quantum that
      // completed advances the sweep origin, and one that did not
      // leaves it exactly where it was (design D11).
      return outcomes[key] ?? null;
    });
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
    nudge: (id: string) => nudgeSettings[id] ?? DEFAULT_NUDGE,
    trigger: (name: string, at: Point) => {
      const started = runtime;
      return started === undefined
        ? null : request(name, null, () => started.trigger(name), at);
    },
    move: (id: string, by: number, seconds: number, at: Point) => {
      const started = runtime;
      return started === undefined ? null : request(
        id, loadedProgram?.drivers[id]?.unit ?? null,
        () => started.move(id, { by, duration: seconds }), at);
    },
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

  /** Where a world point lands on screen (design D5-D7). */
  const project = (world: readonly [number, number, number]): Point | null => {
    if (disposed) {
      throw new Error('project cannot use a disposed viewer');
    }
    if (!Array.isArray(world) || world.length !== 3
        || !world.every((value) => typeof value === 'number' && Number.isFinite(value))) {
      throw new Error('project needs three finite world coordinates');
    }
    scene.updateMatrixWorld(true);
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

  /** Start (or restart) the run of a document carrying a program, posed
   * at its published rest bank before the first tick is ever taken.
   *
   * `republished` marks the targeted document update `machinome develop`
   * drives, where a live run may stand rather than restart: it keeps
   * its bank, its active commands, its step count and its elapsed clock
   * only when the republished program's identity and the run's step
   * size are both unchanged (OpenSpec `drive-the-run-on-screen`, §3).
   * A coordinate is never carried across because an identifier matched.
   */
  const startRuntime = async (document: Manifest,
                              program: LoadedProgram | null,
                              republished = false) => {
    const current: RunIdentity | null =
      runtime === undefined || loadedProgram === null
        ? null : { identity: runtime.identity(), dt: resolved.run.dt };
    const next: RunIdentity | null = program === null
      ? null : { identity: program.identity, dt: resolved.run.dt };
    const plan = republished ? republishPlan(current, next) : null;
    republishNotice = plan === null ? null : plan.message;
    if (plan !== null && plan.keep) {
      // The same machine: only the geometry and the chrome reconcile.
      loadedProgram = program;
      return;
    }
    runtime?.dispose();
    runtime = undefined;
    loadedProgram = program;
    elapsedSeconds = 0;
    outcomes = {};
    pending = {};
    refusal = null;
    elapsedWidth = 0;
    if (program === null) {
      bank = {};
      return;
    }
    bank = { ...program.initial };
    const started = RunRuntime.start(document as RunDocument, {
      dt: resolved.run.dt,
      record: resolved.run.record,
      autostart: resolved.run.autostart,
      sourceUrl,
    });
    runtime = started;
    started.setSpeed(speed);
    started.onFrame((frame) => {
      bank = frame.bank;
      elapsedSeconds = frame.clock;
      // Rendering never advances the run, and the run never renders: a
      // dropped frame drops DISPLAY, not mechanics.
      tree?.update(scope(), posed(frame.moved));
      // The readouts FOLLOW committed state and never feed a movement
      // back into the run. Only the controls whose input moved are
      // written; a refusal shown across the panel clears here, because
      // a tick has committed.
      if (refusal !== null) {
        refusal = null;
        runChrome?.refuse(null);
      }
      runChrome?.commit(frame);
      refreshTransport();
      drawPicture();
    });
    started.onRefusal((reply) => {
      // A tick that committed nothing: the whole machine disagreeing
      // with itself. Its message names the relation as its author wrote
      // it, it is shown across the panel rather than on one control,
      // and the run pauses on it rather than repeating the refused step
      // sixty times a second.
      refusal = reply.message;
      runChrome?.refuse(reply.message);
      refreshTransport();
    });
    // Awaited before the tree is built, so the handle a host receives
    // answers for a run that has loaded its program -- and so a program
    // the ENGINE refuses (rather than the loader) refuses the mount.
    await started.ready;
  };

  /** The clocked machine of a version 8 document, built once per load.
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
    // A press on the old machine is dropped with nothing asked: no
    // request reaches a machine that is gone or one the maker did not
    // drag (`follow-the-slider-as-it-is-dragged`, design Decision 5).
    dropPress();
    loadedMachine = loaded;
    clockedOutcomes = {};
    // A republish rebuilds the machine at its initial bank, so a drawing
    // of the old one is over: there is nothing left for it to draw.
    clockedDrawing = null;
    drawnBank = null;
    // A republish rebuilds the machine at its INITIAL bank, so it stops
    // the clock and returns it to zero, exactly as it restarts a run
    // (design §12). A maker watching a pendulum while editing its model
    // sees it go back to t = 0 on every rebuild, which is the truth
    // about what was rebuilt.
    clockPlaying = false;
    clockRefusal = null;
    if (loaded === null) {
      machine = undefined;
      return;
    }
    machine = clockedMachine(loaded, {
      pose: (next) => {
        // One pose per accepted request, through the existing change
        // set: only the nodes the moved ids reach are re-evaluated. The
        // machine has NOT assigned this bank yet -- that is what makes
        // a request atomic -- so `machine.state()` here is still the
        // bank the request started from, and the difference is exactly
        // what moved.
        const standing = machine === undefined ? {} : machine.state();
        const moved = Object.keys(next).filter(
          (id) => next[id] !== standing[id]);
        if (judging) {
          // A request the viewer will DRAW: its final pose is JUDGED --
          // every refusal a pose would make, with the same message --
          // and not shown. The scene stays at the bank the request
          // started from, which is where the drawing begins, and nothing
          // is rendered: the drawing's first frame is the next picture.
          tree?.admit(clockedScope(next, time, bindingsTable), posed(moved));
          // Accepted: the machine assigns this bank as the hook returns
          // (OpenSpec `show-a-models-own-app`, design Decision 6).
          if (moved.length > 0) markMachineChanged();
          return;
        }
        tree?.update(clockedScope(next, time, bindingsTable), posed(moved));
        if (moved.length > 0) markMachineChanged();
        if (following) {
          // A FOLLOWED position of a dragged slider
          // (`follow-the-slider-as-it-is-dragged`, design Decisions 3 and
          // 6): posed and not drawn. The update raised the picture's
          // revision, so the frame loop's one draw shows it.
          followed = { bank: next, moved };
          return;
        }
        // A request is a gesture, and a gesture that changed the pose
        // must reach the screen -- whether it came from the panel or
        // straight off the `machine()` handle a host holds.
        drawPicture();
      },
    });
  };

  /** POSE one frame of a drawing, and take the panel with it (OpenSpec
   * `play-the-instruction`, design §3, §9).
   *
   * What a frame costs is this: `tree.update` over the ids the frame
   * moved, and one narrow write per field that changed. The machine is
   * not called, and the panel is not rebuilt. A frame that moves no id
   * poses nothing (`draw-a-press-from-its-first-frame`, design D4): it
   * sets `drawnBank` and the tree is left as it stands. */
  const drawFrame = (frame: DrawnFrame) => {
    drawnBank = frame.bank;
    if (frame.moved.length > 0) {
      tree?.update(clockedScope(frame.bank, time, bindingsTable),
                   posed(frame.moved));
    }
    if (loadedMachine !== null && clockedChrome !== undefined) {
      clockedChrome.follow(clockedFollowing(loadedMachine, frame.bank,
                                            frame.moved));
    }
  };

  /** LAND the running drawing, if there is one: the drawn pose takes the
   * transition's end -- which is where the machine's bank already stands
   * -- and the drawing is over (design §8).
   *
   * A drawing owns the pose while it runs, so EVERY other thing that
   * would move or repose the machine calls this first. Landing loses
   * nothing: the transition already happened, and the alternative is a
   * maker who cannot act for two seconds. */
  const landDrawing = (): void => machineOperation(() => {
    const running = clockedDrawing;
    if (running === null) return;
    clockedDrawing = null;
    // A drawing ended (OpenSpec `show-a-models-own-app`, design
    // Decision 6); inside a gesture this folds into its one notification.
    markMachineChanged();
    drawFrame(running.drawn.land());
    drawnBank = null;
    if (running.name !== null) clockedChrome?.indicate(running.name, false);
  });

  /** Issue ONE request, report its outcome AT THE CONTROL that made it
   * (design §13) whatever the machine answers, and DRAW the transition
   * it reports where `draw` says so (OpenSpec `draw-every-request`,
   * design D3). A gesture an interlock holds is REPORTED, not swallowed.
   *
   * ONE DOOR with `clockedPlay`, in the same order for the same reason
   * (OpenSpec `draw-a-press-from-its-first-frame`, design D1, D2): land,
   * take the bank, make the request, write the outcome, start the
   * drawing, rebuild the panel ONCE, and render only if nothing is drawn.
   * A request that will be drawn is JUDGED (`judging`), so its end is
   * never shown and the scene stands at the transition's ORIGIN; the
   * panel is rebuilt after the drawing's state is set, so it reads that
   * origin at the first paint; and the press renders nothing, the
   * drawing's first frame being the next picture. A judged request that
   * starts no drawing but moved something -- a gesture whose tempo is
   * zero -- is published here with one `tree.update`, and rendered.
   *
   * `draw` is WHETHER, not how long: how long is `gestureSeconds`, and
   * it cannot be known before the request is made because it scales with
   * the travel the machine ADMITTED (OpenSpec
   * `draw-at-the-declared-tempo`, design D1, D5). So the seconds are
   * computed HERE, from the answer, between the rebuild and the drawing.
   *
   * `draw` is false for the CLOCK's own requests -- a played frame and a
   * step -- which land at once: a clock has seconds to spend per frame,
   * and a drawn step would be a transport control that pauses the
   * transport (design D4). */
  const clockedRequest = (id: string, request: { by?: number; to?: number },
                          draw = false, pressed = false): ClockedOutcome | null =>
    machineOperation(() => clockedRequestNow(id, request, draw, pressed));
  const clockedRequestNow = (id: string, request: { by?: number; to?: number },
                             draw: boolean, pressed: boolean): ClockedOutcome | null => {
    // `pressed` is a press's own drawn jump (OpenSpec
    // `follow-the-slider-as-it-is-dragged`, design Decision 3): it does
    // not end the press it belongs to, and its rebuild is replaced by the
    // row's report, so the slider the pointer holds stays in the page.
    // Every other request ends a press first, its last position asked.
    if (!pressed) endPress();
    const started = machine;
    if (started === undefined) return null;
    // A gesture LANDS a running drawing and then acts, on a bank the
    // maker can read (design §8).
    landDrawing();
    const unit = loadedMachine?.drivers[id]?.unit ?? null;
    // The bank the machine stands at BEFORE the request: what a drawing
    // draws from. Taken only where one will be drawn, so the transport's
    // sixty requests a second cost no copy they cannot use.
    const before = draw ? started.state() : null;
    let report: ClockedOutcome;
    let answered: ClockedRequest | null = null;
    try {
      // A drawn request is JUDGED, not posed: its end is shown by the
      // drawing's landing.
      judging = draw;
      try {
        answered = started.move(id, request);
      } finally {
        judging = false;
      }
      report = {
        status: 'completed',
        admitted: answered.admitted,
        unit,
        message: null,
        stops: answered.stops,
      };
    } catch (error) {
      report = {
        status: 'refused',
        admitted: null,
        unit,
        message: error instanceof Error ? error.message : String(error),
        stops: [],
      };
    }
    clockedOutcomes[id] = report;
    let drawingStarted = false;
    let published: { bank: Record<string, number>; moved: string[] } | null = null;
    if (answered !== null && before !== null) {
      // THE TEMPO its own input's declared instruction states, in the
      // proportion the ADMITTED travel bears to the declared one, or the
      // viewer's own short duration where the document declares no
      // travel on this input.
      drawingStarted = startDrawing(
        null, answered, before,
        gestureSeconds(id, answered.admitted,
                       loadedMachine?.instructions ?? {}), id);
      if (!drawingStarted) {
        const after = started.state();
        published = { bank: after, moved: publishJudged(before, after) };
      }
    }
    if (pressed) {
      clockedChrome?.report(id, report);
      // A press's jump that starts no drawing -- a tempo of zero seconds --
      // has no drawn frame to carry the panel, and no rebuild: what it
      // published is written in place, the held thumb excepted.
      if (published !== null && published.moved.length > 0
          && loadedMachine !== null) {
        clockedChrome?.follow(clockedFollowing(loadedMachine, published.bank,
                                              published.moved));
      }
    } else {
      rebuildClockedChrome();
    }
    if (!drawingStarted) drawPicture();
    return report;
  };

  /** PUBLISH the bank a JUDGED request committed when no drawing will show
   * it (OpenSpec `draw-a-press-from-its-first-frame`, design D1): one
   * `tree.update` over the ids that differ from `before`, nothing when
   * none does. It repeats the evaluation the judgement accepted under
   * the same scope, so it cannot refuse. It answers the ids it published. */
  const publishJudged = (before: Record<string, number>,
                         after: Record<string, number>): string[] => {
    const moved = Object.keys(after).filter((id) => after[id] !== before[id]);
    if (moved.length === 0) return moved;
    tree?.update(clockedScope(after, time, bindingsTable), posed(moved));
    return moved;
  };

  /** PLAY a declared instruction: ONE request, made once and before the
   * first frame, and the transition it describes DRAWN over the declared
   * duration (OpenSpec `play-the-instruction`, design §1, §7).
   *
   * One door for the panel's button and the host's own
   * `machine().trigger(name)`: identical semantics, and the panel
   * follows whoever pressed. The request is made in THIS task. Where the
   * instruction declares a duration above zero its final pose is JUDGED
   * and not shown (OpenSpec `draw-a-press-from-its-first-frame`, design
   * D1, D2): the end pose ADR-125's atomicity requires is checked, every
   * refusal it would make is made, and the scene stays at the
   * transition's origin, where the drawing begins. The panel is rebuilt
   * once, after the drawing's state is set, and nothing is rendered: the
   * drawing's first frame is the next picture. An instruction of zero
   * duration is posed and rendered by the machine's hook, as before. */
  const clockedPlay = (name: string): ClockedRequest =>
    machineOperation(() => clockedPlayNow(name));
  const clockedPlayNow = (name: string): ClockedRequest => {
    endPress();
    const started = machine as ClockedMachine;
    landDrawing();
    const declared = loadedMachine?.instructions[name];
    const stated = declared === undefined
      ? undefined : declared.by ?? declared.targets;
    const inputId = stated === undefined
      ? null : Object.keys(stated)[0] ?? null;
    const unit = inputId === null
      ? null : loadedMachine?.drivers[inputId]?.unit ?? null;
    // The bank the machine stands at BEFORE the request: what the
    // drawing draws from. Taken here, because `trigger` moves it.
    const before = started.state();
    const duration = declared?.duration ?? 0;
    const drawn = duration > 0;
    let answered: ClockedRequest;
    try {
      // A drawn instruction is JUDGED, not posed: its end is shown by the
      // drawing's landing.
      judging = drawn;
      try {
        answered = started.trigger(name);
      } finally {
        judging = false;
      }
    } catch (error) {
      clockedOutcomes[name] = {
        status: 'refused',
        admitted: null,
        unit,
        message: error instanceof Error ? error.message : String(error),
        stops: [],
      };
      rebuildClockedChrome();
      drawPicture();
      throw error;
    }
    clockedOutcomes[name] = {
      status: 'completed',
      admitted: answered.admitted,
      unit,
      message: null,
      stops: answered.stops,
    };
    const drawingStarted = startDrawing(name, answered, before, duration,
                                        inputId);
    if (drawn && !drawingStarted) publishJudged(before, started.state());
    // The panel is rebuilt ONCE, here, after the drawing's state is set,
    // carrying the report and reading the origin; the frames that follow
    // only rewrite the fields they move.
    rebuildClockedChrome();
    if (drawingStarted) clockedChrome?.indicate(name, true);
    else drawPicture();
    return answered;
  };

  /** Begin drawing `answered` from `before` over `duration` wall
   * seconds, and say whether a drawing started.
   *
   * Nothing is drawn where there is nothing to draw: a request admitted
   * at zero travel that committed nothing has no transition, and a
   * duration of zero lands the transition in one pose. Frame 0 is set at
   * once: it is the origin, where the scene already stands, so it poses
   * nothing (OpenSpec `draw-a-press-from-its-first-frame`, design D2, D4)
   * and only puts `drawnBank` at the origin for the panel the caller
   * rebuilds next. The caller rebuilds the panel and indicates; this
   * neither rebuilds nor indicates nor renders. */
  const startDrawing = (name: string | null, answered: ClockedRequest,
                        before: Record<string, number>, duration: number,
                        inputId: string | null): boolean => {
    if (!(duration > 0)) return false;
    if (answered.origin === answered.end && answered.commits.length === 0) {
      return false;
    }
    // TWO AUTHORITIES OVER ONE POSE is the one conflict a maker cannot
    // read, so starting a drawing stops the clock's transport where the
    // machine declares one -- as a reset already does. The caller's one
    // rebuild shows it stopped.
    clockPlaying = false;
    const integer = inputId !== null
      && loadedMachine?.drivers[inputId]?.dtype === 'int';
    const drawn = drawing(answered, before, duration, integer);
    clockedDrawing = { name, drawn, clock: drawingClock() };
    // A drawing started (OpenSpec `show-a-models-own-app`, design
    // Decision 6): one notification with the request that started it.
    markMachineChanged();
    drawFrame(drawn.advance(0));
    return true;
  };

  /** ONE POSE per rendered frame while a drawing runs (design §3),
   * advanced on the wall seconds the loop already knows. The machine is
   * not called at all. The drawing's clock starts at the first frame
   * drawn here (OpenSpec `draw-a-press-from-its-first-frame`, design
   * D3): that frame stands at the origin whatever wall time it carries,
   * the declared duration is counted from it, and every later frame
   * advances by its own wall delta. */
  const drawingFrame = (elapsedWallSeconds: number) => {
    const running = clockedDrawing;
    if (running === null) return;
    const frame = running.drawn.advance(
      running.clock.frame(elapsedWallSeconds));
    drawFrame(frame);
    if (frame.done) {
      clockedDrawing = null;
      drawnBank = null;
      // The drawing's last frame ends it (OpenSpec
      // `show-a-models-own-app`, design Decision 6).
      markMachineChanged();
      if (running.name !== null) clockedChrome?.indicate(running.name, false);
    }
  };

  /** ONE request per rendered frame while the transport plays (design
   * §5). Every event inside the frame is located exactly and in order --
   * a long frame is simply a long request -- and the advance is CAPPED,
   * so a stall loses wall time rather than firing a burst.
   *
   * A refusal PAUSES and reports, mirroring the run's own rule: a
   * refused request repeated sixty times a second is a page nobody can
   * read. */
  const clockFrame = (elapsedWallSeconds: number) => {
    const started = machine;
    if (started === undefined || !clockPlaying) return;
    // A playing clock and a running drawing are two authorities over one
    // pose. Starting a drawing stops the transport, so this is the
    // belt-and-braces half of that rule rather than its whole.
    landDrawing();
    // The clock the document DECLARES: every bank holds `time`, and only
    // a declared one is advanced by the transport.
    const clock = loadedMachine?.clock ?? null;
    if (clock === null) return;
    const by = clockAdvance(elapsedWallSeconds, speed);
    if (by === 0) return;
    const report = clockedRequest(clock, { by });
    if (report !== null && report.status === 'refused') {
      clockPlaying = false;
      clockRefusal = report.message;
      // The refusal belongs ACROSS the transport, not on a driver
      // control: no gesture of a maker's made it.
      delete clockedOutcomes[clock];
      rebuildClockedChrome();
    }
  };

  /** Start or stop the clock, from the panel or from the handle: one
   * door, identical semantics. */
  const setClockPlaying = (playing: boolean) => {
    const started = machine;
    if (started === undefined || (loadedMachine?.clock ?? null) === null) {
      throw new Error(
        'setClockPlaying() asks this document to run a clock it does not '
        + 'declare. A machine runs a clock only where its root declares an '
        + 'elapsed time base; this one banks its drivers and its states and '
        + 'stands until a request moves one.');
    }
    // The transport advances in the frame loop (`clockFrame`), so on
    // demand a playing clock would never move (OpenSpec
    // `on-demand-clocked`, design D4). Stopping it is always accepted.
    if (playing) {
      assertFrameLoop(resolved.renderMode, 'setClockPlaying(true)',
        `Advance the clock with machine().move('${started.clock()}', `
        + '{ by: seconds }).');
    }
    endPress();
    if (playing) clockRefusal = null;
    clockPlaying = playing;
    rebuildClockedChrome();
  };

  // -------------------------------------------------------------------
  // A DRAGGED clocked slider is FOLLOWED (OpenSpec
  // `follow-the-slider-as-it-is-dragged`).

  /** The window's listeners for the press's pointer: its movement, its
   * release wherever it is let go, and its cancellation, in the capture
   * phase. Added when a press begins and removed when it ends or is
   * dropped, so that nothing stands on the window while no slider is held
   * (design Decision 5, and "Corrected in review"). */
  const onPressMove = (event: PointerEvent): void => {
    if (press !== null && press.held && event.pointerId === press.pointerId) {
      press.moved = true;
    }
  };
  const onPressEnd = (event: PointerEvent): void => {
    if (press !== null && press.held && event.pointerId === press.pointerId) {
      releasePress();
    }
  };
  const addPressListeners = (): void => {
    window.addEventListener('pointermove', onPressMove, true);
    window.addEventListener('pointerup', onPressEnd, true);
    window.addEventListener('pointercancel', onPressEnd, true);
  };
  const removePressListeners = (): void => {
    window.removeEventListener('pointermove', onPressMove, true);
    window.removeEventListener('pointerup', onPressEnd, true);
    window.removeEventListener('pointercancel', onPressEnd, true);
  };

  /** A press begins on `slider` (design Decision 1). The bank is read
   * once: the input's banked value, from which the drag's travel is
   * reported, and whether the input stands outside the slider's range as
   * the model shows it (the drawing's bank while one runs, Decision 7). */
  const beginPress = (id: string, slider: HTMLInputElement,
                      pointerId: number): void => {
    const started = machine;
    const driver = loadedMachine?.drivers[id];
    if (started === undefined || driver === undefined) return;
    const bank = started.state();
    const shown = drawnBank ?? bank;
    press = {
      id, slider, pointerId, held: true, moved: false, positions: 0,
      pending: null, asked: null, start: bank[id], scale: driver.scale ?? 1,
      pinned: clockedInputControl(id, driver, shown[id]).pinned,
      drawing: null, report: null, machine: started,
    };
    clockedChrome?.hold(id);
    addPressListeners();
  };

  /** ASK a followed position: ONE request, posed through the hook's
   * third mode and not drawn, the panel written in place (design
   * Decisions 2, 3, 4). A running drawing that is not the press's own is
   * landed first, as every gesture lands one (ADR-064). The row reports
   * the drag as a whole: the travel admitted since the press, with the
   * latest request's stops, or its refusal; a refusal that follows a
   * refusal of the same press leaves the report as it stands (design
   * Decision 4; evidence.md, "Departures"). */
  const askPosition = (pressed: SliderPress, position: number): void =>
    machineOperation(() => askPositionNow(pressed, position));
  const askPositionNow = (pressed: SliderPress, position: number): void => {
    const started = machine;
    if (started === undefined || started !== pressed.machine) return;
    landDrawing();
    const unit = loadedMachine?.drivers[pressed.id]?.unit ?? null;
    let report: ClockedOutcome;
    followed = null;
    try {
      let answered: ClockedRequest;
      following = true;
      try {
        answered = started.move(pressed.id, { to: position });
      } finally {
        following = false;
      }
      const bank = followed === null ? started.state()
        : (followed as { bank: Record<string, number> }).bank;
      report = {
        status: 'completed',
        admitted: (bank[pressed.id] - pressed.start) * pressed.scale,
        unit,
        message: null,
        stops: answered.stops,
      };
    } catch (error) {
      report = {
        status: 'refused',
        admitted: null,
        unit,
        message: error instanceof Error ? error.message : String(error),
        stops: [],
      };
    }
    pressed.asked = position;
    const repeated = report.status === 'refused' && pressed.report !== null
      && pressed.report.status === 'refused';
    if (!repeated) {
      pressed.report = report;
      clockedOutcomes[pressed.id] = report;
      clockedChrome?.report(pressed.id, report);
    }
    const posedNow = followed as { bank: Record<string, number>;
                                   moved: string[] } | null;
    followed = null;
    if (posedNow !== null && posedNow.moved.length > 0
        && loadedMachine !== null && clockedChrome !== undefined) {
      clockedChrome.follow(clockedFollowing(loadedMachine, posedNow.bank,
                                            posedNow.moved));
    }
  };

  /** END the press, if one lasts (design Decision 5): its own drawn jump
   * landed, its last position asked unless it was asked already, the
   * hold cleared and the thumb written once where the machine stands as
   * the model shows it, pinned at an end where that is outside the
   * range. Every door that would move or repose the machine or replace
   * the panel calls this before it acts. */
  const endPress = (): void => {
    const ended = press;
    if (ended === null) return;
    press = null;
    removePressListeners();
    if (machine === ended.machine) {
      if (ended.drawing !== null && clockedDrawing === ended.drawing) {
        landDrawing();
      }
      if (ended.pending !== null && ended.pending !== ended.asked) {
        askPosition(ended, ended.pending);
      }
    }
    clockedChrome?.hold(null);
    if (loadedMachine !== null && machine !== undefined
        && clockedChrome !== undefined) {
      clockedChrome.follow(clockedFollowing(
        loadedMachine, drawnBank ?? machine.state(), [ended.id]));
    }
  };

  /** DROP the press with nothing asked: its machine is replaced, or the
   * viewer disposed (design Decision 5). */
  const dropPress = (): void => {
    if (press === null) return;
    press = null;
    released = null;
    removePressListeners();
    clockedChrome?.hold(null);
  };

  /** The press's pointer is let go, cancelled or loses its capture: its
   * own `change` is ignored until the next frame, and the press ends --
   * unless its own drawn jump is still being drawn, which goes on, the
   * frame it lands in then ending the press (design Decision 5). */
  const releasePress = (): void => {
    const ended = press;
    if (ended === null) return;
    ended.held = false;
    released = ended.slider;
    removePressListeners();
    if (ended.drawing !== null && clockedDrawing === ended.drawing) return;
    endPress();
  };

  /** The press's step in the frame loop, after the drawing's frame
   * (design Decisions 3 and 6): the release's marker is cleared; while
   * the press's own drawn jump runs nothing is asked; then, if a position
   * is pending and differs from the last one asked, ONE request for it.
   * A released press whose jump has landed ends here. */
  const pressFrame = (): void => {
    released = null;
    const current = press;
    if (current === null) return;
    if (current.drawing !== null) {
      if (clockedDrawing === current.drawing) return;
      current.drawing = null;
    }
    if (!current.held) {
      endPress();
      return;
    }
    const position = current.pending;
    if (position === null) return;
    current.pending = null;
    if (position !== current.asked) askPosition(current, position);
  };

  function rebuildClockedChrome(preserveScroll = true): void {
    // Nothing replaces the panel while a press lasts: the press ends first
    // (`follow-the-slider-as-it-is-dragged`, design Decision 2), so that a
    // door added later cannot replace a held slider.
    endPress();
    // A clocked gesture rebuilds the panel to carry the request's outcome.
    // The panel is its own scrollport, so replacing it without carrying this
    // position throws the maker back to the first handle after every slider,
    // nudge or typed value. A deliberate focus change starts its new layer at
    // the top; every other rebuild keeps the place the maker was operating.
    const scrollTop = preserveScroll
      ? clockedChrome?.element.scrollTop ?? 0
      : 0;
    clockedChrome?.remove();
    clockedChrome = undefined;
    // A model's own app stands in the panel's place (OpenSpec
    // `show-a-models-own-app`, design Decision 5).
    if (showsApp()) {
      placeFullscreenControl();
      return;
    }
    if (machine === undefined || loadedMachine === null) {
      // The clocked panel never contributes to full-screen placement --
      // it lives in the side rail, not a bottom bar (design D2) -- but a
      // rebuild is still the moment to re-assert wherever the button
      // currently belongs.
      placeFullscreenControl();
      return;
    }
    // The same switch as the posed chrome's, gating the PIXELS only: a
    // host that suppresses them keeps the whole machine API.
    if (!showsRunControls(resolved.driverControls, true)) {
      placeFullscreenControl();
      return;
    }
    const layer = clockedControlLayer({
      machine: loadedMachine,
      // What the panel reads is what the model is SHOWING: while a
      // drawing runs that is the drawing's own bank, not the machine's,
      // which stands at the transition's end from the press (design §9).
      values: drawnBank ?? machine.state(),
      focus: assemblyNavigation.root(),
      rootLabel: tree?.name ?? 'root',
      unscoped: documentExported !== null,
      nudge: clockedNudge,
      outcomes: clockedOutcomes,
      clockPlaying,
      clockStep,
      speed,
      clockRefusal,
      clockWidth,
    });
    // The readout widens once and never narrows, so the digits stand
    // still as the clock grows.
    clockWidth = Math.max(clockWidth, layer.transport?.elapsed.length ?? 0);
    // The machine this panel was built for: a slider of it asks nothing
    // once a republish has replaced the machine, until the panel is
    // rebuilt (`follow-the-slider-as-it-is-dragged`, design Decision 5).
    const builtFor = machine;
    clockedChrome = buildClockedChrome(container, layer, {
      // EVERY request a maker's gesture makes on an input is DRAWN
      // (OpenSpec `draw-every-request`): the number field's commit, the
      // slider's, and the nudge pair. A handle declares no duration, so
      // the viewer takes one from the DOCUMENT where the document states
      // one -- the tempo of a declared instruction stating a travel on
      // this same input -- and states its own where it does not
      // (`draw-at-the-declared-tempo`). How long cannot be decided here:
      // it scales with the travel the machine admits, which is not known
      // until the request is made, so `clockedRequest` decides it.
      move(id: string, to: number) {
        clockedRequest(id, { to }, true);
      },
      nudge(id: string, amount: number) {
        clockedRequest(id, { by: amount }, true);
      },
      setNudge(id: string, amount: number) {
        clockedNudge[id] = amount;
      },
      trigger(name: string) {
        // A refusal is REPORTED at the button, not thrown at the page:
        // `clockedPlay` has already written it into the outcome table
        // and rebuilt the panel.
        try {
          clockedPlay(name);
        } catch (error) {
          void error;
        }
      },
      reset() {
        machineOperation(() => {
          endPress();
          landDrawing();
          machine?.reset();
          tree?.update(scope());
          clockedOutcomes = {};
          // A machine that reset itself WHILE RUNNING would be a machine
          // nobody could read, so reset stops the transport too.
          clockPlaying = false;
          clockRefusal = null;
          rebuildClockedChrome();
          drawPicture();
        });
      },
      play() {
        setClockPlaying(!clockPlaying);
      },
      step() {
        machineOperation(() => {
          endPress();
          const clock = loadedMachine?.clock ?? null;
          if (machine === undefined || clock === null) return;
          // A STEP is ONE request of a stated number of seconds, made
          // whether or not the transport is playing.
          const report = clockedRequest(clock, { by: clockStep });
          clockRefusal = report !== null && report.status === 'refused'
            ? report.message : null;
          if (clockRefusal !== null) {
            clockPlaying = false;
            delete clockedOutcomes[clock];
          }
          rebuildClockedChrome();
          drawPicture();
        });
      },
      setStep(amount: number) {
        endPress();
        clockStep = clockStepAmount(amount, clockStep);
        rebuildClockedChrome();
      },
      setSpeed,
      focus: focusOn,
      // A press begins with the primary button or contact on a slider of
      // this panel while no clock's transport plays; a second pointer on
      // a held slider is ignored; a press on another slider ends the
      // first (design Decisions 1 and 5).
      pressSlider(id: string, slider: HTMLInputElement, event: PointerEvent) {
        if (machine !== builtFor || machine === undefined) return;
        if (event.button !== 0) return;
        if (press !== null && press.held && press.slider === slider
            && event.pointerId !== press.pointerId) return;
        if (clockPlaying && (loadedMachine?.clock ?? null) !== null) return;
        endPress();
        beginPress(id, slider, event.pointerId);
      },
      // A position of the press: DRAWN, as one request in this task, when
      // it is the press's first and either its pointer has not moved since
      // the press (a press on the track) or the input stood outside the
      // range (a pinned thumb); FOLLOWED otherwise, asked in the next
      // frame. An `input` outside a press asks nothing, as before.
      slide(id: string, slider: HTMLInputElement) {
        const current = press;
        if (current === null || !current.held || current.slider !== slider) return;
        const position = slider.valueAsNumber;
        if (!Number.isFinite(position)) return;
        const first = current.positions === 0;
        current.positions += 1;
        if (first && (!current.moved || current.pinned)) {
          current.asked = position;
          current.report = clockedRequest(id, { to: position }, true, true);
          current.drawing = clockedDrawing;
          return;
        }
        current.pending = position;
      },
      // A slider's `change` is ignored while its press lasts and in the
      // task of its release; every other is one drawn request, as before.
      commitSlider(id: string, slider: HTMLInputElement) {
        if (machine !== builtFor) return;
        if (press !== null && press.slider === slider) return;
        if (released === slider) return;
        clockedRequest(id, { to: Number(slider.value) }, true);
      },
      loseSlider(_id: string, slider: HTMLInputElement, event: PointerEvent) {
        if (press !== null && press.held && press.slider === slider
            && event.pointerId === press.pointerId) releasePress();
      },
      // A key on the held slider ends its press; a key also clears the
      // release's marker, so the key's own `change` is a request.
      keySlider(_id: string, slider: HTMLInputElement) {
        if (released === slider) released = null;
        if (press !== null && press.slider === slider) endPress();
      },
    });
    clockedChrome.element.scrollTop = scrollTop;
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
    });
    shownApp = next;
    await next.ready;
  };

  const replaceTree = async (view: ViewerView | null) => {
    const { document, table, program, machine: loaded,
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
          // A reload is a door (`follow-the-slider-as-it-is-dragged`,
          // design Decision 5): a press goes on while the document loads,
          // and ends here, its last position asked of the machine the
          // maker dragged, before that machine is replaced.
          endPress();
          hadMachine = machine !== undefined;
          startMachine(loaded);
          await startRuntime(document, program);
          if (disposed) { runtime?.dispose(); runtime = undefined; }
          else next.update(scope());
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

  // A clocked machine is accepted on demand (OpenSpec `on-demand-clocked`,
  // design D1): its requests pose and draw through the machine's own
  // hook, with no frame between.
  function assertCaptureDocument(document: Manifest): void {
    assertOnDemandDocument(resolved.renderMode, document);
  }

  const refreshControls = (document: Manifest) => {
    endPress();
    controlElements.forEach((element) => element.remove());
    controlElements = [];
    slider = undefined;
    const plan = controlPlan(resolved.animation, tree!.animated);
    playing = tree!.animated && !plan.hostDriven && resolved.autoplay;
    // A document of the one form carries no animation block: nothing in
    // it reads `$t`, and the timeline keeps the block it starts with.
    animation = document.animation ?? { fps: 30, frames: 360 };
    cycleSeconds = cycleSecondsFor(animation, speed);
    speedControl = undefined;
    readout = undefined;
    animationBarElement = undefined;
    // No bar while a model's own app is shown; `$t` still plays as the
    // options say (OpenSpec `show-a-models-own-app`, design Decision 5).
    if (plan.bar && !showsApp()) {
      const built = buildControls(
        container,
        animation,
        speed,
        plan,
        () => playing,
        (nextPlaying) => { playing = nextPlaying; },
        setTime,
        setSpeed,
      );
      slider = built.slider;
      speedControl = built.speedControl;
      readout = built.readout;
      controlElements = built.elements;
      slider.value = String(timelinePosition(time, animation.frames));
      if (readout && animation.loop !== undefined) {
        readout.textContent = formatMachineTime(time * animation.loop, animation.loop);
      }
      // Only the inline, STYLED bar is a "permanent" control surface
      // (design D2): a toggled bar starts hidden, and a control inside it
      // would not be.
      if (plan.styled) {
        animationBarElement = built.bar;
      }
    }
    // After the store and the navigation have reconciled, so the chrome
    // reflects the values that survived the republish and a focus the
    // update may have reset (design D10).
    rebuildDriverChrome();
    rebuildRunChrome();
    rebuildClockedChrome();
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
    endPress();
    applyFrame(null);
    rebuildDriverChrome();
    rebuildRunChrome();
    rebuildClockedChrome(false);
    drawPicture();
    // Whether a host called setRoot or the maker clicked the
    // breadcrumb, this is the one place that moved -- so this is the
    // one place that notifies. `setRoot` throws from `requirePath`
    // above for an unknown path, before any of this runs.
    notifyAssemblyChange();
  };

  const nativeValues = (): Record<string, number> => {
    const values: Record<string, number> = {};
    for (const id of Object.keys(drivers.drivers())) {
      values[id] = drivers.driver(id);
    }
    return values;
  };

  function rebuildDriverChrome(): void {
    driverChrome?.remove();
    driverChrome = undefined;
    // A model's own app stands in the panel's place (OpenSpec
    // `show-a-models-own-app`, design Decision 5).
    if (showsApp()) return;
    const table = drivers.drivers();
    // A document carrying a program has NO on-screen control in this
    // change (design §11): its inputs are moved by commands, not by a
    // slider over a driver value the bank no longer poses from. The
    // chrome is `drive-the-run-on-screen`.
    if (loadedProgram !== null) {
      return;
    }
    // Nor does a document carrying a CLOCKED machine: its declared
    // inputs are moved by REQUESTS over the machine's bank and their
    // chrome is `clockedControls.ts`. A posed panel beside it would
    // offer a second control over the same input that writes the driver
    // straight past the machine, and -- both being anchored at the
    // container's corner -- would stand behind the clocked one.
    if (loadedMachine !== null) {
      return;
    }
    if (!showsDriverChrome(resolved.driverControls,
                           Object.keys(table).length > 0)) {
      return;
    }
    driverChrome = buildDriverChrome(container, controlLayer({
      drivers: table,
      instructions: drivers.instructions(),
      values: nativeValues(),
      focus: assemblyNavigation.root(),
      rootLabel: tree?.name ?? 'root',
      // A one-layer document lists every input by its whole id and offers
      // no descent its tree cannot take (OpenSpec `export-one-layer`,
      // design Decision 5).
      unscoped: documentExported !== null,
    }), {
      setDriver(id: string, value: number) {
        // Marked so the change we hear back does not write over the
        // input the maker is still dragging.
        drivingFromChrome = true;
        try {
          driveTo(id, value);
        } finally {
          drivingFromChrome = false;
        }
      },
      trigger: (name: string) => drivers.trigger(name),
      focus: focusOn,
    });
  }

  /** What the running chrome is looking at right now: the loaded
   * program's tables, the committed bank, the focused layer, the
   * maker's own request settings, and where each control's last request
   * got to. */
  const runLayerInput = (): RunControlsInput => ({
    program: loadedProgram,
    values: runtime === undefined ? { ...(loadedProgram?.initial ?? {}) }
      : runtime.bank(),
    focus: assemblyNavigation.root(),
    rootLabel: tree?.name ?? 'root',
    unscoped: documentExported !== null,
    nudge: nudgeSettings,
    jog: jogSettings,
    outcomes,
    transport: {
      running: runtime?.running() ?? false,
      speed,
      elapsedSeconds: runtime?.elapsedSeconds() ?? 0,
      tick: runtime?.tick() ?? 0,
      refusal,
      elapsedWidth,
    },
  });

  function rebuildRunChrome(): void {
    runChrome?.remove();
    runChrome = undefined;
    runTransportElement = undefined;
    // A model's own app stands in the panel's place (OpenSpec
    // `show-a-models-own-app`, design Decision 5).
    if (showsApp()) {
      placeFullscreenControl();
      return;
    }
    const started = runtime;
    if (loadedProgram === null || started === undefined) {
      placeFullscreenControl();
      return;
    }
    // The same switch as the posed chrome's, gating the pixels only: a
    // host that suppresses them keeps the whole run API.
    if (!showsRunControls(resolved.driverControls, true)) {
      placeFullscreenControl();
      return;
    }
    const unit = (id: string): string | null =>
      (loadedProgram as LoadedProgram).drivers[id]?.unit ?? null;
    runChrome = buildRunChrome(container, runControlLayer(runLayerInput()), {
      nudge(id: string, amount: number, seconds: number) {
        void request(id, unit(id),
                     () => started.move(id, { by: amount, duration: seconds }));
      },
      jogStart(id: string, rate: number) {
        void request(id, unit(id), () => started.rate(id, rate));
      },
      jogStop(id: string) {
        // The release itself reports nothing: the outcome a maker reads
        // is the one the RATE command retires with, under the handle
        // the press created.
        started.rate(id, 0).catch(() => undefined);
      },
      trigger(name: string) {
        void request(name, null, () => started.trigger(name));
      },
      setNudge(id: string, plan: NudgePlan) {
        // Configures the next request; nothing moves (design D3).
        nudgeSettings[id] = plan;
      },
      setJog(id: string, plan: JogPlan) {
        jogSettings[id] = plan;
      },
      play() {
        if (started.running()) {
          started.pause();
        } else {
          started.start();
        }
        refreshTransport();
      },
      step() {
        // Exactly one tick, whether or not the run is started, which is
        // what makes a jump or a stop inspectable.
        started.step(1).catch(() => undefined).then(refreshTransport);
      },
      reset() {
        // The initial snapshot: the rest bank, tick zero, no commands.
        // The readouts follow, because they follow committed state.
        outcomes = {};
        pending = {};
        elapsedWidth = 0;
        started.reset().catch(() => undefined).then(() => {
          runChrome?.clearOutcomes();
          refreshTransport();
        });
      },
      setSpeed,
      focus: focusOn,
    });
    runTransportElement = runChrome.transportElement;
    runChrome.notice(republishNotice);
    refreshTransport();
    placeFullscreenControl();
  }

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
  try { await mountRetained(() => replaceTree(resolved.view)); }
  catch (error) {
    renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
    runtime?.dispose();
    drivers.dispose();
    partSurface.dispose();
    fullscreen.dispose();
    controls.dispose();
    releaseSurroundings();
    renderer.dispose();
    throw error;
  }

  // The public channel, subscribed once per mount: a ramp moving a
  // driver reaches its slider exactly the way it reaches a host's
  // listener, with no private path into the store (design D7).
  const unsubscribeDrivers = drivers.onDriverChange((id, value) => {
    driverChrome?.apply(id, value, drivingFromChrome);
  });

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

  // Whether something moves (design Decision 5): while it does, every
  // frame is drawn as before, the frame it stops in included.
  const moving = (): boolean => playing || drivers.ramping() || clockPlaying
    || clockedDrawing !== null || (runtime?.running() ?? false)
    || partSurface.engaged();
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
    // Ramps advance on wall-clock elapsed time, in the same loop: their
    // endpoints and duration are exact, and only the sampling between
    // them varies with the frame rate (design D4 -- this is an
    // animation, and determinism stays with the Python simulation).
    const movedDrivers = drivers.tick();
    // At most ONE hover cast per animation frame, and none at all
    // while a gesture is engaged or for a document that declares no
    // control (design D5).
    partSurface.pollHover();
    if (runtime !== undefined) {
      // The render loop drives the CADENCE and the worker owns the
      // mechanics: one advance in flight, and a committed bank poses the
      // tree from the frame listener above (design D2).
      runtime.frame(elapsed);
      if (wasMoving || moving() || changed()) drawPicture();
      return;
    }
    // The CLOCK's own cadence, in the same loop and for the same reason
    // (OpenSpec `run-the-clock`, design §5): ONE request per rendered
    // frame, for the wall seconds since the last one times the speed.
    // It poses through the machine's own hook, so nothing here renders
    // twice; and `$t` keeps advancing beside it, because the timeline
    // and the transport advance different values and neither moves the
    // other's.
    //
    // The three are ONE operation of the machine's (OpenSpec
    // `show-a-models-own-app`, design Decision 6): a frame that advanced
    // the clock, ended a drawing or followed a slider notifies once, at
    // its end.
    machineOperation(() => {
      clockFrame(elapsed);
      // And the DRAWING of a pressed instruction, in the same loop and on
      // the same wall seconds (OpenSpec `play-the-instruction`, design
      // §3). What this costs is a POSE of the ids the frame moved: the
      // machine was solved once, at the press, and is not called here.
      drawingFrame(elapsed);
      // And a DRAGGED slider's latest position, ONE request a frame, after
      // the drawing's frame so that a drawn jump landing in this frame is
      // followed in it (OpenSpec `follow-the-slider-as-it-is-dragged`,
      // design Decisions 3 and 6). It poses without drawing; the draw
      // below shows it.
      pressFrame();
    });
    if (playing) {
      setTime(advance(time, elapsed, cycleSeconds));
    }
    // An update whose change set names nothing writes nothing, for every
    // kind of document, and is skipped (design Decision 4).
    if (playing || movedDrivers.size > 0) {
      tree?.update(scope(), { time: playing, drivers: movedDrivers });
    }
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
      renderer.setAnimationLoop(null);
      renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
      if (continuous) {
        document.removeEventListener('visibilitychange', onVisibilityChange);
      }
      clockedDrawing = null;
      drawnBank = null;
      dropPress();
      observer.disconnect();
      controls.dispose();
      unsubscribeDrivers();
      // Releases every subscription; disposal itself notifies nobody
      // (design D5, mirroring drivers.dispose()).
      assemblyChanges.dispose();
      driverChrome?.remove();
      driverChrome = undefined;
      runChrome?.remove();
      runChrome = undefined;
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
      // Nothing will advance the ramps again, so their promises settle
      // here rather than never.
      drivers.dispose();
      runtime?.dispose();
      runtime = undefined;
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
      const { document, table, program, machine: incomingMachine, controls: declared,
              settlement } = await loadDocument(sourceUrl);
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
        // From version 14 on the payload, not the number, says the kind
        // (OpenSpec `read-a-conditional`, design Decision 1).
        const byPayload = document.version >= 14;
        const candidateScope = (): EvalScope => {
          if (byPayload && incomingMachine !== null) {
            return clockedScope(keepMachine ? drawnBank ?? machine!.state()
              : incomingMachine.initial, time, table);
          }
          if (!byPayload && machine !== undefined) {
            return clockedScope(drawnBank ?? machine.state(), time, table);
          }
          if (program !== null) {
            const keep = runtime !== undefined && loadedProgram?.identity === program.identity;
            return poseScope(keep ? bank : program.initial, program.clock,
              keep ? elapsedSeconds : 0, table);
          }
          const current = drivers.drivers();
          const values = Object.fromEntries(Object.entries(document.drivers ?? {}).map(
            ([id, declaration]) => [id, id in current ? drivers.driver(id) : declaration.default]));
          return clockedScope(values, time, table);
        };
        await tree?.reconcile(document.root, baseUrl, null, table, candidateScope, () => {
          partSurface.clear();
          presentation.forget();
        }, layerScope(document.layers));
        if (disposed) return;
        drivers.reconcile(document.drivers ?? {}, document.instructions ?? {});
        bindingsTable = table;
        const hadMachine = machine !== undefined;
        if (byPayload) {
          if (keepMachine) loadedMachine = incomingMachine;
          else startMachine(incomingMachine);
        }
        await startRuntime(document, program, true);
        if (disposed) { runtime?.dispose(); runtime = undefined; return; }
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
    setTime,
    speed: () => speed,
    setSpeed,
    drivers: () => drivers.drivers(),
    driver: (id: string) => drivers.driver(id),
    setDriver(id: string, value: number) {
      driveTo(id, value);
    },
    onDriverChange: (listener: DriverListener) =>
      drivers.onDriverChange(listener),
    instructions: () => drivers.instructions(),
    trigger: (name: string) => {
      // A version 8 document is posed from the MACHINE'S BANK, so the
      // driver-table ramp this verb starts would move nothing anybody
      // could see. It was a silent no-op before an instruction had a
      // meaning under a clocked root; now that it has one, it is a trap
      // -- one handle, one word, two meanings, and the wrong one doing
      // nothing at all (OpenSpec `play-the-instruction`, design §11).
      if (machine !== undefined) {
        throw new Error(
          `trigger('${name}') ramps this document's DRIVER TABLE, and a `
          + 'document carrying a clocked machine is posed from the '
          + "machine's BANK: the ramp would move nothing you could see. "
          + `Play it on the machine instead -- machine().trigger('${name}')`
          + ' -- which makes the one request the instruction states and '
          + 'draws it over the declared duration.');
      }
      return drivers.trigger(name);
    },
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
      const { signal: _signal, run: _run, ...requests } = started;
      return {
        ...requests,
        // Every READOUT follows the COMMITTED bank, whoever moved it: a
        // host driving the handle directly must not leave the panel --
        // the states, the drivers and the clock's own seconds -- showing
        // an instant the machine has left. The panel is pure data
        // rendered whole, so this is the same rebuild a gesture makes.
        // Every one of these LANDS a running drawing first (OpenSpec
        // `play-the-instruction`, design §8): a drawing is the only
        // authority over the pose while it runs, and the transition it
        // draws has already happened, so landing it loses nothing and
        // every gesture acts on a bank the maker can read.
        // Each verb is one operation of the machine's, notified once at
        // its end (OpenSpec `show-a-models-own-app`, design Decision 6).
        move: (input, request) => machineOperation(() => {
          endPress();
          landDrawing();
          const answered = started.move(input, request);
          rebuildClockedChrome();
          return answered;
        }),
        // PLAYING an instruction, from the handle exactly as from the
        // button: one request, made once, and its transition drawn over
        // the declared duration. Refused on demand BEFORE the request
        // (OpenSpec `on-demand-clocked`, design D4): the drawing is
        // advanced by the frame loop, so without one the transition's
        // origin would stand on screen while the bank stood at its end.
        trigger: (name: string) => {
          assertFrameLoop(resolved.renderMode, `machine().trigger('${name}')`,
            'Pose the transition bank by bank with machine().restore(), '
            + "or mount with renderMode 'continuous'.");
          return clockedPlay(name);
        },
        restore: (state) => machineOperation(() => {
          endPress();
          landDrawing();
          started.restore(state);
          rebuildClockedChrome();
        }),
        // A machine that reset itself while running would be a machine
        // nobody could read, so a reset stops the transport -- from the
        // panel and from the handle alike.
        reset: () => machineOperation(() => {
          endPress();
          landDrawing();
          started.reset();
          clockPlaying = false;
          clockRefusal = null;
          rebuildClockedChrome();
        }),
        clockPlaying: () => clockPlaying,
        setClockPlaying,
        // Whether a drawn transition runs now (design Decision 6).
        drawing: () => clockedDrawing !== null,
      };
    },
    run(): RunHandle | null {
      const started = runtime;
      const program = loadedProgram;
      if (started === undefined || program === null) return null;
      return {
        identity: () => started.identity(),
        dt: () => resolved.run.dt,
        tick: () => started.tick(),
        elapsed: () => started.elapsedSeconds(),
        state: () => started.bank(),
        coordinates: () => started.coordinates(),
        start: () => started.start(),
        pause: () => started.pause(),
        running: () => started.running(),
        step: (ticks = 1) => started.step(ticks),
        move: (input, request) => started.move(input, request),
        rate: (input, rate) => started.rate(input, rate),
        trigger: (name) => started.trigger(name),
        cancel: (input) => started.cancel(input),
        reset: () => started.reset().then(() => undefined),
        snapshot: () => started.snapshot(),
        restore: (state) => started.restore(state).then(() => undefined),
        onCommit: (listener) => started.onFrame(listener),
        onOutcome: (listener) => started.onOutcome(listener),
        runsInWorker: started.runsInWorker,
      };
    },
  };
  // The model's own app, started with the handle and awaited: the host
  // receives a handle on a page that shows the app or names why not, and
  // an app's failure never rejects the mount (`show-a-models-own-app`,
  // design Decision 2).
  appHandle = handle;
  await startWantedApp();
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
    const plan = turnId === null ? DEFAULT_NUDGE : host.nudge(turnId);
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
  const bounds = new THREE.Box3();
  root.updateWorldMatrix(true, true);
  const visit = (object: THREE.Object3D) => {
    if (!object.visible) {
      return;
    }
    if (object instanceof THREE.Mesh) {
      if (object.geometry.boundingBox === null) {
        object.geometry.computeBoundingBox();
      }
      if (object.geometry.boundingBox !== null) {
        bounds.union(object.geometry.boundingBox.clone().applyMatrix4(object.matrixWorld));
      }
    }
    object.children.forEach(visit);
  };
  visit(root);
  return bounds;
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
// whose document carries a `states` table and a compiled `clocked`
// machine instead of a `program`). Version 9 adds running PLAY; version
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
  /** The compiled program a version 5 document carries, or `null` for
   * every version 1 to 4 document -- so a host asks one question and
   * gets a truthful answer. */
  program: LoadedProgram | null;
  /** The compiled CLOCKED machine a version 8 document carries, or
   * `null` for every other document. A document publishes one or the
   * other, never both. */
  machine: LoadedMachine | null;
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

/** The first document version whose expressions may hold the language's
 * conditional `(C ? A : B)` (machinome `choose-by-a-condition`). */
const CONDITIONAL_DOCUMENT_VERSION = 15;

/** Whether `expression` holds a conditional: decided on the interned node
 * kind, never on the text, so a `?` that is not one is not counted. Only a
 * text holding `?` can hold one, and only such a text is parsed here; a
 * text that does not parse holds none, and is refused by name where it is
 * read. */
function holdsConditional(expression: string): boolean {
  if (!expression.includes('?')) return false;
  let root: NodeId;
  try {
    root = prepare(expression);
  } catch {
    return false;
  }
  const pending = [root];
  const seen = new Set<NodeId>();
  while (pending.length > 0) {
    const id = pending.pop()!;
    if (seen.has(id)) continue;
    seen.add(id);
    const node = structureOf(id);
    if (node.kind === 'ternary') return true;
    pending.push(...node.children);
  }
  return false;
}

/** Refuses a document declaring a version below 15 one of whose expressions
 * holds a conditional: an operation's, a flexible parameter's, a colour
 * condition's, a `bindings` entry's, and every text of its `program` and
 * its `clocked` machine. The version is the producer's statement of what a
 * reader needs; reading the form without it would make it mean nothing. */
function assertNoConditional(document: Manifest, sourceUrl: string): void {
  const refuse = (expression: string): never => {
    const shown = expression.length > 80 ? `${expression.slice(0, 80)}…` : expression;
    throw new Error(
      `${sourceUrl} declares document version ${document.version}, but its ` +
      `expression "${shown}" holds the conditional (C ? A : B), which a ` +
      `document declares from version ${CONDITIONAL_DOCUMENT_VERSION} on. ` +
      'The document is malformed: refusing it rather than reading what its ' +
      'version does not declare.',
    );
  };
  const check = (expression: unknown): void => {
    if (typeof expression === 'string' && holdsConditional(expression)) refuse(expression);
  };
  const everyText = (value: unknown): void => {
    if (typeof value === 'string') check(value);
    else if (Array.isArray(value)) value.forEach(everyText);
    else if (value !== null && typeof value === 'object') Object.values(value).forEach(everyText);
  };
  const visit = (node: ManifestNode | undefined): void => {
    if (node === null || typeof node !== 'object') return;
    // A choice's condition; a look object has none (OpenSpec
    // `draw-a-part-in-its-material`, design Decision 5).
    if (isChoice(node.color)) check(node.color.when);
    // An operation's expressions: a rotation's angle, or a list of them.
    for (const operation of Array.isArray(node.operations) ? node.operations : []) {
      everyText(operation[1]);
    }
    if (node.flexible) everyText(node.flexible.params);
    (Array.isArray(node.children) ? node.children : []).forEach(visit);
  };
  for (const entry of Array.isArray(document.bindings) ? document.bindings : []) {
    check(entry?.expression);
  }
  visit(document.root);
  everyText((document as RunDocument).program);
  everyText((document as ClockedDocument).clocked);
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
  if (!RENDERED_VERSIONS.includes(document.version)) {
    throw new Error(
      `${sourceUrl} declares document version ${document.version}, which ` +
      `this viewer does not render; it renders versions ` +
      `${RENDERED_VERSIONS.join(', ')}. The document is written to a ` +
      'schema this build cannot read: refusing it rather than rendering ' +
      'part of a machine it does not understand.',
    );
  }
  // A conditional where the document does not declare one (OpenSpec
  // `read-a-conditional`, design Decision 2), refused before anything is
  // read or rendered, as a colour choice below 14 is.
  if (document.version < CONDITIONAL_DOCUMENT_VERSION) {
    assertNoConditional(document, sourceUrl);
  }
  // The model's app record, read and checked with the document whatever
  // the mount presents (`show-a-models-own-app`, design Decisions 1 and
  // 3): a host that suppresses the chrome gets no app, and the same
  // refusal of a malformed record.
  assertApp(document, sourceUrl);

  // Built and validated FIRST (D7): a malformed table -- a bad shape, a
  // duplicate name, a forward-only violation, a name colliding with a
  // declared driver id, or an entry whose own expression this evaluation
  // cannot support -- is refused here, before any operation or `params`
  // expression is walked. `bindingTable` throws bare; nothing here
  // catches or rewords it.
  const table = bindingTable(document, sourceUrl);

  // The compiled program, loaded and validated by name (design §4)
  // before the tree's expressions are walked, so a program this engine
  // cannot execute is refused before a single pose is evaluated. A
  // document below version 5 carries none and loads exactly as it did.
  // A document DECLARING A RUNNING VERSION -- 5, or the 6 a self-read
  // law moves it to -- must carry one, whether or not the key is there:
  // that is the first thing design §4 refuses, and a version 6 document
  // with no `program` key must meet THAT sentence rather than be read
  // as a treeful document with nothing to run.
  // A document DECLARING VERSION 8 -- or carrying a `clocked` object at
  // any version -- is a CLOCKED machine, and it is loaded and refused
  // field by field here, on the surface a program is refused on. A
  // clocked root publishes no `program`, and `loadClocked` refuses a
  // document that carries both: version 8 is a property of the ROOT'S
  // DECLARATION and it dominates (OpenSpec `execute-the-commit`,
  // design §1).
  // Version 9 returns to the running-program branch for PLAY.
  // From version 17 every machine carries its block as `machine`, the
  // one form, and is loaded here whatever it declares.
  const clocked = Number(document.version) === 8
    || Number(document.version) >= ONE_FORM_VERSION
    || (document as ClockedDocument).clocked !== undefined;
  const machine = clocked
    ? loadClocked(document as ClockedDocument, sourceUrl, table) : null;
  const program = !clocked
    && ((document.version >= 5 && document.version < 14)
        || (document as RunDocument).program !== undefined)
    ? loadProgram(document as RunDocument, sourceUrl, table)
    : null;
  // The `controls` table, read and checked HERE (design D1): after the
  // program its entries reference, and before the tree walk, so a table
  // this viewer cannot resolve is refused before a single thing is
  // rendered -- the surface an undeclared driver id, an unreadable
  // bindings table and an inexecutable program already stand on. A
  // document with no key gets `[]` and reaches exactly the code it
  // reached before (D2).
  // A document of the one form publishes each control's coordinate with
  // its unit and domain, there being no program to read them from.
  const controls = readControls(
    document, sourceUrl,
    program === null && Number(document.version) >= ONE_FORM_VERSION
      ? controlCoordinates(document, sourceUrl) : program);

  const uncomputed = program === null
    ? EMPTY : uncomputedValues(program);

  // Under version 5 the identifiers an expression may name widen with
  // the program: its clock, its bank coordinates and the values it
  // publishes as computed. A jump plan's branch placeholders are legal
  // only INSIDE that plan's own expressions -- which `loadProgram` has
  // already checked -- and are deliberately not admitted here.
  const declared = new Set([
    ...Object.keys(document.drivers ?? {}),
    ...(program === null ? [] : program.declaredNames),
    // Under version 8 the identifiers an expression may name widen with
    // the MACHINE: its declared states and, under an elapsed base, its
    // clock. A bound's branch placeholders are legal only inside that
    // bound's own plan and are deliberately not admitted here.
    ...(machine === null ? [] : machine.declaredNames),
  ]);
  const missing = new Set<string>();
  const unreadable = new Set<string>();

  // A name a document's expressions read, closed over the table (D5): a
  // binding name resolves away to what it transitively reads -- $t, a
  // declared driver id, or (a dangling reference) itself, unchanged --
  // BEFORE it is judged against the declared drivers. That is what makes
  // a binding name never reported as an undeclared driver, and what
  // still catches a name that is genuinely neither.
  let inspect: ReturnType<typeof validationProfileInspector> | undefined;
  const note = (expression: string) => {
    inspect ??= validationProfileInspector(table.roots());
    const profileCall = inspect(prepare(expression));
    if (profileCall) {
      throw new Error(`${sourceUrl} uses profileOverlap outside a numeric Bound.`);
    }
    for (const name of table.closure(freeVariables(expression))) {
      if (name !== TIME_ID && !declared.has(name)) {
        missing.add(name);
      } else if (uncomputed.has(name)) {
        // A published computed value is not stored anywhere: one no edge
        // determines has no number to read, so a pose that reads it
        // would be posed from a number that was never produced.
        unreadable.add(name);
      }
    }
  };

  assertLayers(document, sourceUrl);
  const visit = (node: ManifestNode) => {
    // Read FIRST for this node (OpenSpec `draw-what-a-part-carries`,
    // design D6): a `markings` list this viewer cannot read is refused
    // before anything is rendered, on the surface the bindings table,
    // the program and the controls table already stand on. A node with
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

  // Entries the document never references are validated too (D7): an
  // entry naming an undeclared driver is a malformed table by the
  // producer's own rule, and checking it costs one closure lookup per
  // entry.
  //
  // One name more is legal HERE than in an operation: a jump plan's
  // BRANCH PLACEHOLDER (design §15 finding 2). A version 5 document
  // shares the subexpressions of its plans' skeletons into the same
  // table -- the acceptance document publishes `_b33 = (360.0 * _j0)`
  // and five more like it -- and a placeholder has a value only while
  // the plan that mints it is being integrated. This viewer never
  // evaluates the table forward: a binding resolves through the shared
  // DAG WHERE IT IS READ, so an entry nothing reads is never evaluated,
  // and `loadProgram` has already checked that each plan's own
  // expressions, closed over this table, name only that plan's
  // placeholders and that edge's sources. What stays refused is a
  // placeholder reached from an OPERATION, which no scope binds.
  const insidePlan = new Set([
    ...declared,
    ...(program === null ? [] : program.placeholders.keys()),
    ...(machine === null ? [] : machine.placeholders.keys()),
    // And one name more under a clocked root: the RESERVED OWN-NAME a
    // bound reads its own coordinate under, which is bound for the
    // length of one request exactly as a placeholder is bound inside
    // the plan that mints it (ADR-128 §7). A document's binding table
    // carries the subexpressions its BOUNDS share, so an entry reading
    // `_own` is an ordinary entry of a version 8 document -- the
    // acceptance fixture publishes two. What stays refused is `_own`
    // reached from an OPERATION, which no pose scope binds.
    ...(machine === null ? [] : [machine.own]),
  ]);
  (document.bindings ?? []).forEach((entry) => {
    for (const name of table.closure(freeVariables(entry.expression))) {
      if (name !== TIME_ID && !insidePlan.has(name)) missing.add(name);
      else if (uncomputed.has(name)) unreadable.add(name);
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

  if (unreadable.size > 0) {
    throw new Error(
      `${sourceUrl} has expressions reading the published computed ` +
      `value(s) ${[...unreadable].sort().join(', ')}, which no edge of its ` +
      'program determines. A computed value is not stored anywhere: one ' +
      'nothing computes has no number to read. Refusing the document ' +
      'rather than posing the model from a number that was never ' +
      'produced.',
    );
  }

  return { table, program, machine, controls };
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
  const { table, program, machine, controls, settlement } = assertRenderable(
    document, sourceUrl);
  return { document, table, program, machine, controls, settlement };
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
// The driver chrome's DOM (ADR-056 stage 3c). Everything below RENDERS a
// `ControlLayer` and calls back through the same driving API a host
// uses; it decides nothing itself, because there is no DOM test
// framework in this bench and an untestable decision is a decision
// nobody checks (design D1). Its proof is the live browser drive.

interface DriverChromeActions {
  setDriver(id: string, value: number): void;
  trigger(name: string): TriggerHandle;
  focus(path: AssemblyPath | null): void;
}

interface DriverChrome {
  /** A driver moved: update its readout, and its input unless the
   * maker's own hand is what moved it. */
  apply(id: string, value: number, fromChrome: boolean): void;
  remove(): void;
}

type ControlUpdate = (value: number, fromChrome: boolean) => void;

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

function buildDriverChrome(
  container: HTMLElement,
  layer: ControlLayer,
  actions: DriverChromeActions,
): DriverChrome {
  const panel = document.createElement('div');
  panel.className = 'driver-controls';
  panel.style.cssText = PANEL_STYLE;

  panel.append(buildBreadcrumb(layer.breadcrumb, layer.children,
                               actions.focus, 'driver'));

  if (layer.instructions.length > 0) {
    const row = document.createElement('div');
    row.className = 'driver-instructions';
    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;';
    layer.instructions.forEach((entry) => {
      row.append(buildInstructionButton(entry.name, entry.label, actions));
    });
    panel.append(row);
  }

  const updates = new Map<string, ControlUpdate>();
  layer.drivers.forEach((control) => {
    panel.append(buildDriverRow(control, actions, updates));
  });

  container.append(panel);

  return {
    apply(id: string, value: number, fromChrome: boolean) {
      updates.get(id)?.(value, fromChrome);
    },
    remove() {
      panel.remove();
    },
  };
}

// One breadcrumb, for either chrome: the posed one and the running one
// follow the SAME focused layer, so they navigate it through the same
// element rather than through two that could drift apart. `prefix`
// keeps the class names each chrome's own.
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

function buildInstructionButton(
  name: string,
  label: string,
  actions: DriverChromeActions,
): HTMLButtonElement {
  const button = document.createElement('button');
  button.className = 'driver-instruction';
  button.textContent = label;
  button.setAttribute('aria-label', `Run ${label}`);
  button.style.cssText = BUTTON_STYLE;
  // Which run this button is showing. A re-press is the ratified
  // last-wins replacement, so the older run's `done` -- which settles
  // when the new one takes its drivers over -- must not clear the busy
  // state the newer press owns. Nothing is debounced: the maker asked
  // twice and the machine obeys twice.
  let latest = 0;
  button.addEventListener('click', () => {
    const run = ++latest;
    button.setAttribute('aria-busy', 'true');
    button.style.cssText = BUTTON_STYLE + 'background:rgba(127,209,255,0.35);';
    actions.trigger(name).done.then(() => {
      if (run !== latest) {
        return;
      }
      button.removeAttribute('aria-busy');
      button.style.cssText = BUTTON_STYLE;
    });
  });
  return button;
}

function buildDriverRow(
  control: DriverControl,
  actions: DriverChromeActions,
  updates: Map<string, ControlUpdate>,
): HTMLElement {
  const row = document.createElement('div');
  row.className = 'driver-control';
  row.style.cssText = 'display:flex;align-items:center;gap:8px;';

  const name = document.createElement('span');
  name.textContent = control.label;
  name.style.cssText = 'min-width:5em;';

  const input = document.createElement('input');
  input.setAttribute('aria-label', control.unit === null
    ? control.label : `${control.label} (${control.unit})`);
  if (control.slider !== null) {
    input.type = 'range';
    input.min = String(control.slider.min);
    input.max = String(control.slider.max);
    // An integer driver stops on whole native units; a float one is
    // continuous, and 'any' is how that is spelled.
    input.step = control.slider.step === null
      ? 'any' : String(control.slider.step);
    input.value = String(control.slider.position);
    input.style.cssText = 'flex:1;margin:0;min-width:120px;';
  } else {
    // No declared range, so no bounds to travel between: a number field
    // is the honest control, rather than a slider spanning a guess.
    input.type = 'number';
    input.value = formatDisplay(control.display);
    input.style.cssText = 'width:8em;font:inherit;';
  }

  // A readout that holds still under a drag. The number and the unit
  // are separate elements so the alignment box is the NUMBER's: writing
  // them as one right-aligned string pins the unit and lets the digits
  // walk about underneath it. Tabular figures make every digit the same
  // width -- the panel's system font is otherwise proportional, so even
  // a constant digit count would shift -- and that is also what makes
  // the `ch` reservation exact, since `ch` is the width of `0`. Ten:
  // sign, four integer digits, point, four decimals. The passive form uses
  // a minimum; the temporary editor occupies the same stable box.
  const readout = document.createElement('span');
  readout.className = 'driver-readout';

  // A bounded driver keeps the old passive number beside its range input.
  // Activating that number temporarily opens an exact-entry text field. It
  // is deliberately not type=number: native spinner arrows are visual noise
  // here, and range remains a presentation bound only, so there are no
  // min/max attributes to copy to the editor.
  const exact = control.slider === null
    ? null : document.createElement('input');
  const figure = document.createElement('span');
  figure.className = 'driver-readout-value';
  figure.style.cssText = 'display:inline-block;min-width:10ch;text-align:right;'
    + 'font-variant-numeric:tabular-nums;';
  if (exact !== null) {
    figure.tabIndex = 0;
    figure.setAttribute('role', 'button');
    figure.setAttribute('aria-label', control.unit === null
      ? `Edit ${control.label} exact value`
      : `Edit ${control.label} exact value (${control.unit})`);
    exact.className = 'driver-readout-editor';
    exact.type = 'text';
    exact.inputMode = 'decimal';
    exact.style.cssText = 'display:none;box-sizing:border-box;width:10ch;'
      + 'text-align:right;font:inherit;font-variant-numeric:tabular-nums;'
      + 'background:transparent;color:inherit;border:0;padding:0;';
    exact.setAttribute('aria-label', control.unit === null
      ? `${control.label} exact value`
      : `${control.label} exact value (${control.unit})`);
  }

  // The separating space lives in the text, not in a flex gap, so the
  // readout still READS as "12.3457 mm" to a screen reader and to
  // anyone who copies it. A single space is a constant width, so it
  // costs the alignment nothing.
  const unit = document.createElement('span');

  readout.append(figure);
  if (exact !== null) {
    readout.append(exact);
  }
  readout.append(unit);

  let current = control;
  const show = (state: DriverControl) => {
    current = state;
    figure.textContent = formatReadout(state.display);
    if (exact !== null && document.activeElement !== exact) {
      exact.value = formatReadout(state.display);
    }
    unit.textContent = state.unit === null ? '' : ` ${state.unit}`;
    // Pinned thumb, truthful readout: the value is outside the declared
    // travel and the chrome says so instead of hiding it.
    readout.style.color = state.pinned ? '#ffd166' : 'inherit';
    readout.title = state.pinned
      ? 'outside the declared range' : '';
  };
  show(control);

  const write = (source: HTMLInputElement) => {
    const design = source.valueAsNumber;
    if (!Number.isFinite(design)) {
      return;
    }
    // Through the same conversion an instruction target takes and into
    // the same store call the host API makes -- one door, so a value
    // set on screen and one set programmatically are the same event.
    actions.setDriver(control.id, toNative(design, control.driver));
  };
  input.addEventListener('input', () => write(input));
  input.addEventListener('change', () => write(input));
  if (exact !== null) {
    let cancelEdit = false;
    const beginEdit = () => {
      exact.value = formatReadout(current.display);
      figure.style.display = 'none';
      exact.style.display = 'inline-block';
      exact.focus();
      exact.select();
    };
    const commitEdit = () => {
      const text = exact.value.trim();
      const design = text === '' ? Number.NaN : Number(text);
      if (Number.isFinite(design)) {
        actions.setDriver(control.id, toNative(design, control.driver));
      }
    };
    const finishEdit = () => {
      exact.style.display = 'none';
      figure.style.display = 'inline-block';
      exact.value = formatReadout(current.display);
    };
    figure.addEventListener('click', beginEdit);
    figure.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        beginEdit();
      }
    });
    exact.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        exact.blur();
      } else if (event.key === 'Escape') {
        event.preventDefault();
        cancelEdit = true;
        exact.blur();
      }
    });
    exact.addEventListener('blur', () => {
      if (!cancelEdit) {
        commitEdit();
      }
      cancelEdit = false;
      finishEdit();
    });
  }

  updates.set(control.id, (value: number, fromChrome: boolean) => {
    const state = driverControl(control.id, control.driver, value);
    show(state);
    if (!(fromChrome && document.activeElement === input)) {
      input.value = state.slider === null
        ? formatDisplay(state.display) : String(state.slider.position);
    }
  });

  row.append(name, input, readout);
  return row;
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

function buildControls(
  container: HTMLElement,
  animation: Animation,
  speed: number,
  plan: ReturnType<typeof controlPlan>,
  isPlaying: () => boolean,
  setPlaying: (playing: boolean) => void,
  setTime: (time: number) => void,
  setSpeed: (speed: number) => void,
): {
  slider: HTMLInputElement;
  speedControl?: HTMLSelectElement;
  readout?: HTMLElement;
  elements: HTMLElement[];
  bar: HTMLElement;
} {
  const frames = animation.frames;
  const bar = document.createElement('div');
  bar.className = 'animation-controls';
  if (plan.styled) {
    bar.style.cssText =
      'position:absolute;left:0;right:0;bottom:0;display:flex;' +
      'align-items:center;gap:8px;padding:6px 10px;' +
      'background:rgba(30,33,38,0.65);color:#fff;' +
      'font:13px system-ui,sans-serif;';
  }

  const button = document.createElement('button');
  if (plan.styled) {
    button.style.cssText =
      'background:none;border:none;color:inherit;cursor:pointer;' +
      'font-size:15px;padding:0 4px;line-height:1;';
  }
  const updateButton = () => {
    button.textContent = isPlaying() ? '⏸' : '▶';
    button.title = isPlaying() ? 'Pause' : 'Play';
  };
  updateButton();
  button.addEventListener('click', () => {
    setPlaying(!isPlaying());
    updateButton();
  });

  const slider = document.createElement('input');
  slider.type = 'range';
  slider.min = '0';
  slider.max = String(Math.max(frames - 1, 0));
  slider.step = '1';
  slider.value = '0';
  if (plan.styled) {
    slider.style.cssText = 'flex:1;margin:0;';
  }
  slider.addEventListener('input', () => {
    setPlaying(false);
    updateButton();
    setTime(timelineTime(Number(slider.value), frames));
  });

  bar.append(button, slider);
  // A declared loop earns two more elements: the speed the maker
  // watches at, and the machine time the slider stands at. Without a
  // loop the bar is exactly the one it always was.
  let speedControl: HTMLSelectElement | undefined;
  let readout: HTMLElement | undefined;
  if (animation.loop !== undefined) {
    readout = document.createElement('span');
    readout.className = 'machine-time';
    readout.setAttribute('aria-live', 'off');
    if (plan.styled) {
      readout.style.cssText =
        'font-variant-numeric:tabular-nums;min-width:6ch;text-align:right;';
    }
    speedControl = document.createElement('select');
    speedControl.className = 'playback-speed';
    speedControl.setAttribute('aria-label', 'Playback speed');
    speedControl.title = 'Playback speed, as a multiple of real time';
    if (plan.styled) {
      speedControl.style.cssText =
        'background:none;border:1px solid rgba(255,255,255,0.4);' +
        'border-radius:3px;color:inherit;font:inherit;padding:1px 4px;';
    }
    fillSpeedControl(speedControl, speed);
    speedControl.addEventListener('change', () => {
      setSpeed(Number(speedControl!.value));
    });
    bar.append(readout, speedControl);
  }
  const elements: HTMLElement[] = [bar];
  if (plan.toggle) {
    const toggle = document.createElement('button');
    toggle.className = 'timeline-toggle';
    toggle.textContent = 'Timeline';
    toggle.setAttribute('aria-expanded', 'false');
    bar.hidden = true;
    toggle.addEventListener('click', () => {
      bar.hidden = !bar.hidden;
      toggle.setAttribute('aria-expanded', String(!bar.hidden));
    });
    container.append(toggle);
    elements.unshift(toggle);
  }
  container.append(bar);
  return {
    slider, speedControl, readout, elements, bar,
  };
}

// ---------------------------------------------------------------------
// The RUNNING chrome's DOM (OpenSpec `drive-the-run-on-screen`).
// Everything below RENDERS a `RunControlLayer` and calls back through
// the same `run()` handle a host uses; it decides nothing itself,
// because every decision lives in `runControls.ts` where plain node can
// test it. Its proof is the live browser drive.
//
// What a maker meets is one row per declared input -- its committed
// position, a nudge pair, a hold-to-jog pair and the amount and rate
// those two will ask for -- one button per declared instruction, and a
// transport bar. There is no slider and no timeline, because a slider
// writes a position into a coordinate and a coordinate under a run
// carries history.

interface RunChromeActions {
  nudge(id: string, amount: number, seconds: number): void;
  jogStart(id: string, rate: number): void;
  jogStop(id: string): void;
  trigger(name: string): void;
  setNudge(id: string, plan: NudgePlan): void;
  setJog(id: string, plan: JogPlan): void;
  play(): void;
  step(): void;
  reset(): void;
  setSpeed(speed: number): void;
  focus(path: AssemblyPath | null): void;
}

interface RunChrome {
  /** A committed frame: the readouts follow it, and only the controls
   * whose input moved are written. */
  commit(frame: CommittedFrame): void;
  /** What became of the last request one control made, and whether
   * that control still has one in flight. */
  outcome(key: string, report: OutcomeReport | null, busy?: boolean): void;
  /** The run's own message for a tick it refused, or null to clear it. */
  refuse(message: string | null): void;
  /** Everything the transport shows. */
  transport(plan: TransportPlan): void;
  /** What a republish did to the run, or null. */
  notice(message: string | null): void;
  clearOutcomes(): void;
  remove(): void;
  /** The `.run-transport` bar (design D2, `go-fullscreen`): where the
   * full-screen button belongs when a program is running. */
  transportElement: HTMLElement;
}

// All three kinds share one bounded side rail. Dense running rows wrap
// inside it rather than widening over the machine; a long panel scrolls
// without extending the page (OpenSpec `compact-clocked-controls`).
const RUN_PANEL_STYLE = PANEL_STYLE;

const RUN_FIELD_STYLE =
  'width:3.6em;font:inherit;background:rgba(255,255,255,0.08);'
  + 'border:1px solid rgba(255,255,255,0.25);border-radius:3px;'
  + 'color:inherit;padding:1px 3px;';

const RUN_LEGEND_STYLE = 'opacity:0.6;font-size:11px;';

const RUN_OUTCOME_STYLE =
  'opacity:0.85;font-size:11px;min-height:13px;max-width:32em;';

/** What became of one request, from the handles it created.
 *
 * A `trigger` claims one command per input it moves, so the honest
 * summary is the first one that did NOT simply complete -- a blocked or
 * refused half of an instruction is the half worth reading. */
function summarise(settled: readonly Outcome[],
                   unit: string | null): OutcomeReport {
  const notable = settled.find((one) => one.status !== 'completed');
  const chosen = notable ?? settled[settled.length - 1];
  if (chosen === undefined) {
    return { status: 'completed', admitted: null, unit, message: null };
  }
  return {
    status: chosen.status as OutcomeReport['status'],
    admitted: chosen.admitted,
    unit,
    message: null,
  };
}

// ---------------------------------------------------------------------
// The CLOCKED chrome's DOM (OpenSpec `execute-the-commit`, design §13).
// Everything here RENDERS a `ClockedControlLayer` and calls back through
// the same `machine()` handle a host uses; it decides nothing itself,
// because every decision lives in `clockedControls.ts` where plain node
// can test it. Its proof is the live browser (the acceptance in
// `tests/test_calculator_document.py`).
//
// A driver is a HANDLE -- an editable design-unit readout, a pair of
// nudges and, where the driver declares a `range`, a slider. A state is
// a follow-only READOUT, and so is the clock. An instruction is LISTED
// and DISABLED. There is no transport over the DRIVERS -- a clocked
// machine has no cadence -- and there IS one over the CLOCK where the
// machine declares one: play/pause, a step of a stated number of
// seconds, and the speed ladder. No scrub and no reverse.

interface ClockedChromeActions {
  /** One request landing the driver AT a design-unit value. */
  move(id: string, to: number): void;
  /** One request travelling BY a design-unit amount. */
  nudge(id: string, amount: number): void;
  setNudge(id: string, amount: number): void;
  /** PLAY a declared instruction: one request, drawn over its declared
   * duration (OpenSpec `play-the-instruction`). */
  trigger(name: string): void;
  reset(): void;
  /** The CLOCK's transport (OpenSpec `run-the-clock`, design §5): start
   * or stop it, advance it by the stated seconds, change the amount, and
   * change how fast it is watched. */
  play(): void;
  step(): void;
  setStep(amount: number): void;
  setSpeed(speed: number): void;
  focus(path: AssemblyPath | null): void;
  /** A slider's own events, which decide whether it is DRAGGED (OpenSpec
   * `follow-the-slider-as-it-is-dragged`, design Decisions 1 and 5): a
   * pointer pressed on it, a value it reported, a value it committed, the
   * capture of its pointer lost, and a key pressed on it. Each acts only
   * while its slider is in the page. */
  pressSlider(id: string, slider: HTMLInputElement, event: PointerEvent): void;
  slide(id: string, slider: HTMLInputElement): void;
  commitSlider(id: string, slider: HTMLInputElement): void;
  loseSlider(id: string, slider: HTMLInputElement, event: PointerEvent): void;
  keySlider(id: string, slider: HTMLInputElement): void;
}

interface ClockedChrome {
  /** The panel's scrollport, retained across data-driven rebuilds. */
  element: HTMLElement;
  /** Rewrite the fields a drawn frame moved, and nothing else (design
   * §9). The panel is NOT rebuilt per frame: the Curta's is 23 inputs
   * and 18 readouts, and this cycle claims a frame costs a pose. */
  follow(following: Following): void;
  /** Mark an instruction's button busy for as long as its drawing runs,
   * on the running chrome's own `aria-busy` treatment. */
  indicate(name: string, busy: boolean): void;
  /** Write an input row's outcome line, and only where its text changes
   * (`follow-the-slider-as-it-is-dragged`, design Decision 2): a drag
   * reports through it without the panel being rebuilt. */
  report(id: string, outcome: ClockedOutcome | null): void;
  /** Name the row whose thumb a pointer holds, or none: no writer touches
   * that thumb while it is held (design Decision 2). */
  hold(id: string | null): void;
  remove(): void;
}

/** The ONE press on a clocked slider (OpenSpec
 * `follow-the-slider-as-it-is-dragged`, design Decisions 1 to 7). */
interface SliderPress {
  id: string;
  /** The element the pointer holds: the panel is not rebuilt while the
   * press lasts, so it stays the element it holds. */
  slider: HTMLInputElement;
  pointerId: number;
  /** False once its pointer is let go, while its own drawn jump is still
   * being drawn; the press is over when that drawing lands. */
  held: boolean;
  /** Whether a `pointermove` of its pointer has been seen since the
   * `pointerdown`: the order of events is what tells a jump from a drag. */
  moved: boolean;
  /** How many positions the press has reported. */
  positions: number;
  /** The latest followed position not yet asked, in design units. */
  pending: number | null;
  /** The last position asked, in design units. */
  asked: number | null;
  /** The input's banked native value at the press, and its scale: the
   * drag's travel is `(bank - start) x scale`. */
  start: number;
  scale: number;
  /** Whether the input, as the model showed it at the press, stood
   * outside the slider's range. */
  pinned: boolean;
  /** The drawing of its own drawn jump, while that drawing runs. */
  drawing: object | null;
  /** What the row says about the drag. */
  report: ClockedOutcome | null;
  /** The machine the press asks. */
  machine: ClockedMachine;
}

const CLOCKED_PANEL_STYLE = PANEL_STYLE;

/** What one field of the panel does when a drawn frame moves it. */
type FieldWriter = (moved: FollowedInput) => void;

function buildClockedRow(control: ClockedInputControl,
                         actions: ClockedChromeActions,
                         fields: Map<string, FieldWriter>,
                         reports: Map<string, (text: string) => void>,
                         held: () => string | null): HTMLElement {
  const row = document.createElement('div');
  row.className = 'clocked-input';
  row.dataset.input = control.id;
  row.style.cssText = 'display:flex;align-items:center;gap:8px;'
    + 'flex-wrap:wrap;';

  const name = document.createElement('span');
  name.textContent = control.label;
  name.style.cssText = 'min-width:5em;';
  row.append(name);

  // The banked position, in DESIGN units, as an EDITABLE readout: a
  // clocked driver IS positional, and committing a value here is one
  // `move(id, {to})` from where the bank stands.
  const field = document.createElement('input');
  field.type = 'number';
  field.className = 'clocked-value';
  field.dataset.input = control.id;
  field.value = formatDisplay(control.display);
  field.style.cssText = 'width:7em;font:inherit;';
  field.setAttribute('aria-label', control.unit === null
    ? control.label : `${control.label} (${control.unit})`);
  field.addEventListener('change', () => {
    const asked = Number(field.value);
    if (Number.isFinite(asked)) actions.move(control.id, asked);
  });
  row.append(field);

  if (control.unit !== null) {
    const unit = document.createElement('span');
    unit.textContent = control.unit;
    unit.style.cssText = RUN_LEGEND_STYLE;
    row.append(unit);
  }

  // The amount box is made BEFORE the buttons so a press reads the
  // amount the maker just typed, not the one the row was built with: a
  // maker who types 360 and presses `+` gets 360 the first time (the
  // stale-amount finding of ADR-065, closed here). The remembered
  // amount is still written through `setNudge`, so a rebuilt row shows
  // it.
  const amount = document.createElement('input');
  amount.type = 'number';
  amount.className = 'clocked-nudge';
  amount.dataset.input = control.id;
  amount.value = formatDisplay(control.nudge);
  amount.style.cssText = RUN_FIELD_STYLE;
  amount.setAttribute('aria-label', `${control.label} nudge amount`);
  amount.addEventListener('change', () => {
    const asked = Number(amount.value);
    if (Number.isFinite(asked)) actions.setNudge(control.id, asked);
  });
  const currentAmount = (): number => {
    const typed = Number(amount.value);
    return Number.isFinite(typed) && amount.value !== '' ? typed : control.nudge;
  };

  for (const sign of [-1, 1]) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = sign < 0 ? 'clocked-minus' : 'clocked-plus';
    button.dataset.input = control.id;
    button.textContent = sign < 0 ? '-' : '+';
    button.style.cssText = 'font:inherit;min-width:2em;';
    button.addEventListener('click', () => {
      actions.nudge(control.id, sign * currentAmount());
    });
    row.append(button);
  }
  row.append(amount);

  if (control.slider !== null) {
    // `range` is PRESENTATION and never a clamp: the thumb is pinned at
    // an end while the readout stays truthful, and a request past the
    // range is admitted exactly as the framework admits one.
    const slider = document.createElement('input');
    slider.type = 'range';
    slider.className = 'clocked-slider';
    slider.dataset.input = control.id;
    slider.min = String(control.slider.min);
    slider.max = String(control.slider.max);
    slider.step = control.slider.step === null
      ? 'any' : String(control.slider.step);
    slider.value = String(control.slider.position);
    slider.style.cssText = 'flex:1;margin:0;min-width:120px;';
    slider.setAttribute('aria-label', `${control.label} slider`);
    // Whether a change of this slider is a DRAG, followed, or a gesture
    // drawn as one request, is decided by the mount from the order of
    // these events (OpenSpec `follow-the-slider-as-it-is-dragged`, design
    // Decision 1). A slider a rebuild has taken out of the page asks
    // nothing (design Decision 5).
    slider.addEventListener('pointerdown', (event) => {
      if (slider.isConnected) actions.pressSlider(control.id, slider, event);
    });
    slider.addEventListener('input', () => {
      if (slider.isConnected) actions.slide(control.id, slider);
    });
    slider.addEventListener('change', () => {
      if (slider.isConnected) actions.commitSlider(control.id, slider);
    });
    slider.addEventListener('lostpointercapture', (event) => {
      if (slider.isConnected) actions.loseSlider(control.id, slider, event);
    });
    slider.addEventListener('keydown', () => {
      if (slider.isConnected) actions.keySlider(control.id, slider);
    });
    row.append(slider);
  }

  const outcome = document.createElement('div');
  outcome.className = 'clocked-outcome';
  outcome.dataset.input = control.id;
  outcome.style.cssText = `${RUN_OUTCOME_STYLE}flex-basis:100%;`;
  outcome.textContent = formatClockedOutcome(control.outcome);
  row.append(outcome);
  // A drag's report, written in place and only when its text changes
  // (`follow-the-slider-as-it-is-dragged`, design Decision 2).
  reports.set(control.id, (text) => {
    if (outcome.textContent !== text) outcome.textContent = text;
  });
  // The one narrow write a drawn frame makes to this row (design §9):
  // the field's reading and, where there is one, the thumb. A maker's
  // own focus and selection survive it, which a rebuild would destroy.
  fields.set(control.id, (moved) => {
    // A maker editing the field is not overwritten mid-keystroke; every
    // other frame writes the reading the rebuilt panel would have shown.
    if (document.activeElement !== field) {
      field.value = formatDisplay(moved.display);
    }
    // Nor is the thumb a pointer holds: it stays under the pointer
    // (`follow-the-slider-as-it-is-dragged`, design Decision 2).
    const thumb = row.querySelector('.clocked-slider');
    if (thumb instanceof HTMLInputElement && moved.slider !== null
        && held() !== control.id) {
      thumb.value = String(moved.slider.position);
    }
  });
  return row;
}

/** One declared instruction, PRESSABLE (OpenSpec `play-the-instruction`,
 * design §9): a button that plays it, and the outcome of the last press
 * reported where it was made. The button INDICATES for as long as its
 * own drawing runs, on the running chrome's own `aria-busy`
 * treatment. */
function buildClockedInstruction(
  entry: ClockedInstructionControl,
  actions: ClockedChromeActions,
  indicators: Map<string, (busy: boolean) => void>,
): HTMLElement {
  const cell = document.createElement('div');
  cell.className = 'clocked-instruction-control';
  cell.dataset.instruction = entry.name;
  cell.style.cssText = 'display:flex;flex-direction:column;gap:2px;';

  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'clocked-instruction';
  button.dataset.instruction = entry.name;
  button.textContent = entry.label;
  button.setAttribute('aria-label', `Play ${entry.label}`);
  button.style.cssText = BUTTON_STYLE;
  button.addEventListener('click', () => { actions.trigger(entry.name); });

  const outcome = document.createElement('div');
  outcome.className = 'clocked-outcome';
  outcome.dataset.instruction = entry.name;
  outcome.setAttribute('aria-live', 'polite');
  outcome.style.cssText = RUN_OUTCOME_STYLE;
  outcome.textContent = formatClockedOutcome(entry.outcome);
  outcome.title = entry.outcome?.message ?? '';
  if (entry.outcome !== null && entry.outcome.status === 'refused') {
    outcome.style.color = '#ffd166';
  }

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

/** The CLOCK's transport, beside its readout (OpenSpec `run-the-clock`,
 * design §5). Words rather than transport glyphs, for the run's own
 * reason: a headless or minimal font renders the glyphs as empty boxes.
 *
 * Deliberately NO SCRUB: a timeline slider implies both directions and
 * the clock refuses one of them, so dragging left would raise a refusal
 * on every pointer move. What replaces it is a STEP -- the driver
 * handles' nudge, minus the minus. */
function buildClockTransport(plan: ClockTransportPlan,
                             actions: ClockedChromeActions): HTMLElement {
  const bar = document.createElement('div');
  bar.className = 'clocked-transport';
  bar.dataset.clock = plan.id;
  bar.style.cssText = 'display:flex;align-items:center;gap:8px;'
    + 'flex-wrap:wrap;';

  const play = document.createElement('button');
  play.type = 'button';
  play.className = 'clocked-play';
  play.textContent = plan.playing ? 'Pause' : 'Play';
  play.title = plan.playing
    ? 'Pause the clock where it stands'
    : 'Run the clock in real time, times the speed';
  play.setAttribute('aria-label', plan.playing
    ? 'Pause the clock' : 'Play the clock');
  play.style.cssText = BUTTON_STYLE + 'min-width:5em;';
  play.addEventListener('click', () => { actions.play(); });

  const step = document.createElement('button');
  step.type = 'button';
  step.className = 'clocked-step';
  step.textContent = 'Step';
  step.title = 'Advance the clock by the stated number of seconds';
  step.setAttribute('aria-label', 'Step the clock forward');
  step.style.cssText = BUTTON_STYLE;
  step.addEventListener('click', () => { actions.step(); });

  const amount = document.createElement('input');
  amount.type = 'number';
  amount.className = 'clocked-step-amount';
  // NO MINUS: elapsed seconds have no reverse, and a control that could
  // not honour a backwards step must not offer one.
  amount.min = '0';
  amount.value = formatDisplay(plan.step);
  amount.style.cssText = RUN_FIELD_STYLE;
  amount.setAttribute('aria-label', 'Step the clock by (seconds)');
  amount.addEventListener('change', () => {
    actions.setStep(Number(amount.value));
  });

  const elapsed = document.createElement('span');
  elapsed.className = 'clocked-elapsed';
  elapsed.dataset.readout = plan.id;
  elapsed.setAttribute('aria-label', 'Elapsed seconds');
  elapsed.setAttribute('aria-live', 'off');
  elapsed.textContent = plan.elapsed;
  elapsed.title = `${plan.seconds} s`;
  elapsed.style.cssText =
    'font-variant-numeric:tabular-nums;min-width:8ch;text-align:right;';

  const speed = document.createElement('select');
  speed.className = 'clocked-speed';
  speed.setAttribute('aria-label', 'Playback speed');
  speed.title = 'How fast the clock is watched, as a multiple of real '
    + 'time. Every event inside a frame still fires exactly and in order.';
  speed.style.cssText =
    'background:none;border:1px solid rgba(255,255,255,0.4);' +
    'border-radius:3px;color:inherit;font:inherit;padding:1px 4px;';
  fillSpeedControl(speed, plan.speed);
  speed.addEventListener('change', () => {
    actions.setSpeed(Number(speed.value));
  });

  bar.append(play, step, label('by'), amount, label('s'), elapsed, speed);

  // A refused frame PAUSES and says so, across the transport rather
  // than on any one control: no gesture of a maker's made the request.
  const refusal = document.createElement('div');
  refusal.className = 'clocked-refusal';
  refusal.setAttribute('role', 'status');
  refusal.hidden = plan.refusal === null;
  refusal.textContent = plan.refusal === null
    ? '' : `paused: ${plan.refusal}`;
  refusal.style.cssText =
    'color:#ffd166;font-size:12px;max-width:40em;flex-basis:100%;';
  bar.append(refusal);
  return bar;
}

function buildClockedChrome(
  container: HTMLElement,
  layer: ClockedControlLayer,
  actions: ClockedChromeActions,
): ClockedChrome {
  // The two narrow seams a DRAWING writes through (design §9), mirroring
  // the running chrome's own `rows`/`reports` maps rather than inventing
  // a shape: one writer per field, one indicator per instruction.
  const fields = new Map<string, FieldWriter>();
  const readings = new Map<string, (text: string) => void>();
  const indicators = new Map<string, (busy: boolean) => void>();
  // The drag's two seams (`follow-the-slider-as-it-is-dragged`, design
  // Decision 2): one outcome writer per row, and the row whose thumb a
  // pointer holds.
  const reports = new Map<string, (text: string) => void>();
  let held: string | null = null;

  const panel = document.createElement('div');
  panel.className = 'clocked-controls';
  panel.style.cssText = CLOCKED_PANEL_STYLE;
  panel.append(buildBreadcrumb(layer.breadcrumb, layer.children,
                               actions.focus, 'clocked'));

  layer.inputs.forEach((control) => {
    panel.append(buildClockedRow(control, actions, fields, reports, () => held));
  });

  layer.readouts.forEach((entry) => {
    const row = document.createElement('div');
    row.className = entry.kind === 'clock'
      ? 'clocked-clock' : 'clocked-readout';
    row.dataset.readout = entry.id;
    row.style.cssText = 'display:flex;align-items:center;gap:8px;';
    const name = document.createElement('span');
    name.textContent = entry.label;
    name.style.cssText = 'min-width:5em;';
    const value = document.createElement('span');
    value.className = 'clocked-readout-value';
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
    row.className = 'clocked-instructions';
    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;';
    layer.instructions.forEach((entry) => {
      row.append(buildClockedInstruction(entry, actions, indicators));
    });
    panel.append(row);
  }

  if (layer.transport !== null) {
    panel.append(buildClockTransport(layer.transport, actions));
  }

  const session = document.createElement('div');
  session.style.cssText = 'display:flex;gap:6px;';
  const reset = document.createElement('button');
  reset.type = 'button';
  reset.className = 'clocked-reset';
  reset.textContent = 'Reset';
  reset.style.cssText = 'font:inherit;';
  reset.addEventListener('click', () => actions.reset());
  session.append(reset);
  panel.append(session);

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
    report(id: string, outcome: ClockedOutcome | null) {
      reports.get(id)?.(formatClockedOutcome(outcome));
    },
    hold(id: string | null) {
      held = id;
    },
    remove: () => panel.remove(),
  };
}

function buildRunChrome(
  container: HTMLElement,
  layer: RunControlLayer,
  actions: RunChromeActions,
): RunChrome {
  const panel = document.createElement('div');
  panel.className = 'run-controls';
  panel.style.cssText = RUN_PANEL_STYLE;

  panel.append(buildBreadcrumb(layer.breadcrumb, layer.children,
                               actions.focus, 'run'));

  const reports = new Map<string, OutcomeWriter>();
  const rows = new Map<string, (value: number) => void>();
  const releasers = new Set<() => void>();

  if (layer.instructions.length > 0) {
    panel.append(legend('Instructions'));
    const row = document.createElement('div');
    row.className = 'run-instructions';
    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:10px;';
    layer.instructions.forEach((entry) => {
      row.append(buildInstructionControl(entry, actions, reports));
    });
    panel.append(row);
  }

  if (layer.inputs.length > 0) {
    panel.append(legend('Inputs — ask the machine to move'));
    layer.inputs.forEach((control) => {
      panel.append(buildRunInputRow(control, actions, reports, rows,
                                    releasers));
    });
  }

  const refusalLine = document.createElement('div');
  refusalLine.className = 'run-refusal';
  refusalLine.hidden = true;
  refusalLine.setAttribute('role', 'status');
  refusalLine.style.cssText =
    'color:#ffd166;font-size:12px;max-width:40em;';
  panel.append(refusalLine);

  const noticeLine = document.createElement('div');
  noticeLine.className = 'run-notice';
  noticeLine.hidden = true;
  noticeLine.setAttribute('role', 'status');
  noticeLine.style.cssText = 'opacity:0.7;font-size:11px;max-width:40em;';
  panel.append(noticeLine);

  container.append(panel);

  // A jog left engaged is the failure that damages trust, so the same
  // release runs on a pointer that goes away AND on a page that does:
  // the window losing focus, and the page ceasing to be displayed.
  const releaseAll = () => { releasers.forEach((release) => release()); };
  window.addEventListener('blur', releaseAll);
  const onVisibility = () => { if (document.hidden) releaseAll(); };
  document.addEventListener('visibilitychange', onVisibility);

  const bar = buildTransportBar(layer.transport, actions);
  container.append(bar.element);

  return {
    commit(frame: CommittedFrame) {
      for (const id of frame.moved) {
        rows.get(id)?.(frame.bank[id]);
      }
    },
    outcome(key: string, report: OutcomeReport | null, busy = false) {
      reports.get(key)?.(report, busy);
    },
    refuse(message: string | null) {
      refusalLine.hidden = message === null;
      refusalLine.textContent = message === null ? '' : `refused: ${message}`;
    },
    transport: bar.update,
    notice(message: string | null) {
      noticeLine.hidden = message === null;
      noticeLine.textContent = message ?? '';
    },
    clearOutcomes() {
      reports.forEach((write) => write(null, false));
    },
    remove() {
      releaseAll();
      window.removeEventListener('blur', releaseAll);
      document.removeEventListener('visibilitychange', onVisibility);
      panel.remove();
      bar.element.remove();
    },
    transportElement: bar.element,
  };
}

function legend(text: string): HTMLElement {
  const span = document.createElement('span');
  span.className = 'run-legend';
  span.textContent = text;
  span.style.cssText = RUN_LEGEND_STYLE;
  return span;
}

function outcomeElement(): HTMLElement {
  const span = document.createElement('span');
  span.className = 'run-outcome';
  span.setAttribute('aria-live', 'polite');
  span.style.cssText = RUN_OUTCOME_STYLE;
  return span;
}

type OutcomeWriter = (report: OutcomeReport | null, busy: boolean) => void;

/** Writes a report into one element, and marks the control that issued
 * it busy while any request it made is still in flight.
 *
 * The two are deliberately separate questions. A second press on an
 * input the first press still owns is refused AT ONCE -- so the text
 * says so immediately -- while the movement already running is
 * untouched, and the button goes on indicating the run until its own
 * commands retire. */
function outcomeWriter(target: HTMLElement,
                       indicator?: HTMLElement): OutcomeWriter {
  return (report, busy) => {
    target.textContent = formatOutcome(report);
    target.title = report?.message ?? '';
    target.style.color = report !== null
      && (report.status === 'refused' || report.status === 'blocked')
      ? '#ffd166' : 'inherit';
    if (indicator === undefined) {
      return;
    }
    if (busy) {
      indicator.setAttribute('aria-busy', 'true');
      indicator.style.cssText = BUTTON_STYLE
        + 'background:rgba(127,209,255,0.35);';
    } else {
      indicator.removeAttribute('aria-busy');
      indicator.style.cssText = BUTTON_STYLE;
    }
  };
}

function buildInstructionControl(
  entry: RunInstructionControl,
  actions: RunChromeActions,
  reports: Map<string, OutcomeWriter>,
): HTMLElement {
  const cell = document.createElement('div');
  cell.className = 'run-instruction-control';
  cell.dataset.instruction = entry.name;
  cell.style.cssText = 'display:flex;flex-direction:column;gap:2px;';

  const button = document.createElement('button');
  button.className = 'run-instruction';
  button.dataset.instruction = entry.name;
  button.textContent = entry.label;
  // The button REFERENCES the instruction; it does not repeat its
  // definition, and a travel (`by`) and a target are one button apiece.
  button.setAttribute('aria-label', `Run ${entry.label}`);
  button.style.cssText = BUTTON_STYLE;
  button.addEventListener('click', () => { actions.trigger(entry.name); });

  const report = outcomeElement();
  const write = outcomeWriter(report, button);
  write(entry.outcome, entry.outcome?.status === 'active');
  reports.set(entry.name, write);

  cell.append(button, report);
  return cell;
}

function buildRunInputRow(
  control: RunInputControl,
  actions: RunChromeActions,
  reports: Map<string, OutcomeWriter>,
  rows: Map<string, (value: number) => void>,
  releasers: Set<() => void>,
): HTMLElement {
  const row = document.createElement('div');
  row.className = 'run-input';
  row.dataset.input = control.id;
  row.style.cssText =
    'display:flex;flex-wrap:wrap;align-items:center;gap:6px;';

  const name = document.createElement('span');
  name.className = 'run-input-name';
  name.textContent = control.label;
  name.style.cssText = 'min-width:7em;';

  // A follow-only readout: it never becomes an editor, and there is no
  // way to type or drag a position into it. Tabular figures and a fixed
  // `ch` reservation keep the digits still under a jog, the same
  // treatment the posed chrome's passive readout has.
  const readout = document.createElement('span');
  readout.className = 'run-readout';
  const figure = document.createElement('span');
  figure.className = 'run-readout-value';
  figure.style.cssText = 'display:inline-block;min-width:9ch;text-align:right;'
    + 'font-variant-numeric:tabular-nums;';
  const unit = document.createElement('span');
  unit.className = 'run-readout-unit';
  readout.append(figure, unit);
  readout.setAttribute('aria-label', control.unit === null
    ? `${control.label} position`
    : `${control.label} position (${control.unit})`);

  let amount = control.nudge.amount;
  let seconds = control.nudge.seconds;
  let rate = control.jog.rate;

  const nudgeGroup = document.createElement('span');
  nudgeGroup.style.cssText = 'display:inline-flex;gap:2px;';
  const nudge = (sign: number, mark: string, way: string) => {
    const button = document.createElement('button');
    button.className = 'run-nudge';
    button.dataset.direction = sign < 0 ? '-' : '+';
    button.textContent = mark;
    button.setAttribute('aria-label', `Nudge ${control.label} ${way}`);
    button.title = `Ask ${control.label} to move ${way} by the amount beside`;
    button.style.cssText = BUTTON_STYLE;
    button.addEventListener('click', () => {
      actions.nudge(control.id, sign * amount, seconds);
    });
    return button;
  };
  nudgeGroup.append(nudge(-1, '−', 'down'), nudge(1, '+', 'up'));

  const jogGroup = document.createElement('span');
  jogGroup.style.cssText = 'display:inline-flex;gap:2px;';
  const jog = (sign: number, mark: string, way: string) => {
    const button = document.createElement('button');
    button.className = 'run-jog';
    button.dataset.direction = sign < 0 ? '-' : '+';
    button.textContent = mark;
    button.setAttribute('aria-label', `Jog ${control.label} ${way}`);
    button.title = `Hold to move ${control.label} ${way} at the rate beside`;
    button.style.cssText = BUTTON_STYLE;
    let held = false;
    const release = () => {
      if (!held) {
        return;
      }
      held = false;
      button.style.cssText = BUTTON_STYLE;
      actions.jogStop(control.id);
    };
    releasers.add(release);
    button.addEventListener('pointerdown', (event: PointerEvent) => {
      event.preventDefault();
      if (held) {
        return;
      }
      held = true;
      button.style.cssText = BUTTON_STYLE + 'background:rgba(127,209,255,0.35);';
      // Captured on press, so a drag off the button still releases.
      try {
        button.setPointerCapture(event.pointerId);
      } catch {
        // A browser that cannot capture still releases on pointerup.
      }
      actions.jogStart(control.id, sign * rate);
    });
    // Five independent release paths, because a pointer or a page that
    // goes away while the button is held must not leave a machine
    // running. The window's `blur` and the page's `visibilitychange`
    // are registered once, for the whole chrome.
    button.addEventListener('pointerup', release);
    button.addEventListener('pointercancel', release);
    button.addEventListener('lostpointercapture', release);
    return button;
  };
  jogGroup.append(jog(-1, '◂', 'down'), jog(1, '▸', 'up'));

  // The amount, the duration and the rate configure the REQUEST those
  // controls will make. Typing into one moves nothing.
  const field = (
    className: string, value: number, label: string,
    write: (parsed: number) => void,
  ): HTMLInputElement => {
    const input = document.createElement('input');
    input.className = className;
    input.type = 'number';
    input.step = 'any';
    input.value = formatDisplay(value);
    input.setAttribute('aria-label', label);
    input.title = label;
    input.style.cssText = RUN_FIELD_STYLE;
    const commit = () => {
      const parsed = Number(input.value);
      if (Number.isFinite(parsed)) {
        write(parsed);
      }
    };
    input.addEventListener('input', commit);
    input.addEventListener('change', commit);
    return input;
  };

  const amountField = field('run-amount', amount,
    `Nudge ${control.label} by (${control.unit ?? 'design units'})`,
    (parsed) => {
      amount = parsed;
      actions.setNudge(control.id, { amount, seconds });
    });
  const secondsField = field('run-seconds', seconds,
    `Nudge ${control.label} over (seconds)`, (parsed) => {
      seconds = parsed;
      actions.setNudge(control.id, { amount, seconds });
    });
  const rateField = field('run-rate', rate,
    `Jog ${control.label} at (${control.unit ?? 'design units'} per second)`,
    (parsed) => {
      rate = parsed;
      actions.setJog(control.id, { rate });
    });

  const report = outcomeElement();
  const write = outcomeWriter(report);
  write(control.outcome, control.outcome?.status === 'active');
  reports.set(control.id, write);

  const show = (state: RunInputControl) => {
    figure.textContent = state.readout;
    unit.textContent = state.unit === null ? '' : ` ${state.unit}`;
  };
  show(control);
  rows.set(control.id, (value: number) => {
    show(runInputControl(control.id, control.driver, value));
  });

  row.append(name, readout, nudgeGroup, label('by'), amountField,
             label('over'), secondsField, label('s'),
             jogGroup, label('at'), rateField,
             label(control.unit === null ? '/s' : `${control.unit}/s`),
             report);
  return row;
}

function label(text: string): HTMLElement {
  const span = document.createElement('span');
  span.textContent = text;
  span.style.cssText = RUN_LEGEND_STYLE;
  return span;
}

function buildTransportBar(
  plan: TransportPlan,
  actions: RunChromeActions,
): { element: HTMLElement; update: (plan: TransportPlan) => void } {
  const bar = document.createElement('div');
  bar.className = 'run-transport';
  bar.style.cssText =
    'position:absolute;left:0;right:0;bottom:0;display:flex;' +
    'align-items:center;gap:8px;padding:6px 10px;' +
    'background:rgba(30,33,38,0.65);color:#fff;' +
    'font:13px system-ui,sans-serif;';

  const play = document.createElement('button');
  play.className = 'run-play';
  // Words rather than the animation bar's transport glyphs: a headless
  // or minimal font renders ⏸ as an empty box, and a maker meeting a
  // machine for the first time should not have to guess.
  play.style.cssText = BUTTON_STYLE + 'min-width:5em;';
  play.addEventListener('click', () => { actions.play(); });

  const step = document.createElement('button');
  step.className = 'run-step';
  step.textContent = 'Step';
  step.setAttribute('aria-label', 'Step one step of the run');
  step.title = 'Advance exactly one step of the run';
  step.style.cssText = BUTTON_STYLE;
  step.addEventListener('click', () => { actions.step(); });

  const speed = document.createElement('select');
  speed.className = 'run-speed';
  speed.setAttribute('aria-label', 'Playback speed');
  // Speed changes how fast the machine is WATCHED, never how finely it
  // is simulated.
  speed.title = 'How fast the machine is watched, as a multiple of real '
    + 'time. The step size never changes.';
  speed.style.cssText =
    'background:none;border:1px solid rgba(255,255,255,0.4);' +
    'border-radius:3px;color:inherit;font:inherit;padding:1px 4px;';
  speed.addEventListener('change', () => {
    actions.setSpeed(Number(speed.value));
  });

  const elapsed = document.createElement('span');
  elapsed.className = 'run-elapsed';
  elapsed.setAttribute('aria-label', 'Elapsed simulation time');
  elapsed.setAttribute('aria-live', 'off');
  elapsed.style.cssText =
    'font-variant-numeric:tabular-nums;min-width:8ch;text-align:right;';

  const reset = document.createElement('button');
  reset.className = 'run-reset';
  reset.textContent = 'Reset';
  reset.setAttribute('aria-label', 'Reset the run to its initial state');
  reset.title = 'Back to the state the document was mounted at';
  reset.style.cssText = BUTTON_STYLE;
  reset.addEventListener('click', () => { actions.reset(); });

  // Deliberately NO timeline: seeking belongs to recorded history, and a
  // running document has no animation fraction to drag.
  const spacer = document.createElement('span');
  spacer.style.cssText = 'flex:1;';
  bar.append(play, step, spacer, elapsed, speed, reset);

  const update = (next: TransportPlan) => {
    play.textContent = next.running ? 'Pause' : 'Run';
    play.title = next.running ? 'Pause the run' : 'Run';
    play.setAttribute('aria-label', next.running ? 'Pause the run' : 'Run');
    elapsed.textContent = next.elapsed;
    elapsed.title = `step ${next.tick}`;
    if (speed.value !== String(next.speed)) {
      fillSpeedControl(speed, next.speed);
    }
  };
  update(plan);

  return { element: bar, update };
}
