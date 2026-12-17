"""Four camera-ready furniture studies. Local appended geometry, no external .blend dependency."""
import sys,math,os
from pathlib import Path
from math import pi,radians,sin,cos
from mathutils import Vector,Matrix
import bpy
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D));sys.dont_write_bytecode=True
from build import base,ROOT,folder,RECORDS
from dining import box,mat,cylinder,rod,rgb
OUT=ROOT/'scenes'/'ground'
OUT.mkdir(exist_ok=True,parents=True)
def focus(c):
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[c.name]
def collection(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
def place(k,p,angle=0,count=0,hide=None):
    if count:
        orig=assets[k]
        col=collection(k+' · '+RECORDS[k]['name']+' '+str(count+1))
        for obj in orig.objects:
            if obj.type=='EMPTY' or (hide and hide in obj.name):continue
            ob=obj.copy()
            col.objects.link(ob)
    else:
        with bpy.data.libraries.load(str(folder(k)/(k+'.blend')),link=False) as (src,dst):
            dst.collections=[n for n in src.collections if n.startswith(k+' · ')][:1]
        col=dst.collections[0]
        s.collection.children.link(col)
        assets[k]=col
    loc=bpy.data.objects.new('定位 · '+col.name,None);col.objects.link(loc)
    loc.empty_display_type='PLAIN_AXES';loc.empty_display_size=.095
    for o in col.objects:
        if o==loc:continue
        if o.parent is None or count:
            o.parent=loc
            o.matrix_parent_inverse=Matrix.Identity(4)
    loc.location=p;loc.rotation_euler.z=radians(angle)
    return col
def aim(ob,to):
    ob.rotation_euler=(Vector(to)-ob.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,target,power,w,h,c=(1.,.945,.84)):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=power;l.color=c
    o=bpy.data.objects.new(name,l);rig.objects.link(o);o.location=pos;aim(o,target);return o
def cam(pos,to,focal,shift=0):
    cam=bpy.data.objects.new('陈设机位',bpy.data.cameras.new('空间视角'))
    rig.objects.link(cam);s.camera=cam;cam.location=pos;aim(cam,to);cam.data.lens=focal;cam.data.shift_y=shift
def room(name):
    global s,rig,sets,ivory,shadow,film,oak,trim
    s=bpy.data.scenes.new(name);bpy.context.window.scene=s
    s.unit_settings.system='METRIC';s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.58
    s.render.engine='CYCLES';s.cycles.use_denoising=True;s.cycles.max_bounces=8;s.cycles.transmission_bounces=6
    s.cycles.sample_clamp_indirect=5;s.cycles.samples=32
    s.cycles.adaptive_threshold=.034;s.render.resolution_x=1800;s.render.resolution_y=1200;s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
    world=bpy.data.worlds.new('柔和漫射天光');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.86,1.,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.36 if '后院' not in name else .9
    t=world.node_tree
    # A more luminous sky to the camera, kept separate from the indirect sky intensity.
    ray=t.nodes.new('ShaderNodeLightPath')
    sky=t.nodes.new('ShaderNodeBackground');sky.inputs[0].default_value=(.64,.81,1,1);sky.inputs[1].default_value=3.4
    mixer=t.nodes.new('ShaderNodeMixShader')
    t.links.new(ray.outputs['Is Camera Ray'],mixer.inputs[0])
    t.links.new(t.nodes['Background'].outputs[0],mixer.inputs[1]);t.links.new(sky.outputs[0],mixer.inputs[2])
    t.links.new(mixer.outputs[0],t.nodes['World Output'].inputs['Surface'])
    s.world=world
    rig=collection('机位与布光 · '+name)
    sets=collection('示意背景 · '+name)
    focus(sets)
    ivory=mat('Warm plaster','EEE9E1',.78,grain=77.)
    shadow=mat('Reveal','635E55',.62)
    film=mat('Powder coat','24282B',.27,.55)
    oak=mat('Smoked elm','B78356',.48,grain=140)
    trim=mat('Warm skirting','E1DCD6',.52)
    s['说明']='陈设组合与接触检查。背景、标高按原片比例暂估，切换场景查看各组。'
def panel(name,x,y,z,w,d,h,material,bevel=.002):
    return box(name,(x,y,z),(w,d,h),material,bevel,3)
def floor(width=8,depth=7,d=.9,key='灰米地砖',exclude=False):
    import random
    rng=random.Random(581)
    colors=[mat(key+' '+str(i),c,.52,grain=202) for i,c in enumerate(['D2CFC9','D5D1CB','D0CEC8','D4D0CA'])]
    panel('地面灰缝',0,0,-.058,width,depth,.084,shadow,0)
    for i in range(-int(width*.5/d),int(width*.5/d)+1):
        for j in range(-int(depth*.5/d),int(depth*.5/d)+1):
            panel('铺地',i*d,j*d,-.008,d-.002,d-.002,.016,rng.choice(colors),.0007)
def back(y=1.2,width=8,h=3.4):
    panel('背景 · 白墙',0,y+.06,h/2,width,.12,h,ivory)
    panel('背景 · 踢脚',0,y-.009,.038,width,.016,.076,trim)
def sun(pos,target,energy):
    l=bpy.data.lights.new('侧向日光','SUN');l.energy=energy;l.color=(1.,.87,.68);l.angle=.078
    o=bpy.data.objects.new('日照',l);rig.objects.link(o);o.location=pos;aim(o,target)
def foliage(spec):
    """Repeat the separate tree crowns beyond the display set to give the window some parallax."""
    import random
    rng=random.Random(16)
    if 'G074' not in assets:
        with bpy.data.libraries.load(str(folder('G074')/'G074.blend'),link=False) as (src,dst):
            dst.objects=[o for o in src.objects if '枝冠' in o or '分叉树干' in o]
        sources=dst.objects
    else:sources=[o for o in assets['G074'].objects if '枝冠' in o.name or '分叉树干' in o.name]
    for x,y,level,size in spec:
        tr=Matrix.Translation((x,y,level))@Matrix.Rotation(rng.random()*2*pi,4,'Z')@Matrix.Diagonal((1.3*size,1.17*size,size,1))
        for src in sources:
            o=bpy.data.objects.new('借景 · '+src.name,src.data);sets.objects.link(o);o.matrix_world=tr@src.matrix_basis
        leaves=[o for o in sources if '叶片' in o.name]
        for j in range(18):
            src=rng.choice(leaves)
            ct=sum((Vector(p) for p in src.bound_box),Vector())/8
            a=j*2.39996
            delta=Vector((.45*math.sin(a),.4*math.cos(a),rng.uniform(.74,1.41)))
            if j<6:delta=Vector((0,0,1.23))+delta*.17
            near=bpy.data.objects.new('借景 · 林冠',src.data)
            sets.objects.link(near)
            near.matrix_world=tr@Matrix.Translation(delta)@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((1.8,1.66,rng.uniform(1.25,1.65),1))@Matrix.Translation(-ct)
def dining():
    room('01 · 餐岛与餐桌')
    floor(12,12,1.0)
    back(2.41,7.44,4)
    panel('右侧短墙',3.72,1.82,1.56,.13,1.20,3.12,ivory)
    panel('临窗矮墙',3.72,-1.41,.32,.13,5.3,.64,ivory)
    panel('窗下黑框',3.72,-1.41,.67,.12,5.3,.068,film)
    for y in [-3.8,-2.5,-1.2,.06,1.22]:
        panel('窗 · 立梃',3.72,y,1.84,.12,.059,2.35,film)
    panel('吊顶收边',0,2.07,2.845,9,.72,.27,ivory)
    panel('左侧墙',-3.05,0,1.56,.12,6.4,3.12,ivory)
    panel('进深线',-2.90,1.46,1.34,.20,.15,2.68,trim)
    panel('吊顶',0,0,2.765,8,7,.17,ivory)
    foliage([(5.48,3.4,-.58,1.99),(5.84,1.17,-.6,2.02)])
    for x in (-2.32,-.94,.73,2.5):
        cylinder('天花筒灯',(x,1.12,2.676),.043,.009,film)
        cylinder('内圈',(x,1.12,2.670),.033,.008,ivory)
    place('G016',(1.81,0,0))
    place('G019',(0,0,0))
    for j,(x,y) in enumerate([(-.50,-.658),(.295,-.644),(-.5,.65),(.295,.64)]):
        place('G020',(x,y,0),180 if y<0 else 0,j)
    place('G021',(-.145,0,2.68))
    place('G022',(.14,-.01,.755))
    place('G026',(.29,2.04,0))
    place('G040',(-2.708,.22,0),90)
    place('G038',(3.13,2.409,1.27))
    leaves=place('G039',(3.12,1.92,0))
    for o in leaves.objects:
        if o.name.startswith('G053'):o.location+=Vector((.815,-.93,0))
    area('斜入日光',(3.61,-.91,2.34),(.8,.32,.74),410,3.,1.72,(.88,.945,1))
    area('左侧柔光',(-1.84,-2.9,2.48),(0,0,.85),158,2.8,1.83)
    area('餐桌灯池',(-.135,0,1.495),(-.135,0,.59),35,1.02,.105,(1,.66,.34))
    area('操作台灯带',(1.35,1.92,1.48),(1.35,1.87,.9),13,1.97,.12,(1,.76,.56))
    area('洗墙光',(-2.19,.25,1.60),(-1.24,0,.46),16,1.15,.56)
    sun((6,-2,3.0),(0,1.7,.63),2.65)
    cam((-1.95,-5.4,1.76),(.52,.36,1.15),37)
def entrance():
    room('02 · 入户陈设')
    floor(9,7)
    back(.28,8)
    panel('凹位背板',-.48,.224,1.45,.42,.048,2.5,ivory,.0007)
    panel('左侧封板',-.727,.032,1.34,.073,.49,2.68,ivory)
    panel('门边木格',-1.39,.115,1.34,1.24,.276,2.68,oak)
    for i in range(27):panel('格栅',-1.98+i*.045,-.031,1.34,.035,.022,2.678,oak,.001)
    panel('顶部封板',.0,.0,2.755,9,.62,.15,ivory)
    place('G003',(0,0,0));place('G005',(-.48,.199,1.565));place('G006',(-.482,-.014,1.00))
    place('G008',(.986,-.557,0),-9)
    area('窗光',(2.3,-1.5,2.31),(.2,.12,1.),194,1.8,2.0,(.86,.93,1))
    area('门厅反光',(-1.4,-2.1,2.13),(-.23,0,.92),80,2,1.65)
    area('壁龛灯',(-.48,.012,2.65),(-.48,.16,1.28),6,.26,.1,(1,.74,.46))
    cam((-.88,-5.27,1.48),(.062,-.08,1.27),37)
def reading():
    room('03 · 阅读角与玻璃地面')
    back(1.38,8,3.5)
    panel('左侧返墙',-2.01,.3,1.4,.1,2.6,2.8,ivory)
    panel('井底示意',0,-.01,-.62,4.5,3.3,.06,mat('井底暖反射','D5D4C4',.64))
    panel('前地板',0,-2.85,-.045,7,3.4,.09,trim)
    for x in [-2.83,2.83]:panel('收边地板',x,.097,-.045,2.04,2.54,.09,trim)
    for x in [-1.8,0,1.8]:panel('白色竖向分格',x,.115,-.061,.064,2.53,.086,ivory)
    for y in [-1.145,.115,1.375]:panel('白色横向分格',0,y,-.061,3.62,.066,.086,ivory)
    panel('通透地面',0,.115,-.009,3.64,2.54,.018,mat('地面玻璃','D9F7FD',.098,glass=True),.001)
    place('G057',(.19,1.17,0))
    place('G055',(.46,.142,0),-28)
    place('G060',(1.232,-.415,0),-12)
    place('G061',(1.232,-.415,.46),10)
    place('G062',(-1.04,.672,0))
    place('G054',(-1.667,.27,2.68))
    area('窗光',(2.23,-.12,1.98),(0,.68,.37),184,1.55,1.84,(.86,.938,1.))
    area('相机后反光',(-.6,-1.82,2.65),(0,0,.8),115,2.35,1.85)
    area('壁灯暖光',(-1.694,.22,1.16),(-1.75,.63,.58),8,.24,.24,(1,.67,.35))
    sun((6,-1,3),(0,0,0),1.55)
    cam((1.01,-5.48,1.54),(-.038,.27,1.05),47)
def courtyard():
    room('04 · 后院休息区')
    floor(12,10,.82)
    wall=mat('庭院 · 石灰面','E8DEC8',.75,grain=173)
    h=1.65
    for x,w in [(-2.6,7.4),(3.92,3.56)]:
        panel('庭院边界',x,1.93,h/2,w,.14,h,wall)
    panel('庭院边界',-2.8,0,.795,.12,4,1.59,wall)
    panel('院门',1.62,1.966,.873,1.04,.055,1.558,film)
    for j in range(30):panel('门竖条',1.12+j*.0344,1.92,.87,.019,.04,1.55,film,.0011)
    panel('院门把手',1.93,1.86,.89,.025,.054,.22,film)
    for i in range(35):
        panel('侧木平台',2.926,1.8-.118*i,.055,3.64,.115,.11,oak)
    for i in range(18):panel('前木板',.4,-2.335-.118*i,.055,8.64,.115,.11,oak)
    panel('长形花池',3.1,.53,.293,.81,2.48,.37,wall)
    panel('覆土',3.1,.53,.49,.69,2.39,.025,mat('覆土','594131',.98))
    panel('右侧边界',3.54,.1,.831,.15,3.67,1.66,wall)
    # Flat adjoining rooflines visible beyond the wall in the terrace shots.
    setback=mat('邻栋 · 沙灰','CCBCAB',.88)
    panes=mat('邻栋 · 反光玻璃','425364',.21,.38)
    for x,y,h in ((-5.86,8.1,4.55),(-2.76,8.95,5.02),(.34,8.95,5.02),(3.44,8.1,4.63)):
        panel('邻栋 · 外墙',x,y,h/2,3.098,.16,h,setback)
        panel('邻栋 · 檐口',x,y-.07,h,3.098,.68,.20,film)
        panel('邻栋 · 窗框',x,y-.102,h-.998,2.27,.096,1.36,film)
        for dx in (-.723,0,.723):panel('邻栋 · 窗',x+dx,y-.157,h-.998,.679,.035,1.24,panes)
    for j in range(6):panel('木屏',3.54,.1,1.72+j*.105,.075,3.67,.098,oak)
    place('G063',(-1.70,.045,0))
    place('G064',(-.104,.003,0))
    for i,(x,y,r) in enumerate([(-.91,-.266,110),(.615,-.438,-119),(-.151,.647,-3)]):
        place('G065',(x,y,0),r,i,'G066' if i else None)
    place('G071',(1.29,1.48,.11))
    place('G074',(.573,1.39,0),-6)
    place('G076',(3.091,.52,.497),-90)
    place('G085',(-2.13,1.055,0),-45)
    place('G086',(-.64,1.852,.99))
    place('G086',(2.381,1.852,.99),0,1)
    foliage([(-5.38,3.27,-.74,3.53),(-2.64,3.4,-.49,2.26),(-.12,3.91,-.21,2.19),
             (3.57,3.76,-.36,2.79),(-4.84,1.08,-.53,2.94)])
    area('南天',(1.64,-2.51,4.80),(.22,0,.13),408,4,5,(.90,.946,1))
    sun((-4.4,-4,7),(.4,1,1),3.9)
    cam((2.39,-6.54,1.86),(.28,.16,1.04),36)

scenes={'dining':dining,'entry':entrance,'reading':reading,'patio':courtyard}
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    original=base()
    scenesMade=[]
    assets={}
    for group in (args[1:] or list(scenes)):
        scenes[group]()
        for a in bpy.context.screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active;v.overlay.show_overlays=False;v.shading.color_type='MATERIAL'
                v.region_3d.view_perspective='CAMERA'
        rig.hide_select=True
        s.render.filepath='//'+group+'.jpg'
        scenesMade.append((group,s))
    bpy.data.scenes.remove(original)
    bpy.context.window.scene=scenesMade[0][1]
    if args[0] in ('save','full'):
        assert set(assets)==set(RECORDS),set(RECORDS)-set(assets)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'一层陈设.blend'),compress=True)
    if args[0]!='save':
        trial=args[0]=='test'
        for group,s in scenesMade:
            bpy.context.window.scene=s
            s.render.resolution_x=960 if trial else 1800
            s.render.resolution_y=640 if trial else 1200
            s.cycles.samples=6 if trial else 42
            s.render.filepath=str(OUT/(group+('-test' if trial else '')+'.jpg'))
            bpy.ops.render.render(write_still=True,scene=s.name)
            print('SHOT',group,flush=True)

