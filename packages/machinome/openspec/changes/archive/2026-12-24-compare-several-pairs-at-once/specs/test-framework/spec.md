## ADDED Requirements

### Requirement: The interference assertion compares several pairs at once

In a run with a number of jobs, `assertNoSolidInterference` SHALL settle every
candidate pair the spatial index emits, up to that number of them at the same
time in processes of their own, and SHALL then fail if any shares positive
volume, naming both solids and the volume of each pair that does, the largest
first. One such pair SHALL be reported in the words the assertion uses without
jobs. Which pairs share a place, and by how much, SHALL be what the assertion
finds without jobs.

A verdict kept by this run or an earlier one SHALL be served and not computed,
and every verdict reached in a process SHALL be kept as one reached without
jobs is. The processes SHALL start clean and not as copies of the run's own. A
geometry file changed since the run read it SHALL NOT be compared in its place.

A comparison that raises SHALL NOT keep the others from being made. Where some
pair shares a place, the failure SHALL name after them each pair that could not
be compared, with its error. Where none does, one such error SHALL be raised as
it is without jobs, and several as one error naming each pair. A process that ends before it answers SHALL raise naming the two parts it was
comparing. When the run ends or is interrupted, however long the comparison on
its way, no process SHALL be left.

#### Scenario: Every overlap is named

- **WHEN** an assembly in which three pairs share a place is tested with two
  jobs
- **THEN** the assertion fails once, naming the three pairs with their volumes

#### Scenario: A pair that cannot be compared hides no other

- **WHEN** two pairs share a place and the kernel refuses to compare a third,
  in a run with jobs
- **THEN** the assertion fails naming the two pairs with their volumes and then
  the third with the kernel's words

#### Scenario: Without jobs the first is enough

- **WHEN** the same assembly is tested without the option
- **THEN** the assertion fails naming one pair, and starts no process

#### Scenario: A later run computes nothing

- **WHEN** a run with jobs has settled every pair and the project is tested
  again, with jobs or without
- **THEN** every pair is served and no process is started

#### Scenario: An earlier test has used the kernel

- **WHEN** a test that compares two parts runs before the assertion in the same
  run with jobs
- **THEN** the assertion finishes

#### Scenario: A process is killed

- **WHEN** the system ends a process in the middle of a comparison
- **THEN** the assertion raises naming the two parts and saying that fewer jobs
  need less memory, and the verdicts reached before are kept
