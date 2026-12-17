"""Kitchen inserts for the G-series room tour. Metres, Z up.

The rear windows face the sink. The beverage station and decorated sliding
door face +Y. Locations follow the room assembly, not the original concept art.
"""
from math import cos, sin, pi, radians
from pathlib import Path
from types import SimpleNamespace

import bpy

from casework import _box, _blocks, _rod, _finish, _lathe
from dining import mesh, tube, lathe

ROOT = Path(__file__).resolve().parents[2]
TAU = 2*pi
COFFEE_X = 2.28
COFFEE_Y = -2.13
DOOR_X = 3.65
DOOR_Y = -1.855


def _palette():
    return SimpleNamespace(
        chrome=_finish('水槽 · 镜铬','e0dfdc',.096,.98,shine=.26),
        satin=_finish('水槽 · 拉丝钢','c2c0bb',.256,.92),
        body=_finish('厨房 · 奶白烤漆','f0eae0',.365,shine=.095),
        stone=_finish('厨房 · 石英石台面','f4f0e8',.265,shine=.16),
        pull=_finish('橱柜 · 香槟拉手','c7a36f',.277,.78),
        shadow=_finish('小电器 · 阴影','211f1e',.54),
        black=_finish('小电器 · 钢琴黑','161519',.135,.35,shine=.40),
        silver=_finish('小电器 · 暖银','dad1c3',.215,.89,shine=.14),
        cup=_finish('瓷器 · 米白','f8f3e8',.23,shine=.32),
        plastic=_finish('设备 · 本白','ede7da',.39),
        enamel=_finish('灶台 · 珊瑚粉珐琅','df765f',.255,shine=.31),
        led=_finish('厨电指示灯 · 中性白','b9e0ff',.27,emission=1.9),
    )


def _round_ring(x,y,z,width,depth,r,n=10):
    ring=[]
    for j,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(n+1):
            angle=(j+i/n)*pi/2
            ring.append((x+u*(width/2-r)+r*cos(angle),
                         y+v*(depth/2-r)+r*sin(angle), z))
    return ring


def _loft(name,material,sections):
    """A closed, radiused profile with a genuine opening through its axis."""
    n=len(sections[0])
    verts=[pt for ring in sections for pt in ring]
    faces=[]
    for n0 in range(len(sections)):
        b=n0*n
        c=((n0+1)%len(sections))*n
        for j in range(n):
            k=(j+1)%n
            faces.append((b+j,b+k,c+k,c+j))
    return mesh(name,verts,faces,material,True,True)


def _worktop(m):
    x,y=-1.90,3.910
    p='G033 · '
    # The outer top and its aperture share one continuous stone mesh. The
    # opening perimeter is offset from the worktop centre to leave room for tap.
    slab=[]
    for z,e in [(.872,.0025),(.8725,.001),(.8745,0),(.897,0),
                (.899,.0008),(.900,.0028)]:
        slab.append(_round_ring(-1.92,3.9375,z,3.10-2*e,.625-2*e,.004))
    for z,e in [(.900,.0015),(.8997,.00055),(.8983,0),(.873,0),(.872,.001)]:
        slab.append(_round_ring(x,y,z,.770+2*e,.436+2*e,.022+e))
    _loft(p+'石英石开槽台面',m.stone,slab)
    # A pressed stainless bowl, rolled lip and radiused stamped bottom,
    # extending to the circular waste opening, including its underside.
    basin=[]
    for z,w,d,r in [(.870,.742,.407,.019),(.890,.742,.407,.019),
                    (.894,.766,.432,.021),(.900,.769,.435,.022),
                    (.901,.768,.434,.022),(.901,.733,.399,.021),
                    (.900,.730,.396,.021),(.898,.728,.394,.021),
                    (.893,.726,.392,.020),(.728,.701,.367,.027),
                    (.712,.698,.364,.031),(.698,.687,.353,.042),
                    (.690,.674,.340,.048),(.686,.654,.320,.051),
                    (.684,.633,.299,.053),(.684,.595,.261,.055)]:
        basin.append(_round_ring(x,y,z,w,d,r))
    for z,r in ((.679,.064),(.677,.053),(.674,.049),(.666,.047),(.666,.051)):
        basin.append(_round_ring(x,y+.064,z,2*r,2*r,r-.00001))
    for z,w,d,r in [(.681,.630,.296,.053),(.682,.657,.323,.051),
                    (.688,.687,.353,.042),(.710,.706,.372,.033),(.731,.708,.374,.026)]:
        basin.append(_round_ring(x,y,z,w,d,r))
    _loft(p+'下沉式不锈钢内胆',m.satin,basin)
    _rod(p+'落水口', (x,y+.064,.675),.051,.005,m.chrome,'Z',54)
    _rod(p+'过滤篮暗槽',(x,y+.064,.6774),.039,.001,m.shadow,'Z',54)
    _rod(p+'过滤篮盖',(x,y+.064,.6785),.029,.002,m.satin,'Z',54)
    _rod(p+'提钮',(x,y+.064,.683),.008,.009,m.chrome,'Z',30)
    for theta in (i*TAU/12 for i in range(12)):
        _box(p+'滤孔辐条',(x+.034*cos(theta),y+.064+.034*sin(theta),.6785),
             (.012,.003,.002),m.satin,.00045,(0,0,theta),seg=2)
    _box(p+'溢水口框',(x+.18,y+.191,.845),(.066,.005,.026),m.chrome,.0018)
    _box(p+'溢水口槽',(x+.18,y+.188,.845),(.059,.002,.019),m.shadow,.0008)
    # The two under-sink doors enclose empty space where the bowl descends.
    _box(p+'内收踢脚',(-1.920,3.968,.044),(3.07,.54,.088),m.satin)
    _box(p+'柜背',(-1.920,4.234,.480),(3.1,.032,.784),m.body)
    _box(p+'柜底',(-1.920,3.944,.098),(3.098,.555,.020),m.body)
    stops=(-3.47,-2.769,-2.322,-1.90,-1.478,-.924,-.370)
    for j,xx in enumerate(stops):
        if j==3:
            continue
        xx+=.009 if j==0 else (-.009 if j==len(stops)-1 else 0)
        _box(p+'立隔板',(xx,3.943,.490),(.018,.550,.764),m.body)
    for i,(l,r) in enumerate(zip(stops,stops[1:])):
        xc=(l+r)/2
        _box(p+'平门 %02d'%(i+1),(xc,3.653,.480),(r-l-.003,.021,.779),m.body,.0018)
        if i==0:
            continue  # blank panel behind the full-height appliance return
        w=(r-l)*.57
        _rod(p+'细拉手',(xc,3.613,.803),.0054,w,m.pull,'X',20)
        for s in (-1,1):
            _rod(p+'拉手座',(xc+s*(w/2-.0054),3.628,.803),.0054,.031,m.pull,'Y',20)
    # The 60 mm filler ties the top to the 90-degree return of G026.
    _box(p+'转角接板',(-3.150,3.595,.886),(.635,.060,.028),m.stone,.001)
    _box(p+'转角收口',(-2.845,3.606,.480),(.018,.082,.784),m.body)
    # Low stone upstand under the continuous sill.
    material=_finish('窗下 · 细纹石面','eee8df',.34)
    nt=material.node_tree
    if not nt.nodes.get('浅石纹'):
        tex=nt.nodes.new('ShaderNodeTexNoise')
        tex.name='浅石纹'
        tex.inputs['Scale'].default_value=9
        tex.inputs['Detail'].default_value=5
        tex.inputs['Distortion'].default_value=.25
        coords=nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(coords.outputs['Object'],tex.inputs['Vector'])
        tones=nt.nodes.new('ShaderNodeValToRGB')
        tones.color_ramp.elements[0].position=.385
        tones.color_ramp.elements[1].position=.418
        tones.color_ramp.elements[0].color=(.605,.587,.574,1)
        tones.color_ramp.elements[1].color=(.888,.875,.81,1)
        nt.links.new(tex.outputs[0],tones.inputs[0])
        nt.links.new(tones.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
    _box(p+'浅纹挡水板',(-1.92,4.233,.920),(3.10,.034,.04),material,.0009)
    _faucet(m,x,4.174)


def _faucet(m,x,y):
    p='G034 · '
    _lathe(p+'台面底座',(x,y,.9),[(0,.032),(.002,.033),(.004,.032),
                (.006,.024),(.008,.021),(.044,.021),(.046,.0205)],m.chrome)
    _rod(p+'阀柱',(x,y,.981),.022,.076,m.chrome)
    _rod(p+'混水阀',(x,y-.020,.982),.026,.080,m.chrome,'Y',48)
    _rod(p+'密封环',(x,y-.059,.982),.025,.003,m.shadow,'Y',48)
    _rod(p+'圆形阀柄',(x,y-.071,.982),.026,.023,m.chrome,'Y',48)
    _rod(p+'侧拨杆根部',(x-.016,y-.070,.994),.007,.012,m.satin,'Y',28)
    tube(p+'斜向拨杆',[(x-.016,y-.070,.994),(x-.079,y-.070,1.042)],.0052,m.chrome,18)
    tube(p+'拨杆封头',[(x-.0782,y-.07,1.0414),(x-.080,y-.07,1.04275)],.00545,m.chrome,16)
    # A single modest elbow, deliberately distinct from the white island faucet.
    path=[(x,y,1.016),(x,y,1.200),(x,y,1.223)]
    path.extend((x,y-.040+.040*cos(i*pi/32),1.227+.040*sin(i*pi/32)) for i in range(17))
    path.extend([(x,y-.090,1.267),(x,y-.194,1.267)])
    tube(p+'弯管',path,.0158,m.chrome,36)
    _rod(p+'旋转座',(x,y,1.019),.019,.013,m.satin)
    _rod(p+'出水嘴',(x,y-.201,1.267),.0175,.029,m.chrome,'Y',48)
    _rod(p+'起泡器',(x,y-.195,1.250),.0139,.013,m.chrome,'Z',36)
    _rod(p+'起泡器内圈',(x,y-.195,1.2434),.0115,.001,m.shadow,'Z',36)


def _blinds_and_switches(m):
    p='G037 · '
    x,y,w=-1.765,4.166,2.657
    slat=_finish('厨房百叶 · 骨白','f4efe4',.38,.055)
    _box(p+'上轨',(x,y,2.170),(w,.062,.058),slat,.0035)
    # Matched to the partly raised horizontal blind seen at 02:08.
    for i in range(23):
        _box(p+'弧叶 %02d'%(i+1),(x,y,2.126-.0188*i),(w,.041,.0026),slat,
             .0012,(radians(14),0,0),seg=2)
    _box(p+'下轨',(x,y,1.686),(w,.046,.022),slat,.003)
    for dx in (-1.22,-.635,-.029,.60,1.193):
        for dy in (-.021,.021):
            _rod(p+'梯绳',(x+dx,y+dy,1.92),.0008,.456,m.plastic,'Z',10)
    _rod(p+'牵引绳',(-.482,4.130,1.86),.00085,.637,m.plastic,'Z',10)
    _rod(p+'牵引坠',(-.482,4.130,1.540),.0065,.027,m.plastic)
    p='G097 · '
    for x,w in ((-.272,.212),(.209,.165)):
        _box(p+'底盒',(x,4.241,1.049),(w,.018,.086),m.plastic,.003)
    for x in (.169,.249):
        _box(p+'双联跷板',(x,4.228,1.049),(.078,.009,.079),m.cup,.003)
    _box(p+'窗侧面板',(-.336,4.226,1.049),(.073,.015,.074),m.cup,.003)
    _rod(p+'圆控',(-.283,4.209,1.052),.035,.046,m.plastic,'Y')
    _rod(p+'轮缘',(-.283,4.190,1.052),.0356,.0025,m.silver,'Y')
    _blocks(p+'插孔',(-.213,4.2318,1.05),[
        ((-.012,0,.014),(.003,.001,.009),m.shadow),
        ((.012,0,.014),(.003,.001,.009),m.shadow),
        ((0,0,-.005),(.003,.001,.009),m.shadow)],.0003,seg=2)
    for sign in (-1,1):
        _box(p+'斜孔',(-.213+sign*.012,4.2318,1.029),(.003,.001,.009),m.shadow,.00026,(0,sign*.52,0))


def _pot(m):
    # G026 is turned +90°. The burner at camera left in 00:08 is its local -X.
    x,y,z=-3.13-.014-.02025,1.235+1.053-.231,.978
    p='G032 · '
    dark=_finish('珐琅锅 · 锅沿','53413b',.32,.26)
    lid=_finish('珐琅锅 · 暖珊瑚','ed8a76',.22,shine=.36)
    lathe(p+'铸铁珐琅锅',x,y,[(0,z),(.086,z),(.096,z+.003),(.103,z+.012),
         (.106,z+.019),(.112,z+.103),(.115,z+.108),(.115,z+.113),
         (.109,z+.113),(.104,z+.022),(.095,z+.011),(0,z+.011)],m.enamel)
    _rod(p+'锅沿',(x,y,z+.114),.114,.003,dark,n=72)
    lathe(p+'浅弧盖',x,y,[(0,z+.115),(.114,z+.115),(.118,z+.118),
        (.118,z+.121),(.116,z+.124),(.096,z+.125),(.091,z+.127),
        (.056,z+.131),(.019,z+.132),(0,z+.132)],lid)
    _lathe(p+'提钮',(x,y,z+.132),[(0,.013),(.002,.014),(.004,.010),
        (.013,.010),(.016,.018),(.020,.021),(.023,.020),(.025,.016)],m.pull)
    for s in (-1,1):
        e=s*.098
        pts=[(x-.040,y+e,z+.081)]
        pts.extend((x-.04*cos(q*pi/16),y+s*(.120+.027*sin(q*pi/16)),z+.089)
                   for q in range(17))
        pts.append((x+.04,y+e,z+.081))
        tube(p+'圆耳',pts,.0066,m.enamel,12)


def _machine(m):
    # Espresso maker at the left end as seen by a person looking toward -Y.
    x,y=COFFEE_X+.379,COFFEE_Y
    p='G041 · '
    cream=_finish('咖啡机 · 暖白金属','e7dcc7',.31,.34,shine=.16)
    panel=_finish('咖啡机 · 熄屏','14181e',.15,.40,shine=.4)
    _box(p+'内收脚',(x,y,.913),(.254,.392,.026),m.shadow,.008)
    _box(p+'下壳',(x,y,.932),(.271,.414,.022),m.silver,.0055)
    _box(p+'主体',(x,y-.068,1.108),(.268,.270,.336),cream,.012,seg=6)
    _box(p+'水箱',(x,y-.208,1.105),(.241,.037,.308),m.black,.009)
    _box(p+'顶盖',(x,y-.056,1.281),(.263,.299,.011),m.silver,.004)
    _box(p+'豆仓盖',(x,y-.073,1.292),(.212,.201,.014),m.black,.005)
    _box(p+'冲煮部背衬',(x,y+.071,1.046),(.207,.009,.203),m.satin,.004)
    _box(p+'外伸机头',(x,y+.102,1.178),(.251,.159,.052),cream,.011)
    _box(p+'冲煮部下圈',(x,y+.139,1.154),(.186,.094,.018),m.chrome,.005)
    _box(p+'斜面屏座',(x,y+.157,1.248),(.243,.023,.145),m.silver,.009,
         (radians(37),0,0))
    _box(p+'触摸屏',(x,y+.169,1.257),(.222,.006,.124),panel,.0024,(radians(37),0,0))
    _box(p+'触控边沿',(x,y+.211,1.190),(.205,.009,.009),m.chrome,.0034)
    _box(p+'出水头',(x,y+.136,1.125),(.084,.076,.057),m.satin,.009)
    for dx in (-.016,.016):
        _rod(p+'双孔分流嘴',(x+dx,y+.152,1.086),.007,.023,m.chrome)
        _rod(p+'嘴孔',(x+dx,y+.152,1.074),.0047,.002,m.shadow)
    _box(p+'滴水盘凹口',(x,y+.132,.944),(.224,.132,.004),m.black,.0017)
    _blocks(p+'滴水格栅',(x,y+.132,.948),[
        ((i*.009,0,0),(.005,.119,.004),m.silver) for i in range(-12,13)],.0008,seg=2)
    _rod(p+'蒸汽旋钮',(x+.136,y+.028,1.211),.018,.015,m.pull,'X')
    _rod(p+'蒸汽接口',(x+.098,y+.134,1.149),.014,.042,m.chrome,'Y')
    tube(p+'奶泡弯杆',[(x+.098,y+.149,1.149),(x+.10,y+.155,1.146),
         (x+.114,y+.173,1.130),(x+.152,y+.188,1.026),
         (x+.157,y+.19,1.013),(x+.159,y+.191,1.004)],.005,m.satin,16)
    tube(p+'蒸汽嘴',[(x+.159,y+.191,1.012),(x+.159,y+.191,.996)],.007,m.shadow,14)


def _mug(m,x,y,z,angle):
    p='G042 · '
    lathe(p+'瓷杯',x,y,[(0,z),(.028,z),(.031,z+.001),(.032,z+.006),
                (.038,z+.013),(.039,z+.025),(.041,z+.085),(.040,z+.087),
                (.0375,z+.087),(.0368,z+.085),(.035,z+.023),(.029,z+.010),(0,z+.01)],m.cup,40)
    pts=[]
    for i in range(23):
        t=(i/22-.5)*pi
        r=.037+.029*cos(t)
        pts.append((x+r*cos(angle),y+r*sin(angle),z+.049+.024*sin(t)))
    tube(p+'杯耳',pts,.005,m.cup,10)


def _coffee_station(m):
    _machine(m)
    p='G042 · '
    x,y=COFFEE_X+.029,COFFEE_Y+.01
    for dz in (.906,1.038):
        _box(p+'杯架横隔',(x,y,dz),(.352,.184,.009),m.plastic,.0032)
    for dx in (-.172,.172):
        _box(p+'支架',(x+dx,y,.973),(.008,.184,.133),m.plastic,.0025)
    for j,dx in enumerate((-.095,.04)):
        _mug(m,x+dx,y+.021,.9105,-.5+j*.94)
        _mug(m,x+dx+.021,y-.005,1.0425,pi-.4+j*.95)
    # Silver canisters on the upper ledge. G040 rotated 180 degrees about Z,
    # shelf upper face at 1.535 m, inner return -2.373 and front edge -2.065.
    z=1.535
    for dx,r,h in ((.451,.082,.175),(.246,.073,.131)):
        x,y=COFFEE_X+dx,COFFEE_Y-.093
        _lathe(p+'银色封口罐',(x,y,z),
               [(0,r-.008),(.002,r-.002),(.005,r),(.009,r),
                (h-.007,r),(h-.004,r-.002),(h,r-.004)],m.silver)
        _rod(p+'胶圈',(x,y,z+h-.002),r,.003,m.shadow)
        _rod(p+'圆盖',(x,y,z+h+.005),r+.003,.012,m.chrome)
        _rod(p+'翻盖球钮',(x-r-.003,y,z+h+.009),.008,.021,m.silver,'X')
    p='G043 · '
    x,y=COFFEE_X-.362,COFFEE_Y-.041
    cover=_finish('圆罩 · 烟墨亮面','43332f',.108,.54,shine=.57)
    _lathe(p+'底座',(x,y,.9),[(0,.091),(.003,.098),(.012,.103),(.061,.108),
             (.064,.106),(.067,.100)],m.black)
    _rod(p+'饰环',(x,y,.968),.104,.004,m.silver,n=72)
    _lathe(p+'烟色圆顶',(x,y,.970),[(0,.104),(.007,.106),(.021,.107),(.086,.105),
            (.111,.101),(.134,.095),(.151,.086),(.163,.072),(.171,.054),
            (.175,.036),(.176,.019)],cover,n=80)
    _box(p+'拨片',(x,y+.107,.935),(.057,.004,.006),m.silver,.0017)


def _printed_panel(center,width,front,z,h,side):
    """Rectify the original door artwork using per-row UVs on two leaves.
    The source crops off the left edge. Preserve the original illustration and
    extend only the unprinted cream margin. Keep cropped text outside the UVs.
    """
    src=ROOT/'references/G044/02m15s.png'
    mat=_finish('G044 · 原片贴饰','f2eadb',.39)
    nt=mat.node_tree
    n=nt.nodes.new
    link=nt.links.new
    if not nt.nodes.get('图案门原片'):
        tex=n('ShaderNodeTexImage')
        tex.name='图案门原片'
        tex.location=(-910,300)
        tex.image=bpy.data.images.load(str(src), check_existing=True)
        if not tex.image.packed_file:
            tex.image.pack()
        # Remove a moderate part of the colour cast and the ambient shading,
        # clipping the sampled wall to a uniform warm white on both leaves.
        gain=n('ShaderNodeVectorMath')
        gain.operation='MULTIPLY'
        gain.inputs[1].default_value=(2.22,2.48,2.62)
        gain.location=(-603,260)
        link(tex.outputs['Color'],gain.inputs[0])
        bw=n('ShaderNodeRGBToBW')
        bw.location=(-639,20)
        link(tex.outputs['Color'],bw.inputs[0])
        mask=n('ShaderNodeValToRGB')
        mask.location=(-492,39)
        mask.color_ramp.elements[0].position=.102
        mask.color_ramp.elements[1].position=.22
        mask.color_ramp.interpolation='EASE'
        link(bw.outputs[0],mask.inputs[0])
        mix=n('ShaderNodeMixRGB')
        mix.location=(-150,204)
        link(mask.outputs[0],mix.inputs[0])
        link(gain.outputs[0],mix.inputs[1])
        mix.inputs[2].default_value=(.835,.788,.712,1)
        link(mix.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
    vertices,faces,uvs=[],[],[]
    cols,rows=24,60
    for j in range(rows+1):
        v=j/rows
        for i in range(cols+1):
            u=i/cols
            # Camera faces -Y. Texture coordinates go left to right along -X.
            vertices.append((center+width*(.5-u),front,z+v*h))
            # Position of the centre seam and right rail in the two ends of
            # the source photograph, interpolated down the length of the door.
            t=max(.107,min(.930,1.-v))
            sx=75+23*t
            rx=157+18*t
            if .403 <= t <= .631:
                # Only the face of this motif survives in the left edge of
                # the source. Place it at the outer jamb at its original scale.
                fx=(44+22*t+u*(rx-sx)) if side==0 else (102+u*(rx-102))
                if side==0 and u>=.42:
                    fx=102+34*(u-.42)
            elif side==0:
                fx=max(47.0+22*t,sx-(1-u)*(rx-sx))
            else:
                fx=sx+1+u*(rx-sx-2)
            fy=230+598*t+(fx-(40+22*t))/114*(7-30*t)
            uvs.append((fx/294,1-fy/859))
            if i<cols and j<rows:
                p=j*(cols+1)+i
                faces.append((p,p+1,p+cols+2,p+cols+1))
    obj=mesh('G044 · 贴饰'+('左扇' if side==0 else '右扇'),vertices,faces,mat,False,False)
    uv=obj.data.uv_layers.new(name='原片透视校正')
    for i,loop in enumerate(obj.data.loops):
        uv.data[i].uv=uvs[loop.vertex_index]


def _door(m):
    x,y=DOOR_X,DOOR_Y
    p='G044 · '
    black=_finish('图案门 · 深色门套','211d22',.147,.44,shine=.28)
    leaf=_finish('图案门 · 浅饰面','ede3cf',.36)
    _box(p+'门缝背衬',(x,y+.004,1.150),(1.076,.007,2.294),m.shadow)
    for side,s in enumerate((1,-1)):
        _box(p+'侧框',(x+s*.500,y+.038,1.15),(.08,.076,2.30),black,.002)
        _box(p+'内边金属条',(x+s*.453,y+.027,1.018),(.014,.044,2.036),m.satin,.001)
        _box(p+'门板',(x+s*.2235,y+.016,1.026),(.443,.018,2.012),leaf,.0016)
        _printed_panel(x+s*.2235,.441,y+.0256,.021,2.010,side)
    _box(p+'上楣',(x,y+.036,2.174),(.920,.071,.252),black,.0027)
    _box(p+'轨道',(x,y+.029,2.041),(.922,.056,.017),m.satin,.001)
    _box(p+'地坎',(x,y+.042,.008),(1.015,.084,.016),m.satin,.002)
    _box(p+'呼梯面板边框',(2.99,y+.006,1.104),(.062,.012,.188),m.silver,.002)
    _box(p+'呼梯面板',(2.99,y+.013,1.104),(.055,.004,.179),m.black,.0019)
    for z in (1.053,1.094):
        _rod(p+'按键',(2.99,y+.016,z),.012,.003,m.satin,'Y',28)
        _rod(p+'触点',(2.99,y+.0179,z),.010,.001,m.shadow,'Y',28)
    _blocks(p+'楼层指示',(2.99,y+.016,1.148),
            [((0,0,0),(.003,.002,.017),m.led),
             ((0,0,.017),(.005,.002,.003),m.led)],.0004)


def build():
    """Append the kitchen detailing to the current assembly collection."""
    before=set(bpy.context.scene.objects)
    m=_palette()
    _worktop(m)
    _blinds_and_switches(m)
    _coffee_station(m)
    _door(m)
    _pot(m)
    bpy.context.view_layer.update()
    return [ob for ob in bpy.context.scene.objects if ob not in before]
