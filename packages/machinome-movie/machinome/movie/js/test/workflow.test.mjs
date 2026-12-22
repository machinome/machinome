// Layer 3 (pure): the frame of a resolved movie keeps the authored model state
// and the lesson's cues: the take time of a view's bank follows each shot's
// model, a camera move mixes its cameras, a cut shows the next view's hidden
// layers, captions follow the speech's timestamps, and model keys land on the
// spoken cues. Inline resolved movies only.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {frameAt,captionsFromAlignment} from '../src/timeline.mjs';
import {inlineMovie,element,stateAt} from './inline-movie.mjs';

// Two chapters of one shot each, 4 s at 30 fps: the first view hides the
// frame and moves from camera a to b; the cut shows another view at b that
// hides nothing.
const movie=(model={from:8,to:12})=>inlineMovie({
  cameras:{a:{position:[0,0,10],target:[0,0,0],up:[0,1,0],fov:37},b:{position:[10,0,10],target:[0,0,0],up:[0,1,0],fov:37}},
  layers:{frame:[['Frame']]},
  chapters:[
    {id:'first',elements:{view:{kind:'view',camera:'a',hide:['frame']}},shots:[
      {id:'first',until:2,set:'frame',places:{stage:'view'},model,
        cues:[{at:0,actions:[{element:'view',action:'move',camera:'b',until:2}]}]}]},
    {id:'second',elements:{view:{kind:'view',camera:'b'}},shots:[
      {id:'second',until:2,set:'frame',places:{stage:'view'},model:{from:12,to:12}}]}]});

test('the take time follows the shot\'s model, the camera mixes along its move and a cut shows the next view\'s layers',()=>{
  const film=movie();
  const middle=stateAt(film,1,'view');
  assert.equal(middle.bank.time,10);
  assert.deepEqual(middle.view.camera,[5,0,10]);
  assert.deepEqual(middle.hidden,[['Frame']]);
  const boundary=frameAt(film,2);
  assert.equal(boundary.shotId,'second');
  assert.deepEqual(element(boundary,'view').hidden,[]);
  assert.equal(stateAt(film,3,'view').bank.time,12);
  assert.throws(()=>frameAt(film,4),/outside/);
});

test('captions follow supplied speech timestamps, not guessed reading speed',()=>{
  const alignment={characters:[...'Hi all.'],character_start_times_seconds:[0,.1,.2,1,1.1,1.2,1.3],
    character_end_times_seconds:[.1,.2,.3,1.1,1.2,1.3,1.4]};
  const cues=captionsFromAlignment(alignment,10);
  assert.equal(cues[0].start,10);assert.equal(cues[0].end,11.4);
  assert.equal(cues[0].text,'Hi all.');
});

test('model keys synchronize stroke boundaries with spoken cues',()=>{
  const film=movie({keys:[{at:0,seconds:8},{at:1.5,seconds:10},{at:2,seconds:12}]});
  assert.equal(stateAt(film,1.5,'view').bank.time,10);
  assert.equal(stateAt(film,1.75,'view').bank.time,11);
});
