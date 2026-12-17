"""Bake the checked G-series files and photograph the actual meshes. Run with Blender in background."""
from pathlib import Path
import os,sys,json,math,time,traceback
from math import radians,cos,sin
import bpy, bmesh
from mathutils import Vector, Matrix
import numpy as np
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parents[1]
sys.path.insert(0,str(TOOLS))
sys.dont_write_bytecode=True
GROUPS={'dining':'G016 G019 G020 G008 G055','casework':'G003 G005 G021 G026 G038 G040 G057',
        'botanical':'G006 G022 G039 G054 G060 G061 G062','patio':'G063 G064 G065 G071 G074 G076 G085 G086'}
IDS={k:g for g,parts in GROUPS.items() for k in parts.split()}
RECORDS={a['id']:a for a in json.loads((ROOT/'catalog/data.js').read_text().split(' = ',1)[1].strip()[:-1])['items'] if a['zone']=='G' and a['role']=='主件'}
assert set(IDS)==set(RECORDS)
def folder(k):return ROOT/'assets'/RECORDS[k]['room']/k
def base():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    s.view_settings.view_transform='AgX';s.view_settings.exposure=-.74
    try:s.view_settings.look='AgX - Medium High Contrast'
    except Exception:pass
    return s

def bounds(objects):
    bpy.context.view_layer.update()
    coords=np.array([tuple(o.matrix_world@Vector(v)) for o in objects if o.type=='MESH' for v in o.bound_box])
    return Vector(coords.min(axis=0)),Vector(coords.max(axis=0))
def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    if objects:bpy.context.view_layer.objects.active=objects[0]

def prepare(objects,k):
    """Normalise the GLB source, preserve editable modifiers and add missing UVs."""
    unwrap=[];data=set()
    for o in objects:
        if o.type!='MESH':continue
        if not o.name.startswith('G0'):o.name=k+' · '+o.name
        if o.data in data:continue
        data.add(o.data)
        assert len(o.data.polygons),o.name
        if not o.data.uv_layers:
            unwrap.append(o)
        co=np.empty(len(o.data.vertices)*3,dtype=np.float32)
        o.data.vertices.foreach_get('co',co)
        assert np.isfinite(co).all(),o.name
    if unwrap:
        select(unwrap)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=radians(63),island_margin=.002,correct_aspect=False,scale_to_bounds=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    for o in objects:
        if o.type=='MESH' and not o.data.uv_layers:raise ValueError('No UV '+o.name)

def rig(s,center,span,ground,foot,lit=True):
    col=bpy.data.collections.new('STUDIO · 仅用于预览');s.collection.children.link(col)
    def add(ob):col.objects.link(ob)
    w=bpy.data.worlds.new('Studio · ambient');w.use_nodes=True
    nodes=w.node_tree.nodes;link=w.node_tree.links.new
    sky=nodes.get('Background');sky.inputs[0].default_value=(.77,.84,.94,1);sky.inputs[1].default_value=.48
    bg=nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.85,.835,.79,1);bg.inputs[1].default_value=1.45
    lp=nodes.new('ShaderNodeLightPath');mix=nodes.new('ShaderNodeMixShader')
    link(lp.outputs['Is Camera Ray'],mix.inputs[0]);link(sky.outputs[0],mix.inputs[1]);link(bg.outputs[0],mix.inputs[2]);link(mix.outputs[0],nodes.get('World Output').inputs[0]);s.world=w
    def lamp(name,rel,d,power,rgb):
        l=bpy.data.lights.new(name,'AREA');l.shape='DISK';l.size=span*d
        l.energy=span**2*power;l.color=rgb
        ob=bpy.data.objects.new(name,l);add(ob);ob.location=center+Vector(rel)*span
        ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    lamp('Key • linen',(-1.6,-1.75,2.25),1.65,124,(1,.91,.80))
    lamp('Fill • daylight',(1.9,-.74,1.23),2.,67,(.81,.89,1))
    lamp('Rim • softbox',(.45,1.25,1.85),1.4,143,(1,.95,.87))
    if ground:
        m=bpy.data.materials.new('Studio • shell');m.use_nodes=True
        m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.49,.495,.473,1)
        mesh=bpy.data.meshes.new('Stage')
        u=span*200;mesh.from_pydata([(-u,-u,0),(u,-u,0),(u,u,0),(-u,u,0)],[],[(0,1,2,3)])
        plane=bpy.data.objects.new('Stage • contact',mesh);add(plane);plane.location.z=foot-.0002
        plane.data.materials.append(m)
    cam=bpy.data.objects.new('Camera • stills',bpy.data.cameras.new('Lens • 72 mm'))
    add(cam);s.camera=cam;cam.data.lens=72;cam.data.clip_start=.002;cam.data.clip_end=1000
    col.hide_select=True;col.hide_viewport=True
    s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.max_bounces=7;s.cycles.transmission_bounces=6;s.cycles.transparent_max_bounces=8
    s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.042
    s.cycles.sample_clamp_indirect=6.;s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
    return cam
def coords(objects):
    dep=bpy.context.evaluated_depsgraph_get()
    allpts=[]
    for o in objects:
        if o.type!='MESH':continue
        ob=o.evaluated_get(dep)
        co=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',co)
        M=np.array(ob.matrix_world)
        allpts.append(co.reshape(-1,3)@M[:3,:3].T+M[:3,3])
    return np.concatenate(allpts)

def pose(cam,cloud,bearing,el,space=1.15):
    a=radians(bearing);e=radians(el)
    offset=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    q=(-offset).to_track_quat('-Z','Y')
    cam.rotation_euler=q.to_euler()
    rot=np.array(q.to_matrix())
    p=cloud@rot
    mid=(p.min(axis=0)+p.max(axis=0))*.5
    # Solve bounds in projected space including the near corners, then center the visible silhouette.
    d=np.max(np.max(abs(p[:,:2]-mid[:2]),axis=1)*(cam.data.lens/18)*space+p[:,2]-mid[2])
    for _ in range(3):
        xy=(p[:,:2]-mid[:2])/(d+mid[2]-p[:,2:3])
        mid[:2]+=(xy.max(axis=0)+xy.min(axis=0))*.5*d
        d=np.max(np.max(abs(p[:,:2]-mid[:2]),axis=1)*(cam.data.lens/18)*space+p[:,2]-mid[2])
    cam.location=Vector(rot@mid)+offset*d
    bpy.context.view_layer.update()

def shoot(s,file,size,ns):
    if os.environ.get('AUTO_METAL')=='1':
        from gpu_sample import sample
        if (sample() or 0)<48:
            devices=bpy.context.preferences.addons['cycles'].preferences
            devices.compute_device_type='METAL'
            devices.refresh_devices()
            for d in devices.devices:d.use=d.type=='METAL'
            s.cycles.device='GPU'
        else:s.cycles.device='CPU'
        print('RENDER_DEVICE',s.cycles.device,flush=True)
    s.render.resolution_x=s.render.resolution_y=size
    s.cycles.samples=ns
    s.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)
    assert file.exists() and file.stat().st_size>500

def build(key,mode='all'):
    import importlib
    s=base();a=RECORDS[key]
    dest=folder(key);dest.mkdir(parents=True,exist_ok=True)
    blend=dest/(key+'.blend');glb=dest/(key+'.glb')
    col=bpy.data.collections.new(key+' · '+a['name'])
    s.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[col.name]
    mod=importlib.import_module(IDS[key])
    mod.build(key)
    bpy.context.view_layer.update()
    obs=list(s.objects)
    assert all(o.type in ('MESH','EMPTY') for o in obs),set(o.type for o in obs)
    for ob in obs:
        if col.objects.get(ob.name) is None:
            col.objects.link(ob)
            for c in list(ob.users_collection):
                if c!=col:c.objects.unlink(ob)
    prepare(obs,key)
    for image in bpy.data.images:
        if image.source=='FILE' and not image.packed_file and image.users:
            image.pack()
    col.asset_mark();col.asset_data.description=a['name']+' · '+a['room']+' · '+a['brief']
    for tag in ('一层',a['room'],a['category'],key):col.asset_data.tags.new(tag)
    col['reference']=a['generated']['file'];col['dimensions']='Metres, visual estimates';col['parts']=' '.join(a.get('parts',[]))
    s.name=key+' • '+a['name']
    s['reference']=a['notes']
    extras={}
    for k in a.get('parts',[]):
        matching=[ob for ob in obs if k in ob.name]
        if not matching:print('CHECK_PART',k,flush=True);continue
        extras[k]=len(matching)
    points=coords(obs)
    assert len(points)>8 and np.isfinite(points).all()
    lo,hi=Vector(points.min(axis=0)),Vector(points.max(axis=0))
    dims=hi-lo;mid=(hi+lo)*.5
    if mode!='test':
        select(obs)
        bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',check_existing=False,
            use_selection=True,export_apply=True,export_animations=False,export_tangents=False,
            export_texcoords=True,export_normals=True,export_materials='EXPORT',export_vertex_color='MATERIAL',
            export_yup=True,export_extras=True,export_cameras=False,export_lights=False)
    bpy.ops.object.select_all(action='DESELECT')
    floating=key in ('G005','G021','G038','G054','G086')
    cam=rig(s,mid,max(dims),not floating,lo.z)
    az,el=dict(G016=(-44,30),G019=(-32,26),G020=(-32,19),G008=(36,18),G005=(10,4),G038=(8,5),
        G021=(19,-9),G054=(24,9),G026=(20,9),G055=(-42,24),G057=(27,14),G003=(-22,8),G060=(26,18),G063=(26,3),G064=(34,24),G065=(-30,20),G074=(19,10),G076=(12,12),G085=(19,13),G086=(32,14),G040=(20,7)).get(key,(29,16))
    pose(cam,points,az,el)
    if mode=='test':
        shoot(s,ROOT/'work'/'ground'/(key+'-test.jpg'),540,6);return
    s.render.resolution_x=s.render.resolution_y=1200
    s.render.filepath='//'+key+'-render.jpg'
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                v=ar.spaces.active;v.overlay.show_overlays=False;v.shading.color_type='MATERIAL';v.shading.light='STUDIO'
                v.region_3d.view_distance=max(dims)*1.72;v.region_3d.view_location=mid;v.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                v.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    info=dict(id=key,name=a['name'],room=a['room'],parts=extras,objects=len(obs),vertices=int(len(points)),
              size=[round(v,5) for v in dims],minimum=[round(v,5) for v in lo],maximum=[round(v,5) for v in hi],
              azimuth=az,elevation=el,folder=str(dest.relative_to(ROOT)),model=glb.name,source=blend.name,
              notes=a['brief'],ref=a['generated']['file'],quantity=a['quantity'])
    (dest/'asset.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print('BUILT',json.dumps(info,ensure_ascii=False),flush=True)
    if mode!='save':
        shoot(s,dest/'preview.jpg',960,18)
        pose(cam,points,128 if az>0 else -128,19)
        shoot(s,dest/'back.jpg',640,10)
        pose(cam,points,-66 if az>0 else 66,48 if not floating else 24)
        shoot(s,dest/'side.jpg',640,10)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for key in args[1:]:
        print('BEGIN',key,flush=True)
        build(key,args[0])

