from pathlib import Path
from math import pi,cos,sin,radians
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent/'media'/'spin'
root.mkdir(exist_ok=True)
s=bpy.context.scene
device=bpy.context.preferences.addons['cycles'].preferences
device.compute_device_type='METAL';device.refresh_devices()
for dev in device.devices:dev.use=dev.type=='METAL'
s.cycles.device='GPU'
s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=True
s.render.use_persistent_data=True
s.render.resolution_x=s.render.resolution_y=672
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
s.cycles.samples=16;s.render.resolution_percentage=100
s.render.use_motion_blur=False
cam=s.camera
focus=Vector((0.,-.016,.371))
for i in range(36):
 angle=radians(-32+i*10)
 polar=radians(17.0)
 cam.location=focus+2.29*Vector([sin(angle)*cos(polar),-cos(angle)*cos(polar),sin(polar)])
 cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(root/f'{i:02}.jpg')
 bpy.ops.render.render(write_still=True)
