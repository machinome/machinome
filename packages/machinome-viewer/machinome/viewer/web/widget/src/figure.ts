/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Figures (OpenSpec `draw-a-figure`): a person or another body shown beside
// a machine, whose parts bend by the figure's bones.
//
// A document gives a figure's bones -- each a name, the place of its head at
// rest, the bone it is attached to and its turns -- and, for each part, a
// `.skin` file: the part's vertices at rest in the figure's frame, the four
// bones that move each and their weights, and the corners it is drawn by
// (the framework's `pose-a-figure-by-its-bones`, design, Decisions 3 and 9).
// A bone's motion is
//
//     G(bone) = G(parent) · T(head) · R · T(−head)
//
// with R its turns composed as a part's operations are, and a vertex stands
// at the mean of its bones' motions of it, weighted. The motions are
// computed here, in double precision, and handed as they are to three.js's
// skeleton, so the shader, the bounds and the picking all bend by the one
// formula, the framework's.
//
// Nothing here visits a part's vertices to pose it. The graphics card bends
// what is drawn; the bounds come from one box at rest for each bone; and the
// vertices are bent on the processor only when a ray needs them, once for
// each pose that moves the figure.

import * as THREE from 'three';
import type { BindingTable } from './bindings';
import { freeVariables } from './evaluator';
import type { EvalScope } from './evaluator';
import type { ReadingKind } from './geometry-admission';
import { operationsMatrixScoped, posePath } from './operations';
import type { ManifestBone } from './types';

/** What one bone moves of a part, at rest: the box of every vertex it moves
 * at all, and the sphere about the box's middle that holds them. */
interface Reach {
  bone: number;
  box: THREE.Box3;
  centre: THREE.Vector3;
  radius: number;
}

/** A `.skin` file as it was read. Nothing writes to it: every part that
 * names the file, of any figure, reads the one. */
export interface Skin {
  /** What the graphics card is given, a vertex for each drawn corner. */
  geometry: THREE.BufferGeometry;
  /** Each vertex at rest, three numbers, in the figure's frame. */
  vertices: Float32Array;
  /** The four bones of each vertex, places in the figure's list. */
  bones: Uint16Array;
  /** Their four weights; 0 in an unused place. */
  weights: Float32Array;
  /** The vertex each drawn corner draws. */
  corners: Uint32Array;
  /** The names of the bones, in the file's order. */
  names: readonly string[];
  reaches: readonly Reach[];
}

const MARK = 'MSKN';
const FORMAT = 1;

/** Read the bytes of a `.skin` file, or refuse them naming `url`. The bytes
 * are little-endian, as every browser's typed arrays are, and every block
 * begins at a multiple of four, so the arrays are views of `data`. */
export function readSkin(data: ArrayBuffer, url: string): Skin {
  const refuse = (reason: string): never => {
    throw new Error(`${url} cannot be read as a figure's geometry: ${reason}.`);
  };
  const text = (from: number, length: number): string =>
    new TextDecoder().decode(new Uint8Array(data, from, length));
  if (data.byteLength < 12 || text(0, 4) !== MARK) refuse(`it does not begin with ${MARK}`);
  const view = new DataView(data);
  const format = view.getUint32(4, true);
  if (format !== FORMAT) refuse(`its format is ${format}, and this viewer reads ${FORMAT}`);
  const start = 12 + view.getUint32(8, true);
  if (start > data.byteLength) refuse('it is cut short inside its header');
  let header: { bones?: unknown; vertices?: unknown; corners?: unknown; triangles?: unknown };
  try {
    header = JSON.parse(text(12, start - 12)) ?? {};
  } catch {
    return refuse('its header is not JSON');
  }
  const names = Array.isArray(header.bones)
    ? header.bones.map((bone: { name?: unknown } | null) => bone?.name) : [undefined];
  const counts = [header.vertices, header.corners, header.triangles];
  if (start % 4 !== 0 || !names.every((name) => typeof name === 'string')
      || !counts.every((count) => Number.isInteger(count) && (count as number) >= 0)) {
    refuse('its header does not list its bones and count its vertices, corners and triangles');
  }
  const [vertexCount, cornerCount, triangleCount] = counts as number[];
  const size = start + 36 * vertexCount + 16 * cornerCount + 12 * triangleCount;
  if (data.byteLength !== size) {
    refuse(`it holds ${data.byteLength} bytes where its header tells of ${size}`
           + (data.byteLength < size ? ', so it is cut short' : ''));
  }

  let at = start;
  const floats = (count: number): Float32Array => {
    const values = new Float32Array(data, at, count);
    at += values.byteLength;
    return values;
  };
  const wholes = (count: number): Uint32Array => {
    const values = new Uint32Array(data, at, count);
    at += values.byteLength;
    return values;
  };
  const vertices = floats(3 * vertexCount);
  const bones = new Uint16Array(data, at, 4 * vertexCount);
  at += bones.byteLength;
  const weights = floats(4 * vertexCount);
  const corners = wholes(cornerCount);
  const normals = floats(3 * cornerCount);
  const triangles = wholes(3 * triangleCount);

  const within = (places: ArrayLike<number>, limit: number, what: string): void => {
    for (let i = 0; i < places.length; i += 1) {
      if (places[i] >= limit) refuse(`it names the ${what} ${places[i]} of ${limit}`);
    }
  };
  within(bones, names.length, 'bone');
  within(corners, vertexCount, 'vertex');
  within(triangles, cornerCount, 'corner');

  const positions = new Float32Array(3 * cornerCount);
  const skinIndex = new Uint16Array(4 * cornerCount);
  const skinWeight = new Float32Array(4 * cornerCount);
  corners.forEach((vertex, corner) => {
    for (let k = 0; k < 3; k += 1) positions[3 * corner + k] = vertices[3 * vertex + k];
    for (let k = 0; k < 4; k += 1) {
      skinIndex[4 * corner + k] = bones[4 * vertex + k];
      skinWeight[4 * corner + k] = weights[4 * vertex + k];
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  geometry.setAttribute('skinIndex', new THREE.BufferAttribute(skinIndex, 4));
  geometry.setAttribute('skinWeight', new THREE.BufferAttribute(skinWeight, 4));
  geometry.setIndex(new THREE.BufferAttribute(triangles, 1));

  return {
    geometry, vertices, bones, weights, corners, names: names as string[],
    reaches: reachesOf(vertices, bones, weights),
  };
}

function reachesOf(vertices: Float32Array, bones: Uint16Array, weights: Float32Array): Reach[] {
  const found = new Map<number, Reach>();
  const point = new THREE.Vector3();
  const moved = (visit: (bone: number) => void): void => {
    for (let place = 0; place < weights.length; place += 1) {
      if (weights[place] === 0) continue;
      point.fromArray(vertices, 3 * Math.floor(place / 4));
      visit(bones[place]);
    }
  };
  moved((bone) => {
    let reach = found.get(bone);
    if (reach === undefined) {
      reach = { bone, box: new THREE.Box3(), centre: new THREE.Vector3(), radius: 0 };
      found.set(bone, reach);
    }
    reach.box.expandByPoint(point);
  });
  found.forEach((reach) => reach.box.getCenter(reach.centre));
  moved((bone) => {
    const reach = found.get(bone)!;
    reach.radius = Math.max(reach.radius, reach.centre.distanceTo(point));
  });
  return [...found.values()];
}

/** One reading of a `.skin` file: one request, by the loader a model file's
 * request goes through, and one parse. A further viewer is given a copy of
 * what its graphics context holds; the arrays nothing writes are shared. */
export const SKIN_READING: ReadingKind<Skin> = {
  async read(url: string): Promise<Skin> {
    const loader = new THREE.FileLoader();
    loader.setResponseType('arraybuffer');
    return readSkin(await loader.loadAsync(url) as ArrayBuffer, url);
  },
  copy: (skin) => ({ ...skin, geometry: skin.geometry.clone() }),
  dispose: (skin) => skin.geometry.dispose(),
};

/** The motion of each of `bones` in `scope`, in the figure's frame, by the
 * formula at the head of this module. A turn that comes to no finite number
 * is refused as a part's operation is, naming the figure at `path` and the
 * bone. Called inside an expression scope. */
export function boneMotions(bones: readonly ManifestBone[], scope: EvalScope,
                            path: readonly string[]): THREE.Matrix4[] {
  const motions: THREE.Matrix4[] = [];
  const step = new THREE.Matrix4();
  for (const { name, head: [x, y, z], parent, turns = [] } of bones) {
    const carried = parent === undefined ? undefined : motions[parent];
    if (turns.length === 0) {
      motions.push(carried ?? new THREE.Matrix4());
      continue;
    }
    const motion = operationsMatrixScoped(turns, scope, path, name)
      .multiply(step.makeTranslation(-x, -y, -z))
      .premultiply(step.makeTranslation(x, y, z));
    if (carried !== undefined) motion.premultiply(carried);
    if (!motion.elements.every(Number.isFinite)) {
      throw new Error(`Cannot pose ${posePath(path)} bone ${JSON.stringify(name)}: its motion is not finite.`);
    }
    motions.push(motion);
  }
  return motions;
}

/** One figure's bones as they stand, and the parts that bend with them.
 *
 * Its skeleton's bones are in no scene and hold nothing but their motion, in
 * `matrixWorld`; their inverses are the identity. three.js then gives each
 * vertex the weighted mean of those motions in the figure's frame, and the
 * groups place the part as they place a rigid one. */
export class Figure {
  readonly skeleton: THREE.Skeleton;
  readonly parts = new Set<FigureMesh>();
  private freeVars: ReadonlySet<string> | undefined;

  constructor(private readonly name: string, private readonly bones: readonly ManifestBone[],
              private bindings: BindingTable) {
    this.skeleton = new THREE.Skeleton(bones.map(() => new THREE.Bone()),
                                       bones.map(() => new THREE.Matrix4()));
  }

  /** Every input the turns read, closed over the document's bindings, as
   * `WidgetTree`'s own `free` is. */
  get free(): ReadonlySet<string> {
    if (this.freeVars === undefined) {
      const found = new Set<string>();
      for (const { turns = [] } of this.bones) {
        for (const [, angle] of turns) freeVariables(angle).forEach((name) => found.add(name));
      }
      this.freeVars = this.bindings.closure(found);
    }
    return this.freeVars;
  }

  /** Whether a republished entry says what this figure was made of. */
  describes(name: string, bones: readonly ManifestBone[]): boolean {
    return name === this.name && JSON.stringify(bones) === JSON.stringify(this.bones);
  }

  /** Read the same turns through another table. */
  rebind(bindings: BindingTable): void {
    this.bindings = bindings;
    this.freeVars = undefined;
  }

  /** Refuse a file made for other bones than this figure's. */
  assertBones(skin: Skin, url: string): void {
    if (skin.names.length !== this.bones.length
        || !skin.names.every((name, index) => name === this.bones[index].name)) {
      throw new Error(
        `${url} lists the bones ${skin.names.join(', ') || 'none'}, and the figure `
        + `"${this.name}" that wears it has ${this.bones.map(({ name }) => name).join(', ') || 'none'}: `
        + 'a body is drawn on its own skeleton or not at all.');
    }
  }

  /** The motions `scope` gives the bones, or `undefined` when they are the
   * ones the figure stands in. Writes nothing. */
  motions(scope: EvalScope, path: readonly string[]): THREE.Matrix4[] | undefined {
    const motions = boneMotions(this.bones, scope, path);
    return motions.every((motion, index) => motion.equals(this.skeleton.bones[index].matrixWorld))
      ? undefined : motions;
  }

  /** Stand in `motions`, every part with them. */
  stand(motions: readonly THREE.Matrix4[]): void {
    motions.forEach((motion, index) => this.skeleton.bones[index].matrixWorld.copy(motion));
    this.parts.forEach((part) => part.moved());
  }

  dispose(): void {
    this.skeleton.dispose();
  }
}

const IDENTITY = new THREE.Matrix4();
const box = new THREE.Box3();
const point = new THREE.Vector3();

/** The mesh of one part of a figure.
 *
 * Its own `boundingBox` and `boundingSphere` are always the standing pose's,
 * so three.js, which would bend every vertex to find them, never does; and
 * `getVertexPosition`, which three.js's raycast asks three times a triangle,
 * reads an array bent once a pose. */
export class FigureMesh extends THREE.SkinnedMesh {
  private figure: Figure | undefined;
  private skin: Skin | undefined;
  /** Each vertex of the part as it stands, three numbers, in the figure's
   * frame; it holds the standing pose's when `isBent`. */
  private bent: Float64Array | undefined;
  private isBent = false;
  private readonly placed = new THREE.Box3();
  private placedBy: THREE.Matrix4 | undefined;

  constructor(geometry: THREE.BufferGeometry, material: THREE.Material) {
    super(geometry, material);
    // The bones' motions are in the figure's frame, where the part's
    // vertices are: the mesh's own place is no part of them.
    this.bindMode = 'detached';
    this.boundingBox = new THREE.Box3();
    this.boundingSphere = new THREE.Sphere();
  }

  /** Draw `skin`, or the one drawn already, bent by `figure`'s bones. */
  join(figure: Figure, skin: Skin = this.skin!): void {
    if (figure === this.figure && skin === this.skin) return;
    this.leave();
    this.figure = figure;
    this.skin = skin;
    this.geometry = skin.geometry;
    this.bind(figure.skeleton, IDENTITY);
    figure.parts.add(this);
    this.moved();
  }

  /** Bend with no figure any more, and let go of what was computed of it. */
  leave(): void {
    this.figure?.parts.delete(this);
    this.figure = undefined;
    this.bent = undefined;
    this.isBent = false;
  }

  /** Refuse to be drawn on `figure`'s bones when the file drawn, `url`, was
   * made for others. */
  assertJoins(figure: Figure, url: string): void {
    figure.assertBones(this.skin!, url);
  }

  /** The bones moved: find the part's bounds, and forget what was bent.
   *
   * A posed vertex is a weighted mean of the places its bones carry it to,
   * each inside that bone's box and sphere carried the same way, so the box
   * around the carried boxes holds the part, and so does the sphere about
   * its middle that holds the carried spheres. For a part one bone carries
   * they are a rigid part's. */
  moved(): void {
    this.isBent = false;
    this.placedBy = undefined;
    const { bones } = this.skeleton;
    const reaches = this.skin!.reaches;
    this.boundingBox.makeEmpty();
    for (const reach of reaches) {
      this.boundingBox.union(box.copy(reach.box).applyMatrix4(bones[reach.bone].matrixWorld));
    }
    const { center } = this.boundingSphere;
    this.boundingBox.getCenter(center);
    this.boundingSphere.radius = Math.max(-1, ...reaches.map((reach) =>
      center.distanceTo(point.copy(reach.centre).applyMatrix4(bones[reach.bone].matrixWorld)) + reach.radius));
  }

  /** The box of the part in the world, as its `matrixWorld` places it. Each
   * bone's box is carried there in one motion, as a rigid part's box is,
   * rather than boxed in the figure's frame first and again in the world. */
  worldBox(): THREE.Box3 {
    if (this.placedBy === undefined || !this.placedBy.equals(this.matrixWorld)) {
      const motion = new THREE.Matrix4();
      this.placed.makeEmpty();
      for (const reach of this.skin!.reaches) {
        motion.multiplyMatrices(this.matrixWorld, this.skeleton.bones[reach.bone].matrixWorld);
        this.placed.union(box.copy(reach.box).applyMatrix4(motion));
      }
      this.placedBy = this.matrixWorld.clone();
    }
    return this.placed;
  }

  /** Where the standing pose puts the vertex a drawn corner draws, in the
   * figure's frame. */
  getVertexPosition(corner: number, target: THREE.Vector3): THREE.Vector3 {
    if (!this.isBent) this.bend();
    return target.fromArray(this.bent!, 3 * this.skin!.corners[corner]);
  }

  /** Bend every vertex once, in double precision. */
  private bend(): void {
    const { vertices, bones, weights } = this.skin!;
    const motions = this.skeleton.bones.map((bone) => bone.matrixWorld.elements);
    const bent = this.bent ??= new Float64Array(vertices.length);
    for (let at = 0, place = 0; at < vertices.length; at += 3) {
      const x = vertices[at];
      const y = vertices[at + 1];
      const z = vertices[at + 2];
      let toX = 0;
      let toY = 0;
      let toZ = 0;
      for (let k = 0; k < 4; k += 1, place += 1) {
        const weight = weights[place];
        if (weight === 0) continue;
        const e = motions[bones[place]];
        toX += weight * (e[0] * x + e[4] * y + e[8] * z + e[12]);
        toY += weight * (e[1] * x + e[5] * y + e[9] * z + e[13]);
        toZ += weight * (e[2] * x + e[6] * y + e[10] * z + e[14]);
      }
      bent[at] = toX;
      bent[at + 1] = toY;
      bent[at + 2] = toZ;
    }
    this.isBent = true;
  }
}
