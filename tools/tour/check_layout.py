"""Verify the v2 floor arrangement in the reopened scene, including real door and equipment geometry."""
import bpy,sys,json,math,hashlib
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'renders/ground-walk-v2'
assert Path(bpy.data.filepath).resolve()==OUT/'一层连续漫游.blend'
s=bpy.context.scene;s.frame_set(1)
def bounds(prefix):
    items=[ob for ob in s.objects if ob.type in ('MESH','CURVE') and not ob.hide_render and ob.name.startswith(prefix)]
    assert items,prefix
    pts=[ob.matrix_world@Vector(pt) for ob in items for pt in ob.bound_box]
    return [round(f(p[i] for p in pts),4) for i in (0,1,2) for f in (min,max)]
def center(b):
    return [(l+r)/2 for l,r in zip(b[0::2],b[1::2])]
def inside_xy(b,rect):
    a,x,c,y=rect
    assert a<=b[0]<b[1]<=x and c<=b[2]<b[3]<=y,(b,rect)
def only_mesh(name):
    return [o for o in s.objects if o.name.split('.')[0]==name and o.type=='MESH']
assert not bpy.data.libraries
assert all(im.packed_file for im in bpy.data.images if im.users and im.source=='FILE' and im.type=='IMAGE')
assert len(only_mesh('G001 · 入户门框'))==2
assert len(only_mesh('G044 · 门板'))==2
assert len(only_mesh('G010 · 跑带'))==1 and len(only_mesh('G011 · 靠背软垫'))==1
assert not any(o.name.startswith(('电梯背面','电梯侧墙','居室暗门墙','入口走廊右墙')) for o in s.objects)
items={'入口':'G001 · 入户门框','玄关柜':'G003','换鞋凳':'G008','阅读玻璃':'阅读区玻璃地台','豆袋椅':'G055','书架':'G057',
       '力量器械':'G011','跑步机':'G010','健身房窗':'G012 · 玻璃','电梯门':'G044 · 门板','井壁':'电梯井','轿厢':'轿厢地板',
       '第一跑':'G050 · 石材踏步','折返踏步':'折返踏步','咖啡柜':'G040','餐桌':'G019','岛台':'G016','伞':'G063'}
b={label:bounds(prefix) for label,prefix in items.items()}
inside_xy(b['入口'],(-.58,.88,-6.68,-6.43))
assert abs(center(b['入口'])[0]-.15)<.03
for k in ('玄关柜','换鞋凳'):inside_xy(b[k],(-1.336,1.515,-6.48,-1.91))
for k in ('豆袋椅','书架'):inside_xy(b[k],(-4.969,-1.45,-6.48,-2.41))
for k in ('力量器械','跑步机'):inside_xy(b[k],(1.64,5.39,-6.25,-2.6))
assert b['力量器械'][1]<b['跑步机'][0]
assert b['力量器械'][4]>=-.002 and b['跑步机'][4]>=-.002
inside_xy(b['健身房窗'],(1.65,5.4,-6.61,-6.46))
inside_xy(b['轿厢'],(3.16,5.42,-.45,1.98))
inside_xy(b['电梯门'],(3.11,3.19,.21,1.34))
assert b['电梯门'][1]<b['轿厢'][0] and abs(center(b['电梯门'])[1]-center(b['轿厢'])[1])<.04
gap=b['第一跑'][2]-b['井壁'][3]
assert 0<=gap<.05 and b['井壁'][0]<b['第一跑'][1]
assert b['咖啡柜'][3]<b['井壁'][2]-1.30
assert abs(center(b['岛台'])[0]-center(b['餐桌'])[0])<.001
route=json.loads((OUT/'route.js').read_text().split('=',1)[1].strip().rstrip(';'))
assert len(route)==1080
for i in [1,42,158,200,310,331,358,420,446,540,541,711,841,941,1080]:
    s.frame_set(i)
    pos=route[i-1]
    assert (s.camera.matrix_world.translation-Vector(pos[:3])).length<.00001
    gaze=s.camera.matrix_world.to_quaternion()@Vector((0,0,-1))
    yaw=math.degrees(math.atan2(gaze.x,gaze.y));pitch=math.degrees(math.asin(gaze.z))
    assert abs((yaw-pos[3]+180)%360-180)<.001 and abs(pitch-pos[4])<.001
assert abs(route[0][0]-.15)<.15 and route[0][1]<-6.6 and route[-1][1]>7
report={'source':Path(bpy.data.filepath).name,'units':'m','orientation':'末端后院为 +Y，俯视图上方。数值为复排模型坐标，非房屋实测。','bounds_order':['x_min','x_max','y_min','y_max','z_min','z_max'],'bounds':b,'stair_to_lift_enclosure_gap_m':round(gap,4),'camera_track_sha256':hashlib.sha256((OUT/'route.js').read_bytes()).hexdigest(),'project_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()}
(OUT/'layout-check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('CHECKED',len(items),'groups',b)
