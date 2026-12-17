"""Reopen the published Blender files, compare their manifests and check geometry and dependencies."""
import bpy, numpy as np
import json,sys,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
checks=[]
def inspect(f):
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    assert not any(o.library for o in bpy.data.objects)
    missing=[i.name for i in bpy.data.images if i.type=='IMAGE' and i.source=='FILE' and i.users>0 and not i.packed_file]
    assert not missing, (f,missing)
    return len([i for i in bpy.data.images if i.packed_file])

for asset in sorted((ROOT/'assets').glob('*/*/asset.json')):
    a=json.loads(asset.read_text());k=a['id']
    files=inspect(asset.parent/a['source'])
    col=next(c for c in bpy.data.collections if c.name.startswith(k) and c.asset_data)
    objs=[o for o in col.all_objects if o.type=='MESH']
    assert len(objs)==a['objects'],(k,len(objs),a['objects'])
    n=0;zmin=100;feet=[]
    for o in objs:
        mesh=o.data
        assert mesh.uv_layers and mesh.materials and len(mesh.polygons)>0, (k,o.name)
        co=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',co)
        uv=np.empty(len(mesh.loops)*2,dtype='f');mesh.uv_layers.active.data.foreach_get('uv',uv)
        assert np.isfinite(co).all() and np.isfinite(uv).all()
        n+=len(co)//3
        tr=np.array(o.matrix_world)
        vert=co.reshape(-1,3)@tr[:3,:3].T+tr[:3,3]
        zmin=min(zmin,float(vert[:,2].min()))
        if k=='G008':
            feet=[float(vert[(vert[:,0]*x>0)&(vert[:,1]*y>0),2].min()) for y in [-1,1] for x in [-1,1]]
        if k=='G020' and '脚套' in o.name:feet.append(float(vert[:,2].min()))
    if feet:assert len(feet)==4 and max(map(abs,feet))<.0002,(k,feet)
    for m in a['parts']:assert any(m in o.name for o in objs),m
    if k not in ('G021','G054'):assert abs(zmin)<.0025,(k,zmin)
    checks.append(dict(id=k,meshes=len(objs),packedImages=files,localMinZ=round(zmin,6),feet=feet))
    print('VALID',k,files,n,round(zmin,5),feet,flush=True)
assert len(checks)==27
files=inspect(ROOT/'scenes'/'ground'/'一层陈设.blend')
assert len(bpy.data.scenes)==4 and all(s.camera for s in bpy.data.scenes)
print('COMBINED IMAGES',files)
names=[c.name for c in bpy.data.collections]
summary={}
for sc in bpy.data.scenes:
    contains=[c.name[:4] for c in sc.collection.children if c.name.startswith('G')]
    summary[sc.name]=contains
    print(sc.name,contains)
for k,n in (('G020',4),('G065',3),('G086',2)):
    assert sum(x.startswith(k+' · ') for x in names)==n,k
assert {q['id'] for q in checks}=={k for ks in summary.values() for k in ks}
assert sum('G066' in o.name for o in bpy.data.objects)==1
(ROOT/'assets'/'checks.json').write_text(json.dumps(dict(assets=checks,sets=summary),ensure_ascii=False,indent=2))
print('ALL GOOD')

