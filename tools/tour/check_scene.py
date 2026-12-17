"""Open the saved project in a fresh Blender process and check all shot boundaries."""
from pathlib import Path
import csv
import json
import bpy

root = Path(__file__).resolve().parents[2]
export = root / 'renders/ground-tour'
shots = json.loads((export / 'shots.json').read_text())
with (root / 'assets/一层模型清单.csv').open(encoding='utf-8-sig') as source:
    required = {r['编号'] for r in csv.DictReader(source)}
scene = bpy.context.scene
assert (scene.frame_start, scene.frame_end) == (1, shots[-1]['last'])
assert (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (1080, 1920, 100)
assert scene.render.fps / scene.render.fps_base == 30
included = {c.name.split(' · ')[0] for c in scene.collection.children_recursive}
assert not (required-included), required-included
images = [im for im in bpy.data.images if im.users and im.source=='FILE' and im.type=='IMAGE']
assert not [im.name for im in images if not im.packed_file]
assert not list(bpy.data.libraries)
marks = sorted(scene.timeline_markers, key=lambda m:m.frame)
assert len(marks) == len(shots)
prev=0
for m, shot in zip(marks, shots):
    assert m.frame == shot['first'] == prev+1 and m.name == shot['label']
    prev = shot['last']
    camera = m.camera
    for f in (m.frame, (m.frame+prev)//2, prev):
        scene.frame_set(f)
        assert scene.camera == camera
        assert abs(scene.view_settings.exposure - shot['exposure']) < .001
        assert abs(camera.data.lens - shot['lens']) < .001
        if f==m.frame: start=camera.location.copy()
    assert (camera.location-start).length>.01
    print(f'{m.frame:3}–{prev:3}  {camera.name}  {camera.data.lens:.2f} mm')
report = {
    'blender':bpy.app.version_string, 'scene':scene.name, 'assets':sorted(required),
    'objects':len(scene.objects), 'meshes':sum(o.type=='MESH' for o in scene.objects),
    'cameras':len(marks), 'light_objects':sum(o.type=='LIGHT' for o in scene.objects),
    'packed_textures':len(images),'packed_4096':len([im for im in images if tuple(im.size)==(4096,4096)]),
    'linked_libraries':len(bpy.data.libraries),'start':scene.frame_start,'end':scene.frame_end,
    'fps':scene.render.fps, 'resolution':[scene.render.resolution_x,scene.render.resolution_y],
    'engine':scene.render.engine, 'samples':scene.cycles.samples, 'view_transform':scene.view_settings.view_transform
}
print(report)
(export/'scene-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

