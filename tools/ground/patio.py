"""Furniture and planting for villa A's terrace. Blender 5.3, Z up, front -Y.
build(key) appends one asset only. All dimensions are in metres and provisional.
Each attachment is independently selectable, with the accessory id in its name.
"""
from math import sin, cos, pi, tau, sqrt
from random import Random

import bpy
from mathutils import Vector as V
import numpy as np

Z = V((0, 0, 1))
X = V((1, 0, 0))
Y = V((0, 1, 0))
GOLD = pi * (3 - sqrt(5))


def wheel(a):
    return V((cos(a), sin(a), 0))


def rgb(h):
    def lin(x):
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(lin(i / 255) for i in bytes.fromhex(h))


def _surface_images(name, colour, kind, size=1024):
    """Tileable woven or timber surface with matching tangent-space normal."""
    rng = np.random.default_rng(173)
    y, x = np.mgrid[:size, :size].astype(np.float32) * (tau / size)
    noise = rng.standard_normal((size, size), dtype=np.float32)
    if kind == 'ash':
        # Continuous growth bands with a slow variation in fibre spacing.
        g = x * 7 + .83*np.sin(y + .5*np.cos(4*x)) + .19*np.sin(3*y-x)
        height = .23*np.sin(g*3) + .18*np.cos(18*g+np.sin(3*x)) + .23*noise
        light = 1 + .044*np.sin(g) + .067*height + .011*np.cos(3*y+8*x)
        strength = .23
    elif kind == 'throw':
        # Folded throw. A warm woven band, a grey border and a red abstract motif.
        u, v = x / tau, y / tau
        height = .45*np.cos(119*x)*np.sin(91*y) + .32*noise
        light = 1 + .11*height
        strength = .65
        rail = .5 + .23*np.sin(23*v+.6)
        motif = ((v > .37) & (v < .74)) & (
            (np.abs(u-rail)<.04) | (np.abs(v-(.65-.22*u))<.015) |
            (np.abs(np.sqrt((u-.22)**2+((v-.56)*3)**2)-.13)<.03))
        cloth = np.empty((size, size, 3), dtype=np.float32)
        cloth[:] = [223,198,158]
        cloth[(v<.17)|(v>.865)] = [151,160,156]
        cloth[(v<.06)|(v>.96)] = [189,110,91]
        cloth[motif] = [173,53,41]
        colour = cloth/255.
    else:
        u, v = (x*126+.13*np.sin(8*y)), (y*120+.16*np.cos(9*x))
        height = .29*(np.cos(u*2)+np.cos(v*2)) + .44*np.cos(u)*np.cos(v) + .14*noise
        light = 1 + .084*height + .008*np.cos(10*x)
        strength = .64
    def img(suffix, values, space):
        im = bpy.data.images.new(name+' '+suffix, width=size, height=size, alpha=False)
        im.colorspace_settings.name = space
        pixels = np.ones((size,size,4),dtype=np.float32)
        pixels[:,:,:3] = np.clip(values,0.,1.)
        im.pixels.foreach_set(pixels.ravel())
        im.update()
        im.pack()
        return im
    albedo = img('Albedo', light[:,:,None]*colour, 'sRGB')
    normal = np.stack([(np.roll(height,1,i)-np.roll(height,-1,i))*.5*strength
                      for i in (1,0)] + [np.ones_like(height)], axis=-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    return albedo, img('Normal', .5*normal+.5, 'Non-Color')


def material(name, h, rough=.55, metal=0., detail=None, colours=False, light=0.):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    col = (*rgb(h),1.)
    mat.diffuse_color, mat.roughness, mat.metallic = col, rough, metal
    nt = mat.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = col
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if light:
        bs.inputs['Emission Color'].default_value = col
        bs.inputs['Emission Strength'].default_value = light
    if colours:
        attr = nt.nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Tint'
        attr.location = (-395,310)
        nt.links.new(attr.outputs['Color'],bs.inputs['Base Color'])
    if detail:
        clr, nor = _surface_images(name, np.array(list(bytes.fromhex(h)),dtype=np.float32)/255.,detail)
        dif = nt.nodes.new('ShaderNodeTexImage')
        dif.location = (-495,455)
        dif.image = clr
        nt.links.new(dif.outputs['Color'],bs.inputs['Base Color'])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = nor
        tex.location = (-705,-25)
        tangent = nt.nodes.new('ShaderNodeNormalMap')
        tangent.location = (-365,0)
        nt.links.new(tex.outputs['Color'],tangent.inputs['Color'])
        nt.links.new(tangent.outputs['Normal'],bs.inputs['Normal'])
    return mat


def round_rect(w, d, r, n=5):
    r = min(r,.499*w,.499*d)
    if not r:
        return [(w/2,d/2),(-w/2,d/2),(-w/2,-d/2),(w/2,-d/2)]
    return [((w/2-r)*sx+r*cos((i+j/n)*pi/2), (d/2-r)*sy+r*sin((i+j/n)*pi/2))
            for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for j in range(n+1)]


def arc(a,b,c,n=8):
    a,b,c=map(V,(a,b,c))
    return [a*(1-t)**2 + b*(2*t*(1-t)) + c*t*t for t in (j/n for j in range(n+1))]


class Part:
    """Accumulate repeatable mesh strips, tubes and turned profiles in one editable part."""
    def __init__(self, name, mat, tint=False):
        self.name, self.mat = name, mat
        self.p, self.f, self.uv, self.flat = [], [], [], []
        self.tint = [] if tint else None

    def surface(self,rows,closed=False,caps=False,colour=None,uv=None):
        w, h = len(rows[0]), len(rows)
        base = len(self.p)
        for row in rows:
            self.p.extend(row)
        if self.tint is not None:
            self.tint.extend((*colour(i,j),1.) for j in range(h) for i in range(w))
        # Use a split UV seam along the first column on closed tube surfaces.
        stride = w if closed else w-1
        if uv:
            coords = [[uv(i,j) for i in range(stride+1)] for j in range(h)]
        else:
            coords = [[(i/stride,j/(h-1)) for i in range(stride+1)] for j in range(h)]
        for j in range(h-1):
            for i in range(stride):
                a = base+w*j+i
                b = base+w*j+(i+1)%w
                self.f.append((a,b,b+w,a+w))
                self.uv.extend((coords[j][i],coords[j][i+1],coords[j+1][i+1],coords[j+1][i]))
        if caps:
            for j in (0,h-1):
                ids = list(range(w))
                if not j:
                    ids.reverse()
                self.flat.append(len(self.f))
                self.f.append([base+w*j+i for i in ids])
                for i in ids:
                    self.uv.append((.5+.49*cos(i*tau/w),.5+.49*sin(i*tau/w)))
        return self

    def tube(self,points,radius,sides=12,side=None,profile=None):
        pts = [V(p) for p in points]
        if profile is None:
            profile = [(cos(i*tau/sides),sin(i*tau/sides)) for i in range(sides)]
        rings=[]
        for i,p in enumerate(pts):
            tang = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            if side is None:
                side = X if abs(tang.x)<.9 else Y
            yaxis = tang.cross(side).normalized()
            side = yaxis.cross(tang)
            r = radius[i] if isinstance(radius,(tuple,list)) else radius
            rings.append([p+side*(x*r)+yaxis*(y*r) for x,y in profile])
        return self.surface(rings,True,True)

    def lathe(self,center, profile, n=48, caps=True):
        c = V(center)
        rays = [wheel(i*tau/n) for i in range(n)]
        return self.surface([[c+r*q+Z*z for q in rays] for r,z in profile],True,caps)

    def box(self,center,dims,r=.003,bevel=None,rot=None,n=4):
        c = V(center)
        a,b,h = dims
        e = min(.48*h,.87*r,bevel if bevel is not None else r)
        rings=[]
        for z,offset in ((-h/2,e),(-h/2+.293*e,.293*e),(-h/2+e,0),
                         (h/2-e,0),(h/2-.293*e,.293*e),(h/2,e)):
            ring = [V((x,y,z)) for x,y in round_rect(a-2*offset,b-2*offset,r-offset,n)]
            rings.append([c+(rot@p if rot else p) for p in ring])
        return self.surface(rings,True,True)

    def rail(self,a,b,w,t,r,side=X):
        return self.tube((a,b),1.,side=side,profile=round_rect(w,t,r,3))

    def done(self,thickness=0):
        if not self.p:
            return None
        data=bpy.data.meshes.new(self.name)
        data.from_pydata(self.p,[],self.f)
        data.update()
        data.polygons.foreach_set('use_smooth', np.ones(len(self.f),dtype=bool))
        for i in self.flat:
            data.polygons[i].use_smooth=False
        uv = data.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',np.array(self.uv,dtype=np.float32).ravel())
        if self.tint is not None:
            tint=data.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='POINT')
            tint.data.foreach_set('color',np.array(self.tint,dtype=np.float32).ravel())
            data.color_attributes.active_color=tint
            data.color_attributes.render_color_index=0
        data.materials.append(self.mat)
        obj=bpy.data.objects.new(self.name,data)
        bpy.context.collection.objects.link(obj)
        if self.name.startswith(('G066','G067','G077')):
            obj['配件']=self.name[:4]
        if thickness:
            mod=obj.modifiers.new('织物厚度','SOLIDIFY')
            mod.thickness=thickness
            mod.offset=0.
            dg=bpy.context.evaluated_depsgraph_get()
            evaluated=obj.evaluated_get(dg)
            new=bpy.data.meshes.new_from_object(evaluated,depsgraph=dg)
            obj.modifiers.clear()
            obj.data=new
            bpy.data.meshes.remove(data)
            new.name=self.name
        return obj


def _screw(part,p,axis,size):
    p,axis=V(p),V(axis).normalized()
    return part.tube([p+axis*(size*v) for v in (-.3,0,.20,.29)],
                     [size*k for k in (.92,1.,.93,.78)],16)


def _disk(part,p,r,z,h,bevel=.001,n=80):
    b=min(bevel,h*.45)
    return part.lathe(p,[(r-b,z),(r-.29*b,z+.29*b),(r,z+b),
                         (r,z+h-b),(r-.29*b,z+h-.29*b),(r-b,z+h)],n)


def _hoop(part,center,radius,section,n=64):
    profile=[(radius+section*cos(i*tau/10),section*sin(i*tau/10)) for i in range(11)]
    return part.lathe(center,profile,n,caps=False)


def folding_chair():
    # G065. A single unfolded chair. Only the left instance needs G066.
    steel=material('G065 · 磨砂枪灰框','4a4a49',.39,.7)
    dark=material('G065 · 深色脚套','282927',.64)
    satin=material('G065 · 转轴氧化铝','ccc6b6',.27,.81)
    wood=material('G065 · 蜂蜜色木扶手','d5a263',.43,detail='ash')
    cloth=material('G065 · 原色帆布','e5d4b9',.82,detail='canvas')
    hem=material('G065 · 帆布滚边','d7c6a8',.77)
    thread=material('G065 · 明线','b8a68b',.8)
    pins=Part('G065 · 铰接圆帽',satin)
    ferrules=Part('G065 · 紧固衬套',dark)
    width=.26
    for fore in (True,False):
        # Bent U-sled. The bends lie in the plane of the slanted legs.
        low,high = ((-.303,-.112) if fore else (.306,.093))
        u=V((0,high-low,.541-.016)).normalized()
        l=V((-.296,low,.016))
        r=V(( .296,low,.016))
        pts=[(-.296,high,.541),*arc(l+u*.064,l,l+X*.063),*arc(r-X*.063,r,r+u*.064),(.296,high,.541)]
        name='前框' if fore else '后框'
        Part('G065 · 折叠'+name,steel).tube(pts,1.,side=X,profile=round_rect(.026,.024,.005,4)).done()
        for s in (-1,1):
            ferrules.box((s*.201,low,.009),(.059,.028,.018),.004)
            for z in (.54,.384 if fore else .352):
                y=low+(high-low)*(z-.016)/(.541-.016)
                center=V((s*.309,y,z))
                ferrules.tube([center-X*s*.001,center+X*s*.003],.012,24)
                _screw(pins,center+X*s*.004,s*X,.008)
    for s in (-1,1):
        side='左' if s<0 else '右'
        Part('G065 · '+side+'扶杆',steel).box((s*.296,-.016,.539),(.027,.361,.031),.011,.004).done()
        arm=Part('G065 · '+side+'榉木扶手',wood)
        arm.box((s*.296,-.028,.567),(.060,.424,.026),.021,.005,n=8)
        arm.uv=[((arm.p[k].x-s*.296)/.061+.5, (arm.p[k].y+.028)/.425+.5+.2*(arm.p[k].z-.567))
                for f in arm.f for k in f]
        arm.done()
        edge=Part('G065 · '+side+'侧座管',steel)
        edge.box((s*.267,-.013,.365),(.024,.451,.024),.007,.004)
        edge.done()
    # Side pins and the exposed curved upper carrying bar.
    back=Part('G065 · 靠背弯框',steel)
    for s in (-1,1):
        back.rail((s*.259,.156,.348),(s*.259,.32,.806),.022,.021,.004)
        ferrules.box((s*.259,.318,.798),(.028,.033,.036),.008)
        _screw(pins,(s*.274,.318,.798),X*s,.0075)
    def arch(x):
        return .798+.029*cos(x/.26*pi/2)**2
    back.tube([(x,.318,arch(x)) for x in np.linspace(-.261,.261,49)],.009,16,Y)
    back.done()
    rails=Part('G065 · 前后座横梁',steel)
    for y,z in ((-.202,.377),(.178,.346)):
        rails.rail((-.287,y,z),(.287,y,z),.023,.026,.006,Y)
    rails.done()
    wings=Part('G065 · 座管端部连接片',steel)
    for s in (-1,1):
        for y,z in ((-.202,.377),(.178,.346)):
            wings.box((s*.273,y,z),(.023,.092,.035),.009,.006)
            _screw(pins,(s*.286,y,z),X*s,.0085)
    wings.done()
    pins.done()
    ferrules.done()
    seams=Part('G065 · 帆布锁边',hem)
    stitches=Part('G065 · 双排缝线',thread)

    def seat_pt(u,t):
        x=(u*2-1)*width
        w=sin(pi*u)
        z=.392-.031*t-.019*w*sin(pi*t)
        z+=.0014*sin(34*u+22*t)*w**4*sin(pi*t)**2
        return V((x,-.203+.38*t,z))

    def back_pt(u,t):
        x=(u*2-1)*(.270+.001*sin(pi*t))
        z=.397+.365*t-.006*sin(pi*u)
        y=.153+.131*t+(.021*sin(pi*t)+.004)*sin(pi*u)
        y+=.0013*cos(u*35+t*7)*sin(t*pi)
        return V((x,y,z))

    for is_back,fn in ((False,seat_pt),(True,back_pt)):
        name='靠背' if is_back else '座面'
        surf=Part('G065 · 帆布'+name,cloth)
        surf.surface([[fn(i/52,j/40) for i in range(53)] for j in range(41)],uv=lambda i,j:(i/20,j/21))
        surf.done(.003)
        for side in (0,1):
            for vertical in (False,True):
                def point(q,offset):
                    fixed=(1-offset) if side else offset
                    return fn(fixed,q) if vertical else fn(q,fixed)
                normal=V((0,-.95,.32)) if is_back else Z
                seams.tube([point(k/48,0) for k in range(49)],.0023,8)
                for gap in (.026,.033):
                    stitches.tube([point(k/48,gap)+normal*.00152 for k in range(49)],.00048,6)
        # Stitched fabric returns wrapping the cross bars.
        for s in (0,1):
            def wrap(u,t):
                v=fn(s,u) if is_back else fn(u,s)
                sign=2*s-1
                h=pi*t
                if is_back:
                    return v+V((sign*.011*sin(h),.014*(1-cos(h)),-.005*(1-cos(h))))
                return v+V((0,sign*.0145*sin(h),-.0145*(1-cos(h))))
            Part('G065 · '+name+'管套 '+str(s+1),cloth).surface(
                [[wrap(i/40,j/13) for i in range(41)] for j in range(14)],
                uv=lambda i,j:(i/17,j/95)).done(.002)
    seams.done()
    stitches.done()

    # A folded throw has its own continuous mesh, including the tufted lower hem.
    cover=material('G066 · 流苏织毯','dbb98d',.84,detail='throw')
    fringe=material('G066 · 流苏线股','be7e6d',.91)
    blanket=Part('G066 · 配件 · 椅背流苏搭毯（可隐藏）',cover)
    def drape(u,v):
        x0=(u-.5)*.371-.026
        top=arch(x0)+.024
        fold=.009*sin(18*u+v)+.004*cos(43*u-v*6)
        if v<.708:
            t=v/.708
            z=.090+.013*cos(5*u)+t*(top-.125-.013*cos(5*u))
            y=.434-.080*t+fold+.009*sin(t*8+u*3)
        elif v<.81:
            ang=(v-.708)/.102*pi
            z=top-.035+.035*sin(ang)
            y=.319+.035*cos(ang)+fold
        else:
            t=(v-.81)/.19
            z=(top-.035)*(1-t)+(.548+.016*cos(6*u))*t
            y=.284-.096*t+fold-.008*sin(pi*t)
        return V((x0+.029*(1-v)**2+.004*sin(15*v+u*3),y,z))
    blanket.surface([[drape(i/52,j/130) for i in range(53)] for j in range(131)])
    item=blanket.done(.0043)
    hairs=Part('G066 · 配件 · 双面流苏',fringe)
    rng=Random(66)
    for i in range(63):
        u=(i+.5)/63
        for j in (0,1):
            p=drape(u,j)
            for offset in (-1,1):
                end=p+V((rng.uniform(-.006,.006),rng.uniform(-.005,.005),-rng.uniform(.029,.046)))
                mid=p.lerp(end,.61)+V((.0018*offset,.0036*sin(i),0))
                hairs.tube([p,mid,end],[.00115,.0014,.00087],6)
    tails=hairs.done()
    bpy.context.view_layer.objects.active=item
    with bpy.context.temp_override(active_object=item,selected_editable_objects=[item,tails]):
        bpy.ops.object.join()
    item['可选摆放']='左侧折叠椅保留，其他两把隐藏此网格'


def parasol():
    # Offset of the canopy measured from the mast. Seats belong under hub, not foot.
    pole=material('G063 · 阳极铝','c6c1b7',.34,.58)
    weight=material('G063 · 石墨配重','4b4b4b',.69)
    rubber=material('G063 · 防滑件','292a2b',.7)
    lock=material('G063 · 枢轴壳','3a3939',.42,.35)
    screw=material('G063 · 拉丝铝铆钉','bcbcb8',.27,.82)
    canopy=material('G063 · 沙色户外布','c39d74',.83,detail='canvas')
    trim=material('G063 · 伞缘滚条','d1b18d',.65)
    light=material('G063 · 下托圆盖','efeadf',.47,.18)
    brass=material('G063 · 按钮','bc9141',.4,.22)
    bolts=Part('G063 · 铰钉与锚栓',screw)
    top=Part('G063 · 配重盖板',weight)
    Part('G063 · 配重水箱',weight).box((0,0,.101),(.798,.798,.19),.069,.031,n=9).done()
    Part('G063 · 底部胶条',rubber).box((0,0,.012),(.757,.757,.024),.054,.008).done()
    for s in (-1,1):
        for t in (-1,1):
            top.box((s*.168,t*.168,.190),(.32,.32,.048),.027,.013)
        Part('G063 · 提手窝 '+str(s),rubber).box((0,s*.39,.14),(.355,.021,.048),.01).done()
        Part('G063 · 防滑提手 '+str(s),lock).box((0,s*.396,.133),(.303,.023,.032),.01).done()
    top.done()
    Part('G063 · 柱座法兰',lock).lathe((0,0,0),[
        (.128,.207),(.128,.233),(.119,.238),(.091,.238),(.077,.257),(.076,.276),(.07,.282)],64).done()
    for i in range(8):
        _screw(bolts,wheel(i*pi/4)*.104+Z*.239,Z,.008)
    _disk(Part('G063 · 偏置立杆',pole),(0,0,0),.058,.258,2.357,.005,64).done()
    collars=Part('G063 · 升降锁套与顶帽',lock)
    collars.box((0,0,1.887),(.152,.152,.176),.057,.018)
    collars.box((0,0,2.603),(.139,.145,.097),.056,.013)
    for z in (1.925,2.597):
        collars.box((.053,0,z),(.115,.096,.091),.024)
        for s in (-1,1):
            _screw(bolts,(.078,s*.049,z),Y*s,.014)
    collars.tube([(-.072,0,1.821),(-.134,0,1.837),(-.148,0,1.854),
                  (-.148,0,1.981),(-.137,0,1.996),(-.053,0,2.022),(.094,0,1.96)],
                  1.,side=Y,profile=round_rect(.058,.031,.013,4)).done()
    Part('G063 · 黄铜扳钮',brass).box((-.127,0,1.92),(.02,.031,.086),.008).done()
    # Roof construction: a low, tensioned, square canopy divided into eight gores.
    cx=1.58
    half=1.44
    crown=V((cx,0,2.535))
    outline=[(-1.,0.),(-1.,-1.),(0.,-1.),(1.,-1.),(1.,0.),(1.,1.),(0.,1.),(-1.,1.)]
    slope=.435
    rim=[V((cx+half*x,half*y,crown.z-slope)) for x,y in outline]
    lowhub=V((cx,0,2.098))
    battens=Part('G063 · 放射主伞骨',pole)
    struts=Part('G063 · 下托斜撑',pole)
    sleeves=Part('G063 · 骨端护角与接头',lock)
    binding=Part('G063 · 周边包边与拼缝',trim)
    for k,v in enumerate(rim):
        nxt=rim[(k+1)%8]
        start,end=crown-Z*.026,v-Z*.018
        spoke=end-start
        axis=Z.cross(spoke).normalized()
        elbow=start.lerp(end,.38)
        battens.rail(start,end,.023,.024,.004,axis)
        struts.rail(lowhub,elbow,.018,.019,.004,axis)
        sleeves.rail(start.lerp(end,.344),start.lerp(end,.413),.036,.037,.008,axis)
        sleeves.rail(start.lerp(end,.961),end,.032,.031,.006,axis)
        for s in (-1,1):
            _screw(bolts,elbow+axis*s*.018,axis*s,.006)
        binding.tube([crown.lerp(v,.15),v],.0034,8)
        def panel(u,t):
            chord=v.lerp(nxt,u)
            p=crown.lerp(chord,t)
            s=sin(u*pi)
            p.z-=s*(.014*sin(pi*t)+.011*t)
            p.z+=s*(.002*sin(u*42+t*3)+.0012*sin(u*33))*(.2+t**5)
            p.z-=.010*max(0,(t-.987)/.013)**1.5
            return p
        row=[.15+.836*j/22 for j in range(23)]+[.993,1.]
        part=Part('G063 · 主伞面 %02d'%(k+1),canopy)
        part.surface([[panel(i/40,t) for i in range(41)] for t in row],
                     uv=lambda i,j:(i/40*row[j]*5,row[j]*5))
        part.done(.0018)
        binding.tube([panel(i/40,1.) for i in range(41)],.004,8)
        lid=Part('G063 · 排风帽 %02d'%(k+1),canopy)
        def vent(u,t):
            p=crown.lerp(v.lerp(nxt,u),t*.238)
            p.z=2.655-.084*t-.013*sin(u*pi)*sin(t*pi)
            return p
        lid.surface([[vent(i/20,.07+.93*j/11) for i in range(21)] for j in range(12)])
        lid.done(.002)
        binding.tube([vent(i/20,1.) for i in range(21)],.003,8)
        battens.rail(crown+Z*.106,vent(0,1)-Z*.01,.014,.013,.002,axis)
        battens.rail(crown.lerp(v,.208)-Z*.003,vent(0,.89)-Z*.008,.011,.011,.002,axis)
    battens.done()
    struts.done()
    sleeves.done()
    binding.done()
    # Mast linkage, bent yoke, center post, upper boss and runner.
    arm=Part('G063 · 悬挑臂与上拉杆',pole)
    arm.rail((.074,0,1.927),crown-Z*.069,.069,.068,.008,Y)
    arm.rail((.074,0,2.594),(.57,0,2.203),.034,.039,.005,Y)
    arm.rail((.57,0,2.203),(.57,0,2.096),.034,.035,.004,Y)
    arm.done()
    hinge=Part('G063 · 上拉杆连接座',lock)
    for z in (2.203,2.102):
        hinge.box((.57,0,z),(.073,.077,.045),.019)
        for s in (-1,1):
            _screw(bolts,(.57,.045*s,z),Y*s,.01)
    hinge.done()
    _disk(Part('G063 · 中轴',pole),(cx,0,0),.035,2.084,.59,.004,48).done()
    Part('G063 · 伞顶帽',lock).lathe((cx,0,0),[(.074,2.646),(.075,2.665),(.068,2.674),(.053,2.676)]).done()
    _disk(Part('G063 · 上巢',lock),(cx,0,0),.088,2.458,.069,.008,48).done()
    _disk(Part('G063 · 下巢',lock),(cx,0,0),.081,2.07,.048,.008,48).done()
    _disk(Part('G063 · 下托灯罩',light),(cx,0,0),.063,2.063,.012,.006,48).done()
    bolts.done()


def lantern():
    iron=material('G071 · 碳黑框','393630',.46,.7)
    champagne=material('G071 · 暖银包条','c5ab84',.35,.61)
    lid=material('G071 · 深灰顶片','696562',.49,.14)
    shades=[material('G071 · 竖编绳 %d'%i,h,.74) for i,h in enumerate(('c7925d','d2a66e','bc8457'))]
    screen=material('G071 · 暖白内罩','f2d5aa',.8,0.,light=.10)
    Part('G071 · 平底方座',iron).box((0,0,.004),(.288,.288,.008),.005,.001).done()
    frame=Part('G071 · 四角细支柱',iron)
    bands=Part('G071 · 遮光罩上下包边',champagne)
    z0,z1=.251,.89
    def pts(a,z):
        return [V((x*a,y*a,z)) for x,y in ((1,1),(-1,1),(-1,-1),(1,-1))]
    lo,hi=pts(.121,z0),pts(.085,z1)
    weave=[Part('G071 · 遮光罩竖绳 %d'%i,m) for i,m in enumerate(shades)]
    rng=Random(71)
    for i in range(4):
        j=(i+1)%4
        frame.tube([pts(.136,.002)[i],hi[i]],.0033,10)
        for ring in (lo,hi):
            bands.rail(ring[i],ring[j],.008,.008,.002,Z)
        for q in range(65):
            t=(q+.5)/65
            start=lo[i].lerp(lo[j],t)
            end=hi[i].lerp(hi[j],t)
            mid=start.lerp(end,.5)+V((rng.uniform(-.00095,.00095),rng.uniform(-.00095,.00095),0))
            weave[rng.randrange(3)].tube([start,mid,end],.00122,8)
    for part in [*weave,frame,bands]:
        part.done()
    Part('G071 · 内透光罩',screen).surface([pts(.115,z0),pts(.079,z1)],True,True).done()
    Part('G071 · 上盖',lid).box((0,0,z1),(.164,.164,.005),.003,.001).done()
    Part('G071 · 底部承托',iron).box((0,0,z0),(.24,.24,.005),.003,.001).done()


def sconce():
    frame=material('G086 · 户外烤漆','292928',.41,.52)
    silver=material('G086 · 紧固螺帽','97958d',.3,.77)
    glass=material('G086 · 磨砂竖纹玻璃','dfdbd4',.27,light=.05)
    shader=glass.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Transmission Weight'].default_value=.28
    shader.inputs['IOR'].default_value=1.45
    opal=material('G086 · 乳白内胆','f3e7d4',.60,light=.32)
    # Negative Y is outward. Flush mounting plate at y=0, bottom edge at z=0.
    Part('G086 · 安装背板',frame).box((0,-.014,.193),(.103,.028,.375),.004,.0015).done()
    fix=Part('G086 · 背板螺帽',silver)
    caps=Part('G086 · 上下压边',frame)
    for s in (-1,1):
        z=.193+.188*s
        _screw(fix,(s*.051,-.014,.194),s*X,.004)
        caps.box((0,-.061,z),(.132,.122,.010),.004,.0016)
        caps.box((0,-.061,.193+.167*s),(.109,.089,.006),.005,.0014)
        caps.box((0,-.059,.193+.176*s),(.088,.067,.014),.004,.001)
    fix.done()
    caps.done()
    core=Part('G086 · 内胆',opal)
    core.box((0,-.059,.193),(.083,.061,.328),.009,.004).done()
    # Reeded diffuser. Sample each ridge around the corner arcs as well.
    ring=round_rect(.104,.082,.008,14)
    prof=[]
    for i,(x,y) in enumerate(ring):
        a,b=ring[(i+1)%len(ring)]
        dx,dy=a-x,b-y
        span=sqrt(dx*dx+dy*dy)
        count=max(1,round(span/.005))
        steps=count*8 if span>.001 else 1
        for j in range(steps):
            t=j/steps
            bulge=.00092*(1-cos(count*t*tau)) if steps>1 else 0.
            prof.append(V((x+t*dx+bulge*dy/span,y+t*dy-bulge*dx/span-.062,0)))
    Part('G086 · 竖棱磨砂罩',glass).surface([[p+Z*z for p in prof] for z in (.029,.357)],True).done(.0018)


def _mix(a,b,f):
    return tuple((1-f)*i+f*j for i,j in zip(a,b))


def _vary(col,f):
    return tuple(min(1.,i*f) for i in col)


def _bud(blade,base,vec,span,col,width,fold=.16):
    """One convex, keeled lanceolate leaflet, with its own gradient."""
    m=vec.length
    side=span-vec*(span.dot(vec)/(m*m))
    if side.length<1e-6:
        side=vec.orthogonal()
    side.normalize()
    normal=side.cross(vec).normalized()
    rows=[]
    for t,r in ((0,.04),(.36,.86),(.68,1.),(1.,.027)):
        p=base+vec*t+normal*(m*fold*t*(1-t))
        rows.append([p+side*(j*width*r)+normal*(abs(j)*r*width*.30) for j in (-1,0,1)])
    blade.surface(rows,colour=lambda i,j:_vary(col,(.60,.84,1.,1.14)[j]*(1.06 if i==1 else 1.)))


def _greens(code):
    return (material(code+' · 嫩梢与细枝','72613f',.89),
            material(code+' · 叶色渐变','69923c',.51,colours=True))


def bistro():
    finish=material('G064 · 石墨细砂','484747',.38,.19)
    frame=material('G064 · 炭黑钢管','252626',.40,.58)
    inox=material('G064 · 紧固钢件','62615e',.38,.71)
    # Diameter .64 m, top surface .52 m. The accessory has a true soil insert.
    Part('G064 · 细边圆桌面',finish).lathe((0,0,0),
        [(.301,.504),(.317,.5045),(.3195,.506),(.32,.509),(.32,.518),
         (.3194,.5194),(.318,.520),(.307,.520)],128).done()
    _disk(Part('G064 · 桌底连接盘',frame),(0,0,0),.166,.494,.010,.002,96).done()
    _hoop(Part('G064 · 落地圆环',frame),(0,0,.00570634),.178,.006,96).done()
    _hoop(Part('G064 · 上承圆环',frame),(0,0,.488),.123,.007,96).done()
    bars=Part('G064 · 梯形细杆围座',frame)
    bolts=Part('G064 · 连接盘螺栓',inox)
    for k in range(46):
        d=wheel(tau*k/46)
        bars.tube([d*.178+Z*.007,d*.123+Z*.488],.0036,12)
    for k in range(8):
        _screw(bolts,wheel(k*pi/4)*.145+Z*.494,-Z,.0048)
    bars.done()
    bolts.done()
    stem=material('G067 · 细茎','618734',.72)
    porcelain=material('G067 · 白釉小陶盆','faf6ef',.28)
    soil=material('G067 · 泥土','382a1c',.93)
    leaves=material('G067 · 草本叶片','759839',.51,colours=True)
    petals=material('G067 · 米白花瓣','fff3d4',.55,colours=True)
    heart=material('G067 · 金黄花蕊','eebd43',.64)
    pot=V((.016,.069,.52))
    Part('G067 · 配件 · 釉陶盆',porcelain).lathe(pot,
        [(.036,0),(.038,.001),(.040,.009),(.051,.079),(.052,.080),
         (.052,.085),(.051,.086),(.047,.086),(.046,.083),(.037,.008)],56).done()
    _disk(Part('G067 · 配件 · 盆土',soil),pot,.046,.070,.008,.001,48).done()
    stems=Part('G067 · 配件 · 开花草本茎',stem)
    greens=Part('G067 · 配件 · 卵形叶片',leaves,True)
    blooms=Part('G067 · 配件 · 小白花',petals,True)
    cores=Part('G067 · 配件 · 花心',heart)
    rng=Random(67)
    for i in range(27):
        t=(i/26)**.5
        ray=wheel(i*GOLD)
        side=Z.cross(ray)
        root=pot+ray*.023*t+Z*.076
        end=pot+ray*(.085*t)+Z*(.165-.041*t*t+rng.uniform(-.009,.009))
        path=arc(root,root.lerp(end,.48)+Z*.027,end,8)
        stems.tube(path,[.00121-j*.000077 for j in range(9)],7)
        for j in range(2,8):
            vec=(ray*.38+side*(-1)**j*.79+Z*rng.uniform(-.25,.48)).normalized()*.029
            _bud(greens,path[j],vec,vec.cross(Z),_mix(rgb('496925'),rgb('a9c857'),rng.random()),.0069)
        if i%4:
            up=(Z+ray*t).normalized()
            for j in range(6):
                petal=side*cos(j*tau/6)+up.cross(side)*sin(j*tau/6)
                _bud(blooms,end,(petal+up*.26)*.009,petal.cross(up),rgb('fff6dc'),.0035,.48)
            cores.tube((end,end+up*.003),(.0024,.00193),10)
    for p in (stems,greens,blooms,cores):
        p.done()


def _woody(branches,start,mid,end,r0,r1,rng,n=10):
    line=arc(start,mid,end,n)
    axis=(V(end)-V(start)).normalized()
    side=axis.orthogonal().normalized()
    for i in range(1,n):
        t=i/n
        line[i]+=sin(t*pi)*(axis.cross(side)*sin(9*t)+side*cos(11*t))*(r0*.46)
    rs=[(r0*(1-j/n)+r1*j/n)*rng.uniform(.94,1.04) for j in range(n+1)]
    branches.tube(line,rs,10 if r0>.008 else 6)
    return line


def _cloud(name,stem,green,center,r,rng):
    """Pruned crown of individually attached twigs and folded leaves."""
    twigs=Part(name+' · 细枝',stem)
    foliage=Part(name+' · 叶片',green,True)
    base=V(center)-Z*r*.59
    # Divergent primary boughs form the envelope. Shoots terminate in leaf rosettes.
    count=int(max(19,34*(r/.162)**1.56))
    for k in range(count):
        z=(k+.5)/count*1.73-.68
        lateral=wheel(k*GOLD+rng.uniform(-.19,.19))
        turn=Z.cross(lateral)
        q=(lateral*sqrt(1-min(.98,z*z))+Z*z*.83)
        fork=V(center)+q*(r*rng.uniform(.48,.68))
        branch=_woody(twigs,base,base.lerp(fork,.58)+turn*(r*.12),fork,.0033,.0013,rng,4)
        for j in range(4):
            u=(q+V((rng.uniform(-.57,.57),rng.uniform(-.57,.57),rng.uniform(-.43,.43)))).normalized()
            tip=V(center)+V((u.x,u.y,u.z*.87))*r*rng.uniform(.81,1.04)
            start=branch[3 if j==0 else 4]
            if (tip-start).length<.012:
                tip+=q.normalized()*.026
            axis=(tip-start).normalized()
            across=axis.orthogonal().normalized()
            second=axis.cross(across)
            twigs.tube((start,tip),(.00126,.00047),5)
            for l in range(9):
                t=(l+.8)/10.
                d=across*cos(l*GOLD)+second*sin(l*GOLD)
                vec=(d*.89+axis*(.56+.68*t)+Z*.54).normalized()*rng.uniform(.026,.046)
                shade=.38+.43*t+.28*u.z+rng.uniform(-.22,.13)
                colour=_mix(rgb('315626'),rgb('baca3e'),max(0,min(1,shade)))
                _bud(foliage,start.lerp(tip,t),vec,d.cross(axis),colour,rng.uniform(.0048,.0084),.36)
    twigs.done()
    foliage.done()


def topiary():
    rng=Random(74)
    stone=material('G074 · 暖白砌池','e7dfce',.78)
    dirt=material('G074 · 种植土','473224',.94)
    bark=material('G074 · 树皮','756045',.91)
    twig,green=_greens('G074')
    planter=Part('G074 · 方砌池',stone)
    shape=[(.805,.643,0),(.817,.655,.006),(.820,.658,.011),(.820,.658,.349),
           (.818,.656,.354),(.812,.650,.356),(.699,.541,.356),(.692,.534,.353),
           (.690,.532,.349),(.690,.532,.038)]
    planter.surface([[(x,y,z) for x,y in round_rect(w,d,.005,3)] for w,d,z in shape],True,True).done()
    Part('G074 · 内嵌土面',dirt).box((0,0,.18),(.692,.534,.284),.005).done()
    mulch=Part('G074 · 碎树皮覆土',bark)
    for k in range(280):
        p=V((rng.uniform(-.323,.323),rng.uniform(-.241,.241),.32))
        mulch.tube((p,p+wheel(k*GOLD)*rng.uniform(.008,.020)),(.004,.0027),5)
    mulch.done()
    tree=Part('G074 · 分叉树干',bark)
    root=(.026,.021,.31)
    trunk=_woody(tree,root,(.059,-.018,.533),(-.014,.023,.795),.037,.015,rng)
    left=_woody(tree,trunk[3],(-.208,-.012,.533),(-.225,.041,.892),.021,.009,rng)
    right=_woody(tree,trunk[3],(.204,.06,.620),(.135,.099,.927),.022,.010,rng)
    # Different elevations, crown sizes and depths are deliberate. See 00:17, 01:20.
    branches=[
        (left[4],(-.309,-.08,.607),(-.321,-.088,.729),.131),
        (left[5],(-.393,.068,.683),(-.351,.138,.864),.128),
        (trunk[4],(-.007,-.164,.590),(-.033,-.164,.783),.158),
        (right[3],(.344,-.023,.619),(.308,-.018,.796),.139),
        (left[-1],(-.256,.073,1.032),(-.265,.056,1.164),.146),
        (trunk[9],(.112,-.155,.895),(.025,-.150,1.050),.123),
        (right[-1],(.251,.015,1.076),(.239,.004,1.246),.152),
        (trunk[-1],(-.082,.06,1.216),(.012,.068,1.504),.184)]
    for i,(start,mid,center,r) in enumerate(branches):
        _woody(tree,start,mid,V(center)-Z*r*.59,.014 if i>=6 else .009,.004,rng)
        _cloud('G074 · 枝冠 %02d'%(i+1),twig,green,center,r,rng)
    tree.done()


def _frond(leaf,base,azimuth,length,pitch,drop,half_width,shade,rng):
    """Narrow evergreen blade. Each bends and twists along its own length."""
    fwd=wheel(azimuth)
    side=Z.cross(fwd)
    tilt=rng.uniform(-.45,.45)
    drift=rng.uniform(-.18,.18)
    rows=[]
    for j in range(16):
        t=j/15
        ext=fwd*(cos(pitch)*t+.22*t*t*sin(pitch))+Z*(sin(pitch)*t-drop*t**2.65)+side*drift*t*t
        p=V(base)+ext*length
        width=half_width*(.88+.33*sin(t*pi))*(1-t*.96)**.63
        norm=(Z*cos(pitch)-fwd*sin(pitch))
        rows.append([p+side*(u*width)+norm*(width*(abs(u)*.46+tilt*t*u)) for u in (-1,-.85,0,.85,1)])
    leaf.surface(rows,colour=lambda i,j:_vary(shade,(.54+.56*j/15)*(1.28 if i in (0,4) else .96)))


def _fern(label,stem,green,base,rng):
    petioles=Part(label+' · 叶柄',stem)
    pinnules=Part(label+' · 细裂羽叶',green,True)
    for j in range(23):
        a=j*GOLD
        direction=wheel(a)
        side=Z.cross(direction)
        length=rng.uniform(.25,.385)
        lean=.22+.64*j/23
        first=V(base)+direction*.008
        last=first+direction*(length*lean)+Z*(length*(1.28-lean))
        spine=arc(first,first+Z*length*.96+direction*.068,last,27)
        petioles.tube(spine,[.0014-.001*i/27 for i in range(28)],5)
        for i in range(6,27):
            t=i/27
            for s in (-1,1):
                vec=(side*s+direction*.36+Z*(.85-lean*.55)).normalized()
                extent=length*.170*(1-t**2.6)
                col=_mix(rgb('254523'),rgb('608537'),t*rng.uniform(.6,1.1))
                _bud(pinnules,spine[i],vec*extent,direction+Z*.21,col,.009*(1-.68*t))
    petioles.done()
    pinnules.done()


def _pot_and_fern(rng):
    stem,green=_greens('G077')
    _fern('G077 · 配件 · 门侧蕨',stem,green,(-.675,.02,.005),rng)
    _fern('G077 · 配件 · 池端蕨',stem,green,(.81,.025,.005),rng)
    glaze=material('G077 · 墨绿青釉','3e615e',.29)
    stripe=material('G077 · 陶土色横带','ad815c',.65)
    dirt=material('G077 · 盆土','31231a',.93)
    p=V((.036,-.212,0))
    Part('G077 · 配件 · 青陶盆',glaze).lathe(p,[
        (.072,0),(.079,.003),(.081,.012),(.094,.132),(.098,.14),
        (.098,.151),(.095,.154),(.088,.154),(.086,.143),(.074,.012)],64).done()
    Part('G077 · 配件 · 釉带',stripe).lathe(p,[(.0863,.057),(.090,.089)],64,False).done()
    _disk(Part('G077 · 配件 · 盆土',dirt),p,.085,.118,.014,.002,48).done()
    leaf=Part('G077 · 配件 · 裂叶盆栽',green,True)
    tubes=Part('G077 · 配件 · 盆栽茎秆',stem)
    for i in range(19):
        ray=wheel(GOLD*i)
        side=Z.cross(ray)
        start=p+ray*.033+Z*.126
        fork=p+ray*rng.uniform(.018,.123)+Z*rng.uniform(.236,.442)
        tubes.tube(arc(start,(start+fork)*.5+Z*.048,fork),(.0038,.0037,.0037,.0034,.0032,.0031,.0029,.0026,.0024),7)
        h=rng.uniform(-.85,.84)
        roll=rng.uniform(-.55,.55)
        blade=[]
        tone=_mix(rgb('52722b'),rgb('a5b247'),rng.random())
        if i%5==2:
            tone=_mix(rgb('ad622c'),rgb('e8b455'),rng.random())
        for j in range(31):
            t=j/30
            mid=fork+ray*(.195*t)+Z*(.09*(t*h-.9*t*t))
            # Deep alternating lobes, retaining a continuous central rib.
            blade.append([mid+side*(u*.064*(.05+sin(pi*t)**.7)*
                (.58+.42*cos(10*pi*t+u*.5))**1.3)+Z*.017*(u*roll-abs(u))
                for u in (-1.,-.47,0.,.47,1.)])
        leaf.surface(blade,colour=lambda i,j:_vary(tone,(.7+j*.013)*(1.22 if i==2 else 1.0)))
    leaf.done()
    tubes.done()


def side_garden():
    rng=Random(76)
    bark=material('G076 · 粗树皮','81603f',.91)
    scales=material('G076 · 老叶痕','997753',.95,colours=True)
    twig,green=_greens('G076')
    sword=material('G076 · 细剑叶','567532',.46,colours=True)
    stems=Part('G076 · 剑叶树木质茎',bark)
    scars=Part('G076 · 环状叶脐',scales,True)
    for k,(x,y,h,r) in enumerate(((-.299,.048,.947,.041),(-.462,-.016,.71,.030),(-.19,.111,.79,.029))):
        origin=V((-.347+.028*(k-1),.05,0))
        center=V((x,y,h))
        # Bark cambium with irregular remnants of old leaf bases.
        line=arc(origin,origin.lerp(center,.47)+V((rng.uniform(-.067,.067),.035,0)),center,30)
        line[1]=V((origin.x,origin.y,line[1].z))
        stems.tube(line,[r*(1.02-.36*j/30) for j in range(31)],16)
        for i in range(4,118):
            t=i/125
            theta=i*GOLD
            base=line[int(30*t)].lerp(line[int(30*t)+1],(30*t)%1)
            radius=r*(1.02-.36*t)
            rows=[]
            for v in (0.,.56,1.):
                row=[]
                for u in (-1.,0.,1.):
                    ray=wheel(theta+u*.71)
                    row.append(base+ray*(radius*(.96+.25*sin(v*pi)))+
                               Z*((v-.38)*.047+.007*abs(u)))
                rows.append(row)
            tone=_vary(rgb('9f7a52'),rng.uniform(.47,1.3))
            scars.surface(rows,colour=lambda i,j:_vary(tone,[.54,1.,.62][j]))
        rosette=Part('G076 · 尖叶冠 '+str(k+1),sword,True)
        for i in range(71):
            t=i/70
            branch=center-Z*(.154*(1-t))
            col=_mix(rgb('344a24'),rgb('9bb344'),max(0,min(1,.1+t*.7+rng.uniform(-.2,.2))))
            _frond(rosette,branch,GOLD*i+k,rng.uniform(.365,.55)*(1 if k==0 else .82),
                   .31+1.28*t+rng.uniform(-.107,.16),.69*(1-t)**2+.044,
                   rng.uniform(.023,.033),col,rng)
        rosette.done()
    stems.done()
    scars.done()
    tree=Part('G076 · 双球树叉干',bark)
    root=V((.401,.03,0))
    path=arc(root,(.50,-.001,.56),(.424,.04,1.035),19)
    path[1]=V((root.x,root.y,path[1].z))
    tree.tube(path,[.016-.008*i/19 for i in range(20)],12)
    small=V((.23,-.027,.758))
    _woody(tree,path[4],(.284,-.073,.401),small-.080*Z,.011,.005,rng)
    tree.done()
    _cloud('G076 · 高球冠',twig,green,(.424,.04,1.141),.178,rng)
    _cloud('G076 · 低球冠',twig,green,small,.136,rng)
    _pot_and_fern(rng)


def foliage():
    # Broad leaves from window and courtyard. Long stems, split blades, and
    # unevenly spaced veins are all geometry, with no opacity or image cards.
    seed=Random(85)
    green=material('G085 · 宽叶渐色','648534',.44,colours=True)
    stems=material('G085 · 叶柄','79963e',.48)
    veins=material('G085 · 中脉','adbd61',.51)
    shoots=Part('G085 · 抱茎叶柄',stems)
    midribs=Part('G085 · 中央脉络',veins)
    for i in range(23):
        tall=i<14
        # Golden-angle phyllotaxis; tilt lifts inner leaves above outer foliage.
        az=i*GOLD+.14
        a=wheel(az)
        b=Z.cross(a)
        outward=seed.uniform(.162,.342)
        length=seed.uniform(.77,1.05) if tall else seed.uniform(.48,.78)
        half=length*seed.uniform(.147,.204)
        root=a*seed.uniform(.032,.132)
        stem_height=seed.uniform(.91,1.44) if tall else seed.uniform(.32,.74)
        if i<4:
            stem_height=1.4-i*.061
        shoot=a*outward+Z*stem_height
        stalk=arc(root,root+Z*stem_height*.85,shoot,14)
        stalk[1]=V((stalk[0].x,stalk[0].y,stalk[1].z))
        shoots.tube(stalk,[.019-.010*j/14 for j in range(15)],10)
        pitch=(1.2-.185*i) if i<4 else (seed.uniform(.55,1.16) if tall else seed.uniform(.13,.75))
        sag=seed.uniform(.29,.71) if i>3 else .17
        roll=seed.uniform(-.72,.72)
        drift=seed.uniform(-.11,.11)
        # Longitudinal arch with independent twist and a curled growing tip.
        def spine(t):
            return shoot+length*(a*(cos(pitch)*t+.139*t*t)+
                                Z*(sin(pitch)*t-sag*t**2.75)+b*drift*t*t)
        n=70
        leaf=Part('G085 · 宽叶 %02d'%(i+1),green,True)
        rows=[]
        centre=[]
        # One or two notches along a wind-split leaf. Keep the midrib intact.
        splits={(seed.choice([-1,1]),seed.randrange(18,62)):seed.uniform(.18,.53)
                for _ in range(seed.choice((0,0,1,1,2,3)))}
        for j in range(n+1):
            t=j/n
            p=spine(t)
            tang=(spine(t+.002)-spine(max(0.,t-.002))).normalized()
            normal=tang.cross(b).normalized()
            right=normal.cross(tang)
            theta=(.54+t*.59)*roll+.132*sin(tau*t+.86*i)
            lateral=right*cos(theta)+normal*sin(theta)
            up=tang.cross(lateral)
            radius=half*(.023+sin(pi*t**.96)**.47)*(.96+.055*sin(9*t+i))
            rows.append([])
            for k in range(-6,7):
                u=k/6
                s=1 if k>0 else -1
                f=abs(u)
                w=radius*splits.get((s,j),1.)
                arch=(.257*f**.67-.23*f**5+.064*sin(23*t+i)*f**3)
                wave=.0135*sin(j*pi*.67-i*.28)*(f**.76)
                corrugation=up*w*(arch+wave)
                vec=(lateral*u+tang*.26*f)*w
                rows[-1].append(p+corrugation+vec)
            centre.append(p)
        midribs.tube(centre,[.0065-.0057*j/n for j in range(n+1)],7)
        tone=_mix(rgb('2b5327'),rgb('90af39'),seed.uniform(.03,.93))
        if i==7:
            # A curled red-tinged leaf visible in both courtyard close-ups.
            shade=rgb('b95e40')
        else:
            shade=_mix(tone,rgb('cebd56'),.13)
        def tint(k,j):
            q=abs(k-6)/6
            sheen=.80+.29*j/n+.07*sin(j*pi*.67-i*.28)+.09*q**3
            return _vary(_mix(tone,shade,q**4),sheen)
        leaf.surface(rows,colour=tint)
        leaf.done()
    shoots.done()
    midribs.done()
    rosette=Part('G085 · 下层狭叶',green,True)
    for i in range(38):
        col=_mix(rgb('294626'),rgb('799932'),seed.random())
        _frond(rosette,wheel(i*GOLD)*.082+Z*.012,GOLD*i,seed.uniform(.45,.74),
               seed.uniform(.75,1.42),.53,seed.uniform(.045,.082),col,seed)
    rosette.done()


def build(key):
    """Add editable mesh components. No camera, floor, saving or rendering."""
    generators = {'G063':parasol, 'G064':bistro, 'G065':folding_chair, 'G071':lantern,
                  'G074':topiary, 'G076':side_garden, 'G085':foliage, 'G086':sconce}
    generators[key]()
    bpy.context.view_layer.update()

