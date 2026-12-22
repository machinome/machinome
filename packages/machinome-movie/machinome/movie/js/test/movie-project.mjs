// A movie document written into a throwaway project and loaded the way the
// command line loads it: loadMovie checks it against the project's export,
// reads its excerpts and pictures, resolves it against its cached takes and
// attaches what the frame needs (the "film" the renderer draws). Not a test
// file: it registers no tests.
//
//   const project=await movieProject(t,{root,files});
//   const film=await project.film(doc);              // <dir>/movie.json
//   const other=await project.film(doc,{at:'cold'}); // <dir>/cold/movie.json
//
// `doc` is a movie document (movieDocument of inline-movie.mjs makes one)
// whose file references (sourceCode, stills, clips, evidence) are relative to
// the project's root; the helper writes it with `root` its own directory,
// its model on the project's export, pinned to the export's revision. The
// export is a machine of one driver, `crank`, with the identity and clock
// the document's take names: the manifest records the project's commit as
// its `source`, clean, as the framework's export made at that commit records
// it. `project.commit()` commits every file but the export and the build
// directories, and re-pins. `project.setManifest(value)` writes the export's
// manifest with that source, unless `value` names its own `source`
// (undefined leaves it out).
import {mkdtemp,mkdir,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,relative,dirname} from 'node:path';
import {execFileSync} from 'node:child_process';
import {loadMovie,pendingMovie} from '../src/movie.mjs';

const FIXED={GIT_AUTHOR_NAME:'Videomaker fixture',GIT_AUTHOR_EMAIL:'fixture@videomaker.invalid',
  GIT_AUTHOR_DATE:'2026-09-30T00:00:00+00:00',GIT_COMMITTER_NAME:'Videomaker fixture',
  GIT_COMMITTER_EMAIL:'fixture@videomaker.invalid',GIT_COMMITTER_DATE:'2026-09-30T00:00:00+00:00',
  GIT_CONFIG_GLOBAL:'/dev/null',GIT_CONFIG_NOSYSTEM:'1'};
export const PAWL_ROOT={name:'test',children:[{name:'Feed',children:[{name:'Pawl'}]}]};
// The export of a machine whose one driver is the crank the take moves.
export const machineManifest=(root=PAWL_ROOT)=>({format:'machinome-export',version:17,root,
  drivers:{crank:{default:0,range:[0,1000]}},states:{},instructions:{},
  machine:{identity:'machine',clock:'time',commits:[],bounds:[],rates:[],plays:[]}});

export async function movieProject(t,{root=PAWL_ROOT,manifest=machineManifest(root),files={}}={}){
  const dir=await mkdtemp(join(tmpdir(),'videomaker-movie-project-'));
  t?.onTestFinished(()=>process.env.KEEP_VIDEOMAKER_TEST?console.log('Review fixture: '+dir):rm(dir,{recursive:true,force:true}));
  const git=(...args)=>execFileSync('git',args,{cwd:dir,env:{...process.env,...FIXED},encoding:'utf8'}).trim();
  git('init','-q');
  // The export and every build directory stay out of the commit.
  for(const [name,content] of Object.entries({'.gitignore':'/export/\n_build/\n','description.md':'Test description.\n',...files})){
    await mkdir(dirname(join(dir,name)),{recursive:true});await writeFile(join(dir,name),content);
  }
  const exportDir=join(dir,'export','model'),manifestFile=join(exportDir,'manifest.json');
  let written=manifest;
  const project={dir,git,revision:null,manifest:manifestFile,
    // Commits every file but the export and build directories; the export records the new revision.
    async commit(message='fixture'){
      git('add','-A');
      git('commit','-q','--allow-empty','-m',message);
      project.revision=git('rev-parse','HEAD');
      await project.setManifest(written);
      return project.revision;
    },
    async setManifest(value){
      written=value;
      const source='source' in value||!project.revision?{}:{source:{revision:project.revision,dirty:false}};
      await writeFile(manifestFile,JSON.stringify({...value,...source}));
    },
    // Writes the document at <dir>/<at>/movie.json, its root that directory.
    async write(doc,{at='.'}={}){
      const base=join(dir,at),up=p=>relative(base,join(dir,p));
      await mkdir(base,{recursive:true});
      const {paths,wordTiming,pictureMedia,excerpts,resolved,...rest}=structuredClone(doc);
      rest.root='.';
      rest.model={...rest.model,manifest:relative(base,manifestFile),sourceRevision:project.revision};
      rest.evidence=Object.fromEntries(Object.entries(rest.evidence??{}).map(([k,v])=>[k,up(v)]));
      for(const kind of ['stills','clips','sourceCode'])
        rest[kind]=Object.fromEntries(Object.entries(rest[kind]??{}).map(([k,v])=>[k,{...v,file:up(v.file)}]));
      if(rest.release?.descriptionTemplate)rest.release.descriptionTemplate=up(rest.release.descriptionTemplate);
      if(rest.stage){
        rest.stage.modules=rest.stage.modules.map(up);
        for(const group of ['sets','elements'])for(const entry of Object.values(rest.stage[group]??{}))if(entry.module)entry.module=up(entry.module);
      }
      const file=join(base,'movie.json');
      await writeFile(file,JSON.stringify(rest,null,1)+'\n');
      return file;
    },
    async film(doc,options){return loadMovie(await project.write(doc,options));},
    // What speech needs before anything is resolved, for a written document.
    async pending(doc,options){return pendingMovie(await project.write(doc,options));},
  };
  await mkdir(exportDir,{recursive:true});
  await project.setManifest(manifest);
  await project.commit();
  return project;
}

// A viewer double for a document's take, written into the project: Viewer
// API 29, a machine of the take's identity whose part rects follow the
// crank over the take's length, written at `file` (the project's viewer.js
// by default). Returns the file.
export async function writeViewer(project,doc,{file=join(project.dir,'viewer.js'),...options}={}){
  const {viewerDouble}=await import('./viewer-double.mjs');
  const take=doc.take,length=take.steps.reduce((sum,step)=>sum+step.duration,0);
  const machine={identity:take.identity,initial:take.initial,requests:take.steps,follows:{input:'crank',range:[0,length]}};
  await writeFile(file,`// machinome-viewer double, viewer API 29\n${viewerDouble({parts:'*',api:29,machine,...options})}`);
  return file;
}
