"""Runs in Blender's Python in an interactive GPU notebook, with an already packed scene."""
import bpy, json, os, sys, time
from pathlib import Path

dest, first, last, api = sys.argv[sys.argv.index('--')+1:]
first,last = int(first),int(last)
scene=bpy.context.scene
assert bpy.app.version[:3]==(5,3,1), bpy.app.version_string
assert 1<=first<=last<=1080
assert len([o for o in scene.objects if o.type=='CAMERA'])==1
assert len(scene.timeline_markers)==0
assert (scene.render.fps,scene.render.resolution_x,scene.render.resolution_y)==(30,1080,1920)
assert scene.cycles.samples==32 and scene.cycles.seed==17 and scene.render.use_motion_blur
assert all(im.packed_file for im in bpy.data.images if im.users and im.source=='FILE' and im.type=='IMAGE')
gpu=bpy.context.preferences.addons['cycles'].preferences
gpu.compute_device_type=api
gpu.refresh_devices()
ids=[]
for dev in gpu.devices:
    dev.use=(dev.type==api)
    if dev.use:ids.append(dev.name)
if not ids:raise RuntimeError('No GPU available for '+api)
print('RENDER_DEVICE',api,ids,flush=True)
scene.render.engine='CYCLES'
scene.cycles.device='GPU'
scene.cycles.denoiser='OPENIMAGEDENOISE'
# Some host drivers lack GPU OIDN. The integration calculation still runs on GPU.
scene.cycles.denoising_use_gpu=False
scene.render.use_persistent_data=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.compression=65
scene.render.resolution_percentage=100
dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
for frame in range(first,last+1):
    out=dest/f'{frame:04}.png'
    if out.is_file() and out.stat().st_size>10000 and out.read_bytes()[-8:-4]==b'IEND':
        print('EXISTS',frame,flush=True)
        continue
    start=time.perf_counter()
    scene.frame_set(frame)
    tmp=dest/f'{frame:04}.part.png'
    scene.render.filepath=str(tmp)
    bpy.ops.render.render(write_still=True)
    tmp.replace(out)
    print('TIMING',json.dumps(dict(frame=frame,seconds=round(time.perf_counter()-start,3),bytes=out.stat().st_size,
                                   backend=api,gpu=ids)),flush=True)

