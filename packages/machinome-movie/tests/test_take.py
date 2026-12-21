"""Layer 1: a take, declared and recorded.

A `Take` names the steps a machine is asked to make and the marks its shots
cut on; its class refuses by name what it cannot film; evaluation records
the take once through the framework's simulation, sending each step's
signal and letting its duration pass, twice identically, and the document
check holds a take document to its export and to the replay of its steps,
the clock included. The fixture is the framework tutorial's counter
(`models/counter.py`), its take `Turns` (`videos/turns.py`) and the movie
`count`.
"""

import builtins
import copy
import io
import json
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from machinome.simulation import Driver, Instruction
from machinome.movie import (Camera, Chapter, Format, Frame, Loop, Mark, Move, Movie, MovieError,
                             Narration, Narrator, Shot, Take, Trigger, View, check_document, dumps,
                             evaluate)

from models.counter import Counter
from models.two_cranks import TwoCranks
from videos.count.movie import Count
from videos.turns import Turns

from conftest import PROJECT

EXPORT = PROJECT / 'export' / 'counter'
MANIFEST = json.loads((EXPORT / 'manifest.json').read_text())
IDENTITY = MANIFEST['machine']['identity']
RELATION = '(crank, units, tens) commits (units, tens)'


def refused(*names):
    """Assert the block raises MovieError naming every one of `names`."""
    class Check:
        def __enter__(self):
            self.raised = pytest.raises(MovieError)
            self.info = self.raised.__enter__()
            return self.info

        def __exit__(self, *exc):
            handled = self.raised.__exit__(*exc)
            message = str(self.info.value)
            for name in names:
                assert name in message, f'{name!r} not named in: {message}'
            return handled
    return Check()


def take(*steps, model=Counter, export='fixtures/project/export/counter', **body):
    """A take on the fixture counter whose body is `steps` and `body`."""
    namespace = {'model': model, 'export': export, 'readiness': 'A test take.',
                 'steps': list(steps), **body}
    return type('Trial', (Take,), namespace)


##############################################
# Declarations

def test_the_counters_take():
    assert [(p.id, p.at, p.duration, p.input, p.instruction) for p in Turns.schedule] == [
        ('step-1', 0, 2.0, None, 'Turn once'),
        ('step-2', 2.0, 4, 'crank', None),
        ('step-3', 6.0, 2.0, None, 'Turn once')]
    assert Turns.length == 8
    assert Turns.marks == {'one': 2, 'nine': 6, 'ten': 8}
    assert Turns.schedule[1].to == 3240 and Turns.schedule[1].by is None


def decimal_steps():
    """Three moves of 1.2 s with a mark after each: summed as floats, the
    third mark is 3.5999999999999996 (finding 7 of the Curta film)."""
    return take(Move(Counter.crank, by=360, over=1.2), Mark('first'),
                Move(Counter.crank, by=360, over=1.2), Mark('second'),
                Move(Counter.crank, by=360, over=1.2), Mark('third'), front=camera())


def test_take_time_is_the_exact_sum_of_the_written_durations():
    trial = decimal_steps()
    assert [repr(p.at) for p in trial.schedule] == ['0', '1.2', '2.4']
    assert {name: repr(at) for name, at in trial.marks.items()} == {
        'first': '1.2', 'second': '2.4', 'third': '3.6'}
    assert repr(trial.length) == '3.6'


def test_an_instructions_duration_is_summed_exactly_with_the_moves():
    trial = take(Move(Counter.crank, by=360, over=0.1), Move(Counter.crank, by=360, over=0.2),
                 Mark('moved'), Trigger('Turn once'), Mark('turned'), front=camera())
    assert {name: repr(at) for name, at in trial.marks.items()} == {'moved': '0.3',
                                                                      'turned': '2.3'}


def test_an_input_is_the_models_driver_or_the_frameworks_id():
    by_name = take(Move('crank', by=360, over=1))
    assert by_name.schedule[0].input == 'crank' and by_name.schedule[0].by == 360
    by_declaration = take(Move(Counter.crank, by=360, over=1))
    assert by_declaration.schedule[0].input == 'crank'


def test_an_instruction_is_named_or_the_one_the_table_holds():
    held = take(Trigger(Counter.instructions['Turn once']))
    assert held.schedule[0].instruction == 'Turn once'
    assert held.schedule[0].duration == 2.0


def test_a_mark_before_every_step_is_the_initial_instant():
    # The contract: "a mark at 0 is the initial bank".
    assert take(Mark('rest'), Trigger('Turn once')).marks == {'rest': 0}


def test_a_step_that_is_neither_a_move_a_trigger_nor_a_mark():
    with refused('Take Trial', 'steps[1]', "'Turn once'", 'Move', 'Trigger', 'Mark'):
        take(Trigger('Turn once'), 'Turn once')


@pytest.mark.parametrize('to, by', [(3, 4), (None, None)])
def test_a_move_says_where_or_how_far(to, by):
    with refused('Take Trial', 'steps[0]', 'Move(Counter.crank', 'to=', 'by='):
        take(Move(Counter.crank, to=to, by=by, over=1))


@pytest.mark.parametrize('over', [None, 0, -1, True, 'slow', float('inf')])
def test_a_move_is_drawn_over_a_positive_number_of_seconds(over):
    with refused('Take Trial', 'steps[0]', 'over'):
        take(Move(Counter.crank, by=360, over=over))


@pytest.mark.parametrize('to', [True, 'far', float('nan')])
def test_a_move_goes_to_a_number(to):
    with refused('Take Trial', 'steps[0]', 'to'):
        take(Move(Counter.crank, to=to, over=1))


def test_an_input_the_model_does_not_declare():
    stray = Driver(default=0.0, range=(0.0, 1.0))
    with refused('Take Trial', 'steps[0]', 'Counter', 'driver'):
        take(Move(stray, by=1, over=1))
    with refused('Take Trial', 'steps[0]', 'units', 'State', 'driver'):
        take(Move(Counter.units, to=1, over=1))
    with refused('Take Trial', 'steps[0]', '42'):
        take(Move(42, by=1, over=1))


def test_an_instruction_the_model_does_not_declare():
    with refused('Take Trial', 'steps[0]', 'Turn twice', 'Turn once', 'instructions'):
        take(Trigger('Turn twice'))
    with refused('Take Trial', 'steps[0]', 'instructions'):
        take(Trigger(Instruction(by={'crank': 360.0}, duration=2.0)))


class Snapping(Counter):
    instructions = {'Snap': Instruction(by={'crank': 360.0}, duration=0.0)}


def test_an_instruction_drawn_over_no_time():
    with refused('Take Trial', 'steps[0]', 'Snap', 'duration'):
        take(Trigger('Snap'), model=Snapping)


@pytest.mark.parametrize('name', ['nine turns', '9th', '', None])
def test_a_mark_is_a_name(name):
    with refused('Take Trial', 'steps[1]', 'mark'):
        take(Trigger('Turn once'), Mark(name))


def test_a_mark_named_twice():
    with refused('Take Trial', 'steps[3]', "'one'", 'twice'):
        take(Trigger('Turn once'), Mark('one'), Trigger('Turn once'), Mark('one'))


def test_two_marks_at_one_instant():
    with refused('Take Trial', 'steps[2]', "'once'", "'single'", 'instant'):
        take(Trigger('Turn once'), Mark('once'), Mark('single'))


@pytest.mark.parametrize('steps', [[], [Mark('rest')]])
def test_a_take_with_no_steps(steps):
    with refused('Take Trial', 'no steps', 'Move', 'Trigger'):
        take(*steps)


def test_a_take_writes_no_marks():
    with refused('Take Trial', 'marks', 'Mark('):
        take(Trigger('Turn once'), marks={'one': 2})


@pytest.mark.parametrize('attribute', ['model', 'export', 'readiness', 'steps'])
def test_a_take_needs_its_declarations(attribute):
    namespace = {'model': Counter, 'export': 'x', 'readiness': 'r', 'steps': [Trigger('Turn once')]}
    del namespace[attribute]
    with refused('Take Trial', attribute):
        type('Trial', (Take,), namespace)


def test_steps_are_a_list():
    with refused('Take Trial', 'steps'):
        type('Trial', (Take,), {'model': Counter, 'export': 'x', 'readiness': 'r',
                                'steps': Trigger('Turn once')})


def test_a_class_declared_on_loop_is_refused_naming_take():
    # A machine's performance in a movie is written as a Take.
    with refused('Playground', 'Loop', 'Take'):
        class Playground(Loop):
            model = Counter
            export = 'fixtures/project/export/counter'
            marks = {'rise': 5}
            readiness = 'A loop of the counter.'
            front = camera()


def one_shot(model):
    class Only(Chapter):
        lines = Narration("The counter turns.")
        view = View(Turns, camera=Turns.front)
        whole = Shot(Frame, {Frame.stage: view}, until=lines.end(), model=model)
    return Only


@pytest.mark.parametrize('model, field', [
    (lambda: Turns.run('nine', 9), '9'),
    (lambda: Turns.run(8.5, 'one'), '8.5'),
    (lambda: Turns.keys({0: 'one', 2: 8.25}), '8.25'),
])
def test_model_time_outside_the_take(model, field):
    with refused('Only.whole', 'outside the take', 'Turns', field):
        one_shot(model())


def test_model_time_to_the_end_of_the_take():
    one_shot(Turns.run(0, 8))
    one_shot(Turns.run('nine', 'ten'))


def test_a_view_on_a_take_and_a_camera_of_another():
    class Other(Take):
        model = Counter
        export = '../export/counter'
        readiness = 'Another take.'
        steps = [Trigger('Turn once')]
        side = Camera(position=(1, 2, 3), target=(0, 0, 0), fov=30)

    with refused('camera side', 'Other', 'Turns'):
        class Wrong(Chapter):
            lines = Narration("The counter turns.")
            view = View(Turns, camera=Other.side)
            whole = Shot(Frame, {Frame.stage: view}, until=lines.end(), model=Turns.run(0, 2))


##############################################
# Evaluation

@pytest.fixture(scope='module')
def count():
    return evaluate(Count, name='count')


def test_the_model_block_and_the_marks_name_no_time_mode(count):
    assert count['model'] == {
        'manifest': '../../export/counter/manifest.json',
        'expectedDurationSeconds': 8,
        'sourceRevision': json.loads((EXPORT / 'manifest.json').read_text())['source']['revision'],
        'readiness': "Exported by machinome export; the drums count the crank's turns and carry."}
    assert count['marks'] == {'one': 2, 'nine': 6, 'ten': 8}


def test_the_take_is_what_each_run_did_and_its_banks_hold_the_clock(count):
    recorded = count['take']
    assert 'kind' not in recorded
    assert recorded['identity'] == IDENTITY
    assert recorded['initial'] == {'crank': 0, 'tens': 0, 'time': 0, 'units': 0}
    first, move, carry = recorded['steps']
    assert first == {'id': 'step-1', 'at': 0, 'duration': 2, 'input': 'crank', 'by': 360,
                     'origin': 0, 'end': 360, 'admitted': 360,
                     'commits': [{'fraction': 1, 'value': 360, 'targets': {'tens': 0, 'units': 1},
                                  'relations': [RELATION]}],
                     'stops': []}
    assert {key: move[key] for key in ('id', 'at', 'duration', 'input', 'to', 'origin', 'end',
                                       'admitted', 'stops')} == {
        'id': 'step-2', 'at': 2, 'duration': 4, 'input': 'crank', 'to': 3240, 'origin': 360,
        'end': 3240, 'admitted': 2880, 'stops': []}
    assert 'by' not in move
    assert [c['fraction'] for c in move['commits']] == [k / 8 for k in range(1, 9)]
    assert [c['value'] for c in move['commits']] == [360 * k for k in range(2, 10)]
    assert [c['targets'] for c in move['commits']] == [{'tens': 0, 'units': u} for u in range(2, 10)]
    assert carry['commits'] == [{'fraction': 1, 'value': 3600, 'targets': {'tens': 1, 'units': 0},
                                 'relations': [RELATION]}]
    assert recorded['banks'] == {'one': {'crank': 360, 'tens': 0, 'time': 2, 'units': 1},
                                 'nine': {'crank': 3240, 'tens': 0, 'time': 6, 'units': 9},
                                 'ten': {'crank': 3600, 'tens': 1, 'time': 8, 'units': 0}}


def test_the_shots_run_take_time_between_marks(count):
    shots = count['chapters'][0]['shots']
    assert [s['model'] for s in shots] == [{'from': 0, 'to': {'mark': 'one'}},
                                           {'from': {'mark': 'one'}, 'to': {'mark': 'nine'}},
                                           {'from': {'mark': 'nine'}, 'to': {'mark': 'ten'}}]
    assert count['chapters'][0]['elements']['view'] == {'kind': 'view', 'camera': 'front'}
    assert count['sourceCode'] == {'relations': {'file': '../../models/counter.py',
                                                 'lines': [150, 153]}}


def test_evaluating_a_take_twice_is_byte_identical():
    assert dumps(evaluate(Count, name='count')) == dumps(evaluate(Count, name='count'))


def test_recording_reads_no_clock_randomness_network_or_cad(monkeypatch):
    import cadquery

    opened = []
    real_open = builtins.open

    def recording_open(file, *args, **kwargs):
        opened.append(Path(file).resolve())
        return real_open(file, *args, **kwargs)

    def forbidden(*args, **kwargs):
        raise AssertionError('evaluation reached for a clock, randomness, the network or CAD')

    monkeypatch.setattr(builtins, 'open', recording_open)
    monkeypatch.setattr(io, 'open', recording_open)
    monkeypatch.setattr(socket, 'socket', forbidden)
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(time, 'time', forbidden)
    monkeypatch.setattr(time, 'time_ns', forbidden)
    monkeypatch.setattr(random, 'random', forbidden)
    monkeypatch.setattr(cadquery.Workplane, '__init__', forbidden)
    evaluate(Count, name='count')
    monkeypatch.undo()
    # The evaluation's own reads, and the model's project files the
    # framework's simulation reads; nothing else.
    allowed = {EXPORT / 'manifest.json',
               PROJECT / 'models' / 'counter.py', PROJECT / 'pyproject.toml',
               PROJECT / 'models' / 'pyproject.toml'}
    assert set(opened) <= allowed, set(opened) - allowed
    assert EXPORT / 'manifest.json' in opened


def movie_of(chosen, model=None):
    class Only(Chapter):
        lines = Narration("The counter turns.")
        view = View(chosen, camera=chosen.front)
        whole = Shot(Frame, {Frame.stage: view}, until=lines.end(),
                     model=model or chosen.run(0, chosen.length))

    class Trial(Movie):
        title = "Trial"
        status = "rehearsal"
        learning_goal = "None."
        format = Format(640, 360, fps=10)
        narrator = Narrator(provider="elevenlabs", model="eleven_v3", voice="v")
        only = Only()
    return Trial


def camera():
    return Camera(position=(160, -260, 140), target=(0, 0, 20), fov=37)


def test_a_signal_the_framework_refuses():
    trial = take(Trigger('Turn once'), Move('cranky', by=360, over=1), front=camera())
    with refused('Take Trial', 'step-2', "Move('cranky', by=360, over=1)", 'cranky', 'crank'):
        evaluate(movie_of(trial), name='trial')


def test_the_clock_in_a_bank_is_the_machines_own_sum():
    # Three steps of 1.2 s: the marks are the exact sums, and the clock the
    # bank at the last mark holds is the one the machine added to.
    document = evaluate(movie_of(decimal_steps()), name='trial')
    written = json.loads(dumps(document))
    assert written['marks'] == {'first': 1.2, 'second': 2.4, 'third': 3.6}
    banks = written['take']['banks']
    assert [banks[mark]['time'] for mark in ('first', 'second', 'third')] == [
        1.2, 2.4, 3.5999999999999996]
    assert repr(banks['third']['time']) == '3.5999999999999996'


def test_a_step_to_where_its_input_stands_is_recorded():
    # A film of a machine that only runs writes a Move to where its input
    # stands: nothing travels, nothing halts it, and nothing is refused.
    trial = take(Move(Counter.crank, to=0, over=3), front=camera())
    assert trial.length == 3
    step, = evaluate(movie_of(trial), name='trial')['take']['steps']
    assert (step['origin'], step['end'], step['admitted'], step['stops']) == (0, 0, 0, [])


def test_a_step_the_machine_stops_before_it_travels():
    trial = take(Trigger('Turn once'), Move(Counter.crank, by=-100, over=1), front=camera())
    with refused('Take Trial', 'step-2', 'Move(Counter.crank, by=-100, over=1)', 'handle.turn',
                 'blocked', 'stop'):
        evaluate(movie_of(trial), name='trial')


def test_an_instruction_that_moves_two_inputs_is_refused():
    trial = take(Trigger('Turn once'), Trigger('Turn both'), model=TwoCranks,
                 export='fixtures/project/export/two_cranks', front=camera())
    with refused('Take Trial', 'step-2', "Trigger('Turn both')", 'crank', 'winder'):
        evaluate(movie_of(trial), name='trial')


def test_a_step_stopped_part_way_is_recorded_with_its_stop():
    trial = take(Move(Counter.crank, to=50, over=1), Move(Counter.crank, by=-30, over=1),
                 front=camera())
    step = evaluate(movie_of(trial), name='trial')['take']['steps'][1]
    assert (step['origin'], step['end'], step['admitted']) == (50, 36, -14)
    assert step['stops'] == [{'coordinate': 'handle.turn', 'side': 'low', 'bound': 36,
                              'value': 36, 'input': 36, 'fraction': pytest.approx(14 / 30)}]


def test_the_document_carries_the_exact_sums():
    document = evaluate(movie_of(decimal_steps()), name='trial')
    written = json.loads(dumps(document))
    assert [step['at'] for step in written['take']['steps']] == [0, 1.2, 2.4]
    assert [step['duration'] for step in written['take']['steps']] == [1.2, 1.2, 1.2]
    assert written['marks'] == {'first': 1.2, 'second': 2.4, 'third': 3.6}
    assert written['model']['expectedDurationSeconds'] == 3.6
    # The one float sum the document holds is the machine's clock at the
    # last mark (finding 7 of the Curta film, kept for every take time).
    assert dumps(document).count('3.5999999999999996') == 1
    check_document(document, manifest=MANIFEST)


def manifest_without(*fields, **added):
    """The counter's manifest with `fields` taken out and `added` put in."""
    return {**{key: value for key, value in MANIFEST.items() if key not in fields}, **added}


def test_a_take_on_an_export_made_before_the_one_form(tmp_path):
    export = tmp_path / 'export'
    export.mkdir()
    (export / 'manifest.json').write_text(json.dumps(manifest_without('machine')))
    trial = take(Trigger('Turn once'), export=str(export), front=camera())
    with refused('Take Trial', 'export', 'machine', 'export the model again'):
        evaluate(movie_of(trial), name='trial')


#: Two edits of the counter made after its export: a law changed with the
#: same drivers and states, and a state renamed.
CHANGED_SINCE_THE_EXPORT = {
    'law': lambda text: text.replace('(units + 1) % 10,', '(units + 2) % 10,', 1),
    'state': lambda text: re.sub(r'\btens\b', 'decades', text),
}


def run_in(directory, *args):
    """The workspace Python run in `directory` with nothing of the caller's
    environment but the command path."""
    return subprocess.run([sys.executable, *map(str, args)], cwd=directory, capture_output=True,
                          text=True, env={'PATH': '/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE': '1'})


@pytest.mark.parametrize('change', sorted(CHANGED_SINCE_THE_EXPORT))
def test_a_model_changed_since_its_export_is_refused_naming_both_identities(tmp_path, change):
    # A copy of the fixture project, its export included, whose counter is
    # edited after the export was made; evaluated by the command line, so
    # the model is imported under its project name as a project's is.
    copy = tmp_path / 'project'
    shutil.copytree(PROJECT, copy, ignore=shutil.ignore_patterns('_build', '__pycache__'))
    model = copy / 'models' / 'counter.py'
    edited = CHANGED_SINCE_THE_EXPORT[change](model.read_text())
    assert edited != model.read_text()
    model.write_text(edited)
    probe = run_in(copy, '-c', 'import sys; sys.path.insert(0, "."); '
                               'from machinome.simulation import Sim; '
                               'from models.counter import Counter; print(Sim(Counter()).identity)')
    assert probe.returncode == 0, probe.stderr
    changed = probe.stdout.strip()
    assert re.fullmatch(r'[0-9a-f]{64}', changed) and changed != IDENTITY
    result = run_in(Path(__file__).resolve().parents[1], '-m', 'machinome.movie', 'evaluate', copy,
                    'count', '--out', tmp_path / 'count.json')
    assert result.returncode == 1, result.stderr
    for name in ('Take Turns', 'models.counter:Counter', '../../export/counter', IDENTITY,
                 changed, 'export the model again', 'declare the model the export was made from'):
        assert name in result.stderr, f'{name!r} not named in: {result.stderr}'
    assert not (tmp_path / 'count.json').exists()


def test_the_take_is_recorded_with_the_simulations_identity(count):
    # The framework's simulation of the counter reports the identity its
    # export publishes; the document carries it.
    from machinome.simulation import Sim
    assert Sim(Counter()).identity == IDENTITY == count['take']['identity']


##############################################
# The document check on take documents

def checked(document, manifest=MANIFEST):
    check_document(document, manifest=manifest)


def mutated(count, change):
    document = copy.deepcopy(count)
    change(document)
    return document


def test_the_evaluated_take_document_is_accepted(count):
    checked(count)
    checked(count, manifest=None)


@pytest.mark.parametrize('change, names', [
    (lambda d: d.pop('take'), ['take', 'required']),
    (lambda d: d['take'].update(kind='clocked'), ['take', 'kind']),
    (lambda d: d['take'].update(identity='0' * 64), ['take.identity', 'machine.identity']),
    (lambda d: d['take']['steps'][0].update(input='cranky'),
     ['take.steps[0]', 'step-1', 'input', 'cranky']),
    (lambda d: d['take']['initial'].pop('tens'), ['take.initial', 'tens']),
    (lambda d: d['take']['initial'].pop('time'), ['take.initial', 'time']),
    (lambda d: d['take']['banks']['ten'].update(time=9), ['take.banks.ten', 'ten', 'time']),
    (lambda d: d['take']['steps'][1].update(at=2.5), ['take.steps[1]', 'step-2', 'at']),
    (lambda d: d['take']['steps'][0].update(at=1), ['take.steps[0]', 'step-1', 'at']),
    (lambda d: d['take']['steps'][1].update(by=1), ['take.steps[1]', 'step-2', 'to', 'by']),
    (lambda d: d['take']['steps'][0].pop('by'), ['take.steps[0]', 'step-1', 'to', 'by']),
    (lambda d: d['take']['steps'][2].update(id='step-1'), ['take.steps[2]', 'step-1', 'twice']),
    (lambda d: d['model'].update(expectedDurationSeconds=9),
     ['model.expectedDurationSeconds', 'take']),
    (lambda d: d['marks'].update(nine=5), ['marks.nine', 'step']),
    # The sums are exact: a hair off is off (finding 7 of the Curta film).
    (lambda d: d['take']['steps'][1].update(at=2.0000000000000004),
     ['take.steps[1]', 'step-2', 'at']),
    (lambda d: d['model'].update(expectedDurationSeconds=7.999999999999999),
     ['model.expectedDurationSeconds', 'take']),
    (lambda d: d['marks'].update(nine=6.000000000000001), ['marks.nine', 'end of a step']),
    (lambda d: d['take']['banks'].pop('nine'), ['take.banks', 'nine', 'missing']),
    (lambda d: d['take']['banks'].update(eleven={}), ['take.banks', 'eleven', 'marks']),
    (lambda d: d['take']['banks']['ten'].update(units=1), ['take.banks.ten', 'ten', 'units']),
    (lambda d: d['take']['steps'][2]['commits'][0]['targets'].update(tens=2),
     ['take.banks.ten', 'ten', 'tens']),
    (lambda d: d['take']['steps'][1].update(end=3250), ['take.banks.nine', 'nine', 'crank']),
    (lambda d: d['chapters'][0]['shots'][2]['model'].update(to=9),
     ['chapter counting', 'shot carry', 'model.to', 'outside the take']),
    (lambda d: d['chapters'][0]['shots'][0]['model'].update(**{'from': {'mark': 'ten', 'plus': 0.5}}),
     ['chapter counting', 'shot once', 'model.from', 'outside the take']),
])
def test_a_take_document_is_refused_naming_its_fault(count, change, names):
    with refused(*names):
        checked(mutated(count, change))


def test_a_take_document_on_an_export_made_before_the_one_form(count):
    with refused('export', 'machine', 'export the model again'):
        checked(count, manifest=manifest_without('machine'))
    with refused('export', 'program', 'export the model again'):
        checked(count, manifest=manifest_without(program={}))


@pytest.mark.parametrize('mode, names', [
    ('normalized-loop', ['model.timeMode', 'normalized-loop', 'Take']),
    ('take', ['model.timeMode', 'evaluate the movie again']),
])
def test_a_document_that_writes_a_time_mode_is_refused_before_its_schema(count, mode, names):
    # Written before this build: the schema would refuse it for its take
    # block's kind, or for having none; the time mode is named first.
    older = mutated(count, lambda d: d['model'].update(timeMode=mode))
    if mode == 'take':
        older['take']['kind'] = 'clocked'
    else:
        del older['take']
    with refused(*names) as refusal:
        checked(older)
    assert 'kind' not in str(refusal.value) and 'required' not in str(refusal.value)


def test_the_replay_adds_each_steps_duration_to_the_clock_as_the_machine_does():
    document = evaluate(movie_of(decimal_steps()), name='trial')
    assert document['take']['banks']['third']['time'] == 1.2 + 1.2 + 1.2
    checked(document)
    forged = mutated(document, lambda d: d['take']['banks']['third'].update(time=3.6))
    with refused('take.banks.third', 'third', 'time'):
        checked(forged)


##############################################
# The seesaw's take, which the fixture movies tour and minimal film

def test_the_tour_films_the_seesaws_take_through_its_marks():
    # Imported here: the seesaw's take is the tour's and the minimal
    # movie's, and the counter's tests above do not need it.
    from videos.tour.movie import Tour

    document = evaluate(Tour, name='tour')
    assert document['marks'] == {'rise': 5, 'top': 10, 'fall': 15}
    assert document['model']['expectedDurationSeconds'] == 20
    take = document['take']
    assert [(step['id'], step['at'], step['duration']) for step in take['steps']] == [
        ('step-1', 0, 5), ('step-2', 5, 5), ('step-3', 10, 5), ('step-4', 15, 5)]
    assert take['initial'] == {'rock': 0, 'time': 0}
    assert take['banks'] == {'rise': {'rock': 5, 'time': 5}, 'top': {'rock': 10, 'time': 10},
                             'fall': {'rock': 15, 'time': 15}}
