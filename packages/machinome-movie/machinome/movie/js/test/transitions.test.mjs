// Layer 3 (pure): a movie's shots joined by every kind. The incoming timeline
// is untouched by a join, progress follows its easing, the outgoing shot
// continues past its end, fades go through their colour, and a join that
// cannot be drawn is refused before rendering, naming the shot. An unresolved
// movie document built here, resolved by resolveMovie (it speaks no anchor,
// so it needs no take), then framed with its excerpt's text attached.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {resolveMovie} from '../src/movie.mjs';
import {frameAt as filmFrameAt,checkFilm} from '../src/timeline.mjs';
import {EASINGS,ease,endSlope} from '../src/easing.mjs';
import {movieDocument,element} from './inline-movie.mjs';

// Five chapters of one shot each: a code shot fading in, a linear dissolve, a
// fade through the background, a slide right, a wipe (default left) and a fade
// out to black on the last shot.
const view=(camera,hide)=>({kind:'view',camera,...(hide?{hide}:{})});
const joined=()=>movieDocument({seconds:296,
  style:{background:'#faf7ef',foreground:'#222222',accent:'#bf531f',fontFamily:'DejaVu Sans'},
  cameras:{a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37},b:{position:[4,-10,2],target:[0,0,0],up:[0,0,1],fov:37}},
  layers:{frame:[['Frame']],pawl:[['Feed mechanism','Driving pawl']]},
  sourceCode:{drive:{file:'machine.py',lines:[1,2]}},
  stage:{modules:['stage.tsx'],sets:{board:{module:'stage.tsx',slots:['stage','top','lower']}}},
  chapters:[
    {id:'code',elements:{view:view('a',['frame']),code:{kind:'source',source:'drive'}},shots:[
      {id:'code',until:4,set:'split',places:{left:'code',right:'view'},model:{from:8,to:12},fadeIn:{duration:1},
        cues:[{at:.5,actions:[{element:'code',action:'type',throughLine:2,over:2.5}]}]}]},
    {id:'whole',elements:{view:view('a')},shots:[
      {id:'whole',until:5,set:'frame',places:{stage:'view'},transition:{kind:'dissolve',duration:1,ease:'linear'},
        model:{keys:[{at:0,seconds:12},{at:3,seconds:12},{at:5,seconds:14,ease:'in'}]},
        cues:[{at:0,actions:[{element:'view',action:'move',camera:'b',until:5}]}]}]},
    {id:'pawls',elements:{view:view('a',['frame']),cut:{kind:'title',text:'Runs to the cut'},early:{kind:'title',text:'Ends early'}},shots:[
      {id:'pawls',until:4,set:'board',places:{stage:'view',top:'cut',lower:'early'},transition:{kind:'fade',duration:1.2},model:{from:14,to:18},
        cues:[{at:0,actions:[{element:'view',action:'move',camera:'b',until:3}]},
          {at:0,until:4,actions:[{element:'cut',action:'show'}]},{at:0,until:2,actions:[{element:'early',action:'show'}]},
          {at:1,until:4,actions:[{element:'view',action:'highlight',parts:['pawl'],others:'ghost'}]},
          {at:0,until:4,actions:[{element:'view',action:'arrow',part:'pawl',place:[.2,.2],text:'Pawl'}]},
          {at:0,until:1,actions:[{element:'view',action:'label',part:['Frame'],text:'Early'}]}]}]},
    {id:'held',elements:{view:view('b')},shots:[
      {id:'held',until:3,set:'frame',places:{stage:'view'},transition:{kind:'slide',duration:.8,direction:'right'},model:{from:18,to:18}}]},
    {id:'closing',elements:{view:view('a')},shots:[
      {id:'closing',until:4,set:'frame',places:{stage:'view'},transition:{kind:'wipe',duration:.8},fadeOut:{duration:2,color:'#000000'},
        model:{from:18,to:22}}]}]});
const shotOf=(doc,id)=>doc.chapters.find(c=>c.id===id).shots[0];
// The resolved film with what its load attaches for the frame.
const filmOf=doc=>Object.assign(resolveMovie(doc,{}),{excerpts:{drive:{file:'machine.py',lines:[1,2],text:'wheel = Wheel()\nwheel.drives(saw)'}},
  pictureMedia:{stills:{},clips:{}},wordTiming:{}});
const plain=()=>{const doc=joined();for(const c of doc.chapters)for(const s of c.shots){delete s.transition;delete s.fadeIn;delete s.fadeOut;}return doc;};
const fps=30;
const frames=film=>Array.from({length:Math.round(film.output.durationSeconds*fps)},(_,i)=>i/fps);
const without=({transition,...rest})=>rest;
const films=new WeakMap();
const frameAt=(doc,t)=>{if(!films.has(doc))films.set(doc,filmOf(doc));return filmFrameAt(films.get(doc),t);};
const views=f=>element(f,'view'),panel=f=>element(f,'code');
// Shot-local time is video time minus the shot's start, which is not exact in binary.
const close=(actual,expected,what,tolerance=1e-12)=>assert.ok(Math.abs(actual-expected)<=tolerance,`${what??''} ${actual} is not ${expected}`);
const clock=(f,expected,what)=>close(views(f).bank.time,expected,what,1e-9);

test('a movie joining shots by every kind resolves, and the incoming timeline is untouched',()=>{
  const doc=joined(),cut=plain();
  assert.doesNotThrow(()=>checkFilm(filmOf(doc)));
  for(const t of frames(filmOf(doc)))assert.deepEqual(without(frameAt(doc,t)),without(frameAt(cut,t)),`at ${t}`);
  for(const t of frames(filmOf(cut)))assert.equal(frameAt(cut,t).transition,null,'every frame carries transition');
  for(const t of [1,2,5,6.5,10.5,14,17,17.9])assert.equal(frameAt(doc,t).transition,null,`no transition at ${t}`);
});

test('progress follows the named easing, linear or by default smooth, and direction defaults to left',()=>{
  const doc=joined();
  const quarter=frameAt(doc,4.25).transition;
  assert.equal(quarter.kind,'dissolve');assert.equal(quarter.field,'transition');
  assert.equal(quarter.progress,.25);assert.equal(quarter.shotId,'whole');assert.equal(quarter.outgoingShotId,'code');
  assert.equal(frameAt(doc,4).transition.progress,0,'the first frame shows the outgoing picture alone');
  const slide=frameAt(doc,13.2).transition;
  assert.equal(slide.kind,'slide');assert.equal(slide.direction,'right');
  close(slide.progress,ease('smooth',.25));close(slide.progress,.15625);
  const wipe=frameAt(doc,16.2).transition;
  assert.equal(wipe.kind,'wipe');assert.equal(wipe.direction,'left');close(wipe.progress,ease('smooth',.25));
  assert.equal(frameAt(doc,4.5).transition.direction,undefined,'a dissolve has no direction');
});

test('the outgoing shot continues past its end: model at its end rate, camera held, cues that ran to the end',()=>{
  const doc=joined();
  // The code shot into the dissolve: rate (12 - 8) / 4 = 1 model second per video second.
  for(const u of [0,.25,.5,.9]){
    const out=frameAt(doc,4+u).transition.outgoing;
    assert.equal(out.shotId,'code');
    clock(out,12+1*u,`model at u = ${u}`);
    assert.deepEqual(views(out).view,{camera:[0,-10,0],target:[0,0,0]});
    assert.equal(panel(out).text,'wheel = Wheel()\nwheel.drives(saw)');assert.equal(panel(out).cursor,false);
    assert.deepEqual(views(out).hidden,[['Frame']]);
    assert.equal(out.transition,null,'the outgoing frame is a plain frame');
  }
  // The shot eased in to its end runs on at three times its last segment's average rate.
  const fading=frameAt(doc,9.3).transition;
  assert.equal(fading.outgoingShotId,'whole');
  clock(fading.outgoing,14+3*1*.3,'in: slope 3');
  assert.deepEqual(views(fading.outgoing).view,{camera:[4,-10,2],target:[0,0,0]},'the camera holds where its move ended');
  // The title, highlight and arrow that run to the end stay; the earlier ones do not.
  const out=frameAt(doc,13.4).transition.outgoing;
  assert.equal(out.shotId,'pawls');clock(out,18+.4);
  assert.deepEqual(['cut','early'].map(k=>[element(out,k).text,element(out,k).shown]),[['Runs to the cut',true],['Ends early',false]]);
  assert.deepEqual(views(out).highlight,{paths:[['Feed mechanism','Driving pawl']],others:'ghost',color:'#bf531f'});
  assert.deepEqual(views(out).marks.map(a=>a.text),['Pawl']);
  assert.deepEqual(views(out).hidden,[['Frame']]);
  assert.deepEqual(views(out).view,{camera:[4,-10,2],target:[0,0,0]});
  assert.equal(panel(out),undefined,'the shot places no source panel');
  // A held shot stays held.
  for(const u of [0,.3,.7])clock(frameAt(doc,16+u).transition.outgoing,18);
  // An outgoing shot eased out to rest, or smoothly, holds.
  for(const name of ['out','smooth','in-out']){
    const eased=joined();shotOf(eased,'whole').model.keys[2].ease=name;
    clock(frameAt(eased,9.3).transition.outgoing,14,name);
  }
});

test('fades: through the colour between shots, in from it at the head and out to it at the tail',()=>{
  const doc=joined();
  const at=t=>frameAt(doc,t).transition;
  // Between shots: the plate rises over the outgoing picture to the plain colour at the midpoint.
  assert.equal(at(9).plate,0);assert.equal(at(9).picture,'outgoing');assert.equal(at(9).color,'#faf7ef','default: style.background');
  close(at(9.3).plate,ease('smooth',.5));assert.equal(at(9.3).picture,'outgoing');
  let prior=-1;
  for(let i=0;i<18;i++){const x=at(9+i/fps);assert.equal(x.picture,'outgoing');assert.ok(x.plate>prior);prior=x.plate;}
  const middle=at(9.6);
  assert.equal(middle.plate,1);assert.equal(middle.picture,'incoming');assert.equal(middle.outgoing,null);
  prior=2;
  for(let i=18;i<36;i++){const x=at(9+i/fps);assert.equal(x.picture,'incoming');assert.ok(x.plate<prior);prior=x.plate;}
  close(at(9.9).plate,1-ease('smooth',.5));
  assert.equal(frameAt(doc,10.2).transition,null);
  // Head: exactly the colour on the first frame, gone at its end.
  assert.equal(at(0).plate,1);assert.equal(at(0).field,'fadeIn');assert.equal(at(0).kind,'fade');assert.equal(at(0).color,'#faf7ef');
  close(at(.5).plate,1-ease('smooth',.5));
  assert.ok(at(1-1/fps).plate<.01);
  assert.equal(frameAt(doc,1).transition,null);
  // Tail: nothing at its start, exactly the colour on the film's last frame.
  assert.equal(at(18).plate,0);assert.equal(at(18).field,'fadeOut');assert.equal(at(18).color,'#000000');
  assert.equal(at(20-1/fps).plate,1);
  assert.ok(at(19).plate>0&&at(19).plate<1);
  assert.equal(at(18).picture,'incoming');assert.equal(at(18).outgoing,null);
});

const refused=(edit,words)=>{
  const doc=joined();edit(doc);
  let message=null;
  try{resolveMovie(doc,{});}catch(error){message=error.message;}
  assert.ok(message!==null,`was not refused: ${words.join(', ')}`);
  for(const word of words)assert.ok(message.includes(word),`"${message}" does not name "${word}"`);
};

test('invalid joins are refused before rendering, naming the shot; a join longer than the shot before it is not',()=>{
  refused(d=>{shotOf(d,'whole').transition.ease='bounce';},['shot whole','bounce']);
  refused(d=>{shotOf(d,'closing').fadeOut.ease='ease-out';},['shot closing','ease-out']);
  refused(d=>{shotOf(d,'pawls').transition.color='black';},['shot pawls','transition.color','#rrggbb']);
  refused(d=>{shotOf(d,'closing').fadeOut.color='#00000';},['shot closing','fadeOut.color','#rrggbb']);
  refused(d=>{d.style.background='cream';},['shot code','fadeIn.color','#rrggbb']);
  refused(d=>{d.style.background='cream';delete shotOf(d,'code').fadeIn;},['shot pawls','transition.color','#rrggbb']);
  refused(d=>{shotOf(d,'whole').transition.duration=1/30;},['shot whole','transition.duration','at least two frames (0.067 s at 30 fps)']);
  refused(d=>{shotOf(d,'code').fadeIn.duration=1/30;},['shot code','fadeIn.duration','at least two frames']);
  refused(d=>{shotOf(d,'code').fadeIn.duration=0;},['shot code','fadeIn.duration','greater than 0']);
  // A join longer than its own shot is refused; longer than the shot before it, accepted.
  refused(d=>{shotOf(d,'held').transition.duration=3.5;},['shot held','transition','3.5 s is longer than shot held (3 s)']);
  refused(d=>{shotOf(d,'code').fadeIn.duration=4.5;},['shot code','fadeIn','4.5 s is longer than shot code (4 s)']);
  refused(d=>{shotOf(d,'closing').fadeOut.duration=5;},['shot closing','fadeOut','5 s is longer than shot closing (4 s)']);
  refused(d=>{shotOf(d,'code').transition={kind:'dissolve',duration:1};},['shot code','transition','the first shot comes in from nothing; use fadeIn']);
  const longer=joined();shotOf(longer,'whole').transition.duration=4.5;
  assert.doesNotThrow(()=>resolveMovie(longer,{}),'a 4.5 s dissolve out of the 4 s code shot');
});

test('an outgoing model that would run past the export is refused; a held one at its end is not',()=>{
  refused(d=>{shotOf(d,'code').model={from:291.5,to:295.5};},
    ['Shot code cannot continue 1 s into the dissolve to shot whole: its model would reach 296.50 s, past the export\'s 296 s']);
  // A fade shows the outgoing shot for half its duration; the in-eased end runs at three times the average.
  refused(d=>{shotOf(d,'whole').model={keys:[{at:0,seconds:292},{at:3,seconds:292},{at:5,seconds:296,ease:'in'}]};},
    ['Shot whole cannot continue 0.6 s into the fade to shot pawls: its model would reach 299.60 s, past the export\'s 296 s']);
  for(const edit of [
    d=>{shotOf(d,'code').model={from:296,to:296};},
    d=>{shotOf(d,'whole').model={keys:[{at:0,seconds:292},{at:3,seconds:292},{at:5,seconds:296,ease:'out'}]};},
    d=>{shotOf(d,'held').model={from:296,to:296};},
    d=>{shotOf(d,'closing').model={from:292,to:296};},
  ]){const doc=joined();edit(doc);assert.doesNotThrow(()=>resolveMovie(doc,{}));}
  const doc=joined();shotOf(doc,'code').model={from:296,to:296};
  clock(frameAt(doc,4.5).transition.outgoing,296,'held at the export end');
});

test('the end slope of each curve is its derivative at the key, in average rates',()=>{
  const h=1e-6;
  for(const name of EASINGS)assert.ok(Math.abs((1-ease(name,1-h))/h-endSlope(name))<1e-5,name);
  assert.throws(()=>endSlope('bounce'),/Unknown easing: bounce/);
});
