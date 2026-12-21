// Layer 3 (pure): the review sidecar's sample plan of a resolved movie. It
// is render-only: planning reads the frames and never changes them or the
// shot keys computed from them, and both are deterministic. Inline resolved
// movies of one shot per chapter; a measured word or emphasis is written on
// its action as resolution writes it.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {frameAt} from '../src/timeline.mjs';
import {outputShotUnits,fingerprintShotUnits} from '../src/shot-cache.mjs';
import {hash} from '../src/util.mjs';
import {buildReviewSamplePlan} from '../src/review-samples.mjs';
import {inlineMovie,element} from './inline-movie.mjs';

// Shots [{id, until, ...}], one chapter each, its view placed in `stage` of a
// project set, the model running from the shot's start to its end in film
// seconds; `elements`, `places` and `cues` add to the shot's own. A shot
// named in `timed` records a take's checksum, as the load does for a shot
// that reads one.
function movie({fps=4,shots,timed=[],excerpts={}}){
  let clock=0;
  const chapters=shots.map(({id,until,narration='Words.',elements={},places={},cues=[],...more})=>{
    const from=clock;clock+=until;
    return {id,narration,elements:{view:{kind:'view',camera:'a'},...elements},
      shots:[{id,until,set:'board',places:{stage:'view',...places},model:{from,to:clock},cues,...more}]};
  });
  const film=inlineMovie({seconds:10,output:{width:320,height:180,fps},
    style:{background:'#f5f1e8',foreground:'#222222',accent:'#bf531f'},
    cameras:{a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37}},chapters,excerpts,
    sourceCode:Object.fromEntries(Object.entries(excerpts).map(([k,{file,lines}])=>[k,{file,lines}]))});
  for(const id of timed)film.wordTiming[id]={sha256:`take-${id}`};
  return film;
}
function planFor(film,fps=film.output.fps){
  const {count,units}=outputShotUnits(film,fps),before=JSON.stringify(units.map(u=>u.frames));
  const plan=buildReviewSamplePlan(film,units,fps);
  assert.equal(JSON.stringify(units.map(u=>u.frames)),before,
    'render-only cue identities must not mutate frame requests or shot-cache inputs');
  assert.equal(plan.schema,'review-samples-v1');
  assert.equal(plan.frameCount,count);assert.equal(plan.fps,fps);
  assert.ok(Array.isArray(plan.samples));
  return {plan,units};
}
const sample=(plan,indices)=>plan.samples.find(s=>JSON.stringify(s.indices)===JSON.stringify(indices));
const labels=(plan,indices,kind)=>sample(plan,indices)?.labels.filter(l=>l.kind===kind)??[];
// A: [0, 1.45); B: [1.45, 3.45), in by a 1.3 s dissolve; C: [3.45, 4.5), in by a 0.5 s fade.
const three=(b={})=>[{id:'A',until:1.45},{id:'B',until:2,transition:{kind:'dissolve',duration:1.3},...b},
  {id:'C',until:1.05,transition:{kind:'fade',duration:.5}}];
const show=(element,at,until,reveal)=>({at,until,actions:[{element,action:'show',reveal}]});
const DRIVE={drive:{file:'model.py',lines:[415,415],text:'wheel shaft'}};
// B narrates and titles 'wheel shaft', its words measured at 0.3 and 0.55 s,
// and lights both in its source panel from 0.3 s to 0.9 s.
const measured=()=>movie({timed:['B'],excerpts:DRIVE,shots:three({narration:'wheel shaft',
  elements:{words:{kind:'title',text:'wheel shaft'},code:{kind:'source',source:'drive'}},places:{top:'words',left:'code'},
  cues:[show('words',.1,2,{timing:'spoken',onsets:[.3,.55]}),
    {at:0,actions:[{element:'code',action:'type',throughLine:415,over:.2}]},
    {at:.3,actions:[{element:'code',action:'emphasize',line:415,hold:.2,until:.9,
      words:[{spoken:'wheel',token:'wheel',at:.3},{spoken:'shaft',token:'shaft',at:.55}]}]}]})});
const B=film=>film.chapters[1].shots[0];

test('frame requests and shot keys are deterministic and untouched by planning',async()=>{
  const plain=movie({shots:three()});
  const marked=movie({shots:[{id:'pawls',until:2,cues:[
    {at:.5,until:1.5,actions:[{element:'view',action:'arrow',part:['Feed mechanism','Driving pawl'],place:[.18,.22],text:'Pulls one tooth'}]},
    {at:0,until:2,actions:[{element:'view',action:'highlight',parts:[['Feed mechanism','Driving pawl']],others:'ghost'}]}]}]});
  const typed=movie({excerpts:{drive:{file:'model.py',lines:[415,415],text:'water_drive.spin()'}},shots:three({
    elements:{code:{kind:'source',source:'drive'}},places:{left:'code'},cues:[{at:0,actions:[{element:'code',action:'type',throughLine:415,over:.8}]}]})});
  for(const [film,time] of [[plain,1.5],[marked,1],[typed,2.5]]){
    const keys=async(plan)=>{
      const copy=structuredClone(film),{units}=outputShotUnits(copy,copy.output.fps);
      await fingerprintShotUnits(copy,units,'review-common');
      if(plan)buildReviewSamplePlan(copy,units,copy.output.fps);
      return {request:hash(JSON.stringify(frameAt(copy,time))),keys:units.map(u=>u.key),frames:JSON.stringify(units.map(u=>u.frames))};
    };
    const once=await keys(false),twice=await keys(true);
    assert.deepEqual(twice,once);
    assert.equal(once.request,hash(JSON.stringify(frameAt(film,time))));
  }
});

test('fractional global requests pair a join, measured word, source token and clearing exactly',()=>{
  const film=measured(),{plan,units}=planFor(film);
  assert.deepEqual(units.map(u=>u.frames[0]?.index),[0,6,14]);
  assert.equal(frameAt(film,1.5).shotId,'B');
  assert.deepEqual(element(frameAt(film,1.75),'code').emphasis,[{token:'wheel',start:0,end:5}]);
  assert.equal(labels(plan,[5,6],'join').length,1);
  const word=labels(plan,[6,7],'word-onset');
  assert.equal(word.length,1);assert.equal(word[0].shotId,'B');
  assert.equal(word[0].authoredIndex,0);assert.equal(word[0].wordOrdinal,0);
  const source=labels(plan,[6,7],'source-emphasis-onset');
  assert.equal(source.length,1);assert.deepEqual(
    [source[0].shotId,source[0].authoredIndex,source[0].wordOrdinal,source[0].word,source[0].line,source[0].start,source[0].end],
    ['B',2,0,'wheel',415,0,5]);
  // Labels name the cue and the element as well as the index of the cue in its shot.
  assert.deepEqual([word[0].cue,word[0].element],['cues[0].actions[0]','B.words']);
  assert.deepEqual([source[0].cue,source[0].element],['cues[2].actions[0]','B.code']);
  assert.equal(labels(plan,[7,8],'word-onset')[0].wordOrdinal,1);
  assert.equal(labels(plan,[7,8],'source-emphasis-onset')[0].wordOrdinal,1);
  assert.equal(labels(plan,[9,10],'source-emphasis-clear').length,1);
  assert.equal(labels(plan,[13,14],'word-onset').some(l=>l.shotId==='B'),false,
    'the same B cue moving from active to outgoing is not a new onset');
  const join=labels(plan,[13,14],'join')[0];
  assert.equal(join.shotId,'C');assert.equal(join.outgoingShotId,'B');
  assert.deepEqual(join.sides,['outgoing'],
    'C is a fade on its outgoing-only first frame, although both logical shot identities remain');
  assert.equal(sample(plan,[6,7]).labels.length>=2,true,'co-occurring labels stay on one pair');
});

test('identical even reveals on two titles retain two cue identities, not text-based identity',()=>{
  const film=movie({shots:three({elements:{first:{kind:'title',text:'ONE TWO'},second:{kind:'title',text:'ONE TWO'}},
    places:{top:'first','top-2':'second'},cues:[show('first',.1,2,{timing:'even',duration:.6}),show('second',.1,2,{timing:'even',duration:.6})]})});
  const {plan}=planFor(film),first=labels(plan,[6,7],'word-onset');
  assert.deepEqual(first.map(l=>[l.shotId,l.authoredIndex,l.wordOrdinal,l.shown,l.element]),
    [['B',0,0,1,'B.first'],['B',1,0,1,'B.second']]);
  const second=labels(plan,[7,8],'word-onset');
  assert.deepEqual(second.map(l=>[l.shotId,l.authoredIndex,l.wordOrdinal,l.shown]),
    [['B',0,1,2],['B',1,1,2]]);
});

test('different shots keep cue index zero distinct across a join and unchanged active-to-outgoing state',()=>{
  const shots=three({elements:{words:{kind:'title',text:'C D'}},places:{top:'words'},cues:[show('words',0,2,{timing:'even',duration:.4})]});
  Object.assign(shots[0],{elements:{words:{kind:'title',text:'A B'}},places:{top:'words'},cues:[show('words',1,1.45,{timing:'even',duration:.4})]});
  const {plan}=planFor(movie({shots}));
  assert.ok(labels(plan,[3,4],'word-onset').some(l=>l.shotId==='A'&&l.authoredIndex===0));
  assert.ok(labels(plan,[5,6],'word-onset').some(l=>l.shotId==='B'&&l.authoredIndex===0));
  assert.equal(labels(plan,[5,6],'word-onset').some(l=>l.shotId==='A'),false,
    'A cue has the same resolved full count before and after role transfer');
  assert.equal(labels(plan,[5,6],'join')[0].outgoingShotId,'A');
});

test('two measured words resolved onto one global frame retain two ordinals on one pair',()=>{
  const film=movie({timed:['B'],shots:three({elements:{words:{kind:'title',text:'ONE TWO'}},places:{top:'words'},
    cues:[show('words',.1,2,{timing:'spoken',onsets:[.26,.27]})]})});
  const {plan}=planFor(film);
  assert.deepEqual(labels(plan,[6,7],'word-onset').map(l=>[l.shotId,l.authoredIndex,l.wordOrdinal,l.shown]),
    [['B',0,0,2],['B',0,1,2]],'both timed words remain, even though the rendered count jumps 0 to 2');
});

test('fade samples its selected side; other joins retain both candidate sides and interior frames',()=>{
  for(const kind of ['fade','dissolve','wipe','slide']){
    const film=movie({shots:three({transition:{kind,duration:1.3},elements:{words:{kind:'title',text:'ONE TWO THREE'}},places:{top:'words'},
      cues:[show('words',0,2,{timing:'even',duration:.8})]})});
    const {plan,units}=planFor(film),run=units[1].frames.filter(f=>f.request.transition?.field==='transition').map(f=>f.index);
    assert.deepEqual(run,[6,7,8,9,10]);
    assert.equal(labels(plan,[5,6],'join').length,1,kind);
    assert.equal(labels(plan,[8],'transition-midpoint').length,1,kind);
    assert.equal(labels(plan,[10],'transition-last-active').length,1,kind);
    if(kind==='fade'){
      assert.equal(labels(plan,[6,7],'word-onset').some(l=>l.shotId==='B'),false,
        'incoming word advance at outgoing-only frame is not a visible onset');
      const entry=labels(plan,[8,9],'picture-entry').find(l=>l.shotId==='B');
      assert.ok(entry,'newly selected incoming picture records its resolved state');
      assert.ok(entry.shown>=2);assert.equal(entry.side,'incoming');
      assert.equal(labels(plan,[8,9],'word-onset').some(l=>l.shotId==='B'),false);
    }else{
      assert.ok(labels(plan,[6,7],'word-onset').some(l=>l.shotId==='B'&&l.side==='incoming'),kind);
      const join=labels(plan,[5,6],'join')[0];
      assert.ok(join.sides.includes('outgoing')&&join.sides.includes('incoming'),kind);
    }
  }
});

test('film and shot ends use filmed indices; one-frame end is single and zero-frame shot invents none',()=>{
  const {plan}=planFor(movie({shots:three()}));
  assert.equal(labels(plan,[16,17],'film-end').length,1);
  assert.equal(labels(plan,[4,5],'shot-end').some(l=>l.shotId==='A'),true);
  assert.equal(labels(plan,[12,13],'shot-end').some(l=>l.shotId==='B'),true);
  const short=movie({fps:2,shots:[{id:'first',until:.1},{id:'unfilmed',until:.1},{id:'last',until:.8}]});
  const {plan:tiny,units}=planFor(short);
  assert.deepEqual(units.map(u=>u.frames.map(f=>f.index)),[[0],[],[1]]);
  assert.equal(labels(tiny,[0],'shot-end').some(l=>l.shotId==='first'),true);
  assert.equal(labels(tiny,[1],'shot-end').some(l=>l.shotId==='last'),true);
  assert.equal(tiny.samples.flatMap(s=>s.labels).some(l=>l.shotId==='unfilmed'&&l.kind==='shot-end'),false);
  const {plan:single}=planFor(movie({fps:2,shots:[{id:'only',until:.5}]}));
  assert.equal(labels(single,[0],'shot-end').length,1);
  assert.equal(labels(single,[0],'film-end').length,1);
  assert.equal(single.samples.some(s=>s.indices.some(i=>i<0)),false);
});

test('back-to-back dissolves have distinct per-shot transition interiors',()=>{
  const {plan}=planFor(movie({shots:[{id:'A',until:1},{id:'B',until:1,transition:{kind:'dissolve',duration:1}},
    {id:'C',until:1,transition:{kind:'dissolve',duration:1}}]}));
  assert.equal(labels(plan,[5],'transition-midpoint')[0]?.shotId,'B');
  assert.equal(labels(plan,[7],'transition-last-active')[0]?.shotId,'B');
  assert.equal(labels(plan,[9],'transition-midpoint')[0]?.shotId,'C');
  assert.equal(labels(plan,[11],'transition-last-active')[0]?.shotId,'C');
});

test('fadeIn and fadeOut each retain midpoint/last-active samples without an outgoing shot',()=>{
  const {plan}=planFor(movie({shots:[{id:'A',until:1,fadeIn:{duration:1}},{id:'B',until:1,fadeOut:{duration:1}}]}));
  for(const [index,shotId,field,kind] of [[1,'A','fadeIn','transition-midpoint'],
    [3,'A','fadeIn','transition-last-active'],[5,'B','fadeOut','transition-midpoint'],
    [7,'B','fadeOut','transition-last-active']]){
    const found=labels(plan,[index],kind)[0];
    assert.equal(found?.shotId,shotId);assert.equal(found?.field,field);
    assert.equal(Object.hasOwn(found,'outgoingShotId'),false);
  }
});

test('emphasis clearing on continued outgoing shot labels its selected outgoing side',()=>{
  const shots=three();
  Object.assign(shots[0],{narration:'wheel',elements:{code:{kind:'source',source:'drive'}},places:{left:'code'},cues:[
    {at:0,actions:[{element:'code',action:'type',throughLine:415,over:.1}]},
    {at:1,actions:[{element:'code',action:'emphasize',line:415,hold:0,until:1.4,words:[{spoken:'wheel',token:'wheel',at:1}]}]}]});
  const {plan}=planFor(movie({timed:['A'],excerpts:{drive:{file:'model.py',lines:[415,415],text:'wheel'}},shots}));
  const clear=labels(plan,[5,6],'source-emphasis-clear')[0];
  assert.equal(clear?.shotId,'A');assert.equal(clear?.side,'outgoing');
  assert.deepEqual(clear?.words,[{wordOrdinal:0,word:'wheel',line:415,start:0,end:5}]);
});

test('a frame-zero reveal has a single filmed onset sample, never an invented predecessor',()=>{
  const {plan}=planFor(movie({shots:[{id:'A',until:1,elements:{words:{kind:'title',text:'ONE TWO'}},places:{top:'words'},
    cues:[show('words',0,1,{timing:'even',duration:.5})]}]}));
  assert.deepEqual(labels(plan,[0],'word-onset').map(l=>[l.shotId,l.wordOrdinal,l.shown]),[['A',0,1]]);
  assert.equal(plan.samples.some(s=>s.indices.some(index=>index<0)),false);
});

test('coarse render grid keeps fade-delayed first incoming picture as entry after transition ends',()=>{
  const film=movie({fps:30,shots:[{id:'A',until:1.45},{id:'B',until:1.55,transition:{kind:'fade',duration:.4},
    elements:{words:{kind:'title',text:'ONE TWO'}},places:{top:'words'},cues:[show('words',0,1.55,{timing:'even',duration:.2})]}]});
  const {plan,units}=planFor(film,2);
  assert.equal(units[1].frames[0].request.transition.picture,'outgoing');
  assert.equal(units[1].frames[1].request.transition,null);
  assert.equal(labels(plan,[3,4],'word-onset').some(l=>l.shotId==='B'),false);
  const entry=labels(plan,[3,4],'picture-entry').find(l=>l.shotId==='B');
  assert.equal(entry?.shown,2);assert.equal(entry?.side,'incoming');
});
