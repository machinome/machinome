# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Publish the catalogue's color_when models' document bodies, read only.

Run from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/choose-by-a-condition/evidence/color_when_identity.py base

For each model root the root ``[tool.machinome]`` manifest of
``engines-reconstruction``, ``printing-presses-reconstruction`` and
``enigma-i`` declares, one at a time and each in a fresh interpreter
(the bench's), with its working directory the repository's, as
``scripts/load-projects`` loads one: the root is loaded as ``machinome
build`` loads it; when one of the repository's files that call
``color_when`` is among the modules it imported, its document body is
published without building geometry, as the corpus generators publish
one (``serialize_node`` with node names for model paths, then
``document_body``, the serialized tree kept beside it). Recorded per
model: whether it reaches a color_when file, the body's SHA-256, its
version, the number of its ``bindings`` and of its colour objects, the
warnings raised (category, message, file, line, count), and the seconds
taken. Each model has a deadline of 15 minutes.

Nothing is written into a project: the interpreter writes no bytecode,
``SOLID_BUILD_DIR`` and ``TMPDIR`` are under the bench's ignored
``tests/_build_when_evidence/<label>/``, and the bodies are written there.
``git status --short`` of each repository is recorded before and after,
and every file under a repository modified after the run began is listed.
The record is ``catalogue-<label>.json`` beside this script.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import tomllib
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
BENCH = PACKAGE.parents[1]
PYTHON = BENCH / '.venv/bin/python'
CATALOGUE = Path('/home/asa/devel/machinome/projects')
REPOSITORIES = ('engines-reconstruction', 'printing-presses-reconstruction',
                'enigma-i')
SKIP = ('/WTs/', '/_build', '/sources/', '/.cache/', '/.venv/',
        '/node_modules/', '/.git/')
DEADLINE = 15 * 60
MARK = '@@color-when-identity@@ '

CHILD = r'''
import hashlib, json, os, sys, time, traceback, warnings
MARK, name, files, out = sys.argv[1], sys.argv[2] or None, json.loads(sys.argv[3]), sys.argv[4]
result = {'model': name}
started = time.monotonic()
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
            loaded = {os.path.realpath(getattr(m, '__file__', '') or '')
                      for m in list(sys.modules.values())}
            reached = sorted(f for f in files if os.path.realpath(f) in loaded)
            result['reaches'] = reached
            if reached:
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
result['seconds'] = round(time.monotonic() - started, 2)
sys.stdout.write('\n' + MARK + json.dumps(result) + '\n')
'''


def callers(repository):
    """The repository's files that call color_when, outside its scratch."""
    found = subprocess.run(['grep', '-rl', '--include=*.py', 'color_when', str(repository)],
                           capture_output=True, text=True).stdout.split()
    return sorted(f for f in found if not any(part in f for part in SKIP))


def status(repository):
    return subprocess.run(['git', '-C', str(repository), 'status', '--short'],
                          capture_output=True, text=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).stdout


def main(label):
    work = PACKAGE / 'tests/_build_when_evidence' / label
    (work / 'tmp').mkdir(parents=True, exist_ok=True)
    marker = work / 'started'
    marker.write_text(time.ctime() + '\n')
    record = {'label': label, 'python': str(PYTHON), 'repositories': {}}
    for name in REPOSITORIES:
        repository = CATALOGUE / name
        with open(repository / 'pyproject.toml', 'rb') as handle:
            table = tomllib.load(handle)['tool']['machinome']
        # A manifest with no `models` table declares its one model by
        # `model`, which the loader selects when no name is given.
        models = list(table['models']) if table.get('models') else ['']
        files = callers(repository)
        entry = {'status_before': status(repository), 'callers': [
            os.path.relpath(f, repository) for f in files], 'models': {}}
        record['repositories'][name] = entry
        for model in models:
            out = work / f'{name}--{model}.json'
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                       SOLID_BUILD_DIR=str(work / f'build--{name}--{model}'),
                       TMPDIR=str(work / 'tmp'))
            started = time.monotonic()
            process = subprocess.Popen(
                [str(PYTHON), '-c', CHILD, MARK, model, json.dumps(files), str(out)],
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
                    report = {'ok': False, 'error': 'no report',
                              'stderr': stderr[-2000:]}
                elif not report.get('ok'):
                    report['stderr'] = stderr[-2000:]
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, 9)
                process.communicate()
                report = {'ok': False, 'error': f'past the {DEADLINE} s deadline'}
            report['wall_seconds'] = round(time.monotonic() - started, 2)
            for warning in report.get('warnings', ()):
                warning[2] = os.path.relpath(warning[2], repository) \
                    if warning[2].startswith(str(repository)) else warning[2]
            report['reaches'] = [os.path.relpath(f, repository)
                                 for f in report.get('reaches', ())]
            entry['models'][model] = report
            print(f"{name} {model}: ok={report.get('ok')} reaches={len(report['reaches'])} "
                  f"version={report.get('version')} sha={str(report.get('sha256'))[:12]} "
                  f"seconds={report['wall_seconds']} "
                  f"error={report.get('error', '')[:200]}", flush=True)
        entry['status_after'] = status(repository)
        entry['status_unchanged'] = entry['status_before'] == entry['status_after']
        newer = subprocess.run(['find', str(repository), '-newer', str(marker),
                                '-not', '-type', 'd'],
                               capture_output=True, text=True).stdout.split('\n')
        entry['modified_during_run'] = [f for f in newer if f]
    out = Path(__file__).with_name(f'catalogue-{label}.json')
    out.write_text(json.dumps(record, indent=2) + '\n')
    print(f'written {out}')


if __name__ == '__main__':
    main(sys.argv[1])
