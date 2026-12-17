'use strict';
(() => {
const d=window.STORY;
const el=id=>document.getElementById(id);
const all=(s,base=document)=>Array.from(base.querySelectorAll(s));
const set=(id,t)=>el(id).textContent=t;
const url=k=>{if(!d.files[k])throw Error("Missing asset: "+k);return d.files[k]};
const pic=(id,k)=>{el(id).src=url(k)};
const mark=(box,key,value)=>all('button',el(box)).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[key]===String(value))));
const listen=(selector,attr,fn)=>all(selector).forEach(b=>b.addEventListener('click',()=>fn(b.dataset[attr])));
const pad=n=>String(n).padStart(2,'0');
const btn=(text,action)=>{const b=document.createElement('button');b.textContent=text;b.onclick=action;return b};
const photo=(k,alt)=>{const img=new Image();img.alt=alt;img.src=url(k);img.draggable=false;return img};
const sections=all('main>section'),dialog=el('pop'),panel=el('scriptPanel'),content=el('popContent');
const hasSpeech=d.notes?.length===sections.length;
el('speech').hidden=!hasSpeech;
const pages={
 frames:['原片参考','145 张逐秒截帧','villa-concept/方案A/原片参考/index.html'],
 plans:['原片层级校准稿','分层示意与空间关系','villa-concept/方案A/原片层级校准稿/index.html'],
 catalog:['物品图册','全屋主件、随件与空间参考','catalog/index.html'],
 generated:['AI 补图与实拍对照','74 项主件','catalog/generated.html'],
 models:['一层模型库','27 件主件和四组试排','catalog/models.html'],
 chair:['G020 弧背餐椅','可实时旋转的三维模型','catalog/models.html#G020'],
 walk:['运镜复核','对照相机坐标、灰模和成片','renders/ground-walk-v2/index.html']
};
const lastPage=sections.length-1;
let page=0,example='G020';
document.body.classList.toggle('portable',d.portable);
all('[data-img]').forEach(img=>{img.src=url(img.dataset.img)});
function pop(title,wide=false){
 if(page===routePage&&!dialog.open){resumeOnClose=!walk.paused;walk.pause()}
 if(page===lastPage&&!dialog.open){continueTour=!clockFilm.paused;pauseTour()}
 releaseLayer();set('popTitle',title);dialog.classList.remove('gallery-detail','mesh-detail','concept-lightbox');content.replaceChildren();dialog.classList.toggle('wide',wide);
 if(!dialog.open)dialog.showModal();
 dialog.scrollTop=0;
}
function close(){releaseLayer();dialog.close();content.replaceChildren()}
el('closePop').onclick=close;dialog.onclose=()=>{if(!dialog.open){if(!activeLayer?.small)releaseLayer();content.replaceChildren()}};
dialog.onclick=e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close()}};
function embed(title,path){
 pop(title,true);const frame=document.createElement('iframe');frame.title=title;frame.allowFullscreen=true;
 frame.src=path;content.append(frame);
}
listen('[data-page]','page',k=>embed(pages[k][0],pages[k][2]));
el('resources').onclick=()=>{
 pop('深入查看原项目');
 for(const [t,n,file] of Object.values(pages)){
  const b=btn(t,()=>embed(t,file));b.className='resource';
  const p=document.createElement('small');p.textContent=n+'　↗';b.append(p);content.append(b);
 }
};
const original=el('sourceFilm');
el('original').href=d.source;
set('original','原作者　@'+d.author+' ↗');
original.poster=url('f0');
original.muted=true;
const seek=el('sourceSeek');
let scrubbing=false,resumeAfterSeek=false;
function mediaTime(seconds){
 const s=Math.floor(seconds);
 return pad(Math.floor(s/60))+':'+pad(s%60)
}
function paintProgress(t){
 const duration=original.duration;
 if(!(duration>0&&Number.isFinite(duration)))return;
 const position=Math.max(0,Math.min(t,duration));
 const end=mediaTime(Math.round(duration));
 const now=position>=duration?end:mediaTime(position);
 seek.style.setProperty('--played',(100*position/duration)+'%');
 seek.setAttribute('aria-valuetext',now+' / '+end);
 set('sourceElapsed',now);set('sourceLength',end);
 if(!scrubbing)seek.value=position;
}
function updateDuration(){
 const duration=original.duration;
 seek.disabled=!Number.isFinite(duration)||duration<=0;
 if(!seek.disabled){seek.max=duration;paintProgress(original.currentTime)}
}
for(const name of ['loadedmetadata','durationchange'])original.addEventListener(name,updateDuration);
for(const name of ['timeupdate','seeked','ended'])original.addEventListener(name,()=>{
 if(!scrubbing)paintProgress(original.currentTime)
});
seek.addEventListener('pointerdown',e=>{
 if(!e.isPrimary||e.button!==0)return;
 scrubbing=true;resumeAfterSeek=!original.paused;
 original.pause()
});
seek.addEventListener('input',()=>{
 original.currentTime=seek.valueAsNumber;paintProgress(seek.valueAsNumber)
});
function releaseSeek(){
 if(!scrubbing)return;
 scrubbing=false;
 paintProgress(original.currentTime);
 if(resumeAfterSeek&&page===0&&original.currentTime<original.duration)startSource();
 resumeAfterSeek=false
}
for(const name of ['pointerup','pointercancel','blur'])window.addEventListener(name,releaseSeek);
function syncSource(){
 const playing=!original.paused&&!original.ended;
 const label=playing?'暂停原片':original.ended?'重新播放':original.currentTime>0?'继续播放':'播放原片';
 set('sourcePlayLabel',label);
 el('sourceHit').setAttribute('aria-label',label);
 el('sourceHit').classList.toggle('hasFrame',playing||(!original.ended&&original.currentTime>0));
 el('playGlyph').setAttribute('d',playing?'M5 4H10V20H5Z M14 4H19V20H14Z':'M6 3L21 12 6 21Z');
 const sound=original.muted?'开启原声':'关闭原声';
 el('sourceSound').setAttribute('aria-label',sound);el('sourceSound').title=sound;
 el('soundGlyph').setAttribute('d',original.muted?'m16 10 5 5m0-5-5 5':'M16 9a4.3 4.3 0 0 1 0 6M19 5.5a9 9 0 0 1 0 13');
}
function startSource(restart=false){
 if(page!==0)return;
 if(!original.hasAttribute('src'))original.src=filmSrc('original');
 if(restart||original.ended)original.currentTime=0;
 original.play().catch(()=>syncSource());
}
function toggleSource(){
 if(original.paused||original.ended)startSource();else original.pause()
}
for(const event of ['play','pause','ended','volumechange','loadedmetadata','seeked'])original.addEventListener(event,syncSource);
original.onplaying=()=>{if(page!==0)original.pause();el('sourceError').hidden=true};
original.onerror=()=>{el('sourceError').hidden=false;set('sourceError','浏览器无法播放原片，可点作者名查看原帖。');syncSource()};
el('sourceHit').onclick=el('sourcePlay').onclick=toggleSource;
el('sourceRestart').onclick=()=>{startSource(true);el('sourceRestart').blur()};
el('sourceSound').onclick=()=>{original.muted=!original.muted;if(!original.muted&&original.paused)startSource();el('sourceSound').blur()};
// Chapter 02 is a board of floor concepts. The 3D tour is available from assembly.
const levels=d.concepts;
let activeFloor=-1,artPage=0;
const floorTabs=el('levels'),conceptBody=el('conceptBody');
function conceptImage(src,alt){
 const img=photo(src,alt);img.decoding='async';return img
}
function showConceptImage(floor,position){
 const rec=levels[floor],plates=[{img:rec.plan,title:rec.type},...rec.art];
 if(floor===0)plates.push({img:'groundDiagram',title:'一层平面标注图'});
 const selected=plates[position];
 pop(rec.name+'　'+selected.title,true);
 dialog.classList.add('concept-lightbox');
 const img=conceptImage(selected.img,selected.title);
 const main=make('div','concept-full');
 main.append(img);content.append(main);
 const row=make('div','gallery-pager');
 const moveBy=step=>showConceptImage(floor,(position+step+plates.length)%plates.length);
 const prev=btn('← 上一张',()=>moveBy(-1)),next=btn('下一张 →',()=>moveBy(1));
 prev.id='conceptPrev';next.id='conceptNext';
 row.append(prev,make('span','small',position+1+' / '+plates.length+'　概念推定'),next);
 content.append(row)
}
function planImage(floor){
 const rec=levels[floor],frame=make('div','plan-art');
 frame.append(conceptImage(rec.plan,rec.type));return frame
}
function floorPreview(floor){
 const rec=levels[floor],card=btn('',()=>showLevel(floor));
 card.className='level-preview';card.dataset.floor=floor;
 card.setAttribute('aria-label','展开'+rec.name+'的俯视图和概念图');
 const name=make('span','level-name');
 name.append(make('b','',rec.name),make('span','','↗'));
 const strip=make('div','level-strip');
 rec.art.slice(0,3).forEach(art=>strip.append(conceptImage(art.img,art.title)));
 card.append(name,planImage(floor),strip);return card
}
function floorDetail(floor){
 const rec=levels[floor];
 const plan=btn('',()=>showConceptImage(floor,0));plan.className='level-plate floor-focus';
 const label=make('span','plate-label');label.append(make('b','',rec.type),make('span','','放大 ↗'));
 plan.append(planImage(floor),label);conceptBody.append(plan);
 const perPage=3,offset=artPage*perPage;
 const art=make('div','level-interiors');
 const batch=rec.art.slice(offset,offset+perPage);
 art.style.setProperty('--art-count',batch.length);
 batch.forEach((a,i)=>{
  const b=btn('',()=>showConceptImage(floor,offset+i+1));b.className='level-plate';
  const frame=make('div','interior-art');
  frame.append(conceptImage(a.img,a.title));const caption=make('span','plate-label');caption.append(make('b','',a.title),make('span','','↗'));
  b.append(frame,caption);art.append(b)
 });
 conceptBody.append(art);
 const help=el('levelHelp');
 if(rec.art.length>perPage){
  const change=btn(artPage?'上一组概念图 ←':'更多概念图 →',()=>showLevel(floor,artPage?0:1));
  change.className='textlink';help.replaceChildren(change);
  if(floor===0){
   const labels=btn('查看平面标注 ↗',()=>showConceptImage(0,rec.art.length+1));
   labels.className='textlink';help.prepend(labels)
  }
 }else help.textContent='点图放大查看'
}
function showLevel(floor=-1,group=0){
 activeFloor=floor;artPage=group;
 const overview=floor<0;
 set('conceptTitle',overview?'分层概念图':levels[floor].name);
 mark('levels','level',floor);
 conceptBody.className=overview?'concept-overview':floor===0?'concept-detail ground-level':'concept-detail';
 conceptBody.replaceChildren();
 if(overview){
  levels.forEach((_,i)=>conceptBody.append(floorPreview(i)));
  set('levelNote','我把 22 个关键视角按楼层归类，用 AI 画出俯视图和室内概念图。');
  set('levelHelp','点选楼层展开查看')
 }else{
  floorDetail(floor);set('levelNote',levels[floor].note)
 }
}
function initLevels(){
 ['全屋',...levels.map(m=>m.name)].forEach((name,i)=>{
  const t=btn(name,()=>showLevel(i-1));t.dataset.level=i-1;t.setAttribute('aria-controls','conceptBody');floorTabs.append(t)
 });
 showLevel()
}

const cameras=d.space,pano=el('roomPano'),panoDialog=el('assemblyPano');
let chosen=0,pan=0,panDrag=null,renderer=null,requestId=0;
function buildSpots(){
 cameras.forEach((c,i)=>{
  const tab=btn(c.name,()=>selectSpot(i));tab.dataset.spot=i;el('spots').append(tab)
 })
}
el('openPanorama').onclick=()=>{
 const i=cameras.findIndex(c=>c.name===activeRoom);
 panoDialog.showModal();selectSpot(i<0?0:i)
};
el('endPano').onclick=()=>panoDialog.close();
panoDialog.addEventListener('close',()=>{requestId++;panDrag=null});
function createProjection(){
 const gl=pano.getContext('webgl',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!gl||gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096)return null;
 // Map rays through a rectilinear lens to a full equirectangular Cycles panorama.
 const program=gl.createProgram();
 const shader=(type,src)=>{
  const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(sh));
  gl.attachShader(program,sh);gl.deleteShader(sh)
 };
 shader(gl.VERTEX_SHADER,'attribute vec2 position; varying vec2 uv; void main(){ uv=position; gl_Position=vec4(position,0.,1.); }');
 shader(gl.FRAGMENT_SHADER,`
 precision highp float;
 varying vec2 uv;
 uniform sampler2D image;
 uniform float yaw;
 uniform float shift;
 uniform float slope;
 void main(){
   vec2 v=vec2(uv.x, uv.y*0.5625+shift*2.0)*slope;
   float u=(yaw+atan(v.x))/6.28318530718+0.5;
   float t=0.5-atan(v.y,sqrt(1.0+v.x*v.x))/3.14159265359;
   gl_FragColor=texture2D(image,vec2(u,t));
 }`);
 gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 const position=gl.getAttribLocation(program,'position');
 gl.enableVertexAttribArray(position);gl.vertexAttribPointer(position,2,gl.FLOAT,false,0,0);
 gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const setFloat=(key,v)=>gl.uniform1f(gl.getUniformLocation(program,key),v);
 return {
   upload(img,c){
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);
    setFloat('slope',18/c.lens);setFloat('shift',c.shift)
   },
   draw(){
    const width=Math.min(1920,Math.max(640,Math.round(el('spaceResult').clientWidth*devicePixelRatio)));
    if(pano.width!==width){pano.width=width;pano.height=Math.round(width*9/16)}
    gl.viewport(0,0,pano.width,pano.height);setFloat('yaw',pan);
    gl.drawArrays(gl.TRIANGLES,0,3)
   }
 }
}
function rotateRoom(rad){
 pan=rad;
 const offset=Math.atan2(Math.sin(pan),Math.cos(pan));
 const c=cameras[chosen],rotated=Math.abs(offset)>.01;
 const caption=rotated?c.name+'　向'+(offset<0?'左':'右')+Math.round(Math.abs(offset)*180/Math.PI)+'°':c.view;
 if(el('viewLabel').textContent!==caption)set('viewLabel',caption);
 if(renderer&&!pano.hidden)renderer.draw();
 el('recenter').hidden=pano.hidden||!rotated
}
function fixedView(){
 pano.hidden=true;el('recenter').hidden=true;
 set('spotHint','切换机位查看陈设');
 rotateRoom(0)
}
function selectSpot(i){
 const token=++requestId;
 chosen=i;panDrag=null;
 const c=cameras[i];
 pic('roomStill',c.img);
 el('roomStill').alt=c.view;
 set('viewLabel',c.view);
 all('[data-spot]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.spot===String(i))));
 fixedView();
 if(!panoDialog.open||!d.panoramas[c.id])return;
 try{renderer=renderer||createProjection()}catch(e){renderer=null}
 if(!renderer)return;
 const image=new Image();
 image.onload=()=>{
  if(token!==requestId||!panoDialog.open)return;
  try{
   renderer.upload(image,c);pano.hidden=false;rotateRoom(0);
   set('spotHint','左右拖动环看')
  }catch(e){fixedView()}
 };
 image.src=d.panoramas[c.id]
}
pano.addEventListener('webglcontextlost',e=>{e.preventDefault();renderer=null;fixedView()});
pano.addEventListener('webglcontextrestored',()=>{if(panoDialog.open)selectSpot(chosen)});
pano.onpointerdown=e=>{
 if(!e.isPrimary||e.button!==0)return;
 panDrag={x:e.clientX,start:pan,slope:18/cameras[chosen].lens};
 pano.setPointerCapture(e.pointerId)
};
pano.onpointermove=e=>{
 if(!panDrag)return;
 const center=pano.getBoundingClientRect().left+pano.clientWidth/2;
 const angle=x=>Math.atan((x-center)*2*panDrag.slope/pano.clientWidth);
 rotateRoom(panDrag.start+angle(panDrag.x)-angle(e.clientX))
};
pano.onpointerup=pano.onpointercancel=pano.onlostpointercapture=()=>panDrag=null;
el('recenter').onclick=()=>rotateRoom(0);
new ResizeObserver(()=>{if(panoDialog.open&&renderer&&!pano.hidden)renderer.draw()}).observe(el('spaceResult'));
// One continuous catalog. The three floor links jump to a row without hiding other objects.
const gallery=el('galleryScroll'),grid=el('galleryGrid');
const entries=Object.keys(d.prompts),floors=[...new Set(entries.map(id=>d.prompts[id].floor))];
const floorGroups=[],galleryCards=[];
const briefs={
 G020:'图一看椅背，图二看布纹和弧度，图三看腿架。只补齐被挡住的部分。保留靠背和坐垫间的缝隙，金属后腿沿椅背外侧上伸。',
 G008:'左边是镜中倒影，只生成一张凳子。保留拱形缺口和圆润的厚腿，从略高的斜前方观察，去掉门框和墙面。',
 G055:'第一张确定低矮的体量，第二张看侧面塌陷和边缘的细滚边。只保留软垫本体，移除小桌、地毯和书架。'
};
function make(tag,css,text){
 const node=document.createElement(tag);
 if(css)node.className=css;
 if(text!==undefined)node.textContent=text;
 return node
}
function initGallery(){
 for(const name of floors){
  const keys=entries.filter(k=>d.prompts[k].floor===name);
  const group=make('div','gallery-group');group.setAttribute('role','group');group.setAttribute('aria-label',name);
  const jump=btn(name,()=>{
   gallery.scrollTop+=group.getBoundingClientRect().top-gallery.getBoundingClientRect().top-2;
   refRail.update()
  });
  jump.append(make('span','',keys.length));jump.setAttribute('aria-controls','galleryScroll');
  el('floorJumps').append(jump);floorGroups.push({group,jump});grid.append(group);
  for(const key of keys){
   const rec=d.prompts[key],card=btn('',()=>showReference(key));
   card.className='gallery-item';card.dataset.key=key;card.setAttribute('aria-haspopup','dialog');
   card.setAttribute('aria-label',key+' '+rec.name+'，查看原片和补图');
   const wrap=make('span','gallery-pic'),img=photo(rec.thumb,rec.name);
   img.decoding='async';wrap.append(img);card.append(wrap,make('span','label',rec.name));
   group.append(card);galleryCards.push(card)
  }
 }
}
// Both catalogs retain independent scroll positions and share the same right-hand scroll control.
function bindRail(prefix,screen,visibleCards,groups=[]){
 const area=el(prefix+'Scroll'),track=el(prefix+'Rail'),thumb=el(prefix+'Thumb');
 let travel=0,limit=0,grab=null;
 function update(){
  if(page!==screen||!area.clientHeight)return;
  limit=Math.max(0,area.scrollHeight-area.clientHeight);
  const h=track.clientHeight,thumbH=Math.min(h,Math.max(38,h*area.clientHeight/area.scrollHeight));
  travel=h-thumbH;
  const part=limit?Math.min(1,Math.max(0,area.scrollTop/limit)):0;
  track.style.visibility=limit?'visible':'hidden';
  thumb.style.height=thumbH+'px';thumb.style.transform='translateY('+part*travel+'px)';
  track.setAttribute('aria-valuenow',Math.round(part*100));
  const viewport=area.getBoundingClientRect(),cards=visibleCards();
  let active=0,first=0,last=0;
  groups.forEach(({group},i)=>{if(group.getBoundingClientRect().top<=viewport.top+6)active=i});
  if(part>=.999&&limit)active=groups.length-1;
  groups.forEach(({jump},i)=>{if(i===active)jump.setAttribute('aria-current','location');else jump.removeAttribute('aria-current')});
  cards.forEach((node,i)=>{
   const r=node.getBoundingClientRect();
   if(r.bottom>viewport.top+3&&r.top<viewport.bottom-3){if(!first)first=i+1;last=i+1}
  });
  set(prefix+'Position',first+'–'+last+' / '+cards.length)
 }
 function move(y){
  if(travel<=0||grab===null)return;
  area.scrollTop=Math.min(1,Math.max(0,(y-track.getBoundingClientRect().top-grab)/travel))*limit;
  update()
 }
 track.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  e.preventDefault();update();
  const rect=thumb.getBoundingClientRect();
  grab=e.clientY>=rect.top&&e.clientY<=rect.bottom?e.clientY-rect.top:rect.height/2;
  track.setPointerCapture(e.pointerId);move(e.clientY)
 };
 track.onpointermove=e=>{if(grab!==null)move(e.clientY)};
 track.onpointerup=track.onpointercancel=track.onlostpointercapture=()=>grab=null;
 track.addEventListener('wheel',e=>{
  e.preventDefault();area.scrollTop+=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?area.clientHeight:1);update()
 },{passive:false});
 area.addEventListener('scroll',update,{passive:true});
 window.addEventListener('resize',update);
 const observer=new ResizeObserver(update);observer.observe(area);observer.observe(el(prefix+'Grid'));
 function onKey(e){
  const y=area.scrollTop,h=area.clientHeight*.88;
  const keys={ArrowUp:y-60,ArrowDown:y+60,PageUp:y-h,PageDown:y+h,Home:0,End:area.scrollHeight};
  if(!Object.hasOwn(keys,e.key))return false;
  e.preventDefault();area.scrollTop=keys[e.key];update();return true
 }
 return {update,onKey}
}
const refRail=bindRail('gallery',2,()=>galleryCards,floorGroups);
function showReference(key,expand=false){
 const rec=d.prompts[key],index=entries.indexOf(key);
 example=key;pop(key+'　'+rec.name);dialog.classList.add('gallery-detail');
 const pair=make('div','reference-pair'),hero=make('figure','detail-hero'),image=make('div'),caption=make('figcaption');
 const big=photo(rec.pic,'AI 补图，'+rec.name);
 image.append(big);caption.append(make('b','','AI 单品补图'),make('span','',rec.floor+'　'+rec.room));hero.append(image,caption);
 const info=make('div','detail-info'),refs=make('div','detail-refs');
 refs.style.setProperty('--refs',rec.crops.length);
 const labels={G020:['椅背','布纹','腿架'],G008:['侧面','轮廓','远景'],G055:['正面','侧影']};
 rec.crops.forEach(({img,t},i)=>{
  const f=make('figure'),v=make('div');
  const extra=labels[key]?.[i]||'';
  v.append(photo(img,t+' '+rec.name+extra+'实拍局部'));
  f.append(v,make('figcaption','',t+(extra?'　'+extra:'')));refs.append(f)
 });
 info.append(make('h3','','原片局部'),refs,make('h3','',briefs[key]?'我给 AI 的要求':'造型要点'),
  make('p','',briefs[key]||rec.brief),make('p','detail-note',rec.note));
 pair.append(hero,info);
 const english=make('details','detail-prompt'),summary=make('summary','','查看原始英文提示词');
 english.append(summary,make('p','promptText',rec.prompt));english.open=expand;
 english.ontoggle=()=>{summary.textContent=english.open?'收起原始英文提示词':'查看原始英文提示词'};
 const pager=make('div','gallery-pager');
 const back=btn('← 上一件',()=>showReference(entries[index-1]));
 const next=btn('下一件 →',()=>showReference(entries[index+1]));
 back.disabled=index===0;next.disabled=index===entries.length-1;
 pager.append(back,make('span','small',String(index+1)+' / '+entries.length),next);
 content.append(pair,english,pager);
 dialog.scrollTop=0;
 if(expand)dialog.scrollTop=english.offsetTop-dialog.querySelector('.popBar').offsetHeight-12;
}
// Each card starts with a Cycles preview. Load actual geometry on a drag or click,
// so the grid needs only one active WebGL viewer, even with all 27 cards visible.
const modelGrid=el('modelGrid'),modelScroller=el('modelScroll');
const zones=['餐厨','玄关','阅读角','后院'];
const models=[...d.library].sort((a,b)=>zones.indexOf(a.room)-zones.indexOf(b.room)||
 Number(b.id==='G020')-Number(a.id==='G020')||a.id.localeCompare(b.id));
let visibleModels=models,modelCards=[],currentModel=null,currentIndex=0,activeLayer=null;
const modelRail=bindRail('model',3,()=>modelCards);
const waiting=new Map(),meshCache=new Map();
const orbitFor=m=>m.azimuth+'deg '+(90-m.elevation)+'deg auto';
function bytesFrom64(text){
 const chunks=[];
 for(let i=0;i<text.length;i+=524288){
  const s=text.slice(i,i+524288);
  chunks.push(typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(s):Uint8Array.from(atob(s),x=>x.charCodeAt(0)))
 }
 return chunks
}
// The model library exports one local script per GLB, which also works over file://.
window.showMesh=(id,base64)=>{
 const task=waiting.get(id);
 if(!task)return;
 try{task.resolve(new Blob(bytesFrom64(base64),{type:'model/gltf-binary'}))}
 catch(e){task.reject(e)}
 waiting.delete(id)
};
async function readMesh(m){
 if(d.portable){
  const src=url(m.id+'-geo');
  const raw=new Blob(bytesFrom64(src.slice(src.indexOf(',')+1)),{type:'model/gltf-binary'});
  if(!m.packed)return raw;
  const stream=raw.stream().pipeThrough(new DecompressionStream('gzip'));
  const buf=await new Response(stream).arrayBuffer();
  return new Blob([buf],{type:'model/gltf-binary'})
 }
 return new Promise((resolve,reject)=>{
  waiting.set(m.id,{resolve,reject});
  const script=document.createElement('script');
  script.src='catalog/viewer/mesh/'+m.id+'.js';
  const failed=()=>{waiting.delete(m.id);script.remove();reject(new Error('Cannot read '+m.id))};
  script.onerror=failed;
  script.onload=()=>{if(waiting.has(m.id))failed();else script.remove()};
  document.head.append(script)
 })
}
function assetUrl(m){
 if(meshCache.has(m.id)){
  const pending=meshCache.get(m.id);meshCache.delete(m.id);meshCache.set(m.id,pending);return pending
 }
 const promise=readMesh(m).then(blob=>URL.createObjectURL(blob)).catch(e=>{
  if(meshCache.get(m.id)===promise)meshCache.delete(m.id);throw e
 });
 meshCache.set(m.id,promise);
 while(meshCache.size>3){
  const oldest=meshCache.keys().next().value;
  const expired=meshCache.get(oldest);meshCache.delete(oldest);
  expired.then(v=>URL.revokeObjectURL(v)).catch(()=>{})
 }
 return promise
}
function releaseLayer(){
 if(!activeLayer)return;
 const prev=activeLayer;activeLayer=null;
 prev.node?.remove();prev.status?.remove();prev.root.classList.remove('loaded3d','waiting3d');
 delete prev.root.dataset.ready
}
function showMeshIn(root,m,small=false,orbit=orbitFor(m)){
 releaseLayer();
 const status=make('span','mesh-state','载入三维模型…');
 root.append(status);root.classList.add('waiting3d');
 const token={root,status,m,small,node:null};activeLayer=token;
 const fail=()=>{
  if(activeLayer!==token)return;
  token.node?.remove();token.node=null;
  root.classList.remove('loaded3d','waiting3d');
  status.textContent=small?'点击查看多角度图':'三维预览不可用，已显示模型主视图';
  if(!small)all('.orbit-controls button',dialog).forEach(b=>b.disabled=true)
 };
 const Viewer=customElements.get('model-viewer');
 if(!Viewer){fail();return token}
 Viewer.modelCacheSize=2;
 const mv=document.createElement('model-viewer');token.node=mv;
 const flat=['G005','G021','G038','G054','G086'].includes(m.id);
 for(const [name,value] of Object.entries({'interaction-prompt':'none','shadow-intensity':flat?'0':'.84','shadow-softness':'.87',exposure:'1.01','tone-mapping':'neutral','camera-orbit':orbit,'field-of-view':'31deg',alt:m.name,loading:'eager',reveal:'auto','touch-action':'pan-y'}))mv.setAttribute(name,value);
 if(!small)mv.setAttribute('camera-controls','');
 mv.addEventListener('error',fail,{once:true});
 mv.addEventListener('load',()=>{
  if(activeLayer!==token)return;
  root.classList.remove('waiting3d');root.dataset.ready=m.id;status.remove();
  mv.jumpCameraToGoal();
  // A background tab may load its mesh before WebGL presents its first frame.
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
   if(activeLayer===token&&mv.isConnected)root.classList.add('loaded3d')
  }));
  if(!small)all('.orbit-controls button',dialog).forEach(b=>b.disabled=false)
 },{once:true});
 root.append(mv);
 assetUrl(m).then(source=>{if(activeLayer===token)mv.src=source}).catch(fail);
 return token
}
function bindTurn(card,surface,m){
 let gesture=null,skipClick=false,az=m.azimuth,polar=90-m.elevation;
 card.onpointerdown=e=>{
  if(e.button!==0||!e.isPrimary||!surface.contains(e.target))return;
  skipClick=false;
  gesture={x:e.clientX,y:e.clientY,az,polar,drag:false};
  card.setPointerCapture(e.pointerId)
 };
 card.onpointermove=e=>{
  if(!gesture)return;
  const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
  if(!gesture.drag){
   if(Math.hypot(dx,dy)<5)return;
   if(e.pointerType==='touch'&&Math.abs(dy)>Math.abs(dx)){gesture=null;return}
   gesture.drag=true;skipClick=true;
   if(activeLayer?.root!==surface)showMeshIn(surface,m,true);
  }
  az=gesture.az-dx*220/surface.clientWidth;
  polar=Math.min(165,Math.max(9,gesture.polar-dy*110/surface.clientHeight));
  if(activeLayer?.root===surface&&activeLayer.node){
   activeLayer.node.cameraOrbit=az+'deg '+polar+'deg auto'
  }
 };
 card.onpointerup=card.onpointercancel=card.onlostpointercapture=()=>{gesture=null};
 card.onclick=e=>{
  if(skipClick&&e.detail){skipClick=false;return}
  showModel(m,visibleModels)
 }
}
function setLargeTiles(large){
 el('model').classList.toggle('model-large',large);
 el('modelLayout').setAttribute('aria-pressed',String(large));
 set('modelLayout',large?'查看全览':'大图浏览');
 modelScroller.scrollTop=0;modelRail.update()
}
el('modelLayout').onclick=()=>setLargeTiles(!el('model').classList.contains('model-large'));
function filterModels(zone){
 el('model').classList.toggle('filtered',zone!=='全部');
 if(activeLayer?.small)releaseLayer();
 visibleModels=zone==='全部'?models:models.filter(m=>m.room===zone);
 all('#modelRooms button').forEach(b=>{
  if(b.dataset.zone===zone)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current')
 });
 modelCards=visibleModels.map(m=>{
  const card=make('button','gallery-item mesh-tile');card.type='button';card.dataset.model=m.id;
  card.setAttribute('aria-label',m.id+' '+m.name+'，拖动旋转，点开放大');card.setAttribute('aria-haspopup','dialog');
  const surface=make('span','mesh-surface'),cover=photo(m.img,m.name+'模型渲染');
  cover.decoding='async';surface.append(cover);
  const cube=make('span','cube-label');
  cube.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M3 7 12 2l9 5v10l-9 5-9-5zM3 7l9 5 9-5m-9 5v10m-4.5-17.5 9 5"/></svg>';
  surface.append(cube);
  const title=make('span','mesh-label',m.name);
  const sub=make('span','mesh-meta');
  sub.append(make('span','',m.room),make('span','',m.id));
  card.append(surface,title,sub);bindTurn(card,surface,m);
  return card
 });
 modelGrid.replaceChildren(...modelCards);
 modelScroller.scrollTop=0;modelRail.update()
}
function initModels(){
 for(const zone of ['全部',...zones]){
  const jump=btn(zone,()=>filterModels(zone));jump.dataset.zone=zone;
  jump.append(make('span','',zone==='全部'?models.length:models.filter(m=>m.room===zone).length));
  jump.setAttribute('aria-controls','modelScroll');el('modelRooms').append(jump)
 }
 filterModels('全部')
}
function showModel(m,sequence=models){
 const fromTile=activeLayer?.small&&activeLayer.m.id===m.id&&activeLayer.node?.cameraOrbit;
 pop(m.id+'　'+m.name);
 dialog.classList.add('mesh-detail');
 currentModel=sequence;currentIndex=sequence.findIndex(a=>a.id===m.id);
 const pair=make('div','mesh-pair'),viewer=make('div','mesh-player'),tools=make('div','orbit-controls');
 const box=make('div','mesh-display'),still=photo(m.img,m.name+'主视图');
 box.append(still,tools);
 const auto=btn('自动旋转',()=>{
  const mv=activeLayer?.node;if(!mv)return;
  mv.autoRotateDelay=0;mv.autoRotate=!mv.autoRotate;
  auto.textContent=mv.autoRotate?'暂停旋转':'自动旋转'
 });
 const restore=btn('复位',()=>{
  const mv=activeLayer?.node;if(!mv)return;
  mv.autoRotate=false;auto.textContent='自动旋转';mv.cameraOrbit=orbitFor(m);
  mv.cameraTarget='auto auto auto';mv.fieldOfView='31deg';mv.resetTurntableRotation();mv.jumpCameraToGoal()
 });
 tools.append(auto,restore);
 const views=make('div','choice mesh-views');
 const options=[['mesh','360° 模型'],['front','主视图'],['side','侧上方'],['back','背面'],['ref','AI 补图']];
 if(m.views.draft)options.push(['draft','初稿']);
 const hint=make('p','mesh-info-text');
 function switchView(k,orbit){
  releaseLayer();tools.hidden=k!=='mesh';box.classList.toggle('ref-mode',k==='ref'||k==='draft');
  for(const node of views.children)node.setAttribute('aria-pressed',String(node.dataset.mode===k));
  still.src=url(k==='ref'?d.prompts[m.id].pic:k==='mesh'||k==='front'?m.img:m.views[k]);
  still.alt=m.name+' '+options.find(pair=>pair[0]===k)[1];
  if(k==='mesh'){
   auto.textContent='自动旋转';auto.disabled=true;restore.disabled=true;
   showMeshIn(box,m,false,orbit||orbitFor(m))
  }
  hint.textContent=k==='mesh'?'拖动旋转，滚轮或双指缩放':k==='draft'?'本地 Pixal3D 生成的四个角度初稿':k==='ref'?'AI 补全的单品参考图':'Blender 实体模型渲染'
 }
 for(const [k,label] of options){const b=btn(label,()=>switchView(k));b.dataset.mode=k;views.append(b)}
 viewer.append(box,views,hint);
 const facts=make('div','mesh-facts');
 facts.append(make('div','eyebrow',m.room+'　'+m.category),make('h3','',m.name),make('p','',m.notes));
 const dl=make('dl','mesh-spec');
 const details=[['制作方式',m.method],['估算宽深高',m.size.map(x=>(x*100).toFixed(1)).join(' × ')+' cm'],['场景数量',m.quantity],['模型结构',m.triangles.toLocaleString('zh-CN')+' 个三角面，'+m.objects+' 个网格'],['材质',m.materials+' 种'+(m.textures.length?'，'+m.textures.length+' 张贴图':'')]];
 if(Object.keys(m.parts).length)details.push(['随件',Object.keys(m.parts).join('、')]);
 for(const [label,value] of details)dl.append(make('dt','',label),make('dd','',value));
 facts.append(dl,make('p','small',m.note));
 if(m.id==='G020'){
  const detail=make('details','mesh-audit');detail.append(make('summary','','餐椅的生成与落地检查'),make('p','small','单次生成初稿用时 4 分 46 秒。保留软包轮廓，在 Blender 重做腿架、接圈和脚套。脚本逐只核对脚套最低点，离地面的偏差均小于 0.2 毫米。'));
  facts.append(detail)
 }
 const links=make('div','row mesh-links');
 const ref=btn('实拍与补图',()=>showReference(m.id));ref.className='textlink';links.append(ref);
 const scene=btn('查看组合',()=>{close();go(4);room(m.room)});scene.className='textlink';links.append(scene);
 if(!d.portable){
  for(const [label,file] of [['Blender ↓',m.source],['GLB ↓',m.model]]){
   const link=make('a','textlink',label);link.download=file;link.href=encodeURI(m.folder+'/'+file);links.append(link)
  }
 }
 facts.append(links);
 const pager=make('div','gallery-pager');
 const prev=btn('← 上一件',()=>stepModel(-1)),next=btn('下一件 →',()=>stepModel(1));
 prev.disabled=!currentIndex;next.disabled=currentIndex===sequence.length-1;
 pager.append(prev,make('span','small',(currentIndex+1)+' / '+sequence.length),next);
 pair.append(viewer,facts);content.append(pair,pager);dialog.scrollTop=0;
 switchView('mesh',fromTile)
}
function stepModel(delta){
 const next=currentModel?.[currentIndex+delta];
 if(next)showModel(next,currentModel)
}
const roomNotes={
 '俯视对照':'从上方对照两张图。电梯紧挨楼梯，入户门在底边中央，健身房占满右下角。',
 '过厅':'从楼梯旁回头看。图案门是电梯，咖啡柜旁是健身房入口。再往右，沿着换鞋凳就能看到入户门。',
 '玄关':'入户门移到中间，玄关柜随墙转了 90°。进门右侧的镜子里，能看见换鞋凳的倒影。',
 '阅读角':'原来左下角的入口并入阅读角。豆袋椅和装饰树摆上玻璃地面，矮书架靠外墙。',
 '楼梯与电梯':'我把电梯移到折返楼梯旁，保留原片里的图案门和呼梯面板。门朝向餐厅，前面留出通道。',
 '健身房':'我把力量器械和跑步机移进右下角的房间，让窗户沿外墙排开。画面最左边那台跑步机是镜中倒影。',
 '餐厨':'木餐桌的一端嵌入岛台，另一端由木板支撑。桌面和岛台有高差，四把椅子共用同一个模型。',
 '后院':'穿过餐桌旁的玻璃门就到了木平台。伞下三把折椅共用同一个模型，只有左边的一把带披毯。'
};
let activeRoom='俯视对照';
const plates=[{img:'concept-plan-0',view:'一层概念图'},{img:'assemblyPlan',view:'Blender 俯视渲染'},...cameras];
function showAssemblyPlate(i){
 const c=plates[i];
 pop(c.view,true);dialog.classList.add('concept-lightbox');
 const full=make('div','concept-full');
 full.append(photo(c.img,c.view));content.append(full);
 const row=make('div','gallery-pager'),step=n=>showAssemblyPlate((i+n+plates.length)%plates.length);
 const prev=btn('← 上一张',()=>step(-1)),next=btn('下一张 →',()=>step(1));
 prev.id='conceptPrev';next.id='conceptNext';
 row.append(prev,make('span','small',(i+1)+' / '+plates.length),next);content.append(row)
}
el('compareConcept').onclick=()=>showAssemblyPlate(0);
el('compareRender').onclick=()=>showAssemblyPlate(1);
el('enlargeRoom').onclick=()=>showAssemblyPlate(plates.findIndex(c=>c.name===activeRoom));
function thumb(m,caption){
 const b=btn('',()=>showModel(m));b.append(photo(m.img,m.name));b.setAttribute('aria-label','查看'+m.name);b.title=m.name;
 if(caption){const name=document.createElement('b'),n=document.createElement('small');name.textContent=m.name;n.textContent=m.id+'　'+m.room;b.append(name,n)}
 return b
}
function library(){
 pop('一层与后院的 27 件主件',true);const g=document.createElement('div');g.className='library';
 d.library.forEach(m=>g.append(thumb(m,true)));content.append(g)
}
el('allModels').onclick=library;
function room(name){
 const camera=cameras.find(c=>c.name===name);
 activeRoom=name;mark('rooms','room',name);
 el('planPair').hidden=!!camera;el('roomScene').hidden=!camera;
 set('roomNote',roomNotes[name]);
 if(!camera)return;
 pic('roomImage',camera.img);el('roomImage').alt=camera.view;
 const ms=d.library.filter(m=>m.room===name);
 set('roomCaption',camera.view);set('roomDetail',ms.length?ms.length+' 件主件':'Blender 渲染');
 el('thumbs').hidden=!ms.length;el('thumbs').replaceChildren(...ms.map(m=>thumb(m,false)));
}
listen('[data-room]','room',room);
function initMap(){
 el('map').innerHTML=d.svg;
 set('routeLength',d.motion.metres);set('tableGap',d.motion.table_cm);
 // Draw the track once. Vary its stroke offset using distance travelled, not elapsed time.
 const poly=d.route.map(p=>p[0]+','+p[1]).join(' ');
 el('route').setAttribute('points',poly);el('progress').setAttribute('points',poly);
 el('progress').setAttribute('stroke-dasharray',trackLength+' '+(trackLength+1));
}
const routePage=sections.findIndex(s=>s.id==='camera');
const walk=el('walkframe'),routeSeek=el('pathTime'),trackTimes=d.route;
const walkSeconds=trackTimes.length/30,distances=[0];
for(let i=1;i<trackTimes.length;i++){
 const a=trackTimes[i-1],b=trackTimes[i];
 distances.push(distances[i-1]+Math.hypot(b[0]-a[0],b[1]-a[1]))
}
const trackLength=distances.at(-1);
const landmarks=[[0,'入户玄关',0],[6,'阅读角',6],[9.3,'绕过桌尾',6],[10.7,'楼梯与电梯',11],[12.5,'咖啡柜',11],[13.8,'健身房',14],[16.6,'转向餐桌',14],[18,'餐桌与花束',18],[23.3,'岛台与窗景',18],[27.1,'走向后院',18],[28.4,'穿过玻璃门',32],[29.8,'后院',32]];
let routeRAF=0,lastStamp='',activeLandmark=-1,routeDragging=false,wasRunning=false,resumeOnClose=false;
walk.muted=true;walk.poster=url('poster');routeSeek.max=walkSeconds;
function path(time){
 const t=Math.max(0,Math.min(walkSeconds,Number(time)||0));
 // The camera samples are at 30 Hz, while the preview plays at 60 fps.
 const u=Math.min(trackTimes.length-1,t*30),i=Math.floor(u),j=Math.min(i+1,trackTimes.length-1);
 const mix=k=>trackTimes[i][k]+(trackTimes[j][k]-trackTimes[i][k])*(u-i);
 const distance=distances[i]+(distances[j]-distances[i])*(u-i);
 el('cursor').setAttribute('transform','translate('+mix(0)+' '+mix(1)+') rotate('+(-mix(3))+')');
 el('progress').setAttribute('stroke-dashoffset',trackLength-distance);
 if(!routeDragging)routeSeek.value=t;
 const stamp=mediaTime(t);
 if(stamp!==lastStamp){
  lastStamp=stamp;set('routeTime',stamp);set('routeCode',stamp);
  routeSeek.setAttribute('aria-valuetext',stamp+' / '+mediaTime(walkSeconds))
 }
 let station=0;
 while(station+1<landmarks.length&&landmarks[station+1][0]<=t)station++;
 if(station!==activeLandmark){
  activeLandmark=station;
  set('routeName',landmarks[station][1]);mark('routeJumps','t',landmarks[station][2])
 }
}
function paintWalk(){
 if(page===routePage&&!routeDragging)path(walk.currentTime)
}
function updateWalkButton(){
 const paused=walk.paused;
 set('routeAction',paused?'播放':'暂停');
 el('routeToggle').setAttribute('aria-label',paused?'播放运镜':'暂停运镜');
 el('routeHit').setAttribute('aria-label',paused?'播放运镜':'暂停运镜');
 el('routeGlyph').setAttribute('d',paused?'M6 3L21 12 6 21Z':'M5 4H10V20H5Z M14 4H19V20H14Z')
}
function tickWalk(){
 routeRAF=0;
 if(page!==routePage||walk.paused||walk.ended)return;
 paintWalk();routeRAF=requestAnimationFrame(tickWalk)
}
function playWalk(fromStart=false){
 if(page!==routePage||dialog.open)return;
 if(!walk.hasAttribute('src'))walk.src=filmSrc('walk');
 if(fromStart||walk.ended){walk.currentTime=0;path(0)}
 walk.play().catch(e=>{
  if(page!==routePage||e.name==='AbortError')return;
  updateWalkButton();set('routeName',e.name==='NotSupportedError'?'无法解码视频':'点击播放继续')
 })
}
function leaveWalk(){
 resumeOnClose=routeDragging=wasRunning=false;
 walk.pause();cancelAnimationFrame(routeRAF);routeRAF=0
}
function toggleWalk(){if(walk.paused)playWalk();else walk.pause()}
walk.addEventListener('playing',()=>{
 if(page!==routePage||dialog.open){walk.pause();return}
 updateWalkButton();cancelAnimationFrame(routeRAF);tickWalk()
});
walk.addEventListener('pause',()=>{cancelAnimationFrame(routeRAF);routeRAF=0;updateWalkButton();paintWalk()});
for(const event of ['seeked','loadedmetadata','timeupdate'])walk.addEventListener(event,paintWalk);
function seekWalk(t){
 walk.currentTime=Math.max(0,Math.min(walkSeconds-.001,Number(t)));path(t)
}
routeSeek.addEventListener('pointerdown',e=>{
 if(!e.isPrimary||e.button!==0)return;
 routeDragging=true;wasRunning=!walk.paused;walk.pause()
});
routeSeek.oninput=e=>seekWalk(e.target.valueAsNumber);
function endWalkSeek(){
 if(!routeDragging)return;
 routeDragging=false;paintWalk();
 if(wasRunning)playWalk();
 wasRunning=false
}
for(const name of ['pointerup','pointercancel','blur'])window.addEventListener(name,endWalkSeek);
listen('[data-t]','t',seekWalk);
el('routeHit').onclick=el('routeToggle').onclick=toggleWalk;
el('routeRestart').onclick=()=>{playWalk(true);el('routeRestart').blur()};
dialog.addEventListener('close',()=>{
 if(resumeOnClose&&page===routePage&&!dialog.open)playWalk();
 resumeOnClose=false
});
el('lighting').onclick=()=>{
 pop('餐桌机位的渲染测试');
 content.innerHTML='<div class="art pair low"><figure><div><img id="base" alt="灰模分镜"></div><figcaption>灰模预演</figcaption></figure><figure><div><img id="lit" alt="餐桌局部写实测试"></div><figcaption>Cycles 写实测试帧</figcaption></figure></div><p class="small" style="margin-top:16px">相机走到餐桌附近时，先用灰模看构图，再做短段渲染，检查灯管、玻璃和花瓣边缘的闪烁。左右两张都是新路线第 18 秒的画面。</p>';
 pic('base','step18');pic('lit','still');
};
// These instructions summarize the working files. Only the original ImageGen prompts are verbatim.
const decisions=[
 ['把目标变成能检查的任务','从房主的漫游视频截取不同机位。保留原片时间码，找出同一扇门、同一件家具在不同镜头中的位置。','先查一条连续路线能否从入户门经过餐厨通到后院。把地下与夹层、一层与后院、二层套房分开整理，没拍到的地方另作标记。','145 张逐秒截帧中保留 140 张物品依据。5 张手机插播只记录排除原因。','frames'],
 ['先画清楼层和房间的关系','把 145 张截图按空间整理，选取 22 个关键视角。把画面中反复出现的门窗、楼梯和餐岛标出来，分别画出一层、地下客厅、书房夹层和二层的俯视图与室内概念图。','一层以楼梯和电梯相邻为准，玄关和健身房整体右移。入户门在底边中间，健身房占据右下角。地下层和夹层则用挑空客厅、栏板和楼梯的位置相互核对。','这是 AI 辅助绘制的概念方案。原片未拍全的墙线、尺寸和房间内部仍有推定。',''],
 ['先规定每张图负责什么','', '', '人物、宠物和临时杂物不进主件清单。全屋保留 74 项独立主件，25 项配套随件随主件处理。','generated'],
 ['把参考图做成能独立使用的模型','对换鞋凳、餐椅和豆袋椅，用 Pixal3D 生成三维初稿。其余 24 件在 Blender 中分件制作，逐件保留模型和材质。','我对照背面和侧面，检查轮廓、支点和连接关系。以餐椅为例，我保留软包的弧度，重做腿架，并用脚本验证四个脚套是否落在同一平面。','共 27 项独立模型和 13 项随件。页面里的宽、深、高是模型外包尺寸，根据画面估算。','models'],
 ['让每一件都可以单独改','按俯视图重新组装。入户门居中，右侧是健身房，左侧是阅读角。电梯紧挨楼梯，门朝向公共过道。每件家具保留独立定位点。','对照原片确认餐桌有一端由岛台承托。给两件模型分别定位，再对齐桌板和岛台的接口。复查落地、穿插和材质文件。','俯视渲染、各房间预览、全景和运镜都来自同一个 Blender 场景。墙线和尺寸由视频推定。','models'],
 ['让视线先于脚步转动','按真实步行顺序，从玄关绕过餐桌走到后院。固定焦距，相机的位置和看向的方向分开设置，过门和转身时保持连续。','先看灰模的转弯和过门。每 3 帧从 7 个高度向 24 个方向抽测距离。对桌花、玻璃和装饰树，再用带材质的小样检查闪烁。','灰模预演为 60 帧每秒，全长 36 秒。平面图每秒读取 30 组相机位置和朝向，在相邻两帧之间插值。','walk'],
 ['按同一机位对照灰模和渲染','先导出静音灰模预演，检查整条路线。确认运镜后，再沿同一路线渲染材质、灯光和反射。','先对照餐桌附近的测试帧，检查花瓣、花瓶和灯线。再沿原路线完成一层和后院的写实渲染、去闪、调色和声音设计。','一层与后院成片为 1080 × 1920，30 帧每秒，共 1080 帧。左侧是 Workbench 灰模，右侧是 Cycles 成片。两段视频按同一时间轴同步播放。','walk']
];
el('directions').onclick=()=>{
 const [title,task,review,result,deep]=decisions[page];
 pop(pad(page+1)+'　指令与复核'+(page===2?'　'+d.prompts[example].name:''));
 const box=document.createElement('div');box.className='workflow';content.append(box);
 const heading=document.createElement('h3');heading.textContent=title;box.append(heading);
 const note=document.createElement('p');note.className='small';note.textContent='以下是根据工程记录整理的任务说明。单品补图另附原始英文提示词。';box.append(note);
 for(const [label,body] of [['给 AI 的要求',task||briefs[example]||d.prompts[example].brief],['我如何复核',review||d.prompts[example].note],['制作记录',result]]){
  const line=document.createElement('div'),b=document.createElement('b'),p=document.createElement('p');line.className='line';b.textContent=label;p.textContent=body;line.append(b,p);box.append(line)
 }
 if(page===2){const b=btn('查看原始英文提示词 ↗',()=>showReference(example,true));b.className='textlink';box.append(b)}
 else if(deep&&!d.portable){const link=btn('查看'+pages[deep][0]+' ↗',()=>embed(pages[deep][0],pages[deep][2]));link.className='textlink';box.append(link)}
 if(page===lastPage){
  const boxFile=document.createElement('div');boxFile.className='chooseFile';
  const input=document.createElement('input');input.type='file';input.accept='video/mp4,video/webm,video/quicktime';input.hidden=true;
  const preview=btn('试播本地成片',()=>input.click());preview.className='textlink';
  const help=document.createElement('span');help.className='small';help.textContent='选择同一运镜的 36 秒成片进行对照。文件仅在本机试播。';
  input.onchange=()=>{
   const f=input.files[0];if(!f)return;
   continueTour=false;close();replaceTour(f);
  };
  boxFile.append(preview,input,help);box.append(boxFile);
 }
};

const film=el('film');
const mediaCache={};
let previewURL=null;
function filmSrc(k){
 if(!d.portable||url(k).startsWith('blob:'))return url(k);
 if(!mediaCache[k]){
  const encoded=url(k).split(',')[1],pieces=[];
  for(let i=0;i<encoded.length;i+=524288){
   const s=encoded.slice(i,i+524288);
   pieces.push(typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(s):Uint8Array.from(atob(s),x=>x.charCodeAt(0)));
  }
  mediaCache[k]=URL.createObjectURL(new Blob(pieces,{type:'video/mp4'}));
 }
 return mediaCache[k]
}
// Chapter 07. Drive the 60 fps Workbench preview with the render's media time.
const clay=el('filmClay'),tourSeek=el('tourSeek'),tourHits=all('.tour-hit');
const filmTitle=el('movieLabel').textContent,filmCopy=el('movieInfo').textContent;
const stopTimes=all('[data-seek]').map(b=>Number(b.dataset.seek));
let clockFilm=film,paired=false,failedGray=false,failedRender=false;
let tourRAF=0,tourToken=0,tourDragging=false,resumeTour=false,continueTour=false;
let lastTourSecond=-1;
function tourMessage(text=''){
 set('videoError',text);el('videoError').hidden=!text
}
function paintTour(time=clockFilm.currentTime){
 const len=Number.isFinite(clockFilm.duration)?clockFilm.duration:walkSeconds;
 const t=Math.min(len,Math.max(time,0));
 tourSeek.max=len;
 if(!tourDragging)tourSeek.value=t;
 tourSeek.style.setProperty('--played',100*t/len+'%');
 if(Math.floor(t)===lastTourSecond)return;
 lastTourSecond=Math.floor(t);
 const stamp=mediaTime(t),end=mediaTime(Math.round(len));
 set('tourTime',stamp);set('tourLength',end);
 tourSeek.setAttribute('aria-valuetext',stamp+' / '+end);
 mark('movieStops','seek',stopTimes.findLast(x=>x<=t))
}
function tourButtons(){
 const paused=clockFilm.paused||clockFilm.ended;
 const label=paused?(clockFilm.ended?'重播':'播放'):'暂停',action=(paired?'同步':'')+label;
 set('tourAction',label);
 for(const node of [el('tourToggle'),...tourHits])node.setAttribute('aria-label',action);
 el('tourGlyph').setAttribute('d',paused?'M6 3L21 12 6 21Z':'M5 4H10V20H5Z M14 4H19V20H14Z');
 const muted=film.muted,txt=muted?'开启成片声音':'关闭成片声音';
 el('tourSound').title=txt;el('tourSound').setAttribute('aria-label',txt);
 el('tourSoundGlyph').setAttribute('d',muted?'m16 10 5 5m0-5-5 5':'M16 9a4.3 4.3 0 0 1 0 6M19 5.5a9 9 0 0 1 0 13')
}
function alignClay(exact=false){
 if(!paired||clay.seeking||!clay.readyState||!film.readyState)return;
 const diff=film.currentTime-clay.currentTime;
 // Exact alignment on a pause or seek. Correct small clock drift without stuttering.
 if(Math.abs(diff)>(exact ? .008 : .085))clay.currentTime=film.currentTime;
 const rate=exact||Math.abs(diff)<.022?1:diff>0?1.045:.955;
 if(Math.abs(clay.playbackRate-rate)>.001)clay.playbackRate=rate
}
function tickTour(){
 tourRAF=0;
 if(page!==lastPage||clockFilm.paused||clockFilm.ended)return;
 if(!tourDragging&&!clockFilm.seeking){alignClay();paintTour()}
 tourRAF=requestAnimationFrame(tickTour)
}
function pauseTour(){
 tourToken++;cancelAnimationFrame(tourRAF);tourRAF=0;
 film.pause();clay.pause();alignClay(true);paintTour();tourButtons()
}
function seekTour(t){
 const time=Math.min(Number(t),Number(tourSeek.max));
 clockFilm.currentTime=time;
 if(paired){clay.playbackRate=1;clay.currentTime=time}
 paintTour(time)
}
function playTour(t){
 if(page!==lastPage||dialog.open)return;
 if(t!==undefined||clockFilm.ended)seekTour(t??0);
 const token=++tourToken;
 const starts=[clockFilm.play()];
 if(paired)starts.push(clay.play());
 tourButtons();
 Promise.all(starts).then(()=>{
  if(token!==tourToken||page!==lastPage)return;
  alignClay(true);tourMessage()
 }).catch(err=>{
  if(token!==tourToken||err.name==='AbortError'||err.name==='NotSupportedError')return;
  pauseTour();tourMessage('点击任一画面继续播放。')
 })
}
function toggleTour(){
 if(clockFilm.paused||clockFilm.ended)playTour();else pauseTour()
}
function showTour(){
 pauseTour();tourMessage();
 const render=!!(previewURL||d.files.final)&&!failedRender;
 clockFilm=render?film:clay;
 paired=render&&!failedGray;
 el('renderView').hidden=!render;el('clayView').hidden=failedGray;
 el('tourPair').classList.toggle('solo',!paired);
 el('movieStops').hidden=!!previewURL;el('restoreFinal').hidden=!previewURL;
 el('tourSound').hidden=!render;
 set('engineName',previewURL?'本地试播':'Cycles');
 set('movieLabel',paired?filmTitle:render?'一层与后院的渲染成片':'一层与后院的灰模预演');
 set('movieInfo',paired&&!previewURL?filmCopy:render?'从玄关到后院，沿着同一条路线观察材质和光影。':'沿着相机路线，检查转身、绕桌和过门的节奏。');
 if(!failedGray&&!clay.hasAttribute('src')){
  clay.poster=url('poster');clay.src=filmSrc('walk');clay.preload='auto'
 }
 if(render){
  const src=previewURL||filmSrc('final');
  if(film.getAttribute('src')!==src){
   film.poster=previewURL?'':url('finalPoster');film.preload='auto';film.src=src;film.load()
  }
 }
 lastTourSecond=-1;
 if(failedGray&&!render){tourMessage('视频无法解码，请使用支持 MP4 的浏览器。');return}
 playTour(0)
}
function replaceTour(file){
 const previous=previewURL;
 previewURL=file?URL.createObjectURL(file):null;
 failedRender=false;showTour();
 if(previous)URL.revokeObjectURL(previous)
}
function leaveTour(){
 continueTour=tourDragging=resumeTour=false;
 pauseTour()
}
for(const v of [film,clay]){
 v.addEventListener('playing',()=>{
  if(page!==lastPage||dialog.open){v.pause();return}
  if(v!==clockFilm)return;
  if(paired&&clay.paused&&!clay.ended)clay.play().catch(()=>{});
  cancelAnimationFrame(tourRAF);tickTour();tourButtons()
 });
 v.addEventListener('waiting',()=>{if(v===film&&paired&&!film.seeking)clay.pause()});
 v.addEventListener('pause',()=>{
  if(v!==clockFilm||!v.paused||page!==lastPage)return;
  if(paired)clay.pause();
  if(!tourDragging)alignClay(true);
  paintTour();tourButtons()
 });
 v.addEventListener('ended',()=>{if(v===clockFilm&&v.ended)pauseTour()});
 v.addEventListener('seeked',()=>{
  if(page!==lastPage||tourDragging)return;
  if(v===clockFilm){alignClay(true);paintTour()}
 });
 v.addEventListener('loadedmetadata',()=>{
  if(v!==clockFilm||page!==lastPage)return;
  if(previewURL&&paired&&Math.abs(v.duration-walkSeconds)>.12){
   paired=false;clay.pause();el('clayView').hidden=true;el('tourPair').classList.add('solo');
   set('movieLabel','本地成片试播');set('movieInfo','这段视频与灰模时长不同，已单独播放。')
  }
  lastTourSecond=-1;paintTour()
 });
 v.addEventListener('error',()=>{
  if(v===film)failedRender=true;else failedGray=true;
  if(page===lastPage){showTour();if(!failedGray||!failedRender)tourMessage(v===film?'成片暂时无法播放，已显示灰模。':'灰模暂时无法播放，已显示成片。')}
 })
}
film.addEventListener('volumechange',tourButtons);
el('tourToggle').onclick=toggleTour;
tourHits.forEach(hit=>hit.onclick=toggleTour);
el('tourSound').onclick=()=>{film.muted=!film.muted;tourButtons();el('tourSound').blur()};
el('again').onclick=()=>{playTour(0);el('again').blur()};
el('restoreFinal').onclick=()=>replaceTour(null);
listen('[data-seek]','seek',t=>playTour(Number(t)));
tourSeek.addEventListener('pointerdown',e=>{
 if(!e.isPrimary||e.button!==0)return;
 tourDragging=true;resumeTour=!clockFilm.paused;pauseTour()
});
tourSeek.oninput=()=>seekTour(tourSeek.valueAsNumber);
function releaseTourSeek(){
 if(!tourDragging)return;
 tourDragging=false;
 if(resumeTour&&clockFilm.currentTime<Number(tourSeek.max))playTour();
 resumeTour=false
}
for(const e of ['pointerup','pointercancel','blur'])window.addEventListener(e,releaseTourSeek);
dialog.addEventListener('close',()=>{
 if(page===lastPage&&!dialog.open){
  if(continueTour)playTour();
  // Space should control the comparison again after inspecting the project notes.
  el('tourToggle').focus({preventScroll:true})
 }
 continueTour=false
});
function notes(){
 const n=d.notes[page],out=el('speechText');out.replaceChildren();
 const time=document.createElement('small');time.textContent=n.start+' – '+n.end;
 const h=document.createElement('h3');h.textContent=n.head;
 const c=document.createElement('p');c.className='cue';c.textContent=page===lastPage&&clockFilm===clay?'正在播放新版灰模预演。':n.cue;
 out.append(time,h,c);
 for(let [i,s] of n.paragraphs.entries()){
  const p=document.createElement('p');p.textContent=page===lastPage&&i===0&&clockFilm===clay?'这里是同一条路线的灰模预演，全程三十六秒。':s;
  out.append(p)
 }
 const f=document.createElement('div');f.className='foot';const prev=btn('← 上一段',()=>go(page-1));prev.disabled=page===0;
 f.append(prev,btn(page===lastPage?'回到开场 ↻':'下一段 →',()=>go((page+1)%sections.length)));out.append(f);panel.scrollTop=0
}
function toggleSpeech(visible){
 if(!hasSpeech)return;
 panel.hidden=!visible;el('speech').setAttribute('aria-expanded',String(visible));if(visible)notes();if(page===2)refRail.update();if(page===3)modelRail.update()
}
el('speech').onclick=()=>toggleSpeech(panel.hidden);el('closeScript').onclick=()=>toggleSpeech(false);
const navs=sections.map((s,i)=>{
 const b=btn('',()=>go(i));const n=document.createElement('span');n.textContent=pad(i+1);
 b.append(n,s.dataset.name);b.setAttribute('aria-label',pad(i+1)+' '+s.dataset.name);b.title=s.dataset.name;el('steps').append(b);return b;
});
function go(i){
 if(i<0||i>=sections.length)return;
 if(page===lastPage&&i!==lastPage)leaveTour();
 if(page===routePage&&i!==routePage)leaveWalk();
 if(page===3&&i!==3)releaseLayer();
 if(i!==0){scrubbing=false;resumeAfterSeek=false;original.pause()}
 if(document.activeElement?.tagName==='INPUT')document.activeElement.blur();
 page=i;
 sections.forEach((s,k)=>{s.hidden=k!==i;s.classList.toggle('active',i===k);if(i===k)navs[k].setAttribute('aria-current','step');else navs[k].removeAttribute('aria-current')});
 el('prev').disabled=!i;set('next',i===lastPage?'↺':'→');el('next').setAttribute('aria-label',i===lastPage?'回到开场':'下一章');
 set('count',pad(i+1)+' / '+pad(sections.length));
 if(i===0&&!original.hasAttribute('src'))startSource();
 if(i===1)showLevel();
 if(i===4)room('俯视对照');
 if(i===2){if(!galleryCards.length)initGallery();refRail.update()}
 if(i===routePage)playWalk(true);
 if(i===lastPage)showTour();
 if(!panel.hidden)notes();
 if(i===3){
  if(!modelCards.length)initModels();
  modelRail.update()
 }
 const hash='#'+sections[i].id;
 if(location.hash!==hash)try{history.replaceState(null,'',hash)}catch(e){}
 window.scrollTo(0,0)
}
function atHash(){go(Math.max(0,sections.findIndex(s=>s.id===location.hash.slice(1))))}
window.onhashchange=atHash;
function reset(){
 chosen=0;example='G020';gallery.scrollTop=0;if(modelCards.length){setLargeTiles(false);filterModels('全部')}go(0);original.muted=true;startSource(true)
}
el('home').onclick=reset;el('prev').onclick=()=>go(page-1);
el('next').onclick=()=>page===lastPage?reset():go(page+1);
async function full(){
 try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
 catch(e){el('full').hidden=true}
}
if(!document.fullscreenEnabled)el('full').hidden=true;
el('full').onclick=full;document.onfullscreenchange=()=>el('full').querySelector('span').textContent=document.fullscreenElement?'退出全屏':'全屏';
document.addEventListener('keydown',e=>{
 if(panoDialog.open)return;
 if(dialog.open&&dialog.classList.contains('concept-lightbox')&&['ArrowLeft','ArrowRight'].includes(e.key)){
  e.preventDefault();el(e.key==='ArrowLeft'?'conceptPrev':'conceptNext').click();return
 }
 if(page===1&&activeFloor>=0&&e.key==='Escape'&&!dialog.open&&panel.hidden){showLevel();return}
 if(dialog.open&&dialog.classList.contains('mesh-detail')&&['ArrowLeft','ArrowRight'].includes(e.key)&&e.target.tagName!=='MODEL-VIEWER'){
  stepModel(e.key==='ArrowLeft'?-1:1);e.preventDefault();return
 }
 if(dialog.open&&dialog.classList.contains('gallery-detail')&&['ArrowLeft','ArrowRight'].includes(e.key)){
  const target=entries[entries.indexOf(example)+(e.key==='ArrowLeft'?-1:1)];
  if(target)showReference(target);
  e.preventDefault();return
 }
 if(dialog.open||e.metaKey||e.altKey||e.ctrlKey||e.target.tagName==='VIDEO')return;
 if(page===2&&refRail.onKey(e))return;
 if(page===3&&modelRail.onKey(e))return;
 if((e.target===seek||e.target===routeSeek||e.target===tourSeek)&&['Home','End','PageUp','PageDown'].includes(e.key))return;
 if(e.target.tagName==='INPUT'&&e.key.startsWith('Arrow'))return;
 if(e.key==='Escape'&&!panel.hidden){toggleSpeech(false);return}
 if(e.key==='ArrowRight'||e.key==='PageDown'){e.preventDefault();go(page+1)}
 if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();go(page-1)}
 if(e.key==='Home'){e.preventDefault();reset()}
 if(e.key==='End'){e.preventDefault();go(lastPage)}
 if(e.key===' '&&page===0&&!e.repeat&&!['sourceRestart','sourceSound','full','resources','speech','directions','closeScript'].includes(e.target.id)){e.preventDefault();toggleSource()}
 if(page===1&&/^[0-4]$/.test(e.key))showLevel(Number(e.key)-1);
 if(e.key===' '&&page===routePage&&!e.repeat&&e.target.id!=='routeRestart'){e.preventDefault();toggleWalk()}
 if(e.key===' '&&page===lastPage&&!e.repeat&&!['again','tourSound','full','resources','speech','directions','closeScript','restoreFinal'].includes(e.target.id)){e.preventDefault();toggleTour()}
 if(e.key.toLowerCase()==='n')toggleSpeech(panel.hidden);
 if(e.key.toLowerCase()==='f')full();
});
all('input[type=range]').forEach(range=>range.addEventListener('pointerup',()=>range.blur()));
initMap();initLevels();buildSpots();path(0);atHash();
})();
