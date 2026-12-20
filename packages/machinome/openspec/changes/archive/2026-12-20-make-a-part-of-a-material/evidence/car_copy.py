# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""The Pobeda car's colour constants tried as materials, in a copy.

Design "Evidence", task 8.3. Run from ``packages/machinome`` with the
bench's interpreter:

    python openspec/changes/make-a-part-of-a-material/evidence/car_copy.py

Nothing is written into the car's repository. The script copies, into the
bench's ignored ``tests/_build_materials_evidence/car/``, the repository's
root ``pyproject.toml``, ``pobeda-car-1955/simulation`` and
``gaz-m20-1955/simulation`` (which the car imports through
``common/geometry.py``), with the two package roots' ``__init__.py`` that
make them importable, leaving out ``__pycache__``, and the Blender file the
panels read, ``pobeda-car-1955/coachwork/pobeda-body.blend``. The design
asked for that directory to be linked; a link was tried first and refused,
since it resolves outside the copy and a node refuses a source that lies
outside its project, so the file is copied. In the copy only, each edit checked to apply
exactly where expected, or the script stops:

- ``body/forms.py``: ``PAINT``, ``BRIGHT`` and ``GASKET`` become
  ``SurfaceMaterial``s of their own colours (paint at roughness 0.3,
  chrome at metallic 1 and roughness 0.05, rubber at roughness 0.9: the
  applier's choice, the design naming none), and ``GLASS`` becomes
  ``Material('glass', base_color=<its colour>, transmission_weight=1)``;
- ``FixedGlass`` (``body/skins.py``) and ``MovingGlass``
  (``body/doors/panes.py``) declare ``material = GLASS``;
- every pane given ``color=GLASS`` is given ``color=None``.

The copy's ``pobeda_car`` is then loaded, in a fresh interpreter whose
working directory is the copy, writing no bytecode, with
``SOLID_BUILD_DIR`` and ``TMPDIR`` under ``tests/_build_materials_evidence/
car-build/``, and its document body published without building geometry,
as ``catalogue_bodies.py`` publishes one, but with the build's own
model-path function (each model's STL path relative to the build
directory). Its model references, by node path, are compared with the
repository's ``_build/pobeda_car/viewer.json``, read only, and the script
stops if any differs. The body is written to
``tests/_build_materials_evidence/car-copy/viewer.json`` for the viewer's
companion to draw on the build's meshes, and the record, ``car-copy.json``
beside this script, holds its version, its kind, its looks counted by value
with the panes' own, its warnings grouped by category and place, and
``git status --short`` of the repository before and after.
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
EVIDENCE = PACKAGE / 'tests/_build_materials_evidence'
COPY = EVIDENCE / 'car'
OUT = EVIDENCE / 'car-copy'
WORK = EVIDENCE / 'car-build'
MARK = '@@car-copy@@ '

#: (file under pobeda-car-1955/simulation, text, replacement, count).
EDITS = (
    ('body/forms.py',
     'from machinome.parameters import Flag\n',
     'from machinome.parameters import Flag\n'
     'from machinome.material import Material, SurfaceMaterial\n', 1),
    ('body/forms.py', 'PAINT = "#5288a4"\n',
     'PAINT = SurfaceMaterial("paint", base_color="#5288a4", roughness=0.3)\n', 1),
    ('body/forms.py', 'GLASS = "#5c7b89"\n',
     'GLASS = Material("glass", base_color="#5c7b89", transmission_weight=1)\n', 1),
    ('body/forms.py', 'BRIGHT = "#e1e5de"\n',
     'BRIGHT = SurfaceMaterial("chrome", base_color="#e1e5de", metallic=1,'
     ' roughness=0.05)\n', 1),
    ('body/forms.py', 'GASKET = "#252d30"\n',
     'GASKET = SurfaceMaterial("rubber", base_color="#252d30", roughness=0.9)\n', 1),
    ('body/skins.py', 'from .forms import PAINT\n',
     'from .forms import GLASS, PAINT\n', 1),
    ('body/skins.py', 'class FixedGlass(Exterior):\n    layers = GLAZING\n',
     'class FixedGlass(Exterior):\n    layers = GLAZING\n    material = GLASS\n', 1),
    ('body/doors/panes.py',
     'class MovingGlass(DoorSkin):\n    layers = GLAZING, WINDER\n',
     'class MovingGlass(DoorSkin):\n    layers = GLAZING, WINDER\n'
     '    material = GLASS\n', 1),
    ('body/shell/screen.py', 'color=GLASS', 'color=None', 2),
    ('body/shell/crown.py', 'color=GLASS', 'color=None', 1),
    ('body/doors/panes.py', 'color=GLASS', 'color=None', 2),
)

CHILD = r'''
import time
started = time.monotonic()
import hashlib, json, os, sys, traceback, warnings
MARK, out = sys.argv[1], sys.argv[2]
result = {}
caught = []
try:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        from machinome.core import loader
        from machinome.core.builder import get_build_dir
        reference = loader.select_model('pobeda_car').reference
        with loader.project_source_generation(reference) as generation:
            node = loader.load_node(reference, generation=generation)
            from machinome.core.serializer import (
                compiled_clocked, compiled_controls, compiled_program,
                document_body, drivers_table, instructions_table,
                serialize_node, symbolic_document)
            build_dir = get_build_dir()
            result['build_dir'] = build_dir
            program, initial = compiled_program(node)
            clocked, clocked_initial = compiled_clocked(node)
            if clocked is not None:
                initial = clocked_initial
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
            text = json.dumps(body, indent=2)
            result['seconds'] = round(time.monotonic() - started, 3)
            with open(out, 'w') as handle:
                handle.write(text)
            result['sha256'] = hashlib.sha256(text.encode()).hexdigest()
    result['ok'] = True
except BaseException as error:
    traceback.print_exc()
    result['ok'] = False
    result['error'] = ''.join(traceback.format_exception_only(type(error), error)).strip()[-1500:]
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
    # Copied, not linked: a link resolves outside the copy, and a node
    # refuses a source that lies outside its project.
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
    started = time.ctime()
    make_copy()
    OUT.mkdir(parents=True, exist_ok=True)
    (WORK / 'tmp').mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               SOLID_BUILD_DIR=str(WORK / 'build'), TMPDIR=str(WORK / 'tmp'))
    body_path = OUT / 'viewer.json'
    wall = time.monotonic()
    done = subprocess.run([str(PYTHON), '-c', CHILD, MARK, str(body_path)],
                          cwd=COPY, env=env, capture_output=True, text=True,
                          timeout=15 * 60)
    report = None
    for line in reversed(done.stdout.splitlines()):
        if line.startswith(MARK):
            report = json.loads(line[len(MARK):])
            break
    if report is None or not report.get('ok'):
        print(done.stderr[-4000:])
        print(report)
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
    looks = {}
    for entry in ours.values():
        looks.setdefault(key(entry.get('color')), 0)
        looks[key(entry.get('color'))] += 1
    panes = {path: entry.get('color') for path, entry in ours.items()
             if isinstance(entry.get('color'), dict)
             and entry['color'].get('transmission_weight', 0) > 0}
    record = {
        'started': started,
        'copy': str(COPY), 'body': str(body_path),
        'edits': [list(edit[:2]) + [edit[3]] for edit in EDITS],
        'status_before': before, 'status_after': after,
        'status_unchanged': before == after,
        'version': body['version'],
        'kind': ('clocked' if 'clocked' in body else
                 'program' if 'program' in body else 'posed'),
        'sha256': report['sha256'], 'seconds': report['seconds'],
        'wall_seconds': report['wall_seconds'], 'build_dir': report['build_dir'],
        'nodes': len(ours),
        'models': len(models), 'built_models': len(references),
        'built_version': built['version'],
        'model_references_differing': differing[:50],
        'model_references_equal': not differing,
        'looks': dict(sorted(looks.items(), key=lambda item: -item[1])),
        'see_through': panes,
        'warnings': report['warnings'],
    }
    out = Path(__file__).with_name('car-copy.json')
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: record[k] for k in (
        'version', 'kind', 'sha256', 'seconds', 'wall_seconds', 'nodes', 'models',
        'built_models', 'model_references_equal', 'status_unchanged')}))
    print('see-through parts:', len(panes))
    print('warnings:', sum(w[-1] for w in record['warnings']))
    print(f'written {out}')
    if differing:
        sys.exit(f'{len(differing)} model references differ from the build')


if __name__ == '__main__':
    main()
