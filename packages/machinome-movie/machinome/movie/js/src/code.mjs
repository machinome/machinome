import {readFile,realpath} from 'node:fs/promises';
import {resolve,dirname,relative,extname} from 'node:path';
import {execFileSync} from 'node:child_process';
import hljs from 'highlight.js/lib/core';
import python from 'highlight.js/lib/languages/python';
import {hash,sourceBase,contained} from './util.mjs';
import {typedAt,tokenRange} from './timeline.mjs';

hljs.registerLanguage('python',api=>{
  const grammar=python(api);
  // Highlight calls as well as definitions: small declarative excerpts often
  // contain no def/class keyword. Existing string/comment modes remain intact.
  grammar.contains.push({scope:'title.function',match:/\b[A-Za-z_]\w*(?=\s*\()/});
  return grammar;
});
const need=(ok,message)=>{if(!ok)throw new Error(message);};
export async function loadSourceCode(e){
  const snippets={};
  for(const [name,source] of Object.entries(e.sourceCode??{})){
    need(source&&typeof source.file==='string',`Missing Python source file: ${name}`);
    const file=await realpath(resolve(sourceBase(e),source.file));
    need(contained(e.paths.repository,file)&&extname(file)==='.py',`Python source must be inside the project: ${name}`);
    const path=relative(e.paths.repository,file),bytes=await readFile(file);
    need(/^[a-f0-9]{40}$/.test(e.model.sourceRevision),'Source code needs a full pinned model revision');
    const pinned=execFileSync('git',['show',`${e.model.sourceRevision}:${path}`],{cwd:e.paths.repository,maxBuffer:10*1024*1024});
    need(bytes.equals(pinned),`Source differs from pinned model revision: ${path}`);
    const all=bytes.toString('utf8').replace(/\r\n/g,'\n').split('\n');if(all.at(-1)==='')all.pop();
    const range=source.lines;
    need(Array.isArray(range)&&range.length===2&&range.every(Number.isInteger)&&range[0]>=1&&range[1]>=range[0]&&range[1]<=all.length,`Invalid source line range: ${name}`);
    const selected=all.slice(range[0]-1,range[1]);
    const nonblank=selected.filter(line=>line.trim());
    need(nonblank.length>0,`Empty source excerpt: ${name}`);
    const indent=Math.min(...nonblank.map(line=>line.match(/^ */)[0].length));
    const text=selected.map(line=>line.slice(Math.min(indent,line.match(/^ */)[0].length))).join('\n');
    snippets[name]={file:path,lines:range,revision:e.model.sourceRevision,fileSha256:hash(bytes),excerptSha256:hash(text),dedent:indent,text};
  }
  return snippets;
}

// A source panel's state at shot-local time (design D4): the typed text,
// continuing where its chapter's typing stopped, its highlighted markup, the
// cursor, and the tokens its active emphasis lights.
export function sourceState(film,chapter,shot,key,element,local){
  const snippet=film.excerpts?.[element.source];
  if(!snippet)throw new Error(`Source excerpt is not loaded: ${element.source} in shot ${shot.id}`);
  const count=typedAt(film,chapter,shot,key,local),total=Array.from(snippet.text).length;
  const text=Array.from(snippet.text).slice(0,count).join('');
  const emphasis=[];
  shot.cues.forEach(cue=>cue.actions.forEach(action=>{
    if(action.element!==key||action.action!=='emphasize')return;
    if(action.until===undefined||action.words.some(w=>w.at===undefined))throw new Error(`Word timing is not resolved: shot ${shot.id}`);
    for(const word of action.words)if(local>=word.at-1e-9&&local<action.until-1e-9)
      emphasis.push({token:word.token,...tokenRange(snippet,word.token,action.line)});
  }));
  emphasis.sort((a,b)=>a.start-b.start);
  return sourceLook(snippet,text,count<total&&Math.floor(local*2)%2===0,emphasis);
}
const sourceLook=(snippet,text,cursor,emphasis)=>({kind:'source',file:snippet.file,firstLine:snippet.lines[0],lastLine:snippet.lines[1],text,
  html:hljs.highlight(text,{language:'python',ignoreIllegals:true}).value,cursor,emphasis});
// A source panel wholly typed, as its state is once typing completes: the
// whole excerpt's markup, no cursor, nothing lit. What `check` measures the
// code's size on (ADR-017); it depends on no take.
export function wholeSource(excerpts,name){
  const snippet=excerpts?.[name];
  if(!snippet)throw new Error(`Source excerpt is not loaded: ${name}`);
  return sourceLook(snippet,snippet.text,false,[]);
}
