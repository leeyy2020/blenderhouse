"""Render a diagnostic region, a verification run, or the continuous full sequence."""
import bpy,os,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from walk_paths import W
def configure(s,spp=28):
    s.render.engine='CYCLES'
    s.cycles.device='GPU'
    s.render.use_persistent_data=True
    s.cycles.use_adaptive_sampling=False
    s.cycles.seed=17
    s.cycles.use_animated_seed=False
    s.cycles.samples=spp
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=True
    s.cycles.denoising_prefilter='ACCURATE'
    s.cycles.denoising_quality='HIGH'
    s.cycles.sample_clamp_indirect=2.7
    s.cycles.blur_glossy=.95
    s.cycles.caustics_reflective=False
    s.cycles.caustics_refractive=False
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.36
    s.cycles.filter_width=1.68
    s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    for m in bpy.data.materials:
        if not m.node_tree or not m.name.startswith(('G006','G022','G025','G039','G053','G059','G061','G062','G074','G076','G085')):continue
        if not any(term in m.name for term in ('叶','重瓣','蕊','花苞','枝','郁金','花瓣','绿','绣球')):continue
        for node in m.node_tree.nodes:
            if node.type!='BSDF_PRINCIPLED':continue
            p=node.inputs
            if p['Transmission Weight'].default_value>.1:continue
            p['Roughness'].default_value=max(p['Roughness'].default_value,.54)
            p['Coat Weight'].default_value=min(.025,p['Coat Weight'].default_value)
            p['Coat Roughness'].default_value=.4
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.compression=10
def render(s,first,last,dest,spp):
    d=bpy.context.preferences.addons['cycles'].preferences
    d.compute_device_type='METAL';d.refresh_devices()
    for dev in d.devices:dev.use=dev.type=='METAL'
    s= bpy.context.scene
    dest.mkdir(exist_ok=True,parents=True)
    if os.getenv("BASE")=='1':
        s.cycles.samples=16;s.cycles.denoising_prefilter='FAST'
        s.cycles.denoising_quality='BALANCED';s.render.use_persistent_data=True
        s.cycles.device='GPU'
    else:configure(s,spp)
    s.render.resolution_percentage=int(os.getenv('PCT','100'))
    if os.getenv('CROP'):
        left,top,width,height=map(int,os.getenv('CROP').split(','))
        s.render.use_border=True;s.render.use_crop_to_border=True
        s.render.border_min_x=(left+.06)/1080;s.render.border_max_x=(left+width+.06)/1080
        s.render.border_min_y=(1920-top-height+.06)/1920;s.render.border_max_y=(1920-top+.06)/1920
    s.render.filepath=str(dest/'####')
    s.render.use_overwrite=False
    s.render.use_placeholder=False
    s.frame_start=first;s.frame_end=last;s.frame_step=int(os.getenv('STEP','1'))
    t=time.time()
    bpy.ops.render.render(animation=True)
    print('DONE',dest,first,last,round(time.time()-t,1),flush=True)
if __name__=='__main__':
    first,last,dest,spp=sys.argv[sys.argv.index('--')+1:][:4]
    render(bpy.context.scene,int(first),int(last),W/dest,int(spp))

