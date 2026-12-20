# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Prove that a regenerated corpus moved nothing it already pinned.

Run from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/choose-by-a-condition/evidence/corpus_identity.py save
    python openspec/changes/choose-by-a-condition/evidence/corpus_identity.py check

`save` copies the five committed corpus files, as the planning commit
holds them (read with `git show`), to the bench's ignored
``tests/_build_corpus_save/``. `check` compares each file on the bench with
its saved copy and prints, per file, the count of entries before and
after, and every entry the saved copy carried that the bench's file lost
or changed:

- the parity fixture, by case `key`: the `expected` value must be equal,
  and the `scope` too; its `conversions` and `flexible` sections whole;
- a running corpus, by machine scenario (`name`, `dt`, `steps` and the
  script): the `document` and every tick must be equal;
- a clocked corpus, by machine scenario (`name` and the script): the
  `document` and every recorded request must be equal.

An expression's TEXT may change where the fixture-wide `bindings` table
names a subexpression differently; the parity fixture's case expressions
are compared and the changes counted, but only `key` and `expected` are
the claim.
"""
import json
import subprocess
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
REPOSITORY = PACKAGE.parents[1]
BASE = '62ed21dc'
SAVED = PACKAGE / 'tests/_build_corpus_save'
WIDGET = 'packages/machinome-viewer/machinome/viewer/web/widget/src'
FILES = {
    'parity': f'{WIDGET}/parity-fixture.json',
    'running': 'packages/machinome/tests/running-corpus.json',
    'running (viewer copy)': f'{WIDGET}/running-corpus.json',
    'clocked': 'packages/machinome/tests/clocked-corpus.json',
    'clocked (viewer copy)': f'{WIDGET}/clocked-corpus.json',
}


def saved_path(label):
    return SAVED / (label.replace(' ', '-').replace('(', '').replace(')', '')
                    + '.json')


def save():
    SAVED.mkdir(parents=True, exist_ok=True)
    for label, path in FILES.items():
        text = subprocess.run(['git', '-C', str(REPOSITORY), 'show',
                               f'{BASE}:{path}'], capture_output=True,
                              text=True, check=True).stdout
        saved_path(label).write_text(text)
        print(f'saved {label}: {path} at {BASE}')


def scenario(entry, running):
    keys = ('name', 'dt', 'steps') if running else ('name',)
    return json.dumps([entry.get(key) for key in keys] + [entry['script']],
                      sort_keys=True)


def check_parity(old, new):
    lost, moved, text = [], [], 0
    cases = {case['key']: case for case in new['cases']}
    for case in old['cases']:
        found = cases.get(case['key'])
        if found is None:
            lost.append(case['key'])
        elif (found['expected'] != case['expected']
              or found['scope'] != case['scope']):
            moved.append(case['key'])
        elif found['expression'] != case['expression']:
            text += 1
    sections = [name for name in ('conversions', 'flexible')
                if old[name] != new[name]]
    print(f"  cases {len(old['cases'])} -> {len(new['cases'])}; bindings "
          f"{len(old['bindings'])} -> {len(new['bindings'])}; lost "
          f"{len(lost)}, moved {len(moved)}, expression text changed "
          f"{text}; other sections changed: {sections or 'none'}")
    for key in lost + moved:
        print(f'    {key}')
    return not (lost or moved or sections)


def check_machines(old, new, running):
    record = 'ticks' if running else 'requests'
    found = {}
    for entry in new['machines']:
        found.setdefault(scenario(entry, running), entry)
    lost, moved = [], []
    for entry in old['machines']:
        twin = found.get(scenario(entry, running))
        if twin is None:
            lost.append(entry['name'])
        elif (twin['document'] != entry['document']
              or twin[record] != entry[record]):
            moved.append(entry['name'])
    added = sorted({entry['name'] for entry in new['machines']}
                   - {entry['name'] for entry in old['machines']})
    print(f"  scenarios {len(old['machines'])} -> {len(new['machines'])}; "
          f"lost {len(lost)}, moved {len(moved)}; new machines: "
          f"{', '.join(added) or 'none'}")
    for name in lost + moved:
        print(f'    {name}')
    return not (lost or moved)


def check():
    good = True
    for label, path in FILES.items():
        old = json.loads(saved_path(label).read_text())
        new = json.loads((REPOSITORY / path).read_text())
        print(f'{label}: {path}')
        if label == 'parity':
            good &= check_parity(old, new)
        else:
            good &= check_machines(old, new, label.startswith('running'))
    print('every pinned entry kept' if good else 'SOMETHING PINNED MOVED')
    return good


if __name__ == '__main__':
    if sys.argv[1] == 'save':
        save()
    else:
        sys.exit(0 if check() else 1)
