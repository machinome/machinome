// Layer 5 (serial; Chromium, the viewer double of the take): movie documents
// in a throwaway project, loaded as the command line loads them, posed on the
// stage in the test's own sets `sheet` and `sheet-split` (SHEET below), whose
// boxes the pixel assertions are computed from. Every chapter here is one
// shot of the same id, and its element keys are `<chapter id>.<element>`.
import {slowTest as test,artefact} from '../support/memo.mjs';
import assert from 'node:assert/strict';
import {writeFile,readFile,readdir,stat,copyFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {preview,render,browserSession} from '../support/stage.mjs';
import {movieProject,writeViewer} from '../movie-project.mjs';
import {movieDocument} from '../inline-movie.mjs';
import {pcmWav,speechCacheEntry,spokenChapters} from '../../src/speech.mjs';
import {frameAt} from '../../src/timeline.mjs';
import {decodePng,hexColor} from '../../src/pixels.mjs';
import {fileHash} from '../../src/util.mjs';

const stateAt=(film,t,key)=>frameAt(film,t).elements[key];
// The element state drawn as absent.
const absent=state=>state.kind==='view'?state:{...state,shown:false,opacity:0};
// The id of the first action of cue i of a shot, as a mark is named.
const mark=i=>`cues[${i}].actions[0]`;

// The test's sets: `sheet` (the model's stage; a plate over it and a picture
// over the whole frame; three text bands) and `sheet-split` (a source panel
// at the left, the model at the right; the text bands), each under a
// masthead of two words drawn in Chrome, on a compositing layer of its own
// so that its text is antialiased the same over a picture as over none (on
// the page's own layer it was not). The stage is 90% of the frame wide
// and 63% high from 16% down; the right box 42% by 65% from 56%, 20%. The
// module's import of its stylesheet is spelled so that the memo's scan of
// this file's imports (test/support/reach.mjs) does not take it for one.
const SHEET_SLOTS=['stage','plate','full','top','lower','middle'],SPLIT_SLOTS=['left','right','top','lower','middle'];
const SHEET={'sheet.jsx':`import {Chrome,Slot,defineSet} from 'videomaker/stage';
import ${JSON.stringify('./sheet.css')};
function Masthead({props}){
  return <Chrome><div className="sheet-brand">{props.brand}</div><div className="sheet-series">{props.series}</div></Chrome>;
}
const text=()=>['top','lower','middle'].map(name=><Slot key={name} name={name} className={'sheet-text sheet-'+name}/>);
function Sheet({props}){
  return <><Slot name="stage" className="sheet-model"/><Slot name="plate" className="sheet-picture sheet-plate"/>
    <Slot name="full" className="sheet-picture sheet-full"/>{text()}<Masthead props={props}/></>;
}
function SheetSplit({props}){
  return <><Slot name="left" className="sheet-code"/><Slot name="right" className="sheet-model sheet-right"/>{text()}<Masthead props={props}/></>;
}
defineSet({kind: 'sheet', slots: ${JSON.stringify(SHEET_SLOTS)}, component: Sheet});
defineSet({kind: 'sheet-split', slots: ${JSON.stringify(SPLIT_SLOTS)}, component: SheetSplit});
`,'sheet.css':`.sheet-model{left:5%;top:16%;width:90%;height:63%;z-index:0}
.sheet-right{left:56%;top:20%;width:42%;height:65%}
.sheet-code{left:5%;top:25%;width:49%;height:57%;z-index:0}
.sheet-picture{z-index:1}
.sheet-plate{left:5%;top:16%;width:90%;height:63%}
.sheet-full{inset:0}
.sheet-text{left:6%;right:6%;z-index:2}
.sheet-top{top:9%;--vm-title-size:1.8vw}
.sheet-lower{bottom:16%;--vm-title-size:1.2vw}
.sheet-middle{top:30%;--vm-title-size:4.1vw}
.sheet-brand,.sheet-series{will-change:transform}
.sheet-brand{position:absolute;top:4%;left:6%;font-size:1.05vw;letter-spacing:.16em;color:var(--vm-accent,#237c86);font-weight:700}
.sheet-series{position:absolute;top:4%;right:6%;font-size:.85vw;letter-spacing:.1em;
  color:var(--vm-muted,color-mix(in srgb,var(--vm-foreground,#222222) 68%,var(--vm-background,#faf7ef)))}
`};
const STAGE={modules:['sheet.jsx'],elements:{},sets:{
  sheet:{module:'sheet.jsx',slots:SHEET_SLOTS,props:{brand:'VIDEOMAKER',series:'TEST SERIES'}},
  'sheet-split':{module:'sheet.jsx',slots:SPLIT_SLOTS,props:{brand:'VIDEOMAKER',series:'TEST SERIES'}}}};
const STYLE={background:'#f5f1e8',foreground:'#222222',accent:'#bf531f',fontFamily:'DejaVu Sans',safeInsetFraction:.08};

// One chapter of one shot, both `id`, `until` seconds long over the model's
// `from` onwards, its view `view` at camera a in the set's model box;
// `elements`, `places`, `cues` and `shot` add to it, other fields to the chapter.
function chapter(id,{until=2,from=0,model={from,to:from+until},set='sheet',elements={},places={},cues=[],shot={},...fields}={}){
  return {id,narration:'Look.',...fields,elements:{view:{kind:'view',camera:'a'},...elements},
    shots:[{id,until,set,places:{[set==='sheet'?'stage':'right']:'view',...places},model,cues,...shot}]};
}
// A movie of the pawl model, 640 by 360 at 2 fps, over a take of `seconds`
// (2 by default), whose one chapter is `pawls` unless others are given.
function pawlMovie({seconds=2,output={},chapters=[chapter('pawls')],...fields}={}){
  return movieDocument({seconds,title:'Test',output:{width:640,height:360,fps:2,...output},style:{...STYLE},
    cameras:{a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37}},layers:{pawl:[['Feed','Pawl']]},
    release:{descriptionTemplate:'description.md'},stage:structuredClone(STAGE),chapters,...fields});
}
// A throwaway project holding the sets and `files`, and viewer doubles of a
// document's take written into it by name.
async function sheetProject(t,files={}){
  const project=await movieProject(t,{files:{...SHEET,...files}});
  const viewer=(doc,name,options={})=>writeViewer(project,doc,{file:join(project.dir,name),...options});
  return {project,dir:project.dir,viewer};
}
// Installs the narration take of chapter i, one second of silence with
// `alignment`, where the speech command caches it.
async function installSpeech(project,doc,i,alignment){
  const pending=await project.pending(doc),entry=speechCacheEntry(pending,spokenChapters(pending),i);
  await mkdir(join(pending.paths.build,'audio'),{recursive:true});
  await writeFile(entry.file,pcmWav(Buffer.alloc(24000*2),24000));
  await writeFile(entry.meta,JSON.stringify({sha256:await fileHash(entry.file),alignment}));
}
// The colour of the band the viewer double paints along the bottom of its
// canvas for a bank (test/viewer-double.mjs, paint).
function bandColor(bank){
  let h=7;for(const c of JSON.stringify(bank))h=(h*31+c.charCodeAt(0))%16777213;
  return [h>>16&255,h>>8&255,h&255];
}

test('short mixed-layout film renders with a same-basename sidecar, not embedded subtitles',async t=>{
  const {project,dir,viewer}=await sheetProject(t,{'machine.py':'x = 1\n'});
  const doc=pawlMovie({sourceCode:{test:{file:'machine.py',lines:[1,1]}},chapters:[
    chapter('code',{until:1,set:'sheet-split',narration:'Separate subtitles.',elements:{code:{kind:'source',source:'test'}},
      places:{left:'code'},cues:[{at:0,actions:[{element:'code',action:'type',throughLine:1,over:.5}]}]}),
    chapter('whole',{until:1,from:1,narration:'Separate subtitles.'})]});
  const e=await project.film(doc),given=await viewer(doc,'viewer.js');
  const mix=join(dir,'voice.wav');await writeFile(mix,pcmWav(Buffer.alloc(24000*2*2),24000));
  const p=await preview(e,{viewer:given,width:640});assert.equal(p.pixelReplay,true);assert.equal(p.samples.length,7);
  const captions=[{text:'Separate subtitles.',start:.2,end:.8}];
  const output=await render(e,{viewer:given,audio:{mix,records:[],captions}});
  assert.equal(output,join(dir,'_build/rehearsal.mp4'));
  assert.match(await readFile(join(dir,'_build/rehearsal.srt'),'utf8'),/00:00:00,200 --> 00:00:00,800\nSeparate subtitles\./);
  const report=JSON.parse(await readFile(join(dir,'_build/rehearsal-manifest.json'),'utf8'));
  assert.deepEqual(report.probe.streams.map(s=>s.codec_type).sort(),['audio','video']);
  assert.equal(report.count,4);assert.equal(report.subtitles.burnedIn,false);
  assert.ok((await readFile(join(dir,'_build/thumbnail.png'))).length>0);
});

async function pixel(file,x,y){
  const bytes=execFileSync('ffmpeg',['-v','error','-i',file,'-f','rawvideo','-pix_fmt','rgb24','pipe:1']);
  const width=Number(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=width','-of','csv=p=0',file],{encoding:'utf8'}).trim());
  const i=(Math.round(y)*width+Math.round(x))*3;return [bytes[i],bytes[i+1],bytes[i+2]];
}

test('text animation preview proves measured/even words, title fade and source emphasis on a moving model',async t=>{
  const {project,viewer}=await sheetProject(t,{'machine.py':'"<&"; wheel\n'}),speech='One Two Three wheel';
  const alignment={characters:Array.from(speech),character_start_times_seconds:Array.from(speech,(_,i)=>i*.05),
    character_end_times_seconds:Array.from(speech,(_,i)=>(i+1)*.05)};
  const doc=pawlMovie({output:{fps:30},audio:{provider:'elevenlabs',model:'eleven_v3',voice:'test',replacements:{},outputFormat:'pcm_24000'},
    sourceCode:{test:{file:'machine.py',lines:[1,1]}},chapters:[chapter('pawls',{set:'sheet-split',narration:speech,speechOffset:.2,
      elements:{code:{kind:'source',source:'test'},spoken:{kind:'title',text:'One Two Three'},even:{kind:'title',text:'A B C'},
        heading:{kind:'title',text:'Moving model',subtitle:'Still visible'}},
      places:{left:'code',top:'spoken',lower:'even',middle:'heading'},
      cues:[{at:0,actions:[{element:'code',action:'type',throughLine:1,over:.1}]},
        {at:0,until:1.8,actions:[{element:'spoken',action:'show',reveal:{timing:'spoken'}}]},
        {at:0,until:1.8,actions:[{element:'even',action:'show',reveal:{timing:'even',duration:1.2}}]},
        {at:0,until:1.8,actions:[{element:'heading',action:'show',enter:{kind:'fade',duration:.4},leave:{kind:'fade',duration:.4}}]},
        {at:{spoken:'wheel'},actions:[{element:'code',action:'emphasize',line:1,hold:.2,words:[{spoken:'wheel',token:'wheel'}]}]}]})]});
  await assert.rejects(project.film(doc),/Chapter pawls has spoken anchors and no cached narration take; run the speech command first/);
  await installSpeech(project,doc,0,alignment);
  const e=await project.film(doc),moving=await viewer(doc,'moving.js');
  const report=await preview(e,{viewer:moving,width:640});
  assert.equal(report.pixelReplay,true);
  assert.equal(report.revealChecks.length,2);
  assert.deepEqual(report.revealChecks[0].samples.map(s=>s.shown),[1,2,3]);
  assert.equal(report.fadeChecks.length,5);
  assert.ok(report.emphasisChecks[0].samples.some(s=>s.phase==='word-0'&&s.words[0]==='wheel'));
  assert.equal(report.samples.filter(s=>s.reveal!==undefined||s.title!==undefined||s.emphasis!==undefined).length,14);
  // The check reads the words the stage shows, not the count it was asked for.
  await assert.rejects(browserSession(e,moving,640,[],async({page,pose})=>{
    await page.addStyleTag({content:'.vm-reveal-word{visibility:hidden !important}'});
    await pose(.4);
  }),/Overlay word count differs from timeline: pawls\.spoken in pawls at 0\.40 s/);
  const overflow=structuredClone(doc);
  overflow.chapters[0].elements.heading.text=Array(30).fill('TOO TALL').join('\n');
  const tall=await project.film(overflow);
  await assert.rejects(browserSession(tall,moving,640,[],async({pose})=>{await pose(.5);}),/Title leaves the frame/);
});

test('a still and clip reach real browser pixels at their authored geometry and timestamps',async t=>{
  // The still, the clip frames and the two lossless encodes are an input
  // product, memoized; the test works on its own copy.
  const media=await artefact('render-picture-media',{},async out=>{
    execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','nullsrc=s=256x256',
      '-vf','geq=r=X:g=Y:b=0','-frames:v','1',join(out,'ramp.png')]);
    await mkdir(join(out,'clip-frames'));
    for(let n=0;n<9;n++){
      const c=(16*n).toString(16).padStart(2,'0');
      execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i',`color=c=0x${c}${c}${c}:s=160x120`,
        '-frames:v','1',join(out,'clip-frames',`frame${String(n).padStart(3,'0')}.png`)]);
    }
    const pictures=join(out,'clip-frames','frame%03d.png');
    execFileSync('ffmpeg',['-y','-v','error','-framerate','3','-i',pictures,'-f','lavfi','-i','sine=frequency=440:duration=3',
      '-shortest','-c:v','libx264','-qp','0','-pix_fmt','yuv444p','-c:a','aac',join(out,'clip.mp4')]);
    execFileSync('ffmpeg',['-y','-v','error','-framerate','3','-i',pictures,'-c:v','libvpx-vp9','-lossless','1',join(out,'clip.webm')]);
  });
  const files={'description.md':'Credits: {{pictureCredits}}'};
  for(const name of ['ramp.png','clip.mp4','clip.webm'])files[name]=await readFile(join(media,name));
  const {project,dir,viewer}=await sheetProject(t,files);
  // The still over the whole frame for the first second, its view zooming;
  // the clip on the plate over the model for the second, faded in; a title
  // in the top band above both.
  const source=pawlMovie({output:{fps:4},
    stills:{ramp:{file:'ramp.png',credit:'Test gradient',rights:'Own work',upscale:3}},
    clips:{clip:{file:'clip.mp4',credit:null,rights:null,upscale:3}},
    chapters:[chapter('pawls',{narration:'Pictures.',
      elements:{ramp:{kind:'picture',still:'ramp',fit:'contain'},reel:{kind:'picture',clip:'clip',inPoint:1},
        above:{kind:'title',text:'Above picture'}},
      places:{full:'ramp',plate:'reel',top:'above'},
      cues:[{at:0,until:1,actions:[{element:'ramp',action:'show',
        view:[{at:0,center:[.5,.5],zoom:1},{at:.8,center:[.5,.6],zoom:2,ease:'linear'}]}]},
      {at:1,until:2,actions:[{element:'reel',action:'show',enter:{kind:'fade',duration:.5}}]},
      {at:0,until:2,actions:[{element:'above',action:'show'}]}]})]});
  const cueOf=(doc,element)=>doc.chapters[0].shots[0].cues.find(c=>c.actions[0].element===element);
  const e=await project.film(source);
  const p=await preview(e,{viewer:await viewer(source,'pictures.js'),width:640});
  assert.equal(p.pictureChecks.length,2);
  assert.ok(p.pictureChecks.every(c=>c.replay));
  const first=p.pictureChecks[0].samples[0],ramp=decodePng(await readFile(first.file));
  const i=(Math.round(180)*ramp.width+Math.round(320))*3;
  assert.ok(Math.abs(ramp.rgb[i]-128)<=1&&Math.abs(ramp.rgb[i+1]-128)<=1);
  assert.equal(p.pictureChecks[1].samples[0].frame,e.pictureMedia.clips.clip.timestamps.findIndex(t=>t>=1));
  assert.ok(p.pictureChecks[1].replayOpacity>.01);
  assert.deepEqual(p.pictureChecks[1].samples.map(s=>s.frame),[3,3,4,5]);
  for(const sample of p.pictureChecks[1].samples.filter(s=>s.time>=1.5)){
    const screen=decodePng(await readFile(sample.file));
    const clipFrame=decodePng(await readFile(join(e.pictureMedia.clips.clip.extraction.dir,
      `${String(sample.frame).padStart(6,'0')}.png`)));
    const screenAt=(180*screen.width+320)*3,sourceAt=(60*clipFrame.width+80)*3;
    for(let k=0;k<3;k++)assert.ok(Math.abs(screen.rgb[screenAt+k]-clipFrame.rgb[sourceAt+k])<=1);
  }
  const key=e.pictureMedia.clips.clip.extraction.key,indexPath=join(e.pictureMedia.clips.clip.extraction.dir,'index.json');
  const written=(await stat(indexPath)).mtimeMs;
  const extractedPng=join(e.pictureMedia.clips.clip.extraction.dir,'000005.png');
  const decodedWritten=(await stat(extractedPng)).mtimeMs;
  const priorPicture=await readFile(p.pictureChecks[1].samples.at(-1).file);
  const originalFull=decodePng(await readFile(p.pictureChecks[1].samples.find(s=>s.time>=1.5).file));
  const originalFullColor=[0,1,2].map(k=>originalFull.rgb[(180*originalFull.width+320)*3+k]);
  const repeated=await preview(e,{viewer:await viewer(source,'pictures-reuse.js'),width:640});
  assert.equal(e.pictureMedia.clips.clip.extraction.key,key);
  assert.equal((await stat(indexPath)).mtimeMs,written);
  assert.equal((await stat(extractedPng)).mtimeMs,decodedWritten);
  assert.ok(priorPicture.equals(await readFile(repeated.pictureChecks[1].samples.at(-1).file)));
  const still='pawls.ramp',top='pawls.above';
  await browserSession(e,await viewer(source,'picture-pixels.js'),640,[],async({page,pose})=>{
    const at=async t=>{await pose(t);return decodePng(await page.screenshot());};
    const rgb=(picture,x,y)=>[0,1,2].map(k=>picture.rgb[(y*picture.width+x)*3+k]);
    const start=await at(0),middle=await at(.4),end=await at(.8);
    assert.deepEqual(rgb(start,10,180),[245,241,232]);
    assert.ok(Math.abs(rgb(start,320,180)[0]-128)<=1);
    assert.ok(Math.abs(rgb(start,360,180)[0]-(128+40/(360/256)))<=1);
    assert.ok(Math.abs(rgb(end,320,180)[1]-153)<=1);
    assert.ok(Math.abs(rgb(end,360,180)[0]-(128+40/(720/256)))<=1);
    assert.ok(Math.abs(rgb(middle,320,252)[1]-179)<=1);
    // The masthead (the set's chrome: its two words) stays above the
    // full-frame picture, unchanged by it.
    const startPose=await pose(0),withStartPicture=decodePng(await page.screenshot());
    assert.equal(startPose.observed.chrome.length,2,'the brand and the series');
    await pose(0,{elements:{[still]:absent(stateAt(e,0,still))}});const withoutStartPicture=decodePng(await page.screenshot());
    let unchangedMastheadPixels=0;
    for(const box of startPose.observed.chrome){
      for(let y=Math.floor(box.y);y<Math.ceil(box.y+box.height);y++)
        for(let x=Math.floor(box.x);x<Math.ceil(box.x+box.width);x++){
          const i=(y*withStartPicture.width+x)*3;
          for(let k=0;k<3;k++)assert.equal(withStartPicture.rgb[i+k],withoutStartPicture.rgb[i+k],`masthead at ${x},${y}`);
          unchangedMastheadPixels++;
        }
    }
    assert.ok(unchangedMastheadPixels>100);
    await pose(.4);const withPicture=decodePng(await page.screenshot());
    await pose(.4,{elements:{[still]:absent(stateAt(e,.4,still))}});const withoutPicture=decodePng(await page.screenshot());
    assert.ok(!withPicture.rgb.equals(withoutPicture.rgb),'the picture changes non-chrome pixels');
    await pose(.4,{elements:{[top]:absent(stateAt(e,.4,top))}});const withoutText=decodePng(await page.screenshot());
    await pose(.4);const withText=decodePng(await page.screenshot());
    const box=await page.locator('.vm-slot[data-slot="top"]').boundingBox();let textPixels=0;
    for(let y=Math.floor(box.y);y<Math.ceil(box.y+box.height);y++)
      for(let x=Math.floor(box.x);x<Math.ceil(box.x+box.width);x++){
        const i=(y*withText.width+x)*3;
        if([0,1,2].some(k=>withText.rgb[i+k]!==withoutText.rgb[i+k]))textPixels++;
      }
    assert.ok(textPixels>50,'the top title reaches pixels above the full-frame picture');
  });
  const low=structuredClone(source);low.output.fps=2;delete cueOf(low,'reel').actions[0].enter;
  const lowFilm=await project.film(low);
  const lowReport=await preview(lowFilm,{viewer:await viewer(low,'pictures-3-into-2.js'),width:640});
  assert.deepEqual(lowReport.pictureChecks[1].samples.map(s=>s.frame),[3,4]);
  for(const sample of lowReport.pictureChecks[1].samples){
    const screen=decodePng(await readFile(sample.file));
    const clipFrame=decodePng(await readFile(join(lowFilm.pictureMedia.clips.clip.extraction.dir,
      `${String(sample.frame).padStart(6,'0')}.png`)));
    const screenAt=(180*screen.width+320)*3,sourceAt=(60*clipFrame.width+80)*3;
    for(let k=0;k<3;k++)assert.ok(Math.abs(screen.rgb[screenAt+k]-clipFrame.rgb[sourceAt+k])<=1);
  }
  const cutSource=structuredClone(source),cutCue=cueOf(cutSource,'ramp');cutCue.until=.75;
  cutCue.actions[0].view=[{at:0,center:[.5,.5],zoom:1}];
  const cut=await project.film(cutSource);
  await browserSession(cut,await viewer(cutSource,'picture-cut.js'),640,[],async({page,pose})=>{
    const forced=stateAt(cut,.74,still);
    await pose(.75,{elements:{[still]:forced}});const full=await page.screenshot();
    await pose(.75);const gone=await page.screenshot();
    await pose(.75,{elements:{[still]:absent(forced)}});const plain=await page.screenshot();
    assert.ok(!full.equals(gone),'the picture is nonvacuous immediately before its exclusive end');
    assert.ok(gone.equals(plain),'at the cue\'s until the continuing model is exactly the plain frame');
  });
  const webmSource=structuredClone(source);webmSource.clips.clip.file='clip.webm';
  const webm=await project.film(webmSource);
  const alternate=await preview(webm,{viewer:await viewer(webmSource,'pictures-webm.js'),width:640});
  assert.deepEqual(alternate.pictureChecks[1].samples.map(s=>s.frame),[3,3,4,5]);
  const colours=[];
  for(const sample of alternate.pictureChecks[1].samples.filter(s=>s.time>=1.5)){
    const screen=decodePng(await readFile(sample.file));
    const clipFrame=decodePng(await readFile(join(webm.pictureMedia.clips.clip.extraction.dir,
      `${String(sample.frame).padStart(6,'0')}.png`)));
    const screenAt=(180*screen.width+320)*3,sourceAt=(60*clipFrame.width+80)*3;
    for(let k=0;k<3;k++)assert.ok(Math.abs(screen.rgb[screenAt+k]-clipFrame.rgb[sourceAt+k])<=1);
    colours.push(screen.rgb[screenAt]);
  }
  assert.ok(colours[1]>colours[0]);
  const narration=join(dir,'narration.wav');await writeFile(narration,pcmWav(Buffer.alloc(24000*2*2),24000));
  const out=await render(await project.film(source),{viewer:await viewer(source,'pictures.js'),width:640,fps:4,
    audio:{mix:narration,records:[],captions:[]},label:'pictures'});
  const record=JSON.parse(await readFile(join(dir,'_build','pictures-manifest.json'),'utf8'));
  assert.equal(record.releaseReady,false);
  assert.ok(record.pictureReleaseIssues.some(s=>/clip.*credit/.test(s)));
  assert.equal(record.pictures.stills.ramp.sha256,e.pictureMedia.stills.ramp.sha256);
  assert.equal(record.pictures.stills.ramp.committed,true);
  assert.equal(record.pictures.clips.clip.audio,'not played');
  assert.equal(record.pictures.clips.clip.extraction.key,e.pictureMedia.clips.clip.extraction.key);
  assert.ok(record.pictures.clips.clip.extraction.ffmpegVersion.startsWith('ffmpeg version'));
  assert.match(await readFile(join(dir,'_build','description.md'),'utf8'),/ramp: Test gradient/);
  const streams=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',out],{encoding:'utf8'})).streams;
  assert.deepEqual(streams.map(s=>s.codec_type),['video','audio']);
  const clipStreams=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',join(dir,'clip.mp4')],{encoding:'utf8'})).streams;
  assert.deepEqual(clipStreams.map(s=>s.codec_type),['video','audio']);
  // A still and a clip of one name are credited separately.
  const collisionSource=structuredClone(source);
  collisionSource.clips={ramp:{...collisionSource.clips.clip,credit:'Distinct clip credit'}};collisionSource.chapters[0].elements.reel.clip='ramp';
  await render(await project.film(collisionSource),{viewer:await viewer(collisionSource,'pictures-collision.js'),width:640,fps:4,
    audio:null,label:'collision'});
  assert.match(await readFile(join(dir,'_build','description.md'),'utf8'),/ramp: Test gradient\nramp: Distinct clip credit/);
  // A clip with unresolved rights, not committed, and a template without the credits placeholder.
  await copyFile(join(dir,'clip.mp4'),join(dir,'uncommitted.mp4'));
  const unreadySource=structuredClone(collisionSource);
  unreadySource.clips.ramp={...unreadySource.clips.ramp,file:'uncommitted.mp4',rights:null};
  await writeFile(join(dir,'description.md'),'No picture-credit placeholder.');
  await render(await project.film(unreadySource),{viewer:await viewer(unreadySource,'pictures-unready.js'),width:640,fps:4,
    audio:null,label:'unready'});
  const unreadyReport=JSON.parse(await readFile(join(dir,'_build','unready-manifest.json'),'utf8'));
  assert.ok(unreadyReport.pictureReleaseIssues.some(s=>/unresolved rights/.test(s)));
  assert.ok(unreadyReport.pictureReleaseIssues.some(s=>/not committed/.test(s)));
  assert.ok(unreadyReport.pictureReleaseIssues.some(s=>/lacks \{\{pictureCredits\}\}/.test(s)));
  // The render width rechecks the enlargement, on the first frame that draws the still.
  await assert.rejects(render(e,{viewer:await viewer(source,'pictures-wide.js'),width:3840,fps:4,audio:null}),
    /Still ramp would be enlarged/);
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=blue:s=160x120:r=3',
    '-t','3','-c:v','libx264','-pix_fmt','yuv420p',join(dir,'clip.mp4')]);
  const blue=await project.film(source);
  const replaced=await preview(blue,{viewer:await viewer(source,'pictures-replaced.js'),width:640});
  assert.notEqual(blue.pictureMedia.clips.clip.extraction.key,key);
  const replacement=replaced.pictureChecks[1].samples.find(s=>s.time>=1.5);
  const changed=decodePng(await readFile(replacement.file));
  const color=[0,1,2].map(k=>changed.rgb[(180*changed.width+320)*3+k]);
  assert.notDeepEqual(color,originalFullColor);
  assert.ok(color[2]>color[0],'replacement frame is blue, unlike the original luma frame');
  const changedSource=decodePng(await readFile(join(blue.pictureMedia.clips.clip.extraction.dir,
    `${String(replacement.frame).padStart(6,'0')}.png`)));
  for(let k=0;k<3;k++)assert.ok(Math.abs(color[k]-changedSource.rgb[(60*changedSource.width+80)*3+k])<=1);
});

test('an arrow follows a moving part and a label sits above its part, reproducibly',async t=>{
  const {project,viewer}=await sheetProject(t);
  const arrow={element:'view',action:'arrow',part:['Feed','Pawl'],place:[.1,.47],text:'Pulls'};
  const doc=pawlMovie({chapters:[chapter('pawls',{cues:[{at:.5,until:2,actions:[arrow]},
    {at:0,until:2,actions:[{element:'view',action:'label',part:['Feed'],offset:[0,-.2],text:'Origin'}]}]})]});
  const e=await project.film(doc);
  const p=await preview(e,{viewer:await viewer(doc,'viewer.js'),width:640});
  assert.equal(p.pixelReplay,true);
  const arrowId=mark(0),labelId=mark(1);
  const arrows=p.samples.filter(s=>s.marks?.['pawls.view']?.some(m=>m.id===arrowId))
    .map(s=>({...s,arrow:s.marks['pawls.view'].find(m=>m.id===arrowId)}));
  assert.ok(arrows.length>=4,'preview samples the cue at its start, quarters and end');
  const [first,last]=[arrows[1],arrows.at(-2)];
  assert.notDeepEqual(first.arrow.anchor,last.arrow.anchor);
  for(const {arrow} of [first,last]){
    const {anchor,rect}=arrow;
    assert.ok(anchor.x>=rect.x&&anchor.x<=rect.x+rect.width&&anchor.y>=rect.y&&anchor.y<=rect.y+rect.height,'the tip lies on the part');
  }
  const {anchor,tail}=first.arrow,l=Math.hypot(anchor.x-tail.x,anchor.y-tail.y);
  const colour=await pixel(first.file,anchor.x-2*(anchor.x-tail.x)/l,anchor.y-2*(anchor.y-tail.y)/l);
  for(const [i,v] of [0xbf,0x53,0x1f].entries())assert.ok(Math.abs(colour[i]-v)<=24,`accent at the tip: ${colour}`);
  const label=p.samples[0].marks['pawls.view'].find(m=>m.id===labelId);
  assert.ok(label.text.y+label.text.height<label.anchor.y,'the label sits above its part');
  // The arrow alone, on a viewer whose parts leave the screen half way through the take.
  const alone=pawlMovie({chapters:[chapter('pawls',{cues:[{at:.5,until:2,actions:[arrow]}]})]});
  await assert.rejects(preview(await project.film(alone,{at:'alone'}),{viewer:await viewer(alone,'vanishing.js',{vanishAfter:.5}),width:640}),
    /not on screen: pawls pawls\.view cues\[0\]\.actions\[0\] 'Pulls'/);
});

test('a highlight is applied and restored by requested state, and preview proves both in pixels',async t=>{
  const {project,viewer}=await sheetProject(t);
  const lit=pawlMovie({chapters:[chapter('pawls',{cues:[{at:.5,until:1.5,actions:[{element:'view',action:'highlight',parts:['pawl'],others:'ghost'}]}]})]});
  const e=await project.film(lit);
  const good=await viewer(lit,'viewer.js');
  const p=await preview(e,{viewer:good,width:640});
  assert.equal(p.pixelReplay,true);
  assert.deepEqual(p.highlightChecks.map(c=>[c.shotId,c.cue,c.changed,c.restored,c.reapplied]),[['pawls',mark(0),true,true,true]]);
  // The proof's two captures, kept with their difference and indexed under
  // the part the highlight lights (wart 2 of Addition): the reviewer sees
  // where it landed without choosing a still.
  // The highlight ghosts the rest, so where its part is comes from the same
  // instant lit with the rest kept, `partsLit`, against the unlit capture.
  const base='highlights/pawls-cue0-action0-pawl';
  const images={lit:`${base}-lit.png`,unlit:`${base}-unlit.png`,partsLit:`${base}-parts-lit.png`,difference:`${base}-difference.png`};
  const [check]=p.highlightChecks;
  assert.deepEqual([check.parts,check.paths,check.images],[['pawl'],[['Feed','Pawl']],images]);
  assert.deepEqual(Object.keys(p.highlights),['pawl'],'indexed under the layer the author named');
  assert.deepEqual(p.highlights.pawl,[{shotId:'pawls',cue:check.cue,element:'pawls.view',time:1,paths:[['Feed','Pawl']],
    ...images,changedPixels:check.changedPixels,changedBox:check.changedBox}]);
  const dir=join(e.paths.build,'preview'),png=async name=>decodePng(await readFile(join(dir,name)));
  const litParts=await png(images.partsLit),unlit=await png(images.unlit),difference=await png(images.difference);
  assert.ok(!(await png(images.lit)).rgb.equals(unlit.rgb),'the film\'s lit frame differs from the unlit one');
  assert.deepEqual([litParts.width,litParts.height,unlit.width,difference.height],[640,360,640,360]);
  let changed=0,red=0,box=[Infinity,Infinity,-1,-1];
  for(let i=0;i<640*360;i++){
    const differs=[0,1,2].some(k=>litParts.rgb[i*3+k]!==unlit.rgb[i*3+k]);
    const marked=difference.rgb[i*3]===255&&difference.rgb[i*3+1]===0&&difference.rgb[i*3+2]===0;
    if(differs){changed++;const x=i%640,y=Math.floor(i/640);box=[Math.min(box[0],x),Math.min(box[1],y),Math.max(box[2],x),Math.max(box[3],y)];}
    if(marked)red++;
    assert.equal(marked,differs,`pixel ${i%640},${Math.floor(i/640)}: red exactly where the captures differ`);
  }
  assert.ok(changed>0);assert.equal(red,changed);assert.equal(check.changedPixels,changed);
  assert.deepEqual(check.changedBox,[box[0],box[1],box[2]-box[0]+1,box[3]-box[1]+1]);
  assert.deepEqual((await readdir(join(dir,'highlights'))).sort(),Object.values(images).map(f=>f.slice('highlights/'.length)).sort());
  // Only this preview's images: without the highlight, the directory is empty.
  await preview(await project.film(pawlMovie()),{viewer:good,width:640});
  assert.deepEqual(await readdir(join(dir,'highlights')),[]);
  // The double records the bank restored on every pose as ['restore', bank],
  // and a highlight's own restore as ['restore'].
  const calls=await browserSession(e,good,640,[],async({page,pose})=>{
    for(const time of [0,.6,1,1.6,.6,0])await pose(time);
    return {result:await page.evaluate(()=>window.viewerCalls.filter(c=>c[0]==='highlight'||(c[0]==='restore'&&c.length===1)))};
  });
  assert.deepEqual(calls.result.map(c=>c[0]),['highlight','restore','highlight','restore'],'one highlight and one restore per entry and exit');
  for(const call of calls.result.filter(c=>c[0]==='highlight'))
    assert.deepEqual(call.slice(1),[[['Feed','Pawl']],{color:'#bf531f',others:'ghost'}]);
  await assert.rejects(preview(e,{viewer:await viewer(lit,'broken.js',{brokenRestore:true}),width:640}),
    /Highlight did not restore exactly: pawls cues\[0\]\.actions\[0\]/);
  await assert.rejects(preview(e,{viewer:await viewer(lit,'inert.js',{inertHighlight:true}),width:640}),
    /Highlight did not reach the pixels: pawls cues\[0\]\.actions\[0\]/);
});

test('field of view and up reach the viewer and the picture proves the lens',async t=>{
  const {project,viewer}=await sheetProject(t);
  const cameras={a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37},tight:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:20},
    rolled:{position:[0,-10,0],target:[0,0,0],up:[1,0,1],fov:37}};
  // The view moves from a to `to` over the first 1.5 s.
  const lens=to=>pawlMovie({cameras,chapters:[chapter('pawls',{cues:[{at:0,actions:[{element:'view',action:'move',camera:to,until:1.5}]}]})]});
  const doc=lens('tight'),e=await project.film(doc);
  const good=await viewer(doc,'viewer.js');
  const p=await preview(e,{viewer:good,width:640});
  assert.equal(p.pixelReplay,true);
  assert.deepEqual(p.cameraChecks.map(c=>[c.shotId,c.time,c.fov]),[['pawls',0,37],['pawls',1.5,20]]);
  for(const c of p.cameraChecks)assert.ok(Math.abs(c.measured/c.expected-1)<=.02);
  const calls=await browserSession(e,good,640,[],async({page,pose})=>{
    await pose(.75);return {result:await page.evaluate(()=>window.viewerCalls.filter(c=>c[0]==='setView').at(-1)[1])};
  });
  assert.deepEqual(calls.result,{camera:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:28.5});
  const rolled=await project.film(lens('rolled'),{at:'rolled'});
  const r=await preview(rolled,{viewer:good,width:640});
  assert.ok(r.cameraChecks.length===2&&r.cameraChecks.every(c=>c.upAbove===true));
  await assert.rejects(preview(e,{viewer:await viewer(doc,'ignores.js',{ignoreFov:true}),width:640}),/Viewer did not adopt the requested field of view/);
});

test('eased camera moves and model time reach the viewer as frameAt poses them',async t=>{
  const {project,viewer}=await sheetProject(t);
  const cameras={a:{position:[0,-10,0],target:[0,0,0],up:[0,0,1],fov:37},b:{position:[4,-10,2],target:[0,0,0],up:[0,0,1],fov:37}};
  const doc=pawlMovie({cameras,chapters:[chapter('pawls',{model:{keys:[{at:0,seconds:0},{at:.5,seconds:0},{at:2,seconds:2,ease:'in'}]},
    cues:[{at:0,actions:[{element:'view',action:'move',camera:'b',until:1.5,ease:'out'}]}]})]});
  const e=await project.film(doc),good=await viewer(doc,'viewer.js');
  const p=await preview(e,{viewer:good,width:640});
  assert.equal(p.pixelReplay,true);
  const instants=[.25,.75,1.25,1.5,1.75];
  const calls=await browserSession(e,good,640,[],async({page,pose})=>{
    await page.evaluate(()=>{window.viewerCalls.length=0;});
    for(const time of instants)await pose(time);
    return {result:await page.evaluate(()=>window.viewerCalls)};
  });
  const views=calls.result.filter(c=>c[0]==='setView').map(c=>c[1]),banks=calls.result.filter(c=>c[0]==='restore').map(c=>c[1]);
  assert.equal(views.length,instants.length);assert.equal(banks.length,instants.length);
  instants.forEach((time,i)=>{
    const f=stateAt(e,time,'pawls.view');
    assert.deepEqual(views[i],{camera:f.view.camera,target:f.view.target,up:f.up,fov:f.fov},`setView at ${time}`);
    assert.deepEqual(banks[i],f.bank,`the bank restored at ${time}`);
  });
  // Eased, not the default curves: out at half the move, in at half the segment.
  assert.deepEqual(views[1].camera,[3.5,-10,1.75]);
  assert.ok(Math.abs(banks[2].time-.25)<=1e-9,`the clock at 1.25 s: ${banks[2].time}`);
  assert.equal(banks[0].time,0,'the held pose before the eased segment');
});

// Shot joins. The viewer double paints the bank its view holds in a band
// along the bottom of its canvas, so the continued outgoing shot and the
// incoming one differ.
// Source and model chapters alternate, each joined to the next by another
// kind; the take jumps between chapters so every pair of pictures differs.
const joined=(i,id,{code=false,...shot}={})=>chapter(id,{from:3*i,set:code?'sheet-split':'sheet',shot,
  ...(code?{elements:{code:{kind:'source',source:'test'}},places:{left:'code'},
    cues:[{at:0,actions:[{element:'code',action:'type',throughLine:1,over:.5}]}]}:{})});
function joinedFilm(){
  return pawlMovie({seconds:20,output:{fps:4},sourceCode:{test:{file:'machine.py',lines:[1,1]}},chapters:[
    joined(0,'code0',{code:true,fadeIn:{duration:.5}}),
    joined(1,'model1',{transition:{kind:'dissolve',duration:1}}),
    joined(2,'code2',{code:true,transition:{kind:'wipe',duration:1,direction:'right'}}),
    joined(3,'model3',{transition:{kind:'slide',duration:1}}),
    joined(4,'code4',{code:true,transition:{kind:'fade',duration:1},fadeOut:{duration:.5,color:'#000000'}})]});
}

test('a dissolve from a continued clip into a fading title keeps film chrome unblended',async t=>{
  const {project,dir,viewer}=await sheetProject(t);
  execFileSync('ffmpeg',['-y','-v','error','-f','lavfi','-i','color=c=blue:s=160x120:r=4',
    '-t','3','-c:v','libx264','-pix_fmt','yuv420p',join(dir,'joined.mp4')]);
  const reel={kind:'picture',clip:'joined'},show={at:0,until:2,actions:[{element:'reel',action:'show'}]};
  const source=pawlMovie({seconds:20,output:{fps:4},clips:{joined:{file:'joined.mp4',credit:'Own',rights:'Own',upscale:2}},chapters:[
    chapter('pawls',{elements:{reel,outgoing:{kind:'title',text:'Outgoing clip'}},places:{plate:'reel',top:'outgoing'},
      cues:[show,{at:0,until:2,actions:[{element:'outgoing',action:'show'}]}]}),
    chapter('closing',{from:2,elements:{closing:{kind:'title',text:'CLOSING'}},places:{middle:'closing'},
      shot:{transition:{kind:'dissolve',duration:1}},
      cues:[{at:.2,until:2,actions:[{element:'closing',action:'show',enter:{kind:'fade',duration:.6}}]}]})]});
  const p=await preview(await project.film(source),{viewer:await viewer(source,'joined-picture.js'),width:640});
  assert.ok(p.transitionChecks[0].largestDifference<=2);
  const incoming=structuredClone(source),[out,into]=incoming.chapters;
  delete out.elements.reel;delete out.shots[0].places.plate;out.shots[0].cues.shift();
  into.elements.reel=reel;into.shots[0].places.plate='reel';into.shots[0].cues.push(show);
  const q=await preview(await project.film(incoming),{viewer:await viewer(incoming,'incoming-picture.js'),width:640});
  assert.ok(q.transitionChecks[0].largestDifference<=2);
});

test('shots joined by every kind pass preview with each transition proved in pixels, and render reproducibly',async t=>{
  const {project,dir,viewer}=await sheetProject(t,{'machine.py':'x = 1\n'});
  const doc=joinedFilm(),e=await project.film(doc);
  const colored=await viewer(doc,'colored.js');
  const p=await preview(e,{viewer:colored,width:640});
  assert.equal(p.pixelReplay,true);
  const checks=Object.fromEntries(p.transitionChecks.map(c=>[`${c.shotId}:${c.field}`,c]));
  assert.deepEqual(Object.keys(checks).sort(),['code0:fadeIn','code2:transition','code4:fadeOut','code4:transition','model1:transition','model3:transition']);
  const dissolve=checks['model1:transition'];
  assert.equal(dissolve.kind,'dissolve');assert.ok(dissolve.largestDifference<=2);assert.equal(dissolve.picturesDiffer,true);
  for(const key of ['code2:transition','model3:transition']){
    assert.equal(checks[key].largestDifference,0,key);assert.equal(checks[key].picturesDiffer,true,key);
  }
  for(const key of ['code0:fadeIn','code4:fadeOut','code4:transition']){
    assert.equal(checks[key].exactColor,true,key);assert.ok(checks[key].largestDifference<=2,key);
  }
  for(const c of p.transitionChecks){assert.equal(c.replay,true);assert.equal(c.stills.length,c.instants.length);assert.ok(c.instants.length>=2);}
  assert.deepEqual(checks['model1:transition'].instants,[2,2.25,2.5,2.75],'first frame, quarters, midpoint and last frame, once each');
  // The outgoing source chapter runs on into the dissolve: at its midpoint its
  // view is first posed on the take at 2 + 0.5 s, and the composed canvas
  // blends that bank's colour with the incoming picture.
  const middle=2.5,f=frameAt(e,middle),incoming=f.elements['model1.view'],outgoing=f.transition.outgoing.elements['code0.view'];
  assert.equal(outgoing.bank.time,2.5);
  const seen=await browserSession(e,colored,640,[],async({page,pose})=>{
    await page.evaluate(()=>{window.viewerCalls.length=0;});
    await pose(middle);
    const file=join(dir,'middle.png');await page.screenshot({path:file});
    const banks=await page.evaluate(()=>window.viewerCalls.filter(c=>c[0]==='restore').map(c=>c[1]));
    await pose(middle,{transition:null});const plain=join(dir,'incoming.png');await page.screenshot({path:plain});
    return {result:{banks,file,plain}};
  });
  assert.deepEqual(seen.result.banks,[outgoing.bank,incoming.bank]);
  // A point of the band of the outgoing view, at the right of sheet-split.
  const x=640*.78,y=360*(.20+.65*.95);
  const [pa,pb]=[bandColor(outgoing.bank),await pixel(seen.result.plain,x,y)],w=f.transition.progress;
  const got=await pixel(seen.result.file,x,y);
  for(let i=0;i<3;i++)assert.ok(Math.abs(got[i]-((1-w)*pa[i]+w*pb[i]))<=2,`blend of the continued outgoing colour: ${got} from ${pa} and ${pb}`);
  // The whole film renders, and a transition frame posed in a fresh session is byte-identical.
  const output=await render(e,{viewer:colored,label:'silent-preview'});
  const report=JSON.parse(await readFile(join(dir,'_build/silent-preview-manifest.json'),'utf8'));
  assert.equal(output,join(dir,'_build/silent-preview.mp4'));assert.equal(report.count,40);
  const fresh=await browserSession(e,colored,640,[],async({page,pose})=>{await pose(10/4);return {result:await page.screenshot()};});
  assert.ok(fresh.result.equals(await readFile(join(report.dir,'000010.png'))),'frame 10 (the dissolve midpoint) reproduces exactly');
});

test('an arrow that runs to the cut follows its part into the transition and is refused when it leaves',async t=>{
  const {project,viewer}=await sheetProject(t);
  const source=pawlMovie({seconds:20,output:{fps:4},chapters:[
    chapter('model1',{cues:[{at:.5,until:2,actions:[{element:'view',action:'arrow',part:['Feed','Pawl'],place:[.1,.47],text:'Pulls'}]}]}),
    chapter('next',{from:5,shot:{transition:{kind:'dissolve',duration:1}}})]});
  const e=await project.film(source);
  // The parts leave the screen past the take's second 2, the outgoing chapter's end.
  const error=await preview(e,{viewer:await viewer(source,'vanishing.js',{vanishAfter:2/20}),width:640}).then(()=>null,error=>error);
  assert.ok(error,'preview refuses');
  const match=/^Annotation target is not on screen: model1 model1\.view cues\[0\]\.actions\[0\] 'Pulls' at (\d+\.\d+) s$/.exec(error.message);
  assert.ok(match,error.message);assert.ok(Number(match[1])>2,'a time past the outgoing shot\'s end');
  assert.equal((await preview(e,{viewer:await viewer(source,'staying.js'),width:640})).pixelReplay,true);
});

// Rings, entrances and exits (graphic-overlays).
const ACCENT=hexColor('#bf531f'),CANVAS=hexColor('#6f8fa8');
// Every pixel of the 3×3 neighbourhood of p, as [r, g, b].
const around=(image,p)=>{const out=[];
  for(let y=Math.round(p.y)-1;y<=Math.round(p.y)+1;y++)for(let x=Math.round(p.x)-1;x<=Math.round(p.x)+1;x++)
    out.push([0,1,2].map(k=>image.rgb[(y*image.width+x)*3+k]));
  return out;};
const near=(c,d,levels)=>c.every((v,k)=>Math.abs(v-d[k])<=levels);
// The movie of the pawl whose view draws these mark actions over the whole shot.
const marked=(...actions)=>pawlMovie({chapters:[chapter('pawls',{cues:[{at:0,until:2,actions}]})]});

test('a ring encloses its moving part in the accent, and draws itself on clockwise from the top',async t=>{
  const {project,viewer}=await sheetProject(t);
  const doc=marked({element:'view',action:'ring',part:'pawl'});
  const good=await viewer(doc,'viewer.js');
  const e=await project.film(doc);
  const p=await preview(e,{viewer:good,width:640});
  assert.equal(p.pixelReplay,true);
  const rings=p.samples.filter(s=>s.marks?.['pawls.view']?.length).map(s=>({file:s.file,...s.marks['pawls.view'][0]}));
  const [a,b]=[rings[0],rings.at(-1)];
  assert.notDeepEqual(a.ring,b.ring,'the ring follows the part');
  // The padding, 0.01 by default, of the view's box: the stage, 90% of the frame wide.
  const P=.01*640*.9;
  for(const {rect,ring,file} of [a,b]){
    const {cx,cy,rx,ry}=ring;
    assert.ok(Math.abs(cx-(rect.x+rect.width/2))<1e-9&&Math.abs(cy-(rect.y+rect.height/2))<1e-9,'centred on the rectangle');
    assert.ok(Math.abs(rx-Math.SQRT2*(rect.width/2+P))<1e-6&&Math.abs(ry-Math.SQRT2*(rect.height/2+P))<1e-6,'through the grown corners');
    for(const [x,y] of [[rect.x,rect.y],[rect.x+rect.width,rect.y],[rect.x,rect.y+rect.height],[rect.x+rect.width,rect.y+rect.height]])
      assert.ok(((x-cx)/rx)**2+((y-cy)/ry)**2<1,'every corner inside the ring');
    assert.ok(around(decodePng(await readFile(file)),{x:cx+rx,y:cy}).some(c=>near(c,ACCENT,24)),'accent at the rightmost point');
  }
  // Drawn on over its first second, linearly: half drawn at 0.5 s, from the top round the right.
  const drawn=await project.film(marked({element:'view',action:'ring',part:'pawl',enter:{kind:'draw',duration:1,ease:'linear'}}),{at:'drawn'});
  const seen=await browserSession(drawn,good,640,[],async({page,pose})=>{
    const f=await pose(.5);return {result:{ring:f.observed.elements['pawls.view'].marks[0],image:decodePng(await page.screenshot())}};
  });
  const {ring,image}=seen.result;
  assert.equal(ring.drawn,.5);assert.equal(ring.opacity,1);
  assert.ok(ring.inside.x>ring.ring.cx,'the drawn half is on the right (clockwise from the top)');
  assert.ok(ring.outside.x<ring.ring.cx,'the undrawn half is on the left');
  assert.ok(around(image,ring.inside).some(c=>near(c,ACCENT,24)),'part of the stroke is drawn');
  assert.ok(around(image,ring.outside).every(c=>near(c,CANVAS,2)),'the rest is not');
  const q=await preview(drawn,{viewer:good,width:640});
  assert.deepEqual(q.entranceChecks.map(c=>[c.shotId,c.mark,c.phase,c.kind]),
    [['pawls',mark(0),'enter-start','draw'],['pawls',mark(0),'enter','draw'],['pawls',mark(0),'enter-end','draw']]);
  assert.deepEqual(q.entranceChecks.map(c=>c.time),[0,.5,1]);
  assert.equal(q.entranceChecks[1].drawn,.5);assert.equal(q.entranceChecks[1].replay,true);
  for(const c of q.entranceChecks)assert.equal(c.vacuous,false);
});

test('an arrow fading in and a label fading out are proved as the blends their easing predicts',async t=>{
  const {project,viewer}=await sheetProject(t);
  const doc=marked({element:'view',action:'arrow',part:['Feed','Pawl'],place:[.1,.47],text:'Pulls',enter:{kind:'fade',duration:1,ease:'linear'}},
    {element:'view',action:'label',part:['Feed'],offset:[0,-.2],text:'Origin',leave:{kind:'fade',duration:1}});
  const p=await preview(await project.film(doc),{viewer:await viewer(doc,'viewer.js'),width:640});
  assert.equal(p.pixelReplay,true);
  const checks=Object.fromEntries(p.entranceChecks.map(c=>[`${c.mark}:${c.phase}`,c]));
  const arrow='cues[0].actions[0]',label='cues[0].actions[1]';
  assert.deepEqual(Object.keys(checks),[`${arrow}:enter-start`,`${arrow}:enter`,`${arrow}:enter-end`,`${label}:leave-start`,`${label}:leave`]);
  for(const key of [`${arrow}:enter`,`${label}:leave`]){
    const c=checks[key];assert.equal(c.kind,'fade');assert.ok(c.largestDifference<=2,key);assert.equal(c.vacuous,false,key);
  }
  assert.equal(checks[`${arrow}:enter`].opacity,.5);
  for(const key of [`${arrow}:enter-start`,`${arrow}:enter-end`,`${label}:leave-start`])assert.equal(checks[key].largestDifference,0,key);
  assert.equal(checks[`${arrow}:enter-start`].opacity,0);assert.equal(checks[`${label}:leave-start`].opacity,1);
});

test('a drawn arrow keeps its words visible and reveals only the shaft toward its part',async t=>{
  const {project,viewer}=await sheetProject(t);
  const doc=marked({element:'view',action:'arrow',part:'pawl',place:[.1,.47],text:'Pulls',enter:{kind:'draw',duration:1,ease:'linear'}});
  const p=await preview(await project.film(doc),{viewer:await viewer(doc,'viewer.js'),width:640});
  assert.equal(p.pixelReplay,true);
  assert.deepEqual(p.entranceChecks.map(c=>c.phase),['enter-start','enter','enter-end']);
  assert.equal(p.entranceChecks[1].drawn,.5);
  assert.equal(p.entranceChecks[1].replay,true);
  for(const c of p.entranceChecks)assert.equal(c.vacuous,false);
});

test('a ring whose part is not wholly on the stage, or that leaves the frame, is refused',async t=>{
  const {project,viewer}=await sheetProject(t);
  const ring=extra=>marked({element:'view',action:'ring',part:'pawl',...extra});
  const doc=ring({}),padded=ring({padding:.25});
  await assert.rejects(preview(await project.film(doc,{at:'plain'}),{viewer:await viewer(doc,'wide.js',{rectSize:[600,20]}),width:640}),
    /^Error: Ring target is not wholly on screen: pawls pawls\.view cues\[0\]\.actions\[0\] \(ring\) at 0\.00 s$/);
  await assert.rejects(preview(await project.film(padded,{at:'padded'}),{viewer:await viewer(padded,'viewer.js'),width:640}),
    /^Error: Ring leaves the frame: pawls pawls\.view cues\[0\]\.actions\[0\] \(ring\) at 0\.00 s$/);
  await assert.rejects(preview(await project.film(doc,{at:'vanishing'}),{viewer:await viewer(doc,'vanishing.js',{vanishAfter:.5}),width:640}),
    /Annotation target is not on screen: pawls pawls\.view cues\[0\]\.actions\[0\] \(ring\)/);
});

test('an entrance lasting the whole cue ends at its exclusive boundary without a false full-mark proof',async t=>{
  const {project,viewer}=await sheetProject(t);
  const doc=marked({element:'view',action:'ring',part:'pawl',enter:{kind:'fade',duration:2}});
  const p=await preview(await project.film(doc),{viewer:await viewer(doc,'viewer.js'),width:640});
  assert.equal(p.pixelReplay,true);
  assert.deepEqual(p.entranceChecks.map(c=>c.phase),['enter-start','enter','enter-end']);
  assert.deepEqual(p.entranceChecks[2],{shotId:'pawls',element:'pawls.view',mark:mark(0),phase:'enter-end',kind:'fade',time:2,
    skipped:'cue ends at this exclusive boundary'});
});

test('a fractional cue at a nonzero shot start is active at its authored start and absent at its end',async t=>{
  const {project,viewer}=await sheetProject(t);
  const doc=pawlMovie({seconds:20,output:{fps:4},chapters:[chapter('lead',{until:10}),
    chapter('ropes',{from:10,cues:[{at:.2,until:1.5,actions:[{element:'view',action:'ring',part:'pawl',enter:{kind:'fade',duration:.5}}]}]})]});
  const e=await project.film(doc);
  assert.deepEqual(stateAt(e,10.2,'ropes.view').marks.map(m=>m.id),[mark(0)]);
  assert.deepEqual(stateAt(e,11.5,'ropes.view').marks,[]);
  const p=await preview(e,{viewer:await viewer(doc,'viewer.js'),width:640});
  assert.equal(p.pixelReplay,true);
  assert.deepEqual(p.entranceChecks.map(c=>[c.phase,c.time]),[['enter-start',10.2],['enter',10.45],['enter-end',10.7]]);
});
