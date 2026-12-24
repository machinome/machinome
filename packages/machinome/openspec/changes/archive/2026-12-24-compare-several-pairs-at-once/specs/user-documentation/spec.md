## ADDED Requirements

### Requirement: The manual says how to compare several pairs at once

The page on fast tests SHALL say what `machinome test --jobs N` does: that the
whole-assembly interference assertion compares up to `N` pairs at the same
time, goes through all of them and names every pair that shares a place; that
no verdict changes; that a run is never shorter than its longest pair; and that
each job takes memory of its own, so that the number is the maker's to choose.
The command reference SHALL list the option.

#### Scenario: A maker whose interference check takes hours

- **WHEN** they read the page on fast tests
- **THEN** they find the option, what it gains and what it costs
