"""Render camera-matched room views and an open-top plan from the ground-floor walk. No changes saved to the Blender file."""
import bpy,os
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.frame_set(98)
s.timeline_markers.clear()
s.animation_data_clear()
v2='版本' in s and '复排' in s.name
default_dir=Path(bpy.data.filepath).parent/'组装' if v2 else Path(__file__).resolve().parent/'media/space'
P=Path(os.environ.get('OUTPUT',default_dir))
P.mkdir(exist_ok=True,parents=True)
if v2:
 # The apartment door is at rest for stills and 360s. Do not change the saved animation.
 hinge=bpy.data.objects['入户门 · 合页']
 hinge.animation_data_clear()
 hinge.rotation_euler.z=0
 bpy.context.view_layer.update()
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='METAL'
prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='METAL'
s.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
s.cycles.samples=int(os.getenv('SPP',36))
s.cycles.use_denoising=True
s.cycles.denoising_use_gpu=True
s.cycles.denoising_quality='HIGH'
s.cycles.denoising_prefilter='ACCURATE'
s.render.use_persistent_data=True
s.render.use_motion_blur=False
s.render.resolution_percentage=int(os.getenv('SCALE',100))
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=94
s.render.resolution_x=1920;s.render.resolution_y=1080
cam=bpy.data.objects.new('空间复核相机',bpy.data.cameras.new('空间机位'))
s.collection.objects.link(cam)
s.camera=cam;cam.data.clip_start=.035
import json
views={row['id']:row['camera'] for row in json.loads(Path(os.getenv('SPACE_VIEWS',Path(__file__).with_name('space_views.json'))).read_text())}
def render(key):
 s.render.filepath=str(P/(key+'.jpg'))
 bpy.ops.render.render(write_still=True)
selected=os.getenv('VIEWS',','.join([*views,'plan']) if v2 else 'wide,island,return,reading,plan').split(',')
for key in selected:
 if key=='plan':continue
 pos,target,lens,exposure,shift=views[key]
 cam.data.lens=lens;cam.data.shift_y=shift
 cam.location=pos;cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 s.view_settings.exposure=exposure
 if os.getenv('PANO','1')=='1':
  cam.data.type='PANO'
  cam.data.panorama_type='EQUIRECTANGULAR';cam.data.shift_y=0
  s.render.resolution_x=4096;s.render.resolution_y=2048
 render(key+('-360' if cam.data.type=='PANO' else ''))
if 'plan' in selected:
 # Hide overhead fixtures and out-of-shot set extensions only for the plan camera.
 for obj in s.objects:
  if obj.type not in ('MESH','CURVE'):continue
  col=obj.users_collection[0].name
  if v2 and obj.name.startswith(('门外','电梯层门上封','健身房过梁','健身房上收边')):obj.hide_render=True
  if col.startswith(('参考布景','03 ·','09 ·','G021 ·','G054 ·')) or col.endswith(('绿植带 25','绿植带 26','绿植带 27')) or obj.name.startswith(('G014','G015','G012 · 窗外','G088','借景','窗外 ·','居室暗门墙','窗顶梁','厨房窗顶','落地门上横梁','门顶','咖啡柜上封','门套上横档')):
   obj.hide_render=True
 for o in s.objects:
  if o.type=='LIGHT':
   if o.data.type=='SUN':
    o.data.energy=5.0;o.data.angle=.083
   elif o.name=='轿厢顶灯':o.data.energy=227
   else:o.data.energy*=.14
 s.render.resolution_x=1440;s.render.resolution_y=2064
 cam.data.type='ORTHO';cam.data.ortho_scale=17.2;cam.data.shift_y=0
 cam.location=(.24,1.14,24.)
 cam.rotation_euler=(0,0,0)
 s.view_settings.exposure=-.80
 s.view_settings.look='AgX - High Contrast'
 for n in s.world.node_tree.nodes:
  if n.type=='BACKGROUND':
   n.inputs[0].default_value=(1.,.965,.90,1.);n.inputs[1].default_value=1.15
 bpy.ops.mesh.primitive_plane_add(size=52,location=(0,0,-1.05))
 base=bpy.context.object
 mat=bpy.data.materials.new('模型底纸');mat.use_nodes=True
 paper=mat.node_tree.nodes.get('Principled BSDF')
 paper.inputs['Base Color'].default_value=(.46,.44,.405,1)
 paper.inputs['Emission Color'].default_value=(.94,.92,.875,1)
 paper.inputs['Emission Strength'].default_value=2.05
 base.data.materials.append(mat)
 # Show only the part of the slab built out for this level. Mark the tops of the cut walls.
 def slab(name,x1,x2,y1,y2,z,material):
  bpy.ops.mesh.primitive_cube_add(size=1,location=((x1+x2)/2,(y1+y2)/2,z))
  ob=bpy.context.object;ob.name=name;ob.dimensions=(x2-x1,y2-y1,.008)
  ob.data.materials.append(material)
  return ob
 cap=bpy.data.materials.new('剖切线');cap.use_nodes=True
 cap.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.046,.042,.038,1)
 for ob in list(s.objects):
  if ob.hide_render or ob.type!='MESH':continue
  if ob.get('plan_cut') or ob.name.startswith(('石纹门窗间墙','西厨侧墙','灶侧端墙','楼梯实墙','咖啡柜墙','电梯侧墙','入口走廊','柜后墙','入户左墙','入户右墙','G009 · 镜墙基层','G013 · 右墙','G013 · 窗侧柱','G009 · 靠窗收口柱','G012 · 上梁')):
   pts=[ob.matrix_world@Vector(a) for a in ob.bound_box]
   slab('剖切边',min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),max(p.z for p in pts)+.006,cap)
  if ob.name.startswith('电梯背面'):ob.hide_render=True
 if v2:
  slab('剖面端点',-5.11,-3.49,-1.17,-1.03,2.82,cap)
  slab('入口中轴西墙',-1.458,-1.332,-6.63,-2.42,2.73,cap)
  slab('入口中轴东墙',1.52,1.64,-6.63,-1.886,2.73,cap)
  slab('电梯井东壁',5.4,5.581,-.447,1.979,3.938,cap)
  slab('窗下落边',5.4,5.58,-6.633,-6.354,3.935,cap)
 else:
  # Legacy scene had an unfinished corner beyond the camera.
  slab('镜墙背面',1.535,1.661,-6.5,-2.59,2.74,cap)
  slab('镜墙转角',1.535,5.42,-2.59,-2.44,2.74,cap)
  slab('剖面端点',-5.11,-3.49,-1.17,-1.03,2.82,cap)
  slab('未建模范围 1',-6.5,-3.612,-1.032,4.24,.018,mat)
  slab('未建模范围 2',1.665,5.421,-6.491,-2.594,.018,mat)
  slab('未建模范围 3',-1.32,5.61,-6.92,-6.493,.018,mat)
  slab('门套左侧',-5.13,-4.519,-6.875,-6.805,.007,mat)
  slab('门套右侧',-3.245,-1.31,-6.875,-6.803,.007,mat)
 render('plan')
