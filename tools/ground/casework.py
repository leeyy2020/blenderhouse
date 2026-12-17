"""Editable ground-floor millwork and art for the villa.

Use build("G003") in an existing scene. Dimensions in metres, -Y is the viewing
side. Each component has its own local origin. Exposes only meshes and vanilla
Principled materials. No scene, camera, render or export settings are changed.
"""
from pathlib import Path
from math import pi, sin, cos, radians
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
TAU = 2*pi


def _linear(code):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055)**2.4
    return tuple(channel(int(code[i:i+2], 16) / 255) for i in (0, 2, 4))


def _finish(name, color, rough=.42, metal=.0, *, alpha=1., transmission=0.,
            shine=0., emission=0., texture=None):
    name = "CW · " + name
    old = bpy.data.materials.get(name)
    if old is not None:
        return old
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*_linear(color), alpha)
    mat.metallic = metal
    mat.roughness = rough
    tree = mat.node_tree
    p = tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*_linear(color), 1.)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if name.endswith('画芯'):
        p.inputs['Specular IOR Level'].default_value = .18
    p.inputs["Alpha"].default_value = alpha
    p.inputs["Transmission Weight"].default_value = transmission
    p.inputs["Coat Weight"].default_value = shine
    p.inputs["Coat Roughness"].default_value = .145
    if alpha < 1:
        mat.surface_render_method = 'BLENDED'
        mat.use_transparency_overlap = False
    if emission:
        p.inputs["Emission Color"].default_value = (*_linear(color), 1.)
        p.inputs["Emission Strength"].default_value = emission
    if texture:
        image = bpy.data.images.load(str(texture), check_existing=True)
        if not image.packed_file:
            image.pack()
        t = tree.nodes.new('ShaderNodeTexImage')
        t.location = (-495, 270)
        t.image = image
        t.extension = 'EXTEND'
        tree.links.new(t.outputs['Color'], p.inputs['Base Color'])
    return mat


def _source(code):
    return ROOT / 'references' / code / 'generated' / (code + '-01.png')


def _uv(obj, img_w, img_h, px, grain=False):
    """Map the front of the print directly to the recorded picture inset.
    The side returns of wood boards follow their own principal axes.
    """
    me = obj.data
    uv = me.uv_layers.new(name='原片取样')
    dims = [max(2*abs(v.co[i]) for v in me.vertices) for i in range(3)]
    x0, y0, x1, y1 = px
    for poly in me.polygons:
        axes = (0, 2)
        if grain:
            n = max(range(3), key=lambda j: abs(poly.normal[j]))
            axes = sorted((i for i in range(3) if i != n),
                          key=lambda i: -dims[i])
        for l in poly.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co
            a, b = (v[i] / dims[i] + .5 for i in axes)
            uv.data[l].uv = ((x0 + a*(x1-x0)) / img_w, 1-(y1 - b*(y1-y0)) / img_h)


def _part(name, loc, verts, faces, materials, *, bevel=0, seg=3, smooth=False,
          slots=None, rotation=None):
    """Finish one (possibly multi-part) mesh with physical bevels for GLB too."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for mat in materials:
        me.materials.append(mat)
    if slots:
        for f, i in zip(me.polygons, slots):
            f.material_index = i
    if bevel:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.normal_update()
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg,
                         profile=.5, affect='EDGES', clamp_overlap=True, material=-1)
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
    me.update()
    if smooth or bevel:
        # Normalise averaged normals at the small bevels; large flat panels
        # and end caps keep their exact normals even at a grazing angle.
        normals = [Vector((0, 0, 0)) for _ in me.vertices]
        for p in me.polygons:
            p.use_smooth = True
            if bevel:
                n = p.normal * (p.area ** .64)
                for vi in p.vertices:
                    normals[vi] += n
        if bevel:
            me.normals_split_custom_set_from_vertices([n.normalized() for n in normals])
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if rotation:
        obj.rotation_euler = rotation
    obj['部件归属'] = name[:4]
    return obj


_CUBE_FACES = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
_SIGNS = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
          (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]


def _blocks(name, loc, blocks, bevel=.001, rotation=None, seg=3):
    """A single editable mesh for inseparable subparts, e.g. a binding and pages."""
    mats, faces, verts, slots = [], [], [], []
    for pos, dims, mat in blocks:
        if mat not in mats:
            mats.append(mat)
        k = len(verts)
        verts.extend([tuple(pos[i] + dims[i]*s[i]*.5 for i in range(3)) for s in _SIGNS])
        faces.extend([tuple(k+v for v in f) for f in _CUBE_FACES])
        slots.extend([mats.index(mat)]*6)
    return _part(name, loc, verts, faces, mats, slots=slots, bevel=bevel,
                 rotation=rotation, seg=seg)


def _box(name, loc, dims, mat, bevel=.0014, rotation=None, seg=3):
    return _blocks(name, loc, [((0,0,0),dims,mat)], min(bevel, min(dims)*.43), rotation, seg)


def _lathe(name, loc, profile, mat, axis='Z', n=48):
    """Solid of revolution. Profile runs from lower end to upper end."""
    rot = {'X': Matrix.Rotation(pi/2,3,'Y'), 'Y': Matrix.Rotation(-pi/2,3,'X'),
           'Z': Matrix.Identity(3)}[axis]
    verts, faces = [], []
    for j, (h,r) in enumerate(profile):
        for i in range(n):
            theta = TAU*i/n
            verts.append(rot @ Vector((r*cos(theta), r*sin(theta), h)))
            if j:
                a = (j-1)*n+i
                b = (j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    top = n*(len(profile)-1)
    faces.extend((tuple(reversed(range(n))),tuple(range(top,top+n))))
    obj = _part(name, loc, verts, faces, [mat], smooth=True)
    for f in obj.data.polygons[-2:]:
        f.use_smooth = False
    return obj


def _rod(name, loc, radius, length, mat, axis='Z', n=36, lip=.0008):
    d = length*.5
    r = radius
    e = min(lip, radius*.33, length*.33)
    return _lathe(name, loc, [(-d,r-e),(-d+.3*e,r-.3*e),(-d+e,r),
                            (d-e,r),(d-.3*e,r-.3*e),(d,r-e)], mat, axis, n)


def _glass(name='画框防眩玻璃', alpha=.014, trans=.62):
    return _finish(name, 'ecf6f5', .087, alpha=alpha, transmission=trans)


def _frame(code):
    """Rebated mitered rails, backing, physical photo, angled mat and glazing.
    Pivot is the middle of the bottom back edge. All prints face -Y.
    """
    settings = {
        'G005': (.322,.410,.029,.0065,.310,.398, '哑黑铝', '252326',
                 _source('G005'), (1122,1402), (117,130,995,1271)),
        'G038': (.316,.399,.027,.012,.185,.227, '胡桃细框', '502d20',
                 _source('G038'), (1122,1402), (296,338,820,1016)),
        'G058': (.452,.562,.021,.011,.291,.388, '橡木细框', '9d7450',
                 ROOT/'references/G058/02m20s.png', (115,147), (29,34,89,118))
    }
    w,h,dep,t,iw,ih,label,color,path,pixels,rect = settings[code]
    trim = _finish(label,color,.33,.47 if code=='G005' else .0)
    back = _finish('纤维背板','8c7761',.68)
    matt = _finish('暖白卡纸','f5eee1',.78)
    art = _finish(code+' 画芯','ffffff',.67,texture=path)
    base = code + ' · '
    # Rail coordinates are in a common frame for precise 45° mitres.
    outer = [(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)]
    inner = [(-w/2+t,t),(w/2-t,t),(w/2-t,h-t),(-w/2+t,h-t)]
    for i,edge in enumerate(('下','右','上','左')):
        j=(i+1)%4
        quad=(outer[i],outer[j],inner[j],inner[i])
        v=[(x,y,z) for y in (0,-dep) for x,z in quad]
        _part(base+edge+'框 · 斜接', (0,0,0), v, _CUBE_FACES,[trim],bevel=.00058)
    _box(base+'背板', (0,-.0034,h/2), (w-2*t,.0056,h-2*t), back,.0004)
    # The swan print runs to the rail. The other two have a visible bevel-cut mat.
    art_y = -dep+.0085
    if code!='G005':
        outer_w, outer_h = w-2*t,h-2*t
        v=[]
        for y,wd,ht in [(art_y,outer_w,outer_h),(art_y-.002,outer_w,outer_h),
                        (art_y-.002,iw+.003,ih+.003),(art_y,iw,ih)]:
            v.extend([(a*wd*.5,y,h*.5+b*ht*.5) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))])
        f=[]
        for ring in range(4):
            for i in range(4):
                a,b = ring*4,(ring+1)%4*4
                j=(i+1)%4
                f.append((a+i,a+j,b+j,b+i))
        _part(base+'卡纸 · 斜切窗', (0,0,0), v, f,[matt],bevel=.00012,seg=2)
    card_w,card_h = min(w-2*t,iw+.004),min(h-2*t,ih+.004)
    card = _box(base+'画芯', (0,art_y+.00046,h/2), (card_w,.0008,card_h), art,0.)
    _uv(card, *pixels, rect)
    _box(base+'玻璃', (0,-dep+.004,h/2), (w-2*t,.002,h-2*t), _glass(), .00024)
    # Hidden rebated strip between back board and art.
    gap = dep-.0085-.00086-.0062
    _box(base+'画托', (0,-.0062-gap/2,h/2), (w-2*t,gap,h-2*t), matt,.0003)


def _entry():
    white = _finish('玄关 · 暖白烤漆','eeeae0',.35,shine=.085)
    inside = _finish('玄关 · 桦灰内板','c9c2b4',.54)
    groove = _finish('暖灰拉槽','afa897',.38,.38)
    shadow = _finish('黑灰衬底','393432',.67)
    charcoal = _finish('玄关 · 炭色板','25242b',.33,shine=.12)
    cap = _finish('玄关 · 乌黑台面','201e23',.26,shine=.22)
    p = 'G003 · '
    # 960 mm / two equal columns, the channel's top lip aligns with G004.
    cx=.21
    _box(p+'暗踢脚',(cx,.015,.009),(.954,.366,.018),shadow)
    _box(p+'背板',(cx,.193,1.349),(.96,.014,2.662),inside)
    for x,label in ((-.261,'左'),(.21,'中'),(.681,'右')):
        _box(p+label+'侧板',(x,.017,1.349),(.018,.338,2.662),white)
    for i,z in enumerate((.027,.336,.653,.963,1.034,1.41,1.83,2.25,2.671)):
        _blocks(p+f'内层板 {i+1:02d}',(cx,.009,z),
                [((a,0,0),(.453,.352,.018),inside) for a in (-.2355,.2355)])
    # Channel is formed by its own profile, not a stripe in the door material.
    _blocks(p+'贯通暗拉槽',(cx,-.171,.992),[
        ((0,.003,0),(.96,.006,.046),groove),
        ((0,-.006,.021),(.96,.015,.004),groove),
        ((0,-.006,-.021),(.96,.015,.004),groove)],.0006)
    for x,label in ((-.030,'左'),(.450,'右')):
        for a,b,where in ((.015,.979,'下'),(1.005,2.673,'上')):
            _box(p+label+where+'门板',(x,-.19,(a+b)/2),(.476,.020,b-a),white,.0018)
    p='G004 · '
    _box(p+'壁龛矮柜',( -.48,.010,.498),(.420,.375,.964),charcoal,.0018)
    _box(p+'下沿阴角',(-.48,.017,.008),(.415,.351,.016),shadow,.001)
    _box(p+'无拉手前板',(-.48,-.189,.492),(.416,.021,.951),charcoal,.0016)
    _box(p+'薄台面',(-.48,0,.990),(.42,.40,.020),cap,.00165)


def _coffee():
    p='G040 · '
    case = _finish('餐边 · 羊绒灰','d6cec2',.43,shine=.07)
    back = _finish('餐边 · 细砂背板','cbbfb1',.55)
    work = _finish('餐边 · 暖白台面','ece5dd',.265,shine=.15)
    rail = _finish('型材 · 浅香槟','b2a495',.31,.57)
    led = _finish('柜内 · 线形灯','ffbe73',.25,emission=28.)
    recess = _finish('柜内阴缝','645646',.60)
    _box(p+'背板',(0,.254,.990),(1.260,.022,1.980),back)
    for x,side in ((-.611,'左'),(.611,'右')):
        _box(p+side+'侧封板',(x,-.011,.99),(.038,.508,1.980),case,.0013)
    _box(p+'顶封板',(0,-.010,1.961),(1.184,.506,.038),case,.0012)
    _box(p+'悬挑层板',(0,.089,1.516),(1.184,.308,.038),case,.0014)
    for y,z,label in ((.174,1.942,'顶板'),(.140,1.497,'层板')):
        _box(p+label+'灯槽',(0,y,z-.003),(1.159,.026,.006),rail,.0008)
        _box(p+label+'暖光条',(0,y,z-.008),(1.146,.017,.006),led,.001)
        # A thin forward-facing diffuser is visible even from above the countertop.
        _box(p+label+'灯槽扩散面',(0,y-.012,z-.008),(1.14,.005,.012),led,.001)
    _box(p+'操作台面',(0,-.011,.888),(1.184,.508,.024),work,.002)
    _box(p+'内收踢脚',(0,.009,.052),(1.184,.456,.104),case,.0012)
    _box(p+'暗拉槽',(0,-.23,.865),(1.183,.015,.022),rail)
    _box(p+'底板',(0,.001,.113),(1.184,.476,.018),back)
    for x in (-.197,.197):
        _box(p+'中侧板',(x,.001,.489),(.016,.476,.733),back)
    _box(p+'层板',(0,0,.471),(1.184,.475,.018),back)
    _box(p+'门缝衬板',(0,-.239,.479),(1.184,.003,.750),recess,.0005)
    for i,x in enumerate((-.394,0,.394)):
        _box(p+f'下柜平开门 {i+1}',(x,-.253,.481),(.391,.022,.744),case,.0016)


def _trough(name, length, z, outer, inner, span, mat, n=52):
    """Open-ended curved extrusion along X with real thickness."""
    section = [(outer*sin(a),-outer*cos(a)) for a in (-span+2*span*i/n for i in range(n+1))]
    section += [(inner*sin(a),-inner*cos(a)) for a in (span-2*span*i/n for i in range(n+1))]
    k=len(section)
    verts=[(x,y,h) for x in (-length/2,length/2) for y,h in section]
    faces=[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]
    for i in range(n):
        q=(i,i+1,k-i-2,k-i-1)
        faces.extend([tuple(reversed(q)),tuple(a+k for a in q)])
    ob=_part(name,(0,0,z),verts,faces,[mat])
    for i in list(range(n))+list(range(n+1,2*n+1)):
        ob.data.polygons[i].use_smooth=True
    return ob


def _pendant():
    p='G021 · '
    steel=_finish('抛光镍','e9e5dd',.17,.94,shine=.18)
    body=_finish('暖银拉丝','d6c7b1',.295,.81)
    edge=_finish('玻璃抛光切边','e2efee',.12,.18,alpha=.55,transmission=.30)
    black=_finish('编织吊线','252323',.53)
    glow=_finish('餐桌 · 乳白发光管','ffdda2',.29,emission=3.4)
    glass=_glass('餐吊灯 · 热弯弧罩',.145,.32)
    z=-1.100
    _box(p+'长形顶盘',(0,0,-.021),(.436,.070,.037),body,.0048,seg=6)
    _box(p+'顶盘背座',(0,0,-.0015),(.415,.058,.003),steel,.0007)
    _box(p+'嵌入底片',(0,0,-.0398),(.406,.055,.0016),steel,.00055)
    for sign,side in ((-1,'左'),(1,'右')):
        x=.182*sign
        _lathe(p+side+'线锁',(x,0,-.040),[
            (-.018,.005),(-.017,.006),(-.008,.006),(-.007,.009),
            (-.005,.010),(-.001,.010),(.000,.009)],steel)
        _rod(p+side+'垂直吊线',(x,0,(-.057+z+.108)/2),.00165,
             -.057-(z+.108),black,n=20)
        _lathe(p+side+'吊杆与锁头',(x,0,z),[
            (.014,.008),(.023,.008),(.024,.010),(.032,.010),
            (.033,.012),(.046,.012),(.047,.017),(.049,.018),
            (.066,.018),(.067,.017),(.068,.011),(.102,.011),(.105,.010),(.109,.004)],steel)
        _box(p+side+'横向吊夹',(x,0,z+.042),(.037,.124,.007),body,.002)
        for offset in (-.052,.052):
            _box(p+side+'罩沿卡扣',(x,offset,z+.026),(.032,.007,.029),steel,.002)
            _rod(p+side+'紧固件',(x,offset,z+.046),.004,.003,steel)
        # The pole extends past the shade, terminating in domed chrome caps.
        profile=[(-.030,.018),(-.029,.019),(-.006,.019),(-.005,.018),
                 (-.004,.018),(-.003,.019),(0,.019),(.005,.0183),
                 (.010,.0161),(.014,.0129),(.017,.008),(.0185,.0043),(.019,.00055)]
        if sign<0:
            profile=[(-h,r) for h,r in reversed(profile)]
        _lathe(p+side+'球面端盖',(.521*sign,0,z),profile,steel,'X',56)
        _rod(p+side+'端盖分隔圈',(.517*sign,0,z),.01915,.0018,black,'X')
    _rod(p+'长轴外壳',(0,0,z),.018,.989,body,'X',64)
    _trough(p+'暖光扩散带',.968,z,.0185,.0177,radians(72),glow,36)
    _trough(p+'透明弧罩',.980,z,.056,.053,radians(111),glass)
    for sign in (-1,1):
        ob=_trough(p+'端面抛光边',.00125,z,.0561,.05295,radians(111),edge)
        ob.location.x=sign*.4904
        _rod(p+'卷边饰线',(0,sign*.05088,z+.01955),.0019,.98,edge,'X',16)


def _book(loc, dims, color, idx, page, gild, band, angle=0, flat=False):
    """A single closed book with two boards, spine, page block and stamped rules.
    The spine faces -Y. All volumes remain individually selectable."""
    w,d,h=dims
    b=.00155
    front=-d/2
    blocks=[((0,b*.7,0),(w-2*b,d-.006,h-.005),page),
            ((0,front+.0012,0),(w,.0024,h),color)]
    for a in (-1,1):
        blocks.append(((a*(w/2-b/2),.0012,0),(b,d-.0024,h),color))
    if idx%4==0:
        blocks.append(((0,front-.00024,-.34*h),(w*.985,.00048,.29*h),band))
    if idx%3!=1:
        for v in (-.396,.409):
            blocks.append(((0,front-.00024,v*h),(.81*w,.00048,.0017),gild))
    if idx%3==1 or idx%5==0:
        # Tiny straight binder marks keep distant volumes legible and avoid fake titles.
        for i in range(3):
            blocks.append(((0,front-.00024,.261*h-i*.0055),
                           ((.69,.48,.60)[i]*w,.00048,.00145),band))
    elif idx%4==2:
        blocks.append(((0,front-.00024,.29*h),(.76*w,.00048,.051),page))
        for i in range(3):
            blocks.append(((0,front-.00059,.334*h-.0055*i),(.45*w,.0002,.0015),color))
    return _blocks('G057 · 装帧书册 %02d'%idx,loc,blocks,.00027,
                   (0,pi/2 if flat else angle,0),seg=2)


def _bookshelf():
    import botanical
    oak=_finish('原木 · 书架','cfac88',.52,texture=_source('G057'))
    back=_finish('原木 · 书架背板','bc946e',.58)
    paper=_finish('书页 · 米白','e7d7bd',.72)
    foil=_finish('装帧 · 金箔','d5af6f',.365,.58)
    cloth=[_finish('装帧 · '+hexcode,hexcode,.59) for hexcode in (
        'ebe2d6','575459','c9b8ab','b1a49c','94413d','cdbda3','302c30',
        '926447','a98540','20222d','292e39','556d7d','9e2433','e5b7a4',
        'd94633','a99480','a57c52','b19140','2d3b4e','cebea2','b9a892')]
    p='G057 · '
    def wood(name,loc,dims):
        board=_box(p+name,loc,dims,oak,.00145)
        # Take the thin horizontal strip of real grain from the upper shelf edge.
        _uv(board,1448,1086,(168,169,1216,180),True)
    wood('顶板',(0,0,.688),(.90,.310,.024))
    wood('底板',(0,0,.011),(.90,.310,.022))
    for x,n in ((-.438,'左'),(0,'中'),(.438,'右')):
        wood(n+'竖板',(x,-.003,.349),(.024 if x else .018,.304,.654))
    for x,n in ((-.2175,'左'),(.2175,'右')):
        wood(n+'层板',(x,-.003,.347),(.417,.304,.018))
    _box(p+'背板',(0,.152,.349),(.90,.006,.654),back,.0008)
    rng=random.Random(57)
    idx=0
    rows=[
        # board Z, left edge, cover palette, tilt in degrees
        (.356,-.418,[0,1,2,0,4,5,6,7,8,1,0,6],0),
        (.356,.014,[9,6,10,11,12,13,14,1,15,2],-10),
        (.022,-.419,[5,0,9,11,1,3,0,17,0,7,6],-4),
        (.022,.019,[1,8,19,5,9,10,2,0,18,16,9,6],-8)]
    for z,left,colors,deg in rows:
        for i,c in enumerate(colors):
            w=rng.uniform(.018,.034)
            h=rng.uniform(.228,.298)
            if i==4 and z>.1 and left<0:
                w,h=.055,.257
            d=min(.238,max(.17,h*.765))
            angle=radians(deg if (i<8 or left<0) else max(deg,-2))
            # The entire row leans coherently. Recalculate lower edge for contact.
            if i==0:
                left += h*abs(sin(angle))+.008
            x=left+w/2+sin(angle)*h/2
            idx+=1
            _book((x,-.131+d/2+rng.uniform(-.012,.007),z+(h*cos(angle)+abs(sin(angle))*w)/2),
                  (w,d,h),cloth[c],idx,paper,foil,cloth[0 if c in (4,6,9,10,11,12,14,18) else 4],angle)
            left += w/cos(angle)+.0015
    height=.700
    for w,d,h,c in ((.027,.193,.237,0),(.016,.184,.214,2),(.021,.175,.204,0)):
        idx+=1
        _book((-.305+rng.uniform(-.006,.008),-.015,height+w/2),
              (w,d,h),cloth[c],idx,paper,foil,cloth[1],flat=True)
        height+=w
    before=set(bpy.context.scene.objects)
    _frame('G058')
    transform=(Matrix.Translation((.110,.060,.700)) @ Matrix.Rotation(radians(-9),4,'X'))
    bpy.context.view_layer.update()
    for obj in set(bpy.context.scene.objects)-before:
        obj.matrix_world=transform @ obj.matrix_world
    # Same shape as the entrance vase. Smaller bouquet placed on the pile of books.
    flowers=botanical.build('G059')
    bpy.context.view_layer.update()
    place=Matrix.Translation((-.295,-.015,height)) @ Matrix.Scale(1.22,4)
    for obj in flowers:
        obj.matrix_world=place @ obj.matrix_world


def _appliance_frame(name, loc, dims, aperture, mat):
    """Continuous metal or glass surround with a real rectangular cut-out."""
    w,d,h=dims
    ox,oz,iw,ih=aperture
    verts=[]
    for y,wd,ht,x,z in ((d/2,w,h,0,0),(-d/2,w,h,0,0),
                        (-d/2,iw,ih,ox,oz),(d/2,iw,ih,ox,oz)):
        verts.extend([(x+a*wd/2,y,z+b*ht/2) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))])
    faces=[]
    for k in range(4):
        a,b=k*4,(k+1)%4*4
        for i in range(4):
            j=(i+1)%4
            faces.append((a+i,a+j,b+j,b+i))
    return _part(name,loc,verts,faces,[mat],bevel=.0017,seg=4)


def _oven(label,x,z,w,h,steel,black,glass):
    p='G028 · '+label
    liner=_finish('厨电 · 内胆','242123',.33,.64)
    lamp=_finish('厨电 · 暖光','ffb766',.35,emission=4.8)
    led=_finish('厨电 · 冷光','b9d6f4',.26,emission=.95)
    _appliance_frame(p+'正面',(x,-.301,z),(w,.048,h),(0,0,.605*w,.475*h),black)
    _box(p+'内胆',(x,-.212,z),(.74*w,.071,h*.62),liner)
    _box(p+'透视窗',(x,-.318,z),(.605*w-.0007,.006,.475*h-.0005),glass,.001)
    # Rack, warm lamps and dark cavity remain visible from the opening.
    _blocks(p+'烤架',(x,-.274,z-.151*h),
            [((0,y,0),(.61*w,.003,.003),steel) for y in (-.026,-.013,.0,.013,.026)] +
            [((dx,0,0),(.003,.061,.003),steel) for dx in (-w*.22,0,w*.22)],.0008)
    if label=='下层':
        for dx in (-.079,.079):
            _rod(p+'内灯',(x+dx,-.273,z+.211*h),.019,.008,lamp,'Z',20)
    # The original shows a slim horizontal pull close to each door's lower edge.
    _blocks(p+'拉手',(x,-.353,z-h*.316),[
        ((0,0,0),(w-.030,.015,.027),steel),
        ((.428*w,.017,0),(.016,.024,.017),steel),
        ((-.428*w,.017,0),(.016,.024,.017),steel)],.0018,seg=4)
    _box(p+'触控窗',(x+.165,-.3258,z+h*.392),(.087,.002,.032),liner,.0006)
    _blocks(p+'状态灯',(x+.166,-.327,z+h*.392),
            [((j*.009,0,0),(.003,.0007,.006),led) for j in range(-2,3)],.00026)


def _fridge(cx):
    p='G027 · '
    front=_finish('厨电 · 石墨镜面','16161a',.19,.46,shine=.36)
    liner=_finish('厨电 · 深色凹槽','17181c',.43)
    steel=_finish('厨电 · 深钢','585651',.26,.71)
    display=_finish('厨电 · 显示','c8d4cf',.39,.19,emission=.49)
    x=cx-.274
    _appliance_frame(p+'左门与取水口',(x,-.283,.97),(.401,.079,1.756),
                     (-.028,.034,.139,.236),front)
    _box(p+'右门',(cx+.2025,-.283,.97),(.540,.079,1.756),front,.0024,seg=4)
    _box(p+'暗把手',(cx-.070,-.314,.970),(.008,.006,1.740),liner)
    _box(p+'取水口底板',(x-.028,-.243,1.004),(.144,.009,.240),liner)
    _box(p+'出水挡片',(x-.028,-.262,1.011),(.060,.011,.112),steel,.005)
    _rod(p+'出水头',(x-.028,-.296,1.099),.011,.049,steel)
    _blocks(p+'沥水盘',(x-.028,-.287,.886),
            [((0,0,.001),(.138,.076,.004),liner)]+[
            ((j*.010,0,.004),(.003,.068,.002),steel) for j in range(-6,7)],.00067)
    _blocks(p+'触控灯列',(x+.062,-.3233,1.603),
            [((0,0,.089),(.005,.001,.03),display)]+[
             ((0,0,.065-j*.019),(.008+(j%3)*.003,.001,.002),display)
             for j in range(10)],.0003,seg=2)


def _hob_burner(side,x,y,z,iron,steel):
    p='G031 · '+side+'灶'
    brass=_finish('炉芯 · 硬黄铜','a7804f',.31,.73)
    _lathe(p+'炉座',(x,y,z),[(0,.113),(.001,.118),(.005,.119),(.007,.117),(.009,.098),
                            (.013,.094),(.014,.081),(.016,.079),(.019,.074)],iron,n=64)
    _rod(p+'分火环',(x,y,z+.023),.070,.012,brass,n=64)
    _rod(p+'火盖',(x,y,z+.033),.075,.010,iron,n=64)
    _rod(p+'内火盖',(x,y,z+.039),.039,.005,steel,n=48)
    _rod(p+'内芯',(x,y,z+.043),.030,.006,iron,n=48)
    # Independent notches around the perimeter form the gas ports at close range.
    vs,fs=[],[]
    for i in range(52):
        theta=TAU*i/52
        c,s=cos(theta),sin(theta)
        k=len(vs)
        for a,b,v in _SIGNS:
            dx,dy=.070+.001*a,.00138*b
            vs.append((dx*c-dy*s,dx*s+dy*c,.024+.0046*v))
        fs.extend([tuple(k+j for j in f) for f in _CUBE_FACES])
    _part(p+'气孔列',(x,y,z),vs,fs,[iron],bevel=.00034,seg=2)
    # Four cast pot supports are stepped up above the burner cap.
    vs,fs=[],[]
    profile=[(.066,.046),(.105,.041),(.105,.008),(.128,.008),
             (.128,.064),(.065,.064)]
    for i in range(4):
        theta=pi*.25+i*pi*.5
        c,s=cos(theta),sin(theta)
        k=len(vs)
        for dy in (-.007,.007):
            for r,h in profile:
                vs.append((r*c-dy*s,r*s+dy*c,h))
        fs.extend([(k+j,k+j+6,k+(j+1)%6+6,k+(j+1)%6) for j in range(6)])
        fs.extend([tuple(k+j for j in range(6)),tuple(k+6+j for j in reversed(range(6)))])
    _part(p+'铸铁锅架',(x,y,z),vs,fs,[iron],bevel=.0018)
    _rod(p+'点火柱',(x-.083,y,z+.021),.004,.024,steel,n=18)


def _cooking(cx,white,steel):
    p='G031 · '
    iron=_finish('炉座 · 铸铁','292725',.465,.51)
    black=_finish('炉台 · 黑晶','201e20',.155,.49,shine=.24)
    enamel=_finish('炉台 · 浅灰钢','88827e',.275,.64)
    _box(p+'双灶黑底',(cx,-.012,.905),(.876,.457,.010),black,.004)
    _box(p+'拉丝面板',(cx,-.012,.912),(.873,.454,.005),enamel,.002)
    for s,side in ((-1,'左'),(1,'右')):
        _hob_burner(side,cx+s*.231,.014,.914,iron,steel)
        x=cx+s*.050
        _rod(p+side+'旋钮座',(x,-.163,.918),.022,.007,black)
        _lathe(p+side+'火力旋钮',(x,-.163,.920),
               [(0,.017),(.002,.018),(.021,.016),(.023,.015),(.024,.013)],steel)
        _box(p+side+'旋钮刻度',(x,-.155,.944),(.0025,.012,.001),black,.00032)
    p='G030 · '
    gloss=_finish('烟机 · 白瓷釉','ebe5dd',.20,.12,shine=.33)
    hood=_finish('烟机 · 铝白','dad4cc',.325,.27)
    _box(p+'排风箱',(cx,.158,1.566),(.930,.276,.274),hood,.003)
    _box(p+'进风口内衬',(cx,.017,1.54),(.934,.015,.235),iron)
    _box(p+'银色下沿',(cx,.138,1.379),(.943,.339,.035),hood,.0028)
    _box(p+'槽内暗缝',(cx,.13,1.401),(.932,.303,.013),iron,.0014)
    _box(p+'上沿灯槽',(cx,.082,1.704),(.992,.436,.052),white,.003)
    # Pivot the complete fascia and its controls together. The top projects forward.
    before=set(bpy.context.scene.objects)
    _box(p+'斜面玻璃',(0,0,0),(.948,.023,.274),gloss,.003)
    _box(p+'右上感应窗',(.434,-.012,.115),(.052,.002,.026),black,.0008)
    _box(p+'状态条',(-.401,-.012,0),(.048,.002,.008),steel,.00068)
    for j in (-3,-2,-1,0,1,2,3):
        _rod(p+'控制点',(j*.046,-.0129,0),.018 if not j else .005,.003,steel,'Y',24)
    _rod(p+'主键',(0,-.0147,0),.014,.0028,white,'Y')
    bpy.context.view_layer.update()
    trans=Matrix.Translation((cx,-.061,1.542)) @ Matrix.Rotation(radians(21),4,'X')
    for ob in set(bpy.context.scene.objects)-before:
        ob.matrix_world=trans @ ob.matrix_world


def _kitchen():
    """One 4.66 m wall. Width and placement extrapolated from appliance fronts."""
    p='G026 · '
    white=_finish('厨房 · 奶白烤漆','f0eae0',.365,shine=.095)
    linen=_finish('厨房 · 内柜','c3b9ab',.56)
    shadow=_finish('厨房 · 门缝','58514a',.62)
    stone=_finish('厨房 · 石英石台面','f4f0e8',.265,shine=.16)
    steel=_finish('厨电 · 拉丝钢','b6b0a9',.295,.78)
    bronze=_finish('橱柜 · 香槟拉手','c7a36f',.277,.78)
    black=_finish('厨电 · 黑玻璃','151519',.158,.33,shine=.28)
    glass=_finish('厨电 · 有色视窗','2f2824',.115,.29,alpha=.72,transmission=.30)
    vein=_finish('厨房 · 浅石纹背板','e7e1da',.45,texture=_source('G026'))
    # X coordinates in assembly space: -2.33 to -.33 tall; -.33 to 2.33 worktop.
    _box(p+'内收踢脚',(0,.026,.044),(4.629,.577,.088),linen,.0015)
    _box(p+'顶封板',(0,.129,2.669),(4.616,.382,.022),white)
    _box(p+'高柜左封板',(-2.319,0,1.340),(.022,.64,2.68),white)
    _box(p+'高柜右封板',(-.341,0,1.340),(.022,.64,2.68),white)
    _box(p+'工作区右封板',(2.319,0,1.340),(.022,.64,2.68),white)
    # Tall bank and two appliance niches.
    _box(p+'左高柜箱体',(-1.33,.0555,1.373),(1.956,.529,2.57),linen)
    _box(p+'吊柜箱体',(.989,.142,2.194),(2.638,.356,.928),linen)
    _box(p+'地柜箱体',(.989,.019,.480),(2.638,.602,.784),linen)
    _box(p+'高柜顶盖',(-1.33,-.182,2.669),(1.956,.24,.022),white)
    def door(name,x0,x1,z0,z1,y=-.310):
        return _box(p+name,((x0+x1)/2,y,(z0+z1)/2),
                    (x1-x0-.0036,.020,z1-z0-.0036),white,.00165)
    def pull(label,cx,z,width):
        # Integrated bridges, clear finger space behind the round handle.
        _rod(p+label+'把手',(cx,-.349,z),.0055,width,bronze,'X',20)
        _blocks(p+label+'座',(cx,-.334,z),[
            ((a*(width-.036)/2,0,0),(.010,.030,.009),bronze) for a in (-1,1)],.0015)
    # Recessed seams and shallow backing blocks leave clear gaps around each appliance.
    for l,r,b,t in ((-2.308,-1.350,1.852,2.66),(-1.35,-.75,.088,.745),
                    (-1.35,-.75,1.706,2.66),(-.75,-.352,.088,2.66)):
        _box(p+'高柜分隔',((l+r)/2,-.254,(b+t)/2),(r-l,.09,t-b),shadow,.0009)
    door('冰箱顶柜左',-2.308,-1.829,1.852,2.66)
    door('冰箱顶柜右',-1.829,-1.35,1.852,2.66)
    door('烤箱上柜',-1.35,-.75,1.706,2.66)
    door('烤箱下柜',-1.35,-.75,.088,.745)
    pull('烤箱下柜',-1.05,.667,.347)
    door('通顶食品柜',-.75,-.352,.088,2.66)
    _fridge(-1.829)
    _oven('上层',-1.05,1.476,.594,.454,steel,black,glass)
    _oven('下层',-1.05,.997,.594,.494,steel,black,glass)
    # Worktop, stone slab, and open side-return shelves.
    _box('G031 · 石英石台面',(.989,-.004,.886),(2.638,.648,.028),stone,.0021)
    back=_box('G031 · 石纹挡板',(.989,.309,1.315),(2.638,.022,.830),vein,.001)
    _uv(back,1612,976,(781,431,954,630))
    _box('G029 · 开放格背板',(-.206,.285,1.315),(.247,.024,.83),white)
    for z,name in ((1.217,'下'),(1.466,'上')):
        _box('G029 · 调味格'+name+'层',(-.209,.108,z),(.231,.328,.016),white,.0016)
    _box('G029 · 调味格侧封板',(-.089,.108,1.315),(.016,.328,.830),white,.0016)
    # The two narrow lower doors are centered below the extract hood.
    spans=[(-.33,.573),(.573,1.533),(1.533,2.308)]
    for i,(l,r) in enumerate(spans):
        for j,(b,t) in enumerate(((1.730,2.221),(2.221,2.66))):
            door(f'吊柜 {i+1} · 第{j+1}层',l,r,b,t,-.0465)
        if i==1:
            mid=(l+r)/2
            door('灶下左门',l,mid,.088,.872)
            door('灶下右门',mid,r,.088,.872)
        else:
            for j,(b,t) in enumerate(((.088,.38),(.38,.623),(.623,.872))):
                label=('左' if not i else '右')+f'抽屉 {j+1}'
                door(label,l,r,b,t)
                pull(label,(l+r)/2,t-.078,(r-l)*.53)
    _box(p+'地柜阴缝',(.989,-.291,.48),(2.638,.018,.78),shadow,.001)
    _cooking(1.053,white,steel)


def build(key):
    """Append an assembly to the active collection and return all new mesh parts."""
    before=set(bpy.context.scene.objects)
    if key in ('G005','G038'):
        _frame(key)
    elif key=='G003':
        _entry()
    elif key=='G021':
        _pendant()
    elif key=='G026':
        _kitchen()
    elif key=='G040':
        _coffee()
    elif key=='G057':
        _bookshelf()
    else:
        raise KeyError(key)
    bpy.context.view_layer.update()
    objects=[obj for obj in bpy.context.scene.objects if obj not in before]
    if key=='G026':
        for obj in objects:
            obj.location.y += .02025
        bpy.context.view_layer.update()
    return objects
