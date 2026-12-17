"""Supersampled solid preview of the saved animation. Retimes the whole scene, including the hinged door."""
import bpy, sys,os,time
from pathlib import Path
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
sys.dont_write_bytecode=True
import walk
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
first,last,subframes=map(int,args[:3])
dest=walk.W/args[3];dest.mkdir(exist_ok=True,parents=True)
os.environ.setdefault('RES','1080')
os.environ.setdefault('AA','8')
walk.viewport(s)
s.animation_data_clear()
s.view_settings.exposure=.50
s.render.resolution_percentage=100
s.render.image_settings.quality=97
s.render.frame_map_old=1
s.render.frame_map_new=subframes
s.render.fps=30*subframes
s.display.shading.show_cavity=os.getenv('OCCLUSION','1')=='1'
s.display.matcap_ssao_samples=16
s.display.shading.cavity_valley_factor=.85
s.display.shading.cavity_ridge_factor=.13
s.render.use_motion_blur=os.getenv('BLUR','1')=='1'
s.render.motion_blur_shutter=.54
s.camera.data.clip_start=.119;s.camera.data.clip_end=86
s.render.dither_intensity=0
# Reduce the contrast of details that subtend a fraction of a pixel in the viewport.
for m in bpy.data.materials:
    if m.name.startswith(('G062','G085','G025','G022','G074','G076')) or any(w in m.name for w in ('树冠','枝','庭院树','叶片')):
        c=m.diffuse_color
        m.diffuse_color=tuple(.048+.85*float(x) for x in c[:3])+(1.,)
for ob in s.objects:
    if ob.name.startswith(('长虹竖棱','浅色石脉')):
        ob.hide_render=True
s.frame_start=first;s.frame_end=last
s.render.filepath=str(dest/'#####')
s.render.use_overwrite=False;s.render.use_placeholder=False
s.frame_set(first)
print('START',first,s.frame_current_final,tuple(s.camera.location),s.render.resolution_x,s.display.render_aa,flush=True)
t=time.time()
bpy.ops.render.render(animation=True)
print('DONE',first,last,time.time()-t,flush=True)

