'use strict';
const el=id=>document.getElementById(id), film=el('film'), path=window.WALK_PATH;
const parts=[[0,'推门入户'],[6,'玻璃地面与阅读角'],[9.5,'绕过餐桌'],[11,'楼梯与电梯'],[12.7,'咖啡柜'],[14,'健身房'],[18,'餐桌与花束'],[23.3,'岛台与窗景'],[28,'穿过玻璃门'],[33.5,'伞下休息区']];
const version={film:['一层-RoomTour.mp4',30],natural:['一层-无字幕环境声.mp4',30],new:['一层-连续运镜-60帧.mp4',60]};
let current=el('versions')?.value||'new',rate=1,active=-1,request=0;
const pad=n=>String(n).padStart(2,'0');
const points=path.map(p=>p[0]+','+p[1]);
el('route').setAttribute('points',points.join(' '));
const line=el('progress');line.setAttribute('points',points.join(' '));
const distance=[0];
for(let i=1;i<path.length;i++)distance.push(distance[i-1]+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]));
const total=distance.at(-1);
line.setAttribute('stroke-dasharray',total+' '+(total+1));
function seek(time){
 film.currentTime=Math.min(36-.001,Math.max(0,time));
 update(film.currentTime)
}
const links=parts.map(([t,name])=>{
 const b=document.createElement('button');b.className='jump';
 b.innerHTML='<span>00:'+t.toFixed(1).padStart(4,'0')+'</span>'+name;
 b.onclick=()=>{seek(t);if(innerWidth<666)el('viewer').scrollIntoView({block:'start',behavior:'smooth'})};
 el('jumps').append(b);return b
});
function update(t){
 const u=Math.min(path.length-1,t*30),i=Math.max(0,Math.floor(u)),j=Math.min(path.length-1,i+1);
 const mix=k=>path[i][k]+(path[j][k]-path[i][k])*(u-i);
 el('cursor').setAttribute('transform','translate('+mix(0)+' '+mix(1)+') rotate('+(-mix(3))+')');
 const used=distance[i]+(distance[j]-distance[i])*(u-i);
 line.setAttribute('stroke-dashoffset',total-used);
 const lo=Math.max(0,i-3), hi=Math.min(path.length-1,i+3);
 el('speed').textContent=(t>=36?0:(distance[hi]-distance[lo])*30/(hi-lo)).toFixed(2);
 el('stamp').textContent='00:'+t.toFixed(2).padStart(5,'0');
 const index=parts.findLastIndex(p=>t>=p[0]);
 if(active!==index){active=index;links.forEach((b,k)=>b.setAttribute('aria-current',k===index))}
}
function animate(){
 update(film.currentTime);
 if(!film.paused&&!film.ended)request=requestAnimationFrame(animate)
}
film.onplay=()=>{cancelAnimationFrame(request);animate()};
film.onpause=film.onseeked=film.onended=()=>update(film.currentTime);
function step(sign){
 film.pause();
 const fps=version[current][1];
 seek((Math.floor(film.currentTime*fps+.0001)+sign+.001)/fps)
}
el('prev').onclick=()=>step(-1);el('next').onclick=()=>step(1);
for(const btn of document.querySelectorAll('[data-speed]'))btn.onclick=()=>{
 rate=Number(btn.dataset.speed);film.playbackRate=rate;
 document.querySelectorAll('[data-speed]').forEach(b=>b.setAttribute('aria-pressed',b===btn))
};
function changeVersion(key){
 if(current===key||!Object.hasOwn(version,key))return;
 const t=film.currentTime,playing=!film.paused;
 current=key;
 film.pause();
 document.querySelectorAll('[data-v]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===key));
 if(el('versions'))el('versions').value=key;
 film.onloadedmetadata=()=>{film.playbackRate=rate;seek(t)};
 film.removeAttribute('poster');
 film.src=version[current][0];el('download').href=version[current][0];film.load();
 if(playing)film.play().catch(()=>{})
}
for(const btn of document.querySelectorAll('[data-v]'))btn.onclick=()=>changeVersion(btn.dataset.v);
if(el('versions'))el('versions').onchange=event=>changeVersion(event.target.value);
update(0);
