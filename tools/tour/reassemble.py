"""Make the second, independently editable ground floor from the packed first walk."""
import math,os,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'ground')]
sys.dont_write_bytecode=True
os.environ["WALK_REVISION"]="v2"
from walk_paths import ROOT,OUT,W
from dining import box,mat,cylinder
import walk,stable_render
assert Path(bpy.data.filepath).resolve()==ROOT/'renders/ground-walk/一层连续漫游.blend'
s=bpy.context.scene
O=bpy.data.objects
s.frame_set(1)
def col(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix+' · '))
def group(name):
    g=bpy.data.collections.new(name)
    s.collection.children.link(g)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[g.name]
    return g
def piece(name,x0,x1,y0,y1,z0,z1,m,b=.001):
    assert x1>x0 and y1>y0 and z1>z0,(name,x0,x1,y0,y1,z0,z1)
    return box(name,((x0+x1)*.5,(y0+y1)*.5,(z0+z1)*.5),(x1-x0,y1-y0,z1-z0),m,b,3)
def remove(o):
    bpy.data.objects.remove(o,do_unlink=True)
def shift(o,x=0,y=0,z=0):
    if isinstance(o,str):o=O[o]
    o.location+=Vector((x,y,z))
def xy(name,x,y):
    O[name].location.xy=(x,y)
def rigid(x,y,angle=0,to=(0,0)):
    return Matrix.Translation((*to,0)) @ Matrix.Rotation(math.radians(angle),4,'Z') @ Matrix.Translation((-x,-y,0))
def transform(ob,M):
    assert not ob.parent,ob.name
    ob.matrix_world=M@ob.matrix_world
def pivot(k):
    return next(o for o in col(k).objects if o.type=='EMPTY')
def aim_light(name,p,to,e=None):
    o=O[name];o.location=p
    o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler()
    if e is not None:o.data.energy=e
def panel_light(name,p,to,energy,w,h,color):
    d=bpy.data.lights.new(name,'AREA')
    d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=color
    ob=bpy.data.objects.new(name,d);bpy.data.collections['灯光与相机'].objects.link(ob)
    ob.visible_glossy=False;aim_light(name,p,to,energy)
def parent_parts(name,objects,center):
    # Keep each group of meshes together when making later changes in the saved scene.
    if not objects:return
    p=bpy.data.objects.new(name,None);objects[0].users_collection[0].objects.link(p)
    p.location=center;p.empty_display_size=.1
    for ob in objects:
        if ob.parent:continue
        ob.parent=p;ob.matrix_parent_inverse=Matrix.Translation(-Vector(center))
def remap_walk():
    # Short pause by the glass, then look at the lift while approaching the gym.
    walk.W=W;walk.OUT=OUT
    W.mkdir(exist_ok=True,parents=True);OUT.mkdir(exist_ok=True,parents=True)
    walk.positions=[
        (0,.094,-6.79,1.445),(.66,.103,-6.438,1.45),
        (1.52,.1,-5.727,1.451),(2.52,.067,-4.671,1.447),
        (3.64,-.065,-3.39,1.447),(4.66,-.581,-2.318,1.45),
        (5.46,-1.247,-1.877,1.443),(6.4,-2.197,-1.746,1.438),
        (7.37,-2.882,-1.832,1.44),(7.77,-2.826,-1.833,1.445),
        (8.68,-2.035,-1.753,1.459),(9.64,-1.152,-1.667,1.461),
        (10.72,-.092,-1.413,1.451),
        (11.82,.98,-1.066,1.451),(12.59,1.636,-1.092,1.448),
        (13.51,2.25,-1.573,1.441),(14.42,2.51,-2.14,1.448),
        (15.1,2.54,-2.229,1.45),(15.75,2.407,-1.98,1.457),
        (16.9,1.663,-1.172,1.452),(17.95,1.20,-.409,1.444),
        *[p for p in walk.positions if p[0]>=19]]
    walk.gaze=[
        (0,-13,-5.8),(.73,-33,-5.9),(1.35,-47,-6.4),
        (1.92,-35,-7.2),(3.12,-5,-7),(3.76,-19,-7.9),(4.9,-79,-11),
        (6.01,-126,-16.4),(6.86,-145,-20.5),(7.25,-144,-20.4),
        (8.34,-82,-14.1),(9.6,-2,-7.3),(10.58,34,-6.2),
        (11.64,53,-6.1),(12.1,61,-6.7),
        (13,114,-6.8),(14.14,160,-6.7),(15.11,165,-7.4),
        (15.84,184,-7.1),(17.56,268,-11.6),
        *[p for p in walk.gaze if p[0]>=18.7]]
    walk.exposures=[(0,-.78),(3.7,-.78),(6.5,-.94),(8.4,-.94),(10.4,-.845),
                    (12.5,-.74),(14.6,-.87),(15.6,-.875),*[p for p in walk.exposures if p[0]>=17.9]]
    walk.rig(s)
    s.name='A 宅 · 一层与后院 · 复排'
    s['布局']='后院为 +Y，入户居中，西侧阅读角，东侧健身房。电梯向西开门，与折返梯相邻。'
    s['比例']='俯视图和原片推定，非实测。门外、楼梯上段及窗外为镜头布景。'
def floor():
    # Repave the actual L-shaped slab. The glass well, underside and frames all move together.
    old=col("01")
    glass=O["阅读区玻璃地台"].active_material
    frame=O["B056 · 玻璃纵向钢框"].active_material
    under=O["井下漫反射"].active_material
    grout=O["勾缝"].active_material
    mats=list(dict.fromkeys(o.active_material for o in old.objects if o.name.startswith("G048")))
    for o in list(old.objects):remove(o)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[old.name]
    def pave(x0,x1,y0,y1):
        piece('勾缝',x0,x1,y0,y1,-.077,-.014,grout,0)
        for i in range(-6,7):
            for j in range(-7,5):
                a,b=max(x0,i*1.2-.14),min(x1,(i+1)*1.2-.14)
                c,d=max(y0,j*1.2-.1),min(y1,(j+1)*1.2-.1)
                if b-a>.003 and d-c>.003:
                    piece('G048 · 柔光大砖',a+.0007,b-.0007,c+.0007,d-.0007,-.014,0,mats[(7*i+5*j)%len(mats)],.00064)
    pave(-3.56,5.49,-1.1,4.42)
    pave(-5.05,5.49,-2.42,-1.1)
    pave(-1.38,5.49,-6.61,-2.42)
    pave(-5.05,-1.38,-6.61,-6.14)
    piece('阅读区玻璃地台',-4.965,-1.38,-6.14,-2.42,-.022,0,glass,.002)
    for x in (-4.94,-3.18,-1.42):
        piece('B056 · 玻璃纵向钢框',x-.037,x+.037,-6.14,-2.42,-.173,-.023,frame)
    for y in (-6.11,-4.93,-3.62,-2.45):
        piece('B056 · 白色横框',-4.948,-1.414,y-.036,y+.036,-.170,-.024,frame)
    for x in (-5.015,-1.33):
        piece('井内壁',x-.05,x+.05,-6.18,-2.405,-1,-.023,frame)
    for y in (-6.187,-2.375):
        piece('井内壁',-5.06,-1.28,y-.044,y+.044,-1,-.023,frame)
    piece('井下漫反射',-5.06,-1.28,-6.21,-2.35,-1,-.982,under,0)
    aim_light('井内借光',(-3.19,-4.22,-.24),(-3.19,-4.24,-1),68)
    O['井内借光'].data.size_y=2.9
def reading():
    for o in list(col("02").objects):
        if o.name.startswith(('入口走廊','柜后墙','居室暗门墙','电梯背面','电梯侧墙','健身房口','踢脚 · 玄关','门框底踢脚','柜侧黑收边','咖啡柜')):
            remove(o)
        elif o.name.startswith(('窗下矮墙','窗顶梁','阅读角','窗框压边')):
            shift(o,y=-1.225)
    group("13 · 阅读角与前墙")
    wallpiece('阅读角窗北墙',-5.11,-4.97,-2.403,-1.14)
    wallpiece('阅读角窗南墙',-5.11,-4.97,-6.63,-5.233)
    wallpiece('阅读角外墙',-4.97,-1.4,-6.63,-6.478)
    wallpiece('玄关西隔墙',-1.458,-1.332,-6.63,-2.42)
    piece('走廊踢脚',-1.334,-1.32,-6.48,-2.425,.001,.069,trim)
    piece('阅读角踢脚',-1.47,-1.455,-6.48,-2.42,.001,.069,trim)
    for k,x,y in [('G055',-3.699,-3.91),('G054',-4.28,-4.685),('G062',-2.428,-3.195),
                  ('G060',-4.336,-3.033),('G061',-4.336,-3.033),('G057',-3.972,-6.317)]:
        pivot(k).location.xy=(x,y)
    for code in ['25','26','27']:
        item=next(o for o in s.objects if o.type=='EMPTY' and o.name.endswith('绿植带 '+code))
        shift(item,-.18,-.96)
    # Sideboard alongside the existing books. Keep the main passage to the north clear.
    piece('窗下矮柜 · 踢脚',-3.48,-2.50,-6.434,-6.118,.001,.088,dark)
    piece('窗下矮柜 · 箱体',-3.504,-2.465,-6.465,-6.098,.083,.642,ivory,.003)
    for x in (-3.497,-2.982):
        piece('窗下矮柜 · 无拉手门',x,x+.509,-6.099,-6.078,.087,.633,ivory,.002)
    piece('窗下矮柜 · 木台面',-3.51,-2.458,-6.47,-6.065,.640,.668,wood,.003)
    aim_light('灯树侧面小吊灯',(-4.28,-4.69,1.144),(-3.75,-4.55,.4))
    aim_light('纱帘漫射',(-4.866,-3.855,1.56),(-1.893,-3.148,1.13),169)
    aim_light('走廊亮度',(-2.13,-2.055,2.55),(-2.73,-3.429,.133),46)
def entry():
    # Original hinged door and lock move together. Rotate the whole entry cabinet to face east.
    cabinet=rigid(-3.936,-4.475,90,(-1.128,-4.686))
    for k in ['G003','G005','G006']:transform(pivot(k),cabinet)
    for o in list(col("05").objects):
        if o.name.startswith(('入户左墙','入户右墙','玄关收口','柜左齐墙门')):remove(o)
        elif o.name.startswith(('G007','显示屏')):transform(o,cabinet)
        elif not o.parent:shift(o,4.02,.162)
    group('14 · 中央入户')
    wallpiece('入户左墙',-1.332,-.487,-6.63,-6.478)
    wallpiece('入户右墙',.77,1.594,-6.63,-6.478)
    piece('玄关柜 · 侧封',-1.331,-.931,-5.436,-5.378,0,2.68,ivory)
    piece('玄关柜 · 侧封',-1.331,-.931,-3.994,-3.936,0,2.68,ivory)
    piece('换鞋凳背镜边框',1.502,1.519,-3.442,-1.901,.07,2.552,dark)
    piece('换鞋凳背镜',1.497,1.503,-3.427,-1.916,.086,2.536,O['G009 · 银镜 01'].active_material,.0005)
    piece('玄关门槛',-.489,.775,-6.64,-6.475,-.01,.008,steel)
    piece('门外地坪',-1.5,1.652,-8.75,-6.632,-.08,-.011,stone)
    piece('门外廊墙',-1.55,1.67,-8.851,-8.73,-.11,2.97,wall)
    piece('门外廊檐',-1.55,1.67,-8.78,-6.64,2.67,2.8,wall)
    aim_light('玄关下照',(.032,-5.157,2.59),(-.993,-4.84,.965),53)
    aim_light('玄关开门借光',(.059,-6.865,1.376),(.019,-4.46,1.18),61)
    panel_light('过厅漫射',(.083,-3.141,2.569),(.03,-3.13,.391),53,1.71,1.0,(1,.872,.749))
    for o in col('03').objects:
        if o.name.startswith(('无边筒灯','下照灯芯')) and o.location.y<-3:
            if o.location.y<-5.6:shift(o,3.11,.246)
            else:shift(o,2.44,.95 if o.location.y<-4 else .07)
def gym():
    # Expand the room envelope and window only. Keep exercise equipment at original scale.
    new=group('15 · 健身房门口与手冲吧')
    for o in list(col("11").objects):
        if o.name.startswith("G010"):shift(o,3.631,.034)
        elif o.name.startswith("G011"):shift(o,3.419,.036)
        elif o.name.startswith("G009"):
            if '镜墙基层' in o.name:remove(o)
            else:shift(o,3.859,-.144)
        elif o.name.startswith("G013"):
            if any(t in o.name for t in ['内门','门套','门扇','暗拉手']):remove(o)
            else:shift(o,2.94,-.144)
        elif o.name.startswith("G012"):
            M=Matrix.Translation((3.52,-.144,0)) @ Matrix.Diagonal((1.324,1,1,1)) @ Matrix.Translation((-.12,0,0))
            transform(o,M)
        else:shift(o,3.411,-.103)
    wallpiece('健身房东墙收口',5.386,5.58,-6.63,-6.49)
    wallpiece('健身房西墙收口',1.52,1.644,-6.63,-6.494)
    wallpiece('健身房西墙延伸',1.52,1.64,-2.568,-1.886)
    wallpiece('健身房门垛',1.639,2.09,-2.59,-2.449)
    wallpiece('健身房后隔墙',3.043,5.431,-2.59,-2.412)
    piece('健身房过梁',2.089,3.044,-2.591,-2.449,2.35,2.68,wall)
    for x in (2.09,3.043):
        piece('健身房门洞收边',x-.015,x+.015,-2.597,-2.441,0,2.353,trim)
    piece('健身房上收边',2.073,3.057,-2.599,-2.442,2.33,2.354,trim)
    piece('玄关东墙踢脚',1.508,1.522,-6.48,-1.889,.001,.069,trim)
    piece('健身房镜墙背板',5.404,5.425,-6.496,-2.568,0,2.68,wall)
    # A fitted, illuminated coffee niche next to full height cupboards faces the lift lobby.
    shift(pivot('G040'),1.464)
    for o in col('10').objects:
        if o.name.startswith(('G041','G042','G043')):shift(o,1.464)
    piece('手冲吧侧封板',3.043,3.113,-2.41,-1.858,.002,2.68,ivory)
    piece('手冲吧顶部柜',3.114,4.376,-2.41,-1.889,1.988,2.679,ivory)
    piece('手冲吧高柜',4.376,5.408,-2.41,-1.892,.065,2.679,ivory)
    piece('手冲吧踢脚',4.375,5.409,-2.41,-1.94,0,.069,dark)
    for x,w,z in [(3.114,.630,1.989),(3.744,.630,1.989),(4.378,.514,.08),(4.892,.514,.08)]:
        piece('手冲吧无拉手门',x+.002,x+w-.002,-1.892,-1.865,z,2.676,ivory,.0019)
    aim_light('手冲吧暗光',(3.74,-1.883,1.816),(3.724,-1.93,.9),16)
    aim_light('健身区帘光',(3.497,-6.837,1.68),(3.51,-2.657,.85),226)
    O['健身区帘光'].data.size=3.18
    aim_light('健身区灯光',(3.48,-4.37,2.567),(3.463,-4.171,.46),73)
    for k,label,x,y in [('G010','跑步机',4.451,-4.75),('G011','综合训练器',2.879,-4.657)]:
        parent_parts('定位 · '+label,[o for o in col('11').objects if o.name.startswith(k)],(x,y,0))
    parent_parts('随件 · 咖啡机与杯具',[o for o in col('10').objects if o.name.startswith(('G041','G042','G043'))],(3.744,-2.13,.9))
def elevator():
    # Actual car and landing doorway. Reuse G044 (printed doors, call buttons, threshold).
    g=group('16 · 楼梯旁家用电梯')
    M=rigid(3.65,-1.855,90,(3.167,.79))
    leaves=[]
    for o in list(col('10').objects):
        if o.name.startswith("G044"):
            transform(o,M)
            g.objects.link(o);col("10").objects.unlink(o)
            leaves.append(o)
    parent_parts('定位 · G044 · 西向层门',leaves,(3.167,.79,0))
    wallpiece('电梯井南壁',3.166,5.429,-.446,-.271)
    wallpiece('电梯井北壁',3.166,5.429,1.818,1.976)
    wallpiece('电梯井南门垛',3.166,3.36,-.272,.323)
    wallpiece('电梯井北门垛',3.166,3.36,1.257,1.819)
    piece('电梯层门上封',3.165,3.36,.321,1.258,2.045,2.688,wall)
    for a,b in [(-.271,.251),(1.328,1.819)]:
        piece('电梯踢脚',3.152,3.168,a,b,.001,.071,trim)
    piece('电梯踢脚',3.165,5.419,-.457,-.443,.001,.071,trim)
    brushed=mat('电梯 · 香槟不锈钢','B7B3A9',.305,.82,grain=326)
    floor=mat('电梯 · 磨石','CDC6BA',.39,.035,grain=182)
    piece('轿厢底托',3.319,5.36,-.24,1.788,.001,.021,dark)
    for i in range(2):
        for j in range(2):
            x,y=3.407+.946*i,-.159+.925*j
            piece('轿厢地板',x,x+.944,y,y+.923,.022,.043,floor)
    for y in (-.223,1.749):
        piece('轿厢侧衬',3.322,5.36,y,y+.036,.021,2.502,brushed)
        piece('轿厢墙脚',3.374,5.333,y+.023 if y<0 else y-.053,y+.075 if y<0 else y+.002,.022,.106,steel)
    for x in (3.367,5.299):
        piece('轿厢竖板',x,x+.047,-.189,1.747,.022,2.505,brushed)
        piece('轿厢竖板脚',x-.014,x+.071,-.17,1.73,.022,.106,steel)
    for j in range(3):
        y=-.185+j*.644
        piece('轿厢背板',5.282,5.299,y,y+.64,.107,2.46,steel)
    for y in [-.181,1.244]:
        piece('轿门内侧门框',3.409,3.453,y,y+.481,.043,2.405,steel)
    for y in [.302,.79]:
        piece('轿厢移门',3.412,3.43,y,y+.486,.044,2.205,brushed)
    piece('轿厢门槛',3.36,3.497,.30,1.28,.039,.049,steel)
    cylinder('轿厢扶手',(5.219,.79,.933),.018,1.48,steel,axis=(0,1,0))
    for y in [.11,1.467]:
        cylinder('轿厢扶手座',(5.254,y,.933),.013,.074,steel,axis=(1,0,0))
    # Narrow decorative reveal on the existing end wall of the coffee passage.
    piece('吧台背景竖纹底板',5.398,5.420,-1.86,-.453,.066,2.68,trim)
    for i in range(38):
        y=-1.844+.0366*i
        piece('吧台背景木条',5.38,5.399,y,y+.028,.069,2.68,wood,.002)
    piece('吧台长镜框',5.35,5.382,-1.583,-.729,.331,2.367,dark,.009)
    piece('吧台端镜',5.345,5.351,-1.565,-.747,.35,2.348,O['G009 · 银镜 01'].active_material)
    panel_light('层门暖光',(2.895,.847,2.372),(3.155,.8,1.195),32,.58,1.09,(1,.886,.731))
    panel_light('轿厢顶灯',(4.302,.827,2.57),(4.302,.827,.05),22,1.59,1.42,(1,.973,.925))
    panel_light('电梯厅漫射',(3.56,-1.107,2.531),(3.69,-1.847,.853),46,1.88,.79,(1,.863,.705))
def wallpiece(name,x0,x1,y0,y1):
    o=piece(name,x0,x1,y0,y1,-.104,2.699,wall)
    o['plan_cut']=True
    return o

wall=O['西厨侧墙'].active_material
dark=O['G001 · 入户门框'].active_material
trim=O['踢脚 · 玄关'].active_material
steel=O['门轨细槽'].active_material
ivory=O['玄关收口'].active_material if not O.get('柜左齐墙门') else O['柜左齐墙门'].active_material
stone=O['G048 · 柔光大砖'].active_material
wood=mat('阅读角 · 白橡木','C59260',.409,grain=156)
remap_walk()
floor();reading();entry();gym();elevator()
bpy.context.view_layer.update()
stable_render.configure(s,32)
s.render.resolution_percentage=100
s.render.filepath='//../../work/walk-v2/master/####'
s.frame_set(1)
s['版本']='02 · 玄关居中 · 楼梯旁电梯 · 右下健身房'
s['去闪测试']='32 采样，固定种子，0.36 帧快门。'
bpy.ops.object.select_all(action='DESELECT')
s.camera.select_set(True)
bpy.context.view_layer.objects.active=s.camera
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'一层连续漫游.blend'),compress=True)
