"""Index the complete room assets and create local, lazy-loaded WebGL payloads."""
from pathlib import Path
import struct,json,csv,base64,hashlib,zipfile,sys
ROOT=Path(__file__).resolve().parents[2]
web=ROOT/'catalog'
CACHE=web/'viewer'/'mesh'
CACHE.mkdir(exist_ok=True,parents=True)
ground=[a for a in json.loads((web/'data.js').read_text().split(' = ',1)[1].strip()[:-1])['items'] if a['zone']=='G' and a['role']=='主件']
allitems=[]
complete='--complete' in sys.argv
for a in ground:
    k=a['id'];dest=ROOT/'assets'/a['room']/k
    if not complete and not (dest/'side.jpg').exists():continue
    row=json.loads((dest/'asset.json').read_text())
    paths=[dest/p for p in ('preview.jpg','back.jpg','side.jpg',row['source'],row['model'])]
    assert all(p.is_file() and p.stat().st_size>1000 for p in paths),k
    assert set(row['parts'])==set(a.get('parts',[])),(k,row['parts'],a.get('parts'))
    data=paths[-1].read_bytes()
    magic,ver,size,n,tag=struct.unpack_from('<4sIIII',data)
    assert magic==b'glTF' and ver==2 and size==len(data)
    js=json.loads(data[20:n+20]);offset=28+n
    prims=[p for m in js['meshes'] for p in m['primitives']]
    assert all(p['attributes'].keys()>={'NORMAL','POSITION','TEXCOORD_0'} for p in prims),k
    assert js['materials'] and not any('uri' in im for im in js.get('images',[]))
    sizes=[]
    for im in js.get('images',[]):
        view=js['bufferViews'][im['bufferView']];start=offset+view.get('byteOffset',0)
        if im['mimeType']=='image/png':
            dims=struct.unpack('>II',data[start+16:start+24]);sizes.append(' × '.join(map(str,dims)))
        else:sizes.append(im['mimeType'])
    pixal=k in ('G008','G020','G055')
    if pixal:assert sizes.count('4096 × 4096')>=2,(k,sizes)
    version=hashlib.sha256(data).hexdigest()
    row.update(triangles=sum(js['accessors'][p['indices']]['count']//3 for p in prims),materials=len(js['materials']),textures=sizes,
               method='Pixal3D + Blender' if pixal else 'Blender',sizeMB=round(len(data)/1048576,1),category=a['category'],
               sha256=version,visible=a['evidence'],estimate=a['generated']['note'])
    cache=CACHE/(k+'.js')
    with cache.open('rb') if cache.exists() else open('/dev/null','rb') as f: prev=f.readline(80).decode().strip()
    if prev!='// '+version:
        with cache.open('wb') as f:
            f.write(('// '+version+'\nwindow.showMesh("'+k+'","').encode())
            f.write(base64.b64encode(data));f.write(b'");\n')
    allitems.append(row)
if complete:assert len(allitems)==27 and sum(len(x['parts']) for x in allitems)==13
(web/'viewer'/'library.js').write_text('window.groundModels = '+json.dumps(allitems,indent=2,ensure_ascii=False)+';\n')
with (ROOT/'assets'/'一层模型清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f)
    out.writerow('编号 空间 模型 场景数量 工艺 随件 宽m 深m 高m 网格物体 三角面 材质 贴图 Blender文件 GLB文件 三维缩略图 原片依据 推定信息'.split())
    for r in allitems:
        out.writerow([r['id'],r['room'],r['name'],r['quantity'],r['method'],' / '.join(r['parts']),*r['size'],r['objects'],r['triangles'],r['materials'],' / '.join(r['textures']),
                      *[r['folder']+'/'+p for p in (r['source'],r['model'],'preview.jpg')],r['visible'],r['estimate']])
print(len(allitems),'main',sum(len(r['parts']) for r in allitems),'parts',sum(r['triangles'] for r in allitems),'triangles')
if '--zip' in sys.argv:
    assert complete
    target=ROOT/'scenes'/'ground'/'一层单品与陈设.zip'
    with zipfile.ZipFile(target.with_suffix('.zip.tmp'),'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for r in allitems:
            for f in sorted((ROOT/r['folder']).rglob('*')):
                if f.is_file() and f.suffix.lower() in ('.glb','.blend','.jpg','.png','.json'):
                    z.write(f,f.relative_to(ROOT))
        for f in [ROOT/'assets'/'一层模型清单.csv',ROOT/'assets'/'checks.json',ROOT/'assets'/'README.md',target.parent/'一层陈设.blend',
                  *[target.parent/(k+'.jpg') for k in ['dining','patio','entry','reading']]]:
            z.write(f,f.relative_to(ROOT))
    target.with_suffix('.zip.tmp').replace(target)
