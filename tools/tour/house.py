"""A Residence / G · metre-scale reconstruction for a portrait architectural film."""
from pathlib import Path
import os,sys,math
from math import radians,sin,cos,pi
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/ground'),str(Path(__file__).resolve().parent)]
sys.dont_write_bytecode=True
from build import base
from dining import mat,rod,cylinder,rgb,box,lathe
import assemble as a
from assemble import place,panel,area,collection,focus
P=panel
def block(n,x0,x1,y0,y1,z0,z1,material,b=.001):
    return P(n,(x0+x1)/2,(y0+y1)/2,(z0+z1)/2,x1-x0,y1-y0,z1-z0,material,b)
def group(name):
    c=collection(name);focus(c);return c
def emitter(n,c,e):
    m=mat(n,c,.35)
    s=m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Emission Color'].default_value=rgb(c);s.inputs['Emission Strength'].default_value=e
    return m
def sheetglass(n,mix=.06,tint=(.98,.997,1,1)):
    # Thin optical pane, Fresnel glints plus clear rays to keep the outside visible.
    m=mat(n,'EDF9FF',.085,1)
    t=m.node_tree;new=t.nodes.new;link=t.links.new
    glass=t.nodes.get('Principled BSDF')
    clear=new('ShaderNodeBsdfTransparent');clear.inputs[0].default_value=tint
    blend=new('ShaderNodeMixShader');blend.inputs[0].default_value=mix
    link(clear.outputs[0],blend.inputs[1]);link(glass.outputs[0],blend.inputs[2])
    link(blend.outputs[0],t.nodes.get('Material Output').inputs[0])
    return m
def shade_models():
    global white,light,wall,trim,black,metal,bronze,stone,window,copper,rebate
    wall=mat('Chalk • warm white','ECEAE3',.73,grain=113)
    white=mat('Ivory lacquer','F2F1EB',.35)
    trim=mat('Satin clay trim','D4CFC3',.44)
    black=mat('Ebonised aluminium','17191D',.285,.44)
    rebate=mat('Recess','0F1014',.53)
    metal=mat('Finish • steel','A7A3A0',.24,.9)
    copper=mat('Champagne','CBA16B',.31,.83)
    bronze=mat('Door • dark bronze','36332F',.37,.53)
    stone=mat('Stone • almond grey','C9C3BA',.355,grain=176)
    window=sheetglass('G047 • 超白玻璃',.035)
    light=emitter('Trim • warm LED','FFDFB3',4.8)
    a.ivory=wall;a.shadow=rebate;a.trim=trim;a.oak=mat('Timber','C18B56',.52,grain=235);a.film=black
def tiles():
    import random
    group('01 · 铺地与玻璃采光井')
    grey=mat('Joints','948A7F',.64)
    porcelain=[mat('Ground • satin porcelain',c,.35,grain=292) for c in ['D4D1CB','D2D0CA','D3D0C8','D3CFC8']]
    random.seed(357)
    def pave(x0,x1,y0,y1):
        block('勾缝',x0,x1,y0,y1,-.077,-.014,grey,0)
        for i in range(-6,7):
            for j in range(-8,6):
                xa,xb=max(x0,i*1.2-.14),min(x1,(i+1)*1.2-.14)
                ya,yb=max(y0,j*1.2-.10),min(y1,(j+1)*1.2-.10)
                if xb-xa>.003 and yb-ya>.003:
                    block('G048 · 柔光大砖',xa+.0007,xb-.0007,ya+.0007,yb-.0007,-.014,0,random.choice(porcelain),.00064)
    pave(-5.05,5.49,-1.30,4.42)
    pave(-1.38,5.49,-6.87,-1.3)
    pave(-5.05,-1.38,-6.87,-4.02)
    pave(-5.05,-4.96,-4.02,-1.3)
    for x in (-4.94,-3.18,-1.42):
        P('B056 · 玻璃纵向钢框',x,-2.66,-.097,.074,2.72,.148,white)
    for y in (-4,-2.66,-1.32):
        P('B056 · 白色横框',-3.18,y,-.097,3.51,.068,.149,white)
    well=sheetglass('采光玻璃',.145,(.876,.973,.993,1))
    block('阅读区玻璃地台',-4.96,-1.38,-4.02,-1.30,-.022,0,well,.002)
    for x in (-4.99,-1.34):P('井内壁',x,-2.66,-.49,.12,2.77,.98,white)
    for y in (-4.06,-1.23):P('井内壁',-3.18,y,-.49,3.65,.12,.98,white)
    block('井下漫反射',-5,-1.33,-4.09,-1.2,-1,-.982,mat('Ground • under glass','A7B9B9',.8),0)
    area('井内借光',(-3.15,-2.6,-.26),(-3.16,-2.62,-1),43,2.6,1.85,(.63,.77,1))
def shell():
    group('02 · 墙体与开口')
    # Rear facade from the cooking wall to the lower stair. Keep the two openings distinct.
    for x1,x2 in [(-3.62,-3.1),(-.43,.54),(3.04,5.55)]:
        block('石纹门窗间墙',x1,x2,4.25,4.42,-.135,2.94,wall)
    block('厨房窗台下',-3.1,-.43,4.25,4.42,-.14,.94,wall)
    block('厨房窗顶',-3.1,-.43,4.25,4.42,2.2,2.94,wall)
    block('落地门上横梁',.54,3.04,4.25,4.42,2.38,2.94,wall)
    block('窗台石',-3.145,-.385,4.216,4.44,.906,.94,white)
    for x in [-3.07,-1.744,-.459]:
        P('G036 · 黑框窗立梃',x,4.317,1.57,.065,.099,1.258,black)
    for z in [.973,2.166]:P('厨房窗压框',-1.765,4.32,z,2.671,.104,.065,black)
    P('厨房窗玻璃',-1.765,4.341,1.572,2.567,.006,1.148,window)
    # The left half is the open passage. Frames at the right are stacked.
    for x in [.57,3.01]: P('G047 · 落地门套',x,4.32,1.19,.064,.17,2.38,black)
    for z,h in [(2.327,.106),(.012,.024)]:
        P('门上轨 / 门槛',1.79,4.32,z,2.516,.167,h,black)
    for y in (4.273,4.374):
        for x in (1.80,2.942):
            P('细框推拉门',x,y,1.155,.052,.047,2.253,black)
        for z in (.069,2.25):
            P('推门边轨',2.371,y,z,1.18,.055,.074,black)
        P('滑扇玻璃',2.37,y,1.16,1.103,.008,2.15,window)
    for x in (.625,1.757):
        P('门拉手',x,4.201,1.073,.024,.04,.233,black)
        P('锁舌',x,4.194,.912,.021,.024,.051,metal)
    for i in range(3):P('门轨细槽',1.79,4.266+.053*i,.021,2.44,.006,.007,metal)
    block('西厨侧墙',-3.61,-3.477,-1.14,4.27,-.1,2.85,wall)
    block('灶侧端墙',-5.09,-3.48,-1.17,-1.03,-.105,2.78,wall)
    block('楼梯实墙',5.42,5.58,-6.5,4.39,-.1,3.92,wall)
    block('咖啡柜墙',1.555,1.647,-2.59,-1.855,-.1,2.68,wall)
    block('咖啡柜上封',1.647,2.911,-2.59,-1.855,1.981,2.69,wall)
    block('电梯侧墙',2.909,5.455,-2.59,-1.855,-.1,2.69,wall)
    P('门框底踢脚',4.813,-1.846,.032,1.18,.018,.064,black)
    P('柜侧黑收边',1.585,-1.846,1.34,.106,.024,2.68,black)
    P('健身房口暗色包套',-1.351,-2.121,1.34,.166,.66,2.68,black)
    block('入口走廊右墙',-1.44,-1.33,-6.89,-2.41,-.1,2.69,wall)
    block('入口走廊左墙',-5.11,-4.97,-6.89,-4.008,-.12,2.72,wall)
    block('窗下矮墙',-5.11,-4.97,-4.012,-1.173,-.25,.28,wall)
    block('窗顶梁',-5.11,-4.97,-4.012,-1.173,2.42,2.80,wall)
    for y in (-3.98,-3.07,-2.12,-1.225):
        P('阅读角 · 窗框',-5.021,y,1.364,.116,.06,2.161,black)
    for z in (.31,2.385):P('窗框压边',-5.02,-2.577,z,.115,2.847,.061,black)
    P('阅读角玻璃',-5.02,-2.585,1.349,.006,2.767,2.049,window)
    block('柜后墙',-5.018,-3.146,-4.275,-4.078,-.12,2.704,wall)
    block('居室暗门墙',-4.99,-1.344,-7.05,-6.92,-.12,2.86,wall)
    block('电梯背面',1.545,5.5,-6.81,-6.38,-.12,2.83,wall)
    for c,x,y,l,along in [('厨房',0.072,4.246,.916,0),('东墙',5.413,0,6,1),('玄关',-1.455,-4.667,4.41,1)]:
        P('踢脚 · '+c,x,y,.034,l if not along else .014,l if along else .014,.068,trim)
    # Slender limestone veins spanning the painted pier, as opposed to a tiled wall.
    import random
    rng=random.Random(32)
    from dining import tube
    for i in range(21):
        x=rng.uniform(-.36,.47);z=rng.uniform(.26,2.26);vec=rng.choice([-1,1])
        r=[(x,4.249,z)]
        for j in range(rng.randint(4,16)):
            x+=rng.uniform(.006,.042)*vec;z+=rng.uniform(-.018,.036)
            if not -.40<x<.50:break
            r.append((x,4.249,z))
        if len(r)>1:tube('浅色石脉',r,rng.uniform(.0007,.0017),trim,4)
def ceiling():
    group('03 · 吊顶与暖白灯具')
    block('一层平顶',-5.16,5.6,-7.12,2.74,2.68,2.85,wall)
    block('窗下平顶',-3.60,3.11,2.735,4.48,2.68,2.85,wall)
    block('梯井顶面',3.10,5.6,2.723,4.48,4.87,5.07,wall)
    block('梯上回墙',3.10,5.6,4.25,4.42,2.77,5,wall)
    block('梯上封墙',5.42,5.6,2.73,4.46,2.65,5,wall)
    block('梯井返高',3.08,3.17,2.70,4.27,2.67,5.,wall)
    block('梯前上返',3.09,5.47,2.667,2.76,2.67,5,wall)
    block('过梁 · 低顶',-3.60,3.118,3.107,3.63,2.438,2.679,wall)
    block('梁底 · 空调回风',-3.53,3.14,3.18,3.38,2.421,2.439,white)
    for i in range(8):
        P('G046 · 条形风口',-.155,3.194+.023*i,2.420,5.60,.009,.005,rebate,.0006)
    block('楼梯低梁',2.427,3.12,-1.84,3.14,2.438,2.675,wall)
    for i in range(6):
        P('侧向格栅',2.421,1.29,2.487+.024*i,.01,3.43,.012,rebate,.001)
    block('走廊低窗梁',-4.99,2.51,-1.813,-1.24,2.521,2.677,wall)
    for i in range(4):P('过道回风口',-1.32,-1.232,2.56+i*.026,.98,.01,.012,rebate)
    P('餐边暗槽',.98,-.904,2.671,5.92,.019,.021,rebate)
    for x in [-1.63,.32,1.51,3.54]:
        cylinder('小射灯',(x,-.904,2.582),.025,.162,black,N=24)
        cylinder('小射灯光源',(x,-.904,2.499),.018,.005,light,N=24)
    for x,y in [(-2.28,1.53),(-2.28,.25),(-2.28,2.803),(-2.1,3.932),(.039,3.934),(1.25,3.937),(1.22,1.53),(1.22,-.38),(-2.23,-3.55),(-3.65,-5.799),(-2.36,-5.789),(-2.34,-4.05),(3.68,.62)]:
        h=2.679
        cylinder('无边筒灯',(x,y,h-.004),.038,.011,rebate,N=32)
        cylinder('下照灯芯',(x,y,h-.0102),.021,.0025,light,N=24)

def stairs():
    group('04 · 餐厅折返梯')
    # The first run immediately adjoins the dark pier at the garden slider.
    panel('G049 · 深色方柱',3.103,3.69,1.226,.185,1.145,2.452,black,.003)
    side=mat('踏步 · 淡米灰水磨石','D1CCC4',.38,grain=156)
    nosing=mat('踏边金属','BBBBB3',.35,.46)
    x0=3.031;dx=.254;rise=.169
    for i in range(8):
        x=x0+i*dx
        h=rise*(i+1)
        block('G050 · 石材踏步',x,x+dx,2.015,3.113,h-.191,h-.015,side,.002)
        block('踏面',x-.008,x+dx,2.012,3.115,h-.029,h,side,.002)
        block('边缘收口',x-.006,x-.004,2.018,3.10,h-.036,h-.03,nosing,.0008)
    beam=panel('折板 · 底面',4.06,2.568,.554,2.48,1.07,.147,wall,.004)
    beam.rotation_euler.y=-math.atan2(rise,dx)
    block('中间平台',5.058,5.418,2.015,4.248,1.18,1.352,side)
    for i in range(8):
        z=1.352+rise*(i+1)
        block('折返踏步',5.061-(i+1)*dx,5.061-i*dx,3.124,4.24,z-.249,z,side,.001)
    safety=sheetglass('G051 · 磨边玻璃护栏',.055)
    green=mat('夹胶青边','77999B',.18,.16)
    from dining import mesh
    # Inclined clear balustrade and slim polished edge.
    for start,end in [(3.105,3.951),(3.956,4.965)]:
        corners=[(x,1.994+y,.025+rise/dx*(x-x0)+z) for y in [0,.015] for x,z in [(start,0),(end,0),(end,1.04),(start,1.04)]]
        mesh('无框斜玻璃',corners,[(0,1,2,3),(7,6,5,4),(1,5,6,2),(0,3,7,4),(2,6,7,3),(0,4,5,1)],safety,smooth=False)
        rod('玻璃切边',corners[2],corners[3],.0031,green,N=8)
        for i in [0,1]:
            rod('玻璃立边',corners[i],corners[3-i],.0019,green,N=8)
            x=corners[i][0]+.08*(1 if i==0 else -1)
            cylinder('不锈钢圆固定点',(x,1.99,rise/dx*(x-x0)+.125),.018,.022,metal,axis=(0,1,0),N=24)
    block('梯下矮柜',4.29,5.39,2.14,3.105,.01,.53,white)
    # Fluted screen, bounded by the pier and rear flight.
    screen=mat('G052 · 长虹玻璃','E3DCD0',.32)
    s=screen.node_tree.nodes.get('Principled BSDF');s.inputs['Transmission Weight'].default_value=.44
    P('G052 · 长虹主屏',3.578,3.134,1.298,.746,.012,2.587,screen)
    for x in (3.20,3.959):P('黑色侧封',x,3.14,1.295,.026,.037,2.59,black)
    for j in range(83):
        x=3.208+j*.009
        P('长虹竖棱',x,3.125,1.30,.0035,.006,2.59,window,.0015)
    P('长虹上封',3.579,3.137,2.424,.788,.042,.024,black)
def entry():
    group('05 · 入户门与玄关')
    place('G003',(-3.936,-4.475,0))
    place('G005',(-4.415,-4.276,1.562))
    place('G006',(-4.398,-4.50,1.001))
    # G008 is next to the mirror at the entry of the gym.
    place('G008',(1.268,-2.605,0),90)
    block('玄关收口',-4.99,-4.627,-4.76,-4.106,0,2.68,wall)
    block('柜左齐墙门',-4.957,-4.65,-4.778,-4.755,.01,2.67,white)
    for j in range(4):
        xx=-4.56+.095*j
        P('G007 · 玄关控制',xx,-4.284,1.282,.090,.018,.085,white,.0029)
        if j in (0,2,3):P('显示屏',xx,-4.295,1.286,.061,.004,.045,bronze)
    # An open apartment door plus actual jamb in the camera foreground.
    for x in [-4.505,-3.25]:
        P('G001 · 入户门框',x,-6.712,1.19,.093,.191,2.38,black,.003)
    P('门套上横档',-3.878,-6.714,2.34,1.29,.19,.091,black)
    block('入户左墙',-4.99,-4.52,-6.802,-6.64,0,2.68,wall)
    block('入户右墙',-3.246,-1.387,-6.802,-6.64,0,2.68,wall)
    block('门顶',-4.53,-3.245,-6.76,-6.64,2.35,2.68,wall)
    hinge=bpy.data.objects.new('入户门 · 合页',None);bpy.context.collection.objects.link(hinge);hinge.location=(-3.29,-6.682,0)
    def part(name,p,d,m,r):
        o=box(name,p,d,m,r);o.parent=hinge;return o
    part('门扇',(-.589,0,1.151),(1.178,.077,2.298),bronze,.006)
    part('内侧嵌板',(-.592,.041,1.19),(1.08,.01,2.09),black,.005)
    part('G002 · 指纹面板',(-1.069,-.057,1.083),(.078,.04,.436),black,.012)
    part('长把手',(-1.066,-.124,1.022),(.05,.055,.289),bronze,.018)
    part('连接',(-1.066,-.087,1.128),(.05,.078,.053),metal,.011)
    hinge.rotation_euler.z=radians(-71)
    for i,deg in ((1,-45),(22,-68),(52,-90),(75,-92)):
        hinge.rotation_euler.z=radians(deg);hinge.keyframe_insert('rotation_euler',index=2,frame=i)
def furnish():
    # Local X of the fitted solid table runs normal to the garden wall.
    x=-.90
    place('G016',(x,1.81,0),90)
    place('G019',(x,0,0),90)
    for n,(xx,yy) in enumerate([(.639,-.52),(.651,.257),(-.667,-.537),(-.632,.256)]):
        place('G020',(x+xx,yy,0),-90 if xx>0 else 90,n)
    place('G021',(x,-.135,2.68),90)
    place('G022',(x+.063,.095,.755),84)
    place('G026',(-3.13,1.235,0),90)
    place('G040',(2.28,-2.13,0),180)
    place('G038',(.035,4.247,1.20))
    leaves=place('G039',(.254,3.89,0),-23)
    bpy.context.view_layer.update()
    for o in leaves.objects:
        if o.name.startswith('G053'):
            o.location+=Vector((.422,0,0))+Matrix.Rotation(radians(23),3,'Z')@Vector((2.821-.254,3.135-3.89,.374))
    group('06 · 楼梯侧绿植托架')
    P('置物圆几柱',2.821,3.135,.189,.085,.087,.375,bronze)
    P('圆几底盘',2.821,3.135,.013,.24,.22,.025,bronze)
    place('G062',(-2.041,-2.968,0))
    place('G057',(-3.49,-3.858,0),180)
    place('G055',(-3.639,-2.617,0),151)
    place('G060',(-4.337,-1.987,0),175)
    place('G061',(-4.337,-1.987,.46),180)
    place('G054',(-2.687,-3.583,2.68))
def lighting(scene):
    group('08 · 透窗天光与暖光带')
    w=scene.world=bpy.data.worlds.new('庭院 · 午后');w.use_nodes=True
    nt=w.node_tree;link=nt.links.new
    bg=nt.nodes['Background'];bg.inputs[0].default_value=(.71,.828,1,1);bg.inputs[1].default_value=1.52
    path=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');sky=nt.nodes.new('ShaderNodeBackground')
    sky.inputs[0].default_value=(.22,.55,.98,1.);sky.inputs[1].default_value=3.12
    link(path.outputs['Is Camera Ray'],mix.inputs[0]);link(bg.outputs[0],mix.inputs[1]);link(sky.outputs[0],mix.inputs[2]);link(mix.outputs[0],nt.nodes['World Output'].inputs[0])
    a.sun((4.6,7.6,8.6),(0,0,0),8.6)
    for l in bpy.data.lights:
        if l.type=='SUN':l.angle=.025;l.color=(1,.88,.74)
    area('餐厅漫入 · 推拉门',(1.786,4.17,1.41),(.03,-.8,.74),137,2.35,2.11,(.825,.925,1))
    area('厨房窗光',(-1.76,4.147,1.657),(-1.575,.13,.928),82,2.34,1.24,(.858,.941,1))
    area('厨柜照明',(-2.98,2.23,1.695),(-2.982,2.23,.91),12,.19,2.46,(1,.67,.40))
    area('吊灯向下',(-.9,-.135,1.51),(-.90,-.135,.843),65,.162,1.10,(1,.522,.168))
    area('灯槽上洗',(-.9,-.135,1.69),(-.9,-.135,2.695),64,.147,1.06,(1,.466,.154))
    area('厅顶反光',(.27,-1.084,2.59),(-.906,.148,.685),78,2.4,2.0,(1,.633,.365))
    area('手冲吧暗光',(2.28,-1.87,1.81),(2.25,-1.82,.9),8,.96,.12,(1,.556,.237))
    area('折梯后槽',(4.05,3.858,2.95),(3.04,2.6,.82),82,1.23,1.0,(1,.861,.74))
    area('纱帘漫射',(-4.866,-2.628,1.529),(-1.629,-2.11,1.074),140,2.46,2.25,(.80,.928,1.))
    area('灯树侧面小吊灯',(-2.665,-3.60,1.14),(-3.35,-3.740,.33),7,.14,.14,(1,.583,.259))
    area('玄关下照',(-3.918,-5.67,2.595),(-3.99,-4.7,.90),34,1.7,.84,(1,.889,.767))
    area('玄关开门借光',(-3.953,-6.574,1.320),(-3.89,-4.27,1.25),39,.97,1.96,(1,.954,.859))
    area('健身区帘光',(.02,-6.77,1.617),(.28,-2.162,.8),168,2.39,1.779,(.817,.932,1.)).visible_glossy=False
    area('健身区灯光',(.04,-4.24,2.559),(.04,-4.24,.45),30,1.45,2.15,(1,.866,.726))
    area('走廊亮度',(-1.298,-3.516,2.589),(-1.87,-3.486,.059),30,2.,1.68,(1,.84,.71))
    area('树冠散射光',(.70,4.96,3.26),(-.6,8.20,1.37),440,5.8,2.35,(1,.931,.832))
    area('后院天光',(.36,6.934,5.28),(-.09,6.7,.311),433,7,4,(.83,.92,1.))
def build(preview=False):
    s=base();s.name='A宅 · 一层漫游'
    a.s=s;a.assets={};a.rig=collection('灯光与相机');a.sets=collection('参考布景')
    shade_models();tiles();shell();ceiling();stairs();entry();furnish();lighting(s)
    group('09 · 阅读角外的树冠')
    a.foliage([(-7.63,-2.655,-.70,2.26),(-7.27,-4.18,-.646,2.43),(-7.13,-5.69,-.59,2.14)])
    block('窗外草地',-14,-5.112,-12,2,-.79,-.72,mat('庭院草带','889557',.87))
    block('窗外矮墙',-8.29,-8.146,-11,0,-.776,1.54,wall)
    for module,description in [('kitchen','10 · 餐厨细部'),('gym','11 · 健身区'),('garden','12 · 后院与邻栋')]:
        if preview and not (ROOT/'tools'/'tour'/(module+'.py')).is_file():continue
        group(description)
        import importlib
        m=importlib.import_module(module)
        if preview and not hasattr(m,'build'):continue
        m.build()
    for j in range(3):
        c=place('G085',(-6.03,-2.32-j*1.056,-.213),-48*j,j+24)
        pivot=next(obj for obj in c.objects if obj.type=='EMPTY');pivot.scale=(.74,.81,.704+.08*j)
    for obj in a.rig.objects:
        if obj.type=='LIGHT' and obj.data.type=='AREA':
            obj.visible_glossy=False
    print('ASSETS',len(a.assets),list(a.assets),flush=True)
    s.render.engine='CYCLES'
    s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
    s.render.fps=30;s.render.fps_base=1
    s.render.use_persistent_data=True
    s.cycles.samples=12;s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=3;s.cycles.transmission_bounces=5;s.cycles.transparent_max_bounces=8
    s.cycles.sample_clamp_indirect=4.;s.cycles.use_adaptive_sampling=False;s.cycles.use_animated_seed=False;s.cycles.use_denoising=True
    s.cycles.denoising_use_gpu=True;s.cycles.denoising_quality='BALANCED'
    s.render.image_settings.file_format='PNG';s.render.image_settings.compression=6
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - High Contrast'
    s.render.filepath='//frames/'
    s['说明']='依据原片多机位和估算尺度完成一层拍摄模型。家具与完整穿行区域已组装，镜外墙体、楼梯上段、邻栋及地下空间仅为拍摄示意。'
    bpy.context.view_layer.update()
    return s

