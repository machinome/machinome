/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A part's presented look has one owner (OpenSpec `highlight-a-part`,
// design D3, ADR-076). three.js materials are plain objects, so every
// departure and every restore is tested here without WebGL. The owner
// makes the meshes (OpenSpec `share-one-material-per-appearance`, design
// Decision 7, E1); a base the viewer's own kinds cannot make is made by a
// kind declared here, since the look's formulas are relative to it.

import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import {
  DEFAULT_HIGHLIGHT_COLOR, DIM_FACTOR, GHOST_OPACITY, HOVER_EMISSIVE,
  highlightRequest, MaterialKind, MaterialPresentation, placeOf,
} from './presentation';
import * as colorModule from './color';
import { RIGID } from './tree';

function coloured(owner: MaterialPresentation, hex: number,
                  kind: MaterialKind = RIGID): THREE.Mesh {
  return owner.mesh(new THREE.BufferGeometry(), kind, new THREE.Color(hex));
}

function colourless(owner: MaterialPresentation): THREE.Mesh {
  return owner.mesh(new THREE.BufferGeometry(), RIGID, null);
}

/** A kind whose plain material has an emissive of its own. */
function glowing(emissive: number): MaterialKind {
  return {
    name: `glowing ${emissive}`,
    make: (look) => new THREE.MeshStandardMaterial({ color: look?.color, emissive }),
  };
}

/** A kind whose plain material is already transparent at opacity 0.5. */
const GLASS: MaterialKind = {
  name: 'glass',
  make: (look) => new THREE.MeshStandardMaterial({
    color: look?.color, transparent: true, opacity: 0.5,
  }),
};

function standard(mesh: THREE.Mesh): THREE.MeshStandardMaterial {
  return mesh.material as THREE.MeshStandardMaterial;
}

/** Everything the owner may write, as plain numbers. */
function look(mesh: THREE.Mesh) {
  const material = mesh.material as THREE.Material & {
    color?: THREE.Color; emissive?: THREE.Color;
  };
  return {
    color: material.color?.getHex() ?? null,
    emissive: material.emissive?.getHex() ?? null,
    transparent: material.transparent,
    opacity: material.opacity,
    depthWrite: material.depthWrite,
  };
}

const TINT = new THREE.Color(DEFAULT_HIGHLIGHT_COLOR).getHex();

describe('MaterialPresentation', () => {
  it("tints the highlighted meshes' emissive and restores it exactly", () => {
    const owner = new MaterialPresentation();
    const hub = coloured(owner, 0xcc4444, glowing(0x010203));
    const blade = coloured(owner, 0x4477cc);
    const before = [look(hub), look(blade)];
    owner.setHighlight({ lit: [hub], others: [blade], color: '#00ff00', mode: 'keep' });
    expect(standard(hub).emissive.getHex()).toBe(0x00ff00);
    expect(look(blade)).toEqual(before[1]);
    owner.setHighlight(null);
    expect([look(hub), look(blade)]).toEqual(before);
  });

  it("dims the others' colour and leaves the highlighted ones", () => {
    const owner = new MaterialPresentation();
    const hub = coloured(owner, 0xcc4444);
    const blade = coloured(owner, 0x4477cc);
    const base = standard(blade).color.clone();
    owner.setHighlight({ lit: [hub], others: [blade], color: DEFAULT_HIGHLIGHT_COLOR, mode: 'dim' });
    expect(standard(blade).color.r).toBeCloseTo(base.r * DIM_FACTOR);
    expect(standard(blade).color.g).toBeCloseTo(base.g * DIM_FACTOR);
    expect(standard(blade).color.b).toBeCloseTo(base.b * DIM_FACTOR);
    expect(standard(hub).color.getHex()).toBe(0xcc4444);
    expect(standard(hub).emissive.getHex()).toBe(TINT);
    // Applied again, the dim is computed from the base, not compounded.
    owner.setHighlight({ lit: [hub], others: [blade], color: DEFAULT_HIGHLIGHT_COLOR, mode: 'dim' });
    expect(standard(blade).color.r).toBeCloseTo(base.r * DIM_FACTOR);
    owner.setHighlight(null);
    expect(standard(blade).color.getHex()).toBe(0x4477cc);
  });

  it('ghosts the others, including a normal material, and restores transparent, opacity and depthWrite exactly', () => {
    const owner = new MaterialPresentation();
    const hub = coloured(owner, 0xcc4444);
    const blade = coloured(owner, 0x4477cc);
    const glass = coloured(owner, 0x888888, GLASS);
    const plain = colourless(owner);
    const before = [blade, glass, plain].map(look);
    const plains = [blade, glass, plain].map(mesh => mesh.material as THREE.Material);
    const versions = plains.map(material => material.version);
    owner.setHighlight({ lit: [hub], others: [blade, glass, plain], color: '#fff', mode: 'ghost' });
    for (const mesh of [blade, glass, plain]) {
      const material = mesh.material as THREE.Material;
      expect(material.transparent).toBe(true);
      expect(material.depthWrite).toBe(false);
      expect(material.opacity).toBeCloseTo(GHOST_OPACITY);
    }
    // Transparent variants where `transparent` changed, made with it, and
    // the plain materials never written.
    expect(blade.material).not.toBe(plains[0]);
    expect(plain.material).not.toBe(plains[2]);
    expect((glass.material as THREE.Material).transparent).toBe(plains[1].transparent);
    expect(plains.map(material => material.version)).toEqual(versions);
    expect(owner.isGhosted(blade)).toBe(true);
    owner.setHighlight(null);
    expect([blade, glass, plain].map(look)).toEqual(before);
    [blade, glass, plain].forEach((mesh, i) => expect(mesh.material).toBe(plains[i]));
    expect(plains.map(material => material.version)).toEqual(versions);
  });

  it('leaves a normal material untinted and undimmed without throwing', () => {
    const owner = new MaterialPresentation();
    const plain = colourless(owner);
    const other = colourless(owner);
    const before = [look(plain), look(other)];
    owner.setHighlight({ lit: [plain], others: [other], color: '#ff0000', mode: 'dim' });
    owner.setHover([plain, other]);
    expect([look(plain), look(other)]).toEqual(before);
    owner.setHover([]);
    owner.setHighlight(null);
    expect([look(plain), look(other)]).toEqual(before);
  });

  // The four events -- hover, highlight, unhover, restore -- in every
  // order that keeps each pair's own order. The defect ADR-076 names is
  // the second: two writers that each copy what they found.
  const orders: [string, string[]][] = [
    ['hover, highlight, unhover, restore', ['hover', 'highlight', 'unhover', 'restore']],
    ['hover, highlight, restore, unhover', ['hover', 'highlight', 'restore', 'unhover']],
    ['highlight, hover, unhover, restore', ['highlight', 'hover', 'unhover', 'restore']],
    ['highlight, hover, restore, unhover', ['highlight', 'hover', 'restore', 'unhover']],
    ['hover, unhover, highlight, restore', ['hover', 'unhover', 'highlight', 'restore']],
    ['highlight, restore, hover, unhover', ['highlight', 'restore', 'hover', 'unhover']],
  ];
  it.each(orders)('%s leaves the base exactly', (_name, events) => {
    const owner = new MaterialPresentation();
    const dial = coloured(owner, 0x336699, glowing(0x050505));
    const lid = coloured(owner, 0x999999);
    const before = [look(dial), look(lid)];
    for (const event of events) {
      if (event === 'hover') owner.setHover([dial]);
      if (event === 'unhover') owner.setHover([]);
      if (event === 'highlight') {
        owner.setHighlight({ lit: [dial], others: [lid], color: '#00ff00', mode: 'ghost' });
      }
      if (event === 'restore') owner.setHighlight(null);
    }
    expect([look(dial), look(lid)]).toEqual(before);
  });

  it('shows the highlight over a hover and the hover grey once the highlight goes', () => {
    const owner = new MaterialPresentation();
    const dial = coloured(owner, 0x336699);
    owner.setHover([dial]);
    expect(standard(dial).emissive.getHex()).toBe(HOVER_EMISSIVE);
    owner.setHighlight({ lit: [dial], others: [], color: '#00ff00', mode: 'keep' });
    expect(standard(dial).emissive.getHex()).toBe(0x00ff00);
    owner.setHighlight(null);
    expect(standard(dial).emissive.getHex()).toBe(HOVER_EMISSIVE);
    owner.setHover([]);
    expect(standard(dial).emissive.getHex()).toBe(0x000000);
  });

  it('forget writes every base back and a re-applied highlight reaches new meshes', () => {
    const owner = new MaterialPresentation();
    const hub = coloured(owner, 0xcc4444);
    const blade = coloured(owner, 0x4477cc);
    const before = [look(hub), look(blade)];
    owner.setHover([blade]);
    owner.setHighlight({ lit: [hub], others: [blade], color: '#00ff00', mode: 'dim' });
    owner.forget();
    expect([look(hub), look(blade)]).toEqual(before);
    expect(owner.isGhosted(blade)).toBe(false);
    // A stale hover restore after forgetting touches nothing.
    owner.setHover([]);
    expect([look(hub), look(blade)]).toEqual(before);
    const newHub = coloured(owner, 0xcc4444);
    owner.setHighlight({ lit: [newHub], others: [blade], color: '#00ff00', mode: 'keep' });
    expect(standard(newHub).emissive.getHex()).toBe(0x00ff00);
    expect(look(hub)).toEqual(before[0]);
  });

  it('never writes a material no overlay touched', () => {
    const owner = new MaterialPresentation();
    const untouched = coloured(owner, 0x123456);
    const material = standard(untouched);
    const version = material.version;
    owner.setHighlight({ lit: [coloured(owner, 0xffffff)], others: [], color: '#abc', mode: 'ghost' });
    owner.setHighlight(null);
    owner.forget();
    expect(material.version).toBe(version);
    expect(look(untouched).color).toBe(0x123456);
  });

  it('reports ghosted meshes and only those', () => {
    const owner = new MaterialPresentation();
    const hub = coloured(owner, 0xcc4444);
    const blade = coloured(owner, 0x4477cc);
    expect(owner.isGhosted(blade)).toBe(false);
    owner.setHighlight({ lit: [hub], others: [blade], color: '#00ff00', mode: 'dim' });
    expect(owner.isGhosted(blade)).toBe(false);
    owner.setHighlight({ lit: [hub], others: [blade], color: '#00ff00', mode: 'ghost' });
    expect(owner.isGhosted(blade)).toBe(true);
    expect(owner.isGhosted(hub)).toBe(false);
    owner.setHighlight(null);
    expect(owner.isGhosted(blade)).toBe(false);
  });
});

// A part drawn in its look (OpenSpec `draw-a-part-in-its-material`,
// design Decision 3): an appearance is keyed by its kind and its whole
// look, and every overlay is computed from a see-through plain material's
// own values. Read through the namespace, so the file loads on the base.
describe('MaterialPresentation of looks', () => {
  const looks = colorModule as unknown as {
    initialLook(published: unknown): unknown;
  };
  const GLASS = { base_color: '#eef3f2', metallic: 0, roughness: 0.5, transmission_weight: 1 };
  const FILM = { base_color: '#20242a', metallic: 0, roughness: 0.5, transmission_weight: 0.3 };
  const PAINT = { base_color: '#5288a4', metallic: 0, roughness: 0.3, transmission_weight: 0 };

  function inLook(owner: MaterialPresentation, published: unknown): THREE.Mesh {
    return owner.mesh(new THREE.BufferGeometry(), RIGID, looks.initialLook(published) as never);
  }

  it('gives two parts of one look one material', () => {
    const owner = new MaterialPresentation();
    expect(inLook(owner, GLASS).material).toBe(inLook(owner, { ...GLASS }).material);
    expect(inLook(owner, '#5288a4').material).toBe(inLook(owner, '#5288a4').material);
  });

  it.each([
    ['colour', { ...PAINT, base_color: '#5288a5' }],
    ['metalness', { ...PAINT, metallic: 0.5 }],
    ['roughness', { ...PAINT, roughness: 0.31 }],
    ['transmission', { ...PAINT, transmission_weight: 0.2 }],
  ])('gives two looks that differ only in %s two materials', (_field, other) => {
    const owner = new MaterialPresentation();
    const one = inLook(owner, PAINT), two = inLook(owner, other);
    expect(one.material).not.toBe(two.material);
    expect(owner.counts().appearances.map((appearance) => appearance.users)).toEqual([1, 1]);
  });

  it('a plain colour and the look object of the same values are one appearance', () => {
    const owner = new MaterialPresentation();
    const plain = { base_color: '#5288a4', metallic: 0.1, roughness: 0.6, transmission_weight: 0 };
    expect(inLook(owner, '#5288a4').material).toBe(inLook(owner, plain).material);
  });

  it('hovers and highlights a see-through part at its own opacity', () => {
    const owner = new MaterialPresentation();
    const pane = inLook(owner, GLASS);
    const plain = look(pane);
    owner.setHover([pane]);
    expect(look(pane)).toEqual({ ...plain, emissive: HOVER_EMISSIVE });
    owner.setHover([]);
    owner.setHighlight({ lit: [pane], others: [], color: '#00ff00', mode: 'keep' });
    expect(look(pane)).toEqual({ ...plain, emissive: 0x00ff00 });
    expect(look(pane)).toMatchObject({ transparent: true, depthWrite: false });
    expect(look(pane).opacity).toBeCloseTo(0.1, 12);
    owner.setHighlight(null);
    expect(look(pane)).toEqual(plain);
  });

  it('dims a see-through part at its own opacity', () => {
    const owner = new MaterialPresentation();
    const lit = inLook(owner, PAINT);
    const film = inLook(owner, FILM);
    const plain = look(film), base = standard(film).color.clone();
    owner.setHighlight({ lit: [lit], others: [film], color: '#00ff00', mode: 'dim' });
    expect(standard(film).color.r).toBeCloseTo(base.r * DIM_FACTOR);
    expect(standard(film).color.b).toBeCloseTo(base.b * DIM_FACTOR);
    expect(look(film)).toMatchObject({ transparent: true, depthWrite: false, opacity: plain.opacity });
    owner.setHighlight(null);
    expect(look(film)).toEqual(plain);
  });

  it('ghosts a see-through part at the lesser of its opacity and the ghost\'s', () => {
    const owner = new MaterialPresentation();
    const lit = inLook(owner, PAINT);
    const pane = inLook(owner, GLASS);
    const film = inLook(owner, FILM);
    const plains = [pane.material, film.material];
    owner.setHighlight({ lit: [lit], others: [pane, film], color: '#00ff00', mode: 'ghost' });
    expect(look(pane).opacity).toBeCloseTo(0.1, 12);
    expect(look(film).opacity).toBeCloseTo(GHOST_OPACITY, 12);
    for (const mesh of [pane, film]) {
      expect(look(mesh)).toMatchObject({ transparent: true, depthWrite: false });
    }
    // A clear pane is already fainter than a ghost: its plain material is
    // its ghost's. The film's ghost is a variant.
    expect(pane.material).toBe(plains[0]);
    expect(film.material).not.toBe(plains[1]);
    owner.setHighlight(null);
    expect([pane.material, film.material]).toEqual(plains);
    // The ghost of a see-through part is transparent as its plain
    // material is, so it is not kept once no mesh points at it.
    expect(owner.counts().appearances.map(({ variants, kept }) => ({ variants, kept })))
      .toEqual([{ variants: 0, kept: 0 }, { variants: 0, kept: 0 }, { variants: 0, kept: 0 }]);
  });

  it('moves a part between an opaque and a see-through look keeping its place', () => {
    const owner = new MaterialPresentation();
    const lens = inLook(owner, GLASS);
    const place = placeOf(lens);
    owner.setBaseColor(lens, looks.initialLook('#ffe684') as never);
    expect(look(lens)).toMatchObject({ color: 0xffe684, transparent: false, opacity: 1, depthWrite: true });
    expect(placeOf(lens)).toBe(place);
    owner.setBaseColor(lens, looks.initialLook(GLASS) as never);
    expect(look(lens)).toMatchObject({ color: 0xeef3f2, transparent: true, depthWrite: false });
    expect(look(lens).opacity).toBeCloseTo(0.1, 12);
    expect(placeOf(lens)).toBe(place);
  });

  it('moves a highlighted part to a see-through look under its highlight and puts back its plain material', () => {
    const owner = new MaterialPresentation();
    const lens = inLook(owner, '#ffe684');
    owner.setHighlight({ lit: [lens], others: [], color: '#00ff00', mode: 'keep' });
    owner.setBaseColor(lens, looks.initialLook(GLASS) as never);
    expect(look(lens)).toMatchObject({ emissive: 0x00ff00, transparent: true, depthWrite: false });
    owner.setHighlight(null);
    expect(lens.material).toBe(inLook(owner, GLASS).material);
  });
});

describe('highlightRequest', () => {
  it('refuses no path', () => {
    expect(() => highlightRequest([])).toThrow('highlight needs at least one assembly path');
    expect(() => highlightRequest(undefined as never))
      .toThrow('highlight needs at least one assembly path');
    expect(() => highlightRequest(['Hub'] as never)).toThrow(/assembly path/);
  });

  it('refuses a colour that is not #rgb or #rrggbb', () => {
    for (const color of ['red', '#ff00', '#ff00001', 'ff0000', '#gg0000', 12]) {
      expect(() => highlightRequest([['Hub']], { color: color as string }))
        .toThrow(new RegExp(`highlight color .*${String(color)}`));
    }
    expect(highlightRequest([['Hub']], { color: '#AbC' }).color).toBe('#AbC');
  });

  it('refuses an unknown treatment of the others', () => {
    expect(() => highlightRequest([['Hub']], { others: 'hide' as never }))
      .toThrow(/highlight others .*hide/);
  });

  it('defaults to #ffb000 and keep', () => {
    const paths = [['Hub'], ['b0']];
    const request = highlightRequest(paths);
    expect(request).toEqual({ paths: [['Hub'], ['b0']], color: '#ffb000', others: 'keep' });
    paths[0].push('changed');
    expect(request.paths[0]).toEqual(['Hub']);
    expect(DEFAULT_HIGHLIGHT_COLOR).toBe('#ffb000');
  });
});
