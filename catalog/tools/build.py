"""Rebuild the file:// catalog from the reviewed source lists. Uses only Python's standard library and macOS ImageIO."""
from pathlib import Path
import argparse
import csv
import hashlib
from html import escape
import json
import re
import struct
import subprocess
import zipfile

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
SRC = HERE / 'source'
A = ROOT / 'villa-concept' / '方案A'
RAW = A / '原片参考'
ART = A / '原片层级校准稿'
ZONES = {
    'B': ('地下与夹层','lower','地下客厅 影音区 琴角 地下楼梯 书房夹层 储物间'),
    'G': ('一层与后院','ground','玄关 健身区 餐厨 阅读角 一层楼梯 后院 客卫'),
    'U': ('二层套房','upper','主卧 衣帽间 主卫 家政间 次卧 二层楼梯厅')
}
TYPES = '家具 软装 灯具 装饰 电器 厨卫 植物 建筑 设备 户外'.split()
EVIDENCE = ['原片可见','多视角推定','方案补绘']
FIELDS = 'id room name category quantity priority evidence marks notes material scale method'.split()
TITLES = '编号 楼层 空间 物品 类别 数量 优先级 依据 参考时间或补绘编号 摆位与还原要点 外观材质 尺寸参照 建模建议 进度 用途 制作说明 所属主件 配套编号 AI补图 补图说明 局部参考图 原始来源'.split()

def check(cond,msg):
    if not cond:
        raise ValueError(msg)

def entries(path):
    for no, row in enumerate(path.read_text().splitlines(),1):
        if row.strip() and not row.startswith('#'):
            yield f'{path.name} 第 {no} 行', [s.strip() for s in row.split('|')]

def original_catalog(folder):
    raw = (folder / 'index.html').read_text()
    return json.loads(re.search(r'<script [^>]*id="catalog"[^>]*>(.*?)</script>',raw,re.S)[1])

def clock(t):
    return f'{t//60:02}:{t%60:02}'

def collect_frames():
    keys = {item['t']:item for group in original_catalog(RAW)['groups'] for item in group['frames']}
    check(len(keys)==22, '原片关键视图数量异常')
    frames = {}
    for label,p in entries(SRC/'shots.txt'):
        span,room,title,note = p[:4]
        kind = p[4] if len(p)>4 else '实拍'
        ts = list(map(int,span.split('-')))
        for t in range(ts[0],ts[-1]+1):
            prefix = f'{t//60:02}m{t%60:02}s'
            im = keys[t]['path'] if t in keys else '逐秒补充/'+prefix+'.webp'
            path = RAW/im
            check(path.is_file() and t not in frames, f'{label} 时间或文件有误 {path}')
            frames[t] = dict(t=t,label=clock(t),file=str(path.relative_to(ROOT)),
                             title=keys.get(t,{}).get('title',title),note=note,room=room,
                             kind=kind,key=t in keys,ids=[],shot=span)
    check(list(frames)==list(range(145)), '必须完整覆盖 0 至 144 秒')
    for item in original_catalog(ART):
        code = 'J'+item['file'][:2]
        path = ART / item['file']
        check(path.is_file(),str(path))
        frames[code] = dict(t=code,label=code,file=str(path.relative_to(ROOT)),title=item['title'],
                            note=item['caption'],kind='校准稿',key=False,ids=[])
    return frames

def parse_items(frames):
    result = []
    seen = set()
    for zone,(floor,stem,rooms) in ZONES.items():
        for label,fields in entries(SRC/(stem+'.txt')):
            check(len(fields)==len(FIELDS) and all(fields), f'{label} 缺字段')
            item = dict(zip(FIELDS,fields))
            aid = item['id']
            check(aid not in seen and re.fullmatch(zone+r'\d{3}',aid),f'{label} 编号有误 {aid}')
            seen.add(aid)
            check(item['room'] in rooms.split(), f"{aid} 未登记的空间 {item['room']}")
            check(item['category'] in TYPES and item['priority'] in ('S','A','B') and
                  item['evidence'] in EVIDENCE, f'{label} 检查类别、优先级或证据')
            refs = []
            for token in item.pop('marks').split():
                src,_,rect = token.partition('@')
                t = int(src) if src.isdigit() else src
                check(t in frames, f'{aid} 无效参考 {t}')
                check(frames[t]['kind']!='排除', f'{aid} 排除插播画面')
                if aid not in frames[t]['ids']:
                    frames[t]['ids'].append(aid)
                ref = dict(t=t)
                if rect:
                    x,y,r,b = [int(q) for q in rect.split(',')]
                    check(0<=x<r<=1000 and 0<=y<b<=1000, f'{aid} 坐标越界 {token}')
                    basename = clock(t).replace(':','m')+'s' if isinstance(t,int) else 'design-'+t
                    count = sum(r['t']==t for r in refs)
                    if count:
                        basename += f'-{count+1}'
                        check(not any(prev['t']==t and prev.get('box')==[x,y,r,b] for prev in refs), f'{aid} 重复定位 {t}')
                    ref.update(box=[x,y,r,b],crop=f'references/{aid}/{basename}.png')
                refs.append(ref)
            check('box' in refs[0], f'{aid} 首个参考应有定位框')
            originals = len({r['t'] for r in refs if isinstance(r['t'],int)})
            if item['evidence']=='方案补绘':
                check(originals==0, f'{aid} 补绘仅引效果图')
            else:
                check(isinstance(refs[0]['t'],int), f'{aid} 主图应为原片')
                check(originals>=1+(item['evidence']=='多视角推定'), f'{aid} 依据不足')
            item.update(floor=floor,zone=zone,status='已盘点',refs=refs)
            result.append(item)
    return result

def curate(items,frames):
    records = {a['id']:a for a in items}
    for _,stem,_ in ZONES.values():
        for label,line in entries(SRC/(stem+'-focus.txt')):
            aid,role,note = line
            check(role in ('主件','随件','空间','略去') and note, label)
            a = records[aid]
            check('role' not in a, label+' 分组重复')
            if role in ('主件','随件'):
                check(a['evidence']!='方案补绘', label+' 仅收录有实拍的家具与陈设')
            if role=='随件':
                parent, note = note.split(' ',1)
                check(parent[0]==aid[0] and parent in records,label+' 找不到对应主件')
                a['parent'] = parent
                records[parent].setdefault('parts',[]).append(aid)
            a.update(role=role,brief=note)
    for a in items:
        check('role' in a, a['id']+' 缺分组')
        if a.get('parts'):
            check(a['role']=='主件',a['id']+' 不是主件')
    keep = [a for a in items if a['role']!='略去']
    for f in frames.values():
        f['ids'] = [k for k in f['ids'] if records[k]['role']!='略去']
        f['ids'].sort(key=lambda k:['主件','随件','空间'].index(records[k]['role']))
    return keep

def serialize(d):
    return json.dumps(d,ensure_ascii=False,indent=2)+'\n'

def write(p,content):
    if not p.exists() or p.read_text()!=content:
        p.write_text(content,encoding='utf-8')

def table(name,header,rows):
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def collect_supplements(items, complete):
    """Register newly supplied product references. Preserve hashes for previously verified inputs."""
    files = {p.parent.parent.name:p for p in (ROOT/'references').glob('*/generated/prompt.json')}
    ids = {a['id'] for a in items if a['role']=='主件'}
    check(set(files)<=ids,'生成图编号不对应主件')
    if complete:
        check(set(files)==ids, '缺少主件补图 '+', '.join(sorted(ids-set(files))))
    old = {j['id']:j for j in json.loads((SRC/'prompts.json').read_text())}
    check(set(old)<=set(files),'已有补图缺少生成记录')
    jobs=[]
    for a in items:
        k=a['id']
        if k not in files:
            continue
        job=json.loads(files[k].read_text())
        check(job['id']==k and job['prompt'].strip() and job['note'].strip(),k+' 提示词或说明缺失')
        check(job['paths'] and set(job['paths'])<={r['crop'] for r in a['refs'] if 'crop' in r and isinstance(r['t'],int)},k+' 请核对输入来源')
        image=ROOT/job['file']
        check(image.parent==files[k].parent and image.suffix=='.png',k+' 输出路径有误')
        with image.open('rb') as f:
            header=f.read(26)
        check(header.startswith(b'\x89PNG') and header[25] in (4,6),k+' 需要含透明通道的 PNG')
        job['method']='内置 ImageGen'
        for key,hashes in [('sha256',hashlib.sha256(image.read_bytes()).hexdigest()),
                           ('inputSHA256',[hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in job['paths']])]:
            if k in old and old[k]['file']==job['file']:
                check(old[k][key]==hashes,k+' 已收录图片发生变化，请使用新版本号')
            check(job.get(key,hashes)==hashes,k+' 图片与生成记录不符')
            job[key]=hashes
        jobs.append(job)
    check(len({j['sha256'] for j in jobs})==len(jobs),'主件之间存在相同的补图')
    write(SRC/'prompts.json',serialize(jobs))

def pack_supplements(items):
    # Use project-relative paths so the prompt log can locate every input in the zip.
    jobs = json.loads((SRC/'prompts.json').read_text())
    packed = [HERE/'generated.csv',SRC/'prompts.json',HERE/'generated.html']
    by_id = {a['id']:a for a in items}
    groups = {}
    for job in jobs:
        image = ROOT/job['file']
        packed.extend([image,image.with_name('prompt.json')])
        packed.extend(ROOT/p for p in job['paths'])
        a=by_id[job['id']]
        view = a['generated']
        times = {r['crop']:clock(r['t']) for r in a['refs'] if r.get('crop') and isinstance(r['t'],int)}
        refs = ''.join(f'<a href="../{p}" target="_blank" rel="noopener"><img loading="lazy" src="../{p}" alt="{times[p]}"><span>{times[p]}</span></a>' for p in job['paths'])
        group=groups.setdefault(a['floor'],[])
        group.append(f"""<article id="{a['id']}">
        <a class="object" href="../{job['file']}" target="_blank" rel="noopener"><img loading="lazy" alt="{escape(a['name'])}" src="../{job['file']}"></a>
        <h3><code>{a['id']}</code> {escape(a['name'])}</h3>
        <div class="meta">{a['room']}　·　{a['quantity']}　·　{' × '.join(map(str,view['pixels']))}</div>
        <p>{escape(job['note'])}</p><div class="thumbs">{refs}</div>
        <div class="links"><a href="../{job['file']}" download>保存 PNG ↓</a><a target="_blank" rel="noopener" href="../{image.with_name('prompt.json').relative_to(ROOT)}">提示词 ↗</a></div>
        </article>""")
    sections = ''.join(f'<section id="zone{i}"><h2>{name} <small>{len(cards)} 项</small></h2><div class="grid">{"".join(cards)}</div></section>' for i,(name,cards) in enumerate(groups.items()))
    nav = ''.join(f'<a href="#zone{i}">{name} <code>{len(cards)}</code></a>' for i,(name,cards) in enumerate(groups.items()))
    page = (HERE/'tools/sheet.html').read_text()
    write(HERE/'generated.html',page.replace('[[sections]]',sections).replace('[[nav]]',nav).replace('[[count]]',str(len(jobs))))
    tmp=HERE/'generated.zip.tmp'
    with zipfile.ZipFile(tmp,'w') as z:
        for p in dict.fromkeys(packed):
            z.write(p,p.relative_to(ROOT),compress_type=zipfile.ZIP_STORED if p.suffix=='.png' else zipfile.ZIP_DEFLATED)
    tmp.replace(HERE/'generated.zip')

def extract(items,frames):
    # Only re-export changed regions. A source image is opened once for all its regions.
    tasks = []
    checksums = {}
    for item in items:
        for ref in item['refs']:
            source = frames[ref['t']]['file']
            ref['file'] = source
            if 'crop' not in ref:
                continue
            out = ROOT / ref['crop']
            out.parent.mkdir(exist_ok=True,parents=True)
            if source not in checksums:
                checksums[source] = hashlib.sha256((ROOT/source).read_bytes()).hexdigest()
            signature = checksums[source] + str(ref['box'])
            old = out.parent/'reference.json'
            prev = json.loads(old.read_text())['refs'] if old.exists() else []
            ref['sha256'] = checksums[source]
            if out.exists() and any(p.get('crop')==ref['crop'] and p.get('sha256','')+str(p.get('box'))==signature for p in prev):
                continue
            tasks.append(dict(source=source,output=ref['crop'],box=ref['box']))
    if tasks:
        print('导出定位区域',len(tasks),flush=True)
        subprocess.run(['swift',str(HERE/'tools/extract.swift')],cwd=ROOT,
                       input=serialize(tasks).encode(),check=True)
    generated = json.loads((SRC/'prompts.json').read_text())
    for job in generated:
        a = next(s for s in items if s['id']==job['id'])
        image = ROOT/job['file']
        check(a['role']=='主件' and image.is_file(), job['id']+' 补图或分组有误')
        check(hashlib.sha256(image.read_bytes()).hexdigest()==job['sha256'],str(image))
        check(set(job['paths'])<={r.get('crop') for r in a['refs']}, job['id']+' 输入图与编号不符')
        check([hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in job['paths']]==job['inputSHA256'],job['id']+' 补图参考发生变更')
        with image.open('rb') as f:
            dims = struct.unpack('>II',f.read(24)[16:])
        a['generated']=dict(file=job['file'],note=job['note'],pixels=dims,inputs=job['paths'])
        a['status']='已补单品图'
        write(image.with_name('prompt.json'),serialize(job))
    for item in items:
        key=item.get('parent',item['id'])
        model = next((ROOT/'assets').glob('*/'+key+'/asset.json'), None)
        if model:
            packaged = json.loads(model.read_text())
            if item['id']==key or item['id'] in packaged.get('parts',{}):
                item['status']='三维初版' if item['id']==key else '已随主件制作'
                item['model']=str(model.relative_to(ROOT))
        folder = ROOT / 'references' / item['id']
        for ref in item['refs']:
            if 'crop' not in ref:
                continue
            with (ROOT/ref['crop']).open('rb') as f:
                data = f.read(24)
                check(data.startswith(b'\x89PNG'), ref['crop']+' 文件有误')
                ref['pixels'] = list(struct.unpack('>II',data[16:]))
        write(folder/'reference.json', serialize(item))
        for ref in item['refs']:
            ref.pop('sha256',None)

def main():
    parser=argparse.ArgumentParser(description='重建本地物品图册，不调用生成模型')
    parser.add_argument('--collect',action='store_true',help='登记已落盘的单品参考图')
    parser.add_argument('--complete',action='store_true',help='检查所有主件均已补图并登记')
    options=parser.parse_args()
    frames = collect_frames()
    items = curate(parse_items(frames),frames)
    if options.collect or options.complete:
        collect_supplements(items,options.complete)
    extract(items,frames)
    rows = []
    for a in items:
        rows.append([a[k] for k in 'id floor room name category quantity priority evidence'.split()]
            + [' / '.join(dict.fromkeys(frames[r['t']]['label'] for r in a['refs']))]
            + [a[k] for k in 'notes material scale method status'.split()]
            + [a['role'],a['brief'],a.get('parent',''),' '.join(a.get('parts',[]))]
            + [a.get('generated',{}).get(k,'') for k in ('file','note')]
            + [' | '.join(r['crop'] for r in a['refs'] if 'crop' in r),' | '.join(dict.fromkeys(r['file'] for r in a['refs']))])
    for key,name in [('主件','items'),('随件','parts'),('空间','spaces'),('补图','generated')]:
        filtered = [r for a,r in zip(items,rows) if (a['role']==key or key=='补图' and 'generated' in a)]
        print(key,len(filtered))
        table(name+'.csv',TITLES,filtered)
    pack_supplements(items)
    times = [frames[t] for t in range(145)]
    table('frames.csv',['累计秒','时间码','空间','镜头','画面类别','关键帧','核对记录','直接引用编号','原片文件'],
          ([f['t'],f['label'],f['room'],f['title'],f['kind'],'是' if f['key'] else '否',f['note'],' '.join(f['ids']),f['file']] for f in times))
    zones = [dict(key=k,title=title,rooms=[r for r in rooms.split() if any(a['room']==r for a in items)]) for k,(title,_,rooms) in ZONES.items()]
    data = dict(items=items,frames=frames,zones=zones,categories=TYPES,evidence=EVIDENCE)
    # A local script works without a server even when the browser forbids file:// fetch.
    write(HERE/'data.js','window.VILLA_DATA = '+serialize(data).rstrip()+';\n')
    print('资产',len(items),'参考',sum(len(a['refs']) for a in items),'定位图',
          sum('crop' in r for a in items for r in a['refs']),'空间',sum(len(z['rooms']) for z in zones))
    print('未直接引用的关键帧', [f['label'] for f in times if f['key'] and not f['ids']])

if __name__=='__main__':
    main()
