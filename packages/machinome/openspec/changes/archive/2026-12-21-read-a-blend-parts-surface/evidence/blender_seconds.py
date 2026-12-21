# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Time Blender reading a copy of the Pobeda car's master with the node's
own command line, with the base worker and with the new one.

Run from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/read-a-blend-parts-surface/evidence/blender_seconds.py base
    python openspec/changes/read-a-blend-parts-surface/evidence/blender_seconds.py both

It copies ``pobeda-car-1955/coachwork/pobeda-body.blend`` of the catalogue's
``engines-reconstruction`` (read only) into the bench's ignored
``tests/_build_materials_evidence/c5/master/`` unless an identical copy is
there, writes the base worker there (``git show
2f426ae3:packages/machinome-node-blender/machinome/node/blender/worker.py``),
and runs Blender on the copy five times with ``machinome.node.blender``'s
``_command``, the worker it names replaced by the one being timed: ``base``
runs the base worker five times; ``both`` alternates the base worker and
the installed one (the bench's), five runs each, base first. Each request
names no object, so a run reads every mesh object that renders, as the
car's build does. Each run is timed from outside, from the start of the
process to its end; a run that fails stops the script. The record is
``blender-seconds-<label>.json`` beside this script: every run's worker,
seconds and exit status, the number of objects its ``result.json`` read,
the means, the copy's SHA-256, and ``git status --short`` of the car's
repository before and after.
"""
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
BENCH = PACKAGE.parents[1]
REPOSITORY = Path('/home/asa/devel/machinome/projects/engines-reconstruction')
MASTER = REPOSITORY / 'pobeda-car-1955/coachwork/pobeda-body.blend'
BASE = '2f426ae3'
WORKER_PATH = 'packages/machinome-node-blender/machinome/node/blender/worker.py'
RUNS = 5


def sha(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def status():
    return subprocess.run(['git', '-C', str(REPOSITORY), 'status', '--short'],
                          capture_output=True, text=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).stdout


def run_once(worker, copy, work):
    import machinome.node.blender as node
    blender = shutil.which('blender')
    output = work / 'out'
    shutil.rmtree(output, ignore_errors=True)
    output.mkdir(parents=True)
    request = work / 'request.json'
    request.write_text(json.dumps({'source': str(copy), 'object': None,
                                   'output': str(output)}))
    command = [str(worker) if part == node._WORKER else part
               for part in node._command(blender, str(request))]
    assert str(worker) in command, command
    started = time.monotonic()
    done = subprocess.run(command, cwd=work, capture_output=True, text=True,
                          errors='replace')
    seconds = time.monotonic() - started
    if done.returncode != 0:
        sys.exit(f'Blender failed ({done.returncode}):\n{done.stderr[-3000:]}')
    result = json.loads((output / 'result.json').read_text())
    return {'seconds': round(seconds, 3), 'exit': done.returncode,
            'objects': len(result['objects']),
            'keys': sorted(result)}


def main(label):
    sys.path.insert(0, str(PACKAGE))
    work = PACKAGE / 'tests/_build_materials_evidence/c5/master'
    work.mkdir(parents=True, exist_ok=True)
    before = status()
    copy = work / 'pobeda-body.blend'
    if not copy.exists() or sha(copy) != sha(MASTER):
        shutil.copyfile(MASTER, copy)
    base_worker = work / 'base_worker.py'
    base_worker.write_bytes(subprocess.run(
        ['git', '-C', str(BENCH), 'show', f'{BASE}:{WORKER_PATH}'],
        capture_output=True, check=True).stdout)
    import machinome.node.blender as node
    new_worker = Path(node._WORKER)
    workers = ([('base', base_worker)] if label == 'base'
               else [('base', base_worker), ('new', new_worker)])
    runs = []
    for index in range(RUNS):
        for name, worker in workers:
            entry = {'worker': name, **run_once(worker, copy, work)}
            runs.append(entry)
            print(f"{index} {name}: {entry['seconds']} s, "
                  f"{entry['objects']} objects", flush=True)
    record = {
        'label': label,
        'master': str(MASTER),
        'copy_sha256': sha(copy),
        'master_sha256': sha(MASTER),
        'base_worker_sha256': sha(base_worker),
        'new_worker_sha256': sha(new_worker),
        'blender': subprocess.run(['blender', '--version'], capture_output=True,
                                  text=True).stdout.splitlines()[0],
        'runs': runs,
        'means': {name: round(statistics.mean(
            run['seconds'] for run in runs if run['worker'] == name), 3)
            for name, _ in workers},
        'status_before': before,
        'status_after': status(),
    }
    record['status_unchanged'] = record['status_before'] == record['status_after']
    out = Path(__file__).with_name(f'blender-seconds-{label}.json')
    out.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record['means']), 'unchanged:', record['status_unchanged'])


if __name__ == '__main__':
    main(sys.argv[1])
