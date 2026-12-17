"""Check continuous camera motion, shoulder space and close approaches in the saved project."""
from pathlib import Path
import math, json
import bpy
from mathutils import Vector
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from walk_paths import W,OUT as O
s=bpy.context.scene
data=json.loads((W/'path.json').read_text())
assert len(s.timeline_markers)==0 and len([c for c in s.objects if c.type=='CAMERA'])==1
cam=s.camera
assert not list(bpy.data.libraries)
images=[x for x in bpy.data.images if x.users and x.source=='FILE' and x.type=='IMAGE']
assert all(x.packed_file for x in images)
hits={};speed=[];rpm=[];edge=[];door=0
previous=None;dist=0.
dirs=[Vector((math.cos(math.pi*i/12),math.sin(math.pi*i/12),0)) for i in range(24)]
for j,row in enumerate(data):
    f,x,y,z,yaw,pitch,ev,ph=row
    s.frame_set(f)
    assert s.camera==cam and abs(cam.data.lens-17.9)<.001
    assert (cam.location-Vector((x,y,z))).length<.001
    if previous is not None:
        d=math.hypot(x-previous[1],y-previous[2]);dist+=d
        speed.append(d*30)
        rpm.append(abs(yaw-previous[4])*30)
    if previous is not None and previous[2]<4.32<=y:door=f
    previous=row
    if (f-1)%3:continue
    deps=bpy.context.evaluated_depsgraph_get()
    for h in (.13,.44,.746,.95,1.23,z,1.67):
        start=Vector((x,y,h))
        for direction in dirs:
            yes,pt,normal,_,ob,_=s.ray_cast(deps,start,direction,distance=.56)
            if not yes:continue
            m=(pt-start).length
            if m<.255:edge.append((f,round(m,4),ob.name))
            if m<hits.get(ob.name,[10])[0]:hits[ob.name]=(m,f,h)
    if j%150==0:print('checked',f,flush=True)
nearest=sorted([[round(v[0],4),v[1],round(v[2],4),k] for k,v in hits.items()])[:20]
info=dict(frames=len(data),fps=s.render.fps,cameras=1,lens_mm=round(cam.data.lens,2),step_m=round(dist,3),peak_speed_m_s=round(max(speed),4),
          max_turn_deg_s=round(max(rpm),4),door_frame=door,packed_textures=len(images),nearest=nearest,nearer_than_255mm=len(edge))
print(info)
(O/'path-check.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')

