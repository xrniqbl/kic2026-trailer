"""Uji di Blender tanpa memanggil renderer. Berkas asli tidak diubah."""
import bpy
import numpy as np
from pathlib import Path
from mathutils import Vector
import runpy

base = Path(__file__).resolve().parent
source = base.parent / "T4-v5k" / "Garuda.blend"
out = base / "Garuda-Senayan-LookDev.blend"
script = base / "garuda_lookdev.py"
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
s = bpy.context.scene
bird = s.objects['Garuda']
gold = s.objects['Mahkota'].active_material
old_eye = bird.data.materials[3]
before = len(s.objects)
for iteration in range(2):
    runpy.run_path(str(script), run_name='__main__')
    assert len(s.objects) == before+6
    assert s.objects['Mahkota'].active_material == gold
    assert bird.data.materials[3] == old_eye
    assert bird.material_slots[1].material.name == "Kulit"
    for slot, key in [(0,"bulu"), (2,"tanduk"), (3,"mata"), (4,"bulu"), (5,"emas")]:
        assert bird.material_slots[slot].material.name == "Senayan LD | "+key
    assert s.world.node_tree.nodes.get("Sky Texture").sky_type == "NISHITA"
    assert s.cycles.denoiser == 'OPENIMAGEDENOISE'
    assert s.render.use_motion_blur and s.render.motion_blur_shutter == .5
    assert s.view_settings.look == 'AgX - Medium High Contrast'
    assert s.camera.data.dof.focus_object.parent == bird
    kinds = ("COMPOSITE","MIX_RGB","LENSDIST","COLORBALANCE","GLARE","R_LAYERS")
    n = next(n for n in s.node_tree.nodes if n.type == "COMPOSITE")
    for kind in kinds:
        assert n.type == kind, (kind, n.type)
        if kind == 'R_LAYERS':
            break
        n = n.inputs[1 if kind == 'MIX_RGB' else "Image"].links[0].from_node
    for tree in [s.node_tree, s.world.node_tree, bpy.data.node_groups['Senayan LD | Bara GN'],
                 *[m.node_tree for m in bpy.data.materials if m.name.startswith("Senayan LD | ")]]:
        assert all(link.is_valid for link in tree.links)
    assert any(n.type == 'VIEWER' and n.inputs[0].is_linked for n in s.node_tree.nodes)

s.frame_set(200)
assert s.camera.name == 'FPV 35mm'
positions = []
for frame in range(225,241):
    s.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    cam = s.camera.evaluated_get(graph)
    assert cam.name == 'Senayan LD | Potret'
    subject = bird.evaluated_get(graph)
    xyz = np.empty(3 * len(subject.data.vertices),'f')
    subject.data.vertices.foreach_get('co', xyz)
    mat = np.array(cam.calc_matrix_camera(graph,x=1920,y=1080) @
                   cam.matrix_world.inverted() @ subject.matrix_world)
    clip = xyz.reshape(-1,3) @ mat[:,:3].T + mat[:,3]
    assert clip[:,3].min() > 0
    xy = .5 + .5 * clip[:,:2] / clip[:,3,None]
    assert xy.min() > 0 and xy.max() < 1, (frame, xy.min(0), xy.max(0))
    eye = cam.data.dof.focus_object.matrix_world.translation
    assert (eye-Vector((152.4,122.22,17.59))).length < .32
    inst = [tuple(i.matrix_world.translation) for i in graph.object_instances
            if i.is_instance and i.parent and i.parent.name=='Senayan LD | Bara']
    assert len(inst) == 145
    positions.append(inst)
    print("Frame",frame,"batas",xy.min(0).round(3),xy.max(0).round(3))
    if frame in (225,240):
        sun = s.objects["Senayan LD | Sinar tepi"]
        ray = sun.matrix_world.to_quaternion() @ Vector((0,0,1))
        hit = s.ray_cast(graph,eye+ray*6,ray,distance=360)
        assert not hit[0], hit[4]
assert np.all(np.array(positions[-1])[:,2] > np.array(positions[0])[:,2])
print("LULUS. Kamera, bahan, jalur sinar, bara, dan compositor")
if not out.exists():
    s.frame_set(225)
    s.render.filepath = '//Senayan/portrait_'
    code = bpy.data.texts.new("garuda_lookdev.py")
    code.write(script.read_text(encoding='utf-8-sig'))
    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, compress=True)
