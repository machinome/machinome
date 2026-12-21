// Rings, entrances and exits of a view's marks (graphic-overlays). Node only:
// the numbers the frame emits for a movie's ring, arrow and label actions and
// the refusals of those a movie cannot draw; the page and preview are proved
// in the browser layer.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {resolveMovie} from '../src/movie.mjs';
import {frameAt} from '../src/timeline.mjs';
import {EASINGS,ease} from '../src/easing.mjs';
import {fadeSubsets} from '../src/render.mjs';
import {movieDocument,element} from './inline-movie.mjs';

const DRIVING=['Feed mechanism','Driving pawl'],HOLDING=['Feed mechanism','Holding pawl'];
// A view's marks in a 2 s shot: a ring on a path (cue 0), a ring on a
// two-path layer (cue 1), an arrow drawn on (cue 2) and a label fading in and
// out (cue 3); a plain shot follows in the same chapter.
const overlays=()=>movieDocument({
  style:{background:'#faf7ef',foreground:'#222222',accent:'#bf531f',fontFamily:'DejaVu Sans'},
  cameras:{a:{position:[0,0,10],target:[0,0,0],up:[0,1,0],fov:37}},
  layers:{feed:[['Feed mechanism']],pawls:[DRIVING,HOLDING],'rope-1':[['Feed mechanism','Ratchet to reduction shaft']],frame:[['Frame']]},
  chapters:[{id:'mill',elements:{view:{kind:'view',camera:'a'}},shots:[
    {id:'pawls',until:2,set:'frame',places:{stage:'view'},model:{from:8,to:10},cues:[
      {at:0,until:1,actions:[{element:'view',action:'ring',part:DRIVING}]},
      {at:1,until:2,actions:[{element:'view',action:'ring',part:'pawls',padding:.02}]},
      {at:.5,until:2,actions:[{element:'view',action:'arrow',part:DRIVING,place:[.1,.3],text:'Driving pawl',enter:{kind:'draw',duration:.8,ease:'out'}}]},
      {at:0,until:2,actions:[{element:'view',action:'label',part:HOLDING,offset:[.12,-.03],text:'Holding pawl',
        enter:{kind:'fade',duration:.5},leave:{kind:'fade',duration:.4}}]}]},
    {id:'plain',until:2,set:'frame',places:{stage:'view'},model:{from:10,to:12}}]}]});
const marksOf=doc=>doc.chapters[0].shots[0].cues.map(c=>c.actions[0]);
const id=index=>`cues[${index}].actions[0]`;
const films=new WeakMap();
const filmOf=doc=>{if(!films.has(doc))films.set(doc,resolveMovie(doc,{}));return films.get(doc);};
const cue=(doc,t,index)=>element(frameAt(filmOf(doc),t),'view').marks.find(a=>a.id===id(index));

test('simultaneous fades preserve an opaque intervening label and compose overlapping marks at their authored opacities',()=>{
  const mark=(id,opacity)=>({id,kind:'label',target:{point:[0,0,0]},text:id,offset:[0,0],opacity,drawn:1});
  const frame={time:0,chapterId:'c',shotId:'s',set:'frame',slots:{stage:'c.view'},transition:null,
    elements:{'c.view':{kind:'view',time:0,view:{camera:[0,0,1],target:[0,0,0]},up:[0,1,0],fov:37,hidden:[],highlight:null,
      marks:[mark('m0',.25),mark('m1',1),mark('m2',.6)]}}};
  const variants=fadeSubsets(frame);
  const drawn=v=>v.elements['c.view'].marks;
  assert.deepEqual(variants.map(v=>drawn(v).map(a=>a.id)),[['m1'],['m0','m1'],['m1','m2'],['m0','m1','m2']]);
  assert.deepEqual(variants.map(v=>v.weight),[.75*.4,.25*.4,.75*.6,.25*.6]);
  assert.equal(variants.reduce((sum,v)=>sum+v.weight,0),1);
  // Each subset draws its marks whole: the blend, not the mark, carries the opacity.
  for(const v of variants)for(const a of drawn(v)){assert.equal(a.opacity,1);assert.equal(a.drawn,1);}
  assert.deepEqual(frame.elements['c.view'].marks.map(m=>m.opacity),[.25,1,.6],'the frame itself is not changed');
  // One overlapping pixel: the middle, opaque label hides mark 0. Mark 2
  // remains above it. The subset blend must equal that draw order exactly.
  const pixel=chosen=>chosen.reduce((under,a)=>a.id==='m0'?100:a.id==='m1'?180:30,20);
  const mixed=variants.reduce((sum,v)=>sum+v.weight*pixel(drawn(v)),0);
  assert.ok(Math.abs(mixed-(.6*30+.4*180))<1e-12);
  // A frame with nothing fading has no subsets.
  const plain=structuredClone(frame);for(const m of plain.elements['c.view'].marks)m.opacity=1;
  assert.equal(fadeSubsets(plain),null);
});

test('rings are emitted with explicit padding, and end at their until',()=>{
  const doc=overlays();
  assert.doesNotThrow(()=>filmOf(doc));
  assert.deepEqual(cue(doc,.5,0),{id:id(0),kind:'ring',target:{paths:[DRIVING]},padding:.01,opacity:1,drawn:1});
  assert.deepEqual(cue(doc,1.5,1),{id:id(1),kind:'ring',target:{paths:[DRIVING,HOLDING]},padding:.02,opacity:1,drawn:1});
  assert.equal(cue(doc,1,0),undefined,'a ring ends at its until');
});

test('opacity and drawn fraction follow the entrance and exit through their easing',()=>{
  const doc=overlays();
  const label=t=>cue(doc,t,3),arrow=t=>cue(doc,t,2);
  assert.equal(label(0).opacity,0,'a fade starts from nothing');
  assert.equal(label(.25).opacity,ease('smooth',.5),'default smooth at the entrance midpoint');
  assert.equal(label(.5).opacity,1,'exactly the mark at the entrance end');
  assert.equal(label(1.6).opacity,1,'exactly the mark at the exit start');
  // The exit midpoint as the frame computes it in binary, (l - (to - d)) / d at 1.8 s.
  assert.equal(label(1.8).opacity,1-ease('smooth',(1.8-(2-.4))/.4));
  assert.ok(Math.abs(label(1.8).opacity-(1-ease('smooth',.5)))<1e-12);
  assert.ok(label(2-1/30).opacity>0&&label(2-1/30).opacity<.02,'nearly gone on the last frame of the cue');
  for(const t of [0,.25,.5,1,1.6,1.8])assert.equal(label(t).drawn,1,`a fade draws the whole mark at ${t}`);
  assert.equal(arrow(.5).drawn,0,'a draw-on starts with none of its stroke');
  assert.equal(arrow(.9).drawn,ease('out',.5));assert.equal(arrow(.9).drawn,.875);
  for(const t of [1.3,1.5,1.9])assert.equal(arrow(t).drawn,1,`drawn exactly from at + 0.8 on, at ${t}`);
  for(const t of [.5,.9,1.3,1.9])assert.equal(arrow(t).opacity,1,`a draw-on never fades, at ${t}`);
  for(const name of EASINGS){
    const eased=overlays();marksOf(eased)[3].enter.ease=name;
    assert.equal(cue(eased,.125,3).opacity,ease(name,.25),name);
  }
  // The whole mark as emitted: its own fields, then opacity and drawn.
  assert.deepEqual(arrow(.9),{id:id(2),kind:'arrow',text:'Driving pawl',target:{paths:[DRIVING]},place:[.1,.3],opacity:1,drawn:.875});
  assert.deepEqual(label(.5),{id:id(3),kind:'label',text:'Holding pawl',target:{paths:[HOLDING]},offset:[.12,-.03],opacity:1,drawn:1});
});

test('into a transition, a mark that leaves is gone, and one that does not continues at full strength',()=>{
  const joined=edit=>{const doc=overlays();edit?.(doc);doc.chapters[0].shots[1].transition={kind:'dissolve',duration:1};return doc;};
  const outgoing=(doc,t)=>element(frameAt(filmOf(doc),t).transition.outgoing,'view').marks;
  const doc=joined();
  for(const t of [2,2.5,2.9]){
    const out=outgoing(doc,t);
    assert.deepEqual(out.map(a=>a.id),[id(1),id(2)],`only the marks without leave at ${t}`);
    assert.deepEqual(out[0],{id:id(1),kind:'ring',target:{paths:[DRIVING,HOLDING]},padding:.02,opacity:1,drawn:1});
    assert.equal(out[1].opacity,1);assert.equal(out[1].drawn,1);
  }
  const kept=joined(d=>{delete marksOf(d)[3].leave;});
  const label=outgoing(kept,2.5).find(a=>a.id===id(3));
  assert.equal(label.opacity,1);assert.equal(label.drawn,1);
});

test('rings, entrances and exits a movie cannot draw are refused before rendering, naming the shot and the mark',()=>{
  const refused=(edit,words)=>{
    const doc=overlays();edit(marksOf(doc));
    let message=null;
    try{resolveMovie(doc,{});}catch(error){message=error.message;}
    assert.ok(message!==null,`was not refused: ${words.join(', ')}`);
    for(const word of ['shot pawls',...words])assert.ok(message.includes(word),`"${message}" does not name "${word}"`);
  };
  refused(a=>{delete a[0].part;a[0].point=[0,0,0];},['cues[0].actions[0]']);
  refused(a=>{a[0].text='Pawl';},['cues[0].actions[0]','text']);
  refused(a=>{a[2].padding=.02;},['cues[2].actions[0]']);
  refused(a=>{a[3].enter.kind='scale';},['cues[3].actions[0]','enter.kind',"'scale'"]);
  refused(a=>{a[3].leave.kind='draw';},['cues[3].actions[0]','leave.kind',"'draw'"]);
  refused(a=>{a[3].enter={kind:'draw',duration:.5};},['cues[3].actions[0]','enter.kind',"'draw'",'a ring or an arrow']);
  refused(a=>{a[3].enter.ease='bounce';},['cues[3].actions[0]','bounce']);
  refused(a=>{a[3].leave.ease='ease-out';},['cues[3].actions[0]','ease-out']);
  refused(a=>{a[3].enter.duration=1/60;},['cues[3].actions[0].enter.duration','at least two frames (0.067 s at 30 fps)']);
  refused(a=>{a[0].enter={kind:'draw',duration:1.2};},['cues[0].actions[0].enter.duration','1.2 s is longer than the cue\'s 1.000 s']);
  refused(a=>{a[0].leave={kind:'fade',duration:1.5};},['cues[0].actions[0].leave.duration','1.5 s is longer than the cue\'s 1.000 s']);
  // An entrance and an exit that together fill the cue are accepted.
  const doc=overlays();Object.assign(doc.chapters[0].shots[0].cues[0],{until:1.2});
  Object.assign(marksOf(doc)[0],{enter:{kind:'draw',duration:.8},leave:{kind:'fade',duration:.4}});
  assert.doesNotThrow(()=>resolveMovie(doc,{}));
});

// The proofs of preview (design D8) are functions of decoded images, proved here
// on small synthetic ones. Imported when run, so a missing proof fails its test only.
const image=(width,height,paint)=>{const rgb=Buffer.alloc(width*height*3);
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){const c=paint(x,y);for(let k=0;k<3;k++)rgb[(y*width+x)*3+k]=c[k];}
  return {width,height,rgb};};
const PAPER=[100,110,120],ACCENT=[191,83,31];
const blend=(a,b,w)=>a.map((v,k)=>Math.round((1-w)*v+w*b[k]));

test('the fade proof accepts the predicted blend, refuses one 9 levels off, and records identical pictures as vacuous',async()=>{
  const {proveMark}=await import('../src/pixels.mjs');
  const stroke=(x,y)=>y===4&&x>=2&&x<10;
  const without=image(12,8,()=>PAPER),full=image(12,8,(x,y)=>stroke(x,y)?ACCENT:PAPER);
  const a=ease('smooth',.5),composed=image(12,8,(x,y)=>stroke(x,y)?blend(PAPER,ACCENT,a):PAPER);
  const where='pawls #0 enter at 0.40 s';
  const passed=proveMark('enter',{composed,full,without},{where,entrance:'fade',opacity:a});
  assert.ok(passed.largestDifference<=.5);assert.equal(passed.vacuous,false);
  const off=image(12,8,(x,y)=>stroke(x,y)?blend(PAPER,ACCENT,a).map((v,k)=>k===0&&x===5?v+9:v):PAPER);
  assert.throws(()=>proveMark('leave',{composed:off,full,without},{where:'pawls #0 leave at 45.07 s',opacity:a}),
    error=>/^Annotation fade does not blend as its easing predicts: pawls #0 leave at 45\.07 s \(largest difference 9(\.\d+)? levels\)$/.test(error.message));
  const vacuous=proveMark('leave',{composed:without,full:without,without},{where,opacity:a});
  assert.deepEqual(vacuous,{largestDifference:0,vacuous:true});
});

test('the draw-on proof needs part of the stroke at the inside point and none at the outside point',async()=>{
  const {proveMark}=await import('../src/pixels.mjs');
  const where='pawls #0 enter at 0.50 s',inside={x:3,y:4},outside={x:9,y:4};
  const without=image(12,8,()=>PAPER),full=image(12,8,(x,y)=>y===4?ACCENT:PAPER);
  const half=image(12,8,(x,y)=>y===4&&x<6?ACCENT:PAPER);
  const info={where,entrance:'draw',inside,outside};
  assert.equal(proveMark('enter',{composed:half,full,without},info).vacuous,false);
  assert.throws(()=>proveMark('enter',{composed:full,full,without},info),/^Error: Annotation draw-on shows the rest of its stroke: pawls #0 enter at 0\.50 s/);
  assert.throws(()=>proveMark('enter',{composed:without,full,without},info),/^Error: Annotation draw-on shows none of its stroke: pawls #0 enter at 0\.50 s/);
  const short=image(12,8,(x,y)=>y===4&&x<8?ACCENT:PAPER);
  assert.throws(()=>proveMark('enter',{composed:half,full:short,without},info),/^Error: Annotation draw-on proof shows nothing: the complete stroke does not reach the outside point: pawls #0 enter at 0\.50 s/);
});

test('an entrance starts from nothing (or from its words alone), and ends, as an exit starts, on the mark as drawn',async()=>{
  const {proveMark}=await import('../src/pixels.mjs');
  const where='pawls #2 enter-start at 0.50 s';
  const without=image(12,8,()=>PAPER),full=image(12,8,(x,y)=>y===4||(x<3&&y<2)?ACCENT:PAPER);
  const words=image(12,8,(x,y)=>x<3&&y<2?ACCENT:PAPER),text={x:0,y:0,width:3,height:2};
  assert.equal(proveMark('enter-start',{composed:without,full,without},{where,entrance:'fade'}).largestDifference,0);
  assert.throws(()=>proveMark('enter-start',{composed:words,full,without},{where,entrance:'fade'}),/^Error: Annotation entrance does not start from nothing: pawls #2 enter-start at 0\.50 s \(largest difference \d+ levels\)$/);
  assert.equal(proveMark('enter-start',{composed:words,full,without},{where,entrance:'draw',text}).largestDifference,0);
  assert.throws(()=>proveMark('enter-start',{composed:full,full,without},{where,entrance:'draw',text}),/^Error: Annotation draw-on does not start from its words alone: pawls #2 enter-start/);
  assert.equal(proveMark('enter-end',{composed:full,full,without},{where}).largestDifference,0);
  assert.throws(()=>proveMark('enter-end',{composed:words,full,without},{where:'pawls #2 enter-end at 1.30 s'}),/^Error: Annotation entrance changes the mark it ends on: pawls #2 enter-end at 1\.30 s/);
  assert.throws(()=>proveMark('leave-start',{composed:words,full,without},{where:'pawls #3 leave-start at 1.60 s'}),/^Error: Annotation exit does not start from the mark as drawn: pawls #3 leave-start at 1\.60 s/);
});
