'use strict';
(()=>{
const get=id=>document.getElementById(id);
const rows=window.groundModels,map=new Map(rows.map(r=>[r.id,r]));
const scenes=[
 ['dining','餐厨','餐岛与餐桌','桌板的悬接端嵌入岛台侧槽，两侧各摆两把餐椅。椅腿、座面与桌底净空按估算尺寸检查。'],
 ['reading','阅读角','采光井上方的阅读角','豆袋椅和书架靠近玻璃地面，十字分格与井深为位置示意。黑色束腰边几上摆放向日葵。'],
 ['entry','玄关','入户柜与软包凳','黑矮柜台面对准高柜横缝，装饰画和烟紫色花瓶共用入户立面。凳位供尺寸检查。'],
 ['patio','后院','伞下休息区','帆布折叠椅围绕格栅脚圆桌摆三把，只在左边的椅背搭流苏毯。陈设按原片试排，外墙和背景为示意。']
];
const angleNames={mesh:'360° 模型',preview:'主视图',side:'侧上方',back:'背面',ref:'参考补图'};
const rooms=['全部','玄关','餐厨','阅读角','后院'];
let room='全部',results=rows,mode='mesh',current='',token=0,url=null;
const stage=get('stage');
const file=p=>'../'+encodeURI(p);
const urlFor=(r,asset)=>file(r.folder+'/'+asset);
const format=num=>num.toLocaleString('zh-CN');
const dims=row=>row.size.map(n=>Math.round(100*n*10)/10).join(' × ')+' cm';
const link=(path,t)=>`<a href="${path}" download>${t} ↓</a>`;
const sceneKey=key=>'set-'+key;
get('summary').textContent=`${rows.length} 项主件　·　${rows.reduce((n,a)=>n+Object.keys(a.parts).length,0)} 项随件　·　四组陈设试排`;
function mark(){
 document.querySelectorAll('#stock a').forEach(a=>a.classList.toggle('active',a.hash==='#'+current));
}
function filter(){
 const query=get('query').value.toLowerCase().trim().split(/\s+/);
 results=rows.filter(d=>(room==='全部'||room===d.room)&&query.every(word=>[d.id,d.name,d.room,d.category,d.method,...Object.keys(d.parts)].join(' ').toLowerCase().includes(word)));
 get('stock').innerHTML=results.map(d=>`<a href="#${d.id}"><img loading="lazy" src="${urlFor(d,'preview.jpg')}" alt="${d.name}"><span>${d.id}　·　${d.room}</span><strong>${d.name}</strong></a>`).join('');
 get('count').textContent=results.length+' 项';
 get('filter').innerHTML=rooms.map(t=>`<button data-room="${t}" aria-pressed="${t===room}">${t}</button>`).join('');
 get('emptyState').hidden=!!results.length;mark();
}
function release(){
 token++;
 stage.replaceChildren();stage.classList.remove('scene');
 if(url){URL.revokeObjectURL(url);url=null}
}
function still(src,label,isRef=false){
 stage.innerHTML=`<img id="still" class="${isRef?'guide':''}" alt="${label}" src="${src}"><a class="enlarge" target="_blank" rel="noopener" href="${src}">查看原图 ↗</a>${isRef?'<div class="viewNote">AI 补图 · 造型参考</div>':''}`;
}
let awaiting;
window.showMesh=(k,s)=>{
 if(!awaiting||k!==awaiting.key||mode!=='mesh'||current!==k)return;
 const raw=typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(s):Uint8Array.from(atob(s),c=>c.charCodeAt(0));
 url=URL.createObjectURL(new Blob([raw],{type:'model/gltf-binary'}));
 awaiting.el.src=url;awaiting=null;
};
function mesh(r){
 const n=token;const orb=`${r.azimuth}deg ${90-r.elevation}deg auto`;
 const plane=['G005','G021','G038','G054','G086'].includes(r.id);
 stage.innerHTML=`<model-viewer id="viewer3d" camera-controls touch-action="pan-y" interaction-prompt="none" shadow-intensity="${plane?0:.84}" shadow-softness=".87" exposure="1.01" tone-mapping="neutral" camera-orbit="${orb}" field-of-view="31deg" alt="${r.name}" loading="eager"></model-viewer>
 <div id="busy">读取本地 GLB…</div>
 <div class="pill"><button id="orbit">自动旋转</button><i></i><button id="restore">复位</button></div>`;
 const mv=get('viewer3d');
 const failed=()=>{
   if(n!==token)return;
   release();still(urlFor(r,'preview.jpg'),r.name);
   stage.insertAdjacentHTML('beforeend','<div id="busy">3D 加载失败，已显示渲染图。可下载 GLB 查看。</div>');
 };
 if(!customElements.get('model-viewer'))return failed();
 mv.addEventListener('error',failed,{once:true});
 mv.addEventListener('load',()=>{if(n===token){get('busy').textContent='拖动旋转　·　滚轮缩放';stage.dataset.ready=r.id;}},{once:true});
 get('orbit').onclick=()=>{mv.autoRotate=!mv.autoRotate;mv.autoRotateDelay=0;get('orbit').textContent=mv.autoRotate?'暂停旋转':'自动旋转'};
 get('restore').onclick=()=>{mv.autoRotate=false;get('orbit').textContent='自动旋转';mv.cameraOrbit=orb;mv.cameraTarget='auto auto auto';mv.fieldOfView='31deg';mv.resetTurntableRotation();mv.jumpCameraToGoal()};
 awaiting={key:r.id,el:mv};
 const s=document.createElement('script');s.src='viewer/mesh/'+r.id+'.js';
 s.onload=()=>s.remove();s.onerror=()=>{s.remove();failed()};document.head.appendChild(s)
}
function showItem(r){
 const parts=Object.keys(r.parts);
 const info=[['制作',r.method],['宽深高',dims(r)],['数量',r.quantity],['几何',format(r.triangles)+' 三角面 · '+r.objects+' 个网格'],['材质',r.materials+' 种'+(r.textures.length?' · '+r.textures.length+' 张贴图':'')],...(parts.length?[['随件',parts.join('、')]]:[])];
 get('detail').innerHTML=`<div class="caption">${r.id}　/　${r.room}　/　${r.category}</div><h2>${r.name}</h2><p>${r.notes}</p><dl>${info.map(([t,v])=>`<dt>${t}</dt><dd>${v}</dd>`).join('')}</dl>
 <p>${r.estimate}</p>
 <div class="actions"><a class="export" href="${urlFor(r,r.source)}" download>Blender ↓</a>${link(urlFor(r,r.model),'GLB')}<a href="index.html#${r.id}">回看实拍 ↗</a><a href="#set-${scenes.find(a=>a[1]===r.room)[0]}">看组合 →</a></div>`;
 get('angles').innerHTML=Object.entries(angleNames).map(([k,t])=>`<button data-angle="${k}" aria-pressed="${k===mode}">${t}</button>`).join('');
 get('pager').hidden=false;
 if(mode==='mesh')mesh(r);else if(mode==='ref')still(file(r.ref),r.name,true);else still(urlFor(r,mode+'.jpg'),r.name);
}
function showScene(d){
 stage.classList.add('scene');
 still(file('scenes/ground/'+d[0]+'.jpg'),d[2]);
 const list=rows.filter(r=>r.room===d[1]);
 get('detail').innerHTML=`<div class="caption">一层与后院　/　陈设试排</div><h2>${d[2]}</h2><p>${d[3]}</p>
 <div class="caption">本组主件 · ${list.length}</div>
 <div class="switches">${list.map(r=>`<button data-id="${r.id}">${r.name}</button>`).join('')}</div>
 <div class="actions"><a class="export" href="#${list[0].id}">查看单品模型 →</a><a href="index.html#generated">对比参考图</a></div>`;
 get('angles').innerHTML=scenes.map(([k,t])=>`<button data-id="set-${k}" aria-pressed="${k===d[0]}">${t}</button>`).join('');
 get('pager').hidden=true;
}
function render(keepScroll=false){
 release();stage.removeAttribute('data-ready');
 const key=location.hash.slice(1);const r=map.get(key);
 current=r?r.id:sceneKey((scenes.find(d=>sceneKey(d[0])===key)||scenes[0])[0]);
 if(r)showItem(r);else showScene(scenes.find(d=>sceneKey(d[0])===current));
 mark();if(!keepScroll)window.scrollTo(0,0)
}
function move(n){
 if(!map.has(current))return;
 const seq=results.some(r=>r.id===current)?results:rows;
 const j=seq.findIndex(r=>r.id===current);
 location.hash=seq[(j+n+seq.length)%seq.length].id;
}
get('query').addEventListener('input',filter);
document.addEventListener('click',e=>{
 const el=e.target.closest('button,a');if(!el)return;
 const d=el.dataset;
 if(d.room){room=d.room;filter()}
 if(d.angle){mode=d.angle;render(true)}
 if(d.id){mode='mesh';location.hash=d.id}
 if(d.step)move(+d.step);
 if(el.id==='reset'){room='全部';get('query').value='';filter()}
 if(el.closest('#stock')){mode='mesh';if(el.hash===location.hash)render()}
});
document.addEventListener('keydown',e=>{
 if(['INPUT','MODEL-VIEWER','TEXTAREA'].includes(e.target.tagName))return;
 if(e.key==='ArrowLeft')move(-1);if(e.key==='ArrowRight')move(1);
});
window.addEventListener('hashchange',()=>render());
filter();render();
})()
