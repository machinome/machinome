// Layer 3 (pure): a view's highlight is on from its cue's at to its until,
// with its others and its colour made explicit, and a cut restores the view.
// An inline resolved movie; the refusals of a movie's highlight are the
// shared invalid fixtures' (unknown-part) and movie-document.test.mjs's.
import {test} from 'vitest';
import assert from 'node:assert/strict';
import {inlineMovie,stateAt} from './inline-movie.mjs';

const highlighted=()=>inlineMovie({
  style:{background:'#faf7ef',foreground:'#222222',accent:'#bf531f',fontFamily:'DejaVu Sans'},
  cameras:{a:{position:[0,0,10],target:[0,0,0],up:[0,1,0],fov:37}},
  layers:{feed:[['Feed mechanism']],frame:[['Frame']],pawls:[['Feed mechanism','Driving pawl'],['Feed mechanism','Holding pawl']]},
  chapters:[{id:'mill',elements:{view:{kind:'view',camera:'a'}},shots:[
    {id:'pawls',until:4,set:'frame',places:{stage:'view'},model:{from:8,to:12},cues:[
      {at:0,until:2,actions:[{element:'view',action:'highlight',parts:['pawls',['Feed mechanism','Ratchet']],others:'ghost'}]},
      {at:2,until:3,actions:[{element:'view',action:'highlight',parts:[['Feed mechanism','Holding pawl']],color:'#237c86'}]}]},
    {id:'after',until:2,set:'frame',places:{stage:'view'},model:{from:12,to:14}}]}]});

test('the active highlight is emitted with explicit others and colour, and ends at its cue or cut',()=>{
  const film=highlighted(),highlight=t=>stateAt(film,t,'view').highlight;
  assert.deepEqual(highlight(1),{paths:[['Feed mechanism','Driving pawl'],['Feed mechanism','Holding pawl'],['Feed mechanism','Ratchet']],others:'ghost',color:'#bf531f'});
  assert.deepEqual(highlight(2),{paths:[['Feed mechanism','Holding pawl']],others:'keep',color:'#237c86'});
  assert.equal(highlight(3.5),null);
  assert.equal(highlight(4),null,'a cut restores');
});
