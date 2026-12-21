// A resolved movie document built in a test, in the shape the load gives the
// frame (as timeline.test.mjs builds its own): each shot written with its
// length `until`, the shots' and chapters' starts and ends summed here, the
// film's length theirs. Its take is one step of `seconds` (20 by default)
// moving `crank` from 0, so the take time a view poses is its bank's clock.
// Not a test file: it registers no tests.
import {frameAt} from '../src/timeline.mjs';

export function inlineMovie({seconds=20,output={},...fields}){
  const film={format:'machinome-movie/0.2',resolved:true,id:'inline',title:'Inline',
    output:{width:1280,height:720,fps:30,...output},model:{expectedDurationSeconds:seconds},style:{},cameras:{},
    take:{identity:'machine',initial:{crank:0,time:0},banks:{},
      steps:[{id:'step-1',at:0,duration:seconds,input:'crank',to:seconds,origin:0,end:seconds,admitted:seconds,commits:[],stops:[]}]},
    layers:{},sourceCode:{},stills:{},clips:{},stage:{modules:[],elements:{},sets:{}},chapters:[],
    excerpts:{},pictureMedia:{stills:{},clips:{}},wordTiming:{},...fields};
  let clock=0;
  for(const chapter of film.chapters){
    chapter.narration??='Words.';chapter.speechOffset??=.2;chapter.elements??={};
    chapter.start=clock;
    for(const shot of chapter.shots){shot.cues??=[];shot.start=clock;shot.end=clock+shot.until;clock=shot.end;}
    chapter.end=clock;
  }
  film.output.durationSeconds=clock;
  return film;
}
// An element's state in a frame, by its key in the frame's chapter.
export const element=(frame,key)=>frame?.elements[`${frame.chapterId}.${key}`];
export const stateAt=(film,t,key)=>element(frameAt(film,t),key);

// An unresolved movie document built in a test, whole enough for checkMovie
// and resolveMovie: the same take, the shipped sets declared, and each
// chapter narrated `Words.` unless it says otherwise. Shots name literal
// lengths, so a document with no spoken anchor resolves with no take.
export function movieDocument({seconds=20,output={},stage={},...fields}){
  const doc={format:'machinome-movie/0.2',id:'inline',title:'Inline',status:'rehearsal',learningGoal:'Test.',root:'.',
    output:{width:1280,height:720,fps:30,...output},
    model:{manifest:'export/manifest.json',expectedDurationSeconds:seconds,readiness:'Ready.',sourceRevision:'0'.repeat(40)},
    audio:{provider:'elevenlabs',model:'test-model',voice:'test-voice'},style:{},cameras:{},layers:{},evidence:{},
    sourceCode:{},stills:{},clips:{},marks:{},
    take:{identity:'machine',initial:{crank:0,time:0},banks:{},
      steps:[{id:'step-1',at:0,duration:seconds,input:'crank',to:seconds,origin:0,end:seconds,admitted:seconds,commits:[],stops:[]}]},
    stage:{modules:[],elements:{},...stage,sets:{frame:{slots:['stage']},split:{slots:['left','right']},...stage.sets}},
    chapters:[],...fields};
  for(const chapter of doc.chapters){chapter.narration??='Words.';chapter.elements??={};for(const shot of chapter.shots)shot.cues??=[];}
  return doc;
}
