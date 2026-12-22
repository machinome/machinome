// Layer 7 and 8: the speech command over cached takes, on a one-chapter
// movie document loaded as the command line loads it.
import {slowTest as test} from '../support/memo.mjs';
import assert from 'node:assert/strict';
import {mkdir, writeFile, readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {speech,readSpeechTake,speechCacheEntry,spokenChapters} from '../../src/speech.mjs';
import {loadMovie} from '../../src/movie.mjs';
import {hash} from '../../src/util.mjs';
import {movieProject} from '../movie-project.mjs';
import {movieDocument} from '../inline-movie.mjs';
import {keyLayout,FAKE_KEY} from '../support/key-layouts.mjs';

// The chapter `hook` narrates 'Hello.' over one 1 s shot; `titles` adds a
// title revealed as spoken, which needs the take to load. The take is cached
// before the document is loaded, as the speech command caches it.
async function fixture(t, {cached=true, checksum=true, spokenTitle=false, pcm=false, alignment='Hello.'}={}) {
  const project=await movieProject(t);
  const voice='test-voice', model='test-model';
  const doc=movieDocument({seconds:1,title:'Speech',output:{width:320,height:180,fps:30},
    audio:{provider:'elevenlabs',voice,model,...(pcm?{outputFormat:'pcm_24000'}:{})},cameras:{a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37}},
    chapters:[{id:'hook',narration:'Hello.',elements:{view:{kind:'view',camera:'a'},...(spokenTitle?{hello:{kind:'title',text:'Hello.'}}:{})},
      shots:[{id:'hook',until:1,set:spokenTitle?'split':'frame',places:spokenTitle?{left:'hello',right:'view'}:{stage:'view'},model:{from:0,to:1},
        cues:spokenTitle?[{at:0,until:1,actions:[{element:'hello',action:'show',reveal:{timing:'spoken'}}]}]:[]}]}]});
  const document=await project.write(doc),pending=await project.pending(doc);
  // The cache key, literally: a legacy-model request for the chapter's text.
  const request={text:'Hello.',model_id:model,
    voice_settings:{stability:.65,similarity_boost:.75,style:0,use_speaker_boost:true,speed:1},
    seed:4217,previous_text:undefined,next_text:undefined};
  const format=pcm?'pcm_24000':'mp3_44100_128';
  const cache=hash(JSON.stringify({voice,request,format}));
  const dir=join(pending.paths.build,'audio');await mkdir(dir,{recursive:true});
  const file=join(dir,`hook-${cache.slice(0,16)}.${pcm?'wav':'mp3'}`);
  assert.equal(speechCacheEntry(pending,spokenChapters(pending),0).file,file,'the key of the chapter\'s take');
  // Deliberately not playable audio: refusal must happen before mixing/decoding.
  const bytes=Buffer.from('cached speech fixture');
  if(cached){
    await writeFile(file,bytes);
    await writeFile(file+'.json',JSON.stringify({cache,request,sha256:checksum?hash(bytes):'wrong',duration:2,
      alignment:{characters:[...alignment],character_start_times_seconds:[0,.1,.2,.3,.4,.5],
        character_end_times_seconds:[.1,.2,.3,.4,.5,.6]}}));
  }
  return {file,bytes,document,load:()=>loadMovie(document)};
}
const shot=film=>film.chapters[0].shots[0];

test('cached speech overflow is refused without deleting the generated segment',async t=>{
  const {load,file,bytes}=await fixture(t);
  await assert.rejects(speech(await load()),/Narration exceeds chapter timing.*\n.*hook: audio 2.00s, slot 0.70s/);
  assert.deepEqual(await readFile(file),bytes);
});

test('cache-only rendering refuses missing speech instead of generating it',async t=>{
  const {load}=await fixture(t,{cached:false});
  await assert.rejects(speech(await load()),/Missing speech for hook/);
});

test('corrupt cached speech is refused instead of silently regenerated',async t=>{
  const {load}=await fixture(t,{checksum:false});
  await assert.rejects(speech(await load()),/Audio cache checksum mismatch/);
});

test('word timing reads only the exact cached take and verifies its checksum without a key or network',async t=>{
  const {load,file,bytes}=await fixture(t),episode=await load();
  const before=process.env.ELEVENLABS_API_KEY,fetch=globalThis.fetch;
  delete process.env.ELEVENLABS_API_KEY;
  globalThis.fetch=()=>{throw new Error('Network was called for cache-only word timing');};
  try{
    const take=await readSpeechTake(episode,shot(episode));
    assert.equal(take.sha256,hash(bytes));
    assert.deepEqual(take.alignment.characters,[...'Hello.']);
    assert.equal(take.file,file);
    const missing=await (await fixture(t,{cached:false})).load();
    await assert.rejects(readSpeechTake(missing,shot(missing)),
      /Word timing needs cached speech for shot hook; run the speech command first/);
    const corrupt=await (await fixture(t,{checksum:false})).load();
    await assert.rejects(readSpeechTake(corrupt,shot(corrupt)),/Audio cache checksum mismatch/);
  }finally{globalThis.fetch=fetch;if(before===undefined)delete process.env.ELEVENLABS_API_KEY;else process.env.ELEVENLABS_API_KEY=before;}
});

test('a take whose measured text differs from the narration is refused at the load, and the take is kept',async t=>{
  const {load,file,bytes}=await fixture(t,{spokenTitle:true,alignment:'Hallo.'});
  await assert.rejects(load(),/Missing spoken phrase in recorded speech.*hook/);
  assert.deepEqual(await readFile(file),bytes);
});

// The key's lookup, on throwaway checkouts only: the speech command is told
// which checkout it runs from, so no test ever reaches this repository's own
// `.env` files. The provider is a double that answers with 0.3 s of silence and
// records the key it was handed; nothing leaves the process.
// `env` is the variable's value for the run, undefined for none.
const restores=new WeakSet();
function provider(t,env){
  if(!restores.has(t)){
    restores.add(t);
    const fetch=globalThis.fetch,log=console.log,before=process.env.ELEVENLABS_API_KEY;
    t.onTestFinished(()=>{globalThis.fetch=fetch;console.log=log;
      if(before===undefined)delete process.env.ELEVENLABS_API_KEY;else process.env.ELEVENLABS_API_KEY=before;});
  }
  const requests=[],output=[];
  if(env===undefined)delete process.env.ELEVENLABS_API_KEY;else process.env.ELEVENLABS_API_KEY=env;
  console.log=(...args)=>output.push(args.join(' '));
  globalThis.fetch=async(url,init)=>{
    requests.push({url:String(url),key:init.headers['xi-api-key']});
    const pcm=Buffer.alloc(Math.round(.3*24000)*2);
    const alignment={characters:[...'Hello.'],character_start_times_seconds:[0,.04,.08,.12,.16,.2],
      character_end_times_seconds:[.04,.08,.12,.16,.2,.24]};
    return new Response(JSON.stringify({audio_base64:pcm.toString('base64'),alignment}),
      {status:200,headers:{'content-type':'application/json'}});
  };
  return {requests,output};
}

test('speech from another work tree finds the key in the primary work tree\'s .env',async t=>{
  const {checkout,primary}=await keyLayout(t,'worktree');
  await writeFile(join(primary,'.env'),`ELEVENLABS_API_KEY=${FAKE_KEY}\n`);
  const {load,file}=await fixture(t,{cached:false,pcm:true}),episode=await load();
  const {requests,output}=provider(t,undefined);
  await speech(episode,{generate:true,checkout});
  assert.deepEqual(requests.map(r=>r.key),[FAKE_KEY],'one request, carrying the primary\'s key');
  assert.ok(requests[0].url.startsWith('https://api.elevenlabs.io/'));
  assert.equal(JSON.parse(await readFile(file+'.json','utf8')).duration.toFixed(2),'0.30');
  assert.equal(process.env.ELEVENLABS_API_KEY,undefined,'the lookup leaves the environment alone');
  assert.ok(output.length>0&&!output.some(line=>line.includes(FAKE_KEY)),'the key is never printed');
});

test('the key is taken from the environment first, then the checkout\'s .env, then the primary\'s',async t=>{
  const {checkout,primary}=await keyLayout(t,'worktree');
  await writeFile(join(primary,'.env'),'ELEVENLABS_API_KEY=fake-primary-key\n');
  await writeFile(join(checkout,'.env'),'ELEVENLABS_API_KEY=fake-checkout-key\n');
  const fromEnvironment=provider(t,'fake-environment-key');
  await speech(await (await fixture(t,{cached:false,pcm:true})).load(),{generate:true,checkout});
  assert.deepEqual(fromEnvironment.requests.map(r=>r.key),['fake-environment-key']);
  const fromCheckout=provider(t,undefined);
  await speech(await (await fixture(t,{cached:false,pcm:true})).load(),{generate:true,checkout});
  assert.deepEqual(fromCheckout.requests.map(r=>r.key),['fake-checkout-key']);
  // A checkout .env without the key, or with it empty, passes the lookup on.
  await writeFile(join(checkout,'.env'),'OTHER=1\nELEVENLABS_API_KEY=\n');
  const fromPrimary=provider(t,undefined);
  await speech(await (await fixture(t,{cached:false,pcm:true})).load(),{generate:true,checkout});
  assert.deepEqual(fromPrimary.requests.map(r=>r.key),['fake-primary-key']);
});

test('speech with no key refuses, naming every place it looked in order, and asks nothing',async t=>{
  const worktree=await keyLayout(t,'worktree');
  const episode=await (await fixture(t,{cached:false,pcm:true})).load();
  const {requests}=provider(t,undefined);
  const where=error=>error.message.slice(error.message.indexOf('looked in'));
  await assert.rejects(speech(episode,{generate:true,checkout:worktree.checkout}),error=>{
    assert.match(error.message,/ELEVENLABS_API_KEY/);
    assert.equal(where(error),`looked in the environment, ${join(worktree.checkout,'.env')}, ${join(worktree.primary,'.env')}`);
    return true;});
  const plain=await keyLayout(t,'plain');
  await assert.rejects(speech(episode,{generate:true,checkout:plain.checkout}),error=>{
    assert.equal(where(error),`looked in the environment, ${join(plain.checkout,'.env')}`);return true;});
  // An empty variable in the environment ends the lookup: no file is read.
  await writeFile(join(worktree.primary,'.env'),`ELEVENLABS_API_KEY=${FAKE_KEY}\n`);
  process.env.ELEVENLABS_API_KEY='';
  await assert.rejects(speech(episode,{generate:true,checkout:worktree.checkout}),error=>{
    assert.equal(where(error),'looked in the environment (set but empty)');
    assert.ok(!error.message.includes(FAKE_KEY));return true;});
  assert.deepEqual(requests,[]);
});
