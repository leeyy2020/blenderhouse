"""Window-end home gym, looked at along -Y from the dining room.

Metric dimensions are perspective estimates. The left wall is a real reflector;
all secondary views of the equipment come from that one surface.
"""
from math import sin, cos, pi, radians
from random import Random

import bpy
from mathutils import Matrix, Vector as V

import assemble as a
from dining import mat, mesh, bevel
from botanical import _Asset, _tube, _lathe, _blade, _bezier

X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
TAU=2*pi


def _box(name,p,size,m,r=.0015,rotation=None):
    x,y,z = [n*.5 for n in size]
    v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
         (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(name,v,f,m,False,False)
    o.location=p
    if rotation is not None:
        o.rotation_euler=rotation
    if r:
        bevel(o,min(r,min(size)*.485),4)
    return o


def _beam(name,u,v,w,d,m,r=.002):
    u,v=V(u),V(v)
    return _box(name,(u+v)*.5,(w,d,(v-u).length),m,r,(v-u).to_track_quat('Z','Y').to_euler())


def _shaft(g,p,axis,length,r,edge=.00065,n=24):
    edge=min(edge,.39*r,.3*length)
    h=length*.5
    _lathe(g,[(0.,-h),(r-edge,-h),(r,-h+edge),(r,h-edge),(r-edge,h),(0.,h)],n,V(p),axis)


def _arc(g, pts, r, radius=.032, n=12):
    pts=list(map(V,pts))
    path=[pts[0]]
    for u,p,q in zip(pts,pts[1:],pts[2:]):
        h=min(radius,(p-u).length*.44,(q-p).length*.44)
        a0=p+(u-p).normalized()*h
        b=p+(q-p).normalized()*h
        path.extend(_bezier(a0,a0.lerp(p,.64),b.lerp(p,.64),b,9))
    path.append(pts[-1])
    _tube(g,path,r,n=n)


def _pad(name,org,outline,depth,rot,m,edge,detail,rad=.012):
    """The outline includes the actual notch on the preacher-curl pad."""
    R=Matrix.Rotation(rot,3,'X')
    pts=[]
    for j,p in enumerate(outline):
        u,v,w=map(V,(outline[j-1],p,outline[(j+1)%len(outline)]))
        r=min(rad,(v-u).length*.45,(w-v).length*.45)
        c=v+(u-v).normalized()*r
        d=v+(w-v).normalized()*r
        pts.extend(_bezier(c,c.lerp(v,.63),d.lerp(v,.63),d,7))
    p=V(org)
    rr=min(.013,depth*.27)
    g=detail.part(name,m)
    prev=[]
    for dz,contract in [(-.5*depth,.910),(-.5*depth,.94),(-.5*depth+.24*rr,.967),(-.5*depth+rr,1.0),
                        (.5*depth-rr,1.0),(.5*depth-.29*rr,.973),(.5*depth,.95),(.5*depth,.91)]:
        ring=[g.vertex(p+R@V((q.x*contract,q.y*contract,dz))) for q in pts]
        if prev:
            g.bridge(prev,ring)
        else:
            g.face(*ring[::-1])
        prev=ring
    g.face(*prev)
    seam=[p+R@V((q.x,q.y,.5*depth-min(.011,depth*.4))) for q in pts]
    _tube(detail.part('软垫 · 滚边',edge),seam+[seam[0]],.00154,n=7)


def _strap(meshpart,points,thickness=.0027):
    path=list(map(V,points))
    q=path[0]
    path.append(q)
    _tube(meshpart,path,thickness,n=7)


def _treadmill(m):
    x=.82
    f=-5.605
    tail=-3.945
    c=(f+tail)*.5
    pitch=tail-f
    b=_Asset('G010')
    green=b.mat('银绿阳极铝','768581',.315,.71)
    sea=b.mat('踏板防滑条','506462',.44,.44)
    panel=b.mat('熄屏玻璃','312e30',.124,.14,coat=.57)
    stripe=b.mat('末端黄色标记','d7ac52',.49)
    belt=mat('G010 · 跑带颗粒','262426',.77,grain=1750.)
    side=b.part('跑带 · 前后滚轮',m.rubber)
    # Roller caps and an exposed, continuous textured belt loop.
    for yy in (f+.155,tail-.034):
        _shaft(side,(x,yy,.078),X,.574,.033,.0015,30)
    _box('G010 · 底梁',(x,c,.053),(.637,pitch-.035,.052),m.dark,.012)
    _box('G010 · 跑带',(x,c+.060,.090),(.514,pitch-.136,.047),belt,.018)
    _box('G010 · 前端电机罩',(x,f+.066,.090),(.673,.207,.082),sea,.026)
    _box('G010 · 舱盖分缝',(x,f+.084,.131),(.587,.002,.0014),m.rubber,0)
    for j in range(11):
        _box('G010 · 电机散热槽',(x-.18+j*.036,f+.012,.131),(.022,.004,.0018),m.black,.0004)
    g=b.part('尾盖 · 调平轮',m.rubber)
    for sign in (-1,1):
        xx=x+sign*.309
        for yy in (f+.067,tail-.077,c):
            _shaft(g,(xx,yy,.018),Z,.036,.022,.002)
        _box('G010 · 边沿铝框',(xx,c,.08),(.096,pitch,.071),green,.019)
        _box('G010 · 侧踏板',(xx,c+.012,.115),(.089,pitch-.072,.011),sea,.004)
        for j in range(6):
            _box('G010 · 防滑沟纹',(xx+(j-2.5)*.0108,c+.009,.1207),(.002,pitch-.15,.0015),green,.0005)
        _box('G010 · 踏板中缝',(xx,c+.044,.1209),(.087,.0026,.0015),m.rubber,0)
        _box('G010 · 尾端包覆罩',(xx,tail-.024,.077),(.10,.071,.077),green,.017)
        _box('G010 · 止步警示片',(xx,tail-.041,.121),(.056,.022,.0029),stripe,.001)
        for j in range(3):
            _box('G010 · 警示刻度',(xx+(j-1)*.014,tail-.041,.1228),(.0018,.013,.0011),m.black,.00025)
        _shaft(b.part('跑带 · 张紧座',m.rubber),(xx,tail+.010,.079),Y,.015,.0155)
        _shaft(b.part('跑带 · 张紧螺栓',m.silver),(xx,tail+.018,.079),Y,.007,.009,.0004,6)
        _shaft(b.part('立柱 · 铰链',m.bright),(xx,f+.153,.134),X,.099,.035,.003)
        _shaft(b.part('立柱 · 轴帽',m.dark),(xx+sign*.052,f+.153,.134),X,.010,.026,.0007)
        _shaft(b.part('立柱 · 轴芯',m.silver),(xx+sign*.057,f+.153,.134),X,.006,.009,.0006,6)
    # Folded steel uprights with generous corner radii and short rear-facing grips.
    p=f+.135
    left=x+.347
    right=x-.347
    path=[(x+.322,p+.02,.113),(left,p,.180),(left,p-.018,1.035),
          (right,p-.018,1.035),(right,p,.180),(x-.322,p+.02,.113)]
    _arc(b.part('立柱 · 连续扶手',green),path,.0205,.079,20)
    for sign in (-1,1):
        xx=x+sign*.347
        coords=[(xx,p-.022,.966),(xx,p-.014,1.006),(xx,p+.051,1.010),(xx,p+.335,.948)]
        _arc(b.part('扶手 · 侧握杆',green),coords,.0205,.026,18)
        _tube(b.part('扶手 · 橡胶握把',m.rubber),[V(coords[2]).lerp(V(coords[3]),.61),V(coords[3])],.0217,n=18)
        _shaft(b.part('扶手 · 调节钮',m.black),(xx,p+.338,.948),Y,.009,.019)
        _shaft(b.part('扶手 · 关节',m.bright),(xx,p-.017,.988),X,.045,.023,.0007,24)
        _shaft(b.part('扶手 · 内侧控制',m.orange),(xx-.022*sign,p+.079,.995),X,.007,.0075)
    _box('G010 · 控制终端底座',(x,p-.031,1.057),(.052,.026,.064),green,.005)
    _box('G010 · 控制终端',(x,p-.012,1.108),(.180,.029,.110),m.dark,.010,(-.203,0,0))
    _box('G010 · 液晶玻璃',(x,p+.0035,1.110),(.165,.005,.094),panel,.0018,(-.203,0,0))
    _shaft(b.part('扶手 · 磁吸安全锁',m.orange),(x,p-.017,1.008),Z,.022,.015)
    _arc(b.part('安全锁 · 软绳',m.rubber),[(x,p-.017,1.),(x+.017,p+.002,.949),
        (x+.031,p+.032,.788),(x-.024,p+.034,.77),(x-.025,p+.032,.815),(x+.009,p+.02,.971)],.0038,.026,7)
    _box('G010 · 衣夹',(x+.014,p+.017,.960),(.014,.012,.047),m.rubber,.004,(.07,-.38,.086))
    b.finish()


class _Finish:
    def __init__(self):
        self.dark=mat('器械 · 喷砂碳灰钢','3b4048',.352,.62)
        self.bright=mat('器械 · 铸铁灰','646972',.319,.55)
        self.black=mat('器械 · 黑色钢架','181a20',.313,.48)
        self.rubber=mat('器械 · 握把橡胶','19181a',.68,grain=610)
        self.soft=mat('器械 · 黑色皮革','25242a',.49,grain=995)
        self.coal=mat('器械 · 腿托皮革','40383a',.445,grain=1100)
        self.edge=mat('器械 · 软垫滚边','1b191b',.55)
        self.silver=mat('器械 · 镀铬钢','c9ced2',.235,.86)
        self.orange=mat('器械 · 安全橙','df6623',.4,.096)


def _rect(u,v):
    return [(-u,-v),(u,-v),(u,v),(-u,v)]


def _multi_gym(m):
    x=-.54
    b=_Asset('G011')
    cable=b.mat('钢丝 · 包覆','292731',.38,.31)
    ivory=b.mat('说明牌 · 暖白','dfddd3',.73)
    label=b.mat('说明牌 · 石墨','4c5458',.54)
    coated=b.mat('配重罩 · 银灰','77797b',.367,.59)
    pulley=b.part('传动 · 滑轮',m.black)
    screw=b.part('配件 · 轴销',m.silver)
    pads=b.part('导轨 · 阻尼器',m.rubber)
    spool=b.part('传动 · 轮轴',m.silver)
    def wheel(p,r=.064):
        _shaft(pulley,p,X,.034,r,.003,32)
        for j in (-1,1):
            _shaft(pulley,V(p)+j*.018*X,X,.004,r+.004,.0008,32)
            _shaft(spool,V(p)+j*.022*X,X,.006,r*.51,.0012,24)
            _shaft(screw,V(p)+j*.031*X,X,.018,.012,.0006,6)
    def bolt(p,axis=Y):
        _shaft(screw,p,axis,.008,.010,.00035,6)
    # Tall anchored backbone and transverse base runners.
    _box('G011 · 机座主梁',(x,-4.632,.055),(.091,1.915,.081),m.dark,.013)
    _box('G011 · 靠背立柱',(x,-5.089,.891),(.098,.101,1.64),m.bright,.009)
    _beam('G011 · 下斜撑',(x,-5.04,.38),(x,-4.612,.079),.062,.062,m.dark,.008)
    for yy,w in [(-5.597,.91),(-4.08,.449)]:
        _box('G011 · 横向底梁',(x,yy,.043),(w,.118,.068),m.dark,.014)
        for sign in (-1,1):
            xx=x+sign*(w/2-.023)
            _box('G011 · 机脚橡胶包角',(xx,yy,.041),(.047,.126,.082),m.rubber,.014)
            bolt((xx-.054*sign,yy+.061,.043))
    _box('G011 · 前端封脚',(x,-3.672,.055),(.094,.016,.083),m.bright,.007)
    _pad('前端防滑踏板',(x,-3.685,.005),_rect(.210,.066),.010,0.,m.rubber,m.black,b,.062)
    for k in range(-5,6):
        _box('G011 · 踏板压纹',(x+.031*k,-3.685,.012),(.004,.066,.002),m.dark,.0006,(0,0,.46))
    for sign in (-1,1):
        _box('G011 · 主梁侧板',(x+sign*.051,-5.047,.161),(.012,.293,.162),m.bright,.004)
        for yy in (-5.154,-5.042,-4.931):
            for zz in (.105,.22):
                bolt((x+sign*.057,yy,zz),X)
    # Weight stack, shrouds, index pin, guide rods and top retaining frame.
    _box('G011 · 塔架后板',(x,-5.728,.935),(.577,.018,1.692),m.bright,.008)
    for sign in (-1,1):
        xx=x+.286*sign
        _box('G011 · 塔架护罩',(xx,-5.581,.935),(.028,.278,1.692),coated,.010)
        _box('G011 · 护罩折边',(xx-.027*sign,-5.444,.935),(.079,.021,1.692),coated,.009)
        _box('G011 · 配重导槽',(x+sign*.241,-5.586,.919),(.029,.084,1.675),m.dark,.006)
        _shaft(spool,(x+sign*.139,-5.565,.917),Z,1.618,.012,.0008,18)
        _shaft(pads,(x+sign*.139,-5.565,.127),Z,.084,.028,.0018,18)
        for z in (.15,.92,1.735):
            bolt((xx+.013*sign,-5.466,z),X)
    _box('G011 · 顶部封梁',(x,-5.585,1.756),(.598,.264,.049),m.dark,.008)
    _box('G011 · 上保护网板',(x,-5.453,1.289),(.491,.023,.91),coated,.007)
    for k in range(15):
        z=.166+k*.0418
        _box(f'G011 · 配重 {k+1:02}',(x,-5.553,z),(.414,.181,.039),m.black,.005)
        _shaft(pads,(x+.128,-5.461,z),Y,.006,.010,.0008,14)
        _box('G011 · 档位线',(x+.171,-5.461,z),(.027,.004,.005),m.bright,.001)
    _shaft(spool,(x,-5.566,1.23),Z,.93,.012)
    _shaft(b.part('配重 · 快拔销',m.orange),(x+.128,-5.433,.626),Y,.054,.018,.003)
    _arc(b.part('配重 · 插销绳',cable),[(x+.128,-5.415,.627),(x+.118,-5.39,.287),
            (x+.2,-5.39,.238),(x+.198,-5.408,.741)],.0018,.046,6)
    # The exercise guide is physical pictographic relief on the shroud. No lettering.
    _box('G011 · 训练图示',(x-.168,-5.438,1.391),(.132,.003,.416),ivory,.001)
    _box('G011 · 安全标示',(x+.166,-5.438,1.4),(.067,.003,.375),ivory,.001)
    for yy,dz in [(1.563,.027),(1.438,.014),(1.316,.015)]:
        _box('G011 · 警戒色块',(x+.166,-5.435,yy),(.065,.002,dz),m.orange,.0005)
    icons=b.part('图示 · 训练动作',label)
    for i in range(6):
        for j in range(2):
            u=x-.201+j*.063
            z=1.225+i*.061
            _shaft(icons,(u,-5.435,z+.021),Y,.002,.005,.0002,10)
            _tube(icons,[(u,-5.435,z+.015),(u-.007,-5.435,z-.009),(u+.014,-5.435,z-.012),
                     (u+.015,-5.435,z-.024)],.00185,n=5)
            _tube(icons,[(u,-5.435,z+.010),(u+.013,-5.435,z+.017*sin(i)),
                         (u+.021,-5.435,z+.02*cos(i+j))],.0015,n=5)
        for j in (0,1,2):
            _tube(icons,[(x+.140,-5.435,z+j*.007),(x+.19,-5.435,z+j*.007)],.0013,n=4)
    # The two pulleys connect a suspended overhead bar to the selector fork.
    _beam('G011 · 顶部斜梁',(x,-5.624,1.767),(x,-5.323,2.056),.086,.079,m.dark,.012)
    _box('G011 · 顶部悬梁',(x,-4.989,2.064),(.078,.786,.071),m.dark,.012)
    _box('G011 · 顶部护套',(x,-4.594,2.063),(.091,.102,.081),m.black,.022)
    for sign in (-1,1):
        _beam('G011 · 肩部拉杆支座',(x+sign*.081,-4.995,1.66),(x+sign*.081,-4.926,2.078),.034,.04,m.bright,.005)
        _box('G011 · 顶部耳板',(x+sign*.047,-4.971,1.991),(.032,.061,.098),m.dark,.004)
        bolt((x+sign*.10,-4.935,2.032),X)
    wheel((x,-4.646,2.028),.058)
    wheel((x,-5.566,1.826),.052)
    wheel((x,-4.954,1.809),.061)
    wheel((x,-4.933,1.563),.049)
    wheel((x,-4.422,.161),.053)
    _arc(b.part('钢索 · 高位',cable),[(x,-5.620,1.529),(x,-5.620,1.856),(x,-5.568,1.885),
                  (x,-5.282,2.09),(x,-4.625,2.09),(x,-4.584,2.06),(x,-4.584,1.966)],.0038,.017,9)
    _arc(b.part('钢索 · 前拉',cable),[(x,-4.743,.083),(x,-4.356,.083),(x,-3.756,.108)],.0032,n=8)
    for sign in (-1,1):
        xx=x+.049*sign
        _arc(b.part('钢索 · 飞鸟',cable),[(xx,-5.43,.79),(xx,-5.432,1.645),
            (xx,-4.99,1.861),(xx,-4.889,1.838),(xx,-4.902,1.572),(xx+sign*.072,-4.883,1.649)],.0033,.040,8)
    for k in range(3):
        cx=x+.001
        z=2.004-.021*k
        _strap(b.part('挂链',m.silver),[V((cx,-4.585,z))+Z*(.015*cos(t*TAU/18))+
                   (.008*sin(t*TAU/18))*(X if k%2 else Y) for t in range(18)],.00245)
    _arc(b.part('高拉杆',m.black),[(x-.588,-4.573,1.82),(x-.373,-4.573,1.956),
             (x+.373,-4.573,1.956),(x+.588,-4.573,1.82)],.016,.033,18)
    _shaft(b.part('高拉杆 · 接头',m.bright),(x,-4.575,1.959),X,.072,.023)
    for sign in (-1,1):
        _tube(b.part('高拉杆 · 防滑外套',m.rubber),[(x+sign*.408,-4.573,1.933),(x+sign*.589,-4.573,1.817)],.0178,n=18)
    # Dual butterfly arms, rounded bends and axial foam supports.
    _shaft(b.part('夹胸 · 铰链轴',m.bright),(x,-4.998,1.70),X,.402,.024,.0025)
    _box('G011 · 横梁接头',(x,-4.976,1.676),(.197,.083,.083),m.bright,.01)
    for sign in (-1,1):
        arm=[(x+.064*sign,-4.988,1.654),(x+.286*sign,-4.948,1.654),
             (x+.366*sign,-4.855,1.591),(x+.430*sign,-4.714,1.295),(x+.430*sign,-4.672,1.00)]
        _arc(b.part('夹胸 · 弯管臂',m.bright),arm,.023,.091,20)
        _shaft(b.part('夹胸 · 前臂垫',m.soft),(x+.430*sign,-4.691,1.184),(0,-.04,.295),.274,.054,.011)
        _shaft(b.part('夹胸 · 手柄',m.rubber),(x+.366*sign,-4.672,1.049),X,.151,.015,.003)
        _shaft(spool,(x+.137*sign,-4.972,1.701),Z,.080,.018,.003)
        bolt((x+.137*sign,-4.972,1.75),Z)
    # Two cushioned panels and a separate inclined preacher pad with a centre notch.
    _pad('靠背软垫',(x,-4.985,1.019),_rect(.137,.219),.105,radians(-86),m.soft,m.edge,b,.036)
    _pad('头枕',(x,-5.007,1.360),_rect(.124,.104),.105,radians(-86),m.soft,m.edge,b,.033)
    _beam('G011 · 座下支架',(x,-5.016,.506),(x,-4.48,.506),.073,.074,m.bright,.008)
    _pad('坐垫',(x,-4.765,.579),_rect(.158,.197),.085,0,m.soft,m.edge,b,.048)
    _beam('G011 · 曲臂垫支撑',(x,-4.480,.398),(x,-4.437,.798),.062,.065,m.bright,.009)
    _pad('前置托臂垫',(x,-4.410,.828),
         [(-.252,-.151),(.252,-.151),(.252,.151),(.053,.151),(.046,.098),
          (-.046,.098),(-.053,.151),(-.252,.151)],.067,radians(-36),m.coal,m.edge,b,.051)
    # Adjustable leg extension linkage. Distinct upholstery and stepped foam end caps.
    _beam('G011 · 腿屈伸连杆',(x,-4.244,.123),(x,-4.286,.646),.079,.069,m.bright,.009)
    _beam('G011 · 前稳定柱',(x,-4.315,.063),(x,-4.481,.488),.063,.054,m.dark,.008)
    _shaft(spool,(x,-4.286,.637),X,.138,.031,.0014)
    for idx,(y,z) in enumerate([(-4.283,.557),(-4.245,.272)]):
        _shaft(spool,(x,y,z),X,.53,.022,.0012)
        for sign in (-1,1):
            xx=x+sign*.166
            _shaft(b.part('腿托 · 软包圆辊',m.soft if not idx else m.coal),(xx,y,z),X,.209,.061,.009,28)
            _shaft(b.part('腿托 · 端盖',m.rubber),(x+sign*.273,y,z),X,.011,.057,.002)
            _shaft(spool,(x+.055*sign,y,z),X,.013,.035,.002)
    _shaft(spool,(x,-4.194,.149),Y,.04,.019)
    _tube(b.part('拉索 · 末端短杠',m.dark),[(x-.196,-3.761,.109),(x+.196,-3.761,.109)],.014,n=16)
    for i in range(5):
        p=V((x,-3.789-i*.017,.110+i*.004))
        _strap(b.part('挂链',m.silver),[p+.014*cos(t*TAU/16)*Y+.008*sin(t*TAU/16)*
                (X if i%2 else Z) for t in range(16)],.0021)
    b.finish()


def _sheer(name,color,transparency,shadow,rough=.81,metal=0.):
    """Layered daylight curtains with a thin, coloured transmission term."""
    m=mat(name,color,rough,metal)
    t=m.node_tree
    p=t.nodes.get('Principled BSDF')
    path=t.nodes.new('ShaderNodeLightPath')
    amount=t.nodes.new('ShaderNodeMapRange')
    amount.inputs['To Min'].default_value=transparency
    amount.inputs['To Max'].default_value=shadow
    t.links.new(path.outputs['Is Shadow Ray'],amount.inputs['Value'])
    tr=t.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs[0].default_value=(.997,.999,1.,1)
    mix=t.nodes.new('ShaderNodeMixShader')
    t.links.new(amount.outputs[0],mix.inputs[0])
    t.links.new(p.outputs[0],mix.inputs[1])
    t.links.new(tr.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
    return m


def _curtain(x,sign,name,y,w,z0,z1,amp,count,material):
    v=[];f=[]
    cols=18*count
    rows=14
    for i in range(rows+1):
        u=i/rows
        for j in range(cols+1):
            t=j/cols
            th=TAU*(count*t+.05*sin(5*t+u)+.054*sin(10*t)-.033*sin(15*t+2*u))
            xx=x+sign*w*t*(1+.104*(1-u))
            yy=y+amp*(cos(th)+.23*sin(2*th)+.07*sin(3*th)+.075*sin(8*t+3*u))
            zz=z0+(z1-z0)*u+.006*(1-u)**5*sin(th+.4)
            idx=len(v)
            v.append((xx,yy,zz))
            if i and j:
                f.append((idx-cols-2,idx-cols-1,idx,idx-1))
    return mesh(name,v,f,material,False,True)


def _leaves():
    """Plants behind the exterior mesh catch a little daylight through the fabric."""
    rng=Random(132)
    b=_Asset('G012')
    bark=b.mat('窗外枝干','53513a',.78)
    palette=[b.mat('日照叶片 '+str(i+1),c,.52,emit=.13,coat=.14) for i,c in enumerate(
        ['35602b','77aa46','618540','456b35','a1bc58'])]
    for tree,x in enumerate([-1.15,1.06]):
        sway=-1 if x>0 else 1
        base=V((x,-7.18,-.35))
        for j in range(6):
            tip=V((x+sway*rng.uniform(-.61,1.27),rng.uniform(-7.44,-6.96),rng.uniform(1.69,3.27)))
            arch=_bezier(base+Z*rng.random()*.7,base+Z*1.04,tip-.6*Z,tip,13)
            _tube(b.part('窗外 · 枝干',bark),arch,.012,.0021,n=6)
            for k in range(4,14):
                angle=k*2.4+j*1.613
                d=V((.42*cos(angle),.21*sin(angle),rng.uniform(-.18,.22)))
                twig=_bezier(arch[k],arch[k]+d*.45+Z*.08,arch[k]+d*.8+Z*.07,arch[k]+d,9)
                _tube(b.part('窗外 · 枝干',bark),twig,.0028,.00082,n=5)
                for i,p in enumerate(twig[2:]):
                    length=rng.uniform(.065,.18)
                    aa=angle+i*2.3
                    q=p+length*V((cos(aa),sin(aa),rng.uniform(-.98,.47)))
                    _blade(b.part('窗外 · 小叶树冠',rng.choice(palette)),p,q,.23*length,
                           (.004,.002,.025),(.25,.64,1),roll=.49,rows=6,cols=4)
    b.finish()


def _room(m):
    wall=a.ivory
    frame=mat('G012 · 细框铝窗','26282a',.30,.455)
    mirror=mat('G009 · 超白银镜','f2f4f1',.006,1.)
    wool=mat('G012 · 米色遮光布','e5ddd0',.84,grain=820)
    thin=_sheer('G012 · 白纱帘','f8f7ef',.67,.86)
    roll=_sheer('G012 · 水平帘带','edf0ec',.46,.79)
    glaze=_sheer('G012 · 窗玻璃','d0eff4',.958,1.,.035,.81)
    # Long mirror backed by one opaque wall. Three vertical panes end at a white pilaster.
    _box('G009 · 镜墙基层',(1.602,-4.385,1.34),(.112,3.93,2.68),wall)
    borders=[-5.936,-4.757,-3.584,-2.42]
    for i,(lo,hi) in enumerate(zip(borders,borders[1:])):
        _box('G009 · 银镜 %02d'%(i+1),(1.543,(lo+hi)/2,1.350),(.006,hi-lo-.0016,2.655),mirror,.0006)
        if i:
            _box('G009 · 拼缝',(1.542,lo,1.350),(.001,.00155,2.655),frame,.0001)
    _box('G009 · 下口压条',(1.531,-4.179,.015),(.027,3.518,.03),frame,.001)
    _box('G009 · 顶边压条',(1.540,-4.179,2.675),(.006,3.518,.009),frame,.001)
    _box('G009 · 靠窗收口柱',(1.3975,-6.143,1.34),(.285,.414,2.68),wall,.003)
    _box('G009 · 柱脚阴缝',(1.3975,-5.936,.017),(.286,.014,.034),frame)
    _box('G013 · 右墙',(-1.36,-4.385,1.34),(.12,3.93,2.68),wall,.001)
    _box('G013 · 暗色踢脚',(-1.297,-4.385,.017),(.012,3.93,.034),frame)
    _box('G013 · 窗侧柱',(-1.154,-6.148,1.34),(.292,.404,2.68),wall,.005)
    _box('G013 · 柱脚阴缝',(-1.154,-5.944,.017),(.298,.015,.034),frame)
    door=mat('G013 · 炭黑竖纹板','262830',.38,grain=180)
    _box('G013 · 内门暗缝',(-1.296,-3.07,1.103),(.008,.882,2.206),m.black,.002)
    _box('G013 · 玄关侧门扇',(-1.289,-3.07,1.087),(.019,.815,2.155),door,.002)
    for sign in (-1,1):
        _box('G013 · 金属门套',(-1.285,-3.07+sign*.424,1.103),(.038,.029,2.206),frame,.002)
    _box('G013 · 顶部门套',(-1.285,-3.07,2.194),(.038,.877,.030),frame,.002)
    _box('G013 · 竖向暗拉手',(-1.277,-2.741,.972),(.012,.019,.164),m.black,.004)
    _box('G012 · 窗台下墙',(.12,-6.418,.246),(2.84,.136,.492),wall)
    _box('G012 · 上梁',(.12,-6.418,2.605),(2.84,.136,.15),wall)
    _box('G012 · 窗槛',(.12,-6.343,.490),(2.277,.181,.021),wall,.003)
    _box('G012 · 后墙踢脚',(.12,-6.343,.017),(2.498,.016,.034),frame)
    _box('G012 · 玻璃',(.123,-6.395,1.51),(2.29,.006,2.03),glaze,0)
    for x in (-.992,-.271,1.237):
        _box('G012 · 铝合金立框',(x,-6.362,1.51),(.041,.075,2.043),frame,.0019)
    for z in (.516,2.514):
        _box('G012 · 窗横框',(.121,-6.362,z),(2.27,.074,.043),frame)
    for z in (1.029,1.774,2.22):
        _box('G012 · 开启扇横档',(-.635,-6.361,z),(.692,.073,.036),frame)
    for x in (-.941,-.324):
        _box('G012 · 窗扇边框',(x,-6.320,1.385),(.020,.022,.698),frame)
    _box('G012 · 帘盒',(.123,-6.277,2.624),(2.276,.134,.108),wall,.005)
    _curtain(-1.007,1,'G012 · 平纹白纱',-6.245,2.245,.460,2.589,.007,25,thin)
    # Independent translucent strips leave diffuse light and glimpses of the exterior.
    bands=31
    vv=[];ff=[]
    for k in range(bands):
        z=.487+k*.0672
        j=len(vv)
        vv.extend([(-1.,-6.298,z),(1.247,-6.298,z),(1.247,-6.303,z+.046),(-1.,-6.303,z+.046)])
        ff.append((j+3,j+2,j+1,j))
    mesh('G012 · 横向透光帘带',vv,ff,roll,False,False)
    _box('G012 · 卷帘底杆',(.123,-6.296,.486),(2.248,.012,.019),wall,.002)
    for x,sign in ((1.247,-1),(-.996,1)):
        _curtain(x,sign,'G012 · 窗侧垂帘',-6.107,.328,.018,2.653,.058,6,wool)
    _leaves()


def _ceiling(m):
    rim=mat('G014 · 灯圈','d6d4cf',.31,.35)
    cool=mat('G015 · 风口喷塑','cbc9c5',.51,.18)
    b=_Asset('G014')
    for x,y in [(1.052,-3.49),(-.375,-3.558),(-.375,-3.787),(.929,-5.701),(-.856,-5.701)]:
        _lathe(b.part('暗槽灯环',rim),[(0,-.004),(.034,-.004),(.036,-.0028),(.036,0),(0,0)],36,(x,y,2.679))
        _shaft(b.part('黑芯嵌灯',m.black),(x,y,2.674),Z,.0039,.032,.00055,32)
        _shaft(b.part('深杯透镜',m.dark),(x,y,2.67175),Z,.0016,.017,.0005,28)
    b.finish()
    for x,y,w in [(-.006,-4.313,1.716),(.125,-5.926,1.61)]:
        _box('G015 · 风口边框',(x,y,2.675),(w,.127,.009),a.ivory,.0015)
        _box('G015 · 格栅内腔',(x,y,2.670),(w-.025,.102,.003),m.bright,.001)
        for j in range(8):
            _box('G015 · 长叶片',(x,y+(j-3.5)*.0127,2.666),(w-.022,.009,.004),cool,.001,(-.26,0,0))


def build():
    """Append the finished gym assembly to the current scene and keep other objects unchanged."""
    before=set(bpy.context.scene.objects)
    m=_Finish()
    _room(m)
    _ceiling(m)
    _treadmill(m)
    _multi_gym(m)
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o not in before]

