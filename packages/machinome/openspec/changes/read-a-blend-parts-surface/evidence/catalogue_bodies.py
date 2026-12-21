# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Publish the document body of every declared model root of three
catalogue repositories, read only.

Copied from the last cycle's ``catalogue_bodies.py``
(``openspec/changes/archive/2026-12-20-make-a-part-of-a-material/evidence/``),
itself adapted from cycle 2's ``color_when_identity.py``; this copy writes
under ``tests/_build_materials_evidence/c5/catalogue-<label>/``. Run from
``packages/machinome`` with the bench's interpreter:

    python openspec/changes/read-a-blend-parts-surface/evidence/catalogue_bodies.py base
    python openspec/changes/read-a-blend-parts-surface/evidence/catalogue_bodies.py after

For each model root the root ``[tool.machinome]`` manifest of
``engines-reconstruction``, ``printing-presses-reconstruction`` and
``enigma-i`` declares, one at a time and each in a fresh interpreter (the
bench's), with its working directory the repository's, as
``scripts/load-projects`` loads one: the root is loaded as ``machinome
build`` loads it and its document body is published without building
geometry, as the corpus generators publish one (``serialize_node`` with
node names for model paths, then ``document_body``, the serialized tree
kept beside it), under ``warnings.simplefilter('always')``. Recorded per
model and run: the body's SHA-256, its version, its kind, the number of its
``bindings`` and of its colour objects (a dict under ``color``), the
warnings raised grouped by category, message, file and line with their
counts, the seconds from the interpreter's first statement to the written
body (``seconds``), and the wall seconds of the process (``wall_seconds``).
Each model has a deadline of 15 minutes. ``--only REPOSITORY:MODEL``
restricts the run to one model and ``--repeat N`` runs each model N times,
for the timing of task 5.3.

Nothing is written into a project: the interpreter writes no bytecode,
``SOLID_BUILD_DIR`` and ``TMPDIR`` are under the bench's ignored
``tests/_build_materials_evidence/c5/catalogue-<label>/``, and the bodies
are written there. ``git status --short`` of each repository is recorded before and
after, and every file under a repository modified after the run began is
listed. The record is ``catalogue-<label>.json`` beside this script.
"""
import argparse
import json
import os
import subprocess
import time
import tomllib
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
BENCH = PACKAGE.parents[1]
PYTHON = BENCH / '.venv/bin/python'
CATALOGUE = Path('/home/asa/devel/machinome/projects')
REPOSITORIES = ('engines-reconstruction', 'printing-presses-reconstruction',
                'enigma-i')
DEADLINE = 15 * 60
MARK = '@@catalogue-bodies@@ '

CHILD = r'''
import time
started = time.monotonic()
import hashlib, json, os, sys, traceback, warnings
MARK, name, out = sys.argv[1], sys.argv[2] or None, sys.argv[3]
result = {'model': name}
caught = []
def colors(entry, found):
    if isinstance(entry.get('color'), dict):
        found.append(entry['color'])
    for child in entry.get('children', ()):
        colors(child, found)
    return found
try:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        from machinome.core import loader
        reference = loader.select_model(name).reference
        context = loader.project_source_generation(reference)
        with context as generation:
            node = loader.load_node(reference, generation=generation)
            result['loaded_seconds'] = round(time.monotonic() - started, 3)
            from machinome.core.serializer import (
                compiled_clocked, compiled_controls, compiled_program,
                document_body, drivers_table, instructions_table,
                serialize_node, symbolic_document)
            program, initial = compiled_program(node)
            clocked, clocked_initial = compiled_clocked(node)
            if clocked is not None:
                initial = clocked_initial
            with symbolic_document(node) as (declarations, instructions):
                root = serialize_node(node, lambda rigid: rigid.name,
                                      graph_values=True)
                drivers = drivers_table(declarations)
                events = instructions_table(
                    instructions,
                    version_five_or_above=program is not None or clocked is not None)
            body = document_body(node, root, drivers, events, program, initial,
                                 controls=compiled_controls(program, initial),
                                 clocked=clocked)
            body['root'] = root
            text = json.dumps(body, indent=2)
            result['seconds'] = round(time.monotonic() - started, 3)
            with open(out, 'w') as handle:
                handle.write(text)
            result['sha256'] = hashlib.sha256(text.encode()).hexdigest()
            result['version'] = body['version']
            result['bindings'] = len(body.get('bindings', ()))
            result['colors'] = len(colors(root, []))
            result['kind'] = ('clocked' if 'clocked' in body else
                              'program' if 'program' in body else 'posed')
    result['ok'] = True
except BaseException as error:
    traceback.print_exc()
    result['ok'] = False
    result['error'] = ''.join(traceback.format_exception_only(type(error), error)).strip()[-600:]
counted = {}
for w in caught:
    key = (w.category.__name__, str(w.message)[:240], w.filename, w.lineno)
    counted[key] = counted.get(key, 0) + 1
result['warnings'] = [list(key) + [count] for key, count in sorted(counted.items(), key=str)]
sys.stdout.write('\n' + MARK + json.dumps(result) + '\n')
'''


def status(repository):
    return subprocess.run(['git', '-C', str(repository), 'status', '--short'],
                          capture_output=True, text=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).stdout


def run_one(repository, model, out, work):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               SOLID_BUILD_DIR=str(work / f'build--{repository.name}--{model}'),
               TMPDIR=str(work / 'tmp'))
    started = time.monotonic()
    process = subprocess.Popen(
        [str(PYTHON), '-c', CHILD, MARK, model, str(out)],
        cwd=repository, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        errors='replace', start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=DEADLINE)
        report = None
        for line in reversed(stdout.splitlines()):
            if line.startswith(MARK):
                report = json.loads(line[len(MARK):])
                break
        if report is None:
            report = {'ok': False, 'error': 'no report', 'stderr': stderr[-2000:]}
        elif not report.get('ok'):
            report['stderr'] = stderr[-2000:]
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, 9)
        process.communicate()
        report = {'ok': False, 'error': f'past the {DEADLINE} s deadline'}
    report['wall_seconds'] = round(time.monotonic() - started, 2)
    for warning in report.get('warnings', ()):
        real = os.path.realpath(warning[2])
        root = os.path.realpath(repository)
        if real.startswith(root + os.sep):
            warning[2] = os.path.relpath(real, root)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('label')
    parser.add_argument('--only', default=None, help='REPOSITORY:MODEL')
    parser.add_argument('--repeat', type=int, default=1)
    args = parser.parse_args()
    work = PACKAGE / 'tests/_build_materials_evidence/c5' / f'catalogue-{args.label}'
    (work / 'tmp').mkdir(parents=True, exist_ok=True)
    marker = work / 'started'
    marker.write_text(time.ctime() + '\n')
    record = {'label': args.label, 'python': str(PYTHON), 'repeat': args.repeat,
              'repositories': {}}
    only_repository, only_model = (args.only.split(':', 1) if args.only
                                   else (None, None))
    for name in REPOSITORIES:
        if only_repository is not None and name != only_repository:
            continue
        repository = CATALOGUE / name
        with open(repository / 'pyproject.toml', 'rb') as handle:
            table = tomllib.load(handle)['tool']['machinome']
        # A manifest with no `models` table declares its one model by
        # `model`, which the loader selects when no name is given.
        models = list(table['models']) if table.get('models') else ['']
        entry = {'status_before': status(repository), 'models': {}}
        record['repositories'][name] = entry
        for model in models:
            if only_model is not None and model != only_model:
                continue
            runs = []
            for index in range(args.repeat):
                out = work / f'{name}--{model}--{index}.json'
                report = run_one(repository, model, out, work)
                runs.append(report)
                print(f"{name} {model} #{index}: ok={report.get('ok')} "
                      f"version={report.get('version')} "
                      f"sha={str(report.get('sha256'))[:12]} "
                      f"seconds={report.get('seconds')} wall={report['wall_seconds']} "
                      f"warnings={sum(w[-1] for w in report.get('warnings', ()))} "
                      f"error={report.get('error', '')[:200]}", flush=True)
            entry['models'][model] = runs[0] if args.repeat == 1 else runs
        entry['status_after'] = status(repository)
        entry['status_unchanged'] = entry['status_before'] == entry['status_after']
        newer = subprocess.run(['find', str(repository), '-newer', str(marker),
                                '-not', '-type', 'd', '-not', '-path', '*/.git/*'],
                               capture_output=True, text=True).stdout.split('\n')
        entry['modified_during_run'] = [f for f in newer if f]
    out = Path(__file__).with_name(f'catalogue-{args.label}.json')
    out.write_text(json.dumps(record, indent=2) + '\n')
    print(f'written {out}')


if __name__ == '__main__':
    main()
