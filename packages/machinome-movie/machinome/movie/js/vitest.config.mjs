// The Node suite under one runner (the package's ADR-003, workflow/adrs/RECORDS/).
// Pure tests run first and in parallel; slow tests (anything that launches
// Chromium, runs FFmpeg or writes a build directory) run after them, one file
// at a time in one worker that shares its module graph, so one Chromium
// (launched by the global setup) and one asset server serve every browser
// test of the project. The viewer layer (layer 6, ADR-008) runs last, one file
// at a time in a worker of its own, on the same Chromium, gated on the bundle
// VIDEOMAKER_VIEWER_BUNDLE selects. Slow tests are memoized
// (test/support/memo.mjs); `npm test -- --cold` ignores the memo.
import {readFileSync} from 'node:fs';
import {defineConfig} from 'vitest/config';

// The package's one waiting list (waiting.json), which the Python suite reads
// too: each test file of this suite on it waits for a later task, with why,
// and is not run; a test on it, named by its file and its full name joined by
// `::`, is skipped with its task and why (test/support/waiting.mjs); a test
// not on it must pass.
const OWN='machinome/movie/js/';
export const WAITING=JSON.parse(readFileSync(new URL('./waiting.json',import.meta.url),'utf8')).waiting
  .flatMap(entry=>entry.tests).filter(test=>test.startsWith(OWN)&&!test.includes('::')).map(test=>test.slice(OWN.length));
const WAITS='./test/support/waiting.mjs';

// A file is slow when it launches Chromium, runs FFmpeg or writes a build
// directory: the browser tests (layer 5) under test/browser/ and the pipeline
// tests (layer 8) under test/pipeline/. The viewer layer's tests, under
// test/viewer/, are slow too, and their own project. The pure project is
// everything else under test/.
export const SLOW=['test/browser/**/*.test.mjs','test/pipeline/**/*.test.mjs'];
export const VIEWER=['test/viewer/**/*.test.mjs'];
const serial={fileParallelism:false,isolate:false,
  globalSetup:['./test/support/toolchain.mjs'],setupFiles:['./test/support/one-browser.mjs',WAITS],
  testTimeout:600_000,hookTimeout:600_000};

export default defineConfig({
  test:{
    reporters:['default','./test/support/memo-reporter.mjs'],
    projects:[
      {test:{name:'pure',include:['test/**/*.test.mjs'],exclude:[...SLOW,...VIEWER,...WAITING],setupFiles:[WAITS],
        sequence:{groupOrder:0},testTimeout:30_000}},
      // Layer 4: the stage's components, the take transport and the player's
      // pure parts under jsdom, and tsc over stage/, transport/ and player/.
      {test:{name:'stage',include:['stage/**/*.test.tsx','transport/**/*.test.ts','player/**/*.test.ts'],exclude:WAITING,setupFiles:[WAITS],environment:'jsdom',
        sequence:{groupOrder:0},testTimeout:60_000}},
      {test:{name:'slow',include:SLOW,exclude:WAITING,sequence:{groupOrder:1},...serial}},
      // Layer 6: the real viewer, over the fixture project's real export.
      {test:{name:'viewer',include:VIEWER,exclude:WAITING,sequence:{groupOrder:2},...serial}},
    ],
  },
});
