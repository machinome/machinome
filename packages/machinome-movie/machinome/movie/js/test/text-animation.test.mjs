// Layer 3 (pure): a movie's titles reveal their words as spoken or evenly,
// fade in and out, and are refused by name when an entrance, an exit or a
// reveal cannot be drawn. The minimal fixture document, its one chapter
// rewritten with three titles and resolved against a take of its narration.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {resolveMovie} from '../src/movie.mjs';
import {frameAt} from '../src/timeline.mjs';
import {element} from './inline-movie.mjs';

const fixtures=join(dirname(fileURLToPath(import.meta.url)),'..','fixtures');
const NARRATION='Propose. Inspect. Correct.';
// A take of the narration: every character, space included, lasts 1/20 s.
const align=text=>({characters:Array.from(text),character_start_times_seconds:Array.from(text,(_,i)=>i/20),character_end_times_seconds:Array.from(text,(_,i)=>(i+1)/20)});
// The minimal movie at 30 fps with a project set of four slots and three
// titles shown from 0 to 1.9 s of a 2 s shot: one revealed as spoken, one
// evenly over 1.5 s, one with a subtitle fading in and out over 0.4 s.
async function titles(edit){
  const doc=JSON.parse(await readFile(join(fixtures,'documents','minimal.json'),'utf8'));
  doc.output.fps=30;
  doc.stage.modules=['stage.tsx'];
  doc.stage.sets.board={module:'stage.tsx',slots:['stage','top','lower','title']};
  const chapter=doc.chapters[0];
  chapter.narration=NARRATION;
  chapter.elements={view:{kind:'view',camera:'far'},spoken:{kind:'title',text:NARRATION},even:{kind:'title',text:'Pause. Inspect. Test.'},
    heading:{kind:'title',text:'REVOLUTIONS',subtitle:'A working wheel'},plain:{kind:'title',text:'Plain'}};
  chapter.shots=[{id:'first',until:2,set:'board',places:{stage:'view',top:'spoken',lower:'even',title:'heading'},model:{from:0,to:2},cues:[
    {at:0,until:1.9,actions:[{element:'spoken',action:'show',reveal:{timing:'spoken'}}]},
    {at:0,until:1.9,actions:[{element:'even',action:'show',reveal:{timing:'even',duration:1.5}}]},
    {at:0,until:1.9,actions:[{element:'heading',action:'show',enter:{kind:'fade',duration:.4},leave:{kind:'fade',duration:.4}}]}]}];
  edit?.(doc);
  return doc;
}
const resolved=doc=>resolveMovie(doc,{only:{alignment:align(NARRATION)}});
const refused=(doc,words)=>{
  let message=null;
  try{resolved(doc);}catch(error){message=error.message;}
  assert.ok(message!==null,'was not refused');
  for(const word of words)assert.ok(message.includes(word),`"${message}" does not name "${word}"`);
};
const cueOf=(doc,i)=>doc.chapters[0].shots[0].cues[i].actions[0];

test('spoken, even and title reveals give the same frames every time, and a plain title stays as authored',async()=>{
  const film=resolved(await titles());
  const title=(t,key)=>element(frameAt(film,t),key);
  assert.equal(title(.8,'spoken').revealed,2);
  assert.equal(title(.8,'even').revealed,2);
  assert.equal(title(.8,'heading').opacity,1);
  assert.equal(title(.8,'spoken').words.filter(p=>p.word).length,3);
  assert.equal(title(0,'heading').opacity,0);
  assert.ok(Math.abs(title(1.7,'heading').opacity-.5)<1e-12);
  assert.deepEqual(title(.8,'heading'),{kind:'title',shown:true,text:'REVOLUTIONS',subtitle:'A working wheel',opacity:1});
  assert.deepEqual(frameAt(film,.8),frameAt(film,.8));
  const plain=resolved(await titles(doc=>{
    const shot=doc.chapters[0].shots[0];
    shot.places={stage:'view',top:'plain'};
    shot.cues=[{at:0,until:1,actions:[{element:'plain',action:'show'}]}];
  }));
  assert.deepEqual(element(frameAt(plain,.5),'plain'),{kind:'title',shown:true,text:'Plain',opacity:1});
  assert.equal(frameAt(plain,.5).slots.top,'only.plain');
});

test('a title\'s entrance, exit and even reveal are refused by name when they cannot be drawn',async()=>{
  const where=['chapter only','shot first'];
  refused(await titles(doc=>{cueOf(doc,2).enter.kind='draw';}),[...where,'cues[2].actions[0], enter.kind',"'draw'",'fade']);
  refused(await titles(doc=>{cueOf(doc,2).enter.duration=0;}),[...where,'cues[2].actions[0].enter.duration','at least two frames']);
  refused(await titles(doc=>{cueOf(doc,2).leave.duration=0;}),[...where,'cues[2].actions[0].leave.duration','at least two frames']);
  refused(await titles(doc=>{cueOf(doc,1).reveal.duration=2;}),[...where,'cues[1].actions[0].reveal.duration','longer than the cue']);
  refused(await titles(doc=>{cueOf(doc,1).reveal.ease='sideways';}),['sideways']);
});
