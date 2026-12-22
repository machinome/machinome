// The check command (README, "check"; the live-server change, design D1):
// loads a movie document, bundles its stage, measures its
// layout when it shows a picture or comes in by a reframe, resolves it
// against the cached takes and prints what it found, in the order `check`
// has always printed it. `live` loads every generation through it, so the
// lines a live session prints are the command's.
import {resolve,dirname,extname,basename} from 'node:path';
import {readFile} from 'node:fs/promises';
import {statSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {filmShots,shotActions,joinShows} from './timeline.mjs';
import {buildFilmStage} from './stage-build.mjs';
import {cachedTake} from './speech.mjs';
import {chaptersOf,chapterTakeLines} from './chapters.mjs';
import {readMovie,loadMovie} from './movie.mjs';
import {prepareWordTimingForCommand} from './command-timing.mjs';
import {readTrees,viewerApiRefusal} from './render.mjs';
import {clipCadence,loadPictures} from './pictures.mjs';
import {loadSourceCode} from './code.mjs';
import {picturesShown,measureLayouts,layoutLines,checkEnlargements,checkPictureViews,
  reframesOf,reframeBoxes,reframeLines,textLines,showsText,TEXT_NOT_MEASURED} from './layout.mjs';
import {takeLine} from './take.mjs';

const need=(ok,message)=>{if(!ok)throw new Error(message);};

// A source that is a YAML episode, by its name alone (a `.yaml` or `.yml`
// file), refused before anything of it is read, in the words of the Python
// command's refusal (machinome/movie/cli.py, refuse_a_yaml_episode).
export function refuseYamlEpisode(source){
  const directory=(()=>{try{return statSync(source).isDirectory();}catch{return false;}})();
  if(['.yaml','.yml'].includes(extname(source).toLowerCase())&&!directory)
    throw new Error(`${source} is a YAML episode, a form machinome movie no longer reads: a film is written as a Python movie, `+
      'given as its project directory and the movie\'s name, or as the document machinome movie evaluate writes');
}

// check mounts no viewer (its layout page, when it opens one, has a stub): it
// reads the "viewer API <n>" banner of the selected bundle.
export function viewerApiFromBanner(text) {
  const match=/\bviewer API (\d+)\b/.exec(String(text).slice(0,4096));
  return match?Number(match[1]):null;
}
export function confirmViewerApi(required,bundleText) {
  if(required.api<=21)return null;
  const declared=bundleText==null?null:viewerApiFromBanner(bundleText);
  need(declared!==null,`Cannot confirm the viewer API: this movie needs Viewer API ${required.api} for ${required.reasons.join(', ')}, and the selected bundle is missing or declares no "viewer API" banner. Install a machinome-viewer that declares it: pip install -U "machinome[viewer]".`);
  need(declared>=required.api,viewerApiRefusal(required,declared));
  return declared;
}

// What every command takes of its options once the film is loaded: the
// viewer bundle (the given path, or the one beside the export's manifest),
// the width and the frame rate, each refused when it cannot be rendered.
export function commandOptions(e,{viewer,width,fps}={}){
  const options={viewer:resolve(viewer??resolve(dirname(e.paths.manifest),'machinome-viewer.js')),width,fps};
  if(options.width!==undefined&&(!Number.isInteger(options.width)||options.width<320||options.width%2))throw new Error('Width must be an even integer >= 320');
  if(options.fps!==undefined&&(!Number.isInteger(options.fps)||options.fps<1||options.fps>120))throw new Error('FPS must be an integer from 1 to 120');
  return options;
}
// The line every command prints once the film is loaded.
export const summaryLine=e=>`${e.title}: ${e.chapters.length} chapters, ${filmShots(e).length} shots, ${e.output.durationSeconds}s; model ${e.model.expectedDurationSeconds}s`;

// Checks the source and prints check's lines; returns the loaded film, the
// stage bundle and the measured layout (null when nothing was measured).
export async function checkSource(source,{viewer,width,fps,silent=false}={}){
  // check bundles and type-checks a document's stage before anything that
  // needs a take, so a template that does not match the declarations is
  // refused before speech is bought.
  // A document that shows a picture or comes in by a reframe has its sets'
  // layout measured next, in a headless page served the bundle
  // (src/layout.mjs, ADR-009, ADR-010), and a picture enlarged beyond its
  // allowance in its slot's box, or a reframe through a slot sized by what it
  // holds, is refused before any take is read. A document without either
  // opens no browser.
  // The same probe measures the text each shot shows, wholly shown, from the
  // pinned excerpts (ADR-017); a document it does not measure says so.
  refuseYamlEpisode(source);
  let layouts=null,enlargements=null;
  const {doc,documentPath,base,build}=await readMovie(source);
  const repository=execFileSync('git',['rev-parse','--show-toplevel'],{cwd:base,encoding:'utf8'}).trim();
  const bundle=await buildFilmStage({stage:doc.stage,paths:{base,build,repository,episode:documentPath}});
  // A reframe moves its views between slots' measured boxes (ADR-010): the
  // layout is measured for it too, and a slot sized by what it holds is
  // refused before any take.
  const pictures=picturesShown(doc).length>0,reframes=reframesOf(doc).length>0;
  const textUnmeasured=!pictures&&!reframes&&showsText(doc);
  if(pictures||reframes){
    const media=pictures?await loadPictures({stills:doc.stills,clips:doc.clips,paths:{repository,base}}):null;
    const excerpts=await loadSourceCode({sourceCode:doc.sourceCode,model:doc.model,paths:{base,repository}});
    layouts=await measureLayouts(doc,bundle,{excerpts});
    reframeBoxes(doc,layouts);
    if(pictures)enlargements=checkEnlargements(doc,media,layouts);
  }
  const e=await loadMovie(source);
  const options=commandOptions(e,{viewer,width,fps});
  console.log(summaryLine(e));
  // Where the length comes from: each chapter's cached take and its tail
  // (read from the cache only; check never generates speech).
  const takes=await Promise.all(chaptersOf(e).map((_,i)=>cachedTake(e,i)));
  for(const line of chapterTakeLines(e,takes.map(take=>take?.record)))console.log(line);
  // The take: its steps, marks and length, and the replay its load checked
  // against the recorded banks (ADR-012).
  console.log(takeLine(e));
  // Each shot whose continuation through its outgoing join crosses a mark,
  // in film order, as resolution recorded it on the shot's model time: a
  // report, not a refusal (check-the-continuation, ADR-014).
  for(const {shot} of filmShots(e))if(shot.model?.crossing)console.log(shot.model.crossing.report);
  await prepareWordTimingForCommand(e,{command:'check',silent:Boolean(silent),fps:options.fps??e.output.fps});
  // The reframes' boxes, from the measured layout, before any frame is posed.
  if(layouts&&reframesOf(e).length)e.reframes=reframeBoxes(e,layouts);
  // A view that leaves its picture, in the measured box, at a frame the
  // takes have now placed.
  if(layouts)checkPictureViews(e,layouts);
  // check mounts no viewer (the layout page gets a stub): it reads the
  // bundle's banner; preview and render confirm the running viewer's apiVersion instead.
  const required=e.viewerApi;
  if(required.api>21){
    const declared=confirmViewerApi(required,await readFile(options.viewer,'utf8').catch(()=>null));
    console.log(`Viewer API ${required.api} required for ${required.reasons.join(', ')}; ${options.viewer} declares API ${declared}`);
  }
  // The stage bundle: bundled and type-checked before any speech is bought.
  const modules=e.stage.modules.length?e.stage.modules.join(', '):'the runtime alone';
  // Both hashes: a stylesheet change leaves the script's bytes as they were.
  console.log(`Stage: ${bundle.reused?'reused':'bundled'} ${bundle.js} (sha256 ${bundle.sha256.slice(0,12)}) and ${basename(bundle.css)} (sha256 ${bundle.cssSha256.slice(0,12)}) from ${modules}; `+
    (bundle.typechecked?'types checked':e.stage.modules.length?'no TypeScript module, types not checked':'no module to type-check'));
  if(layouts)for(const line of [...layoutLines(layouts),...reframeLines(e,layouts),...textLines(layouts)])console.log(line);
  if(textUnmeasured)console.log(TEXT_NOT_MEASURED);
  const shots=filmShots(e),rate=e.output.fps;
  for(const [i,{chapter,shot}] of shots.entries())for(const {cue,action} of shotActions(shot)){
    const element=chapter.elements[action.element];
    if(element?.kind!=='picture'||action.action!=='show')continue;
    const media=element.still!==undefined?'still':'clip',name=element[media],probe=e.pictureMedia[`${media}s`][name];
    // A picture was measured in its slot's box, before the takes.
    const measured=enlargements?.get(`${shot.id}/${chapter.id}.${action.element}`);
    const text=measured!==undefined?measured:probe.format==='svg'?'vector, no enlargement limit':
      `allowance ${probe.upscale}×; enlargement checked against its slot's box at preview and render`;
    console.log(`Picture ${shot.id} ${chapter.id}.${action.element} (${media} ${name}): ${text}`);
    if(media==='clip'){
      const globalStart=shot.start+cue.at,phase=Math.max(0,Math.ceil(globalStart*rate-1e-9)/rate-globalStart),start=element.inPoint??0;
      const continuation=Math.abs(cue.until-(shot.end-shot.start))<1e-9?joinShows(shots[i+1]?.shot.transition):0;
      const cadence=clipCadence(probe.timestamps,start,start+cue.until-cue.at+continuation,rate,phase);
      console.log(`  source ${probe.averageRate.toFixed(3)} fps into film ${rate} fps: `+
        `${cadence.dropped} dropped, ${cadence.repeated} repeated; audio not played`);
    }
  }
  // The trees a render would name the heads of, and whether they are dirty
  // now (ADR-015): the project's and this checkout's; then the revision the
  // export was made from and whether the project was dirty then (ADR-019).
  await readTrees(e,'check');
  return {film:e,bundle,layouts};
}
