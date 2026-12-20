# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Keep every committed corpus scenario as committed and add the new ones
the generator wrote.

Run from ``packages/machinome`` with the bench's interpreter, after the
generators have written the bench's corpora and `corpus_identity.py save`
has kept the committed ones:

    python openspec/changes/choose-by-a-condition/evidence/append_new_scenarios.py

Why: the committed running corpus is not what its generator writes on the
planning commit (`base_generation.py`): its 28 scenarios keep the
documents they were published with, versions 5 to 10, as the historical
controls `tests/source_timing_compatibility.py` reads them as, and the
generator now writes every one at version 11, two of them with ticks that
differ in the last bits. The viewer's committed clocked copy lacks one
scenario the framework's copy has carried since `c8e5e124`. Writing the
generator's whole output would replace those committed entries, which is
not this change's to do. So each file below is rewritten as its committed
entries, unchanged and in their order, followed by the scenarios the
generator wrote that the committed file did not carry, exactly as the
generator wrote them.
"""
import json
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
WIDGET = PACKAGE.parent / 'machinome-viewer/machinome/viewer/web/widget/src'
SAVED = PACKAGE / 'tests/_build_corpus_save'
FILES = (
    # (committed copy saved, the generator's output, the file to write)
    ('running.json', PACKAGE / 'tests/running-corpus.json',
     PACKAGE / 'tests/running-corpus.json', True),
    ('running-viewer-copy.json', PACKAGE / 'tests/running-corpus.json',
     WIDGET / 'running-corpus.json', True),
    ('clocked.json', PACKAGE / 'tests/clocked-corpus.json',
     PACKAGE / 'tests/clocked-corpus.json', False),
    ('clocked-viewer-copy.json', PACKAGE / 'tests/clocked-corpus.json',
     WIDGET / 'clocked-corpus.json', False),
)


def scenario(entry, running):
    keys = ('name', 'dt', 'steps') if running else ('name',)
    return json.dumps([entry.get(key) for key in keys] + [entry['script']],
                      sort_keys=True)


def main():
    generated = {}
    for saved, source, target, running in FILES:
        if source not in generated:
            generated[source] = json.loads(source.read_text())
    for saved, source, target, running in FILES:
        committed = json.loads((SAVED / saved).read_text())
        known = {scenario(entry, running) for entry in committed['machines']}
        added = [entry for entry in generated[source]['machines']
                 if scenario(entry, running) not in known
                 and entry['name'] in ('Feed', 'LatchedSeat', 'Bench')]
        committed['machines'].extend(added)
        with open(target, 'w') as handle:
            json.dump(committed, handle, indent=2)
            handle.write('\n')
        print(f'{target.relative_to(PACKAGE.parent)}: '
              f'{len(committed["machines"]) - len(added)} committed + '
              f'{len(added)} new ({", ".join(e["name"] for e in added)})')


if __name__ == '__main__':
    main()
