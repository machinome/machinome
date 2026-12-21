# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""The Pobeda car's panels showing their file's surfaces, in a copy.

Design "Evidence", task 8.3, adapted from the last cycle's
``archive/2026-12-20-make-a-part-of-a-material/evidence/car_copy.py``. Run
from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/read-a-blend-parts-surface/evidence/car_copy.py

Nothing is written into the car's repository. The script copies, into the
bench's ignored ``tests/_build_materials_evidence/c5/car/``, the
repository's root ``pyproject.toml``, ``pobeda-car-1955/simulation`` and
``gaz-m20-1955/simulation`` with the two package roots' ``__init__.py``,
leaving out ``__pycache__``, and the Blender master the panels read,
``pobeda-car-1955/coachwork/pobeda-body.blend`` (copied, not linked: a
node refuses a source that lies outside its project). In the copy only, one
edit, checked to apply exactly once or the script stops: the two lines of
``Panel.__init__`` (``body/skins.py``) that give a panel its Python colour,
``if color is not None:`` / ``self.color = color``, are removed. The dome
lamp's lens keeps its class's own ``color`` property.

The copy's ``pobeda_car`` is then loaded in a fresh interpreter whose
working directory is the copy, writing no bytecode, with ``SOLID_BUILD_DIR``
and ``TMPDIR`` under ``tests/_build_materials_evidence/c5/car-build/``, a
fresh directory. A first serialization, whose document is discarded, finds
every ``BlenderNode`` part of the tree; each is then prepared
(``_prepare()``), timed together: Blender runs once for the master, and
the 227 parts' STLs and kept surfaces are written. This is the first build
of those parts in a fresh directory, so its seconds are an upper bound of
what the one rebuild after this change costs the car. The body is then
published without building any other part, with the build's own model-path
function, and its model references compared with the repository's
``_build/pobeda_car/viewer.json``, read only: the script stops if any
differs. The body goes to ``tests/_build_materials_evidence/c5/car-copy/
viewer.json`` for the viewer's pictures, and the record, ``car-copy.json``
beside this script, holds its version, the parts showing their file's
surface counted by surface name with the look each publishes, every
report the node said, the warnings and ``git status --short`` of the
repository before and after.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
PYTHON = PACKAGE.parents[1] / '.venv/bin/python'
REPOSITORY = Path('/home/asa/devel/machinome/projects/engines-reconstruction')
EVIDENCE = PACKAGE / 'tests/_build_materials_evidence/c5'
COPY = EVIDENCE / 'car'
OUT = EVIDENCE / 'car-copy'
WORK = EVIDENCE / 'car-build'
MARK = '@@car-copy@@ '

#: (file under pobeda-car-1955/simulation, text, replacement, count).
EDITS = (
    ('body/skins.py',
     '        if color is not None:\n            self.color = color\n',
     '', 1),
)

CHILD = r'''
import time
started = time.monotonic()
import collections, hashlib, json, logging, os, sys, traceback, warnings
MARK, out = sys.argv[1], sys.argv[2]
result = {}
caught = []
said = []


class Said(logging.Handler):
    def emit(self, record):
        said.append([record.name, record.levelname, record.getMessage()])


logging.getLogger('node.blender').addHandler(Said(level=logging.DEBUG))
try:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        from machinome.core import loader
        from machinome.core.builder import get_build_dir
        from machinome.node.blender import BlenderNode
        reference = loader.select_model('pobeda_car').reference
        with loader.project_source_generation(reference) as generation:
            node = loader.load_node(reference, generation=generation)
            from machinome.core.serializer import (
                compiled_clocked, compiled_controls, compiled_program,
                document_body, drivers_table, instructions_table,
                serialize_node, symbolic_document)
            build_dir = get_build_dir()
            result['build_dir'] = build_dir
            result['loaded_seconds'] = round(time.monotonic() - started, 3)

            # The Blender parts, found by a first serialization whose
            # document is discarded.
            parts = []
            def find(rigid):
                if isinstance(rigid, BlenderNode):
                    parts.append(rigid)
                return os.path.relpath(rigid.stl_file, build_dir)
            with symbolic_document(node):
                serialize_node(node, find, graph_values=True)
            result['blender_parts'] = len(parts)
            result['distinct_models'] = len({part.stl_file for part in parts})
            said_before_preparing = len(said)

            # Each prepared: Blender once for the master, every STL and
            # kept surface written.
            preparing = time.monotonic()
            for part in parts:
                part._prepare()
            result['prepare_seconds'] = round(time.monotonic() - preparing, 3)
            result['said_while_preparing'] = said[said_before_preparing:]

            program, initial = compiled_program(node)
            clocked, clocked_initial = compiled_clocked(node)
            if clocked is not None:
                initial = clocked_initial
            said_before_publishing = len(said)
            with symbolic_document(node) as (declarations, instructions):
                root = serialize_node(
                    node, lambda rigid: os.path.relpath(rigid.stl_file, build_dir),
                    graph_values=True)
                drivers = drivers_table(declarations)
                events = instructions_table(
                    instructions,
                    version_five_or_above=program is not None or clocked is not None)
            body = document_body(node, root, drivers, events, program, initial,
                                 controls=compiled_controls(program, initial),
                                 clocked=clocked)
            body['root'] = root
            result['said_while_publishing'] = said[said_before_publishing:]
            text = json.dumps(body, indent=2)
            result['seconds'] = round(time.monotonic() - started, 3)
            with open(out, 'w') as handle:
                handle.write(text)
            result['sha256'] = hashlib.sha256(text.encode()).hexdigest()

            # What each part shows, by its kept file and its colour.
            from machinome.material import SurfaceMaterial
            rows = []
            for part in parts:
                kept = part.basepath + '.surface.json'
                held = json.loads(open(kept).read()) if os.path.exists(kept) else None
                shown = part.color
                file_surface = (held or {}).get('surface')
                from_file = (isinstance(shown, SurfaceMaterial) and file_surface is not None
                             and shown.name == file_surface['name']
                             and getattr(part, '_declared_color', None) is None)
                rows.append({
                    'class': type(part).__name__, 'object': part.blend_object,
                    'model': os.path.relpath(part.stl_file, build_dir),
                    'kept': os.path.exists(kept),
                    'kept_surface': file_surface,
                    'kept_reports': (held or {}).get('reports'),
                    'shown': type(shown).__name__,
                    'shows_its_files_surface': from_file,
                })
            result['parts'] = rows
    result['ok'] = True
except BaseException as error:
    traceback.print_exc()
    result['ok'] = False
    result['error'] = ''.join(traceback.format_exception_only(type(error), error)).strip()[-1500:]
result['said'] = said
counted = {}
for w in caught:
    key = (w.category.__name__, str(w.message)[:240], w.filename, w.lineno)
    counted[key] = counted.get(key, 0) + 1
result['warnings'] = [list(key) + [count] for key, count in sorted(counted.items(), key=str)]
sys.stdout.write('\n' + MARK + json.dumps(result) + '\n')
'''


def status():
    return subprocess.run(['git', '-C', str(REPOSITORY), 'status', '--short'],
                          capture_output=True, text=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).stdout


def make_copy():
    if COPY.exists():
        shutil.rmtree(COPY)
    COPY.mkdir(parents=True)
    shutil.copy2(REPOSITORY / 'pyproject.toml', COPY / 'pyproject.toml')
    skip = shutil.ignore_patterns('__pycache__')
    for package in ('pobeda-car-1955', 'gaz-m20-1955'):
        (COPY / package).mkdir()
        shutil.copy2(REPOSITORY / package / '__init__.py', COPY / package / '__init__.py')
        shutil.copytree(REPOSITORY / package / 'simulation',
                        COPY / package / 'simulation', ignore=skip)
    (COPY / 'pobeda-car-1955/coachwork').mkdir()
    shutil.copy2(REPOSITORY / 'pobeda-car-1955/coachwork/pobeda-body.blend',
                 COPY / 'pobeda-car-1955/coachwork/pobeda-body.blend')
    simulation = COPY / 'pobeda-car-1955/simulation'
    for relative, text, replacement, count in EDITS:
        path = simulation / relative
        source = path.read_text()
        found = source.count(text)
        if found != count:
            sys.exit(f'{relative}: {text!r} found {found} times, not {count}: '
                     f'the car has moved and the recipe does not apply')
        path.write_text(source.replace(text, replacement))


def nodes(entry, path, found):
    found[path] = entry
    for child in entry.get('children', ()):
        nodes(child, f'{path}/{child["name"]}', found)
    return found


def key(look):
    return json.dumps(look, sort_keys=True)


def main():
    before = status()
    head = subprocess.run(['git', '-C', str(REPOSITORY), 'rev-parse', '--short', 'HEAD'],
                          capture_output=True, text=True).stdout.strip()
    started = time.ctime()
    if WORK.exists():
        shutil.rmtree(WORK)
    make_copy()
    OUT.mkdir(parents=True, exist_ok=True)
    (WORK / 'tmp').mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               SOLID_BUILD_DIR=str(WORK / 'build'), TMPDIR=str(WORK / 'tmp'))
    body_path = OUT / 'viewer.json'
    wall = time.monotonic()
    done = subprocess.run([str(PYTHON), '-c', CHILD, MARK, str(body_path)],
                          cwd=COPY, env=env, capture_output=True, text=True,
                          timeout=30 * 60)
    report = None
    for line in reversed(done.stdout.splitlines()):
        if line.startswith(MARK):
            report = json.loads(line[len(MARK):])
            break
    (EVIDENCE / 'car-copy.stderr.log').write_text(done.stderr)
    if report is None or not report.get('ok'):
        print(done.stderr[-4000:])
        print(report and {k: v for k, v in report.items() if k != 'parts'})
        sys.exit('the copy did not publish')
    report['wall_seconds'] = round(time.monotonic() - wall, 2)
    for warning in report['warnings']:
        real = os.path.realpath(warning[2])
        if real.startswith(str(COPY) + os.sep):
            warning[2] = os.path.relpath(real, COPY)
    after = status()

    body = json.loads(body_path.read_text())
    built = json.loads((REPOSITORY / '_build/pobeda_car/viewer.json').read_text())
    ours = nodes(body['root'], body['root']['name'], {})
    theirs = nodes(built['root'], built['root']['name'], {})
    models = {path: entry.get('model') for path, entry in ours.items() if entry.get('model')}
    references = {path: entry.get('model') for path, entry in theirs.items()
                  if entry.get('model')}
    differing = sorted(set(models.items()) ^ set(references.items()))

    # Each Blender part's published look, by the surface its file gives.
    surface_of = {}
    for row in report['parts']:
        name = row['kept_surface']['name'] if row['shows_its_files_surface'] else None
        surface_of.setdefault(row['model'], set()).add(name)
    by_surface = {}
    for path, entry in ours.items():
        model = entry.get('model')
        if model not in surface_of:
            continue
        for name in surface_of[model]:
            slot = by_surface.setdefault(name or '(not the file\'s)', {'parts': 0, 'looks': {}})
            slot['parts'] += 1
            look = key(entry.get('color'))
            slot['looks'][look] = slot['looks'].get(look, 0) + 1
    showing = [row for row in report['parts'] if row['shows_its_files_surface']]
    not_showing = [row for row in report['parts'] if not row['shows_its_files_surface']]
    looks = {}
    for entry in ours.values():
        looks[key(entry.get('color'))] = looks.get(key(entry.get('color')), 0) + 1
    record = {
        'started': started, 'head': head,
        'copy': str(COPY), 'body': str(body_path),
        'edits': [list(edit[:2]) + [edit[3]] for edit in EDITS],
        'status_before': before, 'status_after': after,
        'status_unchanged': before == after,
        'version': body['version'],
        'kind': ('clocked' if 'clocked' in body else
                 'program' if 'program' in body else 'posed'),
        'sha256': report['sha256'],
        'loaded_seconds': report['loaded_seconds'],
        'prepare_seconds': report['prepare_seconds'],
        'prepare_seconds_is': ('the first build of the Blender parts in a fresh directory: '
                               'an upper bound of what the one rebuild after this change '
                               'costs the car'),
        'seconds': report['seconds'],
        'wall_seconds': report['wall_seconds'], 'build_dir': report['build_dir'],
        'blender_parts': report['blender_parts'],
        'distinct_models': report['distinct_models'],
        'showing_their_files_surface': len(showing),
        'not_showing_their_files_surface': [
            {k: row[k] for k in ('class', 'object', 'shown', 'kept_surface')}
            for row in not_showing],
        'by_surface': dict(sorted(by_surface.items())),
        'kept_reports': sorted({report_text for row in report['parts']
                                for report_text in (row['kept_reports'] or [])}),
        'said': report['said'],
        'said_while_preparing': report['said_while_preparing'],
        'said_while_publishing': report['said_while_publishing'],
        'nodes': len(ours),
        'models': len(models), 'built_models': len(references),
        'built_version': built['version'],
        'model_references_differing': differing[:50],
        'model_references_equal': not differing,
        'looks': dict(sorted(looks.items(), key=lambda item: -item[1])),
        'warnings': report['warnings'],
    }
    out = Path(__file__).with_name('car-copy.json')
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: record[k] for k in (
        'version', 'kind', 'sha256', 'loaded_seconds', 'prepare_seconds', 'seconds',
        'wall_seconds', 'blender_parts', 'distinct_models', 'showing_their_files_surface',
        'nodes', 'models', 'built_models', 'model_references_equal', 'status_unchanged')}))
    for name, slot in record['by_surface'].items():
        print(f'{name}: {slot["parts"]} parts, looks {list(slot["looks"].values())}')
    print('not showing:', record['not_showing_their_files_surface'])
    print('said:', len(record['said']), 'kept reports:', record['kept_reports'])
    print('warnings:', sum(w[-1] for w in record['warnings']))
    print(f'written {out}')
    if differing:
        sys.exit(f'{len(differing)} model references differ from the build')


if __name__ == '__main__':
    main()
