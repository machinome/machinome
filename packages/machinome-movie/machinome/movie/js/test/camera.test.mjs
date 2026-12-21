// Layer 3 (pure): a view's move changes field of view and up between its
// cameras, and a frame whose up lies along the view direction is refused,
// naming the shot. Inline resolved movies only.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {checkFilm} from '../src/timeline.mjs';
import {inlineMovie,stateAt} from './inline-movie.mjs';

const CAMERAS={wide:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37},
  tight:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:20},
  rolled:{position:[0,-10,0],target:[0,0,0],up:[1,0,1],fov:37},
  along:{position:[0,-10,0],target:[0,0,0],up:[0,1,0],fov:37}};
// narrow [0, 3): the view moves from wide to `to` over its first 2 s; hold
// [3, 5): the same view, held. A second chapter's view at `next` follows.
const moving=(to='tight',next='tight')=>inlineMovie({cameras:structuredClone(CAMERAS),chapters:[
  {id:'lens',elements:{view:{kind:'view',camera:'wide'}},shots:[
    {id:'narrow',until:3,set:'frame',places:{stage:'view'},model:{from:8,to:11},
      cues:[{at:0,actions:[{element:'view',action:'move',camera:to,until:2}]}]},
    {id:'hold',until:2,set:'frame',places:{stage:'view'},model:{from:11,to:13}}]},
  {id:'after',elements:{view:{kind:'view',camera:next}},shots:[
    {id:'next',until:1,set:'frame',places:{stage:'view'},model:{from:13,to:14}}]}]});
const close=(a,b)=>a.every((v,i)=>Math.abs(v-b[i])<1e-12);
const unit=v=>{const l=Math.hypot(...v);return v.map(x=>x/l);};
const view=(film,t)=>stateAt(film,t,'view');

test('field of view eases between cameras and holds after the move',()=>{
  const film=moving();
  assert.equal(view(film,1).fov,28.5);
  assert.equal(view(film,.5).fov,37-17*.15625);
  assert.equal(view(film,2.5).fov,20);
  assert.deepEqual(view(film,1).view,{camera:[0,-10,0],target:[0,0,0]});
  // The next shot of the chapter holds the narrowed lens exactly.
  assert.equal(view(film,4).fov,20);assert.deepEqual(view(film,4).up,[0,0,1]);
});

test('up is mixed by direction and is always a unit vector',()=>{
  const film=moving('rolled');
  assert.ok(close(view(film,0).up,[0,0,1]));
  assert.ok(close(view(film,2).up,unit([1,0,1])));
  const ease=.5,mid=unit([0+(Math.SQRT1_2-0)*ease,0,1+(Math.SQRT1_2-1)*ease]);
  assert.ok(close(view(film,1).up,mid));
  for(const t of [.2,.7,1.3,1.9,2,2.5])assert.ok(Math.abs(Math.hypot(...view(film,t).up)-1)<1e-12);
  // A view whose up does not change carries its camera's up as written.
  assert.deepEqual(view(moving('tight','rolled'),5.5).up,[1,0,1]);
});

test('a move to a camera whose up lies along the view direction is refused, naming the shot',()=>{
  assert.doesNotThrow(()=>checkFilm(moving()));
  assert.throws(()=>checkFilm(moving('along')),/^Error: Camera up lies along the view direction in shot narrow \(places\.stage\) at 1\.90 s$/);
});
