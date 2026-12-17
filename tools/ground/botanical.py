"""Freestanding botanical arrangements and reading-corner objects for Villa A.

All dimensions are in metres. Geometry is made in local coordinates relative
to the centre of the foot (ceiling plate for the pendant). No operators, global
scene resets, external textures or render settings are required.
"""
from math import pi, cos, sin, exp, sqrt, ceil
from random import Random

import bpy
from mathutils import Vector as V


X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
O = V((0, 0, 0))
TAU = 2*pi
GOLD = pi*(3-sqrt(5))


def _linear(hexrgb):
    def f(i):
        v = int(hexrgb[i:i+2], 16) / 255.0
        return v/12.92 if v < .04045 else ((v+.055)/1.055)**2.4
    return (f(0), f(2), f(4), 1.0)


class _Part:
    """Mesh accumulator. All disconnected elements remain selectable in Edit Mode."""
    def __init__(self):
        self.v = []
        self.f = []
        self.ids = []
        self.slot = 0
        self.materials = []

    def use(self, m):
        if m not in self.materials:
            self.materials.append(m)
        self.slot = self.materials.index(m)
        return self

    def vertex(self, p):
        self.v.append(tuple(p))
        return len(self.v)-1

    def face(self, *indices):
        self.f.append(indices)
        self.ids.append(self.slot)

    def bridge(self, ring1, ring2, close=True):
        n = max(len(ring1), len(ring2))
        for i in range(n if close else n-1):
            j = (i+1) % n
            if len(ring1) == 1:
                self.face(ring1[0], ring2[j], ring2[i])
            elif len(ring2) == 1:
                self.face(ring1[i], ring1[j], ring2[0])
            else:
                self.face(ring1[i], ring1[j], ring2[j], ring2[i])


class _Asset:
    def __init__(self, key, scale=1., offset=(0., 0., 0.)):
        self.key = key
        self.scale = scale
        self.offset = V(offset)
        self.rng = Random(int(key[1:]) * 2371 + 91)
        self.parts = {}
        self.palette = {}

    def mat(self, name, color, rough=.48, metal=0., tr=0., ior=1.47, emit=0., coat=0.):
        if name in self.palette:
            return self.palette[name]
        m = bpy.data.materials.new(self.key + ' · ' + name)
        m.use_nodes = True
        m.diffuse_color = _linear(color)
        m.roughness = rough
        m.metallic = metal
        p = m.node_tree.nodes['Principled BSDF'].inputs
        p['Base Color'].default_value = m.diffuse_color
        p['Roughness'].default_value = rough
        p['Metallic'].default_value = metal
        p['Transmission Weight'].default_value = tr
        p['IOR'].default_value = ior
        if coat:
            p['Coat Weight'].default_value = coat
            p['Coat Roughness'].default_value = .175
        if emit:
            p['Emission Color'].default_value = m.diffuse_color
            p['Emission Strength'].default_value = emit
        self.palette[name] = m
        return m

    def part(self, name, mat):
        if name not in self.parts:
            self.parts[name] = _Part()
        return self.parts[name].use(mat)

    def leaf_colors(self):
        self.green = self.mat('叶面 · 深绿', '387327', .38, coat=.12)
        self.fresh = self.mat('叶面 · 嫩绿', '759737', .40, coat=.10)
        self.vein = self.mat('叶脉', '92ac4a', .49)
        self.stem = self.mat('切枝 · 草绿', '6e8e31', .46)
        self.fern = self.mat('叶面 · 中绿', '568828', .40, coat=.09)

    def finish(self):
        made = []
        for name, part in self.parts.items():
            if not part.v:
                continue
            title = self.key + ' · ' + name
            mesh = bpy.data.meshes.new(title)
            mesh.from_pydata(part.v, [], part.f, shade_flat=False)
            for m in part.materials:
                mesh.materials.append(m)
            if len(part.materials) > 1:
                mesh.polygons.foreach_set('material_index', part.ids)
            if self.scale != 1:
                from mathutils import Matrix
                mesh.transform(Matrix.Scale(self.scale, 4))
            mesh.update()
            if self.key=='G062' and name.endswith(('针叶', '新叶')):
                _needle_uv(mesh)
            obj = bpy.data.objects.new(title, mesh)
            obj.location = self.offset
            obj['asset_code'] = self.key
            bpy.context.collection.objects.link(obj)
            made.append(obj)
        return made


def _frame(axis):
    a = V(axis).normalized()
    b = (X if abs(a.x) < .83 else Y)
    b = (b - a*a.dot(b)).normalized()
    return b, a.cross(b), a


def _lathe(g, profile, n=72, center=O, axis=Z):
    """A bottom-to-top profile may continue down the inside to define a hollow wall."""
    u, v, w = _frame(axis)
    center = V(center)
    radii = [u*cos(TAU*i/n)+v*sin(TAU*i/n) for i in range(n)]
    prev = []
    for r, h in profile:
        c = center + w*h
        ring = [g.vertex(c)] if r < 1e-8 else [g.vertex(c+d*r) for d in radii]
        if prev:
            g.bridge(prev, ring)
        prev = ring


def _egg(g, p, axis, r, h, sides=10, bands=6):
    _lathe(g, [(r*sin(pi*i/bands), -h*cos(pi*i/bands)) for i in range(bands+1)], sides, p, axis)


def _bezier(a, b, c, d, n=15):
    a, b, c, d = map(V, (a,b,c,d))
    return [a*(1-t)**3 + 3*b*t*(1-t)**2 + 3*c*t*t*(1-t) + d*t**3
            for t in (i/n for i in range(n+1))]


def _tube(g, path, r, end=None, n=8):
    path = [V(p) for p in path]
    a = _frame(path[1]-path[0])[0]
    prev = None
    for i, c in enumerate(path):
        t = i/(len(path)-1)
        width = r if end is None else (r*(1-t) + end*t)
        z = (path[min(len(path)-1, i+1)] - path[max(0, i-1)]).normalized()
        a = (a-z*a.dot(z)).normalized()
        b = z.cross(a)
        ring = [g.vertex(c+(a*cos(TAU*k/n)+b*sin(TAU*k/n))*width) for k in range(n)]
        if prev:
            g.bridge(prev, ring)
        else:
            g.face(*ring[::-1])
        prev = ring
    g.face(*prev)


def _surface(g, fn, rows, cols, flip=False):
    prev = None
    for i in range(rows+1):
        ring = [g.vertex(fn(i/rows, 2*j/cols-1)) for j in range(cols+1)]
        if flip:
            ring.reverse()
        if prev:
            g.bridge(prev, ring, False)
        prev = ring


def _blade(g, start, tip, width, bend, normal=(0,-1,0), roll=.12, rows=11, cols=6, serrated=0):
    """Curved leaf with a folded central rib, taper, lateral roll and optional serration."""
    a, b, m, n = map(V, (start,tip,bend,normal))
    axis = (b-a).normalized()
    side = axis.cross(n)
    if side.length < .001:
        side = _frame(axis)[0]
    side.normalize()
    n = side.cross(axis)
    def sample(t, s):
        w = width*(.008+sin(t*pi)**.78)*(1+.15*cos(t*pi))
        if serrated:
            w *= 1 + .045*cos(t*TAU*serrated)
        p = a.lerp(b,t) + m*(4*t*(1-t))
        return p + w*(s*side + n*(.145*abs(s)+roll*(2*t-1)*s+.035*cos(9*t+2*s)*s*s))
    _surface(g, sample, rows, cols)
    return [sample(i/rows, 0) for i in range(rows+1)]


def _clear(a):
    return a.mat('薄壁清玻璃', 'f6fcff', .045, tr=1., ior=1.5)


def _water(a, profile):
    _lathe(a.part('水体 · 弯月面', a.mat('清水', 'f6fefd', .027, tr=1., ior=1.333)), profile, 72)


def _tulip(a, index, base, axis, h, spread):
    s = a.rng
    u, v, z = _frame(axis)
    p = V(base)
    shades = [a.mat('象牙白', 'fff8e4', .42), a.mat('奶油白', 'f6ebcf', .46),
              a.mat('暖白', 'fffbed', .39)]
    for j in range(6):
        ang = j*pi/3 + .13*index
        out = u*cos(ang)+v*sin(ang)
        side = z.cross(out)
        h1 = h*s.uniform(.94,1.05)
        aperture = spread*(1 if j%2 else .82)
        def petal(t, k):
            phi = k*(.028+.885*sin(t*pi)**.50)
            radius = h1*(.044+.45*sin(t*pi)**.82*(1-t*.39)+aperture*t**2)
            rise = h1*(t-.034*k*k*sin(t*pi)+.008*sin(4*phi)*t*t)
            return p+z*rise + radius*(out*cos(phi)+side*sin(phi))
        _surface(a.part(f'郁金香 {index:02} · 杯形花瓣', shades[j%3]),petal,16,9)
    heart = a.part('花蕊 · 花柱',a.mat('花柱', 'f4cb64'))
    _egg(heart,p+.4*h*z,z,.079*h,.39*h)
    for j in range(6):
        d = u*cos(j*pi/3) + v*sin(j*pi/3)
        q = p+.61*h*z+.126*h*d
        _tube(heart,[p,q],.0011,.00082)
        _egg(a.part('花蕊 · 花药',a.mat('花药', 'd19627')),q,z+.23*d,.0017,.0063)
    _egg(a.part('花托',a.stem),p+.0007*z,z,.004,.0045)


def _entry(a, shelf=False):
    a.leaf_colors()
    glass = a.mat('烟紫玻璃', '896698', .076, tr=.965, ior=1.50)
    _lathe(a.part('花器 · 短颈圆肩瓶',glass), [
        (0,0),(.0458,0),(.048,.0006),(.0495,.002),(.050,.005),(.0504,.018),
        (.0504,.133),(.0502,.139),(.0493,.144),(.048,.149),(.045,.154),
        (.041,.158),(.036,.161),(.031,.163),(.028,.1645),(.027,.166),
        (.027,.188),(.0276,.1895),(.0293,.1904),(.030,.1916),(.030,.193),
        (.029,.194),(.027,.1942),(.0257,.1936),(.0252,.192),(.0252,.165),
        (.026,.163),(.029,.1617),(.035,.159),(.040,.156),(.044,.152),
        (.047,.146),(.048,.14),(.048,.014),(.047,.011),(.045,.009),(0,.009)
    ], 96)
    _water(a,[(0,.0094),(.044,.0094),(.0476,.012),(.0476,.099),(.0464,.0975),(0,.0975)])
    # start of bloom, orientation, length and openness
    layout = [
        ((-.083,-.003,.262),(-.84,-.17,.47),.057,.31),
        ((-.054,.020,.284),(-.35,-.09,1),.060,.264),
        ((-.008,-.048,.246),(-.09,-1,.60),.053,.392),
        (( .031,-.018,.256),(.21,-1,.80),.055,.375),
        (( .080,.012,.267),(.70,.02,.68),.061,.27)]
    if shelf:
        layout = [
            ((-.075,-.003,.261),(-.89,-.24,.54),.061,.32),
            ((-.031,.018,.305),(-.35,-.27,.88),.062,.31),
            (( .016,-.027,.278),(.22,-.80,.66),.056,.377),
            (( .072,.010,.292),(.55,-.24,.83),.060,.29)]
    for j,(xyz,axis,h,spread) in enumerate(layout):
        p = V(xyz)
        rim = V((.008*(j-2),p.y*.38,.191))
        low = V((-.012*(j-2),p.y*.44,.011))
        path = _bezier(low,low.lerp(rim,.33),rim-.048*Z,rim,9)
        path += _bezier(rim,rim+.035*Z,p-.043*V(axis).normalized(),p,14)[1:]
        _tube(a.part('郁金香 · 花茎',a.stem),path,.003,.00265,10)
        _tulip(a,j+1,p,axis,h,spread)
    for k,(tip,arc) in enumerate([
        ((-.047,.030,.329),(.006,0,.014)),((-.015,-.020,.30),(-.007,-.004,.007)),
        ((.016,.012,.318),(.008,.009,.018)),((.044,.008,.281),(-.003,0,.021)),
        ((.01,.053,.283),(.008,.015,0))]):
        p = V((tip[0]*.20,tip[1]*.29,.179))
        _blade(a.part('郁金香 · 抱茎叶', [a.fern,a.fresh,a.green][k%3]),p,tip,.014,arc,
               normal=(.32*cos(k+2),-1,.12),roll=.52,rows=20,cols=10)


def build(key):
    """Append one catalog assembly and return the newly created mesh objects."""
    a = _Asset(key, scale=.76 if key=='G059' else 1.)
    if key in ('G006','G059'):
        _entry(a, key=='G059')
    elif key=='G022':
        _dining(a)
    elif key=='G025':
        _hydrangea(a)
    elif key in ('G039','G053'):
        _jungle(a,key=='G053')
    elif key=='G054':
        _pendant(a)
    elif key=='G060':
        _drum(a)
    elif key=='G061':
        _sunflowers(a)
    elif key=='G062':
        _fir(a)
    else:
        raise KeyError(key)
    objects = a.finish()
    if key=='G039':
        other = _Asset('G053',offset=(-.422,0,0))
        _jungle(other,True)
        objects.extend(other.finish())
    return objects


def _radial_petal(g, p, z, out, length, width, pitch, curl, cup, twist,
                  rows=7, cols=5, point=.62, wave=0.):
    """Curved blade profile in the flower head's frame. Adjacent petals lap naturally."""
    side = z.cross(out)
    def eval_petal(t,s):
        w = width * (.009 + sin(pi*t**1.36)**point)
        return p + out*(length*t) + side*(w*s) + z*(
            pitch*t + curl*t*t + w*(cup*s*s+twist*s*(t-.4)+wave*sin(10*t+6*s)*t))
    _surface(g,eval_petal,rows,cols,flip=True)


def _cut_stem(a, group, idx, foot, rim, neck, end, axis, radius):
    """A cut stem passes through the vase rim, then bends away toward its flower."""
    rng=a.rng
    phi = idx * GOLD
    stemdir = V((cos(phi),sin(phi),0))
    # Cut stems splay at the vase bottom at different angles and depths.
    twist = phi + pi + .88*sin(2.49*idx)
    bottom = V((cos(twist),sin(twist),0))*neck*(.55+.29*cos(idx*4.75))
    bottom += Z*(foot+rng.uniform(0., .008))
    top = (stemdir*neck*rng.uniform(.36, .91))+Z*rim
    arc = _bezier(bottom,bottom+.028*Z,top-.022*Z,top,8)
    bend = min(.068, .35*(end-top).length)
    arc.extend(_bezier(top,top+bend*Z,end-bend*axis,end,15)[1:])
    _tube(a.part(group, a.stem),arc,radius*1.13,radius,8)
    return arc


def _hydrangea(a):
    """Blue and ivory arrangement on the white island, at the 00:10 camera."""
    a.leaf_colors()
    _lathe(a.part('水培花瓶 · 圆足收口',_clear(a)),[
        (0,0),(.047,0),(.051,.001),(.053,.004),(.054,.012),(.055,.092),
        (.054,.102),(.05,.109),(.041,.116),(.038,.121),(.038,.134),
        (.039,.136),(.038,.138),(.036,.138),(.0358,.121),(.038,.115),
        (.048,.107),(.052,.1),(.053,.092),(.052,.013),(.05,.008),(0,.008)])
    _water(a,[(0,.0083),(.049,.0083),(.0515,.014),(.052,.074),(.051,.073),(0,.073)])
    shades=[a.mat('绣球 · '+str(i+1), c, .5) for i,c in enumerate([
        '4e73b5','7090c5','4f68ac','87a8d6','364e92','8ea9ee',
        'fff1c7','e6dea7','fffae4','ebe5bd'])]
    core=a.mat('绣球 · 小蕊','d2c46e', .59)
    for i,(p,axis,r) in enumerate([
        ((-.073,.003,.241),(-.63,-.5,.58),.075),
        ((.002,.057,.26),(-.02,.12,1),.079),
        ((.077,.009,.23),(.55,-.40,.58),.081),
        ((-.014,-.065,.205),(-.18,-.97,.25),.062)]):
        z = V(axis).normalized()
        p = V(p)
        arc = _cut_stem(a, '绣球 · 扦枝',i,.011,.138,.026,p,z,.0027)
        # Several umbrella branches radiate from the main cut stem. Each cluster
        # consists of many individual four-sepal florets, with no underlying sphere.
        u,v,z = _frame(z)
        count=76 if i<3 else 59
        bloom=f'绣球 {i+1:02} · 花序'
        for k in range(count):
            phi=k*GOLD+i
            az=1-1.32*(k+.42)/count
            d=z*az+(u*cos(phi)+v*sin(phi))*sqrt(1-az*az)
            hub=p+r*d*a.rng.uniform(.82,.97)
            _tube(a.part('绣球 · 花梗',a.fern),[p,hub],.00125,.00058,5)
            fu,fv,fz=_frame(d+V([a.rng.uniform(-.23,.23) for j in range(3)]))
            phase=a.rng.random()*pi
            length=r*a.rng.uniform(.176,.247)
            pal=shades[:6] if i<3 else shades[6:]
            base = a.rng.choice(pal)
            for j in range(4):
                angle=phase+j*pi/2+a.rng.uniform(-.09,.09)
                out=fu*cos(angle)+fv*sin(angle)
                g=a.part(bloom, base if j<3 else a.rng.choice(pal))
                _radial_petal(g,hub,fz,out,length,length*.655,length*a.rng.uniform(.28,.58),
                              -length*.28,.18,.27,rows=5,cols=4,point=.48,wave=.055)
            _egg(a.part('绣球 · 花心',core),hub+d*.001,d,.00158,.0018,6,4)
        for j in range(2):
            start = arc[10+j]
            sign = -1 if i==0 or i==3 and j else 1
            d=V((.076*sign+.017*j, -.055 if j else .054, .019+.020*i))
            tip=start+d
            rib=_blade(a.part('绣球 · 叶片',a.green if j else a.fern),start,tip,.028,
                       (.009*sign,-.009,.022),(.08,-1,.9),.4,24,6,serrated=11)
            _tube(a.part('绣球 · 叶脉',a.fresh),rib,.0009,.00017,5)


def _buttercup(a, i, base, axis, size, bud):
    u,v,z = _frame(axis)
    s = a.rng
    group = f'洋牡丹 {i+1:02} · 花瓣'
    shades=[a.mat('重瓣 · '+str(k+1), c, .45) for k,c in enumerate([
        'fffdf1','fffae8','f9f1d9','f6e7c6','e5dba1'])]
    for row,(number,r0) in enumerate([(6,1.),(7,.86),(7,.72),(6,.54),(5,.38),(4,.24)]):
        count=3 if bud else number
        if bud and row > 1:
            break
        for j in range(count):
            phi=TAU*j/count+row*GOLD+.56*i+s.uniform(-.087,.087)
            out=u*cos(phi)+v*sin(phi)
            side=z.cross(out)
            h=size*s.uniform(.91,1.05)*(.94+row*.046)
            aperture=r0*s.uniform(.88,1.03)
            def sample(t,y):
                th=y*(.02+(4.75/count)*sin(pi*t**1.18)**.34)
                rr = size*aperture*(.018+.64*sin(pi*t*.896)+.44*t*t)
                ht=h*(t+.04*sin(7*y+phi)*t**5-.10*y*y*t+.02*sin(3*t+4*y))
                return base+z*ht+(out*cos(th)+side*sin(th))*rr
            _surface(a.part(group,shades[min(4,(row+s.randint(0,1))//2)]),sample,7,6)
    _egg(a.part('洋牡丹 · 蕊心',shades[4]),base+z*size*.95,z,size*.19,size*.172,8,5)
    for k in range(5):
        phi=TAU*k/5
        out=u*cos(phi)+v*sin(phi)
        _radial_petal(a.part('洋牡丹 · 萼片',a.fern),base-z*size*.053,z,out,size*.76,
                      size*.25,size*.27,size*(1.14 if bud else -.04),.43,.03,rows=6,cols=4)


def _dining(a):
    """The white early-spring arrangement at 02:17, with the knopped foot from 01:13."""
    a.leaf_colors()
    glass = _clear(a)
    _lathe(a.part('长桌花器 · 高杯球节圆座',glass),[
        (0,0),(.041,0),(.045,.0003),(.046,.0012),(.046,.0026),(.043,.0033),
        (.027,.005),(.015,.008),(.011,.011),(.013,.013),(.019,.016),
        (.021,.021),(.0216,.026),(.0208,.030),(.018,.035),(.015,.037),
        (.014,.039),(.018,.042),(.024,.045),(.029,.050),(.033,.055),
        (.036,.061),(.037,.075),(.041,.180),(.043,.203),(.046,.216),
        (.050,.229),(.053,.237),(.053,.239),(.052,.240),(.051,.239),
        (.048,.229),(.044,.216),(.041,.202),(.039,.18),(.035,.075),
        (.034,.062),(.032,.057),(.028,.052),(.023,.048),(.019,.046),
        (.012,.044),(0,.044)],88)
    _water(a,[(0,.0444),(.011,.0444),(.022,.0484),(.0275,.0523),(.032,.0583),
              (.0335,.063),(.0347,.075),(.0386,.177),(.040,.197),(.039,.195),(0,.195)])
    # Bloom bases are distributed individually to preserve the gaps and drooping side stems.
    placements=[
        ((-.165,-.012,.307),(-.56,-.25,-.77),.020),
        ((-.112,-.032,.257),(-.57,-.72,-.32),.022),
        ((-.092,.012,.376),(-.74,-.4,.5),.024),
        ((-.072,-.061,.295),(-.45,-.88,.32),.021),
        ((-.045,-.012,.348),(-.7,-.58,.53),.025),
        ((-.019,.048,.393),(-.49,-.33,.87),.025),
        ((.018,-.078,.300),(-.17,-.99,-.14),.023),
        ((-.002,-.032,.383),(.18,-1,.49),.026),
        ((.045,.017,.358),(.32,-.78,.57),.027),
        ((.074,-.036,.324),(.65,-.91,.46),.023),
        ((.115,.02,.35),(.71,-.51,.74),.021),
        ((.16,-.017,.352),(.40,-.84,.22),.026),
        ((.154,.042,.437),(.6,-.36,.68),.024),
        ((.094,-.066,.29),(.37,-1,.03),.019),
        ((-.07,.088,.325),(-.61,.89,.42),.024),
        ((.056,.092,.342),(.42,.9,.31),.026),
        ((.027,-.015,.343),(.35,-.82,.29),.022),
        ((-.191,.016,.338),(-.10,-.06,-.98),.010),
        ((.132,.028,.409),(.58,-.09,.90),.013),
        ((.019,-.1,.341),(.08,-.25,-.96),.011)]
    for i,(pos,axis,size) in enumerate(placements):
        p=V(pos)
        n=V(axis).normalized()
        arc=_cut_stem(a,'洋牡丹 · 细茎',i,.047,.224,.034,p,n,.00172)
        _buttercup(a,i,p,n,size,i>=17)
        for j in (10,13,16):
            a0 = i*GOLD+j*1.72
            end = arc[j]+V((.049*cos(a0),.049*sin(a0),a.rng.uniform(-.021,.046)))
            _blade(a.part('洋牡丹 · 茎叶', a.rng.choice((a.green,a.fresh,a.fern))),
                   arc[j],end,.0095,(0,0,.012),(.2,-.7,.7),roll=.5,rows=7,cols=4)
    for i,p in enumerate([(-.037,.005,.482),(-.120,.042,.411),(.072,.066,.46),
                         (.119,-.012,.354),(-.061,-.06,.337),(.004,.115,.431)]):
        n = V(p).normalized()
        arc=_cut_stem(a,'配叶 · 分枝',i+22,.047,.221,.034,V(p),n,.00185)
        for j in (13,16,19,22,23):
            for k in range(3):
                angle=i+j*1.423+k*TAU/3
                end=arc[j]+V((.052*cos(angle),.041*sin(angle),a.rng.uniform(-.012,.038)))
                rib=_blade(a.part('配叶 · 叶片',a.rng.choice((a.fern,a.fresh,a.green))),
                           arc[j],end,.0124,(0,0,.015),(.22,-.3,1.),roll=.61,rows=9,cols=4)
                _tube(a.part('配叶 · 主脉',a.vein),rib,.00055,.00014,4)


def _pendant(a):
    """The slim chrome drop and opaline two-wave diffuser, referenced from its ceiling side."""
    chrome=a.mat('镀铬五金','cdcfcf',.18,.93)
    black=a.mat('编织电线','242325',.68)
    opal=a.mat('乳白玻璃 · 暖白','fff1d9',.32,tr=.055,emit=1.7,coat=.14)
    _lathe(a.part('顶盘 · 磨圆边',chrome),[(0,-.029),(.065,-.029),(.068,-.028),
                (.069,-.0265),(.069,-.001),(.068,0),(0,0)],96)
    _lathe(a.part('顶盘 · 出线锁套',chrome),[(0,-.052),(.0067,-.052),(.007,-.05),(.007,-.043),
        (.0079,-.0428),(.0079,-.0416),(.007,-.0413),(.007,-.033),(.010,-.032),(.010,-.028),(0,-.028)],40)
    _lathe(a.part('吊线',black),[(0,-1.243),(.00225,-1.243),(.00225,-.051),(0,-.051)],24)
    steel=a.part('灯罩 · 顶部压盖',chrome)
    _lathe(steel,[(0,-1.259),(.015,-1.259),(.015,-1.252),(.014,-1.251),(.0065,-1.250),
                   (.0065,-1.239),(.005,-1.238),(0,-1.238)],48)
    # A soft sinusoidal waist allows a continuous change of curvature across both lobes.
    profile=[(0,-1.474),(.052,-1.474),(.059,-1.474),(.062,-1.473)]
    for i in range(101):
        t=i/100
        u=.5-.5*cos(4*pi*t)
        r=.062+.059*u**.84+.008*sin(pi*t)**2
        profile.append((r,-1.472+.218*t))
    profile.extend([(.062,-1.253),(.059,-1.252),(.052,-1.252),(0,-1.252)])
    _lathe(a.part('乳白双波吊灯罩',opal),profile,112)
    _lathe(a.part('底端短杆',chrome),[(0,-1.523),(.005,-1.523),(.0063,-1.522),(.0063,-1.479),
                   (.010,-1.477),(.010,-1.473),(0,-1.473)],48)


def _drum(a):
    """A polished lacquer drum, with an integral tapered caramel vein across the step."""
    black = a.mat('黑亮漆','100e12',.183,.095,coat=.65)
    foot = a.mat('底缘防滑垫','191617',.63)
    amber = [a.mat('棕金细纹 '+str(i+1),h,.207,.22,coat=.56)
             for i,h in enumerate(('8c4829','a85c34','b97043','834021'))]
    _lathe(a.part('内收圆底',foot),[(0,0),(.146,0),(.148,.0005),(.148,.006),(0,.006)],96)
    g=a.part('黑漆鼓身 · 随形暖纹',black)
    profile=[(.13,.004),(.153,.004),(.157,.0044),(.159,.005),(.160,.0065),(.161,.010)]
    profile += [(.161,.010+i*.242/38) for i in range(1,39)]
    profile += [(.1605,.257),(.159,.262),(.156,.266),(.151,.268),(.145,.269),
                (.132,.269),(.129,.270),(.126,.273),(.125,.276),(.125,.282)]
    profile += [(.125,.282+i*.031/8) for i in range(1,9)]
    profile += [(.1253,.316),(.127,.3185),(.129,.32),(.134,.321),(.145,.323),
                (.154,.326),(.162,.330),(.169,.336),(.175,.344),(.178,.351),
                (.1796,.358),(.18,.364)]
    profile += [(.18,.364+i*.091/18) for i in range(1,19)]
    profile += [(.1798,.457),(.1791,.4586),(.178,.4595),(.176,.46),(.171,.46)]
    # Nonuniform angular sampling packs four coloured strips into a 7 mm seam.
    prev=[g.vertex((0,0,.004))]
    for k,(r,h) in enumerate(profile):
        mid=-pi/2-.4+.042*cos(h*37)+.019*sin(h*71)+.006*sin(h*173)
        hw=(.0034+.00043*sin(52*h)+.00035*cos(h*140))/r
        th=[mid-hw+b*.5*hw for b in range(4)]
        th += [mid+hw+b*(TAU-2*hw)/156 for b in range(156)]
        ring=[g.vertex((r*cos(q),r*sin(q),h)) for q in th]
        if len(prev)==1:
            g.bridge(prev,ring)
        else:
            for j in range(len(ring)):
                l=(j+1)%len(ring)
                if j<4 and k>3:
                    g.use(amber[max(0,min(3,j+a.rng.choice((-1,0,0,0,1))))])
                else:
                    g.use(black)
                g.face(prev[j],prev[l],ring[l],ring[j])
        prev=ring
    g.use(black).bridge(prev,[g.vertex((0,0,.46))])


def _sun_head(a,i,p,z,r):
    """Individually folded ray florets, spiny bracts and a spiralled disc of fertile florets."""
    u,v,z = _frame(z)
    name=f'向日葵 {i+1:02}'
    rays=[a.mat('舌状花 '+str(k+1),c,.53) for k,c in enumerate(('f2b004','ffca0c','ee9307','feb70a'))]
    disc=[a.mat('花盘 '+str(k+1),c,.64) for k,c in enumerate(('57310e','6b4112','a15e06','d28208'))]
    sepals=[a.green, a.fern, a.mat('总苞 · 橄榄绿','536921',.66)]
    _egg(a.part(name+' · 花托',a.fern),p,z,r*.48,r*.213,28,10)
    _egg(a.part(name+' · 盘心',disc[0]),p+z*(.10*r),z,.424*r,.182*r,30,12)
    for j in range(241):
        frac=sqrt((j+.34)/241)
        t=j*GOLD
        ray = u*cos(t) + v*sin(t)
        loc = p + r*(ray*.404*frac+z*(.298-.109*frac*frac))
        pet=disc[min(3,int(frac**1.65*4+a.rng.uniform(-.68,.48))) if frac>.45 else 0]
        _egg(a.part(name+' · 管状小花',pet),loc,z+ray*frac*.51,r*.027,r*.052,5,4)
    for cnt,layer in [(18,0),(15,1)]:
        for j in range(cnt):
            theta=(j+layer*.64)*TAU/cnt + a.rng.uniform(-.055,.055)
            out=u*cos(theta)+v*sin(theta)
            start=p + (out*.293+z*(.041+.046*layer))*r
            length=r*a.rng.uniform(.605,.777)
            pitch=r*a.rng.uniform(.31,.59)
            curl=r*a.rng.uniform(-.47,.12)+.125*r*layer
            _radial_petal(a.part(name+' · 金色花瓣',a.rng.choice(rays)), start,z,out,
                          length,r*a.rng.uniform(.108,.156),pitch,curl,.32,a.rng.uniform(-.59,.62),
                          rows=10,cols=6,point=.83,wave=.096)
    for j in range(19):
        t=j*GOLD
        out=u*cos(t)+v*sin(t)
        _radial_petal(a.part(name+' · 总苞',a.rng.choice(sepals)),p-z*(.193*r),z,out,
                      r*a.rng.uniform(.47,.68), r*.122, -.025*r,r*a.rng.uniform(.12,.24),
                      .35,.52,7,5,.93,.08)


def _sunflowers(a):
    a.leaf_colors()
    ivory=a.mat('哑光米色釉','e5d8bf',.49,coat=.076)
    _lathe(a.part('鼓腹陶瓶 · 内外壁',ivory),[
        (0,0),(.039,0),(.043,.0005),(.044,.001),(.0445,.003),(.0445,.005),
        (.038,.071),(.038,.075),(.04,.078),(.044,.08),(.049,.084),
        (.053,.089),(.056,.095),(.057,.100),(.057,.106),(.055,.112),
        (.052,.117),(.047,.122),(.040,.126),(.036,.128),(.034,.130),
        (.033,.133),(.034,.185),(.035,.19),(.035,.193),(.0345,.194),
        (.031,.194),(.030,.193),(.0295,.137),(.028,.127),(.028,.009),
        (.025,.007),(0,.007)],96)
    # The crowns point towards several different elevations, including one rear view.
    heads=[
        ((-.087,.004,.30),(-.74,-.72,.18),.040),
        ((-.097,-.009,.259),(.03,-.27,-1),.032),
        ((.075,-.022,.299),(.06,-.79,.65),.040),
        ((.097,.013,.346),(.13,.82,.84),.042),
        ((.127,.006,.268),(.96,.44,.25),.030)]
    arc_paths=[]
    for i,(pos,ax,r) in enumerate(heads):
        p = V(pos)
        z = V(ax).normalized()
        arc = _cut_stem(a,'向日葵 · 花茎',i,.017,.194,.021,p,z,.00378)
        arc_paths.append(arc)
        _sun_head(a,i,p,z,r)
    for i,k,tip in [(0,15,(-.024,-.004,.267)),(0,17,(-.059,.003,.375)),
                    (0,19,(-.002,.009,.311)),(2,19,(-.007,-.046,.238)),
                    (4,17,(.091,-.014,.225)),(2,14,(.116,-.028,.252)),(3,19,(.059,.047,.324))]:
        p=arc_paths[i][k]
        t=V(tip)
        left=p.lerp(t,.28)+Z*.018
        _tube(a.part('向日葵 · 叶柄',a.stem),[p,left],.0021,.0011)
        rib=_blade(a.part('向日葵 · 锯齿叶',a.rng.choice((a.fern,a.green,a.fresh))), left,t,.018,
                   (.004,.002,.014),(.32,-1,.27),roll=.39,rows=24,cols=6,serrated=11)
        _tube(a.part('向日葵 · 叶脉',a.vein),rib,.00074,.00012,5)


def _monstera_leaf(a, i, hinge, axis, across, length, pigment, flex):
    """Build two lobed half blades. Each free margin follows its own
    slit contour. Fenestrations are actual gaps in the mesh, without masks."""
    z = V(axis).normalized()
    x = V(across)
    x = (x - z*x.dot(z)).normalized()
    n = z.cross(x)
    g = a.part(f'龟背竹 · 裂叶 {i+1:02}',pigment)
    mid = a.part('叶脉 · 主脉',a.mat('叶脉黄绿','89a042',.45))
    thin = a.part('叶脉 · 分脉',a.mat('分脉绿色','648336',.49))
    def xyz(t,xr):
        u=abs(xr)
        # Heart-shaped notch, forward swept fingers, and a cupped midrib.
        width=(.299 + .259*sin(pi*(.92*t+.07))**.72)*(1-t**2.96)**.96+.0009
        advance=t-.171*sin(u*2.18)*exp(-t*6.5)+.263*u**1.23*sin(t*pi)**1.12*(1-t**1.62)
        arch=.086*sin(pi*t)**.83+(.04*u-.118*u**2+.093*xr*flex*cos(4*t))*width*2
        ripple=(.023*sin(20*t+3*xr+i)+.021*cos(7*t+2*xr))*u**2*width*1.86
        return hinge+length*(z*advance+x*(width*xr)+n*(arch+ripple))
    _tube(mid,[xyz(q/27,0)+n*.00025 for q in range(28)],length*.013,.00028,7)
    # A fourth intralaminar slit at the top ends inside the blade, a true aperture.
    for side in [-1,1]:
        cuts=[(.118,.245,.75,.014),(.282,.255,1.03,.052),(.467,.238,1.03,.074),(.661,.286,1.04,.064)]
        cuts=[(t+.013*side+.009*sin(i*3+t*10),s+.03*cos(i+t),end,w) for t,s,end,w in cuts]
        us=sorted(set([q/26 for q in range(27)]+[s for _,s,_,_ in cuts]+[.75]))
        def gap(u,c):
            t,s,end,w=c
            if s<u<end:
                return w*sqrt(max(0, (u-s)*(end-u)))*2.0/(end-s)
            return 0.
        # Shared vertices where a perforation closes eliminate coincident edges.
        cache={}
        for k in range(len(cuts)+1):
            grid=[]
            veins=[]
            for u in us:
                lo=0 if k==0 else cuts[k-1][0]+gap(u,cuts[k-1])
                hi=1 if k==len(cuts) else cuts[k][0]-gap(u,cuts[k])
                row=[]
                for j in range(11):
                    t=lo+(hi-lo)*j/10
                    key=(round(u,7),round(t,7))
                    if key not in cache:
                        cache[key]=g.vertex(xyz(t,side*u))
                    row.append(cache[key])
                grid.append(row)
                if k>0 and u<=.924:
                    mid_t=(cuts[k-1][0] + (cuts[k][0] if k<len(cuts) else .916))*.5
                    veins.append(xyz(mid_t-.044*(1-u)**1.3,side*u)+n*.00015)
            for a0,a1 in zip(grid,grid[1:]):
                if side>0:
                    g.bridge(a0,a1,False)
                else:
                    g.bridge(a1,a0,False)
            if veins:
                _tube(thin,veins,length*.0035,length*.00043,5)


def _roots(a,j,p,radius,offset=0.):
    """Pale lateral roots spiral down inside the vessel and fork into finer rootlets."""
    rng=a.rng
    for arm in range(5):
        phi=j*GOLD+arm*1.32
        def coil(t):
            spin=phi+t*(3.3+j*.43+arm*.35)*(-1 if arm%2 else 1)
            radius_now=radius*(.39+.33*t+.11*sin(9*t+arm))
            q=V((cos(spin)*radius_now,sin(spin)*radius_now,offset+.020+.017*(1-t)+.005*sin(13*t+j+arm)))
            return p.lerp(q,1-(1-t)**2)
        root=[coil(k/26) for k in range(27)]
        g=a.part('水培根 · 盘曲细根',a.mat('根系嫩芽','d5b77a',.68))
        _tube(g,root,.00116,.00024,5)
        for k in [5,10,15,20]:
            start=root[k]
            tip=start+V((rng.uniform(-.006,.006),rng.uniform(-.006,.006),rng.uniform(-.003,.010)))
            _tube(g,_bezier(start,start+.006*Z,tip-.005*Z,tip,6),.00039,.00014,4)


def _jungle(a, stair=False):
    a.fresh=a.mat('叶面 · 嫩绿','759737',.40,coat=.10)
    a.fern=a.mat('叶面 · 中绿','568828',.40,coat=.09)
    pigments = [a.mat('龟背竹 · '+str(j+1),c,.335,coat=.16)
                for j,c in enumerate(['214923','47752a','6a9728','326520','8dbd32'])]
    glass=_clear(a)
    if stair:
        # Freestanding detail of the slim ledge. The rear mounting is hidden in the video.
        for nm,z,w,d,h,c in [('悬台木芯',.010,.271,.191,.020,'a46c3e'),
                            ('悬台浅木面',.021,.272,.192,.003,'d9b78c')]:
            g=a.part(nm,a.mat(nm,c,.38))
            rings=[]
            for zv,bevel in [(z-h/2,.001),(z-h/2+.001,0),(z+h/2-.001,0),(z+h/2,.001)]:
                ring=[g.vertex(((w/2-bevel)*sx,(d/2-bevel)*sy,zv)) for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1))]
                if rings:
                    g.bridge(rings[-1],ring)
                rings.append(ring)
            g.face(*rings[0][::-1]);g.face(*rings[-1])
        _lathe(a.part('直壁水培瓶',glass),[(0,.0225),(.042,.0225),(.046,.024),(.0468,.027),
                        (.0468,.035),(.0468,.211),(.0468,.213),(.046,.214),(.0443,.214),
                        (.044,.213),(.044,.212),(.044,.039),(.044,.035),(.043,.032),(0,.032)],88)
        _water(a,[(0,.033),(.042,.033),(.0437,.035),(.0437,.139),(.043,.137),(0,.137)])
        plants=[
            ((.040,-.03,.373),(.26,-.25,-.94),(1,-.34,.15),.178,0,.77),
            ((-.046,.021,.359),(-.47,-.22,-.89),(.92,.41,-.12),.164,3,-.71),
            ((.068,.067,.380),(.58,.18,-.85),(.67,-.64,.12),.133,1,.52)]
        r=.042
        bottom=.027
    else:
        _lathe(a.part('圆腹水培瓶',glass),[
            (0,0),(.039,0),(.046,.001),(.051,.004),(.058,.012),(.063,.021),(.069,.036),
            (.073,.055),(.075,.076),(.076,.099),(.075,.126),(.072,.150),(.067,.171),(.062,.184),
            (.056,.196),(.050,.204),(.045,.209),(.044,.212),(.044,.214),(.046,.215),(.046,.216),
            (.045,.2175),(.042,.2175),(.041,.216),(.041,.211),(.043,.207),(.048,.202),(.054,.194),
            (.060,.182),(.065,.169),(.0695,.149),(.0725,.126),(.0735,.099),(.0725,.076),
            (.0705,.055),(.0665,.036),(.060,.022),(.053,.014),(.043,.010),(0,.010)],96)
        _water(a,[(0,.0104),(.042,.0104),(.052,.0143),(.0595,.0223),(.066,.036),(.070,.055),
                  (.072,.076),(.073,.099),(.0725,.116),(.071,.1146),(0,.1145)])
        plants=[
            ((-.041,.066,.424),(-.54,.19,-.81),(.73,.64,-.12),.206,2,-.64),
            ((.069,.101,.413),(.82,.403,-.26),(.48,-.77,.52),.190,3,-.86),
            ((-.034,-.012,.387),(-.43,-.15,-.84),(.9,.27,-.12),.185,1,.85),
            ((.314,.007,.362),(-.35,-.22,-.92),(.49,.86,.09),.232,4,1.08),
            ((.075,-.068,.407),(.067,-.077,-.99),(1,.052,0),.214,0,.47)]
        r=.055
        bottom=0.
    for i,(pos,ax,side,length,col,flex) in enumerate(plants):
        pos=V(pos)
        rim=V((.017*cos(i*GOLD),.018*sin(i*GOLD),.205))
        if pos.x>.23:
            rim.x=.029
        start=V((.019*sin(i*GOLD),.018*cos(i*GOLD),bottom+.037+i*.006))
        bend=V((pos.x*.36,pos.y*.40,.008 if pos.x>.23 else .042))
        path=_bezier(start,start+Z*.06,rim-(pos-rim)*.12,rim,13)
        path.extend(_bezier(rim,rim+(pos-rim)*.28,pos-bend,pos,18)[1:])
        _tube(a.part('叶柄 · 鲜枝',a.fern),path,.0054*(.83 if stair else 1.),.00252,9)
        _egg(a.part('叶柄 · 关节',a.fresh),pos,V(ax),.0047,.006,10,6)
        _monstera_leaf(a,i,pos,ax,side,length,pigments[col],flex)
        _roots(a,i,start,r,bottom)


def _needle_uv(mesh):
    """Assign each five-vertex folded needle its own UV island, without
    feeding hundreds of thousands of tiny disconnected charts to the packer."""
    import numpy as np
    count=len(mesh.vertices)//5
    assert count*5==len(mesh.vertices) and count*12==len(mesh.loops)
    rows=ceil(sqrt(count/5))
    columns=ceil(count/rows)
    pattern=np.array(((.5,.04),(.07,.58),(.5,.96),(.93,.58),(.5,.59)),dtype=np.float32)
    coord=pattern[[0,1,4,1,2,4,2,3,4,3,0,4]]
    islands=np.arange(count,dtype=np.int32)
    offset=np.stack([islands%columns,islands//columns],axis=-1)
    uv=(offset[:,None,:]+coord[None,:,:])/(columns,rows)
    layer=mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',uv.astype(np.float32).ravel())


def _spray(g, path, palette, rng, count, size):
    """Individually folded, tapered spruce needles in a phyllotactic helix."""
    m=len(path)-1
    a,b,z=_frame(path[1]-path[0])
    base_idx=rng.choice([0,0,1,1,2])
    for j in range(count):
        f=(j+rng.random())/count
        k=min(m-1,int(f*m))
        p=path[k].lerp(path[k+1],f*m-k)
        z=(path[k+1]-path[k]).normalized()
        a=(a-z*a.dot(z)).normalized()
        b=z.cross(a)
        th=j*GOLD+rng.uniform(-.28,.28)
        ray=a*cos(th)+b*sin(th)
        side=z.cross(ray)
        length=size*(.72+.47*rng.random())*(1-.3*f**4)
        w=length*rng.uniform(.052,.094)
        axis=(z*(.42+.66*f)+ray*rng.uniform(.70,1.18)+Z*.085).normalized()
        q=p+axis*length*.55
        tip=p+axis*length+z*length*.141
        a0=g.vertex(p)
        a1=g.vertex(q-side*w)
        a2=g.vertex(tip)
        a3=g.vertex(q+side*w)
        a4=g.vertex(q+.55*w*ray)
        g.use(palette[min(4,base_idx+int(f*1.22)+(rng.random()<.17))])
        g.face(a0,a1,a4);g.face(a1,a2,a4)
        g.face(a2,a3,a4);g.face(a3,a0,a4)


def _snowflake(g,p,ang,r):
    """Six-point silver filigree with secondary barbs, oriented away from its branch."""
    u=V((-sin(ang),cos(ang),0))
    for i in range(6):
        phi=i*pi/3
        d=Z*cos(phi)+u*sin(phi)
        tangent=u*cos(phi)-Z*sin(phi)
        _tube(g,[p,p+d*r],.0011,.00056,5)
        for sign in (-1,1):
            for f in (.47,.71):
                q=p+d*r*f
                _tube(g,[q,q+(d+tangent*sign)*r*.23],.00068,.00037,4)
    _egg(g,p,Z,.0026,.0026,7,4)


def _fir(a):
    """Freestanding, seasonally removable conifer, with a disconnectable light string."""
    rng=a.rng
    bark=a.mat('树干 · 棕褐','453526',.81)
    brushed=a.mat('树架 · 墨绿金属','242a27',.34,.48)
    cable=a.mat('灯线 · 墨绿','1e3427',.47)
    foliage=[a.mat('针叶 '+str(i+1), col,.42,coat=.04) for i,col in enumerate(
        ['123327','184534','20503b','315f42','4d7746'])]
    silver=a.mat('挂饰 · 银','e4e8eb',.234,.79)
    frost=a.mat('挂饰 · 霜银','e9e7df',.345,.33)
    bulbs=[a.mat('暖灯珠 '+str(i+1),c,.22,emit=e) for i,(c,e) in enumerate(
        [('ffcd7f',29.),('ffd996',37.),('ffebc4',24.)])]
    _lathe(a.part('支架 · 主轴',brushed),[(0,0),(.042,0),(.044,.004),(.044,.119),(.043,.123),(0,.123)],40)
    support=a.part('支架 · 四脚',brushed)
    for k in range(4):
        ax=V((cos(k*pi/2+.42),sin(k*pi/2+.42),0))
        foot=ax*.31
        _tube(support,[.11*Z,foot*.76+.034*Z,foot+.015*Z],.013,.011,9)
        _lathe(support,[(0,0),(.019,0),(.019,.009),(.018,.015),(0,.015)],16,foot)
    _lathe(a.part('树干',bark),[(0,.069),(.029,.069),(.028,.47),(.020,1.19),(.006,1.94),(0,1.94)],16)
    hang_points=[]
    for tier in range(17):
        t=tier/16
        num=round(11-5*t)
        h=.215+t*1.606
        reach=.464*(1-t)**.76+.047
        wood=a.part(f'第 {tier+1:02} 层 · 枝干',bark)
        leaves=a.part(f'第 {tier+1:02} 层 · 针叶',foliage[0])
        for j in range(num):
            phi=TAU*j/num+GOLD*tier+rng.uniform(-.127,.127)
            rad=V((cos(phi),sin(phi),0))
            tan=Z.cross(rad)
            p=Z*(h+rng.uniform(-.028,.028))
            ln=reach*rng.uniform(.88,1.05)
            rise=rng.uniform(-.084,.035)+.08*t-.055*(1-t)**4
            drift=rng.uniform(-.092,.092)*ln
            tip=p+rad*ln+tan*drift+Z*rise
            branch=_bezier(p,p+ln*rad*.33+Z*(.07*t-.035),tip-.24*ln*rad-.040*Z,tip,16)
            _tube(wood,branch,.0064*(1-.53*t),.00083,6)
            _spray(leaves,branch[4:],foliage,rng,int(ln*185+16),.031)
            for ri in range(3,16,2):
                origin=branch[ri]
                for sign in (-1,1):
                    v=((ri/16))
                    w=ln*(.31-.15*v)+.026
                    tangent=tan*sign*rng.uniform(.61,.89)
                    direction=rad*rng.uniform(.44,.82)+tangent+Z*rng.uniform(-.5,.77)
                    end=origin+w*direction
                    path=_bezier(origin,origin+direction*w*.26,end-rad*.020-Z*.017,end,6)
                    _tube(wood,path,.00171,.00066,5)
                    _spray(leaves,path,foliage,rng,int(29+271*w),.032)
                    if ri in (5,9,13):
                        # A second tier of fine sprays fills the inner crown without
                        # placing an opaque backing behind the needles.
                        start=path[3]
                        d=(direction*.31+rad*.25-tangent*.38+Z*rng.uniform(.29,.79))
                        fork=_bezier(start,start+d*.012,start+d*.052,start+d*.079,4)
                        _tube(wood,fork,.00119,.00055,4)
                        _spray(leaves,fork,foliage,rng,31,.028)
            if tier>=1 and tier<16:
                hang_points.append((phi,branch[rng.randrange(12,17)]))
    spine=_bezier((0,0,1.72),(.006,.002,1.88),(.027,0,1.94),(.09,.004,2.016),10)
    _tube(a.part('树冠 · 斜枝',bark),spine,.0085,.001,7)
    _spray(a.part('树冠 · 新叶',foliage[1]),spine,foliage,rng,147,.030)
    for k in range(24):
        p=spine[rng.randint(6,9)]
        v=V((rng.uniform(.041,.132),rng.uniform(-.047,.047),rng.uniform(.105,.175)))
        _tube(a.part('树冠 · 银色细枝',silver if k%2 else frost),
              _bezier(p,p+v*.37,p+v*.70+Z*.021,p+v,7),.00153,.00027,4)

    # Individual faceted icicles are suspended at actual branch points.
    for j,(phi,p) in enumerate(hang_points):
        if rng.random()<.31:
            continue
        g=a.part('挂饰 · 银丝',silver)
        ln=min(rng.uniform(.097,.305),p.z-.055)
        _tube(g,[p,p-Z*(ln*.23)],.00054,.00038,4)
        if j%5==0:
            _snowflake(a.part('挂饰 · 雪花',frost),p-Z*(ln*.23+.029),phi,rng.uniform(.026,.039))
        else:
            g=a.part('挂饰 · 垂挂冰晶',silver)
            prev=[]
            for k in range(24):
                t=k/23
                z=ln*(.225+.775*t)
                rr=(.0029+.00235*(k%2))*(1-.60*t**4)
                cv=p+V((.001*sin(13*t),.0005*cos(12*t),-z))
                ring=[g.vertex(cv+V((rr*cos(theta),rr*sin(theta),0))) for theta in
                      (TAU*n/4 + 3*pi*t + phi for n in range(4))]
                if prev:
                    g.use(silver if k%3 else frost).bridge(ring,prev)
                else:
                    g.face(*ring)
                prev=ring
            g.face(*prev[::-1])
    # The cable is a continuous, gently sagging helix. Bulbs sit at actual stations.
    points=[]
    for j in range(630):
        t=j/629
        phi=TAU*13.5*t+.33
        height=.18+1.683*t+.037*sin(2.58*phi)+.021*cos(7.38*phi)+rng.uniform(-.018,.018)
        r=(.433*(1-t)**.76+.050)+.025*cos(7*phi)+.018*sin(9*phi)+rng.uniform(-.033,.033)
        points.append(V((cos(phi)*r,sin(phi)*r,height)))
    _tube(a.part('灯串 · 绝缘导线',cable),points,.00104,n=4)
    for k,p in enumerate(points):
        if rng.random()<.16:
            continue
        d=V((p.x,p.y,rng.uniform(-.08,.08))).normalized()
        g=a.part('灯串 · 暖白微灯',rng.choice(bulbs))
        _egg(g,p+d*.0032,d,.00335,.00445,6,4)

