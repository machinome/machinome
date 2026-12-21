// Layer 3 (pure): a view's arrow and label are marks of the view, emitted
// only while their cue is active, and the Viewer API a take requires is
// confirmed from the bundle's banner. An inline resolved movie; the refusals
// of a movie's marks are the shared invalid fixtures' (arrow-part-and-point,
// unknown-part, label-draws-in).
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {movieViewerApi} from '../src/movie.mjs';
import {viewerApiFromBanner,confirmViewerApi,viewerApiRefusal} from '../src/episode.mjs';
import {inlineMovie,stateAt} from './inline-movie.mjs';

const annotated=()=>inlineMovie({
  style:{background:'#faf7ef',foreground:'#222222',accent:'#bf531f',fontFamily:'DejaVu Sans'},
  cameras:{a:{position:[0,0,10],target:[0,0,0],up:[0,1,0],fov:37}},
  layers:{feed:[['Feed mechanism']],'rope-1':[['Feed mechanism','Ratchet to reduction shaft']],frame:[['Frame']]},
  chapters:[{id:'mill',elements:{view:{kind:'view',camera:'a'}},shots:[
    {id:'pawls',until:2,set:'frame',places:{stage:'view'},model:{from:8,to:10},cues:[
      {at:.5,until:1.5,actions:[{element:'view',action:'arrow',part:['Feed mechanism','Driving pawl'],place:[.18,.22],text:'Pulls one tooth'}]},
      {at:0,until:2,actions:[{element:'view',action:'label',part:'rope-1',offset:[.04,-.05],text:'Rope 1'}]}]},
    {id:'plain',until:2,set:'frame',places:{stage:'view'},model:{from:10,to:12}}]}]});
const marks=(film,t)=>stateAt(film,t,'view').marks;

test('an arrow on a path and a label on a layer are emitted only while active',()=>{
  const film=annotated();
  assert.deepEqual(marks(film,.25).map(a=>a.text),['Rope 1']);
  const both=marks(film,1);
  assert.deepEqual(both.map(a=>a.kind),['arrow','label']);
  assert.deepEqual(both[0],{id:'cues[0].actions[0]',kind:'arrow',text:'Pulls one tooth',target:{paths:[['Feed mechanism','Driving pawl']]},
    place:[.18,.22],opacity:1,drawn:1});
  assert.deepEqual(both[1],{id:'cues[1].actions[0]',kind:'label',text:'Rope 1',target:{paths:[['Feed mechanism','Ratchet to reduction shaft']]},
    offset:[.04,-.05],opacity:1,drawn:1});
  assert.deepEqual(marks(film,1.5).map(a=>a.id),['cues[1].actions[0]']);
  assert.deepEqual(marks(film,2),[],'the cut removes every mark');
});

test('marks need the Viewer API a take requires, confirmed from the bundle banner by check',()=>{
  const required=movieViewerApi(annotated());
  assert.deepEqual(required,{api:29,reasons:['clocked take','marks (shot pawls)']});
  const banner=api=>`/*!\n * machinome-viewer.js - the browser viewer for machinome models\n * machinome-viewer 0.9.0 - viewer API ${api}\n */\nwindow.x=1;`;
  assert.equal(viewerApiFromBanner(banner(27)),27);
  assert.equal(viewerApiFromBanner('window.MachinomeViewer={}'),null);
  assert.throws(()=>confirmViewerApi(required,banner(28),'movie'),/needs Viewer API 29 for clocked take, marks \(shot pawls\); the selected viewer declares API 28/);
  assert.throws(()=>confirmViewerApi(required,'window.MachinomeViewer={}','movie'),/cannot confirm the viewer API/i);
  assert.throws(()=>confirmViewerApi(required,null,'movie'),/cannot confirm the viewer API/i);
  assert.equal(confirmViewerApi(required,banner(29),'movie'),29);
  assert.equal(confirmViewerApi(required,banner(30),'movie'),30);
});

test('the viewer refusal calls a movie a movie',()=>{
  const marks={api:29,reasons:['clocked take','marks (shot push)']};
  assert.equal(viewerApiRefusal(marks,28,'movie'),
    'This movie needs Viewer API 29 for clocked take, marks (shot push); the selected viewer declares API 28. Install a machinome-viewer that declares it: pip install -U "machinome[viewer]".');
  assert.throws(()=>confirmViewerApi(marks,'/*! machinome-viewer 0.7.1 - viewer API 28 */','movie'),/^Error: This movie needs Viewer API 29 for clocked take, marks \(shot push\)/);
  assert.throws(()=>confirmViewerApi(marks,null,'movie'),/this movie needs Viewer API 29/);
  assert.throws(()=>confirmViewerApi(marks,null,'movie'),e=>!/episode/.test(e.message));
});
