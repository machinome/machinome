/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The surroundings that light every part drawn in a colour (OpenSpec
// `light-every-part-from-its-surroundings`, design Decisions 1 and 2):
// plain radiance over every direction, a sky above the model's horizon and
// a darker ground below it, +Z up, graded from darker in front of the
// model (-Y) to brighter behind it (+Y). The viewer makes them at mount
// and hands them to three.js as the scene's environment; they are never
// drawn. Internal: exported from no entry point.

import * as THREE from 'three';

// Calibrated to the fill light they replace,
// `HemisphereLight(0xffffff, 0x556677, 1.2)`: its sky and ground colours,
// converted as three.js converts that light's, and its brightness. A
// sky-and-ground light is exactly the irradiance of a sphere coloured sky
// above and ground below; under three.js's physical lights the radiance
// that sphere needs is the light's colour times its intensity over pi.
// The pilot may revisit the orientation, the grading and the brightness
// after seeing the pictures; they are constants, not options.
const SKY = new THREE.Color(0xffffff);
const GROUND = new THREE.Color(0x556677);
const SCALE = 1.2 / Math.PI;
/** Front to back: the radiance is multiplied by `1 + GRADING * d_y`,
 * which keeps the horizon level, keeps the average over every direction,
 * and keeps two faces of a box apart from the default view, which shares
 * the sun's azimuth. At most 1, so the darkest radiance stays positive. */
const GRADING = 0.8;
/** Closer than this to the horizon, a direction sees the horizon's
 * colour, the mean of the sky's and the ground's. */
const HORIZON = 1e-9;
/** The generation's planes bracket the unit sphere it draws. */
const NEAR = 0.1;
const FAR = 10;

/** The surroundings' radiance in the unit `direction`, in linear colour,
 * written into `target`. */
export function surroundingRadiance(direction: THREE.Vector3, target: THREE.Color): THREE.Color {
  if (Math.abs(direction.z) < HORIZON) target.copy(SKY).add(GROUND).multiplyScalar(0.5);
  else target.copy(direction.z > 0 ? SKY : GROUND);
  return target.multiplyScalar(SCALE * (1 + GRADING * direction.y));
}

/** The mesh the surroundings are drawn from: a unit sphere seen from
 * inside, its rings at constant z so that one of them is the horizon,
 * each vertex coloured with the radiance in its direction. The colour
 * blends across the horizon over one band of rings each side. */
export function surroundingsSource(): THREE.Mesh {
  const geometry = new THREE.SphereGeometry(1, 64, 32).rotateX(Math.PI / 2);
  const position = geometry.getAttribute('position');
  const colours = new Float32Array(position.count * 3);
  const direction = new THREE.Vector3();
  const colour = new THREE.Color();
  for (let i = 0; i < position.count; i += 1) {
    direction.fromBufferAttribute(position, i).normalize();
    surroundingRadiance(direction, colour);
    colours[3 * i] = colour.r;
    colours[3 * i + 1] = colour.g;
    colours[3 * i + 2] = colour.b;
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colours, 3));
  const material = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide });
  return new THREE.Mesh(geometry, material);
}

/** Generates the surroundings for `renderer`, synchronously, and returns
 * the prefiltered environment, which the caller owns and disposes. The
 * generator and the mesh are released before this returns, whether the
 * generation succeeded or not. */
export function makeSurroundings(renderer: THREE.WebGLRenderer): THREE.WebGLRenderTarget {
  const source = surroundingsSource();
  let generator: THREE.PMREMGenerator | undefined;
  try {
    generator = new THREE.PMREMGenerator(renderer);
    // `fromScene` draws its argument as the root of a draw, which three.js
    // allows for any object, and reads `background` from it, which a mesh
    // does not have; passing the mesh keeps a mount to one scene. The type
    // asks for a Scene, hence the cast.
    return generator.fromScene(source as unknown as THREE.Scene, 0, NEAR, FAR);
  } finally {
    generator?.dispose();
    source.geometry.dispose();
    (source.material as THREE.Material).dispose();
  }
}
