"""Courtyard for the ground floor film. Detailed elements from 00:15 to 00:28.

All dimensions in metres are estimates. Reference plane for the house is
Y=4.42. The clear terrace apron and return are 110 mm above the tiled court.
Call build() in the active tour scene, with assemble globals already populated.
"""
from math import cos, sin, pi, tau, sqrt
from random import Random
from mathutils import Vector as V
import bpy
import assemble as a
import patio as p
from dining import mat, rgb, cylinder, rod, tube, bevel

X,Y,Z=p.X,p.Y,p.Z
L,R,FRONT,BACK=-3.60,3.55,4.42,8.95
DECK,COURT=-.025,-.135
TURN,STEP=1.012,5.348
WALL=1.460
GATE=(1.38,2.52)


class Beams:
    """Batch fixed pieces by material and assembly without hundreds of objects."""
    def __init__(self,name,material,r=.0018):
        self.name,self.m,self.r=name,material,r
        self.points=[]
        self.faces=[]

    def block(self,x,y,z,w,d,h):
        self.plan([(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)],z-h/2,z+h/2)

    def plan(self,outline,z0,z1):
        k=len(self.points)
        n=len(outline)
        self.points.extend((x,y,z) for z in (z0,z1) for x,y in outline)
        self.faces.append(tuple(range(k+n-1,k-1,-1)))
        self.faces.append(tuple(range(k+n,k+n*2)))
        for i in range(n):
            j=(i+1)%n
            self.faces.append((k+i,k+j,k+n+j,k+n+i))

    def done(self):
        if not self.points:
            return
        data=bpy.data.meshes.new(self.name)
        data.from_pydata(self.points,[],self.faces)
        data.materials.append(self.m)
        data.update()
        ob=bpy.data.objects.new(self.name,data)
        bpy.context.collection.objects.link(ob)
        return bevel(ob,self.r,2)


def _wood(name,tone,axis):
    m=mat(name,tone,.52)
    t=m.node_tree
    def node(kind,x,y):
        n=t.nodes.new(kind)
        n.location=(x,y)
        return n
    bs=t.nodes['Principled BSDF']
    tc=node('ShaderNodeTexCoord',-1020,0)
    scale=node('ShaderNodeVectorMath',-820,0)
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=axis
    tex=node('ShaderNodeTexNoise',-600,0)
    tex.inputs['Scale'].default_value=1.85
    tex.inputs['Detail'].default_value=3.6
    tex.inputs['Roughness'].default_value=.62
    tex.inputs['Distortion'].default_value=.48
    col=node('ShaderNodeValToRGB',-350,205)
    for i,f in enumerate((.79,1.15)):
        col.color_ramp.elements[i].color=tuple(c*f for c in rgb(tone)[:3])+(1.,)
        col.color_ramp.elements[i].position=(.25,.78)[i]
    bump=node('ShaderNodeBump',-350,-150)
    bump.inputs['Distance'].default_value=.00022
    bump.inputs['Strength'].default_value=.25
    t.links.new(tc.outputs['Object'],scale.inputs[0])
    t.links.new(scale.outputs[0],tex.inputs['Vector'])
    t.links.new(tex.outputs['Fac'],col.inputs[0])
    t.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    t.links.new(col.outputs[0],bs.inputs['Base Color'])
    t.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m


def _smoke_glass(name,colour,opacity):
    """Thin tinted canopy with clear shadow paths for direct light."""
    m=mat(name,colour,.18,.35)
    t=m.node_tree
    tr=t.nodes.new('ShaderNodeBsdfTransparent')
    tr.location=(-140,-240)
    mix=t.nodes.new('ShaderNodeMixShader')
    mix.location=(350,70)
    mix.inputs[0].default_value=opacity
    t.links.new(tr.outputs[0],mix.inputs[1])
    t.links.new(t.nodes['Principled BSDF'].outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    return m


def _paving():
    rng=Random(68)
    # Porcelain slabs inside the L. Keep the joint understated in moving shots.
    grout=mat('G069 · 细勾缝','b2aa9d',.78)
    base=Beams('G069 · 垫层',grout,0)
    base.block((R+L)/2,(FRONT+BACK)/2,COURT-.084,R-L,BACK-FRONT,.13)
    base.done()
    tile=[]
    for i,c in enumerate(('e7e2d8','e4dfd4','e9e4d9')):
        tile.append(Beams('G069 · 户外大砖 %d'%(i+1),mat('庭院地砖 '+str(i),c,.60,grain=160),.0008))
    w=(TURN-L)/6
    d=(BACK-STEP)/5
    for i in range(6):
        for j in range(5):
            rng.choice(tile).block(L+(i+.5)*w,STEP+(j+.5)*d,COURT-.013,w-.0023,d-.0023,.026)
    for t in tile:t.done()
    # Decking wraps continuously in front of the slider and runs to the gate.
    colours=('c98e58','c68b54','ca8f59','cd935c')
    boards=[Beams('G068 · 横铺木板 %d'%i,_wood('G068 · 蜜色木 '+str(i),c,(1.4,98,31)),.0016)
            for i,c in enumerate(colours)]
    dark=Beams('G068 · 木平台阴缝',mat('缝底 · 深木','58402e',.91),.0006)
    edge=Beams('G068 · 转角收边',_wood('G068 · 木收边','bc7e49',(54,1.4,20)),.0013)
    # Two mitered nosing strips include the entire exposed riser.
    b=.087
    edge.plan([(TURN+.002,STEP-.0005),(TURN+b,STEP-b+.002),
               (TURN+b,BACK),(TURN+.002,BACK)],COURT-.009,DECK)
    boards[0].plan([(L,STEP-b),(TURN+b-.003,STEP-b),
                    (TURN,STEP-.002),(L,STEP-.002)],COURT-.009,DECK)
    dark.block((TURN+b+R)/2,(STEP+BACK)/2,DECK-.078,R-(TURN+b),BACK-STEP,.10)
    dark.block((R+L)/2,(FRONT+STEP-b)/2,DECK-.078,R-L,STEP-b-FRONT,.10)
    # Avoid long cuts across the threshold. Stagger short joins discreetly.
    for x0,x1,y0,y1,n in [(L,R,FRONT,STEP-b,6),(TURN+b,R,STEP-b,BACK,28)]:
        pitch=(y1-y0)/n
        for j in range(n):
            xs=[x0,x1]
            if x1-x0>4:
                xs=[x0,-1.68+.37*(j%3),1.34+.41*(j%2),x1]
            for left,right in zip(xs,xs[1:]):
                rng.choice(boards).block((left+right)/2,y0+(j+.5)*pitch,DECK-.017,
                                         right-left-.0025,pitch-.0032,.034)
    for t in [dark,edge,*boards]:t.done()


def _boundary(wall,black):
    left,right=GATE
    stucco=Beams('G072 · 哑光象牙围墙',wall,.004)
    for x0,x1 in ((L-.11,left),(right,R+.11)):
        stucco.block((x0+x1)/2,BACK+.073,(WALL-.26)/2,x1-x0,.146,WALL+.26)
    # Left parapet continues behind foliage; a metal fence extends toward the kitchen.
    stucco.block(R+.068,(FRONT+BACK)/2,(WALL-.26)/2,.136,BACK-FRONT,WALL+.26)
    stucco.block(L-.068,7.968,(WALL-.26)/2,.136,1.964,WALL+.26)
    stucco.block(L-.068,5.703,.086,.136,2.566,.68)
    stucco.done()
    slats=Beams('G072 · 西侧细栏杆',black,.0018)
    for i in range(39):
        slats.block(L-.022,FRONT+.045+i*.066,.978,.033,.028,1.102)
    for z in (.48,1.45):
        slats.block(L-.046,5.704,z,.026,2.56,.035)
    slats.done()

    door=Beams('G070 · 竖向黑色院门',black,.0023)
    door.block(1.95,BACK+.065,.722,1.128,.05,1.468)
    for i in range(35):
        door.block(1.405+i*.032,BACK+.022,.724,.018,.042,1.460)
    door.block(2.168,BACK+.000,.854,.100,.022,.262)
    door.done()
    steel=mat('院门 · 深色五金','4c4b47',.25,.72)
    rod('G070 · 锁芯',(2.168,BACK-.009,.813),(2.168,BACK-.059,.813),.026,steel)
    a.panel('G070 · 执手',2.107,BACK-.059,.813,.156,.029,.026,steel,.006)
    rod('G070 · 钥匙孔',(2.168,BACK-.013,.922),(2.168,BACK-.021,.922),.012,steel)
    a.panel('G073 · 伞后线条灯',-1.116,BACK-.017,1.318,.842,.034,.035,black,.003)
    a.panel('G099 · 右侧壁盒',2.808,BACK-.024,1.293,.121,.054,.100,black,.004)
    fence=_wood('G072 · 侧墙横板','be8047',(43,1.8,92))
    screen=Beams('G072 · 横向遮挡板',fence,.0022)
    post=Beams('G072 · 木屏立柱',fence,.0035)
    cap=Beams('G072 · 银灰端盖',steel,.002)
    for i in range(4):
        screen.block(R+.047,(FRONT+BACK)/2,WALL+.074+i*.134,.059,BACK-FRONT-.042,.128)
    for i in range(4):
        y=FRONT+.071+i*((BACK-FRONT-.142)/3)
        post.block(R+.047,y,WALL+.288,.095,.094,.574)
        cap.block(R+.047,y,WALL+.579,.105,.106,.021)
    for ob in (screen,post,cap):ob.done()


def _canopy():
    bronze=mat('G088 · 古铜型材','695545',.32,.47)
    glass=_smoke_glass('G088 · 透光板','ced9dc',.135)
    frame=Beams('G088 · 棚架型材',bronze,.003)
    roof=Beams('G088 · 窄进深玻璃棚',glass,.0008)
    z=2.691
    for y in (FRONT+.035,5.274):
        frame.block(-.025,y,z,7.244,.066,.083)
    frame.block(-.025,5.314,z-.051,7.246,.056,.036)
    for i in range(10):
        x=-3.58+i*.790
        frame.block(x,4.873,z,.044,.863,.065)
        if i<9:
            roof.block(x+.395,4.866,z+.038,.78,.80,.011)
    frame.block(-3.563,5.275,1.315,.086,.086,2.674)
    frame.block(3.594,5.275,2.08,.086,.086,1.211)
    frame.done()
    roof.done()
    # The entrance and window cameras are visible under the lintel at seconds 22 and 67.
    for x in (3.302,-3.34):
        a.panel('G087 · 檐下座',x,4.446,2.428,.079,.052,.067,a.ivory,.008)
        rod('G087 · 悬臂',(x,4.453,2.429),(x,4.556,2.429),.017,a.ivory)
        cylinder('G087 · 户外机壳',(x,4.552,2.392),.042,.075,a.ivory,.013,N=20)
        rod('G087 · 暗色镜头',(x,4.582,2.378),(x,4.598,2.368),.020,a.film,.003,N=18)


def _washstand(wall,black):
    # Horizontal louvres face west. From a reverse view they are left of the slider.
    quartz=mat('G078 · 白色石英板','f3eee4',.28,grain=263)
    shadow=mat('G078 · 门缝','171614',.67)
    china=mat('G079 · 白色瓷盆','f9f8f3',.24)
    bronze=mat('G079 · 黑色混水阀','302c2a',.28,.56)
    silver=mat('G079 · 排水盖','949590',.22,.8)
    y0,y1=4.573,5.56
    cy=(y0+y1)/2
    cabinet=Beams('G078 · 错台砌筑柜身',wall,.0024)
    cabinet.block(3.299,cy,.396,.493,y1-y0,.842)
    cabinet.block(3.294,cy,.018,.491,y1-y0+.045,.086)
    cabinet.block(3.279,y1,.445,.535,.074,.772)
    cabinet.block(3.279,y0,.445,.535,.057,.772)
    cabinet.done()
    a.panel('G078 · 白色薄台板',3.255,5.224,.831,.588,1.366,.032,quartz,.0045)
    a.panel('G078 · 叶片阴面',3.047,cy,.438,.019,.923,.745,shadow,.0008)
    rails=Beams('G078 · 百叶门框',black,.0022)
    blades=Beams('G078 · 横百叶',black,.0016)
    for c in (cy-.228,cy+.228):
        for s in (-1,1):
            rails.block(3.021,c+.207*s,.440,.039,.038,.743)
            rails.block(3.021,c,.44+s*.35,.039,.378,.044)
        for i in range(19):
            blades.block(3.026,c,.124+i*.035,.027,.386,.025)
    for s in (-1,1):
        rails.block(2.988,cy+.035*s,.667,.014,.014,.17)
        for z in (.598,.735):rails.block(2.998,cy+.035*s,z,.031,.015,.013)
    rails.done()
    blades.done()
    # Rounded vessel with an actual cavity. Profile ascends the outside, then
    # turns over the lip and down to the drain bed.
    bx,by=3.187,5.144
    basin=p.Part('G079 · 圆角方形洗手盆',china)
    sections=[(.309,.511,.845),(.321,.523,.852),(.347,.541,.951),(.347,.541,.957),
              (.341,.535,.961),(.318,.512,.961),(.312,.506,.956),(.292,.479,.899),
              (.28,.47,.885),(.259,.456,.881)]
    basin.surface([[(bx+x,by+y,z) for x,y in p.round_rect(w,d,.021,8)] for w,d,z in sections],
                  True,True).done()
    cylinder('G079 · 下水孔',(bx,by,.882),.024,.002,shadow)
    cylinder('G079 · 下水盖',(bx,by,.884),.021,.004,silver)
    x=3.436
    cylinder('G079 · 龙头底座',(x,by,.855),.034,.016,bronze)
    cylinder('G079 · 圆柱阀体',(x,by,.906),.022,.114,bronze)
    neck=[(x,by,.951)]+[(x-.101+.101*cos(j*pi/26),by,1.104+.117*sin(j*pi/26)) for j in range(27)]
    tube('G079 · 黑弯龙头',neck,.0097,bronze,20)
    cylinder('G079 · 出水口',(x-.202,by,1.096),.013,.034,bronze)
    rod('G079 · 手柄',(x,by,.926),(x-.036,by-.057,.962),.0058,bronze)
    # Long planter is tiled, with a recessed soil surface. The fern roots and the
    # taller specimens use the soil height. The small pot rests on the coping.
    tiles=Beams('G075 · 贴砖长花池',wall,.001)
    end=8.930
    d=(end-y1)/4
    for i in range(4):
        tiles.block(3.057,y1+(i+.5)*d,.153,.126,d-.002,.356)
    tiles.block(3.304,end-.042,.153,.483,.084,.356)
    tiles.done()
    a.panel('G075 · 长池覆土',3.326,(y1+end)/2,.129,.434,end-y1-.056,.35,mat('覆土','514335',.98))
    # A small potted sapling marks the right-hand end of the worktop.
    pot=V((3.34,4.727,.847))
    clay=mat('G079 · 陶土','b87753',.69)
    p.Part('G079 · 小陶盆',clay).lathe(pot,[(.047,0),(.049,.004),(.061,.083),(.066,.086),
                           (.066,.104),(.060,.104),(.058,.095),(.047,.013)]).done()
    cylinder('G079 · 盆土',pot+.094*Z,.057,.008,shadow)
    bark=mat('G079 · 梢枝','7b5a36',.71)
    leaf=p.material('G079 · 绿枝','739744',.59,colours=True)
    shoots=p.Part('G079 · 花台绿枝',bark)
    leaves=p.Part('G079 · 顶叶',leaf,True)
    rng=Random(40)
    core=p.arc(pot+.09*Z,pot+Z*.304+X*.061,pot+Z*.529-Y*.025,16)
    shoots.tube(core,[.0058-i*.00028 for i in range(17)],7)
    for j in range(5,17):
        d=p.wheel(p.GOLD*j)
        tip=core[j]+d*rng.uniform(.04,.102)+Z*rng.uniform(.024,.044)
        shoots.tube([core[j],tip],[.0019,.0007],6)
        for i in range(5):
            v=p.wheel(i*p.GOLD+j)
            p._bud(leaves,core[j].lerp(tip,.54+.1*i),v*.065+Z*.028,v.cross(Z),p.rgb('699244'),.011)
    shoots.done()
    leaves.done()


def _heater():
    # Immediately outside the left jamb of the kitchen window (00:26 and 01:07).
    white=mat('G083 · 烤漆白','efefea',.33,.2)
    grey=mat('G084 · 镀锌配件','969991',.44,.55)
    cx=-3.347
    a.panel('G083 · 壁挂炉',cx,4.572,1.533,.393,.303,.751,white,.007)
    a.panel('G083 · 前盖',cx,4.728,1.534,.394,.015,.753,white,.004)
    a.panel('G083 · 显示屏',cx,4.738,1.285,.121,.011,.086,a.film,.003)
    a.panel('G083 · 下沿',cx,4.739,1.244,.117,.012,.009,grey,.001)
    curve=[(cx,4.565,1.861),(cx,4.565,1.923)]
    curve+= [(cx-.098+.098*cos(i*pi/24),4.565,1.924+.098*sin(i*pi/24)) for i in range(1,13)]
    tube('G083 · 排气弯管',curve+[(-3.926,4.565,2.022)],.052,white,24)
    for x in (-3.61,-3.87):
        rod('G083 · 管箍',(x-.018,4.565,2.022),(x+.018,4.565,2.022),.057,white)
    gas=mat('G084 · 黄色包管','d8a533',.56)
    for j in range(4):
        x=cx-.12+.08*j
        z=.744+.068*j
        tube('G084 · 管线',[(x,4.583,1.19),(x,4.583,z+.021),(x,4.562,z),(x,4.417,z)],
             .015,gas if j==1 else white,16)
        cylinder('G084 · 接管', (x,4.583,1.096),.021,.055,grey)
    a.panel('G084 · 过滤器',cx,4.514,.572,.115,.176,.288,grey,.012)
    cylinder('G084 · 接头',(cx,4.535,.749),.022,.106,grey)


def _neighbours():
    """Adjacent lower duplexes: recessed ochre render, dark joinery and sunrooms."""
    stone=mat('借景 · 砂色墙','d1c8b8',.90)
    cream=mat('借景 · 杏色外保温','e1d9c8',.87)
    ash=mat('借景 · 灰褐檐口','827369',.73)
    brown=mat('借景 · 棕黑门窗框','453932',.41,.37)
    shade=mat('借景 · 窗龛','323031',.67)
    fabric=mat('借景 · 纱帘','b0aca1',.85)
    rain=mat('借景 · 排水管','afa699',.64)
    lawn=mat('借景 · 路边草色','496235',.91)
    brick=mat('借景 · 路石','9b948c',.86)
    glass=[mat('借景 · 茶色玻璃 '+str(i),c,.17,.57) for i,c in enumerate(('53646b','425058','504946','3e4652'))]
    bodies=Beams('借景 · 邻楼墙身',stone,0)
    wings=Beams('借景 · 邻楼凸窗间墙',cream,.009)
    bands=Beams('借景 · 线脚与女儿墙',ash,.008)
    frames=Beams('借景 · 窗梃与收口',brown,.004)
    recess=Beams('借景 · 暗窗衬',shade,0)
    canopies=Beams('借景 · 上层雨棚',mat('借景 · 磨砂棚板','a1abb2',.23,.39),.004)
    glazing=[Beams('借景 · 玻璃 '+str(i),m,0) for i,m in enumerate(glass)]
    shades=Beams('借景 · 窗帘缝',fabric,0)
    rainpipes=p.Part('借景 · 落水弯管',rain)
    rng=Random(89)

    def opening(x,y,z,w,h,n,horizontal=False):
        # All coordinates refer to outside face. Dark reveal behind inset glazing.
        recess.block(x,y-.025,z,w+.05,.069,h+.042)
        for s in (-1,1):
            frames.block(x+s*w*.5,y-.092,z,.076,.126,h+.055)
            frames.block(x,y-.092,z+s*h*.5,w,.124,.069)
        bands.block(x,y-.109,z-h*.5-.072,w+.19,.238,.062)
        for i in range(n):
            q=x-w*.5+w/n*(i+.5)
            rng.choice(glazing).block(q,y-.072,z,w/n-.052,.019,h-.058)
            if i<n-1:
                frames.block(q+w/n*.5,y-.093,z,.053,.092,h)
            if horizontal:
                frames.block(q,y-.092,z+h*.21,w/n,.078,.051)
            if n>2 and rng.random()<.37:
                for k in range(3):
                    shades.block(q-w/n*.26+.043*k,y-.084,z,.021,.009,h-.09)

    def unit(x,y,s):
        bodies.block(x,y+2.20,3.65,7.766,4.4,8.1)
        bands.block(x,y-.044,7.727,7.918,.44,.248)
        bands.block(x,y-.063,7.922,7.950,.491,.054)
        bodies.block(x-.63*s,y+2.43,8.3,5.88,3.59,1.21)
        bands.block(x-.63*s,y+2.43,8.927,6.12,3.77,.144)
        for i in range(2):
            opening(x+s*(i*2.14-.15),y,6.65,1.4,1.55,2)
        # Projecting pavilion on the lower two floors.
        x0=x+.22*s
        wings.block(x0,y-.386,2.744,3.19,.835,6.05)
        opening(x0,y-.803,1.25,2.70,2.53,4)
        opening(x0+.30*s,y-.803,4.072,1.04,1.887,1)
        bands.block(x0,y-.84,2.708,3.27,.28,.17)
        bands.block(x0,y-.88,2.813,3.44,.39,.053)
        bands.block(x0,y-.82,5.533,3.43,.173,.40)
        bands.block(x0,y-.83,5.763,3.56,.339,.071)
        bands.block(x0+.30*s,y-.843,5.170,1.04,.128,.253)
        sx=x+s*2.786
        bodies.block(sx,y-.025,1.685,1.86,.695,4.22)
        opening(sx,y-.373,1.635,1.008,1.818,2)
        # Glazed upper conservatory with thin metal profiles and glass overhang.
        opening(sx,y-.382,4.665,1.836,1.771,3)
        for z in (3.665,5.624):
            bands.block(sx,y-.29,z,2.152,.66,.165)
            frames.block(sx,y-.636,z+.094,2.18,.072,.042)
        for k in range(5):
            frames.block(sx-1.021+k*.509,y-.552,5.763,.043,1.315,.061)
        frames.block(sx,y-1.19,5.764,2.124,.061,.063)
        canopies.block(sx,y-.58,5.79,2.043,1.168,.017)
        # Upper deck canopy on slim columns.
        tx=x-s*.22
        for q in (-1.,1.):
            frames.block(tx+q*.873,y-.701,6.669,.067,.063,1.803)
        for j in range(4):
            frames.block(tx-.918+j*.612,y-.468,7.568,.052,1.025,.083)
        frames.block(tx,y-.959,7.57,1.887,.077,.081)
        canopies.block(tx,y-.483,7.601,1.851,.968,.019)
        # Recessed bay to the opposite side and an exposed drainpipe.
        bx=x-2.683*s
        for z in (1.45,4.17):
            opening(bx,y,z,1.49,1.903,2,True)
        wings.block(bx-s*1.012,y-.153,3.37,.299,.32,7.094)
        for z in (2.86,5.74):
            bands.block(bx,y-.070,z,2.514,.44,.192)
        rainpipes.tube([(bx+.876*s,y-.26,.05),(bx+.876*s,y-.26,7.40),
                        (bx+.876*s,y-.14,7.52),(bx+.876*s,y-.129,7.68)],.048,12)
    for spec in ((1.73,16.18,1),(-6.12,15.76,-1),(9.60,16.83,-1)):
        unit(*spec)
    for obj in (bodies,wings,bands,frames,recess,canopies,shades,rainpipes,*glazing):
        obj.done()
    a.panel('借景 · 乔木种植地',0,13.2,-.305,35,17.56,.23,lawn,.0)
    a.panel('借景 · 小区园路',2.04,12.5,-.123,2.66,6.93,.152,brick,.002)


def _copse():
    """Sparse deciduous trees. Real branch forks and curled leaves rather than billboards."""
    bark=mat('借景 · 树皮','6c5747',.89)
    twig=mat('借景 · 林梢','675936',.9)
    leaf=p.material('借景 · 叶层','617c39',.64,colours=True)
    rng=Random(1022)
    dark=p.rgb('2a542d')
    bright=p.rgb('95ae3a')
    tip=p.rgb('c1d96a')
    # Plant height denotes the top twig height above the garden path.
    specs=[(-.30,10.68,4.38,1.84,.88),(-3.78,10.04,5.97,2.24,.99),
           (-4.50,6.57,3.86,1.47,.69),(5.24,10.45,4.06,1.64,.84),
           (6.18,7.65,5.03,1.89,.64),(-7.19,11.88,5.08,1.92,.91)]
    for t,(x,y,h,reach,brightness) in enumerate(specs):
        wood=p.Part('借景 · 主干 %02d'%(t+1),bark)
        stems=p.Part('借景 · 新梢 %02d'%(t+1),twig)
        leaves=p.Part('借景 · 树冠 %02d'%(t+1),leaf,True)
        root=V((x,y,-.239))
        top=root+V((rng.uniform(-.29,.29),rng.uniform(-.25,.25),h*.92))
        mid=p._woody(wood,root,root.lerp(top,.55)+X*.18,top,.119,.029,rng,15)
        for k in range(19):
            j=4+int(k*.56)
            phi=p.GOLD*k+rng.uniform(-.39,.39)
            out=p.wheel(phi)
            side=Z.cross(out)
            length=reach*rng.uniform(.76,1.06)*sqrt(1-(k/21)**2)
            cap=mid[j].lerp(top,.24)+out*(.74*length)+Z*h*(.075+.038*sin(phi*2))
            arm=p._woody(wood,mid[j],mid[j].lerp(cap,.48)+Z*.18,cap,.033,.012,rng,8)
            for b in range(8):
                d=p.wheel(phi+rng.uniform(-1.44,1.44))
                crown=cap+d*rng.uniform(.29,.72)+V((0,0,rng.uniform(-.22,.40)))
                origin=arm[5+b%4]
                fork=p._woody(wood,origin,(origin+crown)*.5+side*.11,crown,.010,.005,rng,4)
                for step in range(6):
                    vec=p.wheel(step*p.GOLD+phi)+Z*rng.uniform(-.64,1.40)
                    stop=crown+vec*rng.uniform(.168,.4)
                    start=fork[3+step%2]
                    stems.tube([start,stop],(.0036,.0015),4)
                    # Opposing, slightly irregular dark and light leaf pairs.
                    tone=p._mix(dark,bright,rng.uniform(.14,.74)*brightness)
                    for i in range(8):
                        pt=start.lerp(stop,(i+1)/8.)
                        ray=p.wheel(i*p.GOLD+phi+step*.29)
                        v=(ray+vec*.23+Z*rng.uniform(-.91,.63)).normalized()*rng.uniform(.089,.169)
                        colour=p._mix(tone,tip,rng.uniform(.02,.29)*i/7)
                        p._bud(leaves,pt,v,v.cross(Z)+Z*rng.uniform(-.04,.04),colour,
                               rng.uniform(.022,.037),rng.uniform(.36,.8))
        for part in (wood,stems,leaves):
            part.done()



def _returns():
    """Second-floor parapets and neighbouring side courtyards visible past the screens."""
    shell=mat('借景 · 同排浅墙','d6cabe',.87)
    alu=mat('借景 · 同排窗框','493b30',.37,.61)
    cornice=mat('借景 · 细灰檐边','86756c',.54)
    coated=mat('借景 · 天光反射','526477',.16,.59)
    walls=Beams('借景 · 侧院与上部墙体',shell,.004)
    trim=Beams('借景 · 阳台与檐边',cornice,.004)
    posts=Beams('借景 · 同排外窗铝框',alu,.003)
    panes=Beams('借景 · 同排窗玻璃',coated,.001)
    walls.block(-.259,4.298,4.51,6.677,.239,3.22)
    walls.block(4.36,4.23,5.48,2.668,.358,1.24)
    walls.block(8.79,2.587,2.822,6.56,3.635,6.215)
    walls.block(-7.20,2.587,2.822,7.179,3.635,6.215)
    trim.block(-.133,4.46,2.924,20.848,.155,.187)
    # In the outdoor sink reverse shot one sees a continuation of the glazed canopy.
    tr=Beams('借景 · 邻家遮棚',_smoke_glass('邻墙 · 采光顶','afc4cc',.32),.002)
    for sign in (-1,1):
        tr.block(sign*6.785,4.85,2.716,6.393,.867,.022)
        posts.block(sign*6.785,5.274,2.688,6.393,.059,.091)
        for k in range(1,9):
            posts.block(sign*(3.55+.8*k),4.88,2.682,.047,.91,.068)
        for j in range(2):
            x=sign*(6.99+j*2.24)
            posts.block(x,4.417,1.607,1.74,.046,1.58)
            for s in (-1,1):
                panes.block(x+s*.404,4.458,1.607,.769,.012,1.44)
    for x in (-8.8,-5.4,-1.9,1.18,4.93,8.3):
        posts.block(x,4.477,4.335,2.29,.115,2.114)
        for i in (-1,0,1):
            panes.block(x+i*.729,4.542,4.335,.676,.018,1.98)
        trim.block(x,4.539,3.218,2.523,.35,.114)
        for s in range(5):
            posts.block(x-1.149+.5745*s,4.707,3.741,.022,.032,1.020)
        posts.block(x,4.707,4.264,2.414,.046,.044)
    # Side rows disappear behind live greenery and narrow slats.
    for sign in (-1,1):
        x=sign*10.33
        walls.block(x,9.79,3.386,2.63,10.659,7.046)
        for y in (5.67,8.68,11.74,14.154):
            for z in (1.737,4.491,6.362):
                posts.block(x-sign*1.355,y,z,.106,1.948,1.197)
                for off in (-1,1):
                    panes.block(x-sign*1.422,y+.462*off,z,.032,.875,1.082)
                trim.block(x-sign*1.409,y,z-.607,.235,2.067,.089)
        for z in (2.83,5.38,6.91):
            trim.block(x-sign*1.29,9.79,z,.428,10.738,.149)
    for batch in (walls,trim,posts,panes,tr):batch.done()

def _understory():
    """Ferns along the masonry lip plus loosely planted broad leaves behind the fence."""
    rng=Random(201)
    green=p.material('庭院 · 阴生草本','69863c',.49,colours=True)
    leaf=p.Part('G075 · 低矮花叶与地被',green,True)
    for index in range(18):
        origin=V((rng.uniform(3.207,3.441),5.846+.166*index,.311))
        if index in (6,9,13):
            continue
        for i in range(21):
            tone=p._mix(p.rgb('376033'),p.rgb('7e9830'),rng.random())
            pitch=rng.uniform(.69,1.21)
            p._frond(leaf,origin,i*p.GOLD+.29*index,rng.uniform(.18,.35),pitch,
                     rng.uniform(.29,.55),rng.uniform(.021,.047),tone,rng)
    leaf.done()
    # Make a darker cluster above the side fence in the view toward the patio table.
    stems=p.Part('窗外 · 侧院阔叶茎',mat('侧院 · 叶柄','698540',.74))
    broad=p.Part('窗外 · 侧院阔叶丛',green,True)
    for k,(x,y) in enumerate(((-4.346,6.415),(-4.41,8.18),(-2.974,9.947))):
        for j in range(14):
            az=j*p.GOLD+k
            base=V((x,y,-.20))
            tip=base+p.wheel(az)*.329+Z*rng.uniform(1.65,2.39)
            stems.tube(p.arc(base,base.lerp(tip,.59)-p.wheel(az)*.245,tip),.014,7)
            c=p._mix(p.rgb('335024'),p.rgb('829b3a'),rng.random())
            p._frond(broad,tip,az,rng.uniform(.66,1.14),rng.uniform(.42,1.25),
                      rng.uniform(.22,.51),rng.uniform(.09,.201),c,rng)
    stems.done()
    broad.done()


def _furniture():
    # The mounting origin of G063 is the centre of its ballast. The canopy offset
    # is 1.58 m toward +X, bringing the table well inside the shaded footprint.
    a.place('G063',(-3.072,7.422,COURT))
    a.place('G064',(-1.444,7.451,COURT),-15)
    for j,(x,y,angle) in enumerate([(-2.131,7.073,119),(-.828,6.996,-126),(-1.545,8.237,8)]):
        a.place('G065',(x,y,COURT),angle,j,'G066' if j else None)
    a.place('G071',(1.190,8.615,DECK),-2)
    a.place('G074',(.561,8.586,COURT))
    longbed=a.place('G076',(3.198,7.343,.304),-90)
    for ob in longbed.objects:
        if ob.name.startswith('G076'):
            # Keep the back of the sword-leaf crown clear of the timber screen.
            ob.scale.y=.70
            ob.location.y-=.040
        if ob.name.startswith('G077') and '蕨' not in ob.name:
            # Sit on the tiled front lip instead of floating above the earth.
            ob.location+=V((0,.068,.027))
    clump=a.place('G085',(-2.845,5.756,.172))
    next(o for o in clump.objects if o.type=='EMPTY').scale.x=.703
    a.place('G086',(.006,FRONT,1.478),180)
    a.place('G086',(3.31,FRONT,1.489),180,1)
    # Shallow raised bed underneath the kitchen window plants.
    a.panel('窗外 · 侧池外壁',-2.597,5.927,.032,.097,1.437,.345,a.ivory)
    for y in (5.249,6.602):
        a.panel('窗外 · 侧池端壁',-3.12,y,.032,.953,.087,.345,a.ivory)
    a.panel('窗外 · 侧池土面',-3.121,5.929,.012,.958,1.28,.32,
            mat('窗外 · 表土','4c3c2d',.89))
    # Shorter companion planting, sharing the actual leaf and petiole meshes.
    for i,(x,y,scale,angle) in enumerate(((-3.133,6.35,.54,0),(-2.841,6.214,.38,-40))):
        clump=a.place('G085',(x,y,.172),angle,i+1)
        origin=next(o for o in clump.objects if o.type=='EMPTY')
        origin.scale=(scale*.74,scale,scale*1.21)


def build():
    """Build the set only, leaving the caller's lights, camera and house intact."""
    if bpy.context.collection == a.s.collection:
        a.focus(a.sets)
    wall=mat('G072 · 暖白细砂墙','f0e6d1',.83,grain=186.)
    black=mat('G070 · 炭黑粉末涂层','282627',.36,.39)
    _paving()
    _boundary(wall,black)
    _canopy()
    _washstand(wall,black)
    _heater()
    _neighbours()
    _returns()
    _copse()
    _understory()
    _furniture()
    bpy.context.view_layer.update()

