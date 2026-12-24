/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The manifest.json format written by machinome/core/export.py

export type RawRotation = ['r', string, number[]];
export type RawTranslation = ['t', string[]];
export type RawOperation = RawRotation | RawTranslation;

// A part whose GEOMETRY follows the machine -- a spring, a belt, a loom
// -- travels as the analytic spec its evaluator reads plus one
// expression per parameter, never as a mesh: there is no per-frame
// artifact to publish, and evaluating shape is the same mechanism as
// evaluating pose with `geometry = f(params)` instead of
// `matrix = f(params)`.
export interface ManifestFlexible {
  // The technology that evaluates `spec`. A consumer that does not know
  // it refuses the document naming it, rather than rendering a wrong
  // shape -- the posture it already takes toward an undeclared driver.
  tech: string;
  // The evaluator's own document, embedded verbatim as the producer's
  // adapter serialized it. Opaque here on purpose: its schema belongs to
  // the evaluator, which is the only thing that reads it.
  spec: Record<string, unknown>;
  // One raw, unevaluated expression string per shape parameter, in the
  // same evaluation scope and with the same verbatim guarantee as an
  // operation's: `$t` and qualified driver ids survive to the client.
  params: Record<string, string>;
}

// One marking a rigid part CARRIES on its surface -- artwork, not a
// solid (machinome ADR-120, "Manifest contract"). The wire shape, as
// the producer publishes it:
//
//   - `name` is the marking's declaring attribute, unique on its node;
//   - `model` is a reference to its own surface-mesh artifact, under the
//     same rules and the same portability guarantee as the node's own;
//   - `color` is required, in `#RRGGBB` form: a decal with no colour is
//     invisible, which means the declaration did nothing;
//   - `mtime` is the MARKING ARTIFACT's stamp, not the node's, which is
//     what lets edited artwork refetch a decal and leave the part alone.
//
// No placement is published: the artifact already holds the artwork's
// surface in the part's own frame, so the part's own operations place
// it and no consumer reproduces the placement arithmetic. No `piece`
// either -- a marking is not a part.
export interface ManifestMarking {
  name: string;
  model: string;
  color: string;
  mtime?: number;
}

/** A look a document of version 16 publishes under `color` (OpenSpec
 * `draw-a-part-in-its-material`): the producer's own combination of a
 * part's material and surface, in Blender's names. These four keys, a
 * six-digit hex colour and numbers from 0 to 1; from version 17 also a
 * coat's two keys, a sheen's three, or both (OpenSpec
 * `draw-a-coat-and-a-sheen`). */
export interface ManifestLook {
  base_color: string;
  metallic: number;
  roughness: number;
  transmission_weight: number;
  coat_weight?: number;
  coat_roughness?: number;
  sheen_weight?: number;
  sheen_roughness?: number;
  sheen_tint?: string;
}

/** One side of a choice: a `#rrggbb` string, or from version 16 a look. */
export type ManifestLookSide = string | ManifestLook;

export interface ManifestColorChoice {
  when: string;
  on: ManifestLookSide;
  off: ManifestLookSide;
}

export type ManifestColor = string | null | ManifestLook | ManifestColorChoice;

/** One bone of a figure (OpenSpec `draw-a-figure`): its name, the place of
 * its head at rest in the figure's frame, the place in the list of the bone
 * it is attached to, always an earlier one, and its turns, each about its
 * head, in the form and order of a part's `operations`. A bone attached to
 * none, or turned by nothing, has no such key. */
export interface ManifestBone {
  name: string;
  head: [number, number, number];
  parent?: number;
  turns?: RawRotation[];
}

/** The geometry of a part of a figure: a `.skin` file, whose vertices know
 * the bones that move them, under the same rules as a `model`, and the
 * file's own stamp. */
export interface ManifestSkin {
  model: string;
  mtime?: number;
}

export interface ManifestNode {
  name: string;
  type: string;
  color: ManifestColor;
  operations: RawOperation[];
  // A rigid node has a model (path relative to the manifest) and no
  // children; a non-rigid node has children.
  model?: string;
  // The builder publishes the source mtime with each model reference.  It is
  // part of the geometry identity: a source edit can retain the same path.
  mtime?: number;
  children?: ManifestNode[];
  // A flexible leaf: geometry from a spec, and neither a model nor
  // children below it. Present only in a version 3 document.
  flexible?: ManifestFlexible;
  // A figure: an assembly whose parts bend by these bones, each listed
  // after the one it is attached to. From version 18.
  bones?: ManifestBone[];
  // A part of the figure directly above it, in place of a `model`.
  skin?: ManifestSkin;
  // What this rigid part carries on its surface, one entry per declared
  // marking in declaration order. ADDITIVE and gated on NO document
  // version: the framework's own marked fixture declares version 2. The
  // key is absent on a node that declares none, and such a node takes
  // exactly the path it took before this viewer could read one.
  markings?: ManifestMarking[];
  /** The keys of the layers this node's own class declares, each once,
   * every one a key of the document's `layers` (OpenSpec
   * `show-only-a-layer`). ADDITIVE and gated on NO document version. The
   * key is absent on a node that declares none; a node is on these layers
   * and on every layer an entry above it names. */
  layers?: string[];
}

/** One layer of the document's top-level `layers` list. */
export interface ManifestLayer {
  key: string;
  label: string;
}

// Every document version this package renders. The producer emits the
// LOWEST version its content needs -- a document holding no flexible
// node is byte-identical to the version 2 it always was -- so accepting
// the whole union is accepting exactly what the producer can emit.
export type ManifestVersion = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15;

// One entry of a version-4 document's shared-subexpression table
// (OpenSpec `read-expression-bindings`, ADR-044). `expression` names
// only `$t`, declared driver ids and entries earlier in the array --
// the ordering guarantee `bindings.ts` validates and relies on.
export interface ManifestBinding {
  name: string;
  expression: string;
}

// One declared driver, as the producer publishes it. Presentation
// metadata only: `range` is never a clamp.
export interface ManifestDriver {
  default: number;
  range: number[] | null;
  unit: string | null;
  dtype: string | null;
  scale: number | null;
}

// One declared instruction: what a button press means. `targets` are in
// DESIGN units, keyed by qualified driver id; the conversion to native
// driver units happens here, once, through the driver table.
export interface ManifestInstruction {
  /** Where the drivers LAND. An absolute instruction states these. */
  targets?: Record<string, number>;
  /** How far the drivers TRAVEL from where they stand. A relative
   * instruction states these instead, and travels only in a version 5
   * document: below it a relative instruction is omitted from the table
   * altogether, so a shipped viewer reading `targets` off every entry
   * cannot meet one. */
  by?: Record<string, number>;
  duration: number;
}

// One declared control: how a PERSON issues a request on a part
// (machinome ADR-112, OpenSpec `declare-controls-on-parts`). A version
// 5 document whose tree declares at least one carries a `controls`
// table keyed by qualified control name; the entry carries no
// expression, so it never enters the `bindings` pass.
//
// Deliberately typed as the producer publishes it -- `per_unit`, not
// `perUnit` -- because this is the wire shape. `partControls.ts`
// validates it field by field and hands back a `LoadedControl`.
export interface ManifestControl {
  /** `"button"` -- a press submitting an instruction -- or `"turn"` --
   * a drag issuing relative moves on an input. */
  kind: string;
  /** The node-name path, from the document's root down, of the node a
   * person touches. */
  part: string[];
  /** A button's instruction: a key of the same document's
   * `instructions`. */
  instruction?: string;
  /** A turn's input: a key of the same document's `drivers`. */
  input?: string;
  /** The coordinate units the part moves per DESIGN unit the input
   * travels, MEASURED at the rest bank. */
  per_unit?: number;
  /** The node-name path of the node the control's coordinate poses. */
  joint: string[];
  /** That coordinate's qualified id: a key of `program.coordinates`. */
  coordinate: string;
  /** The joint's axis, in the joint node's OWN frame. */
  axis: number[];
  /** The point the joint moves the part about, in the same frame. */
  origin: number[];
  /** Half-open indices of the selected joint's complete placement. */
  operation_span?: number[];
}

export interface Manifest {
  format: string;
  version: ManifestVersion;
  /** The layers the model declares, in the order its tree first meets
   * them (OpenSpec `show-only-a-layer`). ADDITIVE and gated on NO
   * document version; absent when nothing is declared, and a viewer that
   * ignores it draws the whole machine. */
  layers?: ManifestLayer[];
  /** The key of the one layer whose parts the document holds (OpenSpec
   * `export-one-layer`), a key of `layers`. ADDITIVE and gated on NO
   * document version; absent in a whole export, and a viewer that ignores
   * it draws the parts the document holds. */
  layer?: string;
  animation: {
    fps: number;
    frames: number;
    // The seconds of machine time one turn of `$t` covers, published when
    // the root declares a time base (machinome `declared-time-base`).
    // Additive: the expressions already carry `$t * loop`, so a document
    // without it plays `frames / fps` exactly as it always did.
    loop?: number;
  };
  // Every qualified driver id the document's expressions may reference.
  // A version 1 document has no table at all, and a version 2 document
  // whose tree declares no drivers has an empty one -- both mean the
  // same thing to this viewer: nothing to bind but `$t`.
  drivers?: Record<string, ManifestDriver>;
  // Additive within version 2: an instruction moves a driver, so a
  // document carrying instructions carries a non-empty `drivers` table
  // too, and a consumer without driver evaluation already refuses that
  // loudly -- nobody can misread the added key.
  instructions?: Record<string, ManifestInstruction>;
  // Every subexpression that occurs more than once among this document's
  // expressions, published once and referenced by name (version 4).
  // Absent from a document with nothing shared, so a version 1-3
  // document is typed exactly as it is without this change.
  bindings?: ManifestBinding[];
  /** The compiled mechanical program a version 5 document carries: the
   * bank of coordinates with their rest values, the values the program
   * computes and never stores, the edges in propagation order with their
   * expressions, affinity and jump plans, the declared bounds, the
   * reaching-inputs table, the five constants the algorithm is defined
   * by, and the free name elapsed simulation seconds bind to.
   *
   * Deliberately opaque here: `run/program.ts` reads it field by field
   * and refuses by name everything the engine cannot execute, which is a
   * validation no structural type can perform. */
  program?: unknown;
  /** The controls a version 5 document's parts carry, keyed and ordered
   * by qualified control name (machinome ADR-112 §6). ADDITIVE within
   * version 5: the key is absent when the tree declares none, and a
   * document carrying none is read exactly as it was before this viewer
   * knew of controls. Validated by `partControls.ts`'s `readControls`
   * at load, on `assertRenderable`'s own refusal surface. */
  controls?: Record<string, ManifestControl>;
  /** The model's own app (OpenSpec `show-a-models-own-app`, design
   * Decision 3): the bundled script, with its optional stylesheet, beside
   * the document, or the producer's sentence saying why the app could not
   * be built. ADDITIVE and gated on no document version: a viewer that
   * reads no `app` ignores it and shows the automatic panel. Validated by
   * `viewer.ts`'s `assertApp` on `assertRenderable`'s refusal surface. */
  app?: ManifestApp;
  /** Where each joint coordinate of the tree stands, by its qualified
   * name: the expression over the bank its part is drawn at, or a number
   * where nothing moves it (OpenSpec `unify-the-simulation-model`).
   * ADDITIVE and gated on no document version: read by a page that asks,
   * and by nothing that draws. Validated by `places.ts`'s `readPlaces`. */
  places?: Record<string, string | number>;
  root: ManifestNode;
}

/** A document's `app` record: exactly one of a script and a refusal. The
 * paths are relative to the document's base, with no `..` segment, no
 * leading `/` and no scheme. */
export type ManifestApp =
  | { script: string; stylesheet?: string }
  | { refusal: string };
