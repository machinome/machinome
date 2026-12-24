/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The matrix a list of operations comes to: a node's own, which places it,
// and the turns of a figure's bone, which bend it.

import * as THREE from 'three';
import { evalExpr } from './evaluator';
import type { EvalScope } from './evaluator';
import { withExpressions } from './expressions';
import type { RawOperation } from './types';

// Operations listed [op1, op2, ...] apply to the solid in order:
// v' = opN(...(op1(v))), i.e. matrix = M_opN * ... * M_op1
export function operationsMatrix(ops: RawOperation[], scope: EvalScope): THREE.Matrix4 {
  return withExpressions(() => operationsMatrixScoped(ops, scope));
}

/** A node's path as a refusal names it. */
export function posePath(path: readonly string[]): string {
  return path.length === 0 ? '<root>' : path.join('/');
}

function expressionPreview(value: unknown): string {
  const source = JSON.stringify(value);
  return source.length > 160 ? `${source.slice(0, 160)}…` : source;
}

/** `operationsMatrix` for a caller inside its own expression scope. A
 * refusal names the node at `path` and the operation, or, for the turns of
 * a figure's bone, the bone and the turn. */
export function operationsMatrixScoped(ops: readonly RawOperation[], scope: EvalScope,
                                       path: readonly string[] = [],
                                       bone?: string): THREE.Matrix4 {
  const matrix = new THREE.Matrix4();
  const step = new THREE.Matrix4();
  const axis = new THREE.Vector3();

  for (const [index, op] of ops.entries()) {
    const evaluate = (source: string): number => {
      const value = evalExpr(source, scope);
      if (!Number.isFinite(value)) {
        throw new Error(`expression ${expressionPreview(source)} evaluated to ${String(value)}`);
      }
      return value;
    };
    try {
      if (op[0] === 'r') {
        const angle = evaluate(op[1]) * (Math.PI / 180);
        axis.set(op[2][0], op[2][1], op[2][2]).normalize();
        step.makeRotationAxis(axis, angle);
      } else {
        step.makeTranslation(
          evaluate(op[1][0]),
          evaluate(op[1][1]),
          evaluate(op[1][2]),
        );
      }
      matrix.premultiply(step);
      if (!matrix.elements.every(Number.isFinite)) {
        throw new Error('local transform is not finite');
      }
    } catch (error) {
      const which = bone === undefined ? 'operation' : `bone ${JSON.stringify(bone)} turn`;
      const context = `${posePath(path)} ${which} ${index} (${op[0]}, ${expressionPreview(op[1])})`;
      throw new Error(`Cannot pose ${context}: ${error instanceof Error ? error.message : String(error)}`);
    }
  }
  return matrix;
}
