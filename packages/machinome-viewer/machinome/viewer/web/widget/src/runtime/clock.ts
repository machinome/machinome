/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// HOW FAR ONE RENDERED FRAME ADVANCES A MACHINE'S CLOCK
// (OpenSpec `run-the-clock`, design §5).
//
// Pure on purpose, exactly as `playback.ts` is: nothing here touches the
// DOM, three.js or the machine, so the decision is made and tested in
// node and `viewer.ts` renders and calls. The transport's CADENCE
// belongs to the page -- the render loop is where the frames are -- and
// the machine stays the corpus's own library, with nothing about a frame
// decided inside it.
//
// Wall seconds since the previous frame, times the playback speed:
//
//   - NO REMAINDER IS CARRIED: a run has no quantization, so the frame's
//     own elapsed seconds are run as they are, and ten frames equal one
//     frame of ten times the seconds, instant for instant.
//   - THE CAP IS FOR A STALL, NOT FOR A SLOW HOST: half a second of wall
//     time at the current speed. A host drawing as few as two frames a
//     second runs every frame in full and keeps the machine's time at
//     the wall's pace; a long frame is one run, its events located and
//     fired in order, the same events a fast host fires over more
//     frames. Only a frame longer than that -- a hidden tab, a blocked
//     thread -- loses the wall time beyond it, rather than firing a
//     burst of events for time nobody watched.

/** The longest frame, in wall seconds, whose time is run in full. */
const STALL_WALL_SECONDS = 0.5;

/** The most one frame may advance the clock by, in SECONDS: half a second
 * of wall time at the current speed. */
export function clockCap(speed: number): number {
  return STALL_WALL_SECONDS * speed;
}

/** The seconds ONE rendered frame advances the clock by, from the wall
 * seconds it reports and the playback speed.
 *
 * Zero for a frame of no length, and never negative: a clock request
 * that ran backwards would be refused by the machine, and a frame is not
 * where a maker would learn that. */
export function clockAdvance(elapsedWallSeconds: number, speed: number): number {
  if (!Number.isFinite(elapsedWallSeconds) || elapsedWallSeconds <= 0) {
    return 0;
  }
  return Math.min(elapsedWallSeconds * speed, clockCap(speed));
}
