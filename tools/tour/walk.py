"""Continuous one-camera walk. X right, Y to courtyard, distance in metres, time in seconds."""
import sys,os,math,json,time
from math import radians,sin,cos,pi,exp,hypot
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Quaternion
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from walk_paths import W,OUT
W.mkdir(exist_ok=True,parents=True);OUT.mkdir(exist_ok=True,parents=True)
FPS=30
DURATION=36
N=DURATION*FPS
# Position and gaze have separate splines so a turn anticipates the next step.
positions=[
 (0,-4.01,-6.886,1.445),(.65,-3.977,-6.735,1.445),
 (1.60,-3.918,-6.215,1.455),(2.54,-3.835,-5.513,1.452),
 (3.06,-3.59,-5.186,1.439),(3.55,-3.254,-5.084,1.438),
 (4.46,-2.53,-4.965,1.452),(5.19,-2.105,-4.55,1.454),
 (6.12,-1.946,-3.97,1.438),(7.35,-1.898,-3.28,1.447),
 (8.40,-1.889,-2.463,1.465),(9.26,-1.77,-1.747,1.467),
 (9.80,-1.475,-1.467,1.466),(10.65,-.94,-1.475,1.454),
 (11.03,-.633,-1.475,1.45),(11.52,-.211,-1.448,1.445),(12.04,.190,-1.167,1.443),(12.54,.56,-.916,1.445),
 (12.95,.776,-.966,1.444),(13.9,.84,-1.544,1.445),(14.63,.85,-1.776,1.447),
 (15.4,.871,-1.702,1.456),(16.54,.97,-1.218,1.464),
 (17.9,1.106,-.415,1.449),(19.25,1.134,.308,1.405),
 (20.48,1.037,.882,1.406),(21.85,.932,1.488,1.406),
 (23.5,.922,2.285,1.434),(24.85,1.017,2.873,1.464),
 (26.52,1.142,3.435,1.455),(28,1.183,4.328,1.46),
 (28.67,1.24,4.843,1.424),(29.75,1.488,5.624,1.434),
 (30.99,1.687,6.492,1.431),(32.3,1.704,7.07,1.434),
 (33.8,1.55,7.36,1.415),(35.6,1.376,7.475,1.407),(36,1.373,7.478,1.407)]
# Clockwise from north in unwrapped degrees. Tilt is relative to eye level.
gaze=[(0,4,-4.65),(1.22,3.4,-4.8),(1.88,8,-5.9),(2.61,20,-7.0),
      (3.48,36,-6.5),(4.1,28,-7),(5.15,-12,-13.7),(6.60,-65,-18),(6.89,-64,-17.9),
      (8.46,-1,-9),(9.70,46,-6),(10.76,78,-6),(11.75,104,-6.6),
      (12.47,126,-6.1),(13.83,171,-5.5),(14.82,179,-6),
      (16.28,234,-8.5),(17.44,272,-12.5),(18.7,278,-11.8),
      (20.32,258,-10.8),(22.11,242,-10.5),(23.07,243,-8.9),
      (24.27,276,-6.0),(25.72,333,-4.9),(27.18,382,-6.7),
      (27.72,383,-6.3),(28.8,371,-4.6),(30.29,368,-4.32),
      (31.62,337,-5.9),(33.39,288,-9.5),(34.96,271,-10.9),(36,270,-10.9)]
exposures=[(0,-.914),(5,-.914),(6.9,-.985),(10.4,-.842),(13.8,-.765),(15.4,-.77),(17.95,-.923),
           (21,-.983),(24.3,-1.014),(27.5,-.947),(29.8,-.94),(32,-.885),(35,-.772),(36,-.772)]
def cubic(keys,t):
    j=0
    while j<len(keys)-2 and keys[j+1][0]<t:j+=1
    p=keys[j];q=keys[j+1];d=q[0]-p[0];u=min(max((t-p[0])/d,0),1)
    def slope(i,k):
        if i==0 or i==len(keys)-1:return 0.
        a,b,c=keys[i-1:i+2]
        v0=(b[k]-a[k])/(b[0]-a[0]);v1=(c[k]-b[k])/(c[0]-b[0])
        return 2*v0*v1/(v0+v1) if v0*v1>0 else 0.
    return tuple(p[k]+(q[k]-p[k])*u*u*(3-2*u)+u*(1-u)*d*((1-u)*slope(j,k)-u*slope(j+1,k)) for k in range(1,len(p)))
def smooth(keys,t,sigma):
    areas=[0.]*(len(keys[0])-1);den=0.
    for i in range(-9,10):
        w=exp(-.5*(i/3)**2)
        vals=cubic(keys,t+i/3*sigma)
        for k,v in enumerate(vals):areas[k]+=v*w
        den+=w
    return [v/den for v in areas]
def poses():
    phase=0.;last=None
    out=[]
    for f in range(1,N+1):
        t=(f-1)/FPS
        x,y,z=smooth(positions,t,.185)
        yaw,pitch=smooth(gaze,t,.272)
        after=smooth(positions,t+.05,.185)
        before=smooth(positions,t-.05,.185)
        dx=(after[0]-before[0])*10;dy=(after[1]-before[1])*10
        v=hypot(dx,dy)
        amp=min(1.,v/.6)
        phase+=pi*(.75+v*1.15)/FPS
        x+=.011*amp*sin(phase)*dy/max(v,.01)
        y-=.011*amp*sin(phase)*dx/max(v,.01)
        z+=(.0063*amp*sin(phase*2-.86)+.0025*sin(t*1.81))
        yaw+=.092*amp*sin(phase+.48);pitch+=.067*amp*sin(phase*2+.33)
        roll=.14*amp*sin(phase+.79)+.065*sin(t*1.65)
        view=Vector((sin(radians(yaw))*cos(radians(pitch)),cos(radians(yaw))*cos(radians(pitch)),sin(radians(pitch))))
        rot=view.to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
        if last is not None:rot.make_compatible(last)
        last=rot.copy()
        out.append((f,(x,y,z),rot,yaw,pitch,smooth(exposures,t,.37)[0],phase))
    return out
def rig(s):
    s.frame_set(1);s.timeline_markers.clear()
    for ob in list(s.objects):
        if ob.type=='CAMERA':bpy.data.objects.remove(ob,do_unlink=True)
    # Free a person-sized aisle alongside the glass, with the tree still on the reading side.
    for ob in s.objects:
        if ob.name=='居室暗门墙':ob.location.y-=.66
        if ob.name.startswith('定位 · G062'):ob.location.xy=(-2.81,-1.902)
        if ob.name.startswith('定位 · G055'):ob.location.xy=(-3.658,-2.738)
        if ob.name.startswith('定位 · G054'):ob.location.xy=(-4.22,-3.44)
        if ob.name=='灯树侧面小吊灯':ob.location.xy=(-4.21,-3.45)
    s.animation_data_clear()
    s.frame_start=1;s.frame_end=N;s.render.fps=FPS
    cam=bpy.data.cameras.new('沿途 · 等焦距')
    cam.sensor_fit='VERTICAL';cam.sensor_height=36;cam.lens=17.9;cam.shift_y=0
    cam.clip_start=.035;cam.clip_end=180
    ob=bpy.data.objects.new('从玄关步行至后院',cam)
    bpy.data.collections['灯光与相机'].objects.link(ob)
    s.camera=ob;ob.rotation_mode='QUATERNION'
    records=[]
    for f,pt,rot,yaw,pitch,exposure,phase in poses():
        ob.location=pt;ob.rotation_quaternion=rot
        ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_quaternion',frame=f)
        s.view_settings.exposure=exposure;s.view_settings.keyframe_insert('exposure',frame=f)
        records.append([f,*[round(a,6) for a in pt],round(yaw,5),round(pitch,5),round(exposure,6),round(phase,6)])
    s.frame_set(1)
    s.name='A 宅 · 一层步行'
    s['相机']='单一相机，固定焦距，1–1080 帧连续步行，单位为米。'
    s['曝光']='随室内外采光缓慢调整'
    s['交付画幅']='1080 × 1920 / 30 fps'
    (W/'path.json').write_text(json.dumps(records,separators=(',',':')))
    (OUT/'route.js').write_text('window.WALK_PATH='+json.dumps([r[1:6] for r in records],separators=(',',':'))+';\n')
    return records
def viewport(s):
    s.render.engine='BLENDER_WORKBENCH'
    s.display.render_aa=os.getenv('AA','5')
    s.display.matcap_ssao_samples=12
    v=s.display.shading
    v.color_type='MATERIAL';v.light='STUDIO'
    v.show_specular_highlight=False
    v.show_cavity=True;v.cavity_type='WORLD'
    s.display.matcap_ssao_distance=.30
    v.cavity_ridge_factor=.3;v.cavity_valley_factor=1.15
    v.background_type='WORLD'
    s.world.color=(.75,.802,.847)
    for mat in bpy.data.materials:
        col=mat.diffuse_color
        avg=col[0]*.24+col[1]*.655+col[2]*.105
        mat.diffuse_color=tuple(.055+.93*(.21*ch+.79*avg) for ch in col[:3])+(1.,)
        mat.metallic=0.;mat.roughness=.75
    for ob in s.objects:
        if ob.name.startswith(('阅读角玻璃','厨房窗玻璃','滑扇玻璃','无框斜玻璃','G012 · 玻璃','G012 · 白纱','G012 · 横向透光帘带')):
            ob.hide_render=True
    s.view_settings.view_transform='Standard';s.view_settings.look='None'
    s.render.resolution_x=int(os.environ.get('RES','540'));s.render.resolution_y=round(s.render.resolution_x*16/9)
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
def run():
    args=sys.argv[sys.argv.index('--')+1:]
    s=bpy.context.scene
    records=rig(s)
    if 'save' in args:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        sys.dont_write_bytecode=True
        import stable_render
        stable_render.configure(s,32)
        s.render.threads_mode='AUTO'
        s['去闪测试']='32 采样，固定种子，0.36 帧快门。渲染后的相邻帧处理见 tools/tour/temporal.py。'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'一层连续漫游.blend'),compress=True)
    if 'board' in args or 'full' in args:
        viewport(s)
        dest=W/os.getenv('SET','board')
        dest.mkdir(exist_ok=True,parents=True)
        if 'full' in args:
            frames=range(int(os.getenv('FIRST','1')),int(os.getenv('LAST',str(N)))+1,int(os.getenv('STEP','1')))
        else:
            frames=[1+int(t*FPS) for t in range(DURATION)]+[N]
        begin=time.time()
        if 'full' in args:
            s.animation_data_clear()
            s.view_settings.exposure=.50
            s.frame_start=frames[0];s.frame_end=frames[-1];s.frame_step=frames.step
            s.render.filepath=str(dest/'####')
            bpy.ops.render.render(animation=True)
            print('VIEW',len(frames),time.time()-begin,flush=True)
            return
        for f in frames:
            file=dest/('%04d.jpg'%f)
            s.frame_set(f);s.view_settings.exposure=.50
            s.render.filepath=str(file)
            bpy.ops.render.render(write_still=True)
        print('VIEW',len(frames),time.time()-begin,flush=True)
if __name__=='__main__':run()

