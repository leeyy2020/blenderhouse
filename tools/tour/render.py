"""Build once, render selected ranges or resume from a numbered sequence locally."""
import sys,os,json,time,datetime
from pathlib import Path
import bpy
T=Path(__file__).resolve().parent
ROOT=T.parents[1]
sys.path.insert(0,str(T));sys.dont_write_bytecode=True
import shots
W=ROOT/'work'/'tour';OUT=ROOT/'renders'/'ground-tour'
W.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
scene_path=OUT/'一层漫游.blend'

def init():
    s=bpy.context.scene
    d=bpy.context.preferences.addons['cycles'].preferences
    d.compute_device_type='METAL';d.refresh_devices()
    for dev in d.devices:dev.use=dev.type=='METAL'
    s.cycles.device='GPU'
    s.cycles.denoising_use_gpu=True
    s.render.use_persistent_data=True
    return s

def build(preview):
    import house
    s=house.build(preview)
    shots.animate(s)
    init()
    for scr in bpy.data.screens:
        for region in scr.areas:
            if region.type=='VIEW_3D':
                v=region.spaces.active;v.overlay.show_overlays=False;v.shading.color_type='MATERIAL'
                v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=2
    print('BUILT',len(s.objects),s.frame_end,flush=True)
    if not preview:
        for im in bpy.data.images:
            if im.source=='FILE' and not im.packed_file and im.users and im.type=='IMAGE':
                im.pack()
        s.cycles.samples=16
        s.cycles.denoising_prefilter='FAST'
        s['交付画幅']='1080 × 1920 / 30 fps · 原始摄像机时间线'
        s['曝光']='按开口与日照逐镜设定，后期另调色'
        timeline=[dict(shot=i+1,first=start,last=end,label=shots.shots[i][0],lens=shots.shots[i][2],exposure=shots.shots[i][3]) for i,start,end in shots.marks()]
        (OUT/'shots.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2))
        bpy.ops.wm.save_as_mainfile(filepath=str(scene_path),compress=True)
        print('SAVED',scene_path,flush=True)
    return s
def output(s,n,file,scale,spp):
    t0=time.time();s.frame_set(n)
    s.render.resolution_percentage=scale
    s.cycles.samples=spp
    if scale<100:
        s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95
    else:
        s.render.image_settings.file_format='PNG';s.render.image_settings.compression=8
    s.render.filepath=str(file)
    bpy.ops.render.render(write_still=True,scene=s.name)
    print('FRAME',n,s.camera.name,round(s.view_settings.exposure,2),round(time.time()-t0,3),flush=True)
def preview(s,d,selected,steps,scale,samples):
    d.mkdir(exist_ok=True,parents=True)
    for i,start,end in shots.marks():
        if selected and i not in selected:continue
        for t in steps:
            n=start+round(t*(end-start))
            output(s,n,d/(f'{i:02}_{round(t*100):03}'+('.jpg' if scale<100 else '.png')),scale,samples)
def main(args):
    act=args[0]
    if act=='test' or act=='make':s=build(act=='test')
    else:s=init()
    if act in ('test','check','make') and len(args)>1:
        selected=[] if args[1]=='all' else [int(x) for x in args[1].split(',')]
        preview(s,W/os.environ.get('SET','test'),selected,list(map(float,args[2].split(','))),int(args[3]),int(args[4]))
    if act=='render':
        start,end=[int(v) for v in args[1:3]]
        frames=W/'master';frames.mkdir(exist_ok=True)
        s.cycles.denoising_prefilter='FAST'
        s.cycles.denoising_quality='BALANCED'
        force=os.environ.get('REDO')=='1'
        t0=time.time()
        for frame in range(start,end+1):
            file=frames/f'{frame:04}.png'
            if not force and file.exists() and file.stat().st_size>200000:continue
            temp=file.with_name(file.stem+'.new.png')
            output(s,frame,temp,100,int(args[3]))
            temp.replace(file)
        print('FINISHED',start,end,round(time.time()-t0,2))
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])

