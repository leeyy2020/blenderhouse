'use strict';
const {items,frames,zones,categories,evidence}=window.VILLA_DATA;
const $=id=>document.getElementById(id);
const byId=new Map(items.map(a=>[a.id,a]));
const models=new Map((window.groundModels||[]).map(a=>[a.id,a]));
const times=Object.values(frames).filter(f=>typeof f.t==='number');
const art=t=>typeof t==='string';
const safe=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const file=p=>'../'+encodeURI(p);
const paths={
  grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  film:'M3 3h18v18H3zM7 3v18m10 0V3M3 8h4m-4 8h4M17 8h4m-4 8h4M7 12h10',
  list:'M3 5h2m4 0h12M3 12h2m4 0h12M3 19h2m4 0h12',
  book:'M4 3h16v18H4zM8 3v18m3-13h6m-6 4h4',
  download:'M4 15v5h16v-5M12 3v12m-5-5 5 5 5-5',
  search:'M17 10a7 7 0 1 0-14 0 7 7 0 0 0 14 0m-2 5 6 6',
  home:'m3 11 9-8 9 8v10H3zM10 21v-7h4v7',
  layers:'m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
  pics:'M7 4h14v13H7zM3 8v13h14m-9-5 4-5 3 3 2-2 4 4m-4-8h.1',
  next:'m9 5 7 7-7 7',prev:'m15 5-7 7 7 7',close:'m5 5 14 14M19 5 5 19',
  open:'M9 4H4v16h16v-5M14 3h7v7M21 3 10 14'
};
const icon=(id,n=17)=>`<svg width="${n}" height="${n}" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[id]}"/></svg>`;
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));
let tab='items',area='all',layout='grid',shown=[],visibleTimes=[],active=null,mode='items';
const modes={
  items:{name:'主件',group:items.filter(a=>a.role==='主件'),title:'独立建模的家具、软装、灯具与陈设'},
  parts:{name:'随件',group:items.filter(a=>a.role==='随件'),title:'随主件一起制作的配套物品'},
  spaces:{name:'空间参考',group:items.filter(a=>a.role==='空间'),title:'白模与空间定位用的建筑、设备和补绘'},
  generated:{name:'AI 补图',group:items.filter(a=>a.generated),title:'用实拍局部补全的单物品参考图'}
};
function changeMode(key){
  mode=key;area='all';$('search').value='';
  $('modes').innerHTML=Object.entries(modes).map(([k,m])=>`<a href="#${k}" title="${m.title}" ${k===key?'aria-current="page"':''}>${m.name} <span>${m.group.length}</span></a>`).join('');
  if(models.size)$('modes').insertAdjacentHTML('beforeend',`<a href="models.html" class="open3d">一层 3D 模型 <span>${models.size}</span> ↗</a>`);
  if(models.size)$('modes').insertAdjacentHTML('beforeend','<a href="../renders/ground-walk/index.html">一层 Room Tour ↗</a>');
  const pool=modes[key].group;
  const rooms=new Set(pool.map(a=>a.room)).size;
  const pictureCount=pool.reduce((n,a)=>n+a.refs.filter(r=>r.box).length,0);
  $('total').innerHTML=key==='generated'?`<span>已补 ${pool.length} / ${modes.items.group.length} 项主件 · 造型推定</span><a href="generated.html" target="_blank" rel="noopener">按楼层看对照表 ↗</a>`:
    [s(rooms,'个空间'),s(pictureCount,'张局部图'),s(times.length,'帧原片已核对')].join('<i></i>');
  ['area','category','evidence','priority'].forEach(id=>$(id).replaceChildren());
  const used=(arr,field)=>arr.filter(v=>pool.some(a=>a[field]===v));
  options('category','全部类别',used(categories,'category').map(x=>[x,x]));
  options('evidence','全部依据',used(evidence,'evidence').map(x=>[x,x]));
  options('priority','优先级',Object.entries(priority).filter(([k])=>pool.some(a=>a.priority===k)));
  $('area').add(new Option('全部空间','all'));
  $('spaces').innerHTML=region('all','全部空间','all','home')+zones.map(z=>{
    const rooms=used(z.rooms,'room');if(!rooms.length)return '';
    const group=document.createElement('optgroup');group.label=z.title;
    group.append(new Option('全部 · '+z.title,z.key));
    rooms.forEach(r=>group.append(new Option(r,r)));$('area').append(group);
    return region(z.key,z.title,'zone','layers')+rooms.map(r=>region(r,r,'room')).join('');
  }).join('');
  renderItems();
}
const priority={S:'S · 重点近景',A:'A · 主要物品',B:'B · 次要细节'};
const preferred=['B001','G020','B017','U047','G019','B005','U001','G063','B032','U032','G021','B056','U017','G065'];
const rank=a=>preferred.includes(a.id)?preferred.indexOf(a.id):100+'SAB'.indexOf(a.priority);
const ordered=items.slice().sort((a,b)=>rank(a)-rank(b));
function s(x,y){return `<span><b>${x}</b> ${y}</span>`}
function options(id,first,values){
  $(id).add(new Option(first,'all'));
  values.forEach(([v,t])=>$(id).add(new Option(t,v)));
}
const inArea=(a,v)=>v==='all'||a.zone===v||a.room===v;
function region(key,label,cls,shape){
  const n=modes[mode].group.filter(a=>inArea(a,key)).length;
  return `<button class="${cls}" data-zone="${key}"><span>${shape?icon(shape,18):''}${label}</span><small>${n}</small></button>`
}
// Fit the entire marked region in the thumbnail, borrowing surrounding pixels when needed.
function hero(a){
  if(mode==='generated')return `<div class="thumb ai"><img loading="lazy" decoding="async" src="${file(a.generated.file)}" alt="${safe(a.name)} AI 补图"><span class="stamp">AI 补图</span></div>`;
  const r=a.refs[0], [l,t,right,b]=r.box;
  const ratio=art(r.t)?r.pixels[0]*(b-t)/(r.pixels[1]*(right-l)):9/16;
  const boxRatio=layout==='list'?1.16:1.28;
  const width=Math.min(1000,Math.max((right-l)*1.04,(b-t)*boxRatio/ratio*1.04));
  const height=width*ratio/boxRatio;
  const x=Math.max(0,Math.min((l+right-width)/2,1000-width));
  const y=Math.max(0,Math.min((t+b-height)/2,1000-height));
  const style=`width:${100000/width}%;height:${100000/height}%;left:${-100*x/width}%;top:${-100*y/height}%;transform-origin:${(l+right)/20}% ${(t+b)/20}%`;
  const time=art(r.t)?'补绘 '+r.t:frames[r.t].label;
  return `<div class="thumb"><img style="${style}" src="${file(r.file)}" loading="lazy" alt=""><span class="time ${art(r.t)?'design':''}">${time}</span><span class="count" title="参考画面">${icon('pics',13)} ${new Set(a.refs.map(q=>q.t)).size}</span></div>`
}
function card(a){
  return `<a class="card" href="#${a.id}" title="${safe(a.name)} · ${a.evidence}">${hero(a)}
    <div class="line"><strong>${safe(a.name)}</strong><span class="tag ${a.priority}" title="${priority[a.priority]}">${a.priority}</span></div>
    <div class="meta"><span class="code">${a.id}</span><span>${a.room}</span>${a.evidence==='原片可见'?`<span class="category">·　${a.category}</span>`:`<em>${a.evidence==='方案补绘'?'补绘':'推定'}</em>`}<span class="quantity">${safe(a.quantity)}</span></div>
    ${layout==='list'?`<div class="extra">${safe(a.material)}</div>`:''}</a>`;
}
function renderItems(){
  $('area').value=area;
  const query=$('search').value.trim().toLowerCase().split(/\s+/);
  const filters=['category','evidence','priority'];
  const pool=layout==='grid'?ordered.filter(a=>modes[mode].group.includes(a)):modes[mode].group;
  shown=pool.filter(a=>inArea(a,area)&&filters.every(k=>$(k).value==='all'||a[k]===$(k).value)
    &&query.every(q=>[a.id,a.name,a.category,a.material,a.notes,a.floor,a.room,a.method,a.evidence,a.parent,a.brief,...(a.parts||[]).map(k=>k+' '+byId.get(k).name),...a.refs.map(r=>frames[r.t].label)].join(' ').toLowerCase().includes(q)));
  $('matches').textContent=shown.length+' 项';
  $('reset').hidden=area==='all'&&!query[0]&&filters.every(k=>$(k).value==='all');
  $('empty').hidden=!!shown.length;
  $('cards').className=layout==='grid'?'gallery':'list';
  $('cards').innerHTML=shown.map(card).join('');
  document.querySelectorAll('[data-zone]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.zone===area));
  document.querySelectorAll('[data-layout]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.layout===layout));
  document.querySelectorAll('#items select').forEach(el=>el.classList.toggle('active',el.value!=='all'));
}
$('spaces').onclick=e=>{const b=e.target.closest('button');if(b){area=b.dataset.zone;renderItems();window.scrollTo(0,0)}};
document.querySelectorAll('#items select').forEach(el=>el.onchange=()=>{area=$('area').value;renderItems()});
document.querySelectorAll('[data-layout]').forEach(b=>b.onclick=()=>{layout=b.dataset.layout;renderItems()});
$('search').oninput=renderItems;
$('reset').onclick=$('clearAll').onclick=()=>{
  area='all';$('search').value='';document.querySelectorAll('#items select').forEach(s=>s.value='all');renderItems()
};
function shot(f,small=false){
  const skip=f.kind==='排除';
  return `<a href="#t-${f.t}" class="shot ${skip?'skip':''}" title="${f.label} · ${safe(f.title)}"><div class="still">${skip?'插播已排除':`<img loading="lazy" src="${file(f.file)}" alt="${safe(f.title)}">`}
    <span class="time">${f.label}</span>${small?'':`<span class="count">${f.ids.length}</span>${f.key?'<span class="stamp">关键</span>':f.kind!=='实拍'&&!skip?`<span class="stamp">${f.kind}</span>`:''}`}</div>
    ${small?'':`<strong>${safe(f.title)}</strong>`}</a>`;
}
for(let i=0;i<times.length;i+=30)$('segment').add(new Option(times[i].label+' – '+times[Math.min(i+29,times.length-1)].label,i));
function renderFrames(){
  const kind=$('kind').value, start=$('segment').value;
  visibleTimes=times.filter(f=>(kind==='all'||(kind==='key'?f.key:f.kind===kind))&&(start==='all'||(f.t>=+start&&f.t<+start+30)));
  $('frameTotal').textContent=visibleTimes.length?`共 ${visibleTimes.length} 帧`:'此时段没有符合条件的画面，请调整筛选。';
  $('filmstrip').innerHTML=visibleTimes.map(f=>shot(f)).join('');
}
$('kind').onchange=$('segment').onchange=renderFrames;
const observations=[
  ['跨层定位','阅读角与采光井',38,140,'从地下仰看能看到黑鼓几、向日葵和装饰树。02:20 的下半屏中，这组物件围着一层餐桌旁的玻璃地面。两处先按同一洞口处理，尺寸和偏移留到白模阶段核对。',['B056','G060','G061','G062']],
  ['待核实','金属门与图案门',52,135,'地下层与夹层的金属门上下对应，咖啡柜左侧的图案门也有中缝和窄按键。三处可能通往同一部电梯。缺少完整的竖向定位，井道先保留可调范围。',['B046','G044']],
  ['分件依据','餐厨有两处水槽',128,74,'岛台上有白色弯龙头和圆盆，窗下操作台有镀铬龙头与方形水槽。02:08 两者同框，木餐桌只与岛台相接。',['G016','G017','G033','G034']],
  ['数量校正','后院圆桌旁有三把椅子',15,20,'靠墙一把，近侧左右各一把，另一角度还能看到椅背上的搭毯。按三把实物登记，制作时共用折叠椅模型。',['G064','G065','G066']],
  ['镜像去重','健身区的一台跑步机',4,6,'镜墙中同时出现跑步机、矮凳和窗户。回看餐桌后方的开口，可以辨别镜面边界。镜中器材不重复建模。',['G008','G009','G010']],
  ['遮挡与视线','从主卫可以看到床尾',89,106,'主卫门与主卧之间隔着衣帽间。按反向视线校正门洞，给镜子和软凳留侧向位置。家政间可核对入口，室内布置来自补绘。',['U031','U017','U001','U030']],
  ['校准稿复核','地下一侧有窗',40,66,'黑底双椭圆画旁有深色方几，背后能看见白框窗和绿植。白模要预留这一路侧光，窗外标高和采光构造仍需确认。',['B019','B020','B006']],
  ['跨帧去重','天鹅画所在的墙面',1,79,'从入户柜旁能看到天鹅画和下方墙控面板。转到健身区看，画框玻璃反射窗与器械，两帧记录同一组陈设。',['G005','G007','G011']]
];
function notes(){
  $('findings').innerHTML=observations.map(([label,title,t,u,text,ids])=>`<article class="finding">
    <div class="pair">${shot(frames[t],true)}${shot(frames[u],true)}</div><div>
    <div class="eyebrow">${label}</div><h2>${title}</h2><p>${text}</p>
    <div class="links">${ids.map(k=>`<a class="code" href="#${k}" title="${safe(byId.get(k).name)}">${k}</a>`).join('')}</div></div></article>`).join('');
}

const viewer=$('viewer');
const getRaw=t=>frames[t];
const link=(url,text)=>`<a class="sourceLink" href="${file(url)}" target="_blank" rel="noopener">${text} ${icon('open',13)}</a>`;
function original(f,box){
  return `<a class="display" target="_blank" rel="noopener" title="打开完整画面" href="${file(f.file)}"><div class="view-frame">
    <img src="${file(f.file)}" alt="${safe(f.title)}"><span class="outline" ${box?`style="${bounds(box)}"`:'hidden'}></span></div></a>`
}
function bounds([x,y,r,b]){return `left:${x/10}%;top:${y/10}%;width:${(r-x)/10}%;height:${(b-y)/10}%`}
function head(title,subtitle,index,all){
  const ctl=(action,label,disabled=false)=>`<button type="button" class="${action}" data-action="${action}" title="${label}" aria-label="${label}" ${disabled?'disabled':''}>${icon(action)}</button>`;
  return `<div class="head"><div><div class="caption">${subtitle}　·　${index+1} / ${all}</div><h2 id="detailTitle">${safe(title)}</h2></div>
    <div class="pager">${ctl('prev','上一项',index===0)}${ctl('next','下一项',index===all-1)}${ctl('close','关闭')}</div></div>`
}
let sequence=[],selectedRef=0;
function itemView(a,idx=0,compare=false){
  const gen=compare?a.generated:null;
  selectedRef=idx;
  const r=a.refs[idx], f=getRaw(r.t), isArt=art(r.t);
  const modelKey=models.has(a.id)?a.id:models.has(a.parent)?a.parent:null;
  const flags=a.evidence!=='原片可见'?'estimate':'';
  const marked=a.refs.filter(ref=>ref.box).length;
  const detail=r.crop?`<a class="display" target="_blank" rel="noopener" href="${file(r.crop)}"><img src="${file(r.crop)}" alt="${safe(a.name)} 局部"></a>`:original(f);
  const facts=[['空间',a.floor+' · '+a.room],['数量',a.quantity],['外观材质',a.material],['尺寸参照',a.scale],['建模建议',a.method]];
  const choices=a.refs.map((ref,i)=>{
    const count=a.refs.slice(0,i).filter(prev=>prev.t===ref.t).length;
    return `<button type="button" aria-pressed="${i===idx}" data-view="${i}" title="${ref.box?'查看局部':'查看全景'}">${ref.box?`<img src="${file(ref.crop)}" alt="">`:''}${getRaw(ref.t).label}${count?' · '+(count+1):''}</button>`;
  });
  if(a.generated)choices.unshift(`<button type="button" class="aiChoice" data-toggle="compare" aria-pressed="${!!gen}"><img src="${file(a.generated.file)}" alt="">${gen?'退出对照':'AI 补图'}</button>`);
  const where=isArt?'补绘来源':'原片位置';
  const assetLink=k=>`<a href="#${k}">${k}　${safe(byId.get(k).name)} ↗</a>`;
  const group=a.parent?`<dt>所属主件</dt><dd>${assetLink(a.parent)}</dd>`:(a.parts?`<dt>配套随件</dt><dd>${a.parts.map(assetLink).join('<br>')}</dd>`:'');
  const pictures=gen?`<figure><figcaption class="section-title"><span>AI 补图 · ${gen.pixels.join(' × ')}</span> <a href="${file(gen.file)}" download class="sourceLink">保存 PNG ${icon('download',14)}</a></figcaption>
    <a class="display synthetic" href="${file(gen.file)}" target="_blank" rel="noopener"><img src="${file(gen.file)}" alt="AI 辅助补全"></a></figure>
    <figure><figcaption class="section-title">${gen.inputs.includes(r.crop)?'输入局部':r.crop?'参考局部':'补充全景'} · ${f.label} ${link(r.file,'看原图')}</figcaption>${detail}</figure>`:`<figure><figcaption class="section-title">${r.crop?`<span>局部 · ${r.pixels.join(' × ')}</span> <a href="${file(r.crop)}" download="${a.id}-${r.crop.split('/').pop()}" class="sourceLink">保存 PNG ${icon('download',14)}</a>`:`<span>补充视角 · ${f.label}</span>${link(r.file,'看原图')}`}</figcaption>${detail}</figure>
    ${r.crop?`<figure><figcaption class="section-title">${where} · ${f.label} ${link(r.file,'看原图')}</figcaption>${original(f,r.box)}</figure>`:''}`;
  return head(a.name,`<b class="code">${a.id}</b>　·　${a.role==='空间'?'空间参考':a.role}　·　${a.category}`,sequence.indexOf(a.id),sequence.length)+
    `<div class="content"><div class="itemPanel ${gen?'compareAI':r.crop?'':'contextOnly'}">
    ${pictures}
    <div class="desc"><div class="badges"><span class="badge ${gen?'estimate':flags}">${gen?'AI 补图 · 推定':a.evidence}</span><span>${priority[a.priority]}</span>
      ${a.generated?`<button class="subtle compare" data-toggle="compare">${gen?'返回实拍':'对比 AI 补图'} ${icon('next',12)}</button>`:''}</div>
      ${modelKey?`<p class="badges"><a class="export" href="models.html#${modelKey}">${a.parent?'查看所属主件':'打开 3D 模型'} ↗</a></p>`:''}
      <p class="description">${safe(gen?gen.note:a.notes)}</p><dl>${group}${facts.map(([k,v])=>`<dt>${k}</dt><dd>${safe(v)}</dd>`).join('')}
        <dt>${a.role==='主件'?'还原重点':'处理方式'}</dt><dd>${safe(a.brief)}</dd>
        ${gen?`<dt>生成记录</dt><dd>${link(gen.file.replace(/[^/]+$/,'prompt.json'),'ImageGen 提示词与输入图')}</dd>`:''}
      </dl>
    </div></div>
    <div class="refSection"><div class="caption">切换参考　·　${marked} 张局部图${a.refs.length>marked?'，另含 '+(a.refs.length-marked)+' 帧全景':''}</div>
    <div class="refs">${choices.join('')}</div>
    <div class="info">${isArt?`<a target="_blank" rel="noopener" href="../villa-concept/方案A/原片层级校准稿/index.html">校准稿 ↗</a>`:`<a href="#t-${r.t}">同帧物品（${f.ids.length}） →</a>`}
    <span>${safe(f.title)}　·　${safe(f.note)}</span></div></div></div>`
}
function frameView(f){
  const related=[...new Set(times.filter(h=>h.shot===f.shot).flatMap(h=>h.ids))];
  const ids=f.ids.length?f.ids:related;
  const tags=ids.map(id=>{
    const a=byId.get(id);
    const ref=a.refs.find(v=>v.t===f.t&&v.box)||a.refs[0];
    return `<a href="#${id}" class="mini" data-asset="${id}" data-second="${f.t}"><img loading="lazy" src="${file(ref.crop)}" alt=""><span class="code">${id}</span><span>${safe(a.name)}</span><span class="room">${a.room}</span>${icon('next',14)}</a>`
  });
  return head(f.label+'　'+f.title,f.room+'　·　'+(f.key?'关键视角':f.kind),sequence.indexOf(f.t),sequence.length)+
    `<div class="content framePanel"><figure><figcaption class="section-title">原片 · 1080 × 1920 ${link(f.file,'看原图')}</figcaption>
    ${f.kind==='排除'?'<div class="display">此帧为插播，未收录物品</div>':original(f)}</figure>
    <div class="desc"><p class="description">${safe(f.note)}</p>
    <div class="section-title">${f.ids.length?'引用本帧的物品':related.length?'同镜头其他帧引用的物品':'没有直接引用'}　·　${ids.length} 项</div>
    <div id="siblings">${tags.join('')}</div></div></div>`
}
function mount(html){
  $('inner').innerHTML=html;
  if(!viewer.open)viewer.showModal();
  viewer.scrollTop=0;
  viewer.querySelector('.close').focus({preventScroll:true});
}
function viewRef(idx,toggle=false){
  const top=viewer.scrollTop;
  const comparing=!!viewer.querySelector('.compareAI');
  $('inner').innerHTML=itemView(byId.get(active),idx,toggle?!comparing:comparing);
  viewer.scrollTop=top;
  viewer.querySelector(toggle?'.compare':'.refs [data-view][aria-pressed=true]').focus({preventScroll:true});
}
function hoverAsset(e){
  const row=e.target.closest('.mini');
  const border=viewer.querySelector('.outline');
  if(typeof active!=='number'||!border)return;
  const ref=row&&byId.get(row.dataset.asset).refs.find(r=>r.t===active&&r.box);
  border.hidden=!ref;
  if(ref)border.style.cssText=bounds(ref.box);
}
function setTab(next){
  tab=next;
  for(const p of ['items','frames','notes'])$(p).hidden=p!==tab;
  for(const a of document.querySelectorAll('[data-page]')){
    if(a.dataset.page===tab)a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  if(tab==='frames'&&!$('filmstrip').childElementCount)renderFrames();
  if(tab==='notes'&&!$('findings').childElementCount)notes();
  const dest=tab==='items'?mode:tab==='frames'?'frames':'items';
  const text=dest==='frames'?'逐秒核对':modes[dest].name;
  $('export').href=dest==='generated'?'generated.zip':dest+'.csv';
  $('export').download=dest==='generated'?'家具补图与原片参考.zip':text+'清单.csv';
  $('export').querySelector('span').textContent=dest==='generated'?'下载补图包':tab==='frames'?'导出帧表':'导出'+text;
}
function route(){
  const key=location.hash.slice(1),a=byId.get(key), previous=active;
  if(a){
    const from=typeof previous==='number'?a.refs.findIndex(r=>r.t===previous):-1;
    active=key;
    sequence=(shown.includes(a)&&tab==='items'?shown:items.filter(x=>x.role===a.role)).map(x=>x.id);
    const compare=from<0&&tab==='items'&&mode==='generated'&&!!a.generated;
    const start=compare?a.refs.findIndex(r=>r.crop===a.generated.inputs[0]):0;
    mount(itemView(a,from>-1?from:Math.max(start,0),compare));
  }else if(/^t-\d+$/.test(key)&&times[Number(key.slice(2))]){
    active=Number(key.slice(2));
    if(previous===null&&tab!=='notes')setTab('frames');
    sequence=(tab==='frames'&&visibleTimes.includes(times[active])?visibleTimes:times).map(x=>x.t);
    mount(frameView(times[active]));
  }else{
    active=null;
    if(viewer.open)viewer.close();
    if(Object.hasOwn(modes,key)&&key!==mode)changeMode(key);
    setTab(['frames','notes'].includes(key)?key:'items');
    if(previous===null)window.scrollTo(0,0);
  }
}
function action(kind){
  if(kind==='close'){
    history.replaceState(null,'','#'+(tab==='items'?mode:tab));
    route();
    return;
  }
  const i=sequence.indexOf(active)+(kind==='prev'?-1:1);
  if(i>=0&&i<sequence.length){
    const key=sequence[i];
    history.replaceState(null,'','#'+(typeof key==='number'?'t-':'')+key);
    route();
  }
}
viewer.addEventListener('click',e=>{
  if(e.target===viewer){action('close');return}
  const b=e.target.closest('button');
  if(b?.dataset.action)action(b.dataset.action);
  else if(b?.dataset.toggle==='compare')viewRef(selectedRef,true);
  else if(b?.dataset.view!==undefined)viewRef(+b.dataset.view);
});
viewer.addEventListener('cancel',e=>{e.preventDefault();action('close')});
viewer.addEventListener('keydown',e=>{
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();action(e.key==='ArrowLeft'?'prev':'next')}
});
viewer.addEventListener('mouseover',hoverAsset);
viewer.addEventListener('focusin',hoverAsset);
window.addEventListener('hashchange',route);
changeMode('items');
route();

