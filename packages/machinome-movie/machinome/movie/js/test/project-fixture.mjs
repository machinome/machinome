// The tiny fixture project the movie-document and pipeline tests share.
// Not a test file: it registers no tests. Its one commit is deterministic
// (fixed tree, author, committer and dates), so a document may pin the model
// revision literally. No test reads a project under the workspace's projects/.
import {mkdtemp,mkdir,writeFile,rm,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import {execFileSync} from 'node:child_process';
import {pcmWav} from '../src/speech.mjs';
import {hash} from '../src/util.mjs';

export const MODEL_SOURCE=[
  'class Mill:',
  '    def coupling(self, waterwheel, crankshaft):',
  '        waterwheel.drives(crankshaft)',
  '        return crankshaft',
  ''].join('\n');
export const MANIFEST={root:{name:'fixture',children:[{name:'Feed',children:[{name:'Pawl'}]}]},animation:{loop:20}};
const COMMIT_ENV={GIT_AUTHOR_NAME:'Fixture',GIT_AUTHOR_EMAIL:'fixture@example.invalid',GIT_AUTHOR_DATE:'2026-09-30T00:00:00Z',
  GIT_COMMITTER_NAME:'Fixture',GIT_COMMITTER_EMAIL:'fixture@example.invalid',GIT_COMMITTER_DATE:'2026-09-30T00:00:00Z'};

// A fresh project: models/fixture.py committed once, the export beside it.
export async function fixtureProject(t){
  const dir=await mkdtemp(join(tmpdir(),'videomaker-project-'));
  t?.onTestFinished(()=>process.env.KEEP_VIDEOMAKER_TEST?console.log('Review fixture: '+dir):rm(dir,{recursive:true,force:true}));
  const git=(...args)=>execFileSync('git',args,{cwd:dir,encoding:'utf8',env:{...process.env,...COMMIT_ENV}}).trim();
  git('init','-q');
  await mkdir(join(dir,'models'));
  await writeFile(join(dir,'models','fixture.py'),MODEL_SOURCE);
  git('add','models/fixture.py');
  git('-c','commit.gpgsign=false','commit','-qm','fixture model');
  const revision=git('rev-parse','HEAD');
  await mkdir(join(dir,'export','fixture'),{recursive:true});
  // The export records the commit it was made from, as the framework does.
  await writeFile(join(dir,'export','fixture','manifest.json'),JSON.stringify({...MANIFEST,source:{revision,dirty:false}}));
  return {dir,revision};
}

// A synthetic alignment: every character, spaces included, lasts `step` seconds.
export function evenAlignment(text,step=.05,start=0){
  const characters=Array.from(text);
  return {characters,character_start_times_seconds:characters.map((_,i)=>+(start+i*step).toFixed(6)),
    character_end_times_seconds:characters.map((_,i)=>+(start+(i+1)*step).toFixed(6))};
}

// Installs one cached take the way the speech command stores it: a silent WAV
// of the record's duration and its sidecar record with the checksum.
export async function installTake(entry,{alignment,duration}){
  await mkdir(dirname(entry.file),{recursive:true});
  const bytes=pcmWav(Buffer.alloc(Math.round(duration*24000)*2),24000);
  await writeFile(entry.file,bytes);
  await writeFile(entry.meta,JSON.stringify({cache:entry.cache,format:entry.format,request:entry.request,
    alignment,sha256:hash(bytes),duration}));
  return entry.file;
}

export async function readJson(file){return JSON.parse(await readFile(file,'utf8'));}
