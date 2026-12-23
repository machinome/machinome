// Project-held, time-pure still and clip pictures. The browser only draws the
// resolved frame; paths, codecs, rights and geometry are checked here first.
import {readFile,realpath,mkdir,readdir,writeFile,stat} from 'node:fs/promises';
import {resolve,dirname,relative,extname,isAbsolute} from 'node:path';
import {execFileSync} from 'node:child_process';
import {ease} from './easing.mjs';
import {hash,fileHash,command,json,sourceBase} from './util.mjs';

const need=(ok,message)=>{if(!ok)throw new Error(message);};
const finite=n=>typeof n==='number'&&Number.isFinite(n);
const inside=(root,path)=>{const rel=relative(root,path);return !isAbsolute(rel)&&rel!=='..'&&!rel.startsWith('../');};
const FIELD_MEDIA=new Set(['file','credit','rights','upscale']);

export function viewAt(keys,local){
  if(!keys?.length)return {center:[.5,.5],zoom:1};
  let a=keys[0],b=a;
  for(const key of keys){if(key.at<=local+1e-9)a=key;else{b=key;break;}b=a;}
  if(a===b||local<=a.at)return {center:[...a.center],zoom:a.zoom};
  const u=(local-a.at)/(b.at-a.at),w=ease(b.ease??'smooth',u);
  if(w<=0)return {center:[...a.center],zoom:a.zoom};
  if(w>=1)return {center:[...b.center],zoom:b.zoom};
  const z=a.zoom===b.zoom?a.zoom:a.zoom*(b.zoom/a.zoom)**w;
  const k=a.zoom===b.zoom?w:(1-a.zoom/z)/(1-a.zoom/b.zoom);
  return {center:a.center.map((v,i)=>v+(b.center[i]-v)*k),zoom:z};
}

export function pictureRect(media,area,fit='contain',view={center:[.5,.5],zoom:1}){
  const [,,wa,ha]=area,scale=(fit==='cover'?Math.max:Math.min)(wa/media.width,ha/media.height)*view.zoom;
  const w=scale*media.width/wa,h=scale*media.height/ha;
  const x=.5-view.center[0]*w,y=.5-view.center[1]*h;
  return [x,y,w,h];
}

export function clipFrameAt(timestamps,instant){
  need(Array.isArray(timestamps)&&timestamps.length>0,'Clip has no usable frame timestamps');
  let lo=0,hi=timestamps.length;
  while(lo<hi){const mid=(lo+hi)>>1;if(timestamps[mid]<=instant+1e-9)lo=mid+1;else hi=mid;}
  return Math.max(0,lo-1);
}
const clipFrameBefore=(timestamps,end)=>{
  let lo=0,hi=timestamps.length;
  while(lo<hi){const mid=(lo+hi)>>1;if(timestamps[mid]<end-1e-9)lo=mid+1;else hi=mid;}
  return Math.max(0,lo-1);
};
export function clipCadence(timestamps,start,end,fps,sampleOffset=0){
  const shown=[];
  for(let i=0;start+sampleOffset+i/fps<end-1e-9;i++)
    shown.push(clipFrameAt(timestamps,start+sampleOffset+i/fps));
  const begin=clipFrameAt(timestamps,start),last=clipFrameBefore(timestamps,end);
  return {shown,dropped:Math.max(0,last-begin+1-new Set(shown).size),
    repeated:shown.length-new Set(shown).size};
}
function validateEntry(entry,name,kind){
  need(entry&&typeof entry==='object'&&!Array.isArray(entry),`Invalid ${kind} ${name}`);
  for(const key of Object.keys(entry))need(FIELD_MEDIA.has(key),`Unknown ${kind} field: ${key} (${kind} ${name})`);
  need(typeof entry.file==='string'&&entry.file.length>0,`Missing file: ${kind} ${name}`);
  for(const key of ['credit','rights'])need(Object.hasOwn(entry,key)&&
    (entry[key]===null||typeof entry[key]==='string'&&entry[key].trim().length>0),
    `Missing or invalid ${key}: ${kind} ${name}`);
  if(entry.upscale!==undefined){
    need(kind!=='still'||extname(entry.file).toLowerCase()!=='.svg',`upscale is not allowed on SVG still ${name}`);
    need(finite(entry.upscale)&&entry.upscale>=1,`Invalid upscale allowance: ${kind} ${name}`);
  }
}

const probe=async(file,args=[])=>JSON.parse(await command('ffprobe',['-v','error',...args,'-of','json',file]));
function svgSize(source,name){
  const root=/<svg\b([^>]*)>/i.exec(source);
  need(root,`Still ${name} is not an SVG picture`);
  const attrs=root[1],found=/\bviewBox\s*=\s*(["'])(.*?)\1/i.exec(attrs);
  if(!found){
    const width=/\bwidth\s*=\s*(["'])(.*?)\1/i.exec(attrs)?.[2],height=/\bheight\s*=\s*(["'])(.*?)\1/i.exec(attrs)?.[2];
    const suggestion=width&&height?`; for width ${width} and height ${height} add viewBox="0 0 ${width} ${height}"`:'';
    throw new Error(`SVG still ${name} needs a viewBox${suggestion}`);
  }
  const nums=found[2].trim().split(/[\s,]+/).map(Number);
  need(nums.length===4&&nums.every(finite)&&nums[2]>0&&nums[3]>0,
    `SVG still ${name} has an invalid viewBox`);
  for(const [label,pattern] of [
    ['script',/<script\b|\bon\w+\s*=/i],['foreignObject',/<foreignObject\b/i],
    ['animation',/<animate(?:Motion|Transform)?\b|<set\b|@keyframes|\b(?:animation|transition)(?:-[\w-]+)?\s*:/i]])
    need(!pattern.test(source),`SVG still ${name} contains ${label}`);
  for(const match of source.matchAll(/\b(?:xlink:)?href\s*=\s*(?:(["'])(.*?)\1|([^\s>]+))/gi))
    need((match[2]??match[3]).trim().startsWith('#'),`SVG still ${name} contains external href`);
  for(const match of source.matchAll(/\burl\(([^)]*)\)/gi)){
    const target=match[1].trim().replace(/^(["'])(.*)\1$/,'$2').trim();
    need(target.startsWith('#'),`SVG still ${name} contains external href`);
  }
  need(!/@import\b/i.test(source),`SVG still ${name} contains external href`);
  return {width:nums[2],height:nums[3],viewBox:nums};
}
function committed(root,path){
  const rel=relative(root,path);
  try{
    execFileSync('git',['ls-files','--error-unmatch','--',rel],{cwd:root,stdio:'ignore'});
    execFileSync('git',['diff','--quiet','HEAD','--',rel],{cwd:root,stdio:'ignore'});
    return true;
  }catch{return false;}
}
function clipTimestamps(frames,name,stream){
  const base=/^(\d+)\/(\d+)$/.exec(stream.time_base??'');
  need(base&&Number(base[1])>0&&Number(base[2])>0,
    `Clip ${name} has no usable frame timestamps; re-encode it`);
  const seconds=Number(base[1])/Number(base[2]);
  const raw=frames.map(f=>Number(f.best_effort_timestamp));
  need(raw.every((t,i)=>Number.isFinite(t)&&fSafe(frames[i].best_effort_timestamp)),
    `Clip ${name} has no usable frame timestamps; re-encode it`);
  const times=raw.map(t=>(t-raw[0])*seconds);
  need(times.length>0&&times.every(finite)&&times.every((t,i)=>i===0||t>times[i-1]),
    `Clip ${name} has no usable frame timestamps; re-encode it`);
  return {times:times.map(t=>t-times[0]),seconds};
}
const fSafe=value=>(typeof value==='number'||typeof value==='string')&&Number.isSafeInteger(Number(value));
export function inspectClipProbe(data,name){
  const stream=data.streams?.[0];
  need(['h264','hevc','vp8','vp9','av1'].includes(stream?.codec_name),`Unsupported clip codec: ${name}`);
  need(['progressive','unknown',undefined].includes(stream.field_order)&&
    !(data.frames??[]).some(f=>f.interlaced_frame===1),`Clip ${name} is interlaced; deinterlace it deliberately first`);
  need(['1:1','N/A',undefined].includes(stream.sample_aspect_ratio),`Clip ${name} has non-square pixels`);
  need(!stream.tags?.rotate&&!stream.side_data_list?.some(x=>Number(x.rotation)),`Clip ${name} has a rotation tag`);
  const frames=data.frames??[],{times:timestamps,seconds}=clipTimestamps(frames,name,stream);
  const final=Number(frames.at(-1)?.pkt_duration)*seconds,
    prior=timestamps.length>1?timestamps.at(-1)-timestamps.at(-2):NaN;
  const end=timestamps.at(-1)+(finite(final)&&final>0?final:prior);
  need(finite(end)&&end>timestamps.at(-1),`Clip ${name} has no usable frame timestamps; re-encode it`);
  const rate=stream.avg_frame_rate?.split('/').map(Number),averageRate=rate?.length===2&&rate[1]?rate[0]/rate[1]:timestamps.length/end;
  return {codec:stream.codec_name,width:stream.width,height:stream.height,
    timestamps,end,averageRate,frameCount:timestamps.length,audio:'not played'};
}
// Probe every still and clip the source names: paths inside the project,
// formats, sizes, timestamps, hashes and committed status.
async function probeMedia(e){
  const root=e.paths.repository,base=sourceBase(e),result={stills:{},clips:{}};
  for(const [kind,map] of [['still',e.stills??{}],['clip',e.clips??{}]])for(const [name,entry] of Object.entries(map)){
    validateEntry(entry,name,kind);
    const ext=extname(entry.file).toLowerCase();
    need((kind==='still'?['.png','.jpg','.jpeg','.webp','.svg']:['.mp4','.webm']).includes(ext),
      `Unsupported ${kind} extension: ${name}`);
    const file=await realpath(resolve(base,entry.file));
    need(inside(root,file),`${kind[0].toUpperCase()+kind.slice(1)} ${name} is outside the project repository`);
    const info={file,path:relative(root,file),sha256:await fileHash(file),committed:committed(root,file),
      credit:entry.credit??null,rights:entry.rights??null,upscale:entry.upscale??1};
    if(kind==='still'){
      if(ext==='.svg')Object.assign(info,{format:'svg',...svgSize(await readFile(file,'utf8'),name)});
      else{
        const data=await probe(file,['-count_frames','-select_streams','v:0','-show_streams']);
        const stream=data.streams?.[0],expected=ext==='.png'?'png':ext==='.webp'?'webp':'mjpeg';
        need(stream?.codec_name===expected&&Number(stream.nb_read_frames)===1,
          `Still ${name} is not a single PNG, JPEG or WebP picture`);
        Object.assign(info,{format:ext.slice(1),width:stream.width,height:stream.height});
      }
      result.stills[name]=info;
    }else{
      const data=await probe(file,['-show_streams','-show_frames','-select_streams','v:0']);
      Object.assign(info,{format:ext.slice(1),...inspectClipProbe(data,name)});
      result.clips[name]=info;
    }
  }
  return result;
}
// A movie's media, whose geometry is checked against the slot's box the
// stage reports (design D8).
export async function loadPictures(e){
  e.pictureMedia=await probeMedia(e);
  return e.pictureMedia;
}

// How much a picture drawn at `drawn` CSS pixels wide from a source `natural`
// pixels wide is enlarged at output width `outputWidth` for a page `width` wide.
export const drawnEnlargement=(drawnWidth,naturalWidth,pageWidth,outputWidth)=>drawnWidth/naturalWidth*(outputWidth/pageWidth);
const ffmpegVersion=async()=>(await command('ffmpeg',['-version'])).split('\n')[0];
// Decode each clip's frames the film shows, once, into the build directory.
// `uses` are [{name, inPoint, span}] (span includes a transition's continuation).
export async function extractClips(e,uses){
  if(!Object.keys(e.pictureMedia?.clips??{}).length)return;
  const version=await ffmpegVersion();
  for(const [name,media] of Object.entries(e.pictureMedia?.clips??{})){
    const ranges=uses.filter(u=>u.name===name).map(u=>[clipFrameAt(media.timestamps,u.inPoint),clipFrameBefore(media.timestamps,u.inPoint+u.span)]);
    if(!ranges.length)continue;
    const start=Math.min(...ranges.map(x=>x[0])),end=Math.max(...ranges.map(x=>x[1]));
    const filter=`select=between(n\\,${start}\\,${end})`,args=['-i',media.file,'-vf',filter,'-vsync','0'];
    const key=hash(JSON.stringify({sha256:media.sha256,start,end,args,version}));
    const dir=resolve(e.paths.build,'clips',key.slice(0,16));await mkdir(dir,{recursive:true});
    const record=resolve(dir,'index.json');let index;
    try{index=JSON.parse(await readFile(record,'utf8'));}catch(error){if(error.code!=='ENOENT')throw error;}
    const listed=Array.from({length:end-start+1},(_,i)=>start+i);
    const complete=index?.key===key&&JSON.stringify(index.frames)===JSON.stringify(listed)&&
      (await Promise.all(listed.map(n=>stat(resolve(dir,`${String(n).padStart(6,'0')}.png`)).then(x=>x.size>0).catch(()=>false)))).every(Boolean);
    if(!complete){
      await command('ffmpeg',['-y','-v','error',...args,'-start_number',String(start),resolve(dir,'%06d.png')]);
      const files=(await readdir(dir)).filter(x=>x.endsWith('.png'));
      need(files.length===listed.length,`Clip ${name} decoded ${files.length} frames where ${listed.length} were listed; re-encode it`);
      index={key,frames:listed,ffmpegVersion:version};await json(record,index);
    }
    media.extraction={key,dir,start,end,ffmpegVersion:version,frames:listed};
  }
}
