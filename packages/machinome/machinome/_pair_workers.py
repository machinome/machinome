# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The processes in which `machinome test --jobs N` compares pairs of parts.

A process is handed one question at a time, two geometry files with their
placements, and answers the engine's raw verdict. It keeps nothing and applies
nothing of the run: the verdict memo, the verdict store and the volume epsilon
stay with the run (`machinome.test`).

The processes start clean (`machinome.core.processes`): one forked from a run
that has already compared a pair would wait for ever on the kernel's threads.
Neither `concurrent.futures` nor `multiprocessing.Pool` serves here. A boolean
can take most of an hour, and the first cannot be stopped in the middle of one,
while the second waits for ever for a process the system has ended for its
memory.
"""

import ctypes
import os
import pickle
import signal
import sys
from collections import deque
from dataclasses import dataclass
from multiprocessing import Pipe
from multiprocessing.connection import wait

import numpy as np

from machinome._artifact import ArtifactChanged, ArtifactObservation
from machinome.core.processes import Process


@dataclass(frozen=True, eq=False)
class Side:
    """One part of a question: the geometry file its shape was read from, as
    it was then, and where the part stands."""

    name: str
    file: str
    observation: ArtifactObservation
    matrix: np.ndarray


@dataclass(frozen=True, eq=False)
class Question:
    """Two parts to compare, on the `brep` or the `mesh` engine; `parts` is
    how a message names them."""

    path: str
    first: Side
    second: Side
    parts: str


#: The processes waiting for a question. They outlive an assertion, so that
#: the next one does not start them and read the parts again.
_idle = []


class _Worker:

    def __init__(self):
        self.connection, theirs = Pipe()
        self.process = Process(target=_serve, args=(theirs, os.getpid()),
                               daemon=True)
        self.process.start()
        theirs.close()

    def stop(self):
        self.process.kill()
        self.process.join()
        self.connection.close()


def answers(questions, jobs):
    """Yield ``(question, verdict)`` as each is reached, up to `jobs` of them
    compared at the same time, taken in the order given.

    In the place of a verdict stands the exception a comparison raised, or
    None for a question whose file is no longer the one the run read. A process
    that ends before it answers raises a RuntimeError naming its two parts.
    However this ends, no process is left at work.
    """
    waiting = deque(questions)
    busy = {}
    try:
        while waiting or busy:
            while waiting and len(busy) < jobs:
                worker, question = _ready(), waiting.popleft()
                busy[worker.connection] = worker, question
                try:
                    worker.connection.send(question)
                except ConnectionError:
                    pass  # It has ended, as reading its answer will say.
            for connection in wait(list(busy)):
                worker, question = busy[connection]
                try:
                    answer = connection.recv()
                except (EOFError, ConnectionError):
                    worker.process.join()
                    raise RuntimeError(
                        f'the process comparing {question.parts} ended before '
                        f'it answered (exit code {worker.process.exitcode}); '
                        f'if the computer ran out of memory, fewer jobs need '
                        f'less') from None
                _idle.append(busy.pop(connection)[0])
                yield question, answer
    finally:
        for worker, _ in busy.values():
            worker.stop()


def _ready():
    while _idle:
        worker = _idle.pop()
        if worker.process.is_alive():
            return worker
        worker.stop()
    return _Worker()


def close():
    """End every process that is waiting."""
    while _idle:
        _idle.pop().stop()


def _serve(connection, run):
    """The process: answer each question until the run closes its end."""
    # Ctrl-C reaches every process of the terminal; the run ends this one.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    _end_with(run)
    from machinome import test
    # The run applies its policy to the answers, and has found the engine.
    test.set_comparison_policy(test.ComparisonPolicy('brep', 0.0))
    while True:
        try:
            question = connection.recv()
        except EOFError:
            return
        try:
            answer = _answer(question)
        except Exception as error:
            answer = _portable(error)
        connection.send(answer)


def _end_with(run):
    """End this process when the run ends without stopping it, as one killed
    does. Linux only: elsewhere it ends after the comparison it is making."""
    if sys.platform == 'linux':
        PR_SET_PDEATHSIG = 1
        ctypes.CDLL(None).prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
        if os.getppid() != run:
            os._exit(1)


def _answer(question):
    from machinome import test
    read = _brep_shape if question.path == 'brep' else _mesh_solid
    compare = (test._compared_shapes if question.path == 'brep'
               else test._compared_solids)
    try:
        first, second = read(question.first), read(question.second)
    except (ArtifactChanged, FileNotFoundError):
        return None
    return compare(first, second, question.first.name, question.second.name)


def _brep_shape(side):
    from machinome import brep_cache
    shape = brep_cache.cached_shape(side.file)
    if brep_cache.shape_load_observation(
            brep_cache.shape_identity(shape)) != side.observation:
        raise ArtifactChanged(side.file)
    return brep_cache.cached_placement(shape, side.matrix)


def _mesh_solid(side):
    from machinome import test
    return test._DeferredMeshSolid(
        side.file, side.matrix, side.observation).placed(
            test._MESH_NEEDED_BY, test._MESH_REASON)


def _portable(error):
    """`error`, or its words where it cannot be sent to the run whole."""
    try:
        pickle.loads(pickle.dumps(error))
        return error
    except Exception:
        return RuntimeError(f'{type(error).__name__}: {error}')
