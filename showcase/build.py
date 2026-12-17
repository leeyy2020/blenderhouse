"""Rebuild the local presentation data. --portable embeds every presentation resource offline."""
import argparse, base64, json, math, mimetypes, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT/'面试材料'
WALK=ROOT/'renders/ground-walk-v2'
def read(p):return (ROOT/p).read_text(encoding='utf-8')
def data(p):return json.loads(read(p))
def jsdata(p):return json.loads(read(p).split('=',1)[1].strip().rstrip(';'))
def rel(p):return str((ROOT/p).relative_to(ROOT))
def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def texts():
    starts=['0:00','0:30','1:20','2:00','2:43','3:23','4:10','5:00']
    cues=['静音播放原片。第 8 秒出现餐桌时，按空格暂停。','先看全屋，再点“一层与后院”，然后切到“书房夹层”。','滚动图墙，再点第一张餐椅。看完实拍按 Esc 关图。','点第一张餐椅，拖动旋转。切到“初稿”对照，再按 Esc。','先对照两张俯视图。最后一句点“楼梯与电梯”。','预演自动播放。讲到餐桌时，点“对照灰模与灯光测试帧”。','灰模和成片同步播放。第 14 秒指向右侧镜中的跑步机，走到后院后收尾。']
    notes=[x.strip().split('\n',1) for x in read('showcase/talk.txt').split('# ') if x.strip()]
    assert len(notes)==len(cues)==len(starts)-1
    return [dict(head=h,paragraphs=p.strip().split('\n\n'),cue=cues[i],start=starts[i],end=starts[i+1]) for i,(h,p) in enumerate(notes)]
def route_svg(plan):
    overlay='''<polyline id="route" stroke-width=".052" stroke="#728879" stroke-dasharray=".068 .108" fill="none"/>
<polyline id="progress" fill="none" stroke="#265c49" stroke-width=".068"/>
<g id="cursor"><path d="M0 0L-1.4 2.45A2.82 2.82 0 0 0 1.4 2.45Z" fill="url(#look)"/><circle r=".177" fill="#d66c37" stroke="white" stroke-width=".053"/><path d="M-.063 .258L0 .35 .063 .258Z" fill="#c95f28" stroke="#c95f28" stroke-width=".04"/></g>'''
    svg=read(plan).replace('<g id="walkOverlay"></g>',overlay)
    assert 'id="cursor"' in svg
    return svg
def generate():
    files={}
    def add(key,path):
        assert (ROOT/path).is_file(),path
        files[key]=rel(path)
        return key
    catalog=jsdata('catalog/data.js')
    fs=catalog['frames']
    add('f0',fs['0']['file'])
    add('original','villa-concept/方案A/原片参考/原片.mp4')
    prompts={}
    def preview(stem,original):
        f=HERE/'media/gallery'/(stem+'.webp')
        return f if f.is_file() and f.stat().st_mtime>=(ROOT/original).stat().st_mtime else original
    items=[m for m in catalog['items'] if m['role']=='主件']
    # The opening example is the same G020 chair used on the following model screen.
    def order(m):
        k=m['id']
        return ('GBU'.index(k[0]),k!='G020',k)
    for m in sorted(items,key=order):
        k=m['id']
        record=data(f'references/{k}/generated/prompt.json')
        assert k==record['id'] and record['prompt'] and record['paths']
        src=[]
        for i,path in enumerate(record['paths']):
            stamp=Path(path).stem.replace('m',':').rstrip('s')
            src.append(dict(img=add(k+'-ref'+str(i),path),t=stamp))
        thumb=add(k+'-thumb',preview(k+'-thumb',record['file']))
        prompts[k]=dict(name=m['name'],room=m['room'],floor=m['floor'],brief=m.get('brief') or m['notes'],
                        crops=src,prompt=record['prompt'],note=record['note'],
                        pic=add(k+'-large',record['file']),thumb=thumb)
    assert len(prompts)==74 and len({files[p['pic']] for p in prompts.values()})==74
    library=[]
    for m in jsdata('catalog/viewer/library.js'):
        k=m['id']
        assert k in prompts
        fileset=Path(m['folder'])
        assert (ROOT/fileset/m['model']).exists() and (ROOT/fileset/m['source']).exists()
        assert (ROOT/'catalog/viewer/mesh'/(k+'.js')).is_file()
        views={v:add(k+'-'+v,fileset/(v+'.jpg')) for v in ('side','back')}
        if m['method']!='Blender':
            draft=HERE/'media/meshes'/(k+'-draft.png')
            if draft.is_file():views['draft']=add(k+'-draft',draft)
        m.update(img=add(k,fileset/'preview.jpg'),note=m['estimate'],views=views)
        library.append(m)
    assert len(library)==27
    add('assemblyPlan',WALK/'组装/plan.jpg')
    add('step18',WALK/'餐桌-灰模.jpg')
    add('still',WALK/'餐桌-写实测试.jpg')
    add('poster',WALK/'入户.jpg')
    add('walk',WALK/'一层-连续运镜-60帧.mp4')
    concept_dir=ROOT/'villa-concept/方案A/原片层级校准稿'
    concepts=data('showcase/concepts.json')
    for i,floor in enumerate(concepts):
        floor['plan']=add('concept-plan-'+str(i),concept_dir/floor['plan'])
        floor['art']=[dict(title=title,img=add('concept-room-'+str(n),next(concept_dir.glob(f'{n:02}-*.jpg')))) for n,title in floor['art']]
    # A data URL lets WebGL sample a local image when opened directly with file://.
    space=data('showcase/space_views.json')
    panoramas={}
    for c in space:
        k=c['id']
        c['img']=add('space-'+k,WALK/'组装'/f'{k}.jpg')
        pos,to,lens,ev,shift=c.pop('camera')
        c.update(x=pos[0],y=pos[1],heading=math.degrees(math.atan2(to[0]-pos[0],to[1]-pos[1])),lens=lens,shift=shift)
        panoramas[k]='data:image/jpeg;base64,'+base64.b64encode((WALK/'组装'/f'{k}-360.jpg').read_bytes()).decode('ascii')
    # The floor diagram and film share one camera. Never re-key the points in the browser.
    route=jsdata(WALK/'route.js')
    checks=data(WALK/'path-check.json')
    assert len(route)==checks['frames']==1080 and checks['nearer_than_255mm']==0
    length=sum(math.dist(p[:2],u[:2]) for p,u in zip(route,route[1:]))
    assert abs(length-checks['step_m'])<.001
    table=min(hit[0] for hit in checks['nearest'] if '桌板' in hit[-1])
    motion=dict(metres=round(length,1),table_cm=round(100*table))
    plan=concept_dir/'布局示意/一层-修订.svg'
    add('groundDiagram',plan)
    svg=route_svg(plan)
    source=re.search('id="catalog">(.+?)</script>',read('villa-concept/方案A/原片参考/index.html'),re.S)
    book=json.loads(source[1])
    for final in (WALK/'RoomTour.mp4', WALK/'一层-RoomTour.mp4'):
        if final.is_file() and final.stat().st_size>0:
            add('final',final)
            break
    if (WALK/'关键画面/0001-入户.jpg').is_file():
        add('finalPoster',WALK/'关键画面/0001-入户.jpg')
    else:
        files['finalPoster']=files['poster']
    model=data('assets/checks.json')['assets']
    chair=next(m for m in model if m['id']=='G020')
    assert len(chair['feet'])==4 and max(map(abs,chair['feet']))<.0002
    notes=texts() if (HERE/'talk.txt').is_file() else []
    return dict(files=files,concepts=concepts,space=space,panoramas=panoramas,library=library,prompts=prompts,route=route,motion=motion,svg=svg,notes=notes,source=book['link'].split('?')[0],author=book['author'],title=book['title'],portable=False)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--portable',action='store_true')
    arg=parser.parse_args()
    d=generate()
    (HERE/'data.js').write_text('window.STORY='+dump(d)+';\n')
    print('Presentation resources',len(d['files']))
    if not arg.portable:return
    OUT.mkdir(exist_ok=True)
    d['portable']=True
    html=read('index.html').replace('<link rel="stylesheet" href="showcase/style.css">','<style>'+read('showcase/style.css')+'</style>')
    html=html.replace('<script src="showcase/story.js"></script>','<script>'+read('showcase/story.js')+'</script>')
    left,right=html.split('<script src="showcase/data.js"></script>')
    sources=d.pop('files')
    for k,prompt in d['prompts'].items():
        variants=[(prompt['pic'],k)]+[(r['img'],r['img']) for r in prompt['crops']]
        for key,stem in variants:
            src=ROOT/sources[key]
            webp=HERE/'media/gallery'/(stem+'.webp')
            if webp.is_file() and webp.stat().st_mtime>=src.stat().st_mtime:sources[key]=rel(webp)
    # The standalone file only inflates a mesh after the user selects it.
    for model in d['library']:
        k=model['id']
        packed=HERE/'media/meshes'/(k+'.glb.gz')
        original=ROOT/model['folder']/model['model']
        source=packed if packed.is_file() and packed.stat().st_mtime>=original.stat().st_mtime else original
        model['packed']=source==packed
        sources[k+'-geo']=rel(source)
    viewer=read('catalog/viewer/model-viewer.local.js')
    license_text=read('catalog/viewer/LICENSE.txt')
    assert '</script' not in viewer.lower() and '</script' not in license_text.lower()
    inline='<script type="text/plain" id="modelViewerLicense">'+license_text+'</script>\n<script>'+viewer+'\n</script>'
    left=left.replace('<script src="catalog/viewer/model-viewer.local.js"></script>',inline)
    target=OUT/'走进视频-离线演示.html'
    temp=target.with_suffix('.html.tmp')
    with temp.open('w',encoding='utf-8') as f:
        f.write(left+'<script>window.STORY='+dump(d)+';window.STORY.files={')
        for k,path in sources.items():
            mime=mimetypes.guess_type(path)[0] or 'image/webp'
            f.write(dump(k)+':"data:'+mime+';base64,')
            with (ROOT/path).open('rb') as src:
                while buf:=src.read(3*1024*512):
                    f.write(base64.b64encode(buf).decode('ascii'))
            f.write('",')
        f.write('};</script>'+right)
    temp.replace(target)
    print('Portable',target,target.stat().st_size)
if __name__=='__main__':main()
