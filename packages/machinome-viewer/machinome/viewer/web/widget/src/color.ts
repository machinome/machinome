/* Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+ */

// A part's published look (OpenSpec `draw-a-part-in-its-material`, design
// Decisions 1, 2 and 5). A node's `color` is a `#rrggbb` string, `null`,
// from version 14 a choice `{when, on, off}`, and from version 16 a look
// object `{base_color, metallic, roughness, transmission_weight}` or a
// choice whose sides may be looks. From version 17 a look object may also
// carry a coat, a sheen or both (OpenSpec `draw-a-coat-and-a-sheen`,
// design Decisions 1 to 3). The producer has already combined a part's
// material and surface: the viewer reads the look and draws it.

import { Color, MeshPhysicalMaterial, MeshStandardMaterial } from 'three';
import type { MeshStandardMaterialParameters } from 'three';
import type { ManifestColor, ManifestColorChoice, ManifestLookSide } from './types';
import { evalExpr } from './evaluator';
import type { EvalScope } from './evaluator';

const HEX = /^#[0-9a-f]{6}$/i;
const LOOK = ['base_color', 'metallic', 'roughness', 'transmission_weight'];
const COAT = ['coat_weight', 'coat_roughness'];
const SHEEN = ['sheen_weight', 'sheen_roughness', 'sheen_tint'];
/** The key sets a look object may have: its four, and beside them a
 * coat's two, a sheen's three or both from version 17 (OpenSpec
 * `draw-a-coat-and-a-sheen`, design Decision 3). */
const LOOK_KEY_SETS = new Set(
  [LOOK, [...LOOK, ...COAT], [...LOOK, ...SHEEN], [...LOOK, ...COAT, ...SHEEN]]
    .map((keys) => [...keys].sort().join(',')));
const NUMBERS = [
  'metallic', 'roughness', 'transmission_weight',
  'coat_weight', 'coat_roughness', 'sheen_weight', 'sheen_roughness',
] as const;

/** The first document version whose `color` may hold a look object. */
export const LOOK_DOCUMENT_VERSION = 16;

/** The first document version whose look may carry a coat or a sheen. */
export const COAT_AND_SHEEN_DOCUMENT_VERSION = 17;

/** The finish a plain colour is drawn in: every coloured part's before a
 * document could publish a look, so a plain colour draws as it did. */
export const PLAIN_METALNESS = 0.1;
export const PLAIN_ROUGHNESS = 0.6;

/** The opacity of a part that lets everything through: a tenth of its own
 * colour and of its reflections (design Decision 2). A part letting
 * through T is drawn at `1 - (1 - CLEAR_OPACITY) * T`, the formula the
 * framework's OpenSCAD route writes as its alpha. */
export const CLEAR_OPACITY = 0.1;

/** A look's coat and sheen: the coat's weight and roughness, the sheen's
 * weight, roughness and tint, a `#rrggbb` string as published. */
export interface CoatAndSheen {
  coat: number;
  coatRoughness: number;
  sheen: number;
  sheenRoughness: number;
  sheenColor: string;
}

/** The coat and sheen of a look that publishes none: no coat and no
 * sheen, at the framework's defaults, which are Blender's (design
 * Decision 1). */
export const NO_COAT_OR_SHEEN: Readonly<CoatAndSheen> = {
  coat: 0, coatRoughness: 0.03, sheen: 0, sheenRoughness: 0.5, sheenColor: '#ffffff',
};

/** A look as a part shows it: its base colour as published, its
 * metalness, its roughness, what it lets through, its coat and its
 * sheen. */
export interface Look extends CoatAndSheen {
  color: string;
  metalness: number;
  roughness: number;
  transmission: number;
}

/** A look whose colours three.js has read, as a kind of material takes
 * it. */
export interface MaterialLook {
  color: Color;
  metalness: number;
  roughness: number;
  transmission: number;
  coat: number;
  coatRoughness: number;
  sheen: number;
  sheenRoughness: number;
  sheenColor: Color;
}

/** A look's coat and sheen as a kind of material takes them: the tint
 * read by three.js as sRGB, as the base colour is. */
export function materialCoatAndSheen(
  look: CoatAndSheen,
): Omit<MaterialLook, 'color' | 'metalness' | 'roughness' | 'transmission'> {
  return {
    coat: look.coat, coatRoughness: look.coatRoughness, sheen: look.sheen,
    sheenRoughness: look.sheenRoughness, sheenColor: new Color(look.sheenColor),
  };
}

/** The look a `#rrggbb` string means. */
export function plainLook(color: string): Look {
  return { color, metalness: PLAIN_METALNESS, roughness: PLAIN_ROUGHNESS, transmission: 0, ...NO_COAT_OR_SHEEN };
}

/** The look of one admitted side: a string or a look object, whose coat
 * and sheen are its own when it publishes them and none otherwise. */
function lookOf(side: ManifestLookSide): Look {
  if (typeof side === 'string') return plainLook(side);
  return {
    color: side.base_color, metalness: side.metallic,
    roughness: side.roughness, transmission: side.transmission_weight,
    coat: side.coat_weight ?? NO_COAT_OR_SHEEN.coat,
    coatRoughness: side.coat_roughness ?? NO_COAT_OR_SHEEN.coatRoughness,
    sheen: side.sheen_weight ?? NO_COAT_OR_SHEEN.sheen,
    sheenRoughness: side.sheen_roughness ?? NO_COAT_OR_SHEEN.sheenRoughness,
    sheenColor: side.sheen_tint ?? NO_COAT_OR_SHEEN.sheenColor,
  };
}

/** Whether two looks draw the same: all nine of their values. */
export function sameLook(one: Look | null, other: Look | null): boolean {
  if (one === null || other === null) return one === other;
  return one.color === other.color && one.metalness === other.metalness
    && one.roughness === other.roughness && one.transmission === other.transmission
    && one.coat === other.coat && one.coatRoughness === other.coatRoughness
    && one.sheen === other.sheen && one.sheenRoughness === other.sheenRoughness
    && one.sheenColor === other.sheenColor;
}

/** The opacity a part letting through `transmission` is drawn at. */
export function lookOpacity(transmission: number): number {
  return 1 - (1 - CLEAR_OPACITY) * transmission;
}

/** The standard material's values for a look (design Decisions 1 and 2):
 * its colour, metalness and roughness; and, for a part that lets light
 * through, plain see-through -- transparent, at `lookOpacity`, writing no
 * depth. A look that lets nothing through sets nothing more, so a plain
 * colour makes the very material it made before this change. The side is
 * the kind's own, the front face, as every part's. */
export function lookParameters(look: MaterialLook): MeshStandardMaterialParameters {
  const parameters = { color: look.color, metalness: look.metalness, roughness: look.roughness };
  if (!(look.transmission > 0)) return parameters;
  return {
    ...parameters, transparent: true, opacity: lookOpacity(look.transmission), depthWrite: false,
  };
}

/** The material of a look (OpenSpec `draw-a-coat-and-a-sheen`, design
 * Decision 2), the one choice both the rigid and the flexible kinds make:
 * a look with a coat or a sheen on three.js's physical material, its
 * clear coat and its sheen the look's, the sheen's tint always set from
 * the look and never left at three.js's black; every other look on the
 * standard material it was drawn on before, from the same values. */
export function lookMaterial(look: MaterialLook): MeshStandardMaterial {
  const parameters = lookParameters(look);
  if (!(look.coat > 0) && !(look.sheen > 0)) return new MeshStandardMaterial(parameters);
  return new MeshPhysicalMaterial({
    ...parameters,
    clearcoat: look.coat, clearcoatRoughness: look.coatRoughness,
    sheen: look.sheen, sheenRoughness: look.sheenRoughness, sheenColor: look.sheenColor,
  });
}

/** Whether a node's `color` is a choice: only a choice carries `when`, and
 * the walks of a document read a condition from a choice alone. */
export function isChoice(color: unknown): color is ManifestColorChoice {
  return color !== null && typeof color === 'object' && !Array.isArray(color) && 'when' in color;
}

/** Refuse a look object the document's version does not declare, or one
 * that is malformed: other keys, a colour that is not six-digit hex, or a
 * number outside 0 to 1 (`draw-a-part-in-its-material`, design Decision
 * 5). A coat or a sheen is declared from version 17, and its keys come
 * whole: both of a coat's, all three of a sheen's (`draw-a-coat-and-a-sheen`,
 * design Decision 3). */
function assertLookObject(look: unknown, version: number, subject: string): void {
  if (look === null || typeof look !== 'object' || Array.isArray(look)) {
    throw new Error(`${subject} must be a six-digit hex color or a look, not ${JSON.stringify(look)}.`);
  }
  if (version < LOOK_DOCUMENT_VERSION) {
    throw new Error(
      `${subject} is a look, which a document declares from version ${LOOK_DOCUMENT_VERSION} `
      + `on; this document declares version ${version}.`);
  }
  const names = Object.keys(look).sort();
  const layers = names.filter((name) => COAT.includes(name) || SHEEN.includes(name));
  if (layers.length > 0 && version < COAT_AND_SHEEN_DOCUMENT_VERSION) {
    throw new Error(
      `${subject} carries a coat or a sheen ({${layers.join(', ')}}), which a document declares `
      + `from version ${COAT_AND_SHEEN_DOCUMENT_VERSION} on; this document declares version ${version}.`);
  }
  if (!LOOK_KEY_SETS.has(names.join(','))) {
    throw new Error(
      `${subject} must be {base_color, metallic, roughness, transmission_weight}, and from `
      + `version ${COAT_AND_SHEEN_DOCUMENT_VERSION} beside them a coat's {coat_weight, coat_roughness}, `
      + `a sheen's {sheen_weight, sheen_roughness, sheen_tint} or both, not {${names.join(', ')}}.`);
  }
  const fields = look as Record<string, unknown>;
  for (const key of ['base_color', 'sheen_tint']) {
    const value = fields[key];
    if (key in fields && (typeof value !== 'string' || !HEX.test(value))) {
      throw new Error(`${subject}: ${key} must be a six-digit hex color, not ${JSON.stringify(value)}.`);
    }
  }
  for (const key of NUMBERS) {
    const value = fields[key];
    if (key in fields && (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > 1)) {
      throw new Error(`${subject}: ${key} must be a number from 0 to 1, not ${JSON.stringify(value)}.`);
    }
  }
}

/** Validate a node's `color` against its document's version, before
 * anything is rendered; a string and `null` are admitted as they always
 * were. */
export function assertLook(color: unknown, version: number, where: string): void {
  if (color == null || typeof color === 'string') return;
  if (!isChoice(color)) {
    assertLookObject(color, version, `${where}: color`);
    return;
  }
  if (version < 14) throw new Error(`${where}: conditional color requires document version 14.`);
  if (Object.keys(color).sort().join(',') !== 'off,on,when') {
    throw new Error(`${where}: color must be exactly {when, on, off}.`);
  }
  if (typeof color.when !== 'string') {
    throw new Error(`${where}: color requires a string condition and two six-digit hex colors or looks.`);
  }
  for (const side of ['on', 'off'] as const) {
    const value: unknown = color[side];
    if (typeof value === 'string') {
      if (!HEX.test(value)) {
        throw new Error(`${where}: color's ${side} side must be a six-digit hex color or a look, `
          + `not ${JSON.stringify(value)}.`);
      }
    } else {
      assertLookObject(value, version, `${where}: color's ${side} side`);
    }
  }
}

/** The look before the first pose: a choice's `off` side. Mount resolves
 * the real default before attaching the tree or drawing its first frame. */
export function initialLook(color: ManifestColor | undefined): Look | null {
  if (color === null || color === undefined) return null;
  return lookOf(isChoice(color) ? color.off : color);
}

/** The look a node shows under `scope`: a choice's `off` side for a finite
 * zero and its `on` side otherwise; a non-finite condition refuses. */
export function resolveLook(color: ManifestColor | undefined, scope: EvalScope,
                            path: string): Look | null {
  if (!isChoice(color)) return initialLook(color);
  let value: number;
  try {
    value = evalExpr(color.when, scope);
    if (!Number.isFinite(value)) throw new Error('condition is not finite');
  } catch (error) {
    throw new Error(`Cannot pose ${path || '<root>'}: color condition ${JSON.stringify(color.when)}: ${error instanceof Error ? error.message : String(error)}.`);
  }
  return lookOf(value === 0 ? color.off : color.on);
}
