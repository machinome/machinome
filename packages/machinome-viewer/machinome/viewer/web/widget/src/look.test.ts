/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A part is drawn in its published look (OpenSpec
// `draw-a-part-in-its-material`, design Decisions 1, 2 and 5). The
// document's `color` is a `#rrggbb` string, a look object
// `{base_color, metallic, roughness, transmission_weight}`, or a choice
// `{when, on, off}` whose sides are either. The documents read here are
// the framework's scratch model of glass over an interior, exported as
// `tests/fixtures/materials/` and never patched: a test that needs another
// version or a malformed look changes a copy in memory.
//
// Every name the change adds is read through a module's namespace, so the
// file loads on the base and each test fails for its own reason there.

import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';

const { loadAsync } = vi.hoisted(() => ({
  loadAsync: vi.fn(() => Promise.resolve(new THREE.BoxGeometry())),
}));
vi.mock('three/examples/jsm/loaders/STLLoader.js', () => ({
  STLLoader: class { loadAsync = loadAsync; },
}));

import { WebGLRenderList } from 'three/src/renderers/webgl/WebGLRenderLists.js';
import * as colorModule from './color';
import * as treeModule from './tree';
import * as flexibleModule from './flexible';
import { MaterialPresentation, drawOrderSort, placeOf } from './presentation';
import { assertRenderable } from './viewer';
import { bindingTable } from './bindings';
import { clockedScope } from './run/pose';
import type { Manifest, ManifestNode } from './types';
import posedFixture from '../../../../../tests/fixtures/materials/posed/manifest.json';
import runningFixture from '../../../../../tests/fixtures/materials/running/manifest.json';
import clockedFixture from '../../../../../tests/fixtures/materials/clocked/manifest.json';
import receipt from '../../../../../tests/fixtures/materials/receipt.json';

const C = colorModule as any;
const T = treeModule as any;
const F = flexibleModule as any;

const GLASS = { base_color: '#eef3f2', metallic: 0, roughness: 0.5, transmission_weight: 1 };
const FILM = { base_color: '#20242a', metallic: 0, roughness: 0.5, transmission_weight: 0.3 };
const CHROME = { base_color: '#e1e5de', metallic: 1, roughness: 0.05, transmission_weight: 0 };
const PAINT = { base_color: '#5288a4', metallic: 0, roughness: 0.3, transmission_weight: 0 };

/** The scratch model's posed document, a fresh copy. */
const posed = (): Manifest => structuredClone(posedFixture) as unknown as Manifest;

/** The node at `path` of a document's tree. */
function nodeAt(document: Manifest, path: string[]): ManifestNode {
  let node = document.root;
  for (const name of path) node = node.children!.find((child) => child.name === name)!;
  return node;
}

/** A plain number-keyed copy of every value a look may set. */
function drawnValues(material: THREE.Material) {
  const standard = material as THREE.MeshStandardMaterial;
  return {
    type: material.type,
    color: standard.color?.getHexString(),
    metalness: standard.metalness,
    roughness: standard.roughness,
    transparent: material.transparent,
    opacity: material.opacity,
    depthWrite: material.depthWrite,
    side: material.side,
  };
}

/** Every own property but identity and the count of writes, printed. */
function props(material: THREE.Material): string {
  const own = material as unknown as Record<string, unknown>;
  const print = (value: unknown): string => {
    if (value instanceof THREE.Color) return `Color(${value.r},${value.g},${value.b})`;
    if (value !== null && typeof value === 'object') return JSON.stringify(value);
    return String(value);
  };
  return `${material.constructor.name}{${Object.keys(own)
    .filter((key) => !['uuid', 'id', 'version', '_listeners'].includes(key)).sort()
    .map((key) => `${key}:${print(own[key])}`).join(',')}}`;
}

/** The material the holder makes for a published `color` of the kind. */
function made(kind: unknown, published: unknown): THREE.Material {
  const owner = new MaterialPresentation();
  const look = C.initialLook(published);
  return owner.mesh(new THREE.BufferGeometry(), kind as never, look).material as THREE.Material;
}

const meshOf = (node: { group: THREE.Group }) =>
  node.group.children.find((child) => child instanceof THREE.Mesh) as THREE.Mesh;

async function mounted(document: Manifest = posed()) {
  const table = bindingTable(document, '/cabin.json');
  const owner = new MaterialPresentation();
  const tree = new T.WidgetTree(document.root, '/', null, table, undefined, owner);
  await tree.loaded;
  const scope = (bank: Record<string, number>) => clockedScope(bank, 0, table);
  tree.update(scope({ switch: 0 }));
  return { tree, owner, table, scope };
}

const changed = (id: string) => ({ time: false, drivers: new Set([id]) });

// ---------------------------------------------------------------------
// Design Decision 1: the look, and the kinds made from it.

describe('the material of a look (Decision 1)', () => {
  it('a string makes the very material a colour made before this change', () => {
    const before = new THREE.MeshStandardMaterial({
      color: new THREE.Color('#5b6770'), metalness: 0.1, roughness: 0.6,
    });
    before.flatShading = true;
    expect(props(made(T.RIGID, '#5b6770'))).toBe(props(before));
    expect(props(T.materialForLook(C.initialLook('#5b6770')))).toBe(props(new THREE.MeshStandardMaterial({
      color: new THREE.Color('#5b6770'), metalness: 0.1, roughness: 0.6,
    })));
  });

  it("a flexible part's string makes the very material it made before", () => {
    const before = new THREE.MeshStandardMaterial({
      color: new THREE.Color('#5b6770'), metalness: 0.1, roughness: 0.6, flatShading: true,
    });
    expect(props(made(F.FLEXIBLE, '#5b6770'))).toBe(props(before));
  });

  it('a look object carries its colour, metalness and roughness', () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      expect(drawnValues(made(kind, CHROME))).toEqual({
        type: 'MeshStandardMaterial', color: 'e1e5de', metalness: 1, roughness: 0.05,
        transparent: false, opacity: 1, depthWrite: true, side: THREE.FrontSide,
      });
      expect(drawnValues(made(kind, PAINT))).toMatchObject({ color: '5288a4', metalness: 0, roughness: 0.3 });
      expect((made(kind, CHROME) as THREE.MeshStandardMaterial).flatShading).toBe(true);
    }
  });

  it('no look makes the normal material', () => {
    expect(T.materialForLook(null)).toBeInstanceOf(THREE.MeshNormalMaterial);
    expect(made(T.RIGID, null)).toBeInstanceOf(THREE.MeshNormalMaterial);
    expect(made(F.FLEXIBLE, null)).toBeInstanceOf(THREE.MeshNormalMaterial);
  });

  it("a marking's material is unchanged: its own colour, opaque, two-sided", () => {
    const owner = new MaterialPresentation();
    const decal = owner.mesh(new THREE.BufferGeometry(), T.MARKING, '#445566').material as THREE.Material;
    expect(props(decal)).toBe(props(T.markingMaterial('#445566')));
    const before = new THREE.MeshStandardMaterial({
      color: new THREE.Color('#445566'), metalness: 0.1, roughness: 0.6,
    });
    before.side = THREE.DoubleSide;
    before.polygonOffset = true;
    before.polygonOffsetFactor = -1;
    before.polygonOffsetUnits = -1;
    expect(props(decal)).toBe(props(before));
  });
});

// ---------------------------------------------------------------------
// Design Decision 2: see-through.

describe('a part that lets light through (Decision 2)', () => {
  // The same table the framework's OpenSCAD route holds (its Decision 9).
  const TABLE: Array<[number, number]> = [[0, 1], [0.3, 0.73], [1, 0.1]];

  it('is drawn at an opacity of 1 - 0.9 T, a tenth where it lets everything through', () => {
    expect(C.CLEAR_OPACITY).toBe(0.1);
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      for (const [transmission, opacity] of TABLE) {
        const values = drawnValues(made(kind, { ...GLASS, transmission_weight: transmission }));
        expect(values.opacity, `${kind.name} T ${transmission}`).toBeCloseTo(opacity, 12);
      }
    }
  });

  it('does not write depth, is transparent, and shows its front faces only', () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      for (const look of [GLASS, FILM]) {
        expect(drawnValues(made(kind, look)), `${kind.name} ${look.base_color}`).toMatchObject({
          transparent: true, depthWrite: false, side: THREE.FrontSide,
        });
        expect(made(kind, look).forceSinglePass).toBe(false);
      }
    }
  });

  it('keeps every opaque value at a transmission of 0', () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      expect(drawnValues(made(kind, { ...GLASS, transmission_weight: 0 }))).toMatchObject({
        transparent: false, opacity: 1, depthWrite: true, side: THREE.FrontSide,
      });
    }
  });

  it('carries its colour, metalness and roughness as given', () => {
    expect(drawnValues(made(T.RIGID, FILM))).toMatchObject({ color: '20242a', metalness: 0, roughness: 0.5 });
  });

  it('is drawn after every opaque part, the farther see-through parts first', async () => {
    const { tree } = await mounted();
    const camera = new THREE.PerspectiveCamera(50, 4 / 3, 0.1, 2000);
    camera.position.set(0, -300, 40);
    camera.lookAt(0, 0, 25);
    camera.updateMatrixWorld();
    const scene = new THREE.Scene();
    scene.add(tree.group);
    scene.updateMatrixWorld(true);
    const screen = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const list = new (WebGLRenderList as any)();
    list.init();
    const names = new Map<THREE.Object3D, string>();
    const label = (node: any, path: string[]) => {
      node.group.children.forEach((child: THREE.Object3D) => {
        if (child instanceof THREE.Mesh) names.set(child, path.join('/'));
      });
      node.children.forEach((child: any) => label(child, [...path, child.name]));
    };
    label(tree, []);
    const point = new THREE.Vector3();
    tree.group.traverse((object: THREE.Object3D) => {
      if (!(object instanceof THREE.Mesh)) return;
      object.geometry.computeBoundingSphere();
      point.copy(object.geometry.boundingSphere!.center).applyMatrix4(object.matrixWorld).applyMatrix4(screen);
      list.push(object, object.geometry, object.material, 0, point.z, null);
    });
    list.sort(drawOrderSort, null);
    const opaque = list.opaque.map((item: any) => names.get(item.object));
    const transparent = list.transparent.map((item: any) => names.get(item.object));
    expect(new Set(opaque)).toEqual(new Set(['floor', 'seat', 'knob', 'trim/panel', 'bare', 'legacy']));
    expect(new Set(transparent)).toEqual(new Set(['front', 'rear', 'filmed', 'trim/glass', 'lamp/lens']));
    // Seen from the front: the rear pane is the farthest, the front the nearest.
    expect(transparent[0]).toBe('rear');
    expect(transparent[transparent.length - 1]).toBe('front');
    scene.remove(tree.group);
    tree.dispose();
  });
});

// ---------------------------------------------------------------------
// Design Decision 5: admission, the chosen look and inheritance.

describe('a document of version 16 (Decision 5)', () => {
  it.each([
    ['posed', posedFixture, false, false],
    ['running', runningFixture, false, true],
    ['clocked', clockedFixture, true, false],
  ])('reads the standard-produced %s document as its own kind', (_name, raw, clocked, running) => {
    const loaded = assertRenderable(structuredClone(raw) as unknown as Manifest, '/cabin.json');
    expect(loaded.machine !== null).toBe(clocked);
    expect(loaded.program !== null).toBe(running);
  });

  it('refuses a look object in a document declaring version 15, naming the version and the node', () => {
    const document = { ...posed(), version: 15 };
    expect(() => assertRenderable(document, '/cabin.json')).toThrow(/node floor.*version 16.*15|node floor.*15.*version 16/);
  });

  it('refuses a choice with a look-object side below version 16, naming the version and the node', () => {
    const document = posed();
    for (const name of ['floor', 'seat', 'knob', 'front', 'rear', 'filmed', 'trim']) {
      nodeAt(document, [name]).color = name === 'trim' ? null : '#112233';
    }
    nodeAt(document, ['trim', 'glass']).color = '#112233';
    for (const version of [14, 15]) {
      expect(() => assertRenderable({ ...document, version }, '/cabin.json'),
        `version ${version}`).toThrow(new RegExp(`node lens.*(version 16.*${version}|${version}.*version 16)`));
    }
    // The same document at 16 is read.
    expect(() => assertRenderable({ ...document, version: 16 }, '/cabin.json')).not.toThrow();
  });

  it.each([
    ['metallic 2', { ...CHROME, metallic: 2 }],
    ['roughness below 0', { ...CHROME, roughness: -0.1 }],
    ['transmission above 1', { ...GLASS, transmission_weight: 1.5 }],
    ['a colour of eight digits', { ...GLASS, base_color: '#5c7b8940' }],
    ['a colour of three digits', { ...GLASS, base_color: '#fff' }],
    ['a colour that is not hex', { ...GLASS, base_color: 'glass' }],
    ['a fifth key', { ...GLASS, ior: 1.5 }],
    ['a missing key', { base_color: '#eef3f2', metallic: 0, roughness: 0.5 }],
    ['a number written as text', { ...GLASS, roughness: '0.5' }],
    ['a boolean', { ...GLASS, metallic: false }],
    ['an array', [GLASS]],
  ])('refuses a malformed look before rendering, naming the node: %s', (_name, look) => {
    const document = posed();
    nodeAt(document, ['knob']).color = look as never;
    expect(() => assertRenderable(document, '/cabin.json')).toThrow(/node knob/);
  });

  it.each([
    ['a malformed look side', { when: 'switch', on: { ...GLASS, metallic: 2 }, off: '#112233' }],
    ['a side of three digits', { when: 'switch', on: '#fff', off: GLASS }],
    ['a missing side', { when: 'switch', on: GLASS }],
    ['a condition that is not text', { when: 1, on: GLASS, off: '#112233' }],
  ])('refuses a malformed choice of looks, naming the node: %s', (_name, color) => {
    const document = posed();
    nodeAt(document, ['knob']).color = color as never;
    expect(() => assertRenderable(document, '/cabin.json')).toThrow(/node knob/);
  });

  it('reads the condition of a choice only, never of a look', () => {
    // A look object carries no `when`: the walk that notes every
    // expression's names reads a choice's condition alone.
    const document = posed();
    nodeAt(document, ['knob']).color = { when: 'missing.input', on: CHROME, off: PAINT } as never;
    expect(() => assertRenderable(document, '/cabin.json')).toThrow(/missing.input/);
    expect(() => assertRenderable(posed(), '/cabin.json')).not.toThrow();
  });
});

describe('the look a part shows (Decision 5)', () => {
  it('draws each part of the scratch model in its published look', async () => {
    const { tree } = await mounted();
    const looks = (receipt as any).documents.posed.looks as Record<string, unknown>;
    for (const [qualified, published] of Object.entries(looks)) {
      const path = qualified.split('/').slice(1);
      const node = tree.requirePath(path);
      const mesh = meshOf(node);
      if (mesh === undefined) continue;
      // The published look, or the nearest ancestor's: the whole look.
      let own: any = published;
      for (let up = path.length - 1; own === null && up >= 0; up -= 1) {
        own = looks[['Cabin', ...path.slice(0, up)].join('/')] ?? null;
      }
      if (own !== null && typeof own === 'object' && 'when' in own) own = own.off;
      const values = drawnValues(mesh.material as THREE.Material);
      if (own === null) {
        expect(values.type, qualified).toBe('MeshNormalMaterial');
      } else if (typeof own === 'string') {
        expect(values, qualified).toMatchObject({ color: own.slice(1), metalness: 0.1, roughness: 0.6, transparent: false });
      } else {
        expect(values, qualified).toMatchObject({
          color: own.base_color.slice(1), metalness: own.metallic, roughness: own.roughness,
          transparent: own.transmission_weight > 0, depthWrite: !(own.transmission_weight > 0),
        });
        expect(values.opacity, qualified).toBeCloseTo(1 - 0.9 * own.transmission_weight, 12);
      }
    }
    tree.dispose();
  });

  it('gives a part that publishes no look its nearest ancestor\'s whole look', async () => {
    const { tree } = await mounted();
    const panel = drawnValues(meshOf(tree.requirePath(['trim', 'panel'])).material as THREE.Material);
    expect(panel).toMatchObject({ color: '5288a4', metalness: 0, roughness: 0.3, transparent: false });
    // A see-through look is inherited whole.
    const document = posed();
    nodeAt(document, ['trim']).color = GLASS as never;
    const glassy = await mounted(document);
    expect(drawnValues(meshOf(glassy.tree.requirePath(['trim', 'panel'])).material as THREE.Material))
      .toMatchObject({ color: 'eef3f2', metalness: 0, roughness: 0.5, transparent: true, depthWrite: false });
    expect(glassy.tree.assembly().children.find((one: any) => one.name === 'trim')
      .children.find((one: any) => one.name === 'panel').color).toBe('#eef3f2');
    tree.dispose(); glassy.tree.dispose();
  });

  it('keeps the whole inherited look through a republish', async () => {
    const document = posed();
    nodeAt(document, ['trim']).color = GLASS as never;
    const { tree, table } = await mounted(document);
    const panel = meshOf(tree.requirePath(['trim', 'panel']));
    await tree.reconcile(posed().root, '/', null, table);
    expect(drawnValues(meshOf(tree.requirePath(['trim', 'panel'])).material as THREE.Material))
      .toMatchObject({ color: '5288a4', metalness: 0, roughness: 0.3, transparent: false });
    await tree.reconcile(document.root, '/', null, table);
    expect(meshOf(tree.requirePath(['trim', 'panel']))).toBe(panel);
    expect(drawnValues(panel.material as THREE.Material))
      .toMatchObject({ color: 'eef3f2', roughness: 0.5, transparent: true, depthWrite: false });
    tree.dispose();
  });

  it("publishes a part's base colour as its assembly colour, a string or null", async () => {
    const { tree } = await mounted();
    const assembly = tree.assembly();
    const colour = (path: string[]) => {
      let node = assembly;
      for (const name of path) node = node.children.find((child: any) => child.name === name);
      return node.color;
    };
    expect(colour([])).toBeNull();
    expect(colour(['knob'])).toBe('#e1e5de');
    expect(colour(['front'])).toBe('#eef3f2');
    expect(colour(['filmed'])).toBe('#20242a');
    expect(colour(['legacy'])).toBe('#5b6770');
    expect(colour(['bare'])).toBeNull();
    expect(colour(['lamp', 'lens'])).toBe('#eef3f2');
    tree.dispose();
  });

  it("switches the lamp's lens between see-through and lit on the same body", async () => {
    const { tree, scope } = await mounted();
    const lens = tree.requirePath(['lamp', 'lens']);
    const mesh = meshOf(lens), place = placeOf(mesh), geometry = mesh.geometry;
    const colour = () => tree.assembly().children.find((one: any) => one.name === 'lamp').children[0].color;
    const sequence = (receipt as any).lens.sequence as Array<{ switch: number; color: any }>;
    for (const step of sequence) {
      tree.update(scope({ switch: step.switch }), changed('switch'));
      const lit = typeof step.color === 'string';
      expect(meshOf(lens)).toBe(mesh);
      expect(placeOf(mesh)).toBe(place);
      expect(mesh.geometry).toBe(geometry);
      expect(colour()).toBe(lit ? step.color : step.color.base_color);
      expect(drawnValues(mesh.material as THREE.Material)).toMatchObject(lit
        ? { color: 'ffe684', metalness: 0.1, roughness: 0.6, transparent: false, opacity: 1, depthWrite: true }
        : { color: 'eef3f2', metalness: 0, roughness: 0.5, transparent: true, depthWrite: false });
    }
    tree.dispose();
  });

  it.each([
    ['metalness', { ...PAINT, metallic: 1 }, { metalness: 1 }],
    ['roughness', { ...PAINT, roughness: 0.9 }, { roughness: 0.9 }],
    ['transmission', { ...PAINT, transmission_weight: 1 }, { transparent: true, depthWrite: false }],
    ['colour', { ...PAINT, base_color: '#5288a5' }, { color: '5288a5' }],
  ])('switches between two looks that differ only in %s', async (_field, on, shown) => {
    const document = posed();
    nodeAt(document, ['knob']).color = { when: 'switch', on, off: PAINT } as never;
    const { tree, scope } = await mounted(document);
    const knob = meshOf(tree.requirePath(['knob']));
    expect(drawnValues(knob.material as THREE.Material)).toMatchObject({ color: '5288a4', metalness: 0, roughness: 0.3, transparent: false });
    tree.update(scope({ switch: 1 }), changed('switch'));
    expect(drawnValues(knob.material as THREE.Material)).toMatchObject(shown);
    tree.update(scope({ switch: 0 }), changed('switch'));
    expect(drawnValues(knob.material as THREE.Material)).toMatchObject({ color: '5288a4', metalness: 0, roughness: 0.3, transparent: false });
    tree.dispose();
  });

  it('chooses the off look for a finite zero and refuses a non-finite condition', () => {
    // No coat and no sheen (OpenSpec `draw-a-coat-and-a-sheen`).
    const NONE = { coat: 0, coatRoughness: 0.03, sheen: 0, sheenRoughness: 0.5, sheenColor: '#ffffff' };
    const choice = { when: 'switch', on: CHROME, off: GLASS };
    const table = bindingTable({ drivers: {}, bindings: [] } as unknown as Manifest, '/m.json');
    const scope = (value: number) => clockedScope({ switch: value }, 0, table);
    expect(C.resolveLook(choice, scope(0), 'knob')).toEqual({ color: '#eef3f2', metalness: 0, roughness: 0.5, transmission: 1, ...NONE });
    expect(C.resolveLook(choice, scope(-2), 'knob')).toEqual({ color: '#e1e5de', metalness: 1, roughness: 0.05, transmission: 0, ...NONE });
    expect(C.initialLook(choice)).toEqual({ color: '#eef3f2', metalness: 0, roughness: 0.5, transmission: 1, ...NONE });
    expect(C.initialLook(GLASS)).toEqual({ color: '#eef3f2', metalness: 0, roughness: 0.5, transmission: 1, ...NONE });
    expect(C.initialLook('#112233')).toEqual({ color: '#112233', metalness: 0.1, roughness: 0.6, transmission: 0, ...NONE });
    expect(C.initialLook(null)).toBeNull();
    expect(() => C.resolveLook({ when: 'sqrt(-1 - switch)', on: CHROME, off: GLASS }, scope(0), 'knob'))
      .toThrow(/knob.*color/);
  });

  it('updates a part in a look object whatever the change, reading no condition from it', async () => {
    const { tree, scope } = await mounted();
    expect(tree.animated).toBe(false);
    tree.update(scope({ switch: 1 }));
    tree.update(scope({ switch: 0 }), { time: true, drivers: new Set(['switch']) });
    expect(drawnValues(meshOf(tree.requirePath(['knob'])).material as THREE.Material)).toMatchObject({ metalness: 1 });
    tree.dispose();
  });

  it('a flexible part switches between see-through and opaque on the same body', async () => {
    const document: Manifest = {
      format: 'machinome-export', version: 16, animation: { fps: 30, frames: 360 },
      drivers: { powered: { default: 0, range: null, unit: null, scale: null, dtype: null } },
      root: { name: 'root', type: 'assembly', operations: [],
        color: { when: 'powered', on: CHROME, off: GLASS },
        children: [{ name: 'spring', type: 'part', color: null, operations: [], flexible: {
          tech: 'molejo', params: { height: '(20 + powered)' }, spec: {
            molejo: '0.1', profile: { type: 'circle', radius: 1 },
            path: [{ type: 'helix', radius: 4, turns: 2, height: { param: 'height' } }],
            loop: false, tessellation: { path: 24, profile: 8 },
          },
        } }] },
    } as unknown as Manifest;
    expect(() => assertRenderable(document, '/spring.json')).not.toThrow();
    const table = bindingTable(document, '/spring.json');
    const tree = new T.WidgetTree(document.root, '/', null, table, undefined, new MaterialPresentation());
    await tree.loaded;
    const scope = (powered: number) => clockedScope({ powered }, 0, table);
    tree.update(scope(0));
    const spring = meshOf(tree.children[0]), place = placeOf(spring);
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ color: 'eef3f2', transparent: true, depthWrite: false });
    expect((spring.material as THREE.MeshStandardMaterial).flatShading).toBe(true);
    tree.update(scope(1), changed('powered'));
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ color: 'e1e5de', metalness: 1, transparent: false, depthWrite: true });
    tree.update(scope(0), changed('powered'));
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ color: 'eef3f2', transparent: true });
    expect(meshOf(tree.children[0])).toBe(spring);
    expect(placeOf(spring)).toBe(place);
    // Republished with no look, then with a see-through look again: the
    // same body takes the normal material and the look back.
    const none = structuredClone(document);
    none.root.color = null;
    await tree.reconcile(none.root, '/', null, table);
    expect(meshOf(tree.children[0])).toBe(spring);
    expect(spring.material).toBeInstanceOf(THREE.MeshNormalMaterial);
    const glass = structuredClone(document);
    glass.root.color = GLASS as never;
    await tree.reconcile(glass.root, '/', null, table);
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ color: 'eef3f2', transparent: true, depthWrite: false });
    tree.dispose();
  });
});
