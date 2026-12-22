// Layer 3 (pure): a view's move eases as its action says, and a shot's model
// keys ease into the key they run to, meet every key and never run back. The
// restaged Revolutions machinome and genome shots as an inline resolved movie
// of one chapter.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {frameAt,checkFilm} from '../src/timeline.mjs';
import {checkMovie} from '../src/movie.mjs';
import {EASINGS,ease,keyedValue} from '../src/easing.mjs';
import {inlineMovie,element} from './inline-movie.mjs';

const unit=v=>{const l=Math.hypot(...v);return v.map(x=>x/l);};
const CAMERAS={mechanism:{position:[0,-10,4],target:[0,0,0],up:[0,0,1],fov:37},
  linkage:{position:[6,-8,2],target:[1,0,1],up:[0,0,1],fov:37},
  rolled:{position:[0,-10,4],target:[0,0,0],up:[1,0,1],fov:37}};
// machinome [0, 14): held at 453 s until 3.733, then eased in to 461; genome
// [14, 26.5): eased out to 466.8 at 6.899 and held, its view moving from
// mechanism to linkage over [0, 9.615], eased out. The take is 1460 s.
const restaged=(edit)=>{
  const film=inlineMovie({seconds:1460,cameras:structuredClone(CAMERAS),chapters:[{id:'revolutions',
    elements:{view:{kind:'view',camera:'mechanism'}},shots:[
      {id:'machinome',until:14,set:'frame',places:{stage:'view'},
        model:{keys:[{at:0,seconds:453},{at:3.733,seconds:453},{at:14,seconds:461,ease:'in'}]}},
      {id:'genome',until:12.5,set:'frame',places:{stage:'view'},
        model:{keys:[{at:0,seconds:461},{at:6.899,seconds:466.8,ease:'out'},{at:12.5,seconds:466.8}]},
        cues:[{at:0,actions:[{element:'view',action:'move',camera:'linkage',until:9.615,ease:'out'}]}]}]}]});
  edit?.(film);
  return film;
};
const shots=film=>film.chapters[0].shots;
const move=film=>shots(film)[1].cues[0].actions[0];
const frames=film=>Array.from({length:Math.round(film.output.durationSeconds*film.output.fps)},(_,i)=>i/film.output.fps);
const viewer=film=>t=>element(frameAt(film,t),'view');

test('a camera move follows its ease, position, target, field of view and up alike',()=>{
  const film=restaged(),a=CAMERAS.mechanism,b=CAMERAS.linkage,start=shots(film)[1].start,view=viewer(film);
  for(const local of [0,.5,1,3,6,9,9.5]){
    const w=ease('out',(start+local-start)/9.615),f=view(start+local);
    assert.deepEqual(f.view.camera,a.position.map((v,i)=>v+(b.position[i]-v)*w),`camera at ${local}`);
    assert.deepEqual(f.view.target,a.target.map((v,i)=>v+(b.target[i]-v)*w),`target at ${local}`);
    assert.equal(f.fov,a.fov+(b.fov-a.fov)*w,`fov at ${local}`);
  }
  // Already travelling at the cut: out covers far more of the move in its first second than smooth.
  assert.ok(ease('out',1/9.615)>0.25&&ease('smooth',1/9.615)<0.035);
  for(const local of [9.615,10,12.4])assert.deepEqual(view(start+local).view,{camera:b.position,target:b.target},'the hold after the move is exact');

  const linear=restaged(f=>{move(f).ease='linear';}),x=local=>viewer(linear)(start+local).view.camera[0];
  const steps=[1,2,3,4,5,6,7,8,9].map(s=>x(s)-x(s-1));
  for(const step of steps)assert.ok(Math.abs(step-6/9.615)<1e-12,`constant speed: ${step}`);

  const rolling=restaged(f=>{Object.assign(move(f),{camera:'rolled',ease:'in'});}),rollingView=viewer(rolling);
  for(const local of [0,1,4.8,8,9.615,11]){
    const w=ease('in',Math.min(1,(start+local-start)/9.615)),ua=unit([0,0,1]),ub=unit([1,0,1]);
    assert.deepEqual(rollingView(start+local).up,unit(ua.map((v,i)=>v+(ub[i]-v)*w)),`up at ${local}`);
  }
  const narrowing=restaged(f=>{f.cameras.tight={...f.cameras.mechanism,fov:20};Object.assign(move(f),{camera:'tight',ease:'in'});});
  const narrowingView=viewer(narrowing);
  for(const local of [2,5,9])assert.equal(narrowingView(start+local).fov,37+(20-37)*ease('in',(start+local-start)/9.615));
});

test('model time follows the ease of the key it runs to, meets every key and never runs back',()=>{
  const film=restaged(),view=viewer(film);
  for(const s of shots(film)){
    const keys=s.model.keys.map(k=>({at:k.at,value:k.seconds,ease:k.ease}));
    for(const t of frames(film).filter(t=>t>=s.start&&t<s.end))
      assert.ok(Math.abs(view(t).bank.time-keyedValue(keys,t-s.start,'linear'))<1e-9,`${s.id} at ${t}`);
    for(const k of s.model.keys)if(k.at<s.until)assert.ok(Math.abs(view(s.start+k.at).bank.time-k.seconds)<1e-9,`${s.id} key at ${k.at}`);
  }
  // Resume motion gently; settle into the pause.
  const seconds=t=>view(t).bank.time;
  assert.ok(seconds(3.733+1/30)-453<1e-3,'in leaves the hold from rest');
  assert.ok(466.8-seconds(14+6.899-1/30)<1e-3,'out arrives at rest');
  for(const name of EASINGS){
    const eased=restaged(f=>{for(const s of shots(f))s.model.keys.slice(1).forEach(k=>{k.ease=name;});move(f).ease=name;});
    let prior=-Infinity;
    for(const t of frames(eased)){
      const frame=frameAt(eased,t),time=element(frame,'view').bank.time,s=shots(eased).find(s=>s.id===frame.shotId);
      const local=t-s.start,keys=s.model.keys,i=keys.findLastIndex(k=>k.at<=local),lo=keys[i].seconds,hi=(keys[i+1]??keys[i]).seconds;
      assert.ok(time>=prior-1e-9,`${name}: model time decreases at ${t}`);
      assert.ok(time>=lo-1e-9&&time<=hi+1e-9,`${name}: ${time} leaves [${lo}, ${hi}] at ${t}`);
      for(const k of keys)if(Math.abs(local-k.at)<1e-12)assert.ok(Math.abs(time-k.seconds)<1e-9);
      prior=time;
    }
  }
  assert.doesNotThrow(()=>checkFilm(film));
});

test('an unknown easing of a model key or a move is refused naming the shot and the field',()=>{
  const unresolved=edit=>{
    const film=restaged(edit);
    const doc={...film,audio:{provider:'elevenlabs',model:'m',voice:'v'},status:'rehearsal',learningGoal:'Ease.',evidence:{},marks:{},
      model:{...film.model,manifest:'m.json',readiness:'Ready.',sourceRevision:'0'.repeat(40)},root:'.'};
    for(const key of ['resolved','excerpts','pictureMedia','wordTiming'])delete doc[key];
    doc.output={width:1280,height:720,fps:30};
    doc.stage={modules:[],elements:{},sets:{frame:{slots:['stage']}}};
    doc.chapters=doc.chapters.map(({start,end,...c})=>({...c,shots:c.shots.map(({start,end,...s})=>s)}));
    return doc;
  };
  assert.doesNotThrow(()=>checkMovie(unresolved()));
  for(const [edit,words] of [
    [f=>{shots(f)[1].model.keys[1].ease='ease-out';},['shot genome','model.keys[1].ease','ease-out']],
    [f=>{move(f).ease='bounce';},['shot genome','cues[0].actions[0]','bounce']]]){
    let message=null;
    try{checkMovie(unresolved(edit));}catch(error){message=error.message;}
    assert.ok(message!==null,'was not refused');
    for(const word of words)assert.ok(message.includes(word),`"${message}" does not name "${word}"`);
  }
});
