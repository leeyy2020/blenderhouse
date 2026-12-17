"""Camera marks for the vertical first-floor film. Distance is in metres, +Y faces the garden."""
from math import pi,radians,sin,cos
from mathutils import Vector,Matrix
import bpy
# name, duration in seconds, lens, exposure, view shift, start position, end position, start target, end target
shots=[
 ('入户',2.45,20.2,-.935,-.048,(-4.105,-6.8,1.385),(-3.718,-6.22,1.392),(-3.906,-4.479,1.27),(-3.718,-4.475,1.255)),
 ('健身区',2.4,15.85,-.72,-.012,(.723,-1.135,1.45),(.738,-1.915,1.438),(.822,-5.18,1.34),(.805,-5.20,1.293)),
 ('吧台与餐桌',2.75,21.65,-.86,-.054,(-1.70,1.66,1.405),(-1.473,1.118,1.379),(1.565,-1.898,1.058),(.787,-1.899,.99)),
 ('一体餐岛',3,22.6,-.987,-.041,(1.298,2.695,1.403),(.932,1.943,1.314),(-1.989,.618,1.075),(-1.614,.397,1.052)),
 ('后院门与楼梯',3.6,19.8,-.982,-.044,(.098,-1.244,1.491),(.404,.535,1.442),(.238,3.91,1.164),(2.754,3.48,1.21)),
 ('走向后院',2.8,20.6,-.77,-.038,(.893,1.564,1.434),(1.162,4.413,1.421),(1.586,7.24,1.215),(.041,8.098,1.363)),
 ('木平台与院门',3.2,20.6,-.77,-.038,(1.168,4.438,1.421),(1.504,5.95,1.38),(.031,8.095,1.365),(2.594,8.217,1.216)),
 ('伞下小坐',2.7,19.1,-.44,-.049,(.75,5.719,1.39),(.186,5.808,1.344),(-1.377,7.46,1.211),(-1.557,7.628,.985)),
 ('院内回望',2.7,22.4,-.92,-.028,(-.527,7.712,1.395),(-.085,7.913,1.324),(3.178,5.795,1.064),(2.247,4.381,1.018)),
 ('阅读角',3.4,19.7,-.955,-.06,(-1.66,-.697,1.331),(-1.894,-1.603,1.217),(-3.098,-3.058,.979),(-3.968,-2.721,.846)),
]
def marks():
    f=1;items=[]
    for i,shot in enumerate(shots):
        count=round(shot[1]*30)
        items.append((i,f,f+count-1))
        f+=count
    return items

def pose(i,t):
    n,d,l,e,shift,p,q,target1,target2=shots[i]
    # Mild ease and a slight lateral arc retain translational parallax through every shot.
    u=t+.36*(t*(1-t)*(2*t-1))
    phase=(t*d+.19*i)*pi*1.16
    cam=Vector(p).lerp(Vector(q),u)
    target=Vector(target1).lerp(Vector(target2),u)
    direction=target-cam
    across=Vector((direction.y,-direction.x,0)).normalized()
    cam+=across*((.045 if i not in (0,1,5) else .018)*sin(u*pi)+.0036*sin(phase))
    cam.z+=.004*sin(phase*2-.67)+.002*sin(phase)
    target.z+=.012*sin(u*pi)
    orientation=(target-cam).to_track_quat('-Z','Y')
    orientation=orientation@Matrix.Rotation(radians(.075*sin(phase*.52)),3,'Z').to_quaternion()
    return cam,orientation,l,e,shift

def animate(scene):
    m=marks()
    scene.frame_start=1;scene.frame_end=m[-1][2]
    for i,start,end in m:
        shot=shots[i]
        c=bpy.data.cameras.new(shot[0]);c.lens=shot[2];c.sensor_fit='VERTICAL';c.sensor_height=36;c.shift_y=shot[4];c.clip_start=.024;c.clip_end=180
        obj=bpy.data.objects.new(f'CAM {i+1:02} · '+shot[0],c)
        bpy.data.collections['灯光与相机'].objects.link(obj);obj.rotation_mode='QUATERNION'
        if not i:scene.camera=obj
        marker=scene.timeline_markers.new(shot[0],frame=start);marker.camera=obj
        last=None
        for f in range(start,end+1):
            v,q,_,e,_=pose(i,(f-start)/(end-start))
            if last:q.make_compatible(last)
            last=q.copy()
            obj.location=v;obj.rotation_quaternion=q
            obj.keyframe_insert('location',frame=f);obj.keyframe_insert('rotation_quaternion',frame=f)
        for f in [start,end]:
            scene.view_settings.exposure=shot[3];scene.view_settings.keyframe_insert('exposure',frame=f)
    scene.frame_set(1)

