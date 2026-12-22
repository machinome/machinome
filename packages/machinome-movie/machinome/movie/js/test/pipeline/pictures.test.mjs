import {slowTest as test,artefact} from '../support/memo.mjs';
import assert from 'node:assert/strict';
import {mkdtemp,writeFile,readFile,symlink,copyFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {frameAt,checkFilm} from '../../src/timeline.mjs';
import {pictureRect,viewAt,clipFrameAt,loadPictures,extractClips,inspectClipProbe,clipCadence} from '../../src/pictures.mjs';
import {checkEnlargements,checkPictureViews} from '../../src/layout.mjs';
import {clipUses} from '../../src/film-assets.mjs';
import {inlineMovie} from '../inline-movie.mjs';

// A movie's pictures: its stills and clips probed by the load, its picture
// elements shown in a slot, their enlargement and views checked against the
// slot's measured box, and the clip spans the film decodes. The box a test
// gives is a layout as the stage's measurement reports it.
// Two boxes, as fractions of a 1920×1080 frame: a wide one and a narrow one.
const BOXES={wide:[.05,.16,.90,.63],narrow:[.56,.20,.42,.65]};
// The media a movie names, loaded as its load loads them: relative to the
// project directory `dir`, which is its repository.
const media=(dir,stills={},clips={})=>({source:'movie',stills,clips,paths:{repository:dir,base:dir,build:join(dir,'_build')}});
const IMAGE={file:'image.png',credit:'Own render',rights:'Own work',upscale:20};
const MOVIE={file:'movie.mp4',credit:null,rights:null,upscale:20};
// One chapter: the picture element `picture` (a still or a clip) shown in
// slot `plate` of the project set `board` from `at` to `until` of a 2 s shot,
// a second 2 s shot after it, joined by `join` when given.
function pictured({element,at=0,until=1.8,action={},join,pictureMedia={stills:{},clips:{}},paths}){
  const film=inlineMovie({output:{width:1920,height:1080,fps:30},chapters:[{id:'one',
    elements:{view:{kind:'view',camera:'a'},picture:{kind:'picture',...element}},shots:[
      {id:'first',until:2,set:'board',places:{stage:'view',plate:'picture'},model:{from:8,to:10},
        cues:[{at,until,actions:[{element:'picture',action:'show',...action}]}]},
      {id:'second',until:2,set:'board',places:{stage:'view'},model:{from:10,to:12},...(join?{transition:join}:{})}]}],
    cameras:{a:{position:[0,0,10],target:[0,0,0],up:[0,1,0],fov:37}},style:{background:'#faf7ef'}});
  return Object.assign(film,{pictureMedia,...(paths?{paths}:{})});
}
// The measured layout of the set `board`: its slot `plate`, fixed, at `box` pixels.
const layoutWith=box=>({sets:{board:[{slot:'plate',fixed:true,picture:box}]}});
const pictureIn=(frame)=>frame.elements[`${frame.chapterId}.picture`];
async function mediaFixture(t){
  const dir=await mkdtemp(join(tmpdir(),'videomaker-picture-matrix-'));
  t.onTestFinished(()=>rm(dir,{recursive:true,force:true}));
  execFileSync('git',['init','-q'],{cwd:dir});
  // The encoded stills and clips are an input product, memoized; the test
  // works on its own copies.
  const made=await artefact('pictures-media-matrix',{},async out=>{
    const still=(name,codec)=>execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=red:s=120x80',
      '-frames:v','1','-c:v',codec,join(out,name)]);
    still('image.png','png');still('photo.jpg','mjpeg');still('web.webp','webp');
    execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=blue:s=120x80:r=3',
      '-t','2','-c:v','libx264','-pix_fmt','yuv420p',join(out,'movie.mp4')]);
    execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=green:s=120x80:r=3',
      '-t','2','-c:v','libvpx-vp9',join(out,'movie.webm')]);
  });
  for(const name of ['image.png','photo.jpg','web.webp','movie.mp4','movie.webm'])await copyFile(join(made,name),join(dir,name));
  await writeFile(join(dir,'drawing.svg'),'<svg width="420" height="240" viewBox="0 0 420 240"><path d="M0 0L10 10"/></svg>');
  await writeFile(join(dir,'missing-viewbox.svg'),'<svg width="420" height="240"><path d="M0 0L10 10"/></svg>');
  await copyFile(join(dir,'photo.jpg'),join(dir,'wrong.png'));
  execFileSync('git',['add','.'],{cwd:dir});
  execFileSync('git',['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','media'],{cwd:dir});
  return {dir,e:media(dir,{image:{...IMAGE}},{movie:{...MOVIE}})};
}

test('picture geometry fits, covers, holds and keeps zoom fixed point',()=>{
  assert.deepEqual(pictureRect({width:1000,height:500},[0,0,1920,1080],'contain',{center:[.5,.5],zoom:1}),
    [0,.05555555555555558,1,.8888888888888888]);
  assert.deepEqual(pictureRect({width:1000,height:500},[0,0,1920,1080],'cover',{center:[.5,.5],zoom:1}),
    [-.0625,0,1.125,1]);
  const keys=[{at:1,center:[.5,.5],zoom:1},{at:8,center:[.5,.27],zoom:1.9,ease:'linear'}];
  assert.deepEqual(viewAt(keys,0),{center:[.5,.5],zoom:1});
  assert.deepEqual(viewAt(keys,8),{center:[.5,.27],zoom:1.9});
  assert.deepEqual(viewAt(keys,9),{center:[.5,.27],zoom:1.9});
  const mid=viewAt(keys,4.5),fixed=(.27*1.9-.5)/(1.9-1);
  assert.ok(Math.abs((fixed-mid.center[1])*mid.zoom-(fixed-.5))<1e-12);
  const pan=viewAt([{at:0,center:[.2,.3],zoom:2},{at:2,center:[.8,.7],zoom:2,ease:'linear'}],1);
  assert.deepEqual(pan,{center:[.5,.5],zoom:2});
  for(const [name,fit,expected] of [
    ['wide','contain',[.10625,0,.7875,1]],
    ['wide','cover',[0,-.134920634920635,1,1.26984126984127]],
    ['narrow','contain',[0,.21282051282051284,1,.5743589743589743]],
    ['narrow','cover',[-.3705357142857143,0,1.7410714285714286,1]]]){
    const area=BOXES[name].map((v,i)=>v*(i%2?1080:1920));
    const actual=pictureRect({width:1000,height:500},area,fit,{center:[.5,.5],zoom:1});
    assert.ok(actual.every((v,i)=>Math.abs(v-expected[i])<1e-12),`${name} ${fit}: ${actual}`);
  }
});

test('clips choose the frame on screen from irregular presentation timestamps',()=>{
  assert.deepEqual([0,.2,1/3,.5,.999,1].map(t=>clipFrameAt([0,1/3,2/3,1],t)),[0,0,1,1,2,3]);
  assert.deepEqual([0,.19,.2,.65,.66].map(t=>clipFrameAt([0,.2,.65],t)),[0,0,1,2,2]);
});

test('loading a movie\'s media probes real files, hashes and committed status; its slot\'s box refuses unallowed enlargement',async t=>{
  const dir=await mkdtemp(join(tmpdir(),'videomaker-pictures-test-'));
  t.onTestFinished(()=>rm(dir,{recursive:true,force:true}));
  execFileSync('git',['init','-q'],{cwd:dir});
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=red:s=100x80','-frames:v','1',join(dir,'image.png')]);
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=blue:s=100x80:r=3','-t','2','-c:v','libx264','-pix_fmt','yuv420p',join(dir,'movie.mp4')]);
  await writeFile(join(dir,'drawing.svg'),'<svg viewBox="0 0 420 240"><path d="M0 0L10 10"/></svg>');
  execFileSync('git',['add','.'],{cwd:dir});
  execFileSync('git',['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','media'],{cwd:dir});
  const e=media(dir,{image:{...IMAGE},drawing:{file:'drawing.svg',credit:'Own',rights:'Own'}},{movie:{...MOVIE}});
  await loadPictures(e);
  assert.deepEqual([e.pictureMedia.stills.image.width,e.pictureMedia.stills.image.height],[100,80]);
  assert.equal(e.pictureMedia.stills.image.committed,true);
  assert.equal(e.pictureMedia.stills.drawing.format,'svg');
  assert.equal(e.pictureMedia.clips.movie.timestamps[0],0);
  assert.ok(e.pictureMedia.clips.movie.timestamps.length>=5);
  // The whole frame as the slot's box: 100×80 contained in 1920×1080 is 13.5×.
  const still=pictured({element:{still:'image',fit:'contain'}}),frame=layoutWith([0,0,1920,1080]);
  const enlarged=structuredClone(e.pictureMedia);enlarged.stills.image.upscale=1;
  assert.throws(()=>checkEnlargements(still,enlarged,frame),/Still image would be enlarged 13\.50× in shot first/);
  assert.equal(checkEnlargements(still,e.pictureMedia,frame).get('first/one.picture'),'peak 13.50×; allowance 20×');
  // A clip shown in the film is decoded once into the build directory.
  const clip=pictured({element:{clip:'movie'},pictureMedia:e.pictureMedia,paths:e.paths});
  await extractClips(clip,clipUses(clip));
  assert.ok(e.pictureMedia.clips.movie.extraction.key);
  const index=JSON.parse(await readFile(join(e.pictureMedia.clips.movie.extraction.dir,'index.json'),'utf8'));
  assert.ok(index.frames.length>=5);
});

test('media loader accepts three raster formats and an internal SVG paint reference',async t=>{
  const {dir,e}=await mediaFixture(t);
  await writeFile(join(dir,'paint.svg'),'<svg viewBox="0 0 12 8"><defs><linearGradient id="paint"/></defs><rect width="12" height="8" fill="url( #paint)"/><rect width="2" height="2" fill=\'url("#paint")\'/></svg>');
  e.stills.photo={file:'photo.jpg',credit:null,rights:null,upscale:20};
  e.stills.web={file:'web.webp',credit:'Own',rights:'Own',upscale:20};
  e.stills.paint={file:'paint.svg',credit:'Own',rights:'Own'};
  e.clips.webm={file:'movie.webm',credit:'Own',rights:'Own',upscale:20};
  const result=await loadPictures(e);
  assert.deepEqual([result.stills.image.format,result.stills.photo.format,result.stills.web.format],['png','jpg','webp']);
  assert.deepEqual([result.stills.paint.width,result.stills.paint.height],[12,8]);
  assert.equal(result.stills.paint.committed,false);
  assert.equal(result.clips.webm.codec,'vp9');
});

test('media loader refuses escape, wrong bytes, animated and scripted stills, and incomplete provenance',async t=>{
  const {dir,e}=await mediaFixture(t);
  const another=await mkdtemp(join(tmpdir(),'videomaker-picture-outside-'));
  t.onTestFinished(()=>rm(another,{recursive:true,force:true}));
  await copyFile(join(dir,'image.png'),join(another,'outside.png'));
  await symlink(join(another,'outside.png'),join(dir,'link.png'));
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','testsrc2=s=120x80:r=2',
    '-frames:v','2','-plays','0','-f','apng',join(dir,'animated.png')]);
  const invalids=[
    [{file:join(another,'outside.png')},/outside the project/],
    [{file:'link.png'},/outside the project/],
    [{file:'wrong.png'},/not a single PNG/],
    [{file:'animated.png'},/not a single PNG/],
    [{file:'image.gif'},/Unsupported still extension/],
    [{file:'missing-viewbox.svg'},/viewBox="0 0 420 240"/],
    [{file:'drawing.svg',upscale:1.5},/upscale is not allowed on SVG/],
    [{file:'image.png',upscale:.9},/Invalid upscale/],
    [{file:'image.png',credit:undefined},/credit/],
    [{file:'image.png',rights:undefined},/rights/],
    [{file:'image.png',upsacle:2},/Unknown still field: upsacle/],
  ];
  for(const [change,pattern] of invalids){const bad=structuredClone(e);Object.assign(bad.stills.image,change);
    if(change.file?.endsWith('.svg')&&change.upscale===undefined)delete bad.stills.image.upscale;
    if(change.credit===undefined&&Object.hasOwn(change,'credit'))delete bad.stills.image.credit;
    if(change.rights===undefined&&Object.hasOwn(change,'rights'))delete bad.stills.image.rights;
    await assert.rejects(loadPictures(bad),pattern);}
  for(const [name,svg,pattern] of [
    ['script','<svg viewBox="0 0 1 1"><script>bad()</script></svg>',/script/],
    ['animate','<svg viewBox="0 0 1 1"><animate attributeName="x"/></svg>',/animation/],
    ['external','<svg viewBox="0 0 1 1"><image href="https://x.invalid/a.png"/></svg>',/external href/],
    ['external-bare','<svg viewBox="0 0 1 1"><image href=https:\/\/x.invalid\/a.png\/></svg>',/external href/],
    ['external-url','<svg viewBox="0 0 1 1"><rect style="fill:url(https://x.invalid/a.png)"/></svg>',/external href/],
    ['foreign','<svg viewBox="0 0 1 1"><foreignObject/></svg>',/foreignObject/],
    ['css-animation','<svg viewBox="0 0 1 1"><style>.a{animation-name:move}</style></svg>',/animation/],
    ['css-transition','<svg viewBox="0 0 1 1"><style>.a{transition-property:opacity}</style></svg>',/animation/],
  ]){await writeFile(join(dir,`${name}.svg`),svg);const bad=structuredClone(e);
    bad.stills.image={file:`${name}.svg`,credit:'Own',rights:'Own'};
    await assert.rejects(loadPictures(bad),pattern);}
  const clip=structuredClone(e);clip.clips.movie.unknown=1;
  await assert.rejects(loadPictures(clip),/Unknown clip field: unknown/);
  const changed=structuredClone(e);changed.stills.image={file:'drawing.svg',credit:'Own',rights:'Own'};
  await writeFile(join(dir,'drawing.svg'),(await readFile(join(dir,'drawing.svg'),'utf8'))+'\n');
  await loadPictures(changed);assert.equal(changed.pictureMedia.stills.image.committed,false);
});

test('enlargement is explicit, a smaller slot enlarges less, and a larger output is checked again',()=>{
  const museum=(fit='contain',view)=>pictured({element:{still:'museum',fit},action:view?{view}:{},until:1});
  const media=upscale=>({stills:{museum:{format:'jpg',width:1175,height:781,upscale}},clips:{}});
  const frame=layoutWith([0,0,1920,1080]),stage=layoutWith([96,172.8,1728,680.4]);
  assert.throws(()=>checkEnlargements(museum(),media(1),frame),/Still museum would be enlarged 1\.38×.*allowance is 1\b/);
  assert.equal(checkEnlargements(museum(),media(1.4),frame).get('first/one.picture'),'peak 1.38×; allowance 1.4×');
  assert.equal(checkEnlargements(museum(),media(1),stage).get('first/one.picture'),'peak 0.87×; allowance 1×');
  // The same slot measured at a 3840-pixel output is twice the box.
  assert.throws(()=>checkEnlargements(museum(),media(1.4),layoutWith([192,345.6,3456,1360.8])),/would be enlarged.*allowance is 1\.4/);
  assert.throws(()=>checkEnlargements(museum('contain',[{at:0,center:[.5,.5],zoom:1},{at:.8,center:[.5,.5],zoom:1.2}]),media(1.4),frame),
    /would be enlarged 1\.66×.*allowance is 1\.4/);
});

test('a moving view is checked between valid keys, not only at its endpoints',()=>{
  const film=pictured({element:{still:'image',fit:'contain'},action:{view:[
    {at:0,center:[.5,.5],zoom:1},{at:1.8,center:[.6,.5],zoom:2,ease:'linear'}]},
    pictureMedia:{stills:{image:{format:'png',width:120,height:80,upscale:30}},clips:{}}});
  assert.throws(()=>checkPictureViews(film,layoutWith([0,0,1920,1080])),/Picture view leaves the picture in shot first.*one\.picture, image/);
});

test('a zoom that exposes a plate at its ending key is refused',()=>{
  const film=pictured({element:{still:'image',fit:'contain'},action:{view:[
    {at:0,center:[.5,.5],zoom:1},{at:1,center:[.25,.75],zoom:2,ease:'linear'}]},
    pictureMedia:{stills:{image:{format:'png',width:120,height:80,upscale:30}},clips:{}}});
  assert.throws(()=>checkPictureViews(film,layoutWith([0,0,1920,1080])),/Picture view leaves the picture in shot first.*one\.picture, image/);
});

test('clip probe normalizes first PTS, refuses undefined instants, interlace, pixels and rotation',()=>{
  const source={streams:[{codec_name:'h264',width:160,height:120,field_order:'progressive',sample_aspect_ratio:'1:1',avg_frame_rate:'2/1',time_base:'1/10000'}],
    frames:[0,5000,10000].map(t=>({best_effort_timestamp:50000+t,best_effort_timestamp_time:String(5+t/10000),
      pkt_duration:5000,interlaced_frame:0}))};
  const good=inspectClipProbe(source,'sample');
  assert.deepEqual(good.timestamps,[0,.5,1]);assert.equal(good.end,1.5);
  const bad=(edit,pattern)=>{const data=structuredClone(source);edit(data);assert.throws(()=>inspectClipProbe(data,'sample'),pattern);};
  bad(d=>{delete d.frames[1].best_effort_timestamp;},/no usable frame timestamps/);
  bad(d=>{d.frames[2].best_effort_timestamp=55000;},/no usable frame timestamps/);
  bad(d=>{d.streams[0].time_base='N/A';},/no usable frame timestamps/);
  bad(d=>{d.frames[1].interlaced_frame=1;},/interlaced/);
  bad(d=>{d.streams[0].sample_aspect_ratio='4:3';},/non-square pixels/);
  bad(d=>{d.streams[0].tags={rotate:'90'};},/rotation/);
});

test('real 30 fps PTS ticks give every frame of a four-second span once, including frame 134',async t=>{
  const {dir,e}=await mediaFixture(t);
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=purple:s=160x120:r=30',
    '-t','5','-c:v','libx264','-pix_fmt','yuv420p',join(dir,'thirty.mp4')]);
  e.clips.movie.file='thirty.mp4';await loadPictures(e);
  const times=e.pictureMedia.clips.movie.timestamps,cadence=clipCadence(times,.5,4.5,30);
  assert.equal(times.length,150);
  assert.deepEqual([cadence.shown.length,cadence.shown[0],cadence.shown.at(-1),cadence.dropped,cadence.repeated],
    [120,15,134,0,0]);
});

test('sample-and-hold cadence counts dropped/repeated frames without including exclusive endpoint',()=>{
  const three=[0,1/3,2/3,1,4/3,5/3,2];
  assert.deepEqual(clipCadence(three,0,2,2),{shown:[0,1,3,4],dropped:2,repeated:0});
  assert.deepEqual(clipCadence([0,1,2],0,2,2),{shown:[0,0,1,1],dropped:0,repeated:2});
  assert.deepEqual(clipCadence(Array.from({length:31},(_,i)=>i/30),0,1,30).shown.at(-1),29);
  // A cue beginning at film .1 s in a 2 fps output is sampled first at .5 s,
  // not at its authored onset. The clip instant is consequently .4 s.
  assert.deepEqual(clipCadence([0,.2,.4,.6,.8],0,.8,2,.4),
    {shown:[2],dropped:3,repeated:0});
});

test('a clip must cover the cue and the outgoing join\'s continuation, even if it leaves',()=>{
  const clip=({join,leave,inPoint=0}={})=>pictured({element:{clip:'movie',inPoint},until:2,join,action:leave?{leave}:{},
    pictureMedia:{stills:{},clips:{movie:{format:'mp4',width:120,height:80,upscale:20,end:2,timestamps:[0,1/3,2/3,1,4/3,5/3]}}}});
  checkFilm(clip()); // no continuation and an exact 2 s clip
  for(const kind of ['fade','dissolve'])for(const leaving of [false,true])
    assert.throws(()=>checkFilm(clip({join:{kind,duration:1},leave:leaving?{kind:'fade',duration:.5}:undefined})),
      /chapter one, shot first.*clip movie ends at 2\.00 s, before the/);
  assert.throws(()=>checkFilm(clip({inPoint:1})),/clip movie ends at 2\.00 s, before the 3\.00 s/);
});

test('fractional picture boundaries and outgoing continuation preserve a still or advance a clip',()=>{
  const still=leave=>pictured({element:{still:'image'},at:.1,until:2,join:{kind:'dissolve',duration:.5},
    action:{view:[{at:.1,center:[.5,.5],zoom:1},{at:1.5,center:[.5,.5],zoom:2}],...(leave?{leave}:{})},
    pictureMedia:{stills:{image:{format:'png',width:1920,height:1080,upscale:20}},clips:{}}});
  assert.equal(pictureIn(frameAt(still(),.1)).media,'still');assert.equal(pictureIn(frameAt(still(),.1)).shown,true);
  assert.equal(pictureIn(frameAt(still(),2.1).transition.outgoing).view.zoom,2);
  assert.equal(pictureIn(frameAt(still({kind:'fade',duration:.5}),2.1).transition.outgoing).opacity,0);
  const clip=pictured({element:{clip:'movie',inPoint:0},at:.1,until:2,join:{kind:'dissolve',duration:.5},
    pictureMedia:{stills:{},clips:{movie:{format:'mp4',width:1920,height:1080,upscale:20,timestamps:Array.from({length:12},(_,i)=>i*.25)}}}});
  assert.equal(pictureIn(frameAt(clip,2.1).transition.outgoing).frame,8);
  assert.equal(pictureIn(frameAt(clip,1.999)).media,'clip');assert.equal(pictureIn(frameAt(clip,1.999)).shown,true);
});

test('extraction uses only source frames whose presentation instants precede the exclusive cue end',async t=>{
  const {dir,e}=await mediaFixture(t);
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=purple:s=120x80:r=3',
    '-t','3','-c:v','libx264','-pix_fmt','yuv420p',join(dir,'long.mp4')]);
  e.clips.movie.file='long.mp4';
  await loadPictures(e);
  const film=pictured({element:{clip:'movie',inPoint:1},until:1,pictureMedia:e.pictureMedia,paths:e.paths});
  await extractClips(film,clipUses(film));
  assert.deepEqual(e.pictureMedia.clips.movie.extraction.frames,[3,4,5]);
});
