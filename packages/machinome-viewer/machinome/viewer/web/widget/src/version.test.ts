/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A host that ships against a different viewer needs to say so in a
// sentence rather than render an empty pane, which only works while
// there is exactly one place the number is written. package.json is that
// place, because the next cycle reads it from Python without building or
// running the bundle.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { API_VERSION, DOCUMENT_VERSIONS } from './version';
import { RENDERED_VERSIONS } from './viewer';

const pkg = JSON.parse(
  readFileSync(new URL('../package.json', import.meta.url), 'utf8'),
);

describe('API_VERSION', () => {
  it('is declared in package.json, where a Python caller can read it', () => {
    expect(typeof pkg.machinomeViewerApi).toBe('number');
    expect(Number.isInteger(pkg.machinomeViewerApi)).toBe(true);
    expect(pkg.machinomeViewerApi).toBeGreaterThan(0);
  });

  it('is the number the package declares, not a second copy', () => {
    expect(API_VERSION).toBe(pkg.machinomeViewerApi);
  });

  // Raised whenever the mount interface or the handle changes
  // incompatibly, AND whenever a capability a host may require is added
  // to it. Rendering `version: 3` documents -- parts whose geometry
  // follows the machine -- was such a capability (5); playing a declared
  // loop at a chosen speed -- `speed` on the options and the handle --
  // was the next (6). Reading a `version: 4` document's `bindings` table
  // (OpenSpec `read-expression-bindings`, design D9) is the one after
  // that (7): a host that mounts a document the framework now publishes
  // at version 4 -- `machinome develop`, the shop floor's live viewer, the
  // standalone export page -- needs a number it can check before
  // mounting, and there is no other number to check it by.
  // Executing a published program (OpenSpec `run-in-the-worker`) is the
  // one after that (8): the document's `program` object, the run it
  // describes, and the `run()` operation on the handle. A host that
  // mounts a document the framework now publishes at version 5 -- `solid
  // develop`, the shop floor's live viewer, the standalone export page
  // -- needs a number it can check before mounting.
  // Publishing the navigation state and a change subscription (OpenSpec
  // `observe-assembly-navigation`) is the one after that (9): a
  // navigator -- this package's own, in the next cycle, or a host's own
  // built on the same channel -- needs `navigation()` and
  // `onAssemblyChange()` to exist before it can be mounted at all, which
  // is exactly the capability a host may require this number exists to
  // answer.
  // Mounting the assembly navigator itself (OpenSpec `mount-the-navigator`,
  // ADR-050) is the one after that (10): `MachinomeViewer.mountNavigator`
  // is a capability a host may require -- rather than build its own tree
  // over the state version 9 published -- and this is the number that
  // tells it whether the bundle carries one.
  // Mounting the composed inspector layout (OpenSpec
  // `ship-the-inspector-layout`, ADR-051) is the one after that (11):
  // `MachinomeViewer.mountInspector` -- the sidebar, the navigator and
  // the viewer composed into one host element -- and
  // `mountDevelopment`, the development page's own mount built on it,
  // are capabilities a host may require rather than lay the parts out
  // itself; 10 was the bundle that carried a navigator with nowhere to
  // put it.
  // Binding a pick to a declared control (OpenSpec
  // `drive-the-run-by-touch`) is the one after that (12): a host that
  // means to present a machine a maker DRIVES BY TOUCHING IT -- the
  // shop floor, a gallery page -- needs to know the bundle it is about
  // to mount reads a document's `controls` table and binds a press and
  // a turn to it, and that `controls()` and `partControls` exist. 11
  // is the bundle that would show the same document with no affordance
  // at all, and no number would say so: the document versions this
  // build reads do NOT move, because `controls` is additive within
  // version 5 (machinome ADR-112).
  // Drawing the markings a document's parts carry (OpenSpec
  // `draw-what-a-part-carries`) is the one after that (14): a studio
  // that means to show a readable Curta -- a machine whose ANSWER is
  // printed on its parts -- wants to know, before it mounts, whether
  // this bundle draws the digits or silently shows a blank drum. 13 is
  // SKIPPED deliberately: the in-flight cycle `slide-and-turn-parts`
  // claims it, and taking 14 here means the two numbers cannot collide
  // whatever order they integrate in (design D9). The document versions
  // this build reads do NOT move: `markings` is additive and gated on
  // no document version -- the framework's own marked fixture declares
  // version 2 -- which is the posture the `controls` table already set.
  // Executing a version 6 document -- a compiled program one of whose
  // laws READS THE COORDINATE IT DRIVES -- is the one after that (15).
  // This one is NOT additive, which is why the document list moves with
  // it: a bundle at 14 refuses the Curta's own clearing interface BY
  // NAME and renders nothing at all, so a host that means to present
  // such a machine has to be able to ask before it mounts. The
  // precedent is exact -- `run-in-the-worker` raised the API to 8 when
  // `documentVersions` grew to include 5 -- and the contrast is exact
  // too: `controls` and `markings` left the list alone because a
  // document carrying neither renders identically. 13 stays SKIPPED:
  // the in-flight cycle `slide-and-turn-parts` claims it, and taking 14
  // and then 15 here means the numbers cannot collide whatever order
  // they integrate in.
  // Executing a version 7 document -- a compiled program some of whose
  // law edges form a BLOCK, a cycle every selection breaks, which the
  // consumer must ORDER PER PIECE of a tick rather than run in the
  // published listing -- is the one after that (16). Like 15 and unlike
  // `controls` and `markings`, it is NOT additive: a bundle at 15
  // refuses the Curta's own carriage BY NAME and renders nothing at
  // all, and executing it wrongly would be worse -- the published order
  // of a block's members is a LISTING, so a consumer that ran it would
  // commit a different machine silently. A host that means to present
  // such a machine has to be able to ask before it mounts. 13 stays
  // SKIPPED: the in-flight cycle `slide-and-turn-parts` claims it.
  // Executing a machine (OpenSpec `execute-the-commit`) is the
  // one after that (17): a version 8 document -- a root that declares a
  // `State` -- carries a compiled machine instead of a
  // `program`, and a host that means to put the Curta in a browser has
  // to be able to ask before it mounts a bundle that would refuse the
  // document by name. 13 stays SKIPPED: the in-flight cycle
  // `slide-and-turn-parts` claims it.
  // Advancing a machine's CLOCK (OpenSpec `run-the-clock`) is
  // the one after that (18). A build at 17 mounts the same version 8
  // document, renders it truthfully at one instant, and refuses EVERY
  // request that would move it off that instant -- and a host that means
  // to present a machine whose motion is a function of elapsed seconds,
  // a pendulum and the counter beside it, has no way to tell the two
  // builds apart except by trying. That is precisely the case the
  // version exists to answer without trying. Like `controls` and
  // `markings` and unlike 15, 16 and 17, the DOCUMENT list does not move
  // with it: no new document shape is read -- version 8 already carries
  // its clock -- so this is the clean case that shows the two
  // declarations are independent, a capability gate moving while the
  // schema list stands still. 13 stays SKIPPED: the in-flight cycle
  // `slide-and-turn-parts` claims it.
  // PLAYING a machine's declared instruction (OpenSpec
  // `play-the-instruction`) is the one after that (19). A build at 18
  // mounts the same version 8 document, LISTS the same instruction and
  // refuses it -- a working page with a dead control rather than a loud
  // failure -- and a host that means to offer a maker the buttons a
  // document declares, and to have the stroke WATCHED rather
  // than jumped, has no way to tell the two builds apart except by
  // pressing. Like 18 and unlike 15, 16 and 17, the DOCUMENT list does
  // not move with it: machinome's ADR-129 changed no field, no key and
  // no version, and a version 8 document published after it is byte for
  // byte the one published before. 13 stays SKIPPED: the in-flight
  // cycle `slide-and-turn-parts` claims it.
  // API 27 distinguishes two selected Turn joints on one part through
  // named handles. The v13 document wire and version list do not move.
  // API 28 declares three film-annotation capabilities at once
  // (OpenSpec `track-a-part-on-screen`, design D8): where a part and a
  // world point stand on screen, a highlight that keeps, dims or ghosts
  // the rest, and an up direction and field of view per view change.
  // The document list does not move: none of them reads a new field.
  // API 29 (the on-demand mount's OpenSpec change, design D6): an on-demand mount
  // accepts a machine, poses it by request and draws it without
  // a frame loop, and refuses by name the two verbs that need
  // one. A build at 28 refuses the same mount, so a film host asks
  // before it mounts. The document list does not move: no field is
  // read anew.
  // API 30 declares model-selected colors.
  // API 31 (OpenSpec `show-a-models-own-app`, design Decision 13): a
  // document's `app` record is read and the model's own app shown in place
  // of the automatic panel, and the handle tells a page of the
  // machine's changes (`onMachineChange`, `machine().drawing()`). The
  // record is additive: the document list does not move.
  it('declares a model\'s own app as API 31 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(31);
  });

  // API 32 (OpenSpec `show-only-a-layer`, design Decision 10): a document's
  // `layers` are read and the handle shows one of them (`layers()`,
  // `layer(key)`, `show(layer | null)`). Additive: the document list does
  // not move.
  it('declares a model\'s layers as API 32 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(32);
  });

  // API 33 (OpenSpec `export-one-layer`, design Decision 6): a document's
  // top-level `layer` is read and the handle answers it (`exported()`).
  // Additive: the document list does not move.
  it('declares the exported layer as API 33 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(33);
  });

  // API 34 (OpenSpec `read-a-conditional`, design Decision 3): a version 15
  // document, whose expressions may hold the conditional `(C ? A : B)`, is
  // read, and a conditional in a document declaring less is refused. Not
  // additive: the document list moves with it, as at 8, 15, 16 and 17.
  it('declares the conditional as API 34 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(34);
  });

  // API 35 (OpenSpec `draw-a-part-in-its-material`, design Decision 6): a
  // version 16 document, whose parts may publish a look -- a base colour,
  // a metalness, a roughness and what the part lets through -- is read and
  // each part drawn in its look, and a look in a document declaring less is
  // refused. Not additive: the document list moves with it, as at 34.
  it('declares a part drawn in its look as API 35 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(35);
  });

  // API 36 (OpenSpec `unify-the-simulation-model`): the one machine. Every
  // document is read in its one form, `machine()` answers on every
  // document, its inputs and instructions are moved by signals and its
  // time runs every frame; a build at 35 reads the older forms, refuses the
  // one, and answers the members this one removes. Not additive: the
  // document list moves with it, to 17 alone.
  it('declares the one machine as API 36 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(36);
  });

  // API 37 (OpenSpec `unify-the-simulation-model`, the framework's ruling
  // 21): each entry a signal answers carries `stops`, the stops that
  // halted its input in the run that blocked it, so a host may require
  // learning what stopped its signal. Additive: the document list stays.
  it('declares the stops of a blocked signal as API 37 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(37);
  });

  // API 36 also draws a coat and a sheen (OpenSpec
  // `draw-a-coat-and-a-sheen`, design Decision 6): the one form's looks
  // may carry either, and a part with one is drawn on three.js's physical
  // material. The change was made beside the one machine and merged onto
  // it before either reached a release, so the two share the number.
  it('declares a coat and a sheen as API 36 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(36);
  });

  // API 38 (OpenSpec `draw-a-figure`): figures, bodies shown beside a
  // machine that bend by their bones. No member, option or hook is added;
  // a host that means to show people reads the number before mounting. The
  // document list moves with it, to 18 alone.
  it('declares the drawing of figures as API 38 or later', () => {
    expect(API_VERSION).toBeGreaterThanOrEqual(38);
  });

  // API 39 (OpenSpec `unify-the-simulation-model`): `machine().place(name)`,
  // where a part stands by the name the model gives its joint.
  it('declares the reading of a part\'s place as API 39', () => {
    expect(API_VERSION).toBe(39);
  });
});

describe('DOCUMENT_VERSIONS', () => {
  it('is declared in package.json, where a Python caller can read it', () => {
    expect(Array.isArray(pkg.machinomeDocumentVersions)).toBe(true);
    // The one form alone (OpenSpec `unify-the-simulation-model`), which may
    // carry figures (OpenSpec `draw-a-figure`).
    expect(pkg.machinomeDocumentVersions).toEqual([18]);
  });

  it('is the list the package declares, not a second copy', () => {
    expect([...DOCUMENT_VERSIONS]).toEqual(pkg.machinomeDocumentVersions);
  });

  it('is exactly what the loader refuses by', () => {
    // The number the viewer REPORTS and the versions it REFUSES by
    // cannot be allowed to drift apart: a framework decides whether to
    // warn on a build and whether to refuse `machinome snapshot --viewer
    // web` from this list, and the loader turns a document away by that
    // one.
    expect([...DOCUMENT_VERSIONS]).toEqual([...RENDERED_VERSIONS]);
  });
});
