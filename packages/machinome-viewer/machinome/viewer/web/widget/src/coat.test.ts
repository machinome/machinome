/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A part's coat and sheen (OpenSpec `draw-a-coat-and-a-sheen`, design
// Decisions 1 to 5). In a document of the one form, version 17, a look
// object may carry, beside its four keys, a coat's `coat_weight` and `coat_roughness`, a sheen's
// `sheen_weight`, `sheen_roughness` and `sheen_tint`, or both. A look
// with a coat or a sheen is drawn on three.js's physical material; every
// other look on the standard material it was drawn on before. The
// documents read here are the framework's scratch model of the Pobeda
// car's surfaces, exported as `tests/fixtures/coat/` and never patched: a
// test that needs another version or a malformed look changes a copy in
// memory.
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

import * as colorModule from './color';
import * as treeModule from './tree';
import * as flexibleModule from './flexible';
import {
  DIM_FACTOR, GHOST_OPACITY, HOVER_EMISSIVE, MaterialPresentation, placeOf,
} from './presentation';
import { assertRenderable } from './viewer';
import { bindingTable } from './bindings';
import { bankScope } from './runtime/pose';
import type { Manifest, ManifestNode } from './types';
import posedFixture from '../../../../../tests/fixtures/coat/posed/manifest.json';
import countingFixture from '../../../../../tests/fixtures/coat/counting/manifest.json';
import receipt from '../../../../../tests/fixtures/coat/receipt.json';

const C = colorModule as any;
const T = treeModule as any;
const F = flexibleModule as any;

const MATT = { base_color: '#5288a4', metallic: 0.15, roughness: 0.27, transmission_weight: 0 };
const LACQUER = { ...MATT, coat_weight: 0.5, coat_roughness: 0.03 };
const FELT = { base_color: '#e1caa4', metallic: 0, roughness: 0.88, transmission_weight: 0 };
const VELVET = { ...FELT, sheen_weight: 1, sheen_roughness: 0.5, sheen_tint: '#ffffff' };
const SATIN = {
  base_color: '#7c4f35', metallic: 0, roughness: 0.62, transmission_weight: 0,
  coat_weight: 0.3, coat_roughness: 0.1, sheen_weight: 0.6, sheen_roughness: 0.3, sheen_tint: '#ffd8b0',
};
const COATED_GLASS = {
  base_color: '#a3c4cc', metallic: 0, roughness: 0.09, transmission_weight: 0.91,
  coat_weight: 0.5, coat_roughness: 0.03,
};

/** The layers a look has when it publishes none: Blender's defaults. */
const NO_LAYERS = { coat: 0, coatRoughness: 0.03, sheen: 0, sheenRoughness: 0.5, sheenColor: '#ffffff' };

/** The scratch model's posed document, a fresh copy. */
const posed = (): Manifest => structuredClone(posedFixture) as unknown as Manifest;

/** The node at `path` of a document's tree. */
function nodeAt(document: Manifest, path: string[]): ManifestNode {
  let node = document.root;
  for (const name of path) node = node.children!.find((child) => child.name === name)!;
  return node;
}

/** The posed document at `version` with every node's colour a plain
 * string but the one at `path`, which shows `color`. */
function only(path: string[], color: unknown, version: number): Manifest {
  const document = posed();
  const plain = (node: ManifestNode) => {
    node.color = '#112233';
    node.children?.forEach(plain);
  };
  plain(document.root);
  document.root.color = null;
  nodeAt(document, path).color = color as never;
  return { ...document, version };
}

/** Every value a coat, a sheen or a look sets, as plain numbers. */
function drawnValues(material: THREE.Material) {
  const physical = material as THREE.MeshPhysicalMaterial;
  return {
    type: material.type,
    physical: material instanceof THREE.MeshPhysicalMaterial,
    color: physical.color?.getHexString(),
    emissive: physical.emissive?.getHex(),
    metalness: physical.metalness,
    roughness: physical.roughness,
    clearcoat: physical.clearcoat,
    clearcoatRoughness: physical.clearcoatRoughness,
    sheen: physical.sheen,
    sheenRoughness: physical.sheenRoughness,
    sheenColor: physical.sheenColor?.getHexString(),
    transparent: material.transparent,
    opacity: material.opacity,
    depthWrite: material.depthWrite,
    flatShading: (material as THREE.MeshStandardMaterial).flatShading,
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
function made(kind: unknown, published: unknown, owner = new MaterialPresentation()): THREE.Material {
  return owner.mesh(new THREE.BufferGeometry(), kind as never, C.initialLook(published)).material as THREE.Material;
}

const meshOf = (node: { group: THREE.Group }) =>
  node.group.children.find((child) => child instanceof THREE.Mesh) as THREE.Mesh;

async function mounted(document: Manifest = posed()) {
  const table = bindingTable(document, '/showroom.json');
  const owner = new MaterialPresentation();
  const tree = new T.WidgetTree(document.root, '/', null, table, undefined, owner);
  await tree.loaded;
  const scope = (bank: Record<string, number>) => bankScope(bank, 0, table);
  tree.update(scope({ switch: 0 }));
  return { tree, owner, table, scope };
}

const changed = (id: string) => ({ time: false, drivers: new Set([id]) });

// ---------------------------------------------------------------------
// Design Decision 1: a look carries its coat and its sheen.

describe('the look of a coat and a sheen (Decision 1)', () => {
  it('gives a string and a four-key look the defaults of no coat and no sheen', () => {
    expect(C.initialLook('#112233')).toEqual({
      color: '#112233', metalness: 0.1, roughness: 0.6, transmission: 0, ...NO_LAYERS,
    });
    expect(C.initialLook(MATT)).toEqual({
      color: '#5288a4', metalness: 0.15, roughness: 0.27, transmission: 0, ...NO_LAYERS,
    });
    expect(C.plainLook('#445566')).toEqual({
      color: '#445566', metalness: 0.1, roughness: 0.6, transmission: 0, ...NO_LAYERS,
    });
  });

  it("gives a coated look its coat's two and a sheened look its sheen's three", () => {
    expect(C.initialLook(LACQUER)).toEqual({
      color: '#5288a4', metalness: 0.15, roughness: 0.27, transmission: 0,
      ...NO_LAYERS, coat: 0.5, coatRoughness: 0.03,
    });
    expect(C.initialLook({ ...FELT, sheen_weight: 0.4, sheen_roughness: 0.2, sheen_tint: '#aabbcc' })).toEqual({
      color: '#e1caa4', metalness: 0, roughness: 0.88, transmission: 0,
      ...NO_LAYERS, sheen: 0.4, sheenRoughness: 0.2, sheenColor: '#aabbcc',
    });
    expect(C.initialLook(SATIN)).toEqual({
      color: '#7c4f35', metalness: 0, roughness: 0.62, transmission: 0,
      coat: 0.3, coatRoughness: 0.1, sheen: 0.6, sheenRoughness: 0.3, sheenColor: '#ffd8b0',
    });
  });

  it('chooses the side of a choice with its coat and its sheen', () => {
    const table = bindingTable({ drivers: {}, bindings: [] } as unknown as Manifest, '/m.json');
    const scope = (value: number) => bankScope({ switch: value }, 0, table);
    const choice = { when: 'switch', on: SATIN, off: MATT };
    expect(C.resolveLook(choice, scope(1), 'shade')).toEqual({
      color: '#7c4f35', metalness: 0, roughness: 0.62, transmission: 0,
      coat: 0.3, coatRoughness: 0.1, sheen: 0.6, sheenRoughness: 0.3, sheenColor: '#ffd8b0',
    });
    expect(C.resolveLook(choice, scope(0), 'shade')).toEqual({
      color: '#5288a4', metalness: 0.15, roughness: 0.27, transmission: 0, ...NO_LAYERS,
    });
  });

  it.each([
    ['coat', { ...SATIN, coat_weight: 0.31 }],
    ['coat roughness', { ...SATIN, coat_roughness: 0.11 }],
    ['sheen', { ...SATIN, sheen_weight: 0.61 }],
    ['sheen roughness', { ...SATIN, sheen_roughness: 0.31 }],
    ['sheen tint', { ...SATIN, sheen_tint: '#ffd8b1' }],
  ])('tells two looks that differ only in %s apart, and keys them apart', (_field, other) => {
    expect(C.sameLook(C.initialLook(SATIN), C.initialLook(other))).toBe(false);
    expect(C.sameLook(C.initialLook(SATIN), C.initialLook({ ...SATIN }))).toBe(true);
    const owner = new MaterialPresentation();
    expect(made(T.RIGID, SATIN, owner)).not.toBe(made(T.RIGID, other, owner));
    expect(owner.counts().appearances.map((appearance) => appearance.users)).toEqual([1, 1]);
    expect(made(T.RIGID, SATIN, owner)).toBe(made(T.RIGID, { ...SATIN }, owner));
  });

  it('keys a coated and an uncoated look of one colour apart', () => {
    const owner = new MaterialPresentation();
    expect(made(T.RIGID, LACQUER, owner)).not.toBe(made(T.RIGID, MATT, owner));
    expect(made(F.FLEXIBLE, VELVET, owner)).not.toBe(made(F.FLEXIBLE, FELT, owner));
  });

  it('reads the tint as sRGB, as the base colour is read', () => {
    const material = made(T.RIGID, SATIN) as THREE.MeshPhysicalMaterial;
    expect(material.sheenColor.equals(new THREE.Color('#ffd8b0'))).toBe(true);
    expect(material.sheenColor.getHexString()).toBe('ffd8b0');
  });
});

// ---------------------------------------------------------------------
// Design Decision 2: the physical material for a coat or a sheen, the
// standard one otherwise.

describe('the material of a coat or a sheen (Decision 2)', () => {
  it('makes a string and a four-key look the very standard material they made before', () => {
    for (const [kind, flat] of [[T.RIGID, true], [F.FLEXIBLE, true]] as const) {
      for (const [published, hex, metalness, roughness] of [
        ['#5b6770', '#5b6770', 0.1, 0.6], [MATT, '#5288a4', 0.15, 0.27],
      ] as const) {
        const material = made(kind, published);
        expect(material).toBeInstanceOf(THREE.MeshStandardMaterial);
        expect(material).not.toBeInstanceOf(THREE.MeshPhysicalMaterial);
        const before = new THREE.MeshStandardMaterial({
          color: new THREE.Color(hex), metalness, roughness,
        });
        before.flatShading = flat;
        expect(props(material), `${kind.name} ${JSON.stringify(published)}`).toBe(props(before));
      }
    }
    expect(T.materialForLook(C.initialLook(MATT))).not.toBeInstanceOf(THREE.MeshPhysicalMaterial);
  });

  it('makes a look whose weights are 0 the standard material of its four', () => {
    const idle = { ...MATT, coat_weight: 0, coat_roughness: 0.2, sheen_weight: 0, sheen_roughness: 0.1, sheen_tint: '#000000' };
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      const material = made(kind, idle);
      expect(material).not.toBeInstanceOf(THREE.MeshPhysicalMaterial);
      expect(props(material)).toBe(props(made(kind, MATT)));
    }
  });

  it("draws a coated look on the physical material at the look's coat", () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      expect(drawnValues(made(kind, LACQUER)), kind.name).toEqual({
        type: 'MeshPhysicalMaterial', physical: true, color: '5288a4', emissive: 0,
        metalness: 0.15, roughness: 0.27, clearcoat: 0.5, clearcoatRoughness: 0.03,
        sheen: 0, sheenRoughness: 0.5, sheenColor: 'ffffff',
        transparent: false, opacity: 1, depthWrite: true, flatShading: true,
      });
    }
    expect(T.materialForLook(C.initialLook(LACQUER))).toBeInstanceOf(THREE.MeshPhysicalMaterial);
  });

  it("draws a sheened look on the physical material at the look's sheen, white by default", () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      expect(drawnValues(made(kind, VELVET)), kind.name).toMatchObject({
        physical: true, color: 'e1caa4', metalness: 0, roughness: 0.88,
        clearcoat: 0, sheen: 1, sheenRoughness: 0.5, sheenColor: 'ffffff', flatShading: true,
      });
      expect(drawnValues(made(kind, SATIN)), kind.name).toMatchObject({
        physical: true, clearcoat: 0.3, clearcoatRoughness: 0.1,
        sheen: 0.6, sheenRoughness: 0.3, sheenColor: 'ffd8b0',
      });
    }
  });

  it('never leaves the sheen at three.js\'s black tint', () => {
    expect(new THREE.MeshPhysicalMaterial().sheenColor.getHex()).toBe(0);
    const velvet = made(T.RIGID, VELVET) as THREE.MeshPhysicalMaterial;
    expect(velvet.sheenColor.getHex()).toBe(0xffffff);
  });

  it('draws a coated glass see-through on the physical material', () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      const values = drawnValues(made(kind, COATED_GLASS));
      expect(values, kind.name).toMatchObject({
        physical: true, color: 'a3c4cc', clearcoat: 0.5, clearcoatRoughness: 0.03,
        transparent: true, depthWrite: false,
      });
      expect(values.opacity).toBeCloseTo(1 - 0.9 * 0.91, 12);
      expect((made(kind, COATED_GLASS) as THREE.MeshPhysicalMaterial).transmission).toBe(0);
    }
  });

  it("keeps a marking's own plain material whatever look it is handed", () => {
    const owner = new MaterialPresentation();
    const look = C.initialLook(SATIN);
    const decal = owner.mesh(new THREE.BufferGeometry(), T.MARKING, look).material as THREE.Material;
    expect(decal).not.toBeInstanceOf(THREE.MeshPhysicalMaterial);
    expect(props(decal)).toBe(props(T.markingMaterial('#7c4f35')));
  });
});

// ---------------------------------------------------------------------
// Design Decision 3: admission in the one form, version 17.

describe('a document of the one form (Decision 3)', () => {
  /** The refusal of a key set, naming the node and the keys it has. */
  const keys = (names: string) =>
    new RegExp(`node enamel: color .*not \\{${names}\\}`);

  it.each([
    ['posed', posedFixture],
    ['counting', countingFixture],
  ])('reads the standard-produced %s document with its machine', (_name, raw) => {
    const document = structuredClone(raw) as unknown as Manifest;
    expect(document.version).toBe(17);
    const loaded = assertRenderable(document, '/showroom.json');
    expect(loaded.machine).not.toBeNull();
  });

  it.each([
    ['a coat', LACQUER],
    ['a sheen', VELVET],
    ['both', SATIN],
  ])('reads %s at version 17 and refuses it at 16 by the version, before its looks are read', (_name, look) => {
    expect(() => assertRenderable(only(['enamel'], look, 16), '/showroom.json'))
      .toThrow(/version 16.*17/);
    expect(() => assertRenderable(only(['enamel'], look, 17), '/showroom.json')).not.toThrow();
  });

  it('reads a choice with a coated side at version 17 and refuses it at 16 by the version', () => {
    const choice = { when: '_b0', on: LACQUER, off: MATT };
    expect(() => assertRenderable(only(['lamp', 'shade'], choice, 16), '/showroom.json'))
      .toThrow(/version 16.*17/);
    expect(() => assertRenderable(only(['lamp', 'shade'], { ...choice, on: MATT, off: VELVET }, 16), '/showroom.json'))
      .toThrow(/version 16.*17/);
    expect(() => assertRenderable(only(['lamp', 'shade'], choice, 17), '/showroom.json')).not.toThrow();
  });

  it('reads at version 17 each of the four sets of keys, a weight of 0 included', () => {
    for (const look of [
      MATT, LACQUER, VELVET, SATIN, COATED_GLASS, '#112233',
      { ...MATT, coat_weight: 0, coat_roughness: 0 },
      { ...FELT, sheen_weight: 0, sheen_roughness: 1, sheen_tint: '#000000' },
      { ...LACQUER, coat_weight: 1, coat_roughness: 1 },
    ]) {
      expect(() => assertRenderable(only(['enamel'], look, 17), '/showroom.json'), JSON.stringify(look))
        .not.toThrow();
    }
  });

  it.each([
    ['coat_weight alone', { ...MATT, coat_weight: 0.5 }, keys('base_color, coat_weight, metallic, roughness, transmission_weight')],
    ['coat_roughness alone', { ...MATT, coat_roughness: 0.03 }, keys('base_color, coat_roughness, metallic, roughness, transmission_weight')],
    ['a sheen without its tint', { ...FELT, sheen_weight: 1, sheen_roughness: 0.5 }, keys('base_color, metallic, roughness, sheen_roughness, sheen_weight, transmission_weight')],
    ['a sheen without its roughness', { ...FELT, sheen_weight: 1, sheen_tint: '#ffffff' }, keys('base_color, metallic, roughness, sheen_tint, sheen_weight, transmission_weight')],
    ['a key no look has', { ...LACQUER, coat_ior: 1.5 }, keys('base_color, coat_ior, coat_roughness, coat_weight, metallic, roughness, transmission_weight')],
    ['a coat with a fifth key of the four', { ...LACQUER, ior: 1.5 }, keys('base_color, coat_roughness, coat_weight, ior, metallic, roughness, transmission_weight')],
    ['sheen_tint white', { ...VELVET, sheen_tint: 'white' }, /node enamel.*sheen_tint.*white/],
    ['sheen_tint of three digits', { ...VELVET, sheen_tint: '#fff' }, /node enamel.*sheen_tint/],
    ['sheen_tint as a number', { ...VELVET, sheen_tint: 0xffffff }, /node enamel.*sheen_tint/],
    ['coat_roughness 2', { ...LACQUER, coat_roughness: 2 }, /node enamel.*coat_roughness.*2/],
    ['coat_weight below 0', { ...LACQUER, coat_weight: -0.1 }, /node enamel.*coat_weight/],
    ['sheen_weight above 1', { ...VELVET, sheen_weight: 1.5 }, /node enamel.*sheen_weight/],
    ['sheen_roughness as text', { ...VELVET, sheen_roughness: '0.5' }, /node enamel.*sheen_roughness/],
    ['coat_weight not finite', { ...LACQUER, coat_weight: null }, /node enamel.*coat_weight/],
  ])('refuses a malformed coat or sheen at version 17, naming the node: %s', (_name, look, message) => {
    expect(() => assertRenderable(only(['enamel'], look, 17), '/showroom.json')).toThrow(message);
  });

  it('refuses a malformed coated side of a choice at version 17', () => {
    const choice = { when: '_b0', on: { ...LACQUER, coat_roughness: 2 }, off: MATT };
    expect(() => assertRenderable(only(['lamp', 'shade'], choice, 17), '/showroom.json'))
      .toThrow(/node shade.*on side.*coat_roughness/);
  });

  it('refuses a coat in a document of a version before 16 by the version', () => {
    expect(() => assertRenderable(only(['enamel'], LACQUER, 15), '/showroom.json'))
      .toThrow(/version 15.*17/);
  });
});

// ---------------------------------------------------------------------
// Design Decision 4: the overlays on a coated or sheened part.

describe('the overlays on a coated or sheened part (Decision 4)', () => {
  function layers(material: THREE.Material) {
    const physical = material as THREE.MeshPhysicalMaterial;
    return {
      physical: material instanceof THREE.MeshPhysicalMaterial,
      clearcoat: physical.clearcoat, clearcoatRoughness: physical.clearcoatRoughness,
      sheen: physical.sheen, sheenRoughness: physical.sheenRoughness,
      sheenColor: physical.sheenColor?.getHex(),
    };
  }

  it("hovers and highlights it in the overlay's emissive, its coat and sheen kept", () => {
    for (const kind of [T.RIGID, F.FLEXIBLE]) {
      const owner = new MaterialPresentation();
      const satin = owner.mesh(new THREE.BufferGeometry(), kind, C.initialLook(SATIN));
      const plain = satin.material as THREE.MeshPhysicalMaterial;
      const coat = layers(plain);
      expect(coat).toEqual({
        physical: true, clearcoat: 0.3, clearcoatRoughness: 0.1, sheen: 0.6, sheenRoughness: 0.3,
        sheenColor: new THREE.Color('#ffd8b0').getHex(),
      });
      owner.setHover([satin]);
      expect(satin.material).not.toBe(plain);
      expect(layers(satin.material as THREE.Material)).toEqual(coat);
      expect(drawnValues(satin.material as THREE.Material)).toMatchObject({
        emissive: HOVER_EMISSIVE, color: '7c4f35', transparent: false, opacity: 1, depthWrite: true,
      });
      owner.setHover([]);
      expect(satin.material).toBe(plain);
      owner.setHighlight({ lit: [satin], others: [], color: '#00ff00', mode: 'keep' });
      expect(layers(satin.material as THREE.Material)).toEqual(coat);
      expect(drawnValues(satin.material as THREE.Material)).toMatchObject({ emissive: 0x00ff00, color: '7c4f35' });
      owner.setHighlight(null);
      expect(satin.material).toBe(plain);
    }
  });

  it('dims and ghosts it in its colour and opacity, its coat and sheen kept', () => {
    const owner = new MaterialPresentation();
    const lit = owner.mesh(new THREE.BufferGeometry(), T.RIGID, C.initialLook(MATT));
    const lacquer = owner.mesh(new THREE.BufferGeometry(), T.RIGID, C.initialLook(LACQUER));
    const velvet = owner.mesh(new THREE.BufferGeometry(), T.RIGID, C.initialLook(VELVET));
    const plains = [lacquer.material, velvet.material] as THREE.MeshPhysicalMaterial[];
    const coats = plains.map(layers);
    expect(coats).toEqual([
      { physical: true, clearcoat: 0.5, clearcoatRoughness: 0.03, sheen: 0, sheenRoughness: 0.5, sheenColor: 0xffffff },
      { physical: true, clearcoat: 0, clearcoatRoughness: 0.03, sheen: 1, sheenRoughness: 0.5, sheenColor: 0xffffff },
    ]);
    owner.setHighlight({ lit: [lit], others: [lacquer, velvet], color: '#00ff00', mode: 'dim' });
    [lacquer, velvet].forEach((mesh, index) => {
      const material = mesh.material as THREE.MeshPhysicalMaterial;
      expect(material).not.toBe(plains[index]);
      expect(layers(material)).toEqual(coats[index]);
      expect(material.color.r).toBeCloseTo(plains[index].color.r * DIM_FACTOR, 12);
      expect(material.color.b).toBeCloseTo(plains[index].color.b * DIM_FACTOR, 12);
      expect(material.emissive.getHex()).toBe(0);
      expect(drawnValues(material)).toMatchObject({ transparent: false, opacity: 1, depthWrite: true });
    });
    owner.setHighlight({ lit: [lit], others: [lacquer, velvet], color: '#00ff00', mode: 'ghost' });
    [lacquer, velvet].forEach((mesh, index) => {
      const material = mesh.material as THREE.MeshPhysicalMaterial;
      expect(layers(material)).toEqual(coats[index]);
      expect(material.color.equals(plains[index].color)).toBe(true);
      expect(drawnValues(material)).toMatchObject({ transparent: true, opacity: GHOST_OPACITY, depthWrite: false });
    });
    owner.setHighlight(null);
    expect([lacquer.material, velvet.material]).toEqual(plains);
    expect(lacquer.material).toBe(plains[0]);
    expect(velvet.material).toBe(plains[1]);
  });

  it('ghosts a coated glass at the lesser of its opacity and the ghost\'s', () => {
    const owner = new MaterialPresentation();
    const lit = owner.mesh(new THREE.BufferGeometry(), T.RIGID, C.initialLook(MATT));
    const glass = owner.mesh(new THREE.BufferGeometry(), T.RIGID, C.initialLook(COATED_GLASS));
    const plain = glass.material;
    expect(layers(plain as THREE.Material)).toMatchObject({ physical: true, clearcoat: 0.5 });
    expect((plain as THREE.Material).opacity).toBeCloseTo(1 - 0.9 * 0.91, 12);
    owner.setHighlight({ lit: [lit], others: [glass], color: '#00ff00', mode: 'ghost' });
    expect(glass.material).not.toBe(plain);
    expect(layers(glass.material as THREE.Material)).toEqual(layers(plain as THREE.Material));
    expect(drawnValues(glass.material as THREE.Material)).toMatchObject({
      transparent: true, opacity: Math.min(1 - 0.9 * 0.91, GHOST_OPACITY), depthWrite: false,
    });
    owner.setHighlight(null);
    expect(glass.material).toBe(plain);
  });
});

// ---------------------------------------------------------------------
// Design Decision 5: a look chosen by state, with a coat on one side.

describe('a look chosen by state, with a coat or a sheen on one side (Decision 5)', () => {
  it('draws each part of the scratch model in its published look', async () => {
    const { tree } = await mounted();
    const looks = (receipt as any).documents.posed.looks as Record<string, any>;
    let checked = 0;
    for (const [qualified, published] of Object.entries(looks)) {
      const path = qualified.split('/').slice(1);
      const mesh = meshOf(tree.requirePath(path));
      if (mesh === undefined) continue;
      let own: any = published;
      for (let up = path.length - 1; own === null && up >= 0; up -= 1) {
        own = looks[['Showroom', ...path.slice(0, up)].join('/')] ?? null;
      }
      if (own !== null && typeof own === 'object' && 'when' in own) own = own.off;
      const values = drawnValues(mesh.material as THREE.Material);
      if (typeof own === 'string') {
        expect(values, qualified).toMatchObject({ physical: false, color: own.slice(1), metalness: 0.1, roughness: 0.6 });
      } else {
        const layered = (own.coat_weight ?? 0) > 0 || (own.sheen_weight ?? 0) > 0;
        expect(values, qualified).toMatchObject({
          physical: layered, color: own.base_color.slice(1), metalness: own.metallic, roughness: own.roughness,
          transparent: own.transmission_weight > 0,
        });
        if (layered) {
          expect(values, qualified).toMatchObject({
            clearcoat: own.coat_weight ?? 0, clearcoatRoughness: own.coat_roughness ?? 0.03,
            sheen: own.sheen_weight ?? 0, sheenRoughness: own.sheen_roughness ?? 0.5,
            sheenColor: (own.sheen_tint ?? '#ffffff').slice(1),
          });
        }
      }
      checked += 1;
    }
    expect(checked).toBe(14);
    tree.dispose();
  });

  it("gives a part that declares nothing its assembly's whole lacquer", async () => {
    const { tree } = await mounted();
    expect(drawnValues(meshOf(tree.requirePath(['bonnet', 'panel'])).material as THREE.Material))
      .toMatchObject({ physical: true, color: '5288a4', clearcoat: 0.5, clearcoatRoughness: 0.03 });
    tree.dispose();
  });

  it("switches the lamp's shade and cushion on the same bodies, keeping their places", async () => {
    const { tree, scope } = await mounted();
    const shade = meshOf(tree.requirePath(['lamp', 'shade']));
    const cushion = meshOf(tree.requirePath(['lamp', 'cushion']));
    const places = [placeOf(shade), placeOf(cushion)];
    const geometries = [shade.geometry, cushion.geometry];
    const colour = (name: string) => tree.assembly().children.find((one: any) => one.name === 'lamp')
      .children.find((one: any) => one.name === name).color;
    const sequence = (receipt as any).lamp.sequence as Array<{ switch: number; shade: any; cushion: any }>;
    expect(sequence.map((step) => step.switch)).toEqual([0, 1, 0]);
    for (const step of [...sequence, sequence[1]]) {
      tree.update(scope({ switch: step.switch }), changed('switch'));
      const on = step.switch > 0.5;
      expect(meshOf(tree.requirePath(['lamp', 'shade']))).toBe(shade);
      expect(meshOf(tree.requirePath(['lamp', 'cushion']))).toBe(cushion);
      expect([placeOf(shade), placeOf(cushion)]).toEqual(places);
      expect([shade.geometry, cushion.geometry]).toEqual(geometries);
      expect(drawnValues(shade.material as THREE.Material)).toMatchObject({
        physical: on, color: '5288a4', metalness: 0.15, roughness: 0.27,
        ...(on ? { clearcoat: step.shade.coat_weight, clearcoatRoughness: step.shade.coat_roughness } : {}),
      });
      expect(drawnValues(cushion.material as THREE.Material)).toMatchObject({
        physical: on, color: 'e1caa4', roughness: 0.88,
        ...(on ? { sheen: step.cushion.sheen_weight, sheenRoughness: 0.5, sheenColor: 'ffffff' } : {}),
      });
      expect(colour('shade')).toBe(step.shade.base_color);
      expect(colour('cushion')).toBe(step.cushion.base_color);
    }
    tree.dispose();
  });

  it.each([
    ['coat', { ...SATIN, coat_weight: 0.31 }, { clearcoat: 0.31 }],
    ['coat roughness', { ...SATIN, coat_roughness: 0.11 }, { clearcoatRoughness: 0.11 }],
    ['sheen', { ...SATIN, sheen_weight: 0.61 }, { sheen: 0.61 }],
    ['sheen roughness', { ...SATIN, sheen_roughness: 0.31 }, { sheenRoughness: 0.31 }],
    ['sheen tint', { ...SATIN, sheen_tint: '#ffd8b1' }, { sheenColor: 'ffd8b1' }],
  ])('switches a part between two looks that differ only in %s', async (_field, on, shown) => {
    const document = posed();
    nodeAt(document, ['enamel']).color = { when: 'switch', on, off: SATIN } as never;
    const { tree, scope } = await mounted(document);
    const enamel = meshOf(tree.requirePath(['enamel']));
    const satin = { clearcoat: 0.3, clearcoatRoughness: 0.1, sheen: 0.6, sheenRoughness: 0.3, sheenColor: 'ffd8b0' };
    expect(drawnValues(enamel.material as THREE.Material)).toMatchObject(satin);
    tree.update(scope({ switch: 1 }), changed('switch'));
    expect(drawnValues(enamel.material as THREE.Material)).toMatchObject({ ...satin, ...shown });
    tree.update(scope({ switch: 0 }), changed('switch'));
    expect(drawnValues(enamel.material as THREE.Material)).toMatchObject(satin);
    tree.dispose();
  });

  it("publishes a coated part's base colour as its assembly colour", async () => {
    const { tree } = await mounted();
    const assembly = tree.assembly();
    const colour = (path: string[]) => {
      let node = assembly;
      for (const name of path) node = node.children.find((child: any) => child.name === name);
      return node.color;
    };
    expect(colour(['lacquered'])).toBe('#5288a4');
    expect(colour(['velvet'])).toBe('#e1caa4');
    expect(colour(['satin'])).toBe('#7c4f35');
    expect(colour(['glass'])).toBe('#a3c4cc');
    expect(colour(['plain'])).toBe('#869093');
    expect(colour(['bonnet', 'panel'])).toBe('#5288a4');
    tree.dispose();
  });

  it('a flexible part switches between a coated and an uncoated look on the same body', async () => {
    const document: Manifest = {
      format: 'machinome-export', version: 17,
      drivers: { powered: { default: 0, range: null, unit: null, scale: null, dtype: null } },
      states: {},
      machine: {
        identity: 'spring', clock: 'time', own: '_own', commits: [], bounds: [],
        limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
        rates: [], plays: [],
      },
      root: { name: 'root', type: 'assembly', operations: [],
        color: { when: 'powered', on: SATIN, off: MATT },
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
    const scope = (powered: number) => bankScope({ powered }, 0, table);
    tree.update(scope(0));
    const spring = meshOf(tree.children[0]), place = placeOf(spring);
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ physical: false, color: '5288a4', flatShading: true });
    tree.update(scope(1), changed('powered'));
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({
      physical: true, color: '7c4f35', clearcoat: 0.3, sheen: 0.6, sheenColor: 'ffd8b0', flatShading: true,
    });
    tree.update(scope(0), changed('powered'));
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ physical: false, color: '5288a4' });
    expect(meshOf(tree.children[0])).toBe(spring);
    expect(placeOf(spring)).toBe(place);
    // Republished with no look, then coated: the same body takes the
    // normal material and the coat.
    const none = structuredClone(document);
    none.root.color = null;
    await tree.reconcile(none.root, '/', null, table);
    expect(spring.material).toBeInstanceOf(THREE.MeshNormalMaterial);
    const coated = structuredClone(document);
    coated.root.color = LACQUER as never;
    await tree.reconcile(coated.root, '/', null, table);
    expect(meshOf(tree.children[0])).toBe(spring);
    expect(drawnValues(spring.material as THREE.Material)).toMatchObject({ physical: true, clearcoat: 0.5, flatShading: true });
    tree.dispose();
  });
});
