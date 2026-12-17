"""Ground-floor joinery and soft furniture. All measurements are estimates in metres."""
from math import sin,cos,radians,sqrt,pi,exp,acos,atan2
import math
import bpy
import bmesh
from mathutils import Vector,Matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
TAU=2*pi

def tolinear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def rgb(code):
    return tuple(tolinear(int(code[i:i+2],16)/255) for i in (0,2,4))+(1.0,)

def mat(name,hexcolor,rough=.42,metal=0,grain=0,glass=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=rgb(hexcolor)
    m.roughness=rough
    m.metallic=metal
    tree=m.node_tree
    s=tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value=m.diffuse_color
    s.inputs['Roughness'].default_value=rough
    s.inputs['Metallic'].default_value=metal
    if glass:
        s.inputs['Transmission Weight'].default_value=1.
        s.inputs['IOR'].default_value=1.45
    if grain: fiber(m,grain)
    return m

def fiber(m,scale,strength=.27):
    tree=m.node_tree
    n=tree.nodes.new
    k=tree.links.new
    s=tree.nodes.get('Principled BSDF')
    co=n('ShaderNodeTexCoord');co.location=(-710,-340)
    noise=n('ShaderNodeTexNoise');noise.location=(-480,-300)
    k(co.outputs['Object'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.
    bump=n('ShaderNodeBump');bump.location=(-190,-160)
    bump.inputs['Distance'].default_value=.00062
    bump.inputs['Strength'].default_value=strength
    k(noise.outputs['Fac'],bump.inputs['Height'])
    k(bump.outputs[0],s.inputs['Normal'])

def elm(name,m,smooth=False):
    ob=bpy.context.object;ob.name=name;ob.data.name=name
    ob.data.materials.append(m)
    if smooth: ob.data.polygons.foreach_set('use_smooth',[True]*len(ob.data.polygons))
    return ob

def mesh(name,v,f,m,orient=True,smooth=True):
    data=bpy.data.meshes.new(name);data.from_pydata(v,[],f);data.update()
    if orient:
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    obj.data.materials.append(m)
    if smooth:obj.data.polygons.foreach_set('use_smooth',[True]*len(obj.data.polygons))
    return obj

def bevel(o,r,n=4):
    if r>0:
        b=o.modifiers.new('Edge • eased','BEVEL');b.width=r;b.segments=n;b.harden_normals=True
        b.limit_method='ANGLE';b.angle_limit=radians(28);b.use_clamp_overlap=True
        w=o.modifiers.new('Panel normals','WEIGHTED_NORMAL');w.keep_sharp=True
    return o

def box(name,pos,d,m,r=.0015,n=4):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    ob=elm(name,m)
    ob.data.transform(Matrix.Diagonal((*d,1)))
    return bevel(ob,r,n)

def cylinder(name,pt,rad,h,m,r=.0005,axis=(0,0,1),N=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=N,radius=rad,depth=h,location=pt)
    ob=elm(name,m)
    for f in ob.data.polygons:f.use_smooth=(len(f.vertices)==4)
    ob.rotation_euler=Vector(axis).normalized().to_track_quat('Z','Y').to_euler()
    return bevel(ob,r,3)

def rod(name,a,b,r,m,edges=.0006,N=28):
    a,b=Vector(a),Vector(b)
    return cylinder(name,(a+b)*.5,r,(a-b).length,m,edges,b-a,N)

def tube(name,points,r,m,n=10,cycle=False):
    # Parallel transport the section along the pipe axis.
    v=[];f=[];L=len(points);a=None;pts=list(map(Vector,points))
    for i,pt in enumerate(pts):
        tang=(pts[(i+1)%L if cycle else min(L-1,i+1)]-pts[(i-1)%L if cycle else max(0,i-1)]).normalized()
        if a is None: a=tang.orthogonal().normalized()
        a=(a-tang*a.dot(tang)).normalized()
        b=tang.cross(a)
        v.extend(tuple(pt+r*(a*cos(j*TAU/n)+b*sin(j*TAU/n))) for j in range(n))
        if i or cycle:
            p=(i-1)%L*n
            f.extend((p+j,p+(j+1)%n,i*n+(j+1)%n,i*n+j) for j in range(n))
    if not cycle:f.extend([tuple(range(n-1,-1,-1)),tuple(range((L-1)*n,L*n))])
    return mesh(name,v,f,m,False)

def lathe(name,x,y,profile,m,n=72):
    v=[];f=[];rings=[]
    for r,z in profile:
        if r==0:rings.append([len(v)]*n);v.append((x,y,z));continue
        rings.append(list(range(len(v),len(v)+n)))
        v.extend((x+r*cos(TAU*i/n),y+r*sin(TAU*i/n),z) for i in range(n))
    for p,q in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n
            face=tuple(dict.fromkeys([p[i],p[j],q[j],q[i]]))
            if len(face)>2:f.append(face)
    ob=mesh(name,v,f,m)
    return ob

def subtract(ob,tool):
    mod=ob.modifiers.new('铣槽','BOOLEAN');mod.operation='DIFFERENCE';mod.object=tool
    mod.solver='EXACT'
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)

def shift_new(before,pos,rot=0):
    M=Matrix.Translation(Vector(pos))@Matrix.Rotation(rot,4,'Z')
    bpy.context.view_layer.update()
    new=[o for o in bpy.context.scene.objects if o not in before]
    for o in new:
        if o.parent is None:o.matrix_world=M@o.matrix_world
    return new

def island():
    quartz=mat('Quartz · frost','F7F5EF',.235,grain=240.)
    lacquer=mat('Lacquer · shell','EAEAE6',.32)
    inside=mat('Carcass · joint shadow','646866',.57)
    tap=mat('G017 · pearl enamel','F3F0E6',.24,.14)
    steel=mat('Brushed nickel','989B9A',.28,.84)
    dark=mat('Socket interior','34312D',.55)
    polymer=mat('G018 · matte ivory','E8E4D9',.36)
    base=mat('Recessed plinth','BDBDB7',.34,.48)
    # The last 290 mm of the table fit into the slot at -X. Height 0.70–0.755.
    box('内收踢脚', (0,0,.0325),(1.822,.802,.065),base,.002)
    body=box('中段箱体',(.14,0,.404),(1.58,.855,.682),inside,0)
    x=-.397
    subtract(body,cylinder('水槽内腔',(x,0,.8),.175,.302,quartz,0,N=96))
    bevel(body,.0018)
    box('桌端承托芯',(-.796,0,.379),(.293,.855,.632),inside)
    for i,(a,b,h) in enumerate([(-.96,-.665,.697),(-.665,-.13,.751),(-.13,.416,.751),(.416,.96,.751)]):
        for sign,desc in [(-1,'外'),(1,'内')]:
            box(desc+'侧门板 %02d'%(i+1),((a+b)*.5,sign*.438,(.064+h)*.5),(b-a-.0026,.023,h-.064),lacquer,.0014)
    box('桌槽下端板',(-.948,0,.380),(.024,.853,.633),lacquer)
    box('外端板',(.946,0,.408),(.028,.856,.687),lacquer)
    box('桌板支承槽底',(-.813,0,.6975),(.294,.898,.005),lacquer,.0009)
    top=box('石英石 • 一体台面', (0,0,.8285),(1.92,.9,.143),quartz,0)
    subtract(top,cylinder('开圆孔',(x,0,.804),.151,.402,quartz,0,N=128))
    bevel(top,.0023,4)
    lathe('G017 • 台下圆盆',x,0,[(0,.686),(.114,.686),(.132,.69),(.143,.7),(.149,.722),(.1515,.754),(.1515,.758),(.147,.758),(.145,.726),(.14,.708),(.125,.700),(.10,.698),(.025,.697),(0,.697)],quartz,128)
    cylinder('G017 • 下水面盖',(x,0,.698),.022,.003,steel)
    cylinder('G017 • 排水滤芯',(x,0,.700),.016,.0015,dark)
    cylinder('G017 • 防溅帽',(x,0,.701),.014,.002,steel)
    tx=x+.217
    cylinder('G017 • 龙头底法兰',(tx,0,.905),.034,.012,tap,.002)
    cylinder('G017 • 混水阀',(tx,0,.959),.024,.104,tap,.0016)
    arc=[(tx,0,1.008),(tx,0,1.112)]
    arc+=[(tx-.106+.106*cos(j*pi/48),0,1.112+.106*sin(j*pi/48)) for j in range(1,49)]
    arc.append((tx-.212,0,1.077))
    tube('G017 • 白色弯管',arc,.013,tap,32)
    cylinder('G017 • 出水头',(tx-.212,0,1.0755),.014,.011,tap)
    cylinder('G017 • 起泡滤网',(tx-.212,0,1.069),.011,.002,steel)
    rod('G017 • 侧阀芯',(tx,-.017,.952),(tx,-.052,.952),.017,tap)
    rod('G017 • 操作杆',(tx,-.045,.957),(tx,-.045,1.017),.0048,tap)
    box('G018 • 内嵌供电轨',(-.962,0,.825),(.008,.708,.063),polymer,.003)
    box('G018 • 导轨细线',(-.9664,0,.825),(.001,.681,.005),base,.0002)
    for i in range(4):
        y=.24-i*.095
        cylinder('G018 • 圆插座 %d'%(i+1),(-.972,y,.825),.031,.014,polymer,.0016,(1,0,0))
        for j,dy in enumerate([-.006,.006]):
            box('G018 • 插槽',(-.9791,y+dy,.835),(.0006,.0023,.0057),dark,.00018)
        for dy in [-.008,.008]:
            ob=box('G018 • 斜插孔',(-.9791,y+dy,.813),(.0006,.002,.0065),dark,.00015)
            ob.rotation_euler.x=math.copysign(.52,dy)
        box('G018 • 接地孔',(-.9791,y,.822),(.0006,.002,.005),dark,.00012)
    import botanical
    before=set(bpy.context.scene.objects)
    botanical.build('G025')
    for obj in shift_new(before,(.49,.08,.9)):
        if not obj.name.startswith('G025'):obj.name='G025 · '+obj.name

def table():
    import numpy as np
    elmwood=mat('Amber · white oak','D99752',.35)
    # Same procedural veneer sheet in Cycles and glTF. UVs follow the grain across each board.
    w,h=4096,2048
    u=np.arange(w,dtype='f')[None,:]/w
    v=np.arange(h,dtype='f')[:,None]/h
    rng=np.random.default_rng(831)
    wave=v+.0036*np.sin(13*u+17*v)+.0009*np.sin(33*u+55*v)+.0016*np.cos(7*u-36*v)
    streak=np.zeros_like(wave)
    for f,spread,amt in [(49,1,.026),(201,2,.019),(530,4,.016),(832,4,.012)]:
        canvas=rng.standard_normal(size=(f+20,spread+1),dtype='f')
        y=wave*f+10
        j=np.floor(y).astype('i');i=np.floor(u*spread).astype('i')
        x=u*spread-i;dy=y-j
        streak+=amt*((1-x)*(canvas[j,i]*(1-dy)+canvas[j+1,i]*dy)+x*(canvas[j,i+1]*(1-dy)+canvas[j+1,i+1]*dy))
    streak+=.008*rng.standard_normal(wave.shape,dtype='f')-.026*np.cos(wave*183*TAU)**14
    px=np.ones((h,w,4),dtype='f')
    px[:,:,:3]=np.clip((1+streak[:,:,None])*np.array([211,140,73],dtype='f')/255.,0,1)
    im=bpy.data.images.new('G019 · honey veneer 4K',width=w,height=h,alpha=False)
    im.colorspace_settings.name='sRGB';im.pixels.foreach_set(px.ravel());im.update();im.pack()
    def grain(m,direction):
        n=m.node_tree.nodes.new;ln=m.node_tree.links.new;s=m.node_tree.nodes.get('Principled BSDF')
        co=n('ShaderNodeTexCoord');co.location=(-1020,260)
        mp=n('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.location=(-820,260);mp.inputs[1].default_value=direction
        no=n('ShaderNodeTexNoise');no.location=(-590,260)
        no.inputs['Scale'].default_value=4.6;no.inputs['Detail'].default_value=5.;no.inputs['Roughness'].default_value=.52;no.inputs['Distortion'].default_value=.24
        ramp=n('ShaderNodeValToRGB');ramp.location=(-333,310)
        ramp.color_ramp.elements[0].position=.27;ramp.color_ramp.elements[0].color=rgb('BB6E31')
        ramp.color_ramp.elements[1].position=.73;ramp.color_ramp.elements[1].color=rgb('ECA765')
        ln(co.outputs['Object'],mp.inputs[0]);ln(mp.outputs[0],no.inputs[0]);ln(no.outputs['Fac'],ramp.inputs[0])
        tex=n('ShaderNodeTexImage');tex.image=im;tex.location=(-340,610)
        ln(tex.outputs[0],s.inputs['Base Color'])
        bump=n('ShaderNodeBump');bump.location=(-224,-210);bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00025
        ln(no.outputs[0],bump.inputs['Height']);ln(bump.outputs[0],s.inputs['Normal'])
    end=elmwood.copy();end.name='Amber · end support'
    grain(elmwood,(.82,25.,28.));grain(end,(28.,25.,.82))
    top=box('桌板 • 嵌入端在 +X',(0,0,.7275),(2.28,.9,.055),elmwood,.003,5)
    leg=box('落地支腿 • 整板',(-.975,0,.35),(.062,.66,.70),end,.0025,5)
    for ob in [top,leg]:
        uvs=ob.data.uv_layers.active.data
        for face in ob.data.polygons:
            for index in face.loop_indices:
                x,y,z=ob.data.vertices[ob.data.loops[index].vertex_index].co
                axis=max(range(3),key=lambda i:abs(face.normal[i]))
                uv=([(y,z),(x,z),(x,y)] if ob==top else [(z,y),(z,x),(x,y)])[axis]
                uvs[index].uv=(.5+uv[0]/2.36,.5+uv[1]/1.08)
    box('内藏钢槽',(-.971,0,.693),(.124,.594,.014),mat('Steel inset','73604D',.39,.55),.003)
    # Table accessories are real separate parts and can be hidden as a group.
    x,y=-.611,.038
    sisal=mat('G023 · braided jute','DDBB86',.81,grain=670)
    edge=mat('G023 · binding','E5CDA2',.79,grain=450)
    glass=mat('G023 · clear glass','FFF8EF',.08,glass=True)
    bamboo=mat('G023 · rattan','B6793C',.6)
    cylinder('G023 • 编织垫芯',(x,y,.7563),.164,.0026,sisal,.0012,N=128)
    for n in range(3):
        N=2400;pts=[]
        for i in range(N):
            a=i/N*TAU*10+n*TAU/3
            r=.018+.143*i/N
            pts.append((x+r*cos(a),y+r*sin(a),.7582+.00052*sin(32*a)))
        tube('G023 • 手编盘绕',pts,.0026,edge if n!=1 else sisal,6)
    z=.761
    lathe('G023 • 扩香瓶',x,y,[(r,z+h) for r,h in [(0,0),(.036,0),(.043,.005),(.044,.085),(.041,.103),(.033,.113),(.017,.123),(.013,.126),(.013,.138),(.010,.138),(.010,.124),(.014,.120),(.031,.110),(.038,.100),(.041,.084),(.041,.01),(.036,.007),(0,.007)]],glass)
    for n in [-1,1]:
        rod('G023 • 香薰藤条',(x-n*.019,y+n*.008,z+.01),(x+n*.016,y-n*.016,z+.231),.0028,bamboo,.0003,N=14)

def build(key):
    if key=='G016':island()
    elif key=='G019':table()
    elif key=='G020':chair()
    elif key=='G008':bench()
    elif key=='G055':beanbag()
    else:raise KeyError(key)

# Native material coordinates survive a rigid orientation correction and UV-seam welding.
def draft(key):
    import numpy as np
    import struct,json
    src=ROOT/'work'/'ground'/key/'pixal.glb'
    meta=json.loads((ROOT/'references'/key/'reference.json').read_text())
    texdir=ROOT/'assets'/meta['room']/key/'textures'
    texdir.mkdir(parents=True,exist_ok=True)
    with src.open('rb') as fd:
        magic,ver,nb,n,t=struct.unpack('<4sIIII',fd.read(20))
        doc=json.loads(fd.read(n));offset=fd.tell()+8
        for label,im in zip(('BaseColor','MetallicRoughness'),doc['images']):
            v=doc['bufferViews'][im['bufferView']];fd.seek(offset+v.get('byteOffset',0))
            img=fd.read(v['byteLength'])
            assert struct.unpack('>II',img[16:24])==(4096,4096)
            (texdir/(key+'-'+label+'.png')).write_bytes(img)
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(src),merge_vertices=False)
    bpy.context.view_layer.update()
    imported=[o for o in bpy.context.scene.objects if o not in before]
    obj=next(o for o in imported if o.type=='MESH')
    obj.data.transform(obj.matrix_world);obj.parent=None;obj.matrix_world=Matrix.Identity(4)
    for other in imported:
        if other!=obj:bpy.data.objects.remove(other,do_unlink=True)
    obj.data.name=key+' • 4K'
    n=obj.data.materials[0];n.name=key+' • PBR 4096'
    for nx in n.node_tree.nodes:
        if nx.type=='TEX_IMAGE':
            label='BaseColor' if nx.image.colorspace_settings.name=='sRGB' else 'MetallicRoughness'
            nx.image.name=key+'-'+label+'.png'
    co=np.zeros(len(obj.data.vertices)*3,'f')
    obj.data.vertices.foreach_get('co',co)
    return obj,co.reshape(-1,3).astype('d')

def weld(obj,points,trim=None):
    import numpy as np
    obj.data.vertices.foreach_set('co',points.astype('f').ravel())
    obj.data.update()
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000002)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.000002)
    if trim is not None:
        cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=0.000002,
              plane_co=(0,0,trim),plane_no=(0,0,1),clear_inner=True,clear_outer=False)
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges:bmesh.ops.holes_fill(bm,edges=edges)
    for v in bm.verts:v.tag=False
    small=[]
    for v in bm.verts:
        if v.tag:continue
        grp=[v];v.tag=True
        for x in grp:
            for edge in x.link_edges:
                y=edge.other_vert(x)
                if not y.tag:y.tag=True;grp.append(y)
        if len(grp)<120:small.extend(grp)
    if small:bmesh.ops.delete(bm,geom=small,context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data);bm.free()
    obj.data.polygons.foreach_set('use_smooth',np.ones(len(obj.data.polygons),dtype=bool))
    obj.data.update()
    mv=obj.data.materials[0]
    fiber(mv,760,.24)
    bs=mv.node_tree.nodes.get('Principled BSDF')
    if bs and 'Sheen Weight' in bs.inputs:bs.inputs['Sheen Weight'].default_value=.085

def unit(p):
    import numpy as np
    return p/np.linalg.norm(p)
def chair():
    import numpy as np
    o,p=draft('G020');o.name='G020 • 弧背软包与座框'
    # Lower-shaft clusters in the first draft, measured at its four ferrules.
    feet=np.array([[.347,.045,-.3563],[-.376,-.179,-.390],[-.030,-.477,-.321],[.062,.248,-.4103]])
    z=unit(np.r_[-np.linalg.lstsq(np.c_[feet[:,:2],np.ones(4)],feet[:,2],rcond=None)[0][:2],1])
    x=unit(np.cross(feet[1]+feet[2]-feet[0]-feet[3],z));y=np.cross(z,x)
    pts=(p-feet.mean(0))@np.array([x,y,z]).T
    pts[:,0]=(pts[:,0]-.006)*.952
    pts[:,1]=(pts[:,1]+.025)*.88
    pts[:,2]*=.935
    zcut=.358*.935
    anchors=[]
    for j,(sx,sy) in enumerate([(-1,-1),(1,-1),(-1,1),(1,1)]):
        part=pts[(abs(pts[:,2]-zcut)<.005)&(pts[:,0]*sx>0)&((pts[:,1]+.06)*sy>0)]
        xy=part[:,:2].mean(0)
        anchors.append((sx,sy,xy))
    weld(o,pts,zcut)
    for name,test in [('靠背与托杆',lambda v:v.co.z>.487),('坐垫与底架',lambda v:v.co.z<=.487)]:
        g=o.vertex_groups.new(name=name);g.add([v.index for v in o.data.vertices if test(v)],1.,'REPLACE')
    frame=mat('G020 • warm powder coat','948779',.35,.36)
    ferrule=mat('G020 • rubber','282523',.65)
    for sx,sy,xy in anchors:
        x,y=xy
        fx,fy=sx*(.186 if sy<0 else .215),(-.267 if sy<0 else .263)
        name=('前' if sy==-1 else '后')+('左' if sx<0 else '右')
        up=Vector((x-fx,y-fy,zcut-.009)).normalized()
        centre=Vector((x,y,zcut))
        rod(name+' • 金属管',(fx,fy,.009),centre+up*.007,.0118,frame,.0003,40)
        rod(name+' • 接圈',centre-up*.005,centre+up*.006,.0145,frame,.0006,40)
        cylinder(name+' • 防滑脚套',(fx,fy,.0058),.012,.0116,ferrule,.0018,N=40)

def beanbag():
    import numpy as np
    o,p=draft('G055');o.name='G055 · 软包与包边'
    z=unit(np.array([.005,.144,1.]))
    x=unit(np.cross([.69,-.74,0],z));y=np.cross(z,x)
    q=p@np.array([x,y,z]).T
    q[:,:2]-=.5*(q[:,:2].min(0)+q[:,:2].max(0))
    q[:,0]*=.985/np.ptp(q[:,0]);q[:,1]*=1.12/np.ptp(q[:,1])
    h=q[:,2]-q[:,2].min()
    # Let the padded underside settle against the carpet. Retain the upper quilt and piping.
    q[:,2]=.011+.54*np.maximum(0,h-.013)/np.max(h-.013)
    weld(o,q)
    for name,fn in [('背部',lambda v:v.co.z>.33),('坐面',lambda v:v.co.z<=.33)]:
        o.vertex_groups.new(name=name).add([v.index for v in o.data.vertices if fn(v)],1.,'REPLACE')
    ivory=mat('G056 · Sand wool','E2DCD3',.96,grain=450)
    edging=mat('G056 · woven seam','9E968D',.86,grain=340)
    warm=mat('G056 · woven strokes','978E88',.88,grain=470)
    stone=mat('G056 · smoky taupe','BAB0A7',.92,grain=560)
    cx,cy,rad=-.124,-.06,.675
    cylinder('G056 · 圆形短绒地垫',(cx,cy,.0055),rad,.011,ivory,.003,N=160)
    tube('G056 · 缝边',[(cx+rad*cos(TAU*i/180),cy+rad*sin(TAU*i/180),.0073) for i in range(180)],.0031,edging,10,True)
    rng=np.random.default_rng(48)
    for col,number in [(warm,0),(stone,1)]:
        verts=[];fs=[]
        for idx in range(60):
            start=rng.uniform(-2.4,1.2)+rng.choice([-1.,1.])
            length=rng.uniform(.09,.47)
            dist=rng.uniform(.32,.65)
            wid=rng.uniform(.003,.024)
            for j in range(21):
                t=j/20; ang=start+t*length
                w=wid*(.08+.92*sin(t*pi)**.65)*rng.uniform(.86,1.06)
                r=dist+.005*sin(8*t+start)
                i=len(verts)
                verts.extend([(cx+(r+d*w)*cos(ang),cy+(r+d*w)*sin(ang),.01104+.000015*number+idx*0.0000002) for d in (-1,1)])
                if j:fs.append((i-2,i-1,i+1,i))
        mesh('G056 · 灰褐色印纹',verts,fs,col,False,False)

def bench():
    import numpy as np
    o,p=draft('G008');o.name='G008 · 连体软包拱凳'
    # Fit a common support plane through the four bottom patches.
    c=np.array([[-.39,-.15],[-.152,-.39],[.31,.13],[.07,.38]])
    z=unit(np.array([.10,.17,1.]))
    for _ in range(5):
        feet=[]
        for pt in c:
            pts=p[np.linalg.norm(p[:,:2]-pt,axis=1)<.135]
            patches=pts[(pts@z)<min(pts@z)+.008]
            feet.append(patches.mean(0))
        a=np.array(feet)
        z=unit(np.r_[-np.linalg.lstsq(np.c_[a[:,:2],np.ones(4)],a[:,2],rcond=None)[0][:2],1])
    x=unit(a[2]+a[3]-a[1]-a[0]);y=unit(np.cross(z,x));x=np.cross(y,z)
    q=(p-a.mean(0))@np.array([x,y,z]).T
    q[:,:2]-=.5*(q[:,:2].min(0)+q[:,:2].max(0))
    q[:,0]*=.822/np.ptp(q[:,0]);q[:,1]*=.426/np.ptp(q[:,1])
    q[:,2]=np.maximum(0,q[:,2]-.001)
    q[:,2]*=.444/q[:,2].max()
    weld(o,q)
    # The hidden side acquired a dark patch below the seat. Reuse the clean, continuous half.
    bm=bmesh.new();bm.from_mesh(o.data)
    cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.00001,
            plane_co=(0,0,0),plane_no=(0,1,0),clear_inner=True,clear_outer=False)
    for v in bm.verts:
        if abs(v.co.y)<.00004:v.co.y=0
    reflected=bmesh.ops.duplicate(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:])['geom']
    for v in reflected:
        if isinstance(v,bmesh.types.BMVert):v.co.y=-v.co.y
    bmesh.ops.reverse_faces(bm,faces=[v for v in reflected if isinstance(v,bmesh.types.BMFace)])
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.00005)
    edge=[v for v in bm.verts if abs(v.co.y)<.021 and v.co.z>.03]
    for _ in range(5):bmesh.ops.smooth_vert(bm,verts=edge,factor=.47,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    # The ambiguous end also had a false dimple. Use the uninterrupted short arch for both ends.
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.00001,
            plane_co=(0,0,0),plane_no=(1,0,0),clear_inner=True)
    for v in bm.verts:
        if abs(v.co.x)<.00004:v.co.x=0
    reflected=bmesh.ops.duplicate(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:])['geom']
    for v in reflected:
        if isinstance(v,bmesh.types.BMVert):v.co.x=-v.co.x
    bmesh.ops.reverse_faces(bm,faces=[v for v in reflected if isinstance(v,bmesh.types.BMFace)])
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.00005)
    edge=[v for v in bm.verts if abs(v.co.x)<.056]
    for _ in range(15):bmesh.ops.smooth_vert(bm,verts=edge,factor=.52,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(o.data);bm.free()
    o.data.update()
    for sx,sy,name in [(-1,-1,'左前'),(1,-1,'右前'),(-1,1,'左后'),(1,1,'右后')]:
        o.vertex_groups.new(name=name+'脚').add([v.index for v in o.data.vertices if v.co.z<.186 and sx*v.co.x>0 and sy*v.co.y>0],1.,'REPLACE')

