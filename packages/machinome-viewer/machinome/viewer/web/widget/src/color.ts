/* Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+ */

// A part's published look (OpenSpec `draw-a-part-in-its-material`, design
// Decisions 1, 2 and 5). A node's `color` is a `#rrggbb` string, `null`,
// from version 14 a choice `{when, on, off}`, and from version 16 a look
// object `{base_color, metallic, roughness, transmission_weight}` or a
// choice whose sides may be looks. The producer has already combined a
// part's material and surface: the viewer reads the look and draws it.

import type { Color, MeshStandardMaterialParameters } from 'three';
import type { ManifestColor, ManifestColorChoice, ManifestLookSide } from './types';
import { evalExpr } from './evaluator';
import type { EvalScope } from './evaluator';

const HEX = /^#[0-9a-f]{6}$/i;
const LOOK_KEYS = 'base_color,metallic,roughness,transmission_weight';
const NUMBERS = ['metallic', 'roughness', 'transmission_weight'] as const;

/** The first document version whose `color` may hold a look object. */
export const LOOK_DOCUMENT_VERSION = 16;

/** The finish a plain colour is drawn in: every coloured part's before a
 * document could publish a look, so a plain colour draws as it did. */
export const PLAIN_METALNESS = 0.1;
export const PLAIN_ROUGHNESS = 0.6;

/** The opacity of a part that lets everything through: a tenth of its own
 * colour and of its reflections (design Decision 2). A part letting
 * through T is drawn at `1 - (1 - CLEAR_OPACITY) * T`, the formula the
 * framework's OpenSCAD route writes as its alpha. */
export const CLEAR_OPACITY = 0.1;

/** A look as a part shows it: its base colour as published, its
 * metalness, its roughness, and what it lets through. */
export interface Look {
  color: string;
  metalness: number;
  roughness: number;
  transmission: number;
}

/** A look whose colour three.js has read, as a kind of material takes it. */
export interface MaterialLook {
  color: Color;
  metalness: number;
  roughness: number;
  transmission: number;
}

/** The look a `#rrggbb` string means. */
export function plainLook(color: string): Look {
  return { color, metalness: PLAIN_METALNESS, roughness: PLAIN_ROUGHNESS, transmission: 0 };
}

/** The look of one admitted side: a string or a look object. */
function lookOf(side: ManifestLookSide): Look {
  if (typeof side === 'string') return plainLook(side);
  return {
    color: side.base_color, metalness: side.metallic,
    roughness: side.roughness, transmission: side.transmission_weight,
  };
}

/** Whether two looks draw the same. */
export function sameLook(one: Look | null, other: Look | null): boolean {
  if (one === null || other === null) return one === other;
  return one.color === other.color && one.metalness === other.metalness
    && one.roughness === other.roughness && one.transmission === other.transmission;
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

/** Whether a node's `color` is a choice: only a choice carries `when`, and
 * the walks of a document read a condition from a choice alone. */
export function isChoice(color: unknown): color is ManifestColorChoice {
  return color !== null && typeof color === 'object' && !Array.isArray(color) && 'when' in color;
}

/** Refuse a look object the document's version does not declare, or one
 * that is malformed: other keys, a colour that is not six-digit hex, or a
 * number outside 0 to 1 (design Decision 5). */
function assertLookObject(look: unknown, version: number, subject: string): void {
  if (look === null || typeof look !== 'object' || Array.isArray(look)) {
    throw new Error(`${subject} must be a six-digit hex color or a look, not ${JSON.stringify(look)}.`);
  }
  if (version < LOOK_DOCUMENT_VERSION) {
    throw new Error(
      `${subject} is a look, which a document declares from version ${LOOK_DOCUMENT_VERSION} `
      + `on; this document declares version ${version}.`);
  }
  const keys = Object.keys(look).sort().join(',');
  if (keys !== LOOK_KEYS) {
    throw new Error(
      `${subject} must be exactly {base_color, metallic, roughness, transmission_weight}, `
      + `not {${keys.split(',').join(', ')}}.`);
  }
  const fields = look as Record<string, unknown>;
  if (typeof fields.base_color !== 'string' || !HEX.test(fields.base_color)) {
    throw new Error(`${subject}: base_color must be a six-digit hex color, not ${JSON.stringify(fields.base_color)}.`);
  }
  for (const key of NUMBERS) {
    const value = fields[key];
    if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > 1) {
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
