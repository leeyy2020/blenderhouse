'use strict';
const el=id=>document.getElementById(id), film=el('film'), path=window.WALK_PATH;
const ns="http://www.w3.org/2000/svg";
function element(name,attrs,parent='furniture'){
  const node=document.createElementNS(ns,name);
  for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
  el(parent).append(node);return node
}
const rect=(cx,cy,w,h,rx=.035,fill='#e7e4dc',rotation=0)=>element('rect',{x:cx-w/2,y:cy-h/2,width:w,height:h,rx,fill,transform:'rotate('+[rotation,cx,cy].join(' ')+')'});
const circle=(cx,cy,r,fill='#d1dbc9')=>element('circle',{cx,cy,r,fill});
rect(-3.936,-4.475,1.38,.4); rect(-3.49,-3.858,.9,.31);circle(-3.658,-2.74,.66,'#f4ede1');circle(-3.658,-2.74,.51,'#e4dacb');circle(-2.81,-1.902,.5);
rect(.08,-4.84,.73,1.72,.1);rect(.08,-4.91,.58,1.29,.04,'#d2d2c8');rect(-.85,-4.32,.75,1.99,.09);rect(1.28,-2.62,.42,.814,.19);
rect(2.29,-2.185,1.24,.56);rect(3.61,-2.18,1.12,.56);
rect(-3.15,1.31,.58,4.5);rect(-1.78,3.93,2.79,.59);rect(-.9,1.81,.91,1.94);rect(-.9,.005,.90,2.28,.01,'#ddcdb4');
for(const x of [-1.57,-.24])for(const y of [-.52,.26])rect(x,y,.54,.5,.115,'#e3ddcd');
circle(.226,3.9,.225);circle(2.82,3.13,.175);
for(let j=0;j<8;j++){rect(3.17+.254*j,2.56,.254,1.1,0);rect(3.17+.254*j,3.69,.254,1.12,0)}
rect(5.25,3.1,.36,2.22);
circle(-1.51,7.43,1.39,'#f2e7cf');circle(-1.44,7.45,.32,'#c2bdad');
for(const p of [[-2.13,7.07,119],[-.83,7,-126],[-1.545,8.24,8]])rect(...p.slice(0,2),.6,.61,.065,'#e3ddce',p[2]);
rect(3.29,5.13,.42,1.1);rect(3.26,7.34,.51,2.92);
for(const y of [6.24,6.8,7.41,8.1,8.47])circle(3.25,y,.224);
circle(.55,8.55,.395);rect(1.19,8.6,.26,.44);
for(const [x,y,text] of [[-4.06,-5.42,'玄关'],[-3.76,-1.72,'阅读角'],[-2.13,2.55,'餐厨'],[4,1.58,'楼梯'],[.06,-3.2,'健身区'],[3.28,-1.39,'咖啡柜'],[-1.5,5.87,'后院'],[-3.98,-7.3,'入户'],[1.94,9.25,'院门']]){
 element('text',{x:x*41,y:-y*41,'paint-order':'stroke',stroke:'#f8f8f2','stroke-width':3},'labels').textContent=text
}
const parts=[[0,'推门入户'],[6.1,'阅读角'],[9.3,'餐桌旁的过道'],[12.4,'咖啡柜'],[14.1,'镜墙健身区'],[18.4,'餐桌与花束'],[23.3,'岛台与窗景'],[27.1,'走向后院'],[33.5,'回看遮阳伞']];
const version={film:['一层-RoomTour.mp4',30],natural:['一层-无字幕环境声.mp4',30],old:['一层-连续运镜预演.mp4',30],new:['一层-连续运镜-60帧.mp4',60]};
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

