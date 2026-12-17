"""Uniform Blender views of raw, unmodified 4-step output. Geometry evaluation only."""
from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from build import base,coords,pose,rig,shoot,ROOT
from mathutils import Vector
for f in sorted((ROOT/'research'/'four-step').glob('*/4step/sdf.glb')):
    s=base();bpy.ops.import_scene.gltf(filepath=str(f))
    obs=[o for o in s.objects if o.type=='MESH']
    cloud=coords(obs)
    lo,hi=Vector(cloud.min(axis=0)),Vector(cloud.max(axis=0))
    c=rig(s,(hi+lo)*.5,max(hi-lo),False,lo.z)
    for a,name in [(90,'front'),(-35,'reverse')]:
        pose(c,cloud,a,6)
        shoot(s,f.with_name(name+'.jpg'),500,5)

