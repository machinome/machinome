// Setup file of every project: a test the package's one waiting list
// (waiting.json) names by its file and its full name, joined by `::`, is
// skipped with the task it waits for and why, as the Python suite skips a
// test the list names. A test file the list names is not run at all
// (vitest.config.mjs). Not a test file: it registers no tests.
import {readFileSync} from 'node:fs';
import {dirname,join,relative,sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {beforeEach} from 'vitest';

const ROOT=join(dirname(fileURLToPath(import.meta.url)),'..','..'),OWN='machinome/movie/js/';
const WAITING=new Map(JSON.parse(readFileSync(join(ROOT,'waiting.json'),'utf8')).waiting
  .flatMap(entry=>entry.tests.filter(test=>test.startsWith(OWN)&&test.includes('::'))
    .map(test=>[test.slice(OWN.length),`waits for task ${entry.task}: ${entry.why}`])));

beforeEach(context=>{
  const names=[];
  for(let task=context.task;task&&!task.filepath;task=task.suite)names.unshift(task.name);
  const file=relative(ROOT,context.task.file.filepath).split(sep).join('/');
  const why=WAITING.get(`${file}::${names.join(' > ')}`);
  if(why)context.skip(why);
});
